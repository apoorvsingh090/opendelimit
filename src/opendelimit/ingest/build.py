"""One-command, checksum-pinned Goa Census-to-graph build."""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
import shutil
import urllib.request
from pathlib import Path

import geopandas as gpd
import networkx as nx
import pandas as pd

from ..geo.graph import build_graph, connected_components, valid_polygons
from .joins import coverage_summary, join_polygons, read_attributes
from .population import POPULATION_COLUMNS, district_totals, read_pca, select_villages

ROOT = Path(__file__).resolve().parents[3]
SOURCE_FILES = {
    "villages_geojson": "goa_villages.geojson",
    "villages_attributes": "goa_village_attributes.csv",
    "location_directory": "PC11_TV_DIR.xlsx",
    "pca_north_goa": "PCA_CDB-3001-F-Census.xlsx",
    "pca_south_goa": "PCA_3002_2011.xlsx",
    "dchb_north_goa": "DCHB_NORTH_GOA_2011.pdf",
}


def sha256(path: str | Path) -> str:
    """Return a file's SHA-256 without loading it all into memory."""
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def fetch_sources(config: dict, raw_dir: Path) -> list[dict[str, str]]:
    """Download each pinned source atomically, respecting existing checksum matches."""
    raw_dir.mkdir(parents=True, exist_ok=True)
    records = []
    for key, filename in SOURCE_FILES.items():
        source = config["sources"][key]
        expected = source["sha256"]
        target = raw_dir / filename
        if not target.exists() or sha256(target) != expected:
            temporary = target.with_suffix(target.suffix + ".part")
            request = urllib.request.Request(
                source["url"], headers={"User-Agent": "OpenDelimit/0.1"}
            )
            with (
                urllib.request.urlopen(request, timeout=120) as response,
                temporary.open("wb") as out,
            ):
                shutil.copyfileobj(response, out)
            actual = sha256(temporary)
            if actual != expected:
                temporary.unlink(missing_ok=True)
                raise ValueError(f"Checksum mismatch for {key}: expected {expected}, got {actual}")
            temporary.replace(target)
        actual = sha256(target)
        if actual != expected:
            raise ValueError(f"Cached source changed: {key}")
        records.append(
            {
                "id": key,
                "url": source["url"],
                "path": str(target.relative_to(ROOT)),
                "sha256": actual,
                "bytes": target.stat().st_size,
            }
        )
    return records


def _json_default(value: object) -> object:
    if hasattr(value, "item"):
        return value.item()  # type: ignore[no-any-return]
    raise TypeError(f"Cannot serialise {type(value)}")


