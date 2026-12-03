"""Tests for audit/validator plan interchange."""

from __future__ import annotations

import pandas as pd
import pytest

from opendelimit.rules.validate import read_plan


def test_read_plan_preserves_string_ids(tmp_path) -> None:
    path = tmp_path / "plan.csv"
    pd.DataFrame({"unit_id": ["001"], "ac_id": [0], "pc_id": [0]}).to_csv(path, index=False)
    result = read_plan(path)
    assert result.iloc[0]["unit_id"] == "001"


def test_duplicate_plan_units_fail(tmp_path) -> None:
    path = tmp_path / "plan.csv"
    pd.DataFrame({"unit_id": ["001", "001"], "ac_id": [0, 1], "pc_id": [0, 0]}).to_csv(
        path, index=False
    )
    with pytest.raises(ValueError, match="exactly once"):
        read_plan(path)


def test_missing_plan_columns_fail(tmp_path) -> None:
    path = tmp_path / "plan.csv"
    pd.DataFrame({"unit_id": ["001"]}).to_csv(path, index=False)
    with pytest.raises(ValueError, match="requires columns"):
        read_plan(path)
