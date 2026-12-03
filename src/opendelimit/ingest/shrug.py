"""Default-off SHRUG non-commercial research ingest adapter.

SHRUG is CC BY-NC-SA 4.0. This module must never feed the permissive default
output directory. Derived files are written to an ignored research directory.
"""

from __future__ import annotations

import argparse
import gc
import json
import shutil
import urllib.request
import zipfile
from pathlib import Path
from typing import Any

import geopandas as gpd
import pandas as pd

from ..geo.graph import build_graph, connected_components, valid_polygons
from .build import ROOT, sha256

CATALOG_URL = "https://www.devdatalab.org/shrug_download/data"
LICENCE_NAME = "CC-BY-NC-SA-4.0"
OUTPUT_DIR = ROOT / "data" / "processed_shrug_nc"


def output_dir_for(config: dict) -> Path:
    """Keep each state's research outputs isolated under the NC umbrella dir."""
    return OUTPUT_DIR / config["slug"]


SOURCE_TABLES = {
    "shrid_polygons": "Shrid Polygons",
    "pc_keys": "Population Census keys",
    "pca11": "2011 Population Census Abstract",
}
ARCHIVE_NAMES = {
    "shrid_polygons": "shrug-shrid-poly-shp.zip",
    "pc_keys": "shrug-pc-keys-csv.zip",
    "pca11": "shrug-pca11-csv.zip",
}


def require_noncommercial_acceptance(accepted: bool) -> None:
    """Fail closed unless the operator explicitly accepts research-only terms."""
    if not accepted:
        raise ValueError(
            "SHRUG is CC BY-NC-SA 4.0. Re-run with --accept-nc-sa only for "
            "non-commercial research; outputs are isolated and must not be "
            "redistributed under the permissive default release."
        )


def shrug_catalog() -> list[dict[str, Any]]:
    """Fetch the provider's current catalogue, including fresh signed URLs."""
    request = urllib.request.Request(CATALOG_URL, headers={"User-Agent": "OpenDelimit/0.1"})
    with urllib.request.urlopen(request, timeout=120) as response:
        return json.load(response)  # type: ignore[no-any-return]


def fetch_shrug_sources(config: dict, raw_dir: Path) -> list[dict[str, str]]:
    """Download checksum-pinned SHRUG archives using fresh provider URLs."""
    catalogue = {row["table_short_label"]: row for row in shrug_catalog()}
    records = []
    for key, table in SOURCE_TABLES.items():
        source = config["sources"][key]
        target = raw_dir / ARCHIVE_NAMES[key]
        if not target.exists() or sha256(target) != source["sha256"]:
            signed_url = catalogue[table]["secondary_download"]
            temporary = target.with_suffix(target.suffix + ".part")
            request = urllib.request.Request(signed_url, headers={"User-Agent": "OpenDelimit/0.1"})
            with (
                urllib.request.urlopen(request, timeout=300) as response,
                temporary.open("wb") as destination,
            ):
                shutil.copyfileobj(response, destination, 1024 * 1024)
            if sha256(temporary) != source["sha256"]:
                temporary.unlink(missing_ok=True)
                raise ValueError(f"SHRUG checksum mismatch for {table}")
            temporary.replace(target)
        records.append(
            {
                "id": key,
                "table": table,
                "catalogue_url": CATALOG_URL,
                "asset_path": catalogue[table]["secondary_download"].split("?")[0],
                "sha256": sha256(target),
                "licence": LICENCE_NAME,
            }
        )
    return records


def read_pc_keys(path: Path, state_code: str = "30") -> pd.DataFrame:
    """Read Goa rural/urban SHRUG keys as strings with a common atomic key."""
    pieces = []
    with zipfile.ZipFile(path) as archive:
        for filename, location_column in (
            ("pc11r_shrid_key.csv", "pc11_village_id"),
            ("pc11u_shrid_key.csv", "pc11_town_id"),
        ):
            reader = pd.read_csv(
                archive.open(filename),
                dtype=str,
                usecols=[
                    "shrid2",
                    "pc11_state_id",
                    "pc11_district_id",
                    "pc11_subdistrict_id",
                    location_column,
                ],
                chunksize=20_000,
            )
            for frame in reader:
                frame = frame.loc[frame["pc11_state_id"].eq(state_code)].copy()
                if frame.empty:
                    continue
                frame = frame.rename(columns={location_column: "pc11_location_id"})
                frame["residence"] = "rural" if "r" in filename[3:5] else "urban"
                pieces.append(frame)
            gc.collect()
    result = pd.concat(pieces, ignore_index=True)
    # SHRUG occasionally combines Census locations into one shrid (in Goa,
    # Panaji and Murda share 11-30-585-05611-803243). Keep the whole shrid as
    # the atomic unit and retain all source IDs rather than double counting.
    for column in ("pc11_district_id", "pc11_subdistrict_id"):
        if result.groupby("shrid2")[column].nunique().max() > 1:
            raise ValueError(f"One shrid spans multiple {column} values")
    result["residence"] = result.groupby("shrid2")["residence"].transform(
        lambda values: "mixed" if values.nunique() > 1 else values.iloc[0]
    )
    result["pc11_location_id"] = result.groupby("shrid2")["pc11_location_id"].transform(
        lambda values: "|".join(sorted(values.dropna().unique()))
    )
    return result.drop_duplicates("shrid2").reset_index(drop=True)


