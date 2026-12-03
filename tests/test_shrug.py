"""Tests for the isolated, default-off SHRUG research adapter."""

from __future__ import annotations

import json
import zipfile
from pathlib import Path

import pandas as pd
import pytest

from opendelimit.ingest.shrug import (
    ARCHIVE_NAMES,
    OUTPUT_DIR,
    build_shrug,
    output_dir_for,
    read_pc_keys,
    read_pca,
    require_noncommercial_acceptance,
)

ROOT = Path(__file__).resolve().parents[1]


def test_noncommercial_acceptance_is_mandatory() -> None:
    with pytest.raises(ValueError, match="--accept-nc-sa"):
        require_noncommercial_acceptance(False)
    require_noncommercial_acceptance(True)


def test_outputs_are_isolated_in_nc_directory() -> None:
    assert OUTPUT_DIR.name == "processed_shrug_nc"
    assert "processed_shrug_nc" in (ROOT / ".gitignore").read_text()


def test_pc_keys_collapse_combined_shrid_without_double_counting(tmp_path) -> None:
    path = tmp_path / "keys.zip"
    rural = pd.DataFrame(
        {
            "shrid2": ["11-30-585-05611-803243"],
            "pc11_state_id": ["30"],
            "pc11_district_id": ["585"],
            "pc11_subdistrict_id": ["05611"],
            "pc11_village_id": ["000001"],
        }
    )
    urban = pd.DataFrame(
        {
            "shrid2": ["11-30-585-05611-803243"],
            "pc11_state_id": ["30"],
            "pc11_district_id": ["585"],
            "pc11_subdistrict_id": ["05611"],
            "pc11_town_id": ["803243"],
        }
    )
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("pc11r_shrid_key.csv", rural.to_csv(index=False))
        archive.writestr("pc11u_shrid_key.csv", urban.to_csv(index=False))
    result = read_pc_keys(path)
    assert len(result) == 1
    assert result.iloc[0]["residence"] == "mixed"
    assert result.iloc[0]["pc11_location_id"] == "000001|803243"


def test_pca_stream_filters_state_and_preserves_counts(tmp_path) -> None:
    path = tmp_path / "pca.zip"
    frame = pd.DataFrame(
        {
            "shrid2": ["11-30-585-05611-803243", "11-01-001-00001-000001"],
            "pc11_pca_tot_p": [78508, 100],
            "pc11_pca_p_sc": [1788, 10],
            "pc11_pca_p_st": [4900, 5],
        }
    )
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("pc11_pca_clean_shrid.csv", frame.to_csv(index=False))
    result = read_pca(path)
    assert result.iloc[0]["TOT_P"] == 78508
    assert result.iloc[0]["P_SC"] == 1788
    assert len(result) == 1


@pytest.mark.skipif(
    not all((ROOT / "data" / "raw" / name).exists() for name in ARCHIVE_NAMES.values()),
    reason="SHRUG archives not cached; opt-in research integration test",
)
def test_cached_goa_shrug_build_reconciles_full_population() -> None:
    result = build_shrug(ROOT / "configs" / "goa_shrug_nc.json", accept_nc_sa=True)
    assert result["graph_nodes"] == 389
    assert result["total_population"] == 1_458_545
    assert result["population_match_rate"] == 1.0
    assert result["sc_population"] == 25_449
    assert result["st_population"] == 149_275
    assert result["invalid_or_unusable_geometries"] == 0
    # Three isolated units remain a topology-review issue, not silently joined.
    assert not result["statewide_acceptance_passed"]
    goa_config = json.loads((ROOT / "configs" / "goa_shrug_nc.json").read_text())
    manifest = json.loads((output_dir_for(goa_config) / "manifest.json").read_text())
    assert manifest["research_use_only"] is True
    assert manifest["licence"] == "CC-BY-NC-SA-4.0"
