# Defect fixes applied to the phase0-3 snapshot

Base: `opendelimit-phase0-3 (1).zip`. These fix the five defects raised in
`opendelimit-review.md` (which reviewed `phase0-2 (1).zip`) and still present in
the newer snapshot. One nit from the same review is also corrected.

| # | Defect | Fix | Files |
|---|---|---|---|
| 1 | `pyogrio` used by `ingest/shrug.py` but not declared | Added `pyogrio==0.10.0` to `dependencies` | `pyproject.toml` |
| 2 | Live-download integration test ungated in CI | Marked `network`, skipped unless `OPENDELIMIT_NETWORK_TESTS=1`; marker declared in pytest config; opt-in command documented | `tests/test_build_integration.py`, `pyproject.toml`, `README.md` |
| 3 | GeoJSON written in EPSG:32643, violating RFC 7946 | Write WGS84 and let consumers reproject to `crs_metric` (both the DataMeet and SHRUG outputs) | `src/opendelimit/ingest/build.py`, `src/opendelimit/ingest/shrug.py` |
| 4 | Population columns land as float64 in parquet | Cast `TOT_P`, `P_SC`, `P_ST` to nullable `Int64` before writing | `src/opendelimit/ingest/build.py` |
| 5 | ODbL geometry committed with no attribution/notice | Added attribution with source, licence, changes and share-alike status; linked from README and PROVENANCE; OI-005 remains OPEN | `data/ATTRIBUTION.md` (new), `README.md`, `data/PROVENANCE.md` |
| Nit | README validate example pointed at nonexistent `data/processed/plan.csv` | Changed to a generic `--plan path/to/plan.csv` | `README.md` |

## Verification

* `ruff check` — pass.
* `ruff format --check` — pass.
* Full Goa rebuild with the fixed code — succeeded; `statewide_acceptance_passed`
  is still `false` (rural-only, as reported). All six pinned sources verified
  against their SHA-256 hashes.
* Regenerated `village_polygons.geojson` reads back as **EPSG:4326** with 333
  features (RFC 7946 now satisfied).
* Regenerated `units.parquet` has `Int64` dtype for `TOT_P`, `P_SC`, `P_ST`
  (333 rows, no nulls); the `manifest.json` checksums match the regenerated
  files.
* `pytest -q` on the **fixed** snapshot: **48 passed, 2 skipped in 5.51s**. The
  two skips are the now opt-in live-download test and the uncached SHRUG
  integration test.
* `pytest -q` on the **unmodified** `phase0-3 (1)` snapshot in the same
  environment: **49 passed, 1 skipped in 56.40s** — the extra pass is the live
  download test, whose runtime dominates the suite. The reports' "50 passed"
  figure is therefore one higher than what this snapshot actually collects
  (50 tests total); gating the network test accounts exactly for 49 → 48.
* Run the gated test deliberately with
  `OPENDELIMIT_NETWORK_TESTS=1 pytest -m network tests/test_build_integration.py`.

## Not changed

No legal status, seat target, tolerance, adjacency rule or acceptance gate was
changed. The rural-only coverage gap, the three/four isolate reviews, the Phase 3
oversized-town preflight block and OI-001/OI-005 remain exactly as reported. This
is a defect fix, not a relaxation of any honesty constraint.