def read_pca(path: Path, state_code: str = "30") -> pd.DataFrame:
    """Stream the large SHRUG PCA and retain only total/SC/ST for one state."""
    prefix = f"11-{state_code}-"
    columns = ["shrid2", "pc11_pca_tot_p", "pc11_pca_p_sc", "pc11_pca_p_st"]
    pieces = []
    with zipfile.ZipFile(path) as archive:
        reader = pd.read_csv(archive.open("pc11_pca_clean_shrid.csv"), dtype=str, chunksize=20_000)
        for chunk in reader:
            selected = chunk.loc[chunk["shrid2"].str.startswith(prefix, na=False), columns]
            if not selected.empty:
                pieces.append(selected)
        gc.collect()
    result = pd.concat(pieces, ignore_index=True)
    if result["shrid2"].duplicated().any():
        raise ValueError("Duplicate shrid2 in SHRUG PCA")
    result = result.rename(
        columns={
            "pc11_pca_tot_p": "TOT_P",
            "pc11_pca_p_sc": "P_SC",
            "pc11_pca_p_st": "P_ST",
        }
    )
    for column in ("TOT_P", "P_SC", "P_ST"):
        result[column] = pd.to_numeric(result[column], errors="raise").astype("int64")
    return result


def read_state_polygons(
    path: Path, state_code: str = "30", bbox: tuple[float, float, float, float] | None = None
) -> gpd.GeoDataFrame:
    """Read SHRUG polygons for one 2011 state code, using a verified cache if present.

    The nationwide SHRUG shapefile is large. A cache is accepted only when its
    sidecar names the exact source SHA-256 and the cache file itself has the
    recorded SHA-256. A state bbox is an efficiency hint only; the authoritative
    selection is the `11-<state_code>-` shrid2 prefix.
    """
    source_sha = sha256(path)
    sidecar = path.parent / "shrug-polygon-cache.json"
    frame: gpd.GeoDataFrame | None = None
    if sidecar.exists():
        metadata = json.loads(sidecar.read_text())
        cache = path.parent / metadata.get("cache_file", "")
        if (
            metadata.get("source_sha256") == source_sha
            and cache.is_file()
            and sha256(cache) == metadata.get("cache_sha256")
        ):
            frame = (
                gpd.read_file(cache, bbox=bbox, engine="pyogrio")
                if bbox
                else gpd.read_file(cache, engine="pyogrio")
            )
    if frame is None:
        source = f"zip://{path}"
        frame = (
            gpd.read_file(source, bbox=bbox, engine="pyogrio")
            if bbox
            else gpd.read_file(source, engine="pyogrio")
        )
    return frame.loc[frame["shrid2"].str.startswith(f"11-{state_code}-")].copy()


# Backwards-compatible name used by the Goa snapshot.
read_goa_polygons = read_state_polygons


