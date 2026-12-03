"""Exact identifier joins and transparent Census-to-polygon coverage metrics."""

from __future__ import annotations

import geopandas as gpd
import pandas as pd


def read_attributes(path: str, state_code: str = "30") -> pd.DataFrame:
    """Read DataMeet's 2001/2011 code crosswalk as zero-padded strings."""
    attrs = pd.read_csv(path, dtype=str)
    attrs.columns = [column.strip() for column in attrs.columns]
    for column, width in {
        "state_code_2011": 2,
        "district_code_2011": 3,
        "sub_district_code_2011": 4,
        "village_code_2011": 6,
        "CEN_2001": 16,
    }.items():
        attrs[column] = attrs[column].astype("string").str.strip().str.zfill(width)
    attrs = attrs.loc[attrs["state_code_2011"].eq(state_code)].copy()
    # Some 2001 outgrowths split into several 2011 units but share one source
    # polygon. Assigning that polygon to one child would fabricate a boundary.
    ambiguous = attrs["CEN_2001"].notna() & attrs["CEN_2001"].duplicated(keep=False)
    excluded_ambiguous_codes = int(attrs.loc[ambiguous, "CEN_2001"].nunique())
    attrs = attrs.loc[attrs["CEN_2001"].notna() & ~ambiguous].copy()
    attrs["unit_id"] = (
        attrs["state_code_2011"] + attrs["district_code_2011"] + attrs["village_code_2011"]
    )
    if attrs["unit_id"].duplicated().any():
        raise ValueError("Duplicate 2011 unit_id in village attribute crosswalk")
    attrs.attrs["excluded_ambiguous_2001_codes"] = excluded_ambiguous_codes
    return attrs


def join_polygons(
    polygons: gpd.GeoDataFrame,
    attributes: pd.DataFrame,
    villages: pd.DataFrame,
) -> tuple[gpd.GeoDataFrame, pd.DataFrame]:
    """Left-join population onto source polygons, retaining an explicit match flag.

    Geometry count is never the coverage denominator. Coverage is measured against
    all selected inhabited Census village records and their population.
    """
    columns = [
        "CEN_2001",
        "unit_id",
        "village_name_2011",
        "district_code_2011",
        "sub_district_code_2011",
    ]
    geometry = polygons.merge(
        attributes[columns], on="CEN_2001", how="left", validate="one_to_one", indicator=True
    )
    geometry = geometry.loc[geometry["_merge"].eq("both")].drop(columns="_merge")
    geometry = geometry.merge(
        villages, on="unit_id", how="left", validate="one_to_one", indicator=True
    )
    geometry["census_matched"] = geometry["_merge"].eq("both")
    geometry = geometry.drop(columns="_merge")

    matched_ids = set(geometry.loc[geometry["census_matched"], "unit_id"])
    coverage_rows = []
    for row in villages.itertuples(index=False):
        matched = row.unit_id in matched_ids
        coverage_rows.append(
            {
                "unit_id": row.unit_id,
                "census_matched": matched,
                "population": int(row.TOT_P),
                "matched_population": int(row.TOT_P) if matched else 0,
            }
        )
    coverage = pd.DataFrame(coverage_rows)
    return geometry, coverage


def coverage_summary(coverage: pd.DataFrame) -> dict[str, float | int]:
    """Return record and population coverage with an unambiguous denominator."""
    total_population = int(coverage["population"].sum())
    matched_population = int(coverage["matched_population"].sum())
    return {
        "census_village_records": int(len(coverage)),
        "matched_village_records": int(coverage["census_matched"].sum()),
        "record_match_rate": float(coverage["census_matched"].mean()),
        "census_village_population": total_population,
        "matched_population": matched_population,
        "unmatched_population": total_population - matched_population,
        "village_population_match_rate": matched_population / total_population,
    }