def build(config_path: Path) -> dict:
    """Build the scoped graph and write processed outputs plus quality manifest."""
    config = json.loads(config_path.read_text())
    if config["census_year"] != 2011:
        raise ValueError("This ingest adapter implements Census 2011 only")
    if config["seat_targets"]["ac"] % config["seat_targets"]["pc"]:
        raise ValueError("Assembly seats must be an exact integral multiple of PC seats")
    if config["legal_status"] != "draft":
        raise ValueError("Legal review is required before enabling a non-draft configuration")

    raw_dir = ROOT / "data" / "raw"
    output_dir = ROOT / "data" / "processed"
    output_dir.mkdir(parents=True, exist_ok=True)
    source_records = fetch_sources(config, raw_dir)

    frames = [
        read_pca(raw_dir / "PCA_CDB-3001-F-Census.xlsx"),
        read_pca(raw_dir / "PCA_3002_2011.xlsx"),
    ]
    villages = select_villages(frames)
    pca_subtotals = district_totals(frames)
    official_totals = pca_subtotals.copy()
    for district, control in config.get("district_control_totals", {}).items():
        mask = official_totals["District"].eq(district)
        if not mask.any():
            raise ValueError(f"Control total has no PCA district row: {district}")
        for column in POPULATION_COLUMNS:
            official_totals.loc[mask, column] = int(control[column])
    leaf_totals = villages.groupby(["State", "District"], as_index=False)[POPULATION_COLUMNS].sum()
    totals_check = official_totals.merge(
        leaf_totals,
        on=["State", "District"],
        suffixes=("_official", "_village"),
        validate="one_to_one",
    ).merge(
        pca_subtotals.rename(
            columns={column: f"{column}_pca_subtotal" for column in POPULATION_COLUMNS}
        ),
        on=["State", "District"],
        validate="one_to_one",
    )
    totals_check["pca_subtotal_gap_to_control"] = (
        totals_check["TOT_P_official"] - totals_check["TOT_P_pca_subtotal"]
    )
    totals_check["population_without_village_geometry_expected"] = (
        totals_check["TOT_P_official"] - totals_check["TOT_P_village"]
    )

    polygons = gpd.read_file(raw_dir / "goa_villages.geojson")
    attributes = read_attributes(
        str(raw_dir / "goa_village_attributes.csv"), config["state_code_2011"]
    )
    joined, coverage = join_polygons(polygons, attributes, villages)
    village_coverage = coverage_summary(coverage)
    official_population = int(official_totals["TOT_P"].sum())
    village_coverage["state_population"] = official_population
    village_coverage["state_population_match_rate"] = (
        village_coverage["matched_population"] / official_population
    )
    village_coverage["state_population_without_graph_geometry"] = (
        official_population - village_coverage["matched_population"]
    )

    clean, geometry_audit = valid_polygons(
        joined.loc[joined["census_matched"]], repair=config.get("repair_geometry", False)
    )
    clean = clean.to_crs(config["crs_metric"])
    if clean.empty:
        raise ValueError("No usable matched village polygons remain")
    graph, edges = build_graph(clean, adjacency=config["contiguity"])
    components = connected_components(graph)
    isolated = sorted(node for node, degree in graph.degree() if degree == 0)

    units = clean.drop(columns="geometry").copy()
    units = units[
        [
            "unit_id",
            "Name",
            "District",
            "sub_district_code_2011",
            "Town/Village",
            *POPULATION_COLUMNS,
            "CEN_2001",
        ]
    ].rename(
        columns={
            "Name": "name",
            "District": "district_code",
            "sub_district_code_2011": "sub_district_code",
        }
    )
    # The left join in join_polygons makes population float64 wherever a
    # polygon has no Census match. Keep a nullable integer dtype so an absent
    # count stays explicit and no reader sees fractional people.
    for column in POPULATION_COLUMNS:
        units[column] = units[column].astype("Int64")
    units.to_parquet(output_dir / "units.parquet", index=False)
    coverage.to_csv(output_dir / "census_polygon_coverage.csv", index=False)
    geometry_audit.to_csv(output_dir / "geometry_audit.csv", index=False)
    totals_check.to_csv(output_dir / "district_population_check.csv", index=False)
    edges.to_parquet(output_dir / "adjacency.parquet", index=False)
    # RFC 7946 requires WGS84 in GeoJSON. Consumers reproject to
    # config["crs_metric"] before computing area and compactness metrics.
    clean.to_crs("EPSG:4326")[["unit_id", "geometry"]].to_file(
        output_dir / "village_polygons.geojson", driver="GeoJSON"
    )

    graph_document = {
        "directed": False,
        "multigraph": False,
        "graph": {
            "scope": config["scope"],
            "adjacency": config["contiguity"],
            "crs": config["crs_metric"],
            "nodes": graph.number_of_nodes(),
            "edges": graph.number_of_edges(),
        },
        "nodes": [{"id": node, **graph.nodes[node]} for node in sorted(graph.nodes)],
        "links": [
            {"source": source, "target": target, **graph.edges[source, target]}
            for source, target in sorted(graph.edges)
        ],
    }
    (output_dir / "graph.json").write_text(json.dumps(graph_document, indent=2) + "\n")

    quality = {
        "schema_version": 1,
        "state": config["state"],
        "census_year": config["census_year"],
        "scope": config["scope"],
        "legal_status": config["legal_status"],
        "source_polygon_features": len(polygons),
        "excluded_ambiguous_2001_codes": attributes.attrs["excluded_ambiguous_2001_codes"],
        "matched_polygon_features_before_validation": int(joined["census_matched"].sum()),
        "uninhabited_or_non_census_polygon_features": int((~joined["census_matched"]).sum()),
        "invalid_or_unusable_matched_geometries": int((~geometry_audit["usable"]).sum()),
        "repaired_geometries": int(geometry_audit["repaired"].sum()),
        "graph_nodes": graph.number_of_nodes(),
        "graph_edges": graph.number_of_edges(),
        "connected_component_sizes": sorted((len(part) for part in components), reverse=True),
        "isolated_nodes": isolated,
        "village_coverage": village_coverage,
        "district_population_check": totals_check.to_dict(orient="records"),
        "statewide_acceptance_passed": bool(
            village_coverage["state_population_match_rate"] == 1.0
            and len(components) == 1
            and not isolated
        ),
        "blockers": config.get("blockers", []),
    }
    (output_dir / "quality.json").write_text(json.dumps(quality, indent=2) + "\n")
    outputs = {
        path.name: {"sha256": sha256(path), "bytes": path.stat().st_size}
        for path in sorted(output_dir.iterdir())
        if path.is_file() and path.name != "manifest.json"
    }
    manifest = {
        "schema_version": 1,
        "config_path": str(config_path),
        "config_sha256": sha256(config_path),
        "python": platform.python_version(),
        "networkx": nx.__version__,
        "pandas": pd.__version__,
        "geopandas": gpd.__version__,
        "sources": source_records,
        "outputs": outputs,
    }
    (output_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    return quality


def main() -> None:
    """CLI entry point."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=ROOT / "configs" / "goa_2011.json")
    args = parser.parse_args()
    result = build(args.config)
    print(json.dumps(result, indent=2, default=_json_default))
    if not result["statewide_acceptance_passed"]:
        print("BUILD COMPLETE FOR DECLARED RURAL SCOPE; STATEWIDE ACCEPTANCE NOT PASSED")


if __name__ == "__main__":
    main()
