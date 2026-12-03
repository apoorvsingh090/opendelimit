# SHRUG Goa research build

**Adapter:** `python -m opendelimit.ingest.shrug --accept-nc-sa`  
**Licence:** CC BY-NC-SA 4.0; non-commercial research only. Derived outputs are isolated and Git-ignored.

## Verified result

| Measure | Result |
|---|---:|
| SHRUG key/PCA atomic units | 389 |
| Polygon features | 389 |
| Exact key/polygon matches | 389 / 389 |
| Total population | 1,458,545 |
| SC population | 25,449 |
| ST population | 149,275 |
| Invalid/unusable geometry | 0 |
| Rook edges | 987 |
| Connected components | 4 |
| Largest component | 386 nodes |
| Isolated units | 3 |

Population and polygon coverage are 100% for the selected whole town/village shrids. Controls reconcile exactly to the independent Census district totals. This is a substantial improvement over the default rural-only graph's 37.83% population coverage.

## Important qualifications

* Units are SHRUG town/village shrids, **not statutory wards** and not official boundaries.
* One shrid combines Panaji and Murda. The adapter keeps it whole and records both Census location IDs rather than double counting or inventing a split.
* The graph is not yet a single connected component. Isolated units are 160 m, 1,176 m and 296 m from the nearest other geometry. These are review candidates, not automatic adjacency repairs.
* No SHRUG-derived geometry or table is committed to the permissive release.

## Acceptance

Statewide **population coverage passes**. Full graph acceptance **does not pass** because of three isolated units. The next action is human topology review (OI-015), followed by an explicit island/contiguity policy before ensemble generation.

## Isolated-unit review and ensemble consequence

Distances below were measured in EPSG:32643 between valid SHRUG polygons; they are diagnostic, not adjacency.

| Unit | Population | Nearest geometry | Classification / action |
|---|---:|---:|---|
| `11-30-585-05609-626635` | 205 | 160.171 m | Candidate geographic island; explicit island policy still required |
| `11-30-585-05613-626818` | 5 | 1,175.714 m | Unresolved mainland topology gap; verify unusually small total |
| `11-30-586-05615-626875` | 195 | 295.525 m | Unresolved mainland topology gap |

No ferry edge, buffer, snap or nearest-neighbour link was added. The graph remains `[386, 1, 1, 1]`, and statewide acceptance remains false.

Phase 3 preflight additionally found four whole town units whose populations exceed the maximum feasible AC population at ±10%. The ensemble command therefore fails closed before seeding. See `reports/phase-3.md`.
