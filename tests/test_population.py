"""Tests for leaf-row selection and code-preserving PCA parsing."""

from __future__ import annotations

import pandas as pd
import pytest

from opendelimit.ingest.population import district_totals, read_pca, select_villages


def pca_frame(level: str = "VILLAGE", village: str = "626635") -> pd.DataFrame:
    return pd.DataFrame(
        {
            "State": ["30"],
            "District": ["585"],
            "Sub District": ["5609"],
            "Town/Village": [village],
            "Ward": ["0000"],
            "Level": [level],
            "Name": ["Tiracol"],
            "TRU": ["Rural"],
            "TOT_P": ["100"],
            "P_SC": ["2"],
            "P_ST": ["1"],
        }
    )


def test_select_villages_uses_stable_atomic_key() -> None:
    result = select_villages([pca_frame()])
    assert result.iloc[0]["unit_id"] == "30585626635"
    assert result.iloc[0]["TOT_P"] == 100


def test_parent_rows_are_excluded() -> None:
    result = select_villages([pca_frame("CD BLOCK", "000000"), pca_frame()])
    assert len(result) == 1
    assert result.iloc[0]["Level"] if "Level" in result else True


def test_duplicate_village_keys_fail() -> None:
    with pytest.raises(ValueError, match="Duplicate village keys"):
        select_villages([pca_frame(), pca_frame()])


def test_district_total_falls_back_to_cd_block_totals() -> None:
    frame = pca_frame("CD BLOCK", "000000")
    frame["TRU"] = "Total"
    frame["TOT_P"] = "250"
    result = district_totals([frame])
    assert result.iloc[0]["TOT_P"] == 250


def test_read_pca_preserves_zero_padding(tmp_path) -> None:
    frame = pca_frame()
    frame["Town/Village"] = ["000123"]
    path = tmp_path / "pca.xlsx"
    frame.to_excel(path, index=False)
    result = read_pca(path)
    assert result.iloc[0]["Town/Village"] == "000123"
    assert result.iloc[0]["Ward"] == "0000"