def build_shrug(config_path: Path, *, accept_nc_sa: bool) -> dict:
    """Build one state's isolated research graph from SHRUG polygons."""
    require_noncommercial_acceptance(accept_nc_sa)
    config = json.loads(config_path.read_text())
    if not config.get("research_use_only"):
        raise ValueError("SHRUG adapter requires research_use_only=true")
    raw_dir = ROOT / "data" / "raw"
    sources = fetch_shrug_sources(config, raw_dir)
    keys = read_pc_keys(raw_dir / ARCHIVE_NAMES["pc_keys"], config["state_code_2011"])
    population = read_pca(raw_dir / ARCHIVE_NAMES["pca11"], config["state_code_2011"])
    bbox = tuple(config["bbox"]) if config.get("bbox") else None
    polygons = read_state_polygons(
        raw_dir / ARCHIVE_NAMES["shrid_polygons"], config["state_code_2011"], bbox=bbox
    )
    units = keys.merge(population, on="shrid2", how="outer", validate="one_to_one", indicator=True)
    if not units["_merge"].eq("both").all():
        raise ValueError("SHRUG key/PCA shrid sets do not match exactly")
    units = units.drop(columns="_merge")
    for column in ("TOT_P", "P_SC", "P_ST"):
        units[column] = pd.to_numeric(units[column], errors="raise").astype("int64")
    units = units.rename(columns={"shrid2": "unit_id"})
    polygons = polygons.merge(
        units[
            [
                "unit_id",
                "TOT_P",
                "P_SC",
                "P_ST",
                "pc11_district_id",
                "pc11_subdistrict_id",
            ]
        ],
        left_on="shrid2",
        right_on="unit_id",
        validate="one_to_one",
    )
    polygons = polygons.rename(
        columns={
            "pc11_district_id": "District",
            "pc11_subdistrict_id": "sub_district_code_2011",
        }
    )
    polygons["Name"] = polygons["unit_id"]
    clean, audit = valid_polygons(polygons)
    clean = clean.to_crs(config["crs_metric"])
    graph, edges = build_graph(clean, adjacency=config["contiguity"])
    components = connected_components(graph)
    isolated = sorted(node for node, degree in graph.degree() if degree == 0)
    from shapely.ops import unary_union

    geometry_by_unit = dict(zip(clean["unit_id"], clean.geometry, strict=True))
    mainland = unary_union([geometry_by_unit[node] for node in graph.nodes if node not in isolated])
    isolated_review = [
        {
            "unit_id": node,
            "distance_to_nearest_other_unit_metres": geometry_by_unit[node].distance(mainland),
            "action": "REVIEW_ONLY: no automatic buffer, ferry edge or boundary repair",
        }
        for node in isolated
    ]

    out_dir = output_dir_for(config)
    out_dir.mkdir(parents=True, exist_ok=True)
    output_units = clean.drop(columns="geometry").copy()
    output_units.to_parquet(out_dir / "units.parquet", index=False)
    edges.to_parquet(out_dir / "adjacency.parquet", index=False)
    # RFC 7946 requires WGS84; ensemble preflight reprojects to crs_metric.
    clean.to_crs("EPSG:4326")[["unit_id", "geometry"]].to_file(
        out_dir / "unit_polygons.geojson", driver="GeoJSON"
    )
    scope = f"{config['slug']}_statewide_town_village_research"
    graph_document = {
        "directed": False,
        "multigraph": False,
        "graph": {
            "scope": scope,
            "adjacency": config["contiguity"],
            "crs": config["crs_metric"],
            "nodes": graph.number_of_nodes(),
            "edges": graph.number_of_edges(),
            "licence": LICENCE_NAME,
            "research_use_only": True,
        },
        "nodes": [
            {
                "id": node,
                "population": data["population"],
                "sc_population": data["sc_population"],
                "st_population": data["st_population"],
                "district_code": data["district_code"],
                "sub_district_code": data["sub_district_code"],
                "name": data["name"],
            }
            for node, data in sorted(graph.nodes(data=True))
        ],
        "links": [
            {"source": left, "target": right, **graph.edges[left, right]}
            for left, right in sorted(graph.edges)
        ],
    }
    (out_dir / "graph.json").write_text(json.dumps(graph_document, indent=2) + "\n")
    total_population = int(units["TOT_P"].sum())
    sc_population = int(units["P_SC"].sum())
    st_population = int(units["P_ST"].sum())
    controls = config.get("control_totals")
    control_status = "INDEPENDENT_CONTROLS_VERIFIED" if controls else "NOT_INDEPENDENTLY_CONTROLLED"
    if controls:
        for label, actual in (
            ("population", total_population),
            ("sc_population", sc_population),
            ("st_population", st_population),
        ):
            if actual != controls[label]:
                raise ValueError(f"SHRUG {label} control mismatch: {actual} != {controls[label]}")
    quality = {
        "scope": scope,
        "control_status": control_status,
        "licence": LICENCE_NAME,
        "research_use_only": True,
        "redistribution_warning": "Do not include derived SHRUG outputs in permissive releases",
        "key_records": len(units),
        "polygon_records": len(polygons),
        "graph_nodes": graph.number_of_nodes(),
        "graph_edges": graph.number_of_edges(),
        "total_population": total_population,
        "population_match_rate": 1.0 if len(clean) == len(units) else len(clean) / len(units),
        "sc_population": sc_population,
        "st_population": st_population,
        "connected_component_sizes": sorted((len(part) for part in components), reverse=True),
        "isolated_nodes": isolated,
        "isolated_unit_review": isolated_review,
        "invalid_or_unusable_geometries": int((~audit["usable"]).sum()),
        "statewide_acceptance_passed": bool(
            controls and len(components) == 1 and len(clean) == len(units)
        ),
        "geometry_note": (
            "Whole SHRUG town/village shrids; not statutory wards or official boundaries"
        ),
    }
    (out_dir / "quality.json").write_text(json.dumps(quality, indent=2) + "\n")
    manifest = {
        "licence": LICENCE_NAME,
        "research_use_only": True,
        "config_sha256": sha256(config_path),
        "sources": sources,
        "outputs": {
            path.name: {"sha256": sha256(path), "bytes": path.stat().st_size}
            for path in sorted(out_dir.iterdir())
            if path.is_file() and path.name != "manifest.json"
        },
    }
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    return quality


def main() -> None:
    """CLI entry point; non-commercial acceptance is mandatory."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=ROOT / "configs" / "goa_shrug_nc.json")
    parser.add_argument("--accept-nc-sa", action="store_true")
    args = parser.parse_args()
    result = build_shrug(args.config, accept_nc_sa=args.accept_nc_sa)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
