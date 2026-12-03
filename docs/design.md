# OpenDelimit technical design — Phase 0

## 1. Scope and deliverables

OpenDelimit is an independent, non-partisan civic reference. It builds population-balanced, compact, nested **counterfactual** constituency ensembles from public data, and scores a submitted plan against those ensembles. It does not draw an official boundary, predict an election, or certify compliance with law. The code is MIT-licensed; data licences are recorded separately and are not relicensed by the code licence.

A complete run is:

```bash
python -m opendelimit.ingest.build --config configs/goa_2011.json
python -m opendelimit.rules.validate --config configs/goa_2011.json
python -m opendelimit.ensemble.generate --config configs/goa_2011.json
python -m opendelimit.audit.score --plan data/processed/plan.csv
python -m pytest
```

Individual command interfaces are introduced with their phase; unimplemented modules fail with a clear message rather than silently succeeding.

## 2. Architecture and units

```text
configs/      census year, seat targets, tolerances, metrics, weights, source pins
data/raw/     ignored downloads; one-command fetch with SHA-256 verification
data/processed/ tracked small tables; large assignment vectors ignored unless released
src/opendelimit/
  ingest/     fetch, parse, ID normalisation, joins, quality report
  geo/       projections, validity repair, adjacency, contiguity, geometry metrics
  rules/     pure validators and scorecard primitives
  seed/      initial whole-unit partitions and constrained repair
  ensemble/  ReCom chains, diagnostics, compact plan storage
  audit/     CSV/GeoJSON input, ensemble percentiles, violations, map data
  viz/       static MapLibre viewer and histogram assets
tests/       toy geometries, hand plans, integration/smoke tests
docs/        legal spec, provenance, decisions, issues, phase reports
notebooks/   optional exploration; never a reproducibility dependency
```

### Atomic unit

The MVP atomic graph unit is an inhabited **Census 2011 village** where a licensed polygon exists. Each node has immutable IDs (state, district, sub-district, village), total population, and SC/ST population. Urban wards are distinct nodes, never merged into an invented “village polygon.” Parent totals are excluded to avoid double counting.

A town/ward polygon must map to the exact Census 2011 town-village + ward key. Name-only matching is prohibited. For the village MVP, the atomic key is state + district + village (11 digits): North Goa's PCA supplies CD-block codes rather than sub-district codes, so including sub-district in the key would cause false non-matches. DataMeet's 2011 sub-district code is retained separately for reporting. Population joins are exact-key left joins, followed by a quality report. Unmatched population is never spatially allocated by area or centroid.

### Hierarchy

District and sub-district polygons/attributes are carried as reporting dimensions. They do not replace atomic units in the graph. Seeds prefer whole sub-districts, descending to villages only to resolve balance. District and sub-district split counts are recorded for every plan. Goa has only two districts; sub-district splits are the more informative MVP diagnostic.

## 3. Population and geometry handling

* Parse PCA Excel as strings, preserving leading zeroes in codes.
* Use `Level == VILLAGE` for rural village population; town/ward adapters are explicit and tested separately. Reject parent rows (`CD BLOCK`, `DISTRICT`, `SUB-DISTRICT`, town aggregate rows).
* Join Goa village polygons to Census village keys through the DataMeet attribute table, which includes 2011 and 2001 codes and names. Geometry records without an inhabited Census key remain in the quality audit but not the population graph.
* Reject empty, null and non-polygonal geometries. Record invalid inputs; optionally repair with a documented zero-buffer operation only if enabled in config. No silent topology change.
* Project to an appropriate metric CRS before adjacency/area/compactness calculations. Goa uses EPSG:32643 (WGS 84 / UTM zone 43N); verify zone against state extent for other states.
* **Rook adjacency:** shared boundary segment with positive length. This is the default. **Queen adjacency:** any intersection, including point contacts, and is separately configurable. A geometric intersection is not evidence of a road or ferry connection.
* Multipart polygons remain one atomic unit only if the input source treats them as one village. Their components and connectivity are reported.
* Islands without shared-boundary neighbours are reported as isolated. No artificial ferry edges are added. A plan containing an isolated component fails contiguity unless the configuration explicitly defines a documented island exception.

## 4. Legal rules versus modelling assumptions

`rules/` has no network or random dependency. Functions accept a graph/assignment and configuration, return typed violation objects, and never mutate inputs.

Draft textual rules include PC/AC totals, single-member units, full partition and AC-in-PC nesting. Modelling constraints include ±10% population tolerance (default), rook contiguity, minimum Polsby–Popper (default 0.20, an assumption) and maximum admin-unit splits (default unlimited until a justified value is chosen). Compactness is also reported as Reock and convex-hull ratio. No statutory status is attached to these defaults.

The integral-multiple rule is checked before chain execution. Incompatible state configurations fail closed. SC/ST checks report configured reservation counts, total and proportion per constituency, spatial separation of SC seats and ST share ranking; a legal PASS is not emitted without a specified threshold. Women's rotation is post-hoc and outside the MVP boundary objective.

## 5. Hierarchical nesting and integral-multiple design

**Chosen approach: generate ACs first, then group exactly `ac_seats / pc_seats` contiguous ACs into each PC.** For Goa, 60 ACs become 3 groups of 20. This guarantees the integral-multiple and nesting constraints by construction, provided the PC grouping remains connected.

