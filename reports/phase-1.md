# Phase 1 report — data pipeline

**Date:** 2 December 2026  
**Status:** rural-scope pipeline passes tests; **Phase 1 acceptance NOT complete**.

## Changed

* Added pinned Python dependencies and a one-command ingest CLI.
* Added atomic, SHA-256-verified downloads for five Census/DataMeet files and the North Goa DCHB control.
* Implemented zero-padded PCA parsing, village leaf selection, exact identifier joins and coverage reporting.
* Implemented polygon validation, metric projection, rook/queen adjacency and assignment-contiguity checks.
* Generated Parquet unit/adjacency tables, GeoJSON, graph JSON, quality report and manifest.
* Added toy tests for joins, duplicate IDs, ambiguous crosswalks, point contacts, islands, invalid geometry and contiguity.

## Failing output observed and fixed

1. Initial PCA schema check failed because North Goa uses `CD Block`, not `Sub District`. Fixed by treating CD-block and sub-district codes as distinct dimensions and using state+district+village as the atomic key.
2. Initial attribute join failed on a duplicate 2001 code. Investigation showed six 2011 outgrowths share one source polygon. The pipeline now excludes that ambiguous polygon from assignment and records the exclusion.
3. Initial join returned zero matches because the North PCA CD-block code was incorrectly used as a Census sub-district code. Fixed with the canonical atomic key; no fuzzy name matching.
4. Initial district-total fallback omitted outgrowth rows. Fixed the subtotal calculation, then discovered a larger source issue: the North CD-block PCA file excludes municipal councils and totals 702,122 versus the official 818,008. Added a pinned DCHB control and explicit discrepancy reporting.
5. Three initial tests failed (string numeric fixture values and a malformed duplicate-node fixture). Fixed the parser's numeric coercion and the fixture; all tests now pass.

## Verified

* 21 tests pass; Ruff lint and format checks pass.
* 333 usable matched village polygons; no invalid matched geometry.
* 731 rook edges; seven components including four isolated nodes.
* 551,731 village population matched (100% of selected village population).
* State coverage is only **37.83%**; 906,814 people lack graph geometry.
* Official district controls sum to 1,458,545.
* Source and output checksums are recorded.

## Acceptance decision

The acceptance requirement “one command builds the MVP state's graph; match rate reported; unit tests for joins and contiguity” is technically met **only for the declared rural scope**. The mission requires a state graph, and a graph omitting 62.17% of the population and containing seven components cannot be called the Goa MVP graph. Phase 1 remains incomplete.

## Blockers / next inputs

* **OI-004:** licensed 2011-compatible Goa urban ward/municipal polygons with exact Census keys. This is the material data blocker.
* **OI-006:** review island/digitisation components before ensemble generation.
* **Publication review (non-blocking):** public Census access is verified; confirm attribution wording and ODbL obligations before public derived-data release. Neither prevents further research or pipeline development.

A SHRUG fallback is not silently substituted because its NonCommercial licence conflicts with the project's default redistribution. See [data quality](data-quality-goa.md) and [provenance](../data/PROVENANCE.md).

## Upload review and current verification

The separately supplied `opendelimit-phase-1-report.md` describes a Haryana subdistrict-level MVP with 74 units and calls Phase 1 complete for that scope. No Haryana subdistrict pipeline or configuration exists in the current repository. It is an older design snapshot, not evidence that the current Goa statewide acceptance passed.

The current repository has 50 passing tests across Phases 1–3. The permissive Goa build remains rural-only (37.83% population coverage). The approved SHRUG research adapter reaches 100% population coverage but retains three isolated units; Phase 3 preflight additionally blocks on four oversized whole towns. Neither path supports the uploaded report's unqualified completion claim.
