# OpenDelimit legal specification (Phase 0 research snapshot)

**Research date:** 2 December 2026. **Status:** proposed rules, not legal advice and not an official delimitation.

## 0. Verification boundary

The controlling texts reviewed are the PDFs labelled **“AS INTRODUCED IN LOK SABHA”**, Bills 158, 159 and 160 of 2026, mirrored by PRS Legislative Research. PRS bill-track pages record introduction on 30 November and passage by the Lok Sabha on 1 December 2026. At the time checked, PRS did not record Rajya Sabha passage, presidential assent, Gazette publication or commencement for these three replacement Bills. Contemporary reporting that the Rajya Sabha was considering them on 2 December is not a substitute for an official Bill/Act text.

Therefore this specification is explicitly a **snapshot of the introduced-and-Lok-Sabha-passed versions**. Before operational use, a maintainer must compare the Gazette Act and commencement notifications, record their checksums, and update `configs/india_2026_draft.json`. If no Act is found, the configuration must remain `draft`; the software must never describe a draft rule as enacted law.

The April 2026 Delimitation Bill and UT Laws Bill were withdrawn. The Constitution (131st Amendment) Bill was defeated. They are historical context only and must not be used as rules. This distinction corrects a potentially serious implementation error: the operative procedural counterpart is the **Delimitation (Second) Bill, 2026**, whose definitions differ from the withdrawn Bill's.

Primary bill texts and PRS summaries are not Acts of Parliament. Clause references below are to the introduced Bill versions.

## 1. Sources and clause map

