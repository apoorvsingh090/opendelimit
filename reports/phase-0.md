# Phase 0 report — research and design

**Date:** 2 December 2026  
**Status:** research/design deliverables complete; final-law verification remains open.

## Changed

* Downloaded and clause-reviewed C132, D2 and UT2 introduced Bill texts plus PRS summary/issues.
* Distinguished the withdrawn April Bills from the November replacement package.
* Wrote `docs/legal-spec.md` with clause references, hard/soft rule separation and 14 open questions.
* Transcribed all 36 PRS Annexure Table 1 PC allocations into configuration; no population arithmetic.
* Selected Goa and documented the AC-first nesting design and scale risks.
* Inventoried Census PCA, Location Code Directory, DataMeet village geometry and SHRUG licences.
* Excluded SHRUG from the default pipeline because CC BY-NC-SA conflicts with permissive redistribution.

## Verified

* PRS pages: three replacement Bills introduced 30 Nov 2026 and passed Lok Sabha 1 Dec 2026.
* Downloaded PDFs say “AS INTRODUCED IN LOK SABHA”; final Act text not verified.
* PRS table note explicitly rounds odd new allocations upward; Goa 2 → 3 PCs.
* DataMeet village repository licence is ODbL 1.0, not CC BY 4.0.
* SHRUG licence page states CC BY-NC-SA 4.0.
* Official Census catalog files were downloaded and SHA-256 pinned.
* Raw Goa village geometry contains 402 features, including uninhabited villages; count is not the Census match denominator.

## Open / blocked

* Rajya Sabha passage, assent, Gazette publication and commencement were not verified from an official record.
* Goa 60 AC is a derived planning target, not a bill-table value.
* Explicit Census/LGD open licence not located.
* Complete urban ward geometry is missing; Phase 1 can build a rural graph but cannot honestly claim a statewide Goa graph.

## Acceptance

Phase 0 required legal spec, data inventory, MVP choice and design risks. These are written. It does **not** require claiming the Bills are enacted or that urban data exists. Phase 1 may proceed using a clearly scoped rural graph while OI-004 remains a statewide blocker.

## Upload review (2 December 2026)

The separately supplied `opendelimit-legal-spec.md` is an earlier, more expansive process-clause draft. Its D2 sections 11–14 summary was checked against the pinned Bill PDF (SHA-256 `8a86f1a7…`) and the missing process/publication/maintenance/repeal clauses have been incorporated above. Its Haryana MVP references are superseded by the documented Goa decision and are not current project status.

The supplied `opendelimit-phase-0-report.md` describes Haryana, 35 Phase 1 tests and DataMeet CC BY 2.5 India. Those claims do not describe this repository: the current MVP is Goa, DataMeet's inspected licence is ODbL 1.0, and current verification is 50 tests. The earlier report must not be used as the current acceptance record.
