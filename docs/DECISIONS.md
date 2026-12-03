# Architecture decision records

## ADR-001 — Use the November 2026 replacement Bills (2 Dec 2026)

**Decision:** Encode the Constitution (132nd), Delimitation (Second), and UT Laws (Amendment) Second Bills, not the withdrawn April Delimitation/UT Bills.

**Alternatives:** Use the April Bills because their wording is simpler; use PRS summary alone.

**Reason:** PRS records the April Bills as withdrawn and the November package as introduced/passed by Lok Sabha. D2 s.2(e) also uses a different census cut-off from the withdrawn Bill. Summary-only implementation would lose clause-level distinctions.

## ADR-002 — Keep the legal configuration draft (2 Dec 2026)

**Decision:** Mark all 2026 rules and seat targets draft until final Gazette Act/commencement text is checked.

**Alternatives:** Treat Lok Sabha passage as enactment; rely on contemporary news.

**Reason:** Passage in one House is not assent or commencement. Both constitutional and procedural commencement dates affect the census reference.

## ADR-003 — Goa MVP (2 Dec 2026)

**Decision:** Use Goa with proposed 3 PCs and a derived planning target of 60 ACs.

**Alternatives:** Chhattisgarh; Uttar Pradesh.

**Reason:** Manageable village graph, two districts, clean 20-AC-per-PC hierarchy. Chhattisgarh is fallback if Goa polygon coverage fails; UP is too large for debugging basic correctness.

## ADR-004 — Exclude SHRUG from default pipeline (2 Dec 2026)

**Decision:** Do not ingest CC BY-NC-SA SHRUG data into a permissively licensed default release.

**Alternatives:** Ingest and label non-commercial; relicense whole project.

**Reason:** NonCommercial conflicts with a general open-source redistribution and with potential civic/commercial reuse. Explicit exclusion is safer than ambiguous downstream rights. A segregated research-only adapter remains an option.

## ADR-005 — AC-first hierarchical generation (2 Dec 2026)

**Decision:** Generate 60 contiguous balanced ACs, then group exactly 20 ACs per PC.

**Alternatives:** Joint PC/AC ReCom; generate PCs then split.

**Reason:** Nesting and integral-multiple constraints hold by construction. Trade-off: PC balance can be constrained by fixed AC counts; measure and revisit in Phase 6.

## ADR-006 — Rook adjacency by default (2 Dec 2026)

**Decision:** Shared positive-length boundary defines adjacency; queen is configurable.

**Alternatives:** Include point contacts; buffer polygons.

**Reason:** Point contacts can create implausible connections, while buffering invents boundaries. Islands remain isolated and are reported, not silently connected.

## ADR-007 — No area-based population imputation (2 Dec 2026)

**Decision:** Unmatched Census population stays unmatched and is excluded from the graph with an explicit coverage gap.

**Alternatives:** Dasymonic interpolation, centroid joins, proportional allocation.

**Reason:** Imputation would create apparently precise but unverifiable constituency populations. A visibly incomplete graph is more honest than fabricated completeness.

## ADR-008 — Separate legal hard rules from modelling constraints (2 Dec 2026)

**Decision:** Population ±10%, minimum Polsby–Popper and split limits are configurable modelling assumptions, not statutory thresholds.

**Alternatives:** Label all validation checks “legal compliance.”

**Reason:** The reviewed Bill uses “as far as practicable” and supplies no numerical tolerance or compactness definition.

## ADR-009 — Store plans as Parquet assignment vectors (2 Dec 2026)

**Decision:** One row per plan, one column per atomic unit, plus a metadata sidecar.

**Alternatives:** Thousands of GeoJSON files; long-form CSV only.

**Reason:** Compact, deterministic, easy to hash and regenerate polygons. Long-form CSV remains an audit interchange format.

## ADR-011 — Add an isolated SHRUG non-commercial research adapter (2 Dec 2026)

**Decision:** With project-owner approval, add a default-off SHRUG adapter requiring `--accept-nc-sa`, writing only to ignored `data/processed_shrug_nc/`.

**Alternatives:** Keep searching for a permissive urban layer; use SHRUG in the default release.

**Reason:** SHRUG provides 389 Goa polygons reconciling to the full state population and unblocks research. Isolation and explicit acceptance prevent accidental inclusion in the permissive release. Whole town/village shrids are used; no ward boundaries are invented.

## ADR-010 — Phase 1 may produce a rural MVP graph but cannot pass statewide acceptance (2 Dec 2026)

**Decision:** Build and test the village graph now, while marking statewide coverage blocked by missing urban ward geometry.

**Alternatives:** Claim a complete Goa graph; fabricate urban nodes; stop all coding.

**Reason:** The requested acceptance requires an honest match rate, not a fabricated 100%. Missing urban polygons are a data dependency, not an algorithm problem.

## ADR-012 — Do not automatically connect isolated polygons (2 Dec 2026)

**Decision:** Review each isolated SHRUG unit individually. No ferry edge, buffer, snap or nearest-neighbour adjacency is added by the default pipeline. The 626635 polygon is a candidate geographic island (205 people; nearest geometry about 160 m). Codes 626818 and 626875 are unresolved mainland topology gaps (5 and 195 people; nearest geometry about 1,176 m and 296 m). A legal island exception is not inferred from geometry alone.

**Alternatives:** Connect each isolated polygon to its nearest neighbour; exclude isolated people; classify all three as islands.

**Reason:** Connectivity is a hard constraint and a transport link is a factual claim. Automatic nearest-neighbour edges would conceal source defects. The five-person 626818 total additionally merits source verification.

## ADR-013 — Fail closed before ensemble generation (2 Dec 2026)

**Decision:** Run a necessary-condition preflight before seeding. Any atomic unit above the maximum AC population is a blocker: a whole-unit split or a wider tolerance would change the design and cannot be done silently. Implement deterministic seeding and ReCom for suitable inputs, but write no plans for the current SHRUG graph.

**Alternatives:** Generate plans with ±100% deviation; split towns geometrically and allocate population by area; call the preflight a complete solver.

**Reason:** Four whole town units contain 39,989–94,393 people, while the ±10% AC band is 21,878–26,740. Their inclusion makes that band impossible. Preflight is explicitly not a complete feasibility proof and a pass still requires seed/final validation.