A PC is a connected union of whole ACs. Its population is the sum of its ACs; its population deviation is measured independently against the PC ideal. ReCom on the AC graph uses population/compactness/admin penalties. A second deterministic/repair search groups ACs under PC population tolerance. The grouping is fixed during each AC chain to prevent accidental non-nesting. Alternative joint-level ReCom is rejected for the MVP because it complicates exact nesting diagnostics and repair.

**Trade-off:** requiring exactly 20 ACs per PC can prevent globally optimal PC balance when ACs have unequal populations. The audit reports this limitation; the generator never silently permits unequal group sizes. Joint hierarchical generation is a Phase 6 research option if this restriction proves binding.

## 6. Seeding and ensemble engine

1. Start from whole sub-district units where their population approximates the AC ideal.
2. Descend to villages and greedily attach whole nodes to satisfy population tolerance and connectivity.
3. Repair disconnected or imbalanced districts with deterministic local moves; never move a fraction of a village.
4. Save seed assignment and validation report.
5. Run GerryChain `ReCom` chains with pinned GerryChain, NetworkX and GeoPandas versions. Population is an updater; the proposal score uses configured population and compactness terms.
6. Thinning and burn-in are configuration values. Acceptance rate is logged. Effective sample size uses autocorrelation of predeclared metrics; if the chain is too short for a reliable ESS, report NA rather than a reassuring number.
7. Plans are stored as one row per plan and one column per atomic unit (assignment vectors) in Parquet, with a JSON metadata sidecar containing seed, config hash, graph hash, library versions and checksums.

ReCom is preferred over custom ML. Seeds may use OR-Tools CP-SAT for repair if greedy seeding cannot meet hard constraints; no OR-Tools dependency is added until that need is demonstrated.

## 7. Audit scoring

Input: CSV with `unit_id,pc_id,ac_id` (long form) or GeoJSON with constituency properties. Validate unit coverage and duplicates before scoring. Missing units are not inferred.

Output: violations, population table, compactness table, admin split counts, nesting/integral-multiple status, and ensemble percentile for each predeclared metric. A percentile is descriptive, not a legal conclusion. The scorecard includes sample size and effective sample size.

Optional partisan fairness lives in a separate namespace and is disabled by default. It requires an explicit `--enable-partisan-analysis` flag, provenance-checked election data and a warning. Generation and the base audit never import it.

## 8. Reproducibility and provenance

Python 3.11+; dependencies pinned in `pyproject.toml`; CI runs Ruff and pytest. Random seeds are fixed. Every source record has publisher, URL, access date, version, licence, SHA-256, transformation and known limitations. Raw files are ignored and rebuilt by the ingest command. `data/PROVENANCE.md` is the human-readable ledger; `data/processed/manifest.json` records output hashes.

The current legal/data snapshot is dated, not live. A future census requires changing the source configuration and parsing adapter, not rewriting objective constants.

## 9. Quality acceptance gates

* **Join quality:** report record counts, matched records, matched population and unmatched population by residence/level. Statewide coverage is explicit; a rural-only graph cannot be labelled a Goa statewide graph.
* **Sum checks:** selected leaf populations must equal district total population; fail on unexplained discrepancy.
* **Graph tests:** toy shared-edge, point-touch, island, enclave, duplicate-key, invalid-geometry and disconnected-plan cases.
* **Baseline:** validate the current 2008-delimited constituencies where legally reusable geometry is obtained. Absence is a documented gap, not a fabricated baseline.
* **Ensemble:** at least 1,000 valid Goa plans meeting every configured hard constraint; no “valid” label if the graph omits urban population. Report metric distributions and ESS.
* **Audit:** synthetic outlier must be flagged relative to the ensemble, with percentile and violation explanation.

## 10. MVP state and risk register

**Goa** is selected: 402 village geometry features, two districts, manageable graph size, proposed 3 PCs (PRS table), derived 60 ACs and a clean 20-ACs-per-PC hierarchy. Rural PCA population is 551,731; official district controls total 1,458,545. Village geometry therefore represents only 37.83% of state population. The North Goa CD-block PCA file also omits municipal councils (702,122 versus the DCHB control of 818,008), so an independently pinned DCHB control is mandatory. These are material gaps.

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Village geometry is not official Census boundary | High | High | Label best-fit; no official claim; record source and geometry counts |
| Urban wards absent | High | Critical | Statewide acceptance blocked; obtain licensed ward polygons or separate research-only SHRUG route |
| Draft Bills change before commencement | High | High | Pin text checksum/status; re-review Gazette Act |
| Population double counting | Medium | Critical | Explicit leaf-level selection and district-sum tests |
| Topology gaps from independent digitisation | Medium | High | Rook graph quality report; manual review queue |
| Small-state AC-to-PC rigidity | Medium | Medium | Exactly 20 ACs per PC; report PC imbalance; revisit hierarchy if binding |
| Compactness favours particular geography | High | Medium | Multiple metrics; ensemble percentiles; neutral weights |
| Licence incompatibility | High | High | SHRUG excluded by default; ODbL attribution/share-alike review |
| Sensitive border depiction | Medium | Critical | Official source and human review gate |
| Chain mixing overstated | Medium | High | Burn-in/thinning, ESS, independent seeds; report NA when unreliable |

## 11. Scale path (Phase 6 preview)

Largest states require graph partitioning, compact vector storage, parallel independent chains and warped/whole-unit seeding rather than a monolithic solver. Urban wards require a separate geometry adapter and explicit population-key tests. State-specific legal exceptions and seat tables must be reviewed before enabling a config. Contributors needed: geospatial engineers, census-data librarians, optimisation/MCMC researchers, legal researchers, accessibility/front-end engineers and community governance reviewers.
