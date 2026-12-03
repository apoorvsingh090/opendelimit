"""Tests for exact joins, ambiguous crosswalks and honest coverage metrics."""

from __future__ import annotations

import geopandas as gpd
import pandas as pd
import pytest
from shapely.geometry import box

from opendelimit.ingest.joins import coverage_summary, join_polygons, read_attributes


def village(village_code: str = "626635") -> pd.DataFrame:
    return pd.DataFrame(
        {
            "unit_id": [f"30585{village_code}"],
            "Name": ["Tiracol"],
            "TOT_P": [100],
            "P_SC": [2],
            "P_ST": [1],
        }
    )


def test_coverage_uses_population_not_polygon_count() -> None:
    coverage = pd.DataFrame(
        {
            "census_matched": [True, False],
            "population": [100, 900],
            "matched_population": [100, 0],
        }
    )
    result = coverage_summary(coverage)
    assert result["record_match_rate"] == 0.5
    assert result["village_population_match_rate"] == 0.1
    assert result["unmatched_population"] == 900


def test_unmatched_census_record_remains_visible() -> None:
    polygons = gpd.GeoDataFrame(
        {"CEN_2001": ["3001000100000100"]}, geometry=[box(0, 0, 1, 1)], crs="EPSG:4326"
    )
    attributes = pd.DataFrame(
        {
            "CEN_2001": ["3001000100000100"],
            "unit_id": ["30585626635"],
            "village_name_2011": ["Tiracol"],
            "district_code_2011": ["585"],
            "sub_district_code_2011": ["5609"],
        }
    )
    population = pd.concat([village(), village("626636")], ignore_index=True)
    joined, coverage = join_polygons(polygons, attributes, population)
    assert len(joined) == 1
    assert bool(joined.iloc[0]["census_matched"])
    assert int(coverage["census_matched"].sum()) == 1


def test_crosswalk_excludes_ambiguous_2001_code(tmp_path) -> None:
    path = tmp_path / "attrs.csv"
    pd.DataFrame(
        {
            "CEN_2001": ["3001000340120000", "3001000340120000"],
            "state_code_2011": ["30", "30"],
            "district_code_2011": ["585", "585"],
            "sub_district_code_2011": ["5611", "5611"],
            "village_code_2011": ["626731", "626736"],
        }
    ).to_csv(path, index=False)
    result = read_attributes(str(path))
    assert result.empty
    assert result.attrs["excluded_ambiguous_2001_codes"] == 1


def test_duplicate_2011_crosswalk_key_fails() -> None:
    attributes = pd.DataFrame(
        {
            "CEN_2001": ["3001000100000100"],
            "unit_id": ["30585626635"],
            "village_name_2011": ["a"],
            "district_code_2011": ["585"],
            "sub_district_code_2011": ["5609"],
        }
    )
    polygons = gpd.GeoDataFrame(
        {"CEN_2001": ["3001000100000100", "3001000100000100"]},
        geometry=[box(0, 0, 1, 1), box(2, 0, 3, 1)],
        crs="EPSG:4326",
    )
    with pytest.raises(pd.errors.MergeError):
        join_polygons(polygons, attributes, village())
