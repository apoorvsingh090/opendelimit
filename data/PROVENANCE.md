# Data and document provenance

Research/download date: **2 December 2026**. Raw files are ignored by Git and reproduced by the configured URLs. SHA-256 hashes below pin the files actually inspected. The Census files are publicly accessible government publications and are used as such for research, with attribution and checksums. Public accessibility is distinguished from an explicit redistribution licence; any unresolved reuse terms are a publication-review question, not a blocker to technical research.

## Legislative and research documents

| ID | Publisher / title | URL | Licence / reuse | Transformation | SHA-256 |
|---|---|---|---|---|---|
| C132-TEXT | PRS mirror, Constitution (132nd Amendment) Bill, 2026, introduced LS text | https://prsindia.org/files/bills_acts/bills_parliament/2026/Text_Constitution_(132nd)_Amendment_Bill_2026.pdf | Government Bill text mirrored by PRS; no explicit open licence on PDF. Used for clause research, not redistributed in repo. | PDF text extraction for research | `d04459e445e2b2e9a1c56b2afbd3535039c6c1531255bca5eb3cbc4e5dd3497f` |
| D2-TEXT | PRS mirror, Delimitation (Second) Bill, 2026, introduced LS text | https://prsindia.org/files/bills_acts/bills_parliament/2026/Text_Delimitation_(Second)_Bill_2026.pdf | As above | PDF text extraction | `8a86f1a7ea65b500f90de41c4e2a6e6f0f24f9a87407cb80c22b097907adfc07` |
| UT2-TEXT | PRS mirror, UT Laws (Amendment) Second Bill, 2026 | https://prsindia.org/files/bills_acts/bills_parliament/2026/Text_UT_Laws_(Amendment)_Second_Bill_2026.pdf | As above | PDF text extraction | `2705f644e0a677c1311c2ffea277428f49180af61e51e54b8af929c09723a5d8` |
| PRS-ISSUES | PRS Legislative Research, Issues for Consideration, 30 Nov 2026 | https://prsindia.org/files/bills_acts/bills_parliament/2026/Issues_for_Consideration_Delimitation_Bills_Nov_2026.pdf | Report permits non-commercial reproduction in part/full with acknowledgement; opinions are the author's. This is **not** an unrestricted open-data licence. | Seat table transcribed; full PDF not redistributed | `07b50f3d752ba7bc7b7eab5acec2eca9736eaa4bcbf95199770ec85705c00776` |
| C132-STATUS | PRS bill track | https://prsindia.org/billtrack/the-constitution-132nd-amendment-bill-2026 | Website factual status fields; no open licence asserted | Status/date recorded | HTML snapshot in ignored research cache |
| D2-STATUS | PRS bill track | https://prsindia.org/billtrack/the-delimitation-second-bill-2026 | As above | Status/date recorded | HTML snapshot in ignored research cache |

PRS records introduction (30 Nov 2026) and Lok Sabha passage (1 Dec 2026). Rajya Sabha passage/assent/commencement were **not verified from an official record** at research time. The config remains draft.

## Population and geography

### Census 2011 Location Code Directory

* **Publisher:** Office of the Registrar General & Census Commissioner, India, under Ministry of Home Affairs.
* **Catalog:** https://censusindia.gov.in/nada/index.php/catalog/42648
* **File:** https://censusindia.gov.in/nada/index.php/catalog/42648/download/46323/PC11_TV_DIR.xlsx
* **Version:** Census 2011; accessed 2 Dec 2026.
* **Licence:** No explicit open licence was found on the inspected catalog/file. Reuse review **OPEN**; source attribution retained.
* **SHA-256:** `e5670123e836148cd4a869805333b519f45ce837d1145c8b5cece3a01dbf7dd0`.
* **Transformation:** parse all code columns as zero-padded strings; filter state 30; retain town/village names and hierarchy. No population is inferred from this directory.

### Census 2011 PCA, North Goa (CD-block wise)

* **Publisher:** ORGI / Census of India.
* **Catalog:** https://censusindia.gov.in/nada/index.php/catalog/41261
* **File:** https://censusindia.gov.in/nada/index.php/catalog/41261/download/44892/PCA_CDB-3001-F-Census.xlsx
* **Version:** Census 2011, district code 585.
* **Licence:** explicit open licence **not verified**; reuse review OPEN. Official-source attribution does not itself resolve all database rights.
* **SHA-256:** `cc98132719a3dbc7548b0a95387f8cec8a12ee1f1ecaad278de41babfb3985d1`.
* **Transformation:** retain `Level=VILLAGE`; numeric total/SC/ST population; exact state/district/sub-district/village key. Parent/urban rows are not inserted into the village graph.

### Census 2011 PCA, South Goa (town/village/ward level)

* **Publisher:** ORGI / Census of India.
* **Catalog:** https://censusindia.gov.in/nada/index.php/catalog/6777
* **File:** https://censusindia.gov.in/nada/index.php/catalog/6777/download/9854/DDW_PCA3002_2011_MDDS%20with%20UI.xlsx
* **Version:** Census 2011, district code 586.
* **Licence:** explicit open licence **not verified**; reuse review OPEN.
* **SHA-256:** `88f9b65cac5c74242d275f3ae8d5f567e1ba22d0aa9f84e29e3e629bad9ca3d6`.
* **Transformation:** retain `Level=VILLAGE` for the MVP graph; wards retained in quality tables for future urban adapter. Parent rows excluded to prevent double counting.

