# OpenDelimit

**Independent, non-partisan, reproducible constituency-ensemble research. This is not an official delimitation and has no legal authority.**

OpenDelimit assembles public Census population/geography, encodes draft delimitation rules as machine-checkable constraints, generates population-balanced compact Lok Sabha/Assembly ensemble plans, and audits proposed plans against those ensembles.

> **Research snapshot: 2 December 2026.** The 2026 Bills reviewed are introduced/Lok-Sabha-passed texts, not verified enacted/commenced law. See [the legal specification](docs/legal-spec.md). Boundary depictions must follow official Indian depictions and receive human review; community polygons are best-fit, not official boundaries.

## Current status

| Phase | Status |
|---|---|
| 0 — Research and design | Written; final-law verification open |
| 1 — Data pipeline | Permissive rural path + isolated SHRUG research path; SHRUG reaches 100% population but has 3 isolated units |
| 2 — Rules engine | Pure validators + toy tests pass; real-current baseline pending |
| 3 — ReCom ensemble | Pipeline implemented; real Goa run blocked at preflight, no plans generated |
| 4 — Audit tool | Planned |
| 5 — Dashboard/docs | Planned |
| 6 — Scale | Graph stage generalised to all 2011-coded states/UTs; ensemble stage blocked nationwide (no proposed Assembly seat schedule) |

See [reports](reports/) and [issues](docs/ISSUES.md). The project never calls a phase complete when its acceptance criteria fail.

## Reproduce the Goa rural graph

Python 3.11+:

```bash
python -m venv .venv
. .venv/bin/activate
pip install -e '.[dev]'
python -m opendelimit.ingest.build --config configs/goa_2011.json
python -m opendelimit.rules.validate --config configs/goa_2011.json --plan path/to/plan.csv
pytest
```

The end-to-end build test is **opt-in**: it downloads pinned public sources live
unless `data/raw/` is already cached, so it is skipped by default to keep CI
independent of censusindia.gov.in availability. Run it deliberately with
`OPENDELIMIT_NETWORK_TESTS=1 pytest -m network tests/test_build_integration.py`.

The default build downloads pinned public source files into `data/raw/`, checks SHA-256, writes processed tables and an auditable match-rate report. Large raw files are not committed. The default DataMeet graph is explicitly **rural-only**: 551,731 of Goa's 1,458,545 people (37.83%) are represented. See the [data-quality report](reports/data-quality-goa.md).

An approved, **default-off SHRUG non-commercial research adapter** reaches 389 statewide town/village units and 100% population coverage. It requires explicit acceptance and writes isolated, Git-ignored outputs:

```bash
python -m opendelimit.ingest.shrug --accept-nc-sa
```

SHRUG is **CC BY-NC-SA 4.0**, not part of the permissive release. See [SHRUG research terms](docs/SHRUG-RESEARCH.md). Three isolated graph units still require topology review.

## Principles

* **Neutrality:** no party, election, religion or non-required caste data in map generation. Election analysis, if later added, is opt-in and separate.
* **Reproducibility:** pinned dependencies, fixed seeds, source/output checksums, one-command builds.
* **Honesty:** report match rates, topology gaps and approximations. Never fabricate missing wards, citations or legal status.
* **Provenance:** source, URL, date, licence and transformations in [data/PROVENANCE.md](data/PROVENANCE.md).
* **Config over constants:** census year, seat targets, tolerances, metrics and weights live in configuration.

## Data and licences

Code is MIT-licensed. Data are governed by their own licences. DataMeet village geometry is **ODbL 1.0**; SHRUG is **CC BY-NC-SA 4.0** and is excluded from the default pipeline. Census/LGD reuse terms require further review before a public derived-data release. Attribution and licence notices are in [data/ATTRIBUTION.md](data/ATTRIBUTION.md); the ODbL share-alike distribution decision (OI-005) remains open. See provenance for sources, checksums and blockers.

## Documentation

* [Legal specification and OPEN QUESTIONS](docs/legal-spec.md)
* [Technical design and risks](docs/design.md)
* [Decision log](docs/DECISIONS.md)
* [Data provenance](data/PROVENANCE.md) and [attribution notices](data/ATTRIBUTION.md)
* [Issues and blockers](docs/ISSUES.md)
* [Phase 0 report](reports/phase-0.md)
* [Phase 1 report](reports/phase-1.md) and [Goa data quality](reports/data-quality-goa.md)
* [Phase 2 report](reports/phase-2.md)
* [SHRUG non-commercial research adapter](docs/SHRUG-RESEARCH.md)
* [All-India scope, blockers and commands](docs/NATIONAL-SCOPE.md)

## Governance

This repository is a public technical reference, not a representative body. Maintainers must disclose conflicts, keep legal claims tied to primary text, separate generation from partisan analysis, and submit sensitive boundary depictions to human review. Contributions are welcome under the code of conduct; no contributor may present an ensemble output as an official proposal.

### Phase 3 ensemble command (research scope)

The sampler is pinned in the optional `ensemble` extra:

```bash
python -m pip install -e '.[ensemble]'
PYTHONPATH=src python -m opendelimit.ensemble.generate \
  --graph data/processed_shrug_nc/graph.json \
  --config configs/goa_shrug_ensemble.json \
  --output data/processed_shrug_nc/ensemble --accept-nc-sa
```

**Current result: BLOCKED at preflight, no plans generated.** Four whole town units exceed the entire ±10% AC population band, and three isolated units remain under topology review. A reviewed 2011 ward population–geometry crosswalk is required before splitting towns. See `reports/phase-3.md`. The command intentionally exits nonzero instead of relaxing constraints or imputing ward populations.
