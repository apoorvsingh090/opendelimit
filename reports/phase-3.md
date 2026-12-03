# Phase 3 — Ensemble generation: blocked at preflight

## Implemented

- Deterministic connected AC seed heuristic with explicit failure rather than constraint relaxation.
- Exact-size connected PC partition search with population checks and bounded search.
- Optional GerryChain 0.3.2 ReCom sampler, pinned as the `ensemble` extra.
- Assignment-vector Parquet output design, PC membership sidecar, SHA-256 manifest, metric distributions and descriptive ESS.
- Necessary-condition preflight and fail-closed non-commercial output isolation.
- Toy tests cover oversized units, isolation, determinism, nesting, ReCom, deduplication and ESS.

## Real Goa preflight

Run:

```bash
PYTHONPATH=src python -m opendelimit.ensemble.generate \
  --graph data/processed_shrug_nc/graph.json \
  --config configs/goa_shrug_ensemble.json \
  --output data/processed_shrug_nc/ensemble --accept-nc-sa
```

The command exits with status 2 and writes only `preflight.json`. It does **not** write plans.

| Check | Result |
|---|---:|
| Atomic units | 389 |
| State population | 1,458,545 |
| Ideal AC population | 24,309.083 |
| ±10% feasible AC band | 21,878.175–26,739.992 |
| Whole units above upper bound | 4 |
| Their populations | 94,393; 87,650; 78,508; 39,989 |
| Connected component sizes | 386, 1, 1, 1 |

The whole units are town IDs `803248`, `803249`, `803243` and `803242`. Since a constituency is a union of atomic units, any AC containing one of these units exceeds the upper bound. This is a simple infeasibility certificate for the current graph and tolerance.

## Why no 1,000-plan claim

Census ward population tables alone do not supply ward geometry, and the reviewed public town polygons do not supply ward population. Splitting a town geometrically and allocating its total by area would violate ADR-007. Relaxing ±10% would change the design. Therefore zero valid statewide plans were generated and Phase 3 acceptance is **NOT PASSED**.

The isolated-unit review also remains a hard blocker: no island/transport exception has been approved, and no adjacency repair was applied.

## Acceptance status

- **Preflight implementation:** PASS on toy tests and real fail-closed input.
- **Seed and PC grouping:** PASS on toy tests; real input not attempted after preflight block.
- **ReCom runtime:** toy chain PASS; real benchmark blocked.
- **≥1,000 valid statewide plans:** NOT RUN / NOT PASSED.
- **Mixing, ESS adequacy, multi-chain convergence:** NOT ASSESSED on real plans.
- **Current-constituency baseline comparison:** still blocked by OI-008.

## Verification

- `pytest -q`: **50 passed** (including one child-process ReCom chain test).
- Ruff lint and format checks: PASS.
- Real Goa ensemble preflight: **BLOCKED as intended**, no plan files written.
- SHRUG cached build: full population reconciliation PASS; memory-bounded streaming and verified local polygon cache used.
