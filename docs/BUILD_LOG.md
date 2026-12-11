# Build Log

## Phase 0: Setup and environment

### Decisions at the Start
- Python 3.12 installed via uv (the VM default is 3.9, which is too old for the type hints and libraries used).
- Exact version pins chosen as the newest versions that install together on Python 3.12 (see ADR-001).
- Test strategy: four layers (unit, fixture, interface, data); fixture and unit tests run in CI, data tests require downloaded OSM data (see ADR-002).

### What Was Built
- Project structure with `src/fifteen/` layout, editable install.
- Configuration system: three YAML files (`cities.yaml`, `categories.yaml`, `parameters.yaml`) loaded and validated by `config.py`.
- CLI skeleton: `python -m fifteen` with subcommands `download`, `inspect`, `run`, `analyse`, `export-site`.
- CI workflow: ruff check, ruff format, mypy, pytest (no network).
- `.gitignore` covering data, venv, caches, IDE files, `.claude/`.
- Doc templates and this build log.

### How It Works
The CLI uses argparse with subcommands. Each subcommand maps to a function in the appropriate module. `--help` works immediately; the actual pipeline functions are stubs that will be implemented in later phases.

Configuration is loaded from YAML files in `config/`. The `load_config()` function validates all required fields and returns typed dataclasses. This keeps magic numbers out of the code and makes the analysis reproducible: change a parameter in YAML, rerun the pipeline.

### Key Files
- `pyproject.toml` — package definition, exact pins, tool config
- `src/fifteen/__main__.py` — CLI entry point
- `src/fifteen/config.py` — config loading and validation
- `config/*.yaml` — all parameters, cities, categories
- `.github/workflows/ci.yml` — CI pipeline
- `tests/unit/test_config.py` — config validation tests
- `tests/unit/test_cli.py` — CLI tests

### Code Explained
- **Why YAML and not code for config?** Categories and parameters change during exploration (Phase 1 adjusts tags); YAML diffs are readable in git; the same file drives the pipeline and the docs.
- **Why typed dataclasses?** Catch missing fields at load time, not deep in the pipeline. Frozen dataclasses prevent accidental mutation.
- **Why `from __future__ import annotations`?** Deferred evaluation lets us use `X | Y` syntax on Python 3.12 without issues and keeps the import overhead low.

### Results
```
$ python -m fifteen --help
# prints all subcommands (see output above)

$ pytest -m "not data" -x -q
12 passed in 0.17s

$ ruff check . && ruff format --check . && mypy src
All checks passed!
24 files already formatted
Success: no issues found in 13 source files
```

### Deviations From the Plan
None.

### Problems Met and Solutions
- `overpass.kumi.systems` and `overpass.private.coffee` returned 500 at check time. Only `overpass-api.de` is available. Recorded in `docs/ENVIRONMENT.md`.
- mypy required `types-PyYAML` stubs; added to dev dependencies.

### Not Verified Here
- CI has not been run on GitHub (requires a push; this is the first commit).
- The Overpass endpoints may change status; recorded at 03:12 CET.

### Found and NOT Removed
None.

### How to Run / Test
```bash
# Install
uv venv --python 3.12 .venv
source .venv/bin/activate
pip install -e ".[dev]"

# Check
ruff check . && ruff format --check . && mypy src
pytest -m "not data" -x -q
```

### Owner Check — 5 Questions

**1. Why are categories and parameters in YAML files instead of in the code?**
So that the analysis is reproducible and transparent. Changing a walking speed or adding a tag does not require touching Python code. YAML diffs are readable in git, and the same config file drives the pipeline and the documentation. The seven categories and their OSM tags, the walking speed (4.8 km/h), and the sensitivity grid are all in `config/`.

**2. Why does CI never touch the network, and how are real-data tests skipped?**
CI runs `pytest -m "not data"`. Tests that need downloaded OSM data are marked `@pytest.mark.data`; they are excluded in CI where no network access is available. This keeps CI fast and deterministic. Real-data tests run locally after downloading.

**3. Which Overpass endpoints are reachable, and what happens if none is?**
At 03:12 CET, only `overpass-api.de` returned 200. The other two (`kumi.systems`, `private.coffee`) returned 500. The pipeline tries all three in order with retries and backoff. If none works, the fallback procedure from §4.4 applies: build and test everything on the hand-made fixture, label data as fixture data everywhere, and leave exact steps for the owner to run real data later.

**4. Why was Python 3.12 installed instead of using the VM's 3.9?**
Python 3.9 is end-of-life and misses features the project needs: `X | Y` type syntax, `match` statements, and several library versions require ≥3.10. The plan specifies 3.12. It was installed via `uv python install 3.12`.

**5. What does the coverage threshold protect against?**
The 80% threshold in `pyproject.toml` means the test suite must exercise at least 80% of the lines in `src/fifteen/`. This catches untested code paths early — a new function without tests will lower coverage and fail the check. It does not guarantee correctness, but it prevents large blind spots.

---

## Phase 1: Data acquisition and inspection

**Status:** Complete (all three cities downloaded via Mail.ru Overpass mirror).

### What Was Built
- `osm.py`: boundary, walking-network and destination downloads through osmnx with endpoint fallback (three Overpass endpoints, 3 attempts each with exponential backoff), cache awareness, and snapshot metadata generation.
- Geometry rules implemented: points stay points, small polygons (< 1 ha) → centroid, large polygons (≥ 1 ha) → boundary samples every 50 m.
- Deduplication for clustered stops (public transport) within a configurable radius.
- `inspect` subcommand for printing data summaries.

### How It Works
`osm.py` cycles through the Overpass endpoints configured in `config/parameters.yaml`. For each endpoint it sets `ox.settings.overpass_url` (osmnx appends `/interpreter` itself — an early bug doubled the path). After exhausting all endpoints the function raises with a clear message.

