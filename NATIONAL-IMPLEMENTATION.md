# All-India implementation note

Applied on top of the defect-fixed `phase0-3 (1)` snapshot. See
`docs/NATIONAL-SCOPE.md` for scope and blockers.

## Code added / changed

| Area | Change |
|---|---|
| `src/opendelimit/india.py` (new) | Registry of 35 2011-coded states/UTs with bbox, central longitude, UTM CRS and sensitive-depiction flags; explicit `UNRESOLVED` entries for Telangana, Ladakh and the combined D&D UT. |
| `src/opendelimit/ingest/shrug.py` | State code, bbox and metric CRS now come from config; `read_state_polygons` replaces the Goa-only bbox; outputs go to `data/processed_shrug_nc/<slug>/`; control totals are optional but their absence is reported and blocks acceptance. |
| `src/opendelimit/national.py` (new) | Config generator and build orchestrator; generates 33 resolvable state configs; skips sensitive states unless `--allow-sensitive`; writes `reports/national-status.json`. |
| `configs/states/*.json` (generated) | 33 per-state SHRUG configs with `seat_targets.ac = null` and `ensemble_status = BLOCKED_NO_PROPOSED_AC_TARGET`. |
| `tests/test_national.py` (new) | Registry, CRS, unresolved-seat-table, config-generation and fail-closed tests. |
| `pyproject.toml` | Added `opendelimit-national` entry point. |
| `docs/NATIONAL-SCOPE.md` (new) | Scope, blockers, commands and licence posture. |

## Verification

* `pytest -q`: **57 passed, 2 skipped** (50 original + 7 national tests; the two
  skips are the opt-in network build and the uncached SHRUG integration test).
* `ruff check` and `ruff format --check`: pass.
* `--generate-configs`: 33 configs written; 2 states skipped for lack of a
  separate seat-table target; 3 seat-table entries recorded as UNRESOLVED;
  `ac_targets_generated: 0`.

## What is deliberately not done

* No Assembly seat targets were derived or invented. The reviewed Bill text has
  no proposed Assembly schedule and `india_2026_draft.json` forbids arithmetic
  derivation. Every generated config has `ac: null`.
* No Indian state is marked statewide-accepted without independent 2011
  population/SC/ST control totals. Generated configs carry
  `control_totals: null` and `NOT_SUPPLIED_FIND_OFFICIAL_2011_STATE_CONTROLS`.
* No adjacency repair, ferry edge, area-based population imputation or ward
  split was introduced to make states fit the ±10% AC band.
* Sensitive depictions remain gated behind explicit human review.

## Licence note

The maintainer elected to proceed with the public SHRUG data. The CC BY-NC-SA
flag, `--accept-nc-sa` gate and isolated output directory are retained; this
implementation does not assert legal clearance.
