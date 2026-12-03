# Data attribution and licence notices

This file carries the attribution required by the upstream data licences. It does
not change the legal status of the 2026 Bills, and it does not override the
share-alike obligations described below. Source URLs, checksums and the exact
transformations applied are recorded in [PROVENANCE.md](PROVENANCE.md).

## DataMeet Goa village boundaries (ODbL 1.0)

* **Database:** Goa village boundaries and the 2001/2011 village-code crosswalk,
  DataMeet community contributors, `datameet/indian_village_boundaries`.
* **Source:** https://projects.datameet.org/indian_village_boundaries/
* **Files:** `ga/ga.geojson` and `ga/ga.csv` in that repository.
* **Licence:** Open Data Commons Open Database License (ODbL) 1.0 —
  https://opendatacommons.org/licenses/odbl/1-0/.
* **Changes made here:** village geometries were validated, reprojected to
  EPSG:32643 for metric computations, joined to Census 2011 village population
  by exact code, and emitted as `data/processed/village_polygons.geojson`,
  `units.parquet`, `adjacency.parquet` and derived quality tables. Ambiguous
  2001-code polygons were excluded rather than assigned. The emitted GeoJSON
  is converted back to WGS84 (RFC 7946); the graph JSON records the metric CRS
  used for the geometry measurements.
* **Not official boundaries:** these are community best-fit approximations, not
  Census or Survey of India boundaries. See the sensitivity policy in
  `docs/legal-spec.md`.

ODbL requires attribution **and**, for a distributed *Derivative Database*,
share-alike licensing of that derivative. This file satisfies the attribution
requirement. The separate decision on how to distribute the derived database
and discharge the share-alike obligation is tracked as **OI-005** in
`docs/ISSUES.md` and remains OPEN. Until it is resolved, the derived files are
included for research and reproducibility, not represented as a relicensed or
independently redistributable database.

## Census of India / ORGI (source attribution, reuse terms under review)

Population figures and location codes are from the Office of the Registrar
General & Census Commissioner, India, Census 2011 (Location Code Directory,
PCA North/South Goa, District Census Handbook North Goa). Source attribution is
retained in PROVENANCE.md; an explicit open redistribution licence was not
verified, so reuse terms are under review (OI-003).

## SHRUG v2.2 (CC BY-NC-SA 4.0, isolated research adapter)

SHRUG data from the Development Data Lab are licensed CC BY-NC-SA 4.0. They are
**not** part of the default permissive pipeline: the adapter is default-off,
requires `--accept-nc-sa`, and writes only to Git-ignored
`data/processed_shrug_nc/`. Attribution to the Development Data Lab and SHRUG
contributors must accompany any use or sharing of those outputs; see
`docs/SHRUG-RESEARCH.md`.
