"""Tests for all-India state registry and fail-closed national orchestration."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from opendelimit import india
from opendelimit.national import build_national, generate_configs, load_seat_table, state_config

ROOT = Path(__file__).resolve().parents[1]


def test_registry_codes_are_unique_and_zero_padded() -> None:
    codes = [state.code for state in india.STATES]
    assert len(codes) == len(set(codes))
    assert all(len(code) == 2 and code.isdigit() for code in codes)


def test_state_slugs_are_unique() -> None:
    slugs = [state.slug for state in india.STATES]
    assert len(slugs) == len(set(slugs))


def test_metric_crs_uses_state_longitude() -> None:
    assert india.metric_crs(india.BY_CODE["30"]) == "EPSG:32643"
    assert india.metric_crs(india.BY_CODE["19"]) == "EPSG:32645"
    assert india.utm_zone(73.4) == 43


def test_unresolved_entries_are_explicit() -> None:
    names = {item.name for item in india.UNRESOLVED}
    assert {"Telangana", "Ladakh", "Dadra & Nagar Haveli and Daman & Diu"} <= names
    for item in india.UNRESOLVED:
        assert item.reason


def test_sensitive_states_require_human_review() -> None:
    sensitive = {state.name for state in india.STATES if state.sensitive}
    assert {"Jammu & Kashmir", "Arunachal Pradesh"} <= sensitive


def test_state_config_has_no_derived_ac_target() -> None:
    seat_table = load_seat_table()
    base = json.loads((ROOT / "configs" / "goa_shrug_nc.json").read_text())
    config = state_config(india.BY_CODE["30"], seat_table, base["sources"])
    assert config["seat_targets"] == {"ac": None, "pc": 3}
    assert config["ensemble_status"] == "BLOCKED_NO_PROPOSED_AC_TARGET"
    assert config["control_totals"] is None
    assert config["control_totals_status"].startswith("NOT_SUPPLIED")
    assert config["crs_metric"] == "EPSG:32643"
    assert config["bbox"] == list(india.BY_CODE["30"].bbox)


def test_state_config_rejects_unresolvable_name() -> None:
    seat_table = load_seat_table()
    base = json.loads((ROOT / "configs" / "goa_shrug_nc.json").read_text())
    with pytest.raises(ValueError, match="No proposed PC seat target"):
        state_config(
            india.State("Fake", "99", "fake", (0, 0, 1, 1), 0.5),
            seat_table,
            base["sources"],
        )


def test_build_national_skips_sensitive_states_by_default(tmp_path: Path) -> None:
    config_dir = tmp_path / "configs"
    config_dir.mkdir()
    config = {
        "state": "Jammu & Kashmir",
        "slug": "jammu_and_kashmir",
        "state_code_2011": "01",
        "seat_targets": {"ac": None, "pc": 2},
        "ensemble_status": "BLOCKED_NO_PROPOSED_AC_TARGET",
        "sensitive_depiction": True,
    }
    (config_dir / "01.json").write_text(json.dumps(config))
    report = build_national(
        accept_nc_sa=True, config_dir=config_dir, save_report=False
    )
    assert report["states_built"] == 0
    assert report["skipped"][0]["state"] == "Jammu & Kashmir"
    assert "Sensitive depiction" in report["skipped"][0]["reason"]


def test_generate_configs_writes_only_resolvable_states(tmp_path: Path) -> None:
    report = generate_configs(tmp_path)
    written = list(tmp_path.glob("*.json"))
    assert written
    assert len(written) == len(report["configs_written"])
    assert report["ac_targets_generated"] == 0
    assert report["skipped"]
    for path in written:
        config = json.loads(path.read_text())
        assert config["seat_targets"]["ac"] is None
        assert config["seat_targets"]["pc"] > 0
        assert config["control_totals"] is None