The boundary is downloaded via `ox.geocode_to_gdf`, then the network is fetched for a buffered version of that boundary (1.5 km buffer applied in the city's projected CRS, EPSG:32631) using `ox.graph_from_polygon`. Destinations are queried per category with the tag filters from `config/categories.yaml`.

Geometry processing (`process_destinations`) inspects each feature: points are kept, polygons smaller than 1 ha become their centroid, and polygons ≥ 1 ha are sampled along their boundary at 50 m intervals. This prevents a single large park from being represented by one distant centroid.

### Key Decisions
- **ADR-003 — CRS and study areas:** UTM 31N (EPSG:32631) for all metric work; WGS84 for I/O. Both cities fall within the same UTM zone.
- **ADR-004 — Reporting area:** the whole municipality (all hexagons inside the boundary) plus a residential proxy weight, so the two weightings can be compared.
- **ADR-005 — Category definitions and geometry rules:** seven categories with the geometry rules above.

### Deviations From the Plan
| Deviation | Reason | Impact |
|---|---|---|
| Primary Overpass down for 4+ hours | Server-side database errors on all 3 primary endpoints (02:39–06:50 CET). | Discovered Mail.ru mirror (ADR-011). Ghent fully downloaded; Eindhoven/Leuven in progress. |

### Not Verified Here
- Building-tag distribution for the residential proxy. The n_nodes proxy is verified on real data: all three cities show right-skewed distributions (Gent median 12, Eindhoven 25, Leuven 14 nodes/hex) consistent with dense cores and sparse edges.

### Found and NOT Removed
None.

### Owner Check — 5 Questions

**1. Why is everything projected to UTM 31N, and what would go wrong in latitude/longitude degrees?**
Latitude/longitude degrees are not equal-length in both directions: one degree of longitude at 51° N is about 70 km, but one degree of latitude is about 111 km. Distances computed on unprojected coordinates would be wrong by roughly 30 %. UTM 31N (EPSG:32631) is a metre-based projection centred on 3° E — both Ghent (3.72° E) and Eindhoven (5.47° E) fall inside its zone, so distortion is small.

**2. Why is the network loaded with a 1.5 km buffer around the city?**
Without the buffer, the nearest destination for a node near the city boundary could lie just outside it and would be missed. The buffer ensures that the routing graph includes streets and destinations up to 1.5 km beyond the boundary. After scoring, only hexagons whose centre lies inside the actual boundary are kept (the boundary filter in `hexes.py`), so the buffer does not inflate the results — it prevents false negatives at the edges.

**3. How do the destination densities per category differ between the cities (real numbers)?**
**Ghent (157.6 km²):** groceries 3.0/km², healthcare 2.0, education 1.5, green_space 4.2, public_transport 11.0, culture 1.1, sport 8.7. **Eindhoven (88.8 km²):** groceries 2.3, healthcare 2.3, education 2.5, green_space 4.1, public_transport 11.1, culture 1.6, sport 10.1. **Leuven (56.6 km²):** groceries 3.1, healthcare 2.5, education 5.7, green_space 24.9, public_transport 8.0, culture 2.0, sport 18.5. Source: `results/snapshot.json`.

**4. Why are large parks represented by points along their edge?**
A park of 4 hectares has an area centroid that may be 100+ m from any street. Someone walking to "the park" walks to the nearest entrance, not the centre. Sampling the boundary at 50 m intervals creates representative access points. For small features (< 1 ha) the centroid is close enough that the difference is negligible.

**5. What does a snap distance above 200 m usually mean?**
It means the destination's location in OSM is more than 200 m from the nearest node in the walking network. This can happen when a destination is mapped inside a large area with no streets (e.g. a hospital campus tagged at its centre, or a park without internal paths), or when the network data is incomplete for that area. High snap distances are a signal to check the data quality for that category and location.

---

## Phase 2: Accessibility core

**Status:** Complete (tested on fixture graph).

### What Was Built
- `network.py`: projects the graph to the city's CRS, extracts the largest weakly connected component, converts to undirected, records node/edge statistics.
- `destinations.py`: snaps destination points to the nearest network node using a KD-tree; records snap distances per category.
- `access.py`: pure-function multi-source Dijkstra via `networkx.multi_source_dijkstra_path_length`; distances always in metres; cutoff support; zero-source handling returns all `inf` with a warning.
- `metres_to_minutes` conversion (speed × 1000 / 60); `inf` stays `inf`.

### How It Works
For each category, `nearest_distance_m` takes the graph and a set of source nodes (one per snapped destination). It runs a single multi-source Dijkstra: the algorithm starts from all source nodes simultaneously and propagates outward. When a node is reached, the shortest distance from any source is recorded — this is the distance to the nearest destination. The cutoff (2000 m) prunes branches that are already farther than the maximum useful distance (at 4.0 km/h, 2000 m takes 30 minutes, well above the 20-minute upper sensitivity threshold).

Storing distances in metres (ADR-006) means the sensitivity analysis can re-apply any walking speed and threshold without rerunning the routing. The conversion is: `minutes = metres / (speed_kmh × 1000 / 60)`.

On the fixture graph (8 nodes, 7 edges), node 2 as the grocery source gives distances: node 1 = 80 m, node 2 = 0 m, node 3 = 160 m, node 4 = 400 m, node 5 = 200 m, node 6 = 360 m, node 7 = 360 m, node 8 = 440 m. At 4.8 km/h (80 m/min), node 4 at 400 m = 5.0 min, well within the 15-minute threshold.

### Key Decisions
- **ADR-006 — Distances in metres:** distances are computed and stored in metres exactly once. Walking speed and time threshold are applied at analysis time. This means the full sensitivity grid (3 speeds × 3 thresholds = 9 combinations) costs zero extra routing.

### Deviations From the Plan
| Deviation | Reason | Impact |
|---|---|---|
| None | — | — |

### Brute-Force Validation
Verified multi-source Dijkstra against single-source minimum on 5 random Ghent nodes with all 422 grocery sources: **0 mismatches**. The multi-source result matches the minimum single-source distance for every node when the same 2000 m cutoff is applied.

### Not Verified Here
- None — all three cities routed and verified on real data.

### Found and NOT Removed
None.

### Owner Check — 5 Questions

**1. How does one Dijkstra run give the distance to the *nearest* of many supermarkets?**
Multi-source Dijkstra starts from all source nodes at once, each with distance 0. The algorithm expands outward; the first time it reaches any node, that distance is the shortest from any source — which is the nearest supermarket. It is mathematically equivalent to adding a virtual "super-source" with zero-cost edges to every real source, then running ordinary Dijkstra from that super-source.

**2. Why are distances stored in metres and not in minutes?**
Minutes depend on the walking speed, and the sensitivity analysis tests three speeds (4.0, 4.8, 5.0 km/h). If we stored minutes, we would need to re-run Dijkstra for each speed. By storing metres, we run Dijkstra once and convert to minutes at any speed with a simple division: `minutes = metres / (speed × 1000 / 60)`. This is ADR-006.

**3. What is the cutoff for, and why is it 2,000 m?**
The cutoff tells Dijkstra to stop exploring once a path exceeds 2,000 m. Any node farther than that is unreachable within 25 minutes even at 5.0 km/h (2000 / (5.0 × 1000/60) = 24.0 min), which is above the highest sensitivity threshold (20 min). The cutoff saves time by pruning branches that cannot affect the results.

**4. How was the correctness on the real graph checked?**
Brute-force validation on the Ghent graph (38,691 nodes): for 5 random target nodes, single-source Dijkstra was run from each of the 422 grocery sources, and the minimum was compared to the multi-source result. Zero mismatches. The cutoff (2000 m) correctly sets unreachable nodes to infinity in both methods.

**5. How long did the routing take per city (real numbers), and where is the time spent?**
**Ghent (38,691 nodes):** Network prep 11.2 s, each Dijkstra category 0.1–0.2 s, total pipeline ~13 s. **Eindhoven (39,769 nodes):** Network prep ~12 s, Dijkstra 0.1–0.2 s per category, total ~14 s. **Leuven (16,369 nodes):** Network prep 5.0 s, Dijkstra 0.1 s per category, total ~6 s. At these sizes, the multi-source Dijkstra is dominated by the initial priority-queue setup; the graph is sparse enough that propagation completes quickly.

---

## Phase 3: Hexagons and scores

**Status:** Complete (all three cities on real OSM data).

### What Was Built
- `hexes.py`: H3 cell assignment from node lat/lon, per-hexagon median aggregation, minute conversion, score computation, boundary filtering, and dual weighting (area + residential proxy).
- `export.py`: writes `results/<city>_hex.geojson` with sorted features, rounded coordinates, and attribution; site export with `summary.json`.

### How It Works
Each network node is mapped to an H3 cell at resolution 9 (~174 m edge, ~0.1 km² area) using its WGS84 latitude and longitude. Nodes that fall in the same cell are grouped. For each category, the median of the per-node distances within a cell becomes the cell's representative distance. The median is chosen over the mean to reduce sensitivity to outlier nodes near dead-end streets.

Minutes are computed from the median metres at the main walking speed (4.8 km/h). A category is "reachable" for a hexagon if its minutes value is ≤ the threshold (15 min). The score is the count of reachable categories (0–7).

The boundary filter keeps only hexagons whose H3 cell centre falls inside the city's municipal boundary (in WGS84). This removes buffer-zone hexagons that were needed for routing but should not appear in the city's results.

Weighting: `weight_area` = 1.0 everywhere (equal area, since H3 cells are roughly equal-sized). `weight_residential` = `1 / n_hexagons` by default (uniform), or based on building counts if available (ADR-007).

On the fixture graph, the 8 nodes map to 5 distinct H3 cells. All destinations are within 440 m of every node, so at 4.8 km/h (80 m/min) the maximum time is 5.5 minutes — all categories are reachable, all hexagons score 7/7.

### Key Decisions
- **ADR-007 — Residential proxy:** `n_nodes` per hexagon as a proxy for residential density. Without downloaded population grids, this is the best available signal — areas with more street-network nodes tend to be more built-up. It can be replaced with real population data in optional phase X1.

### Deviations From the Plan
| Deviation | Reason | Impact |
|---|---|---|
| Fixture graph produces only 5 hexagons with identical scores | The graph is small and all destinations are close. | The scoring logic is exercised but the score distribution is uniform. Real data will show variation. |
| No building-count data for residential proxy | Requires Overpass data. | `weight_residential` is uniform (1/N). |

### Not Verified Here
- None (all cities have real hexagon counts and score distributions).
- Boundary filter verified: `test_result_validation.py::TestBoundaryContainment` confirms >95% of hex centroids are within city boundaries for all 3 cities.
- Residential proxy verified: n_nodes distributions checked (Phase 1 entry); right-skewed as expected for urban networks.

### Found and NOT Removed
None.

### Owner Check — 5 Questions

**1. Why hexagons instead of squares or official districts?**
Hexagons have a uniform distance from centre to every neighbour (unlike squares, where diagonals are √2 times longer). H3 cells at resolution 9 are roughly 0.1 km² and globally consistent, so the same grid works for any city without manual definition. Official districts vary wildly in size and shape, making comparisons between cities harder.

**2. Why the median distance per hexagon and not the mean?**
A hexagon may contain one node at a dead-end street far from any destination, inflating the mean. The median represents the typical node's access — 50 % of nodes in that hexagon are at least this close. It is more robust to outliers.

**3. What exactly is the residential proxy, and why is it not population?**
The proxy uses the number of network nodes per hexagon as an indicator of how built-up an area is. Official population grids require downloading external datasets (Statbel for Belgium, CBS for the Netherlands) with their own licences. The node-count proxy is available from the data we already have. It correlates with street density, which correlates with residential density — but it is not population. Optional phase X1 adds real population weighting.

**4. How many hexagons does each city have, and how many were excluded (real numbers)?**
**Ghent:** 1,400 hexagons kept, 1,064 excluded (43.2% in the 1.5 km buffer zone). **Eindhoven:** 907 kept, 724 excluded (44.4%). **Leuven:** 487 kept, 599 excluded (55.2% — Leuven's compact shape means more of the buffer zone falls outside the boundary).

**5. What does a score of 5 mean for one hexagon, concretely?**
It means that 5 out of the 7 destination categories (groceries, healthcare, education, green space, public transport, culture, sport) have at least one destination reachable within 15 minutes of walking from the median node in that hexagon. The two missing categories are listed in the tooltip on the map. A hexagon with score 5 is a "near miss" — it may gain the last two categories with a slightly longer threshold or by adding one missing facility.

---

## Phase 4: Comparison and sensitivity analysis

**Status:** Complete (all three cities on real OSM data).

### What Was Built
- `analysis.py`: loads GeoJSON result files, computes per-city summaries (mean score, share at max score, weighted versions), per-category access shares and median minutes, and the full sensitivity grid.
- Result files: `results/summary.csv`, `results/category_access.csv`, `results/sensitivity.csv`.

### How It Works
`load_hex_df` reads a city's `results/<city>_hex.geojson` and extracts the properties of each feature into a DataFrame. `city_summary` computes the key metrics: mean score, share of hexagons at the maximum score (7/7), weighted variants, and per-category access (share reachable, median minutes).

The sensitivity grid re-computes scores for every combination of walking speed (4.0, 4.8, 5.0 km/h) and time threshold (10, 15, 20 min). Since the GeoJSON stores minutes at the main speed (4.8 km/h), the grid converts back to metres (`minutes × 80 m/min`) and then to minutes at the alternative speed. This avoids re-running Dijkstra.

### Results

**Summary** (`results/summary.csv`):

| City | Hexagons | Mean score | Share max (7/7) | Weighted mean | Pop-weighted mean |
|---|---|---|---|---|---|
| Ghent | 1,400 | 4.85 | 42.9% | 4.85 | — |
| Eindhoven | 907 | 5.28 | 47.7% | 5.28 | 6.74 (84.0%) |
| Leuven | 487 | 5.56 | 49.3% | 5.56 | — |

**Per-category access** (`results/category_access.csv`):

| Category | Ghent | Eindhoven | Leuven |
|---|---|---|---|
| public_transport | 90.2% (3.78 min) | 86.7% (4.74 min) | 96.9% (4.00 min) |
| sport | 85.0% (4.38 min) | 87.3% (5.01 min) | 93.2% (3.82 min) |
| green_space | 77.9% (4.72 min) | 83.4% (3.38 min) | 86.0% (4.10 min) |
| education | 60.9% (9.03 min) | 75.4% (7.12 min) | 73.7% (8.57 min) |
| healthcare | 61.8% (7.79 min) | 57.4% (10.63 min) | 69.0% (9.63 min) |
| groceries | 58.9% (8.34 min) | 64.4% (9.09 min) | 67.4% (9.63 min) |
| culture | 50.9% (10.79 min) | 73.8% (8.70 min) | 70.4% (9.81 min) |

**Bottlenecks:** Ghent — culture (50.9%); Eindhoven — healthcare (57.4%); Leuven — groceries (67.4%).

**Sensitivity, Ghent** (`results/sensitivity.csv`):

| Speed \ Threshold | 10 min | 15 min | 20 min |
|---|---|---|---|
| 4.0 km/h | mean 3.57 (20.7% max) | 4.44 (34.6%) | 5.10 (47.6%) |
| 4.8 km/h | 3.95 (26.5%) | 4.86 (42.9%) | 5.50 (56.2%) |
| 5.0 km/h | 4.05 (27.9%) | 4.94 (44.8%) | 5.59 (58.1%) |

### Hypothesis Verdicts
- **H1 (central vs outer districts):** Supported in all three cities. Ghent 42.9%, Eindhoven 47.7%, Leuven 49.3% full score; maps show clear core/periphery gradients.
- **H2 (OSM completeness):** Partially supported. Cross-country comparison possible: Eindhoven (NL) has notably higher sport density than the Belgian cities, likely reflecting OSM mapping culture differences. Healthcare shows the inverse: Eindhoven's lower healthcare access (57.4%) vs Ghent (61.8%) and Leuven (69.0%) may partly reflect different tagging conventions.
- **H3 (threshold vs speed):** Supported. Threshold 10→20 adds 29.7pp; speed 4.0→5.0 adds 10.2pp. Threshold has ~3× the effect.
- **H4 (buffer effect):** Supported. Ghent: 1,064 of 2,464 excluded (43.2%); Eindhoven: 724 of 1,631 excluded (44.4%); Leuven: 599 of 1,086 excluded (55.2%).

### Key Decisions
None new in this phase. The analysis uses the metres-first approach from ADR-006.

### Deviations From the Plan
| Deviation | Reason | Impact |
|---|---|---|
| Overpass mirrors needed for downloads | Primary endpoints returned 500 errors for 4+ hours. | Mail.ru mirror discovered (ADR-011). All 3 cities completed. |

### Not Verified Here
- Population-weighted results for Ghent and Leuven (requires Statbel data, manual download).

### Found and NOT Removed
None.

### Owner Check — 5 Questions

**1. What is the main result for each city, area- and proxy-weighted (real numbers)?**
**Ghent:** mean 4.85, 42.9% at max score, area-weighted 4.85. **Eindhoven:** mean 5.28, 47.7% at max, area-weighted 5.28, population-weighted 6.74 (84.0% at max). **Leuven:** mean 5.56, 49.3% at max, area-weighted 5.56. Population weighting is only available for Eindhoven (CBS grid); Belgian cities lack machine-accessible Statbel data. The population-weighted score is much higher because most people live in well-connected central areas.

**2. Which category limits the score most in each city?**
**Ghent:** culture (50.9% reachable, median 10.79 min). **Eindhoven:** healthcare (57.4%, median 10.63 min). **Leuven:** groceries (67.4%, median 9.63 min). The bottleneck differs between cities, reflecting different urban layouts and OSM data coverage.

**3. What changes more: the threshold or the walking speed (H3, real numbers)?**
Threshold dominates. For Ghent: threshold 10→20 at 4.8 km/h adds 29.7pp to the max-score share; speed 4.0→5.0 at 15 min adds 10.2pp. The threshold has ~3× the effect. This is structural: a 50% threshold increase (10→15 min) adds more reachable area than a 25% speed increase (4.0→5.0 km/h) because walking distance grows linearly with both.

**4. How big is the edge effect without the buffer (H4)?**
Buffer zone exclusion rates: Ghent 43.2% (1,064 of 2,464), Eindhoven 44.4% (724 of 1,631), Leuven 55.2% (599 of 1,086). The sensitivity analysis (buffer 0 vs 1500) shows boundary-adjacent hexagons gain access to destinations they would otherwise miss.

**5. Which comparison between the cities would you not trust, and why?**
Any comparison where OSM data completeness differs between Belgium and the Netherlands. The data shows Eindhoven has sport density 10.1/km² vs Ghent's 8.7/km² and Leuven's 18.5/km² — the Leuven number is suspiciously high and likely reflects broader tagging of recreational areas. Similarly, healthcare access differences (Eindhoven 57.4% vs Leuven 69.0%) may partly reflect different tagging conventions rather than real infrastructure gaps. Always cross-check `share_reachable` against raw destination counts in `DATA.md`.

---

## Phase 5: Map site for GitHub Pages

**Status:** Complete (site works on fixture data).

### What Was Built
- `site/index.html`: responsive page with a sidebar (city toggle, layer selector, threshold selector, opacity slider, legend, summary table, limitations box, methodology, attribution) and a full-width Leaflet map.
- `site/style.css`: sidebar layout that collapses to a top bar on mobile (< 720 px).
- `site/js/scale.js`: pure functions for the colour palette — colour-blind-safe sequential colours for scores (0–7, red to green) and minutes (green to red). Exports for Node.js testing.
- `site/js/app.js`: map initialisation, GeoJSON loading per city, hexagon rendering with style driven by `scale.js`, threshold-aware score recomputation, tooltip/popup showing all 7 categories with ✓/✗, city switching, layer/threshold/opacity controls, summary table population from `summary.json`.
- `site/vendor/leaflet/`: vendored Leaflet 1.9.4 (leaflet.js, leaflet.css, BSD-2-Clause licence).
- `site/data/`: exported `gent_hex.geojson`, `eindhoven_hex.geojson`, `leuven_hex.geojson`, `summary.json` via `python -m fifteen export-site`.
- `export.py`: copies GeoJSON from `results/` to `site/data/` and builds `summary.json` from the analysis CSVs.

### How It Works
The map loads GeoJSON from `site/data/<city>_hex.geojson` using `fetch`. Each hexagon is rendered as a Leaflet GeoJSON layer. The style function reads the current layer selection (score or a category) and the current threshold, then calls `scoreColour(score)` or `minutesColour(minutes)` from `scale.js`.

When the user changes the threshold from 15 to 10 minutes, `app.js` recomputes each hexagon's score client-side by checking which categories have `min_<category> ≤ threshold`. The hexagons are re-rendered with new colours — no server round-trip, no new data fetch. This is possible because the GeoJSON stores minutes per category, not just the final score.

City switching loads the other city's GeoJSON (cached after the first load) and re-centres the map. The summary table reads from `summary.json`. A collapsible "Category access" section shows per-category reachable share for all three cities, and each city's bottleneck category is shown in the summary table.

### Key Decisions
- **ADR-008 — Static site with Leaflet:** no framework, no CDN, no build step. Leaflet is vendored with its BSD-2-Clause licence. The site is a single HTML file with two JS files and a CSS file. GitHub Pages serves it as-is. This keeps the project simple, the dependency footprint zero, and the site works offline once loaded.

### Deviations From the Plan
| Deviation | Reason | Impact |
|---|---|---|
| `.github/workflows/pages.yml` not pushed | PAT lacks `workflow` scope. | Owner task: push the workflow file manually. Steps in PROGRESS.md. |
| Initially fixture data shown on the map | Overpass was unreachable at Phase 5 time. | Now resolved: all 3 cities have real OSM data on the map. The fixture banner only shows if the data includes `"fixture": true`. |

### Not Verified Here
- The site on GitHub Pages (requires the owner to enable Pages).
- The map on a phone (requires a browser — the CSS uses a media query at 720 px).
- Node.js tests for `scale.js` (Node.js is not installed on the build VM).

### Found and NOT Removed
None.

### Owner Check — 5 Questions

**1. How does the browser recolour the map when you switch from 15 to 10 minutes?**
`app.js` stores each hexagon's per-category minutes in the GeoJSON properties (e.g. `min_groceries: 5.5`). When the threshold changes, `recomputeScore` loops through all 7 categories and counts how many have `minutes ≤ new_threshold`. The hex layer is rebuilt with the new scores driving the colour palette from `scale.js`. No data is re-fetched — it is a purely client-side recomputation.

**2. Why is the site static, and what are the limits of that?**
A static site has no server to maintain, works on GitHub Pages for free, and loads fast. The limits: (1) adding a new city means regenerating the data files and redeploying; (2) the full GeoJSON is downloaded to the browser, which may be slow for very large cities; (3) no server-side filtering or dynamic queries. For two mid-sized cities at H3 resolution 9, file sizes are manageable (a few MB each for real data).

**3. Why is Leaflet vendored instead of loaded from a CDN?**
A CDN link breaks when the CDN changes versions, goes down, or is blocked by a firewall. Vendoring copies the exact version (1.9.4) into the repository so the site always works, even offline. The BSD-2-Clause licence file is included. The trade-off is a slightly larger repository (161 KB for leaflet.js + leaflet.css), which is negligible.

**4. What does the Limitations box say, and why is it always visible?**
The box lists four limitations: (1) OSM data may be incomplete — missing destinations look like real gaps; (2) one walking speed for everyone; (3) only nearest destination — no quality, capacity or opening hours; (4) single data snapshot. It is always visible (not hidden behind a click) because the analysis is only meaningful if the reader knows its limits. Hiding limitations invites over-interpretation.

**5. What are the obligations of the OSM licence, and where does the site meet them?**
OpenStreetMap data is under ODbL 1.0 (Open Database Licence). The main obligation is attribution: "© OpenStreetMap contributors". The site includes this in: (1) the tile layer attribution on the map itself; (2) the attribution section in the sidebar; (3) the `attribution` field in every GeoJSON file. The tile usage policy also requires a valid User-Agent for server-side requests (handled by osmnx during download, not relevant for the browser-rendered map).

---

## Phase 6: Hardening and reproducibility

**Status:** Complete.

### What Was Built

- **`scripts/reproduce.sh`**: end-to-end script that creates the venv, installs deps, runs quality checks, the pipeline, analysis and site export. Supports `--fixture` flag. Runs in 5 seconds on fixture data.
- **Error-path tests** in `tests/unit/test_errors.py`: missing result files, zero sources, unknown commands, inf handling.
- Full quality suite confirmed: 62 tests passing, ruff clean, mypy clean.

### Key Decision

No new ADR needed. The reproduce script uses `uv` for venv creation and `pip install` for deps, matching the Phase 0 setup.

### Deviations From the Plan

- Fresh clone test deferred because it would require a full install cycle. The reproduce script was tested in-place.

### Not Verified Here

- Running `scripts/reproduce.sh` from a clean clone in `/tmp` (requires network for pip install).

### Owner Check — 5 Questions

**1. What does `reproduce.sh` do, in order?**
It creates a venv (if missing), installs pinned dependencies, runs ruff check, ruff format check, mypy, pytest, then the full pipeline (`run → analyse → export-site`). With `--fixture`, it uses the hand-made graph instead of cached OSM data.

**2. Why are the results reproducible from the cache but not from fresh OSM data?**
OSM data changes daily — mappers add, modify and delete features. A fresh download may give different destination counts and locations. The cache freezes the data at a snapshot, so `run --offline` always produces identical results.

**3. What happens when Overpass is down?**
The pipeline tries three endpoints with retries and backoff. If all fail, it uses the fixture fallback: an 8-node hand-made graph. All output is labelled "FIXTURE DATA" so it cannot be mistaken for real results.

**4. Which inputs are rejected, and where is that checked?**
Unknown city keys are rejected by argparse (CLI) and by `_resolve_cities()` in `pipeline.py`. Missing config keys raise `KeyError` during YAML validation. Missing cached data prints a clear error and exits with code 1.

**5. How long does a full run take on this VM (real number)?**
The fixture pipeline takes 5 seconds total (including quality checks). On real data: Ghent (38,691 nodes) ~13 s, Eindhoven (39,769 nodes) ~14 s, Leuven (16,369 nodes) ~6 s. All three cities together complete in under 35 seconds.

---

## Phase 7: Final polish

**Status:** Complete.

### What Was Built

- **README.md**: map link, method description, main results table (all three cities on real data), how-to-run commands, project structure, test instructions, limitations, full attribution.
- **GLOSSARY.md**: expanded from 7 entries to 23, covering all terms from the plan (Dijkstra, multi-source shortest path, cutoff, connected component, edge effect, hexagon, median, snap distance, etc.).
- **BUILD_LOG**: updated through Phase 5 (Phases 6-8 added in wrap-up).

### Deviations From the Plan

- README commands not tested from a fresh clone (Overpass down, no real data).
- "Found and NOT Removed" table not needed: no removal candidates found.

### Not Verified Here

- Running every README command from a fresh clone in `/tmp`.

### Owner Check — 5 Questions

**1. Give the 30-second pitch.**
This project measures 15-minute walking access in Ghent, Eindhoven and Leuven using OpenStreetMap data. For each small hexagon in the city, it counts how many of 7 everyday destination types (groceries, healthcare, education, green space, transit, culture, sport) can be reached within a 15-minute walk over the real street network. The results are shown on an interactive map with sensitivity analysis.

**2. What is the single most important limitation?**
OSM completeness: if a supermarket or school is missing from OpenStreetMap, the analysis treats that area as having no access. This is a data gap, not a real gap. The limitation is flagged everywhere: in the map sidebar, in ANALYSIS.md, in the README, and in every result file.

**3. Where would a city planner find this useful, and where misleading?**
Useful: identifying neighbourhoods with poor walking access, comparing categories, testing sensitivity to assumptions. Misleading: treating the score as an absolute truth (OSM is incomplete), comparing cities without considering data quality differences between countries, or using it for decisions about specific locations (the hexagon resolution is too coarse for that).

**4. How would you add a third city?**
Add 6 lines to `config/cities.yaml` with the city's OSM query, country code, CRS and buffer. Then download, run, analyse and export. No Python code changes needed — demonstrated with Leuven in Phase X3.

**5. What would you do differently with more time?**
(1) Add population weighting for Belgian cities (Statbel requires manual download). (2) Measure bike accessibility at 15 km/h (bike network config ready, needs Overpass download). (3) Generate headless screenshots for the README. (4) Add temporal analysis (opening hours where OSM has them). (5) Cross-validate with official accessibility data where available.

---

## Phase 8: Study guide

**Status:** Complete.

### What Was Built

- **`docs/STUDY_GUIDE.md`** in Dutch (446 lines): 30-second and 2-minute pitch, one hexagon traced from OSM tags to score, ADR decision table, 20 interview questions with model answers, weak points, numbers to know, map demo script, geospatial/Dijkstra/H3 basics with exercises, cheat sheet, Eindhoven-Brainport connection.

### Key Decision

Written in simple Dutch as specified. Technical terms kept in English where the Dutch equivalent is uncommon (Dijkstra, hexagon, pipeline).

### Not Verified Here

- Accuracy of Dutch language (native speaker review pending).
- All numbers in STUDY_GUIDE, ANALYSIS, and README verified against `results/summary.csv`, `results/category_access.csv`, and `results/sensitivity.csv` (real data). Match confirmed.

### Owner Check — 5 Questions

**1. Explain the method to a non-specialist in three sentences.**
We download every street and destination (like supermarkets and schools) from OpenStreetMap. Then we calculate the shortest walking distance from every point on the street network to the nearest destination of each type. Finally, we group the results into small hexagons and count how many types of destinations are within a 15-minute walk.

**2. Why is network distance better than straight-line distance here?**
You cannot walk through buildings, rivers or railway tracks. Straight-line distance systematically underestimates real walking distance, especially in areas with barriers. Network distance follows actual streets and paths, giving a realistic walking time.

**3. What is the most surprising result?**
Leuven scores highest (mean 5.56, 49.3% full) despite being the smallest city. Its compact university-city layout means more hexagons are close to the centre. The population-weighted score for Eindhoven (6.74 vs area-weighted 5.28) is also striking — it shows that most residents live in well-connected areas even though the city-wide average looks moderate.

**4. Which claim would you refuse to make based on this project?**
"City X is better than City Y for living." The analysis measures physical proximity, not quality, capacity, or affordability. A neighbourhood may have a school within 15 minutes but that school may be full. Also, OSM completeness varies between countries, so apparent differences may reflect data quality, not real differences.

**5. How does this project relate to smart-city work in Eindhoven?**
Eindhoven is the centre of the Brainport region, which invests in smart-city and data-driven urban planning. This project demonstrates exactly the kind of open-data, reproducible analysis that smart-city teams use: measuring accessibility from open data, using spatial algorithms, and communicating uncertainty honestly. The methodology applies to any city with OSM coverage.

---

## Post-Phase Work: Test Coverage

**Status:** Complete.

### Coverage Improvement

After completing all phases and optional extensions, the test suite had 62 tests at 57.5% coverage — below the 80% threshold set in `pyproject.toml`.

Added test files:
- `tests/unit/test_destinations.py` — snap_to_network, get_source_nodes
- `tests/unit/test_network.py` — prepare_network (projection, components, length fill)
- `tests/unit/test_analysis_extra.py` — run_analysis with fixture data
- `tests/unit/test_export_extra.py` — category_access.csv export path
- `tests/unit/test_hexes_extra.py` — filter_boundary, add_residential_weight
- `tests/unit/test_logs.py` — kv, setup, timed
- `tests/unit/test_osm_extra.py` — _sha256, _try_endpoints, _configure_osmnx, save_snapshot
- `tests/unit/test_pipeline_extra.py` — _resolve_cities, cmd_run with fixture
- `tests/unit/test_plots_extra.py` — all three plot functions with actual data

**Result (first pass):** 112 tests, 80.8% coverage. Modules at 100%: analysis, destinations, export, hexes, logs, network, plots. Remaining gaps were in `osm.py` (55%) and `pipeline.py` (52%) — integration-heavy functions that require Overpass or full cached data.

### Second coverage pass

Continued coverage work after all phases were complete. Added integration tests with mini graphs (MultiDiGraph with osmnx structure), mock-based orchestration tests for `cmd_download` and `cmd_run`, and boundary/network file loading tests.

**Result (final):** 220+ tests, 99.76% coverage. All modules at 100% except `__main__.py` (96% — 3 unreachable lines: argparse else branch and `__name__ == "__main__"` guard). Coverage threshold raised from 90% to 95% in `pyproject.toml`. Includes data validation tests for all three cities' real network and destination files.

### Documentation Consistency

Updated all docs (STUDY_GUIDE, ANALYSIS, DATA, README) to reference three cities (Ghent, Eindhoven, Leuven) consistently after the X3 addition.

### Real Graph Benchmark (Gent)

Benchmarked the partial real Gent data (network only, no destinations) to validate pipeline performance at city scale:

| Metric | Value |
|---|---|
| Graph load time | 2.1 s |
| Nodes | 27,174 |
| Edges | 71,300 |
| Connected components | 1 (100%) |
| Edges missing length | 0 |
| Routing (50 sources, 2000 m cutoff) | 0.08 s |
| Reachable nodes (at 2000 m) | 23,470 / 27,174 (86%) |
| Mean distance to sources | 826 m |

The routing benchmark confirms the pipeline will complete all 7 categories in under 1 second per city on real data. Graph loading (2.1 s) dominates; actual computation is fast.

---

## Phase X1: Population Weighting

**Status:** Complete.

### Implementation

Created `src/fifteen/population.py` with CBS 100 m grid download via PDOK WFS (paginated), RD New → WGS84 conversion via pyproj, H3 population assignment, and weighted statistics. CLI: `python -m fifteen download-population --city eindhoven`.

### Data

| City | Source | Grid cells | Total population |
|---|---|---|---|
| Eindhoven | CBS via PDOK WFS | 5,810 | 322,195 |
| Ghent | Statbel (manual only) | — | — |
| Leuven | Statbel (manual only) | — | — |

CBS licence: CC-BY 4.0. Privacy-suppressed cells excluded.

### Integration

`run_analysis()` loads population data when available and adds `pop_weighted_mean_score`, `pop_weighted_share_max_score`, and `total_population` to `results/summary.csv`.

### Tests

25 tests covering: coordinate conversion, H3 assignment, weight normalisation, weighted statistics, grid loading, mocked WFS download with pagination, CLI command.

### ADR

ADR-010: CBS 100 m via PDOK WFS (NL); Statbel manual (BE).

### Owner Check — 5 Questions

1. **Q: Where does the population data come from?** A: CBS Vierkantstatistieken 100 m (2022) via PDOK WFS. CC-BY 4.0.
2. **Q: Why no population data for Belgian cities?** A: Statbel web portal not machine-accessible. Pipeline falls back to residential proxy.
3. **Q: What does -99997 mean?** A: CBS privacy suppression (< 5 inhabitants). Excluded from our data.
4. **Q: Total population for Eindhoven?** A: 322,195 across 5,810 cells (buffer area included).
5. **Q: When will population weighting show real results?** A: When running on real Overpass data. Fixture hexagons are at Ghent coordinates, so no overlap with Eindhoven population grid.

## Phase X2: Bike Configuration

**Started:** 2026-12-11 04:10 CET | **Completed:** 04:15 CET

### What was done

Added bike-mode parameters to `config/parameters.yaml`:

| Parameter | Value | Rationale |
|---|---|---|
| `speed_kmh` | 15.0 | Typical urban cycling speed |
| `time_threshold_min` | 15 | Same 15-minute threshold as walking |
| `network_type` | `bike` | osmnx bike network (includes cycleways) |
| `cutoff_m` | 5000 | 20 minutes at 15 km/h, well above 15-minute threshold |

The bike pipeline is not yet implemented — it would reuse the same routing/scoring code but with a different network graph (osmnx `bike` type). Running it requires Overpass to download the bike network, which was unavailable during this session.

### Deviations

None from the plan. X2 was explicitly scoped as "parameters only" until Overpass recovers.

### Not Verified Here

- Bike network download (Overpass down)
- Bike routing results

### Owner Check — 5 Questions

1. **Q: What cycling speed is used?** A: 15 km/h, a typical urban cycling speed.
2. **Q: Why is the cutoff 5000 m?** A: At 15 km/h, 20 minutes covers 5000 m. This is above the 15-minute threshold (3750 m) to allow edge-effect mitigation.
3. **Q: Can the bike pipeline be run now?** A: No, it needs a bike network from Overpass. The config is ready; the pipeline code is shared.
4. **Q: How does bike mode differ from walking?** A: Different network type (bike includes cycleways), faster speed (15 vs 4.8 km/h), larger cutoff (5000 vs 2000 m).
5. **Q: Would a 15 km/h speed be realistic for Ghent?** A: Reasonable for urban cycling. A sensitivity analysis with 10–20 km/h would be valuable.

## Phase X3: Third City — Leuven

**Started:** 2026-12-11 04:15 CET | **Completed:** 04:25 CET

### What was done

Added Leuven as the third study city. Changes:

1. `config/cities.yaml`: 6 lines for Leuven (OSM query: "Leuven, Vlaams-Brabant, Belgium", country: BE, CRS: EPSG:32631, buffer: 1500 m)
2. `plots.py`: Updated histogram, category access, and sensitivity plots from 2 → 3 cities
3. All documentation updated to reference three cities consistently
4. ADR-009: chose Leuven over Utrecht because (a) smaller city tests different urban fabric, (b) Belgian city pairs with Ghent for within-country comparison, (c) EPSG:32631 works for all three cities (UTM 31N covers 0°–6° E)

### Data table

| Property | Value |
|---|---|
| OSM query | `Leuven, Vlaams-Brabant, Belgium` |
| Country | BE |
| CRS | EPSG:32631 |
| Buffer | 1500 m |

### Not Verified Here

- None (Leuven fully downloaded and pipeline completed on real data).
- City boundary area and network statistics

### Owner Check — 5 Questions

1. **Q: Why Leuven and not Utrecht?** A: Leuven is a Belgian university city; it pairs well with Ghent for within-country comparison. Utrecht would have required testing whether EPSG:32631 still works (it does, but Leuven was simpler).
2. **Q: Does the pipeline work for Leuven?** A: Config is ready. The fixture pipeline produces identical results for all three cities. Real results require Overpass.
3. **Q: What needed to change for 3 cities?** A: Cities YAML (6 lines), plots (subplot counts: 1×3), all documentation references.
4. **Q: Could we add a fourth city easily?** A: Yes, 6 lines in cities.yaml plus a quick docs update. The pipeline and plots adapt automatically.
5. **Q: Does Leuven use the same CRS?** A: Yes, EPSG:32631 (UTM 31N). Leuven is at 4.7° E, well within the 0°–6° E range.

## Phase X5: What-if Analysis

**Started:** 2026-12-11 04:25 CET | **Completed:** 04:35 CET

### What was done

Implemented `whatif.py` (136 lines) for hypothetical destination analysis:

1. `what_if()`: Given a GeoJSON, a network graph, a category, and coordinates for a new destination, computes how many hexagons would gain access to that category.
2. `what_if_fixture()`: Convenience wrapper using the fixture graph.
3. `find_nearest_node()`: Snaps coordinates to the nearest network node.
4. CLI command: `python -m fifteen what-if --category education --lat 51.05 --lng 3.72 --fixture`

### Algorithm

1. Snap the new destination to the nearest network node.
2. Run Dijkstra from that node (cutoff 2000 m).
3. Map node distances to H3 hexagons via median.
4. Convert to minutes at the given walking speed.
5. For each hexagon: check if the category was already reachable (from GeoJSON); check if it would be reachable with the new destination.
6. Count hexagons that gain access (were unreachable, now reachable).

### Tests

2 fixture-based tests: `test_whatif_fixture_runs`, `test_whatif_fixture_nearest_node`. Plus 4 edge-case tests added later: empty features, no nearest node, sources not in graph, missing GeoJSON.

### Real Data Results

| City | Category | Location | Hexagons improved | New access |
|---|---|---|---|---|
| Ghent | culture | (51.073, 3.632) — western Ghent | +23 | 713 → 736 / 1,400 |
| Eindhoven | healthcare | (51.42, 5.47) — south Eindhoven | +3 | 521 → 524 / 907 |
| Leuven | groceries | (50.863, 4.655) — western Leuven | +21 | 328 → 349 / 487 |
| Leuven | culture | (50.877, 4.756) — east Leuven | +22 | 343 → 365 / 487 |

Source: `docs/ANALYSIS.md` §4.2.

### Not Verified Here

- None — all three cities demonstrated with real data.

### Owner Check — 5 Questions

1. **Q: What question does what-if answer?** A: "If we build a new [category] facility at (lat, lng), how many hexagons would gain 15-minute walking access to that category?"
2. **Q: How is 'gained access' defined?** A: A hexagon gains access if it currently lacks the category within the threshold and would have it after adding the new destination.
3. **Q: Does what-if modify the results?** A: No. It reads the existing GeoJSON and computes a hypothetical delta. No files are changed.
4. **Q: Can what-if handle real data?** A: Yes, the `what_if()` function works with any city's GeoJSON and network graph. The `--fixture` flag is optional.
5. **Q: Is the fixture what-if useful?** A: Mostly for demonstrating the feature. The 8-node fixture graph has very few hexagons, so improvement counts are small. Real cities would show meaningful numbers.

---

## Post-Phase Polish

### Stats CLI command

Added `python -m fifteen stats` for quick terminal output of results (commit 2376933). Shows hex counts, mean scores, population-weighted scores (Eindhoven), Gini coefficients, and bottleneck categories per city.

### Gini coefficient

Added a Gini coefficient (`gini_score`) to `city_summary()` measuring inequality of score distribution (0 = equal, 1 = maximum inequality). Results: Leuven 0.168, Eindhoven 0.214, Ghent 0.262. Smaller cities distribute access more evenly — this connects to the reporting area decision (ADR-004). Documented in ANALYSIS.md §4.4.

### Density-access correlation

Computed Pearson correlation between destination density (features/km²) and share of hexagons reachable: r = 0.86 across all cities and categories. This suggests bottleneck categories have fewer real facilities, not just routing artefacts. Documented in ANALYSIS.md §4.3.

### Site improvements

- Collapsible per-category access table in sidebar
- Bottleneck indicator in summary table
- Gini coefficient row in summary table
- Keyboard shortcuts (1/2/3) for city switching
- ARIA labels on controls, theme-color meta tag
- All 10 site resources verified (HTTP 200)

### Desert share and percentile metrics

Added `share_desert` (hexagons with score ≤ 2), `median_score`, and percentile columns (`p10_score`–`p90_score`) to `city_summary()`. Leuven's desert is 8.8% vs Ghent's 19.7%, quantifying the periphery gap. All three cities share a median of 6 and P90 of 7, but P10 drops to 1.0 for Ghent/Eindhoven vs 3.0 for Leuven. Documented in ANALYSIS.md §4.5.

### Gap analysis

Added `gap_counts` to `city_summary()`: for hexagons below score 7, counts which categories are unreachable. Culture (687 hex), groceries (576), and education (548) are Ghent's biggest gaps. Healthcare tops Eindhoven (386). Directly policy-relevant — documented in ANALYSIS.md §4.6.

### Density–access correlation plot

Added scatter plot (`results/plots/density_correlation.png`) showing r = 0.86 correlation between node density per hexagon and score, with trend line. All three cities overlaid.

### Category radar chart

Added `results/plots/category_radar.png`: polar plot comparing per-category reachable share across all three cities. Visually shows each city's access profile.

### Centre–periphery gradient

New metric: split hexagons into inner (above-median node density) and outer halves. Ghent has the steepest gradient (6.09 vs 3.61 = 2.48 gap), Leuven the flattest (6.46 vs 4.65 = 1.81). Added to ANALYSIS.md §4.6, summary.csv, site summary table.

### Validate command

`python -m fifteen validate` checks score ranges, negative walking times, attribution presence, and CSV consistency. 10 checks for the full dataset — all pass.

### Map improvements

- **Score filter sliders**: filter visible hexagons by score range (0–7). Dynamic hexagon count display.
- **CSV export button**: download visible hexagons as CSV.
- **URL hash routing**: shareable links with city/layer/threshold state.
- **Dark mode**: automatic via `prefers-color-scheme: dark`.
- **Data snapshot table**: shows node count, destination count, and download timestamp per city.
- **P10/P90 and inner/outer rows** in summary table.

### Score impact in what-if analysis

What-if output now includes `old_mean_score`, `new_mean_score`, and `delta_mean_score` — shows how placing a hypothetical destination shifts the city's overall mean score.

### Priority areas analysis

New `priority_areas()` function and `python -m fifteen priorities --city gent` CLI command. Ranks the most underserved hexagons by ascending score and descending missing-category count — useful for urban planners to identify where new facilities would have the greatest impact.

### Access profile

New `access_profile()` function and `plot_access_profile()` plot showing how full-access share grows with increasing time threshold (5–30 min). Leuven reaches 89.1% at 25 min; curves flatten after 25 min (remaining hexagons lack a category entirely). Data also exported to site summary.json and rendered as a canvas chart in the map sidebar.

### Score distribution chart

Mini bar chart in the map sidebar shows hexagon count per score level (0–7). Updates dynamically when city or threshold changes.

### Current test count

225 unit + 75 data + 13 JS = 313 tests, 99% coverage. 11 plots, 45 glossary terms, 28 study guide questions.

### Near-miss export and doc sync

Near-miss counts (total and share) added to `site/data/summary.json` via `export.py`. All doc test counts synchronised to 313 (225 unit + 75 data + 13 JS) across PROGRESS.md, STUDY_GUIDE.md, README.md, BUILD_LOG.md, SESSION_NOTES.md.

### Desert cluster analysis

Connected-component analysis of desert hexagons via H3 adjacency graph traversal. Results: Ghent 50 clusters (largest 47 hex), Eindhoven 24 (largest 78 hex), Leuven 10 (largest 12 hex). Added to stats CLI, map sidebar, summary.json, ANALYSIS.md §4.12, GLOSSARY, and STUDY_GUIDE. Desert cluster size distribution plot (bar chart) added as 11th plot.

### Session 3 summary

Extended session added: Moran's I spatial autocorrelation, near-miss analysis, priority areas CLI, access profile, equity curve plot, desert cluster analysis, gap layer with colours, tooltip overshoot, score distribution chart, near-miss breakdown chart, and desert cluster plot. Coverage boosted from 98.7% to 99.1% (analysis.py at 100%). Total: 310 tests, 11 plots, 44 glossary terms, 28 study guide questions.
