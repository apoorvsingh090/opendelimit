# Phase 2 report — rules engine

**Date:** 2 December 2026  
**Status:** toy-state acceptance passes; real-current-constituency baseline remains pending.

## Implemented

* `Violation` and `PlanValidation` typed result objects with JSON serialisation.
* Pure AC validator: exact graph coverage, seat count/labels, population deviation, induced-subgraph contiguity, compactness geometry errors, configured Polsby–Popper warning and admin split counts.
* Compactness: Polsby–Popper, Reock (minimum enclosing circle) and convex-hull ratio, in a projected CRS.
* Nested validator: integral-multiple guard, one PC per AC, equal AC count per PC, connected PC groupings and PC population tolerance.
* SC/ST population-share reporting with legal status **UNRESOLVED**, not a fabricated PASS.
* Women's rotation explicitly post-hoc/out of scope.
* CLI for long-form CSV (`unit_id,ac_id,pc_id`) with duplicate/missing-column rejection and JSON output.

## Verification

* 35 tests pass, including hand-built toy states and CLI interchange tests.
* Ruff lint and formatting checks pass.
* Known-value compactness test: axis-aligned square Polsby–Popper = pi/4; convex-hull ratio = 1; circle would score 1 on Polsby–Popper/Reock.
* Checkerboard disconnected plan is rejected.
* Imbalanced population plan is rejected.
* Disconnected PC grouping and non-integral seat target are rejected.
* Output explicitly says `legal_certification: NOT_PROVIDED`.

## Failing tests observed and fixed

* An initial PC-contiguity toy had only one AC per PC, which cannot be disconnected by definition. Replaced with an eight-node/four-AC toy where one PC contains two disconnected AC components.
* An initial compactness assertion incorrectly treated a square as Polsby–Popper 1; corrected to pi/4. The docstring now states the circle and square reference values.

## Acceptance decision

Toy-state acceptance **passes**. The requested current-constituency sanity baseline is **not complete**. Public community AC geometry exists, but an exact 2011 village-to-current-AC crosswalk and reusable Goa PC geometry were not acquired; assigning villages by maximum overlap would create an approximation and many empty urban ACs because 62.17% of population is absent from the graph. That would not be an honest current-plan baseline. It is recorded as OI-008 rather than presented as one.

Phase 2's pure engine can now be used by Phase 3, but no real Goa ensemble should be labelled valid until Phase 1's statewide data blockers are resolved.

## Current verification note

The 35-test figure above records the Phase 2 milestone. After the Phase 3 ensemble tests and SHRUG integration tests were added, the current repository verification is **50 passed**.
