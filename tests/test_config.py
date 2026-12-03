"""Configuration-level legal and hierarchy guards."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def test_prs_seat_table_total_is_transcribed() -> None:
    config = json.loads((ROOT / "configs" / "india_2026_draft.json").read_text())
    seats = config["seat_targets"]["pc"]
    assert len(seats) == 36
    assert sum(row["proposed_pc_seats"] for row in seats.values()) == 824
    assert seats["Goa"]["proposed_pc_seats"] == 3


def test_goa_hierarchy_is_integral_and_status_is_draft() -> None:
    config = json.loads((ROOT / "configs" / "goa_2011.json").read_text())
    assert config["seat_targets"]["ac"] % config["seat_targets"]["pc"] == 0
    assert config["seat_targets"]["ac"] / config["seat_targets"]["pc"] == 20
    assert config["legal_status"] == "draft"
    assert config["seat_targets"]["ac_target_status"] == "derived_planning_target"


def test_population_tolerance_is_explicitly_an_assumption() -> None:
    config = json.loads((ROOT / "configs" / "goa_2011.json").read_text())
    assert config["population_tolerance"] == pytest.approx(0.10)
    assert "not statutory" in config["tolerance_basis"]