### Census 2011 District Census Handbook, North Goa (control totals)

* **Publisher:** ORGI / Census of India.
* **Catalog:** https://censusindia.gov.in/nada/index.php/catalog/369
* **File:** https://censusindia.gov.in/nada/index.php/catalog/369/download/1124/DH_2011_3001_PART_B_DCHB_NORTH_GOA.pdf
* **Licence:** explicit open licence not verified; reuse review OPEN.
* **SHA-256:** `21fa45ca583906e076ac2788364835ac0b9bdc07f7fad45f78e869ad29f1d49d`.
* **Transformation:** district total/SC/ST controls transcribed from Important Statistics (printed p.14) and District Primary (printed p.22). Values are configuration data, not inferred from the incomplete CD-block PCA file.
* **Reason:** the supplied North Goa CD-block PCA sums to 702,122 because municipal-council rows are omitted; the DCHB district control is 818,008. The 115,886 gap is retained in the quality report.

### DataMeet Goa village polygons

* **Publisher/contributors:** DataMeet community, `datameet/indian_village_boundaries`.
* **Project:** https://projects.datameet.org/indian_village_boundaries/
* **Geometry:** https://raw.githubusercontent.com/datameet/indian_village_boundaries/master/ga/ga.geojson
* **Attributes:** https://raw.githubusercontent.com/datameet/indian_village_boundaries/master/ga/ga.csv
* **Licence:** repository **Open Data Commons Open Database License (ODbL) 1.0**. This is not CC BY 4.0. Attribution is published in [ATTRIBUTION.md](ATTRIBUTION.md); the share-alike decision for distributed derived databases (OI-005) remains OPEN.
* **Geometry SHA-256:** `f8b2e11188d02c3a741e978b09e0a769e069d1d93cfc72ab0121df6228f95330`.
* **Attributes SHA-256:** `9a6769b0452032d7b6e9aa7d8e1fb605d7c8c6af5f95e94edbf2660d405970ec`.
* **Transformation:** exact join via village_code_2011; WGS84 geometries validated and projected to EPSG:32643 for metrics. Polygons are community best-fit approximations, **not official Census/Survey of India boundaries**.
* **Limitations:** geometry includes uninhabited villages and omits complete urban ward coverage. Polygon count is not a match-rate denominator.

### SHRUG v2.2 Pakora (separate non-commercial research adapter)

* **Publisher:** Development Data Lab / SHRUG contributors.
* **Project/catalogue:** https://www.devdatalab.org/shrug and https://www.devdatalab.org/shrug_download/data
* **Licence:** **CC BY-NC-SA 4.0**, verified at https://docs.devdatalab.org/Getting-Started/license/. Commercial use requires a separate provider licence.
* **Decision:** excluded from the default permissive pipeline; available only through the explicit `--accept-nc-sa` research adapter documented in `docs/SHRUG-RESEARCH.md`. Derived outputs are Git-ignored and must not enter the MIT/ODbL release.
* **Shrid polygons (SHP):** asset path `https://shrug-assets-ddl.s3.amazonaws.com/media/private/2.2.pakora/shrug-shrid-poly-shp.zip`; SHA-256 `7cf151efe1445b59ef3927d3822be11bcf5d0d7212e7ee1df61e66dd80e7c5d5`.
* **Population Census keys (CSV):** asset path `https://shrug-assets-ddl.s3.amazonaws.com/media/private/2.2.pakora/shrug-pc-keys-csv.zip`; SHA-256 `e2d606c990d92ba8cedf207d2859162bcadde83a38917553bf23c83c1f5d660e`.
* **2011 PCA (CSV):** asset path `https://shrug-assets-ddl.s3.amazonaws.com/media/private/2.2.pakora/shrug-pca11-csv.zip`; SHA-256 `53bd1e1017d3849a317763fb75c2b393e7ebe5f6ab3267b8765755c22a12a635`.
* **Transformation:** stream state-30 PCA rows; exact `shrid2` key join; spatially indexed Goa polygon read; metric projection; rook graph. One combined Panaji/Murda shrid is kept whole. Total/SC/ST sums are checked against independent Census controls.
* **Limitations:** whole town/village shrids, not official boundaries or statutory wards; three isolated graph units require topology review.

## Derived outputs

`data/processed/` contains only code-generated tables and `manifest.json`. The manifest records input/output SHA-256, row counts, scope and match rates. Each transformation is implemented in `src/opendelimit/ingest/` and tested. Derived data retain the strictest applicable upstream obligations; the MIT code licence does not override ODbL or NonCommercial terms.

## Open provenance tasks

1. Public Census/LGD access is verified and not a research blocker. Confirm attribution/redistribution wording before a public derived-data release.
2. Decide whether to release an ODbL derived database separately from MIT code. Attribution is published in ATTRIBUTION.md; the share-alike distribution decision (OI-005) is still OPEN.
3. Find a licensed 2011-compatible Goa urban ward dataset and exact Census key crosswalk.
4. Find an official depiction source suitable for maps involving sensitive borders; human review required.
5. Replace draft seat assumptions if an enacted seat schedule or final Bill text becomes available.
