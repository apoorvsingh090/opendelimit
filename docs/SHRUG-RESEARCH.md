# SHRUG non-commercial research adapter

## Licence and scope

SHRUG v2.2 (Pakora), published by Development Data Lab and contributors, is available under **Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International (CC BY-NC-SA 4.0)**. Provider terms: https://docs.devdatalab.org/Getting-Started/license/. Commercial use requires a separate licence from Development Data Lab.

This adapter is **default-off**, isolated from the permissive pipeline, and intended only for non-commercial research. Derived outputs are written to `data/processed_shrug_nc/`, which is Git-ignored. Do not bundle these outputs into the MIT/ODbL release, publish them without complying with attribution and share-alike terms, or use them commercially.

The adapter uses whole SHRUG town/village shrids, not statutory wards. SHRUG geometry is an open research approximation, not an official Census boundary. One Goa shrid combines Panaji and Murda; it remains one atomic unit with both source IDs retained, rather than being split arbitrarily.

## Reproduce

Python 3.11+ and the pinned project dependencies:

```bash
python -m opendelimit.ingest.shrug --accept-nc-sa
```

The flag is mandatory. Without it the command fails before any download. The provider catalogue is queried for fresh signed URLs; permanent asset paths and SHA-256 hashes are recorded in the manifest. Archives are cached in ignored `data/raw/`.

Expected control checks:

| Quantity | Verified value |
|---|---:|
| Atomic shrids / polygons | 389 |
| Total population | 1,458,545 |
| SC population | 25,449 |
| ST population | 149,275 |
| Invalid geometries | 0 |
| Rook adjacency edges | 987 |

## Topology review

Population coverage is 100%, but the rook graph has four components: one of 386 nodes and three isolated nodes.

| Unit | Nearest other geometry |
|---|---:|
| `11-30-585-05609-626635` | ~160 m |
| `11-30-585-05613-626818` | ~1,176 m |
| `11-30-586-05615-626875` | ~296 m |

These distances are **review diagnostics**, not adjacency. The adapter does not buffer polygons, invent ferry links or declare islands contiguous. Before ensemble generation, a maintainer must decide and document whether each is an island requiring an explicit contiguity exception or a topology gap requiring source correction.

## Attribution

Cite both OpenDelimit and the SHRUG providers. The provider catalogue supplies citation metadata; core SHRUG citation includes Asher, Lunt, Matsuura and Novosad (2021), *Development research at high geographic resolution: an analysis of night-lights, firms, and poverty in India using the shrug open data platform*, World Bank Economic Review 35(4). Consult the provider's current citation guidance for the exact data release used.

## Verified local polygon cache

For low-memory reproduction, the adapter can use `data/raw/shrug-polygon-cache.json` and its hash-named GeoPackage cache. A cache is used only if both the recorded source SHA-256 and the cache-file SHA-256 match. Otherwise the adapter falls back to the checksum-pinned national shapefile archive. The current cache contains the same 389 valid Goa geometries as the previously generated output (zero symmetric-difference area after reprojection). Raw caches remain excluded from releases.

Rural/urban key and PCA reads use 20,000-row streaming chunks; this reduced the observed Goa build peak from an out-of-memory failure to about 535 MB in the research environment.
