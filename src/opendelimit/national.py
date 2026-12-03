"""All-India graph build orchestration for the isolated SHRUG research path.

This module scales the *graph* stage to every state with an unambiguous 2011
SHRUG code. It deliberately does not scale the ensemble stage: the reviewed
2026 seat table contains only proposed Lok Sabha seats, and
`configs/india_2026_draft.json` forbids deriving Assembly targets. Every generated
config therefore carries `seat_targets.ac = null` and a blocked ensemble status.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from . import india
from .ingest.shrug import build_shrug

ROOT = Path(__file__).resolve().parents[2]
SEAT_TABLE = ROOT / "configs" / "india_2026_draft.json"
BASE_SHRUG_CONFIG = ROOT / "configs" / "goa_shrug_nc.json"
CONFIG_DIR = ROOT / "configs" / "states"
REPORT_DIR = ROOT / "reports"


def load_seat_table(path: Path = SEAT_TABLE) -> dict[str, Any]:
    """Load the draft PRS-derived seat targets without deriving new ones."""
    return json.loads(path.read_text(encoding="utf-8"))


def state_config(
    state: india.State, seat_table: dict[str, Any], sources: dict[str, Any]
) -> dict[str, Any]:
    """Create one state's research config; never invent an Assembly target."""
    name = india.seat_table_name(state)
    entry = seat_table["seat_targets"]["pc"].get(name)
    if entry is None:
        raise ValueError(f"No proposed PC seat target for {name!r}")
    return {
        "schema_version": 1,
        "state": state.name,
        "slug": state.slug,
        "state_code_2011": state.code,
        "bbox": list(state.bbox),
        "census_year": 2011,
        "crs_metric": india.metric_crs(state),
        "contiguity": "rook",
        "research_use_only": True,
        "licence": "CC-BY-NC-SA-4.0",
        "commercial_use": False,
        "redistribution": "Isolated non-commercial research outputs only",
        "provider": "Development Data Lab, SHRUG v2.2 Pakora",
        "sources": sources,
        "control_totals": None,
        "control_totals_status": "NOT_SUPPLIED_FIND_OFFICIAL_2011_STATE_CONTROLS",
        "seat_targets": {"ac": None, "pc": entry["proposed_pc_seats"]},
        "target_basis": entry["target_basis"],
        "ensemble_status": "BLOCKED_NO_PROPOSED_AC_TARGET",
        "sensitive_depiction": state.sensitive,
        "note": state.note,
    }


def generate_configs(output_dir: Path = CONFIG_DIR) -> dict[str, Any]:
    """Write one config per resolvable state and return a generation report."""
    seat_table = load_seat_table()
    base = json.loads(BASE_SHRUG_CONFIG.read_text(encoding="utf-8"))
    sources = base["sources"]
    output_dir.mkdir(parents=True, exist_ok=True)
    written = []
    skipped = []
    for state in india.STATES:
        try:
            config = state_config(state, seat_table, sources)
        except ValueError as error:
            skipped.append({"state": state.name, "reason": str(error)})
            continue
        path = output_dir / f"{state.code}-{state.slug}.json"
        path.write_text(json.dumps(config, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        written.append(path.name)
    return {
        "configs_written": written,
        "skipped": skipped,
        "unresolved_seat_table_entries": [
            {"state": item.name, "reason": item.reason} for item in india.UNRESOLVED
        ],
        "ac_targets_generated": 0,
        "reason": "Reviewed bill text has no proposed Assembly seat schedule",
    }


def _status_entry(config: dict[str, Any], quality: dict[str, Any] | None) -> dict[str, Any]:
    return {
        "state": config["state"],
        "slug": config["slug"],
        "code": config["state_code_2011"],
        "pc_target": config["seat_targets"]["pc"],
        "ac_target": config["seat_targets"]["ac"],
        "control_status": quality["control_status"] if quality else "NOT_BUILT",
        "nodes": quality["graph_nodes"] if quality else None,
        "edges": quality["graph_edges"] if quality else None,
        "components": quality["connected_component_sizes"] if quality else None,
        "isolated": quality["isolated_nodes"] if quality else None,
        "statewide_acceptance_passed": (
            quality["statewide_acceptance_passed"] if quality else False
        ),
        "ensemble_status": config["ensemble_status"],
        "sensitive_depiction": config["sensitive_depiction"],
    }


def build_national(
    *,
    accept_nc_sa: bool,
    config_dir: Path = CONFIG_DIR,
    only: list[str] | None = None,
    allow_sensitive: bool = False,
    save_report: bool = True,
) -> dict[str, Any]:
    """Build each permitted state graph and write an honest national status report."""
    selected = {value.lower() for value in only} if only else None
    entries = []
    skipped = []
    built = 0
    for path in sorted(config_dir.glob("*.json")):
        config = json.loads(path.read_text(encoding="utf-8"))
        slug = config["slug"]
        if selected is not None and slug not in selected:
            continue
        if config.get("sensitive_depiction") and not allow_sensitive:
            skipped.append(
                {
                    "state": config["state"],
                    "reason": "Sensitive depiction requires human review (legal-spec section 7)",
                }
            )
            continue
        quality = build_shrug(path, accept_nc_sa=accept_nc_sa)
        built += 1
        entries.append(_status_entry(config, quality))
    report = {
        "schema_version": 1,
        "scope": "SHRUG v2.2 statewide town/village research graphs; non-commercial",
        "states_built": built,
        "states": entries,
        "skipped": skipped,
        "unresolved_seat_table_entries": [
            {"state": item.name, "reason": item.reason} for item in india.UNRESOLVED
        ],
        "ensemble_gate": "CLOSED_NATIONWIDE: no proposed Assembly seat schedule",
        "acceptance_gate": "CLOSED_NATIONWIDE: no independent 2011 state control totals supplied",
    }
    if save_report:
        REPORT_DIR.mkdir(parents=True, exist_ok=True)
        (REPORT_DIR / "national-status.json").write_text(
            json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
    return report


def main() -> None:
    """CLI entry point."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--generate-configs", action="store_true")
    parser.add_argument("--build", action="store_true")
    parser.add_argument("--accept-nc-sa", action="store_true")
    parser.add_argument("--only", nargs="*", help="state slugs to build")
    parser.add_argument("--allow-sensitive", action="store_true")
    args = parser.parse_args()
    if args.generate_configs:
        print(json.dumps(generate_configs(), indent=2, ensure_ascii=False))
    if args.build:
        print(
            json.dumps(
                build_national(
                    accept_nc_sa=args.accept_nc_sa,
                    only=args.only,
                    allow_sensitive=args.allow_sensitive,
                ),
                indent=2,
                ensure_ascii=False,
            )
        )
    if not args.generate_configs and not args.build:
        parser.error("choose --generate-configs and/or --build")


if __name__ == "__main__":
    main()