| ID | Instrument | Clauses relied on | Verified text |
|---|---|---|---|
| C132 | Constitution (132nd Amendment) Bill, 2026, Bill No. 158 | cls. 1–9; proposed Arts. 81, 82, 170, 330, 332, 334A | [PRS PDF](https://prsindia.org/files/bills_acts/bills_parliament/2026/Text_Constitution_(132nd)_Amendment_Bill_2026.pdf) |
| D2 | Delimitation (Second) Bill, 2026, Bill No. 159 | ss. 1–14 | [PRS PDF](https://prsindia.org/files/bills_acts/bills_parliament/2026/Text_Delimitation_(Second)_Bill_2026.pdf) |
| UT2 | Union Territories Laws (Amendment) Second Bill, 2026, Bill No. 160 | cls. 1–22 | [PRS PDF](https://prsindia.org/files/bills_acts/bills_parliament/2026/Text_UT_Laws_(Amendment)_Second_Bill_2026.pdf) |
| PRS-I | PRS, Issues for Consideration, 30 November 2026 | pp. 1–4, Annexure Table 1 | [PRS PDF](https://prsindia.org/files/bills_acts/bills_parliament/2026/Issues_for_Consideration_Delimitation_Bills_Nov_2026.pdf) |
| STATUS | PRS bill-track pages | introduction/passage fields | [C132](https://prsindia.org/billtrack/the-constitution-132nd-amendment-bill-2026), [D2](https://prsindia.org/billtrack/the-delimitation-second-bill-2026), [UT2](https://prsindia.org/billtrack/the-union-territories-laws-amendment-second-bill-2026) |

### C132 — constitutional amendments

* **Clause 1(2):** commencement is by Central Government notification in the Official Gazette.
* **Clause 4(b):** proposed Article 81(3) retains the inter-state allocation framework but changes the census reference in item (ii) to the latest published census figures available on commencement of the Amendment Act. Clause 4(a) raises the House maximum to 815 members from States and 35 from UTs.
* **Clause 5:** proposed Article 82 third proviso freezes readjustment until 2051; changes the territorial-constituency census reference to the latest published figures available on commencement of the Amendment Act; links SC reservation readjustment to proposed Article 334A.
* **Clause 6:** proposed Article 170(2) proviso uses the latest published census available on commencement of the Amendment Act until 2051; raises maximum State Assembly strength to 650; clause 6(c) freezes readjustment until 2051.
* **Clause 7:** proposed Article 330 uses the latest published census available on commencement of the Amendment Act until 2051.
* **Clause 8:** proposed Article 332 changes SC/ST Assembly reservation timing to readjustment taking effect after 2051.
* **Clause 9 / proposed Article 334A(1):** women's reservation takes effect after the first delimitation exercise undertaken upon commencement; to give immediate effect, that exercise must increase each State/UT's Lok Sabha seats and Assembly seats by 50% over the number existing immediately before delimitation.
* **Article 334A(2):** reservation ceases 15 years from commencement of the 106th Amendment Act, 2023 unless extended by law.
* **Article 334A(3):** rotation authority and manner are left to Parliament by law.
* **Article 334A(4):** existing representation is unaffected until dissolution of the then-existing House/Assembly.

### D2 — process and constituency rules

* **Section 2(e):** “latest census figures” means figures published **as on the date of commencement of this [Delimitation (Second)] Act**.
* **Section 2(h):** “State” includes a UT having a Legislative Assembly.
* **Section 3(1)–(3):** Central Government constitutes the Commission by notification as soon as may be after commencement; fixes its term and may extend it.
* **Section 3(2):** Chairperson is or has been a Supreme Court judge; CEC or a CEC-nominated Election Commissioner is ex officio member; concerned State Election Commissioner is ex officio member. Meghalaya/Nagaland use a Governor-nominated person under the Explanation.
* **Section 3(4):** special future provision for areas of J&K described in the Bill as under Pakistan's occupation. No geometry inference is permitted from this clause.
* **Section 4:** readjust seats and divide territory on latest census figures; if a State/UT has only one LS seat, its whole territory is one PC.
* **Section 5:** five LS MPs and five State MLAs associate per State, reduced if the State has five or fewer LS MPs; nominated by Speakers; associates neither vote nor sign decisions; expert assistance may be requisitioned.
* **Section 7:** Commission sets procedure, has specified civil-court powers; majority prevails if opinions differ.
* **Section 8(a)–(b):** Commission determines PC allocations and SC/ST reservations; Assembly totals and SC/ST reservations, having regard to constitutional/UT provisions.
* **Section 8(c):** reserve “as nearly as may be” one-third of LS and State Assembly seats for women, including SC/ST women.
* **Proviso 1 to section 8:** Assembly total **shall be an integral multiple** of the State's PC allocation.
* **Proviso 2:** women's seats rotate across different constituencies in a State/UT as the Commission deems fit.
* **Proviso 3:** women's SC/ST seats rotate within SC/ST-reserved constituencies respectively.
* **Section 9(1):** distribute PC and AC seats to **single-member territorial constituencies** on latest census figures, having regard to the listed constitutional/Act provisions and section 9(1)(a)–(e).
* **Section 9(1)(a):** all constituencies shall, “as far as practicable,” be geographically compact; regard shall be had to physical features, existing administrative-unit boundaries, communication facilities and public convenience.
* **Section 9(1)(b):** every AC falls wholly within one PC.
* **Section 9(1)(c):** SC constituencies distributed in different parts of the State and, as far as practicable, located where SC population proportion is comparatively large.
* **Section 9(1)(d):** ST constituencies, as far as practicable, located where ST population proportion is largest.
* **Section 9(1)(e):** women's reservations and rotation.
* **Section 9(2):** proposals and desired associate dissents published in Gazette of India and State Gazettes; date for further consideration; objections/suggestions considered; one or more public sittings in each State; final order(s) determine PCs and ACs.
* **Section 10:** for immediate effect of women's reservation, increase each State/UT's Lok Sabha allocation and each State Assembly total by 50% over the seats existing immediately before commencement.
* **Section 11(1)–(3):** Commission orders are published in the India and State Gazettes, at least two vernacular newspapers and other public media; on Gazette publication they have force of law and cannot be questioned in court, and are laid before the Lok Sabha and concerned State Assemblies.
* **Section 11(4)–(5):** new delimitation applies to elections after Gazette publication; the existing House/Assembly continues until dissolution and bye-elections use the superseded basis.
* **Section 11(6):** the Commission endeavours to complete and publish orders within its notified term.
* **Section 12:** the Election Commission may correct printing mistakes or update orders for changed district boundaries/names, but may not change constituency boundaries or areas.
* **Section 13:** the Act has overriding effect in respect of the Commission's duties, powers and functions.
* **Section 14:** the Delimitation Act, 2002 is repealed. Exact commencement and savings must still be checked against the final Act/Gazette.

### UT2

The UT Bill changes Puducherry, Delhi and J&K Assembly frameworks, their delimitation references, women's-reservation linkage, and transitional provisions. It also narrows the Government of UT Act, 1963 to Puducherry and changes its nominated-member provision. This does not affect the Goa MVP. UT-specific rule adapters must not be inferred from the Goa configuration.

## 2. Seat targets — take from a table, never arithmetic

PRS-I Annexure Table 1 is a **projection**, not an enacted seat schedule. Its note states that every current allocation is increased by 50% and **odd-numbered new allocations are rounded up to the next whole seat**. Thus the total is 824, not 814.5. The configuration stores every table value in `configs/india_2026_draft.json`; code does not calculate targets from population.

**Goa:** Table 1 row gives current **2** PC seats and proposed **3** PC seats. **60 AC** is recorded separately as a *derived planning target* (40 existing AC × 1.5 under proposed Article 334A(1)(b)), not a bill-table value. The full proposed Assembly-seat table was not present in the reviewed bill texts. This distinction is machine-readable.

The PRS-I p.3 issue notes that the 50% increase and integral-multiple rule can conflict (e.g. Rajasthan 300 AC / 38 PC). For states where `ac_seats % pc_seats != 0`, the generator must fail closed and require a documented legal resolution. Goa satisfies 60 / 3 = 20.

## 3. Machine-checkable rules

The rules module separates three categories:

1. **Draft textual hard rules:** complete partition, single-member AC/PC totals, nesting, non-empty units, census coverage, and the integral-multiple rule.
2. **Configurable modelling hard constraints:** population tolerance, contiguity definition, maximum split counts and minimum compactness. These are **OpenDelimit choices**, not statutory thresholds.
3. **Soft/report-only criteria:** compactness beyond configured threshold, physical features, communication, public convenience, administrative regard, comparative SC placement and largest-share ST placement. Without authoritative feature data and legal thresholds, these cannot honestly be declared passed.

Default population tolerance is **±10%**, an explicit assumption. Default compactness metrics are Polsby–Popper, Reock and convex-hull ratio. Population is total resident population; no election, party, religion or non-required caste variable enters generation.

SC/ST placement is checked using only population columns expressly required by D2 sections 8 and 9. Until the Commission publishes a legal interpretation, the audit reports shares and spatial separation but marks the legal conclusion **UNRESOLVED**, not PASS. Goa has no current LS SC/ST seats in the reviewed materials, but its AC reservations and future allocations remain unverified; no zero-reservation assumption is silently made.

Women's rotation is a post-hoc designation, not a boundary objective. The MVP records counts/rotation inputs but does not claim a legally valid rotation schedule.

## 4. OPEN QUESTIONS

| ID | Question | Why it matters | Interim treatment |
|---|---|---|---|
| OQ-01 | What numerical population-deviation tolerance does the Commission apply? | D2 s.9(1)(a) does not state a percentage. | ±10% configurable, labelled assumption. |
| OQ-02 | What is the legally relevant census and publication cut-off? | C132 uses Amendment commencement; D2 s.2(e) uses Delimitation Act commencement. | 2011 draft config; require notification to confirm. |
| OQ-03 | Which compactness definition/threshold applies? | “As far as practicable” is undefined. | Report three metrics; configurable soft/hard modes. |
| OQ-04 | How are comparative SC and largest ST shares operationalised? | No threshold or dispersal distance in D2. | Report only; legal result unresolved. |
| OQ-05 | Must administrative units remain whole? | “Regard” to boundaries is weaker than preservation. | Whole-tehsil preference; measure splits. |
| OQ-06 | What rotation horizon and sequence apply to women's seats? | D2 delegates manner to Commission. | Post-hoc; out of MVP certification. |
| OQ-07 | What resolves the seat-table/integral-multiple conflict in other states? | PRS identifies incompatibility (p.3). | Fail closed for incompatible states. |
| OQ-08 | Are islands, point contacts and enclaves contiguous? | No definition supplied. | Configurable rook/queen; isolate and report. |
| OQ-09 | What is final text/status after Rajya Sabha consideration? | Only introduced text and LS passage verified. | Draft status; compare Gazette Act before use. |
| OQ-10 | Is the proposed Assembly seat schedule published? | Goa 60 is derived, not transcribed from a table. | Config marks `derived_from_50_percent_rule`. |
| OQ-11 | How should OG/town/ward populations nest without double counting? | PCA contains both leaf and aggregate rows. | Select leaf levels; test sums against district totals. |
| OQ-12 | What official urban ward polygons may be redistributed? | Village geometry omits most urban wards. | Report excluded population; no fabricated wards. |
| OQ-13 | Which official depiction dataset is approved for sensitive borders? | Open maps may conflict with official depictions. | Human review gate; no disputed-boundary claim. |
| OQ-14 | What licence terms cover Census/LGD reuse and derived databases? | Government publication is not by itself an explicit open licence. | Attribution/provenance recorded; licence review pending. |

## 5. Process obligations (not implemented by the optimizer)

The software cannot substitute for Gazette publication, receipt of objections, public sittings or a Commission order. An OpenDelimit output is always named an **ensemble plan**, never a draft/final delimitation. A future audit of an official proposal must record the Gazette reference, publication date, objection deadline and source file checksum.
