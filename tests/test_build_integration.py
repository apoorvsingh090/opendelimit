"""End-to-end smoke test against pinned public sources (network if uncached)."""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from opendelimit.ingest.build import build

ROOT = Path(__file__).resolve().parents[1]
NETWORK_TESTS_ENABLED = os.environ.get("OPENDELIMIT_NETWORK_TESTS") == "1"


@pytest.mark.network
@pytest.mark.skipif(
    not NETWORK_TESTS_ENABLED,
    reason="live downloads are opt-in: set OPENDELIMIT_NETWORK_TESTS=1 (or cache data/raw/)",
)
def test_goa_build_reports_real_coverage_gap() -> None:
    quality = build(ROOT / "configs" / "goa_2011.json")
    assert quality["graph_nodes"] > 300
    assert quality["village_coverage"]["village_population_match_rate"] == 1.0
    assert quality["village_coverage"]["state_population_match_rate"] < 1.0
    assert not quality["statewide_acceptance_passed"]
    assert quality["village_coverage"]["state_population_without_graph_geometry"] > 0
    manifest = json.loads((ROOT / "data" / "processed" / "manifest.json").read_text())
    assert len(manifest["sources"]) == 6
    assert all(len(source["sha256"]) == 64 for source in manifest["sources"])
