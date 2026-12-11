# Project Plan — Fifteen-Minute City: Ghent vs Eindhoven

**Status:** PLANNING — no code has been written yet.
**Owner:** Thomas Boone · **Repository:** `BooneThomas/fifteen-minute-city` · **Branch:** `main`

---

## 0. Required fields

| Field | Value |
|---|---|
| **Goal** | An open, reproducible analysis and interactive map of "15-minute city" walking access in **Ghent (BE)** and **Eindhoven (NL)**, built from OpenStreetMap. For every small hexagon: which everyday destinations can be reached within 15 minutes on foot over the real street network. A city-level comparison with a sensitivity analysis and honest limitations, published as a static map on GitHub Pages. |
| **Done when** | Phases 0–8 are complete; tests, lint and type checks pass; `scripts/reproduce.sh` regenerates every reported number from the cached data snapshot; every README command has been run from a clean clone; the map site works locally and is ready for GitHub Pages. |
| **Deadline** | 2026-12-11, 12:15 Europe/Brussels: everything committed and pushed. The build environment is temporary and disappears after that. |
| **Audience** | Job interviews (data / AI / geospatial / smart-city roles) and the MSc Applied IT at Fontys in Eindhoven (Brainport region). Portfolio project on GitHub. |
| **Project type** | Mixed: data pipeline + analysis (research-style honesty: hypotheses and analysis plan fixed before results are looked at) + static web map. |
| **Hardware** | One shared cloud VM: 2 CPU cores, 7.6 GiB RAM, about 94 GB free disk, no GPU. Another build runs on the same machine; heavy work is serialised with a shared lock. Real specs recorded in Phase 0 (`docs/ENVIRONMENT.md`). |
| **Data** | OpenStreetMap through the Overpass API (via osmnx), licence ODbL 1.0: attribution "© OpenStreetMap contributors" in the map, README and result files. Study areas are the municipal boundaries from OSM. Optional (X1): official population grids (Statbel, CBS), licences verified before use. No personal data. |
| **Owner's experience** | Strong: Python, pandas, SQL, graphs (Neo4j, multi-hop traversal), FastAPI, React, testing, CI/CD. **New:** geospatial data (coordinate reference systems, projections, geometries), OSM tagging, routing on a street network (Dijkstra), H3 hexagons, web maps with Leaflet. BUILD_LOG and STUDY_GUIDE therefore explain these step by step with small worked examples. |
| **Git host and branch** | GitHub, `main`. |
| **Language** | All files, code and commit messages in English, except `docs/STUDY_GUIDE.md` (Dutch, simple words). |
| **Presentation part** | On (study guide, §14 of the working method). |

---

## 1. Summary

The "15-minute city" is an urban-planning idea: everyday needs such as groceries, a doctor, a
school, a park and public transport should be reachable within a 15-minute walk or bike ride from
home. It is popular in policy debates, but claims about it are often made without measurement.

This project measures it for two mid-sized European cities that matter to the owner: **Ghent**
(where he studied) and **Eindhoven** (where his master starts). It uses only open data
(OpenStreetMap), real walking routes over the street network (not straight-line distance), and a
transparent method that anyone can rerun.

The pipeline: download the walking network and destinations from OSM → compute, for every
street-network node, the walking distance to the nearest destination of each category (one
multi-source Dijkstra per category) → aggregate to H3 hexagons → score each hexagon by how many
categories are within 15 minutes → compare the cities, test how sensitive the result is to the
assumptions, and show everything on a static interactive map.

### Goals
- G1. A correct, tested accessibility pipeline: network distance in metres from every node to the
  nearest destination of each category, converted to minutes by a walking speed.
- G2. Hexagon-level scores (H3 resolution 9) for both cities, area-weighted and weighted by a
  residential proxy.
- G3. An honest city comparison with a sensitivity analysis (time threshold, walking speed,
  border buffer) and explicit data-quality caveats per category and country.
- G4. A static interactive map on GitHub Pages with the limitations visible on the page.
- G5. One command that reproduces every result from the cached data snapshot; documentation that
  makes every decision and number traceable; a Dutch study guide.

### Non-Goals
- A routing engine of our own (networkx shortest paths on the OSM graph are used).
- Cycling or public-transport travel times (cycling is optional X2).
- Opening hours, service frequency, quality or capacity of destinations.
- Real-time data, a backend server, user accounts, a database.
- Policy advice or a ranking of neighbourhoods as "good" or "bad".
- Elevation, safety, pavement quality or accessibility for wheelchairs.

---

## 2. Architecture and approach

```
config/cities.yaml ─┐
config/categories.yaml ┤
                    ▼
   osm.py ── download + cache (data/, gitignored) ── snapshot metadata (timestamps, checksums)
     │
     ├─▶ network.py ─ project to UTM 31N, keep largest connected component, edge length in m
     ├─▶ destinations.py ─ tag matching → points (polygons → centroid or boundary samples)
     │                     → dedupe → snap to nearest network node (snap distance recorded)
     ▼
   access.py ─ per category: multi-source Dijkstra from all destination nodes
     │          → metres to the nearest destination for every node (pure functions)
     ▼
   hexes.py ─ node → H3 cell (res 9) → median metres per category per hex
     │         → minutes = metres / (speed in m/min) → score = number of categories ≤ threshold
     │         → weights: area, residential proxy
     ▼
   analysis.py ─ summaries, per-category tables, sensitivity grid
     ▼
   export.py ─▶ results/*.geojson|csv|png (committed, small) ─▶ site/data/*.json|geojson
                                                                   ▼
                                                     site/ (Leaflet, static, GitHub Pages)
```

**Flow of one hexagon (the flow traced in BUILD_LOG and STUDY_GUIDE):**
1. OSM nodes and ways inside the city boundary plus a 1.5 km buffer become a walking graph;
   every edge has a length in metres.
2. Every supermarket (and other grocery shop) becomes a point and is snapped to its nearest graph
   node.
3. One Dijkstra run starting from *all* grocery nodes at once gives, for every graph node, the
   distance to its nearest grocery shop.
4. The graph nodes that fall inside one H3 hexagon are collected; the median of their distances is
   the hexagon's distance to groceries.
5. At 4.8 km/h (80 m per minute), 1,200 m or less means "within 15 minutes".
6. Steps 2–5 are repeated for all seven categories; the hexagon's score is the number of
   categories within 15 minutes (0–7).

**Key design decision:** distances are computed **once in metres**. Walking speed and time
threshold are applied afterwards, so the sensitivity analysis for speed and threshold costs no
extra routing (ADR-006).

**Responsibilities:**

| Component | Responsibility |
|---|---|
| `config.py` | Load and validate the YAML configs (cities, categories, parameters). |
| `osm.py` | Boundary, walking network and destination downloads through osmnx; Overpass endpoint fallback; cache; snapshot metadata. |
| `network.py` | Projection, largest connected component, edge lengths, node coordinates. |
| `destinations.py` | Tag matching per category, polygon handling, deduplication, snapping. |
| `access.py` | Multi-source shortest-path distances; pure functions on a graph. |
| `hexes.py` | H3 assignment, aggregation, scores, weights. |
| `analysis.py` | City summaries, per-category tables, sensitivity grid. |
| `export.py` | Result files and site data; coordinate rounding; attribution fields. |
| `plots.py` | Static plots for README and docs. |
| `__main__.py` | CLI: `python -m fifteen …`. |
| `site/` | Static map (HTML, CSS, plain JavaScript, vendored Leaflet). |

---

## 3. Stack

| Choice | What | Why | Alternatives | Why not |
|---|---|---|---|---|
| Python 3.12 (the VM default is 3.9; install 3.12 in Phase 0) | Language | Owner's strongest language; best geospatial ecosystem | R, Julia | Unknown to the owner |
| osmnx | Download OSM networks, boundaries and features | Standard tool; handles Overpass queries, caching, simplification and projection | Raw Overpass queries; pyrosm on Geofabrik extracts | More code to write and test; extracts are large downloads |
| networkx | Graph and Dijkstra | Comes with osmnx; readable; multi-source Dijkstra built in | igraph; scipy.sparse.csgraph | Less readable; scipy is allowed only if networkx is measured too slow (ADR) |
| geopandas, shapely, pyproj | Geometries, projections, spatial joins | Standard geospatial stack | Plain shapely | Much more manual work |
| scipy | KD-tree for nearest-node snapping (needed by osmnx for projected graphs) | Fast nearest-neighbour lookup | scikit-learn | Not needed for projected data |
| h3 (v4) | Hexagonal grid | Equal-ish area cells, clean neighbours, widely used in mobility analytics | Square grid; administrative districts | Squares distort neighbour distances; districts differ in size and definition between countries |
| pandas, numpy | Tables and maths | Standard | polars | Owner knows pandas |
| pyyaml | Config files | Readable configs for categories and cities | JSON | Less readable for tag lists with comments |
| matplotlib | Static plots | Standard | plotly | Interactive output lives in the site |
| pytest, pytest-cov, hypothesis, ruff, mypy | Tests, coverage, property tests, lint/format, types | Same tooling as the owner's other projects | — | — |
| Leaflet 1.9.x, vendored, plain JavaScript | Web map | Small, well documented, no build step; works on GitHub Pages as is | MapLibre GL, React + deck.gl | Heavier, a build pipeline, more to explain |
| GitHub Actions | CI and Pages deployment | Repository host | — | — |

**Pinning:** exact versions (`==`) in `pyproject.toml` (extras `dev`), chosen in Phase 0 as the
newest versions that install together on Python 3.12, and recorded in ADR-001. Leaflet is copied
into `site/vendor/leaflet/` with its licence file.

**Honest weaknesses:**
- OSM completeness differs per country, city and category; a missing supermarket in OSM looks like
  a real gap. This is measured where possible (destination density per km²) and stated everywhere.
- "Nearest destination" ignores choice, quality, opening hours and capacity.
- Walking speed is one number for everyone; children, older people and people with reduced
  mobility walk slower. The sensitivity analysis shows how much this matters, not who is affected.
- The residential proxy (OSM building tags or residential land use) is not population. It is
  labelled a proxy everywhere; official population is optional X1.
- OSM changes daily. Results belong to the snapshot timestamp recorded in `docs/DATA.md`; a rerun
  on fresh data will give slightly different numbers.
- Median distance per hexagon hides variation inside the hexagon (about 0.1 km²).
- networkx is pure Python and slow on large graphs; acceptable for two mid-sized cities.

---

## 4. Data and study areas

### 4.1 Study areas (`config/cities.yaml`)
| City | OSM query | Country | CRS for metric work | Buffer |
|---|---|---|---|---|
| Ghent | `Gent, Oost-Vlaanderen, Belgium` (municipality, admin_level 8) | BE | EPSG:32631 (UTM 31N) | 1,500 m |
| Eindhoven | `Eindhoven, Noord-Brabant, Netherlands` (municipality, admin_level 8) | NL | EPSG:32631 (UTM 31N) | 1,500 m |

- Both cities lie between 0° and 6° E, so one UTM zone (31N) serves both; this keeps all metric
  work in one CRS (ADR-003).
- The network and destinations are loaded for the boundary **plus the 1.5 km buffer**, so a
  supermarket just across the border still counts for the people near the border (edge effect).
  **Results are only reported for hexagons whose centre lies inside the boundary.**
- Ghent's municipality includes the port and rural areas in the north; this is why residential
  weighting and a "residential hexagons only" view exist (ADR-004).

### 4.2 Destination categories (`config/categories.yaml`, final version fixed in Phase 1)
| # | Category | OSM tags (initial) | Notes |
|---|---|---|---|
| 1 | Groceries | `shop=supermarket\|convenience\|greengrocer\|bakery` | |
| 2 | Healthcare | `amenity=doctors\|clinic\|pharmacy`; `healthcare=doctor\|pharmacy\|clinic` | Tagging differs between countries; inspected in Phase 1 |
| 3 | Education | `amenity=kindergarten\|school` | Primary and secondary are not separable reliably in OSM |
| 4 | Green space | `leisure=park\|playground` | Large parks: boundary samples (see 4.3) |
| 5 | Public transport | `highway=bus_stop`; `railway=tram_stop\|station\|halt`; `public_transport=platform` with `bus=yes` or `tram=yes` | Dedupe within 30 m; a stop says nothing about frequency |
| 6 | Culture and community | `amenity=library\|community_centre\|arts_centre\|theatre\|cinema` | |
| 7 | Sport | `leisure=sports_centre\|fitness_centre\|pitch\|swimming_pool` | |

The score ranges from 0 to 7. If a category turns out to be unusable in one country (for example
almost no data), it is kept in the per-category table but can be excluded from the score, with an
ADR and a visible note.

### 4.3 Destination geometry rules (ADR-005)
- Points stay points.
- Polygons smaller than 1 ha → centroid.
- Polygons of 1 ha or more (mostly parks) → points sampled every 50 m along the exterior ring,
  because people enter a large park from its edge, not its centre.
- Every destination point is snapped to its nearest network node; snap distances are recorded.
  Snaps above 200 m are flagged and counted per category and city (they usually mean a mapping
  problem or a destination inside a large private area).

### 4.4 Snapshot and caching
- osmnx cache inside `data/cache/` (gitignored). Downloaded graphs saved as GraphML and
  destinations as GeoPackage in `data/` (gitignored).
- `data/snapshot.json` (committed copy in `results/snapshot.json`): download time (UTC), Overpass
  endpoint used, the `osm_base` timestamp if available, osmnx version, counts and SHA-256 of the
  saved files.
- Overpass endpoints, in order: `https://overpass-api.de/api`, then
  `https://overpass.kumi.systems/api`, then `https://overpass.private.coffee/api`. Max 3 attempts
  per endpoint with backoff. A descriptive user agent is set in osmnx settings.
- **Fallback if no endpoint works:** blocker at the top of PROGRESS; the full pipeline is built and
  tested on the hand-made fixture; the site works on fixture output, labelled **FIXTURE DATA — not
  a real city** on the page; exact steps for the owner to run the real data later.

### 4.5 Parameters (all in config; ADR-006)
| Parameter | Main value | Sensitivity values |
|---|---|---|
| Walking speed | 4.8 km/h = 80 m/min | 4.0 and 5.0 km/h |
| Time threshold | 15 min | 10 and 20 min |
| Border buffer | 1,500 m | 0 m (destinations inside the boundary only) |
| H3 resolution | 9 | — |
| Network type | osmnx `walk` | — |

### 4.6 Hypotheses (Hypothesis — not a result)
- H1. In both cities the central hexagons reach the maximum score; the difference between the
  cities lies mainly in the outer districts.
- H2. OSM completeness differs per category between Belgium and the Netherlands, so some category
  comparisons are less fair than others.
- H3. The share of residential hexagons with a full score changes more with the time threshold
  (10/15/20 min) than with the walking speed (4.0/4.8/5.0 km/h).
- H4. Removing the border buffer lowers scores mainly in hexagons within 1.5 km of the boundary.

---

## 5. Methods and algorithms

### 5.1 Network preparation (`network.py`)
1. `osmnx.graph_from_polygon(boundary_with_buffer, network_type="walk", simplify=True)`.
2. Project to EPSG:32631.
3. Keep the largest weakly connected component; record how many nodes were dropped.
4. Use the edge attribute `length` (metres); treat the graph as undirected for walking.
5. Record node and edge counts, total edge length, and memory use.

### 5.2 Accessibility (`access.py`) — pure functions
```python
def nearest_distance_m(
    graph, source_nodes: set[int], cutoff_m: float | None = None
) -> dict[int, float]:
    """Metres from every node to its nearest source node (one multi-source Dijkstra)."""
```
- `networkx.multi_source_dijkstra_path_length(G, sources, weight="length", cutoff=cutoff_m)`.
- Cutoff: 2,000 m (25 min at 4.8 km/h, more than every threshold in the sensitivity grid at every
  speed). Nodes beyond the cutoff get `inf`; `inf` is never silently turned into 0 or a number.
- A category with zero destinations gives `inf` for every node, with a warning.
- **Performance rule:** measure one category on Ghent first. If one run takes more than 60 s, write
  an ADR and switch `access.py` to `scipy.sparse.csgraph.dijkstra(..., min_only=True)` behind the
  same function signature, with a test that both give identical distances on the fixture and on a
  sample of the real graph.

### 5.3 Hexagons and scores (`hexes.py`)
1. Every node gets its H3 cell at resolution 9 (from WGS84 lat/lng).
2. Per hexagon and category: median distance over the nodes in that hexagon.
3. Hexagons without any network node are excluded and counted ("no walkable network").
4. Minutes = metres / (speed_km_h × 1000 / 60).
5. Reachable = minutes ≤ threshold. Score = number of reachable categories.
6. Only hexagons whose centre lies inside the city boundary are reported.
7. Weights: (a) area: every hexagon equal; (b) residential proxy (ADR-007, decided after the
   building-tag inventory in Phase 1). Options to compare: count of buildings tagged
   `house|residential|apartments|detached|semidetached_house|terrace`, or the count of all
   buildings inside `landuse=residential` areas. The chosen proxy is applied identically in both
   cities; its weaknesses are written next to every weighted number.

### 5.4 Analysis (`analysis.py`)
Per city, for the main parameters and for every cell of the sensitivity grid:
- share of hexagons with score 7, with score ≥ 6, and the mean score — area-weighted and
  proxy-weighted;
- per category: share of hexagons within the threshold, and the weighted median minutes;
- destination density per km² per category (data-quality context, H2);
- for H4: the score change per hexagon without buffer, by distance band to the boundary
  (0–500 m, 500–1,500 m, > 1,500 m).
Results are kept separate from their interpretation in `docs/ANALYSIS.md`.

---

## 6. Interfaces: CLI and map site

### 6.1 CLI (`python -m fifteen`)
```
python -m fifteen download --city gent|eindhoven|all      # cache OSM data, write snapshot metadata
python -m fifteen inspect  --city ...                     # data card numbers for docs/DATA.md
python -m fifteen run      --city gent|eindhoven|all [--offline]   # access → hexes → results
python -m fifteen analyse                                 # summaries + sensitivity → results/
python -m fifteen export-site                             # results → site/data/
python -m fifteen run --fixture                           # the whole pipeline on the hand-made fixture
```
`--offline` refuses to download and uses only the cache. Exit codes: 0 success, 1 user error
(message on stderr), 2 internal error. Logging: one line per step, key=value, with timings.

### 6.2 Result files (committed, small)
- `results/<city>_hex.geojson`: one feature per hexagon; properties `h3`, `score`,
  `min_<category>` (minutes, `null` if unreachable within the cutoff), `weight_area`,
  `weight_residential`, `n_nodes`; coordinates rounded to 5 decimals; a top-level `attribution`
  and `snapshot` member.
- `results/summary.csv`, `results/category_access.csv`, `results/sensitivity.csv`,
  `results/buffer_effect.csv`, `results/snapshot.json`, `results/plots/*.png`.

### 6.3 Map site (`site/`, GitHub Pages)
- **Map:** hexagons coloured by score (0–7, a colour-blind-safe sequential palette) or, via a
  selector, by minutes to one category (with the 15-minute line marked in the legend).
- **Controls:** city toggle (Ghent / Eindhoven, the map moves to the city), layer selector, a
  threshold selector (10 / 15 / 20 min) that recolours from the stored minutes in the browser,
  opacity slider.
- **Tooltip / click:** hexagon score and minutes per category, with "not reachable within 25 min"
  where the value is null.
- **Side panel:** city summary numbers from `site/data/summary.json` (both cities side by side),
  a **Limitations** box that is always visible, "How it works" in five short steps, links to the
  repository, README and ANALYSIS.md.
- **Attribution:** "© OpenStreetMap contributors" for data and tiles; data snapshot date.
- Base map: OpenStreetMap standard tiles with attribution (light use; tile usage policy noted in
  README).
- Plain JavaScript split into `js/scale.js` (pure functions: colour scale, legend steps,
  formatting) and `js/app.js` (map, controls, data loading). Relative paths only (the site is
  served under `/fifteen-minute-city/`). No external scripts or fonts. Readable on a phone
  (≥ 360 px wide).
- Deployment: `.github/workflows/pages.yml` (official `configure-pages`, `upload-pages-artifact`,
  `deploy-pages`; triggers: push to `main`, `workflow_dispatch`), separate from `ci.yml`.
  **Pages must be enabled once by the owner** (Settings → Pages → Source: GitHub Actions); on a
  free account the repository must be public, or the account needs GitHub Pro (included in the
  GitHub Student Developer Pack).

---

## 7. Analysis protocol (fixed before any real result is looked at)

1. The main result is computed with speed 4.8 km/h, threshold 15 min, buffer 1,500 m, H3 res 9.
2. The sensitivity grid is exactly: speed {4.0, 4.8, 5.0} × threshold {10, 15, 20}, plus buffer
   {0, 1,500 m} at the main speed and threshold. No other parameter is tuned.
3. Comparisons between cities use the same categories, parameters and weighting.
4. Every number is reported area-weighted **and** proxy-weighted, side by side.
5. H1–H4 are each marked supported / not supported / not testable, with the numbers.
6. Extra analyses that come up during the work are labelled "exploratory".
7. Interpretation is written after the results tables, in a separate section, with limitations
   directly next to it.

---

## 8. Repository structure

```
fifteen-minute-city/
├── README.md                     What, why, map link, method, results, how to run, limitations, attribution
├── PROJECT_PLAN.md               This plan
├── pyproject.toml                Package, exact pins, extras, tool config
├── .gitignore                    data/, .venv/, caches, .env, *.graphml, *.gpkg
├── .github/workflows/ci.yml      Lint, format check, types, tests on the fixture (no network)
├── .github/workflows/pages.yml   Deploys site/ to GitHub Pages
├── config/
│   ├── cities.yaml               Study areas, CRS, buffer
│   ├── categories.yaml           Categories and OSM tags (versioned)
│   └── parameters.yaml           Speed, threshold, cutoff, H3 resolution, sensitivity grid
├── src/fifteen/
│   ├── __init__.py               Version
│   ├── __main__.py               CLI
│   ├── config.py                 Load and validate configs
│   ├── osm.py                    Downloads, endpoint fallback, cache, snapshot metadata
│   ├── network.py                Projection, components, lengths
│   ├── destinations.py           Tag matching, polygons, dedupe, snapping
│   ├── access.py                 Multi-source shortest-path distances
│   ├── hexes.py                  H3 aggregation, scores, weights
│   ├── analysis.py               Summaries and sensitivity
│   ├── export.py                 Result files and site data
│   ├── plots.py                  Static plots
│   └── logs.py                   key=value logging
├── results/                      Committed result files (small) and plots
├── site/
│   ├── index.html                Map page
│   ├── style.css                 Layout and colours
│   ├── js/scale.js               Pure functions (unit-tested)
│   ├── js/app.js                 Map, controls, data loading
│   ├── data/                     <city>_hex.geojson, summary.json (generated, committed)
│   └── vendor/leaflet/           Leaflet files + LICENSE
├── scripts/
│   └── reproduce.sh              One command: install → tests → run (offline if cached) → analyse → export
├── tests/
│   ├── conftest.py               Fixtures; `data` marker (skipped when data is missing or offline)
│   ├── unit/                     config, tag matching, geometry rules, speed conversion, scoring
│   ├── interface/                CLI on the fixture
│   ├── fixture/                  Hand-made graph and destinations with hand-computed answers
│   └── data/                     Real data checks (skipped in CI)
└── docs/
    ├── PROGRESS.md               Phase and task checklist
    ├── BUILD_LOG.md              What was built, how it works, results, owner checks
    ├── OPEN_DECISIONS.md         Decisions taken during the build, for review afterwards
    ├── ENVIRONMENT.md            VM specs, Python, reachability of Overpass endpoints
    ├── DATA.md                   Data card and snapshot
    ├── ANALYSIS.md               Protocol, results, sensitivity, interpretation, limitations
    ├── GLOSSARY.md               Terms with examples from this project
    ├── STUDY_GUIDE.md            Interview study guide (Dutch)
    └── decisions/ADR-000-template.md … ADR-NNN-*.md
```

---

## 9. Phases

Time estimates are for time-boxing; the order is the priority order. The **cut lines (§9.10)**
say what to drop when time runs short.

### Phase 0: Setup and environment (≈30 min)
**Goal:** a working, tested, empty project with CI and documentation templates.
**Tasks:**
- [ ] Install Python 3.12 (the VM default is 3.9) and create `.venv`; `pyproject.toml` with src
      layout, exact pins, extra `dev`; `pip install -e ".[dev]"`.
- [ ] `.gitignore` (see §8). ruff, mypy (strict on `src/`), pytest with markers `data` and `slow`,
      coverage threshold 80% on `src/fifteen`.
- [ ] `src/fifteen/__init__.py` (`__version__ = "0.1.0"`), `__main__.py` with `--help`; one test.
- [ ] `config/*.yaml` with the values of §4; `config.py` with validation and tests.
- [ ] `.github/workflows/ci.yml`: install, `ruff check`, `ruff format --check`, `mypy src`,
      `pytest -m "not data"` with coverage. No network access needed in CI.
- [ ] Doc templates: PROGRESS, BUILD_LOG, OPEN_DECISIONS, GLOSSARY, `ADR-000-template.md`.
- [ ] `docs/ENVIRONMENT.md`: `nproc`, CPU model, RAM, disk, OS, Python version, reachability of
      the three Overpass endpoints and of Nominatim (HTTP status + time).
- [ ] ADR-001 language, stack and pins; ADR-002 test strategy (four layers, fixture graph,
      `data` marker).
**Deliverables:** installable package, configs, CI file, doc templates, two ADRs.
**Acceptance criteria:** `pytest` green; `ruff check .`, `ruff format --check .` and `mypy src`
clean; `python -m fifteen --help` works; the CI commands run locally.
**Tests:** placeholder and config validation tests.
**Docs to write:** BUILD_LOG, PROGRESS, ENVIRONMENT, ADR-001, ADR-002.
**Questions the owner must be able to answer after this phase:**
1. Why are categories and parameters in YAML files instead of in the code?
2. Why does CI never touch the network, and how are real-data tests skipped?
3. Which Overpass endpoints are reachable, and what happens if none is?
4. Why was Python 3.12 installed instead of using the VM's 3.9?
5. What does the coverage threshold protect against?

### Phase 1: Data acquisition and inspection (≈60 min)
**Goal:** know the data before building on it; fix categories, geometry rules and the study-area
treatment.
**Tasks:**
- [ ] `osm.py`: boundary, walking network and features per city with endpoint fallback, retries,
      cache, user agent; `snapshot.json`.
- [ ] Download both cities **under the shared lock**, one city at a time (memory).
- [ ] `docs/DATA.md`: boundary area (km²) per city; node and edge counts, total network length;
      largest-component share; destination counts and **density per km² per category per city**;
      the top 10 tag values per category; polygon vs point shares; snap-distance distribution
      (median, p95, number above 200 m); building-tag distribution for the residential proxy;
      licence and attribution; snapshot timestamps.
- [ ] "Deviations From the Plan" table (tag usage that differs from §4.2, unexpected geometry, …).
- [ ] ADR-003 CRS and study areas; ADR-004 reporting area (whole municipality + residential
      hexagons); ADR-005 category definitions and geometry rules (final `categories.yaml`).
**Deliverables:** `osm.py`, cached data, `docs/DATA.md`, `results/snapshot.json`.
**Acceptance criteria:** `python -m fifteen download --city all` succeeds (or the blocker procedure
of §4.4 is followed); every number in DATA.md comes from `python -m fifteen inspect`.
**Tests:** unit tests for tag matching and the geometry rules on hand-made GeoDataFrames
(a 0.5 ha polygon → centroid; a 4 ha square → the expected number of boundary samples);
endpoint fallback with a fake downloader; a `data`-marked test that loads both cached cities.
**Docs to write:** DATA.md, BUILD_LOG, PROGRESS, ADR-003…005, GLOSSARY (OSM tag, node/way/relation,
CRS, UTM, projection, ODbL, Overpass).
**Questions the owner must be able to answer after this phase:**
1. Why is everything projected to UTM 31N, and what would go wrong in latitude/longitude degrees?
2. Why is the network loaded with a 1.5 km buffer around the city?
3. How do the destination densities per category differ between the cities (real numbers)?
4. Why are large parks represented by points along their edge?
5. What does a snap distance above 200 m usually mean?

### Phase 2: Accessibility core (≈90 min)
**Goal:** correct walking distances from every node to the nearest destination of each category.
**Tasks:**
- [ ] `network.py` (§5.1) and `destinations.py` snapping.
- [ ] `access.py` (§5.2) as pure functions; measurement of one category on Ghent; the performance
      rule of §5.2 if needed.
- [ ] Run all categories for both cities under the lock; store per-node distances in `data/`
      (Parquet or NumPy; gitignored); record timings.
**Deliverables:** per-node distance tables for both cities and all categories.
**Acceptance criteria:**
- **Hand-made fixture graph** (8 nodes, edges with lengths chosen so that 80 m/min gives round
  minutes): every expected distance and minute value, computed by hand in the test's docstring,
  matches exactly;
- unreachable nodes are `inf`, never 0;
- a category with zero destinations gives all `inf` and a warning;
- on a random sample of 50 real nodes, the multi-source result equals the minimum of single-source
  shortest paths to every destination (brute-force check, `data` test).
**Tests:** the above, plus a hypothesis property on small random graphs: multi-source distance =
minimum over single-source distances.
**Docs to write:** BUILD_LOG with "How It Works" tracing the fixture, PROGRESS, ADR-006 (distances
in metres once; speed and threshold applied later; cutoff), GLOSSARY (Dijkstra, multi-source
shortest path, cutoff, connected component).
**Questions the owner must be able to answer after this phase:**
1. How does one Dijkstra run give the distance to the *nearest* of many supermarkets?
2. Why are distances stored in metres and not in minutes?
3. What is the cutoff for, and why is it 2,000 m?
4. How was the correctness on the real graph checked?
5. How long did the routing take per city (real numbers), and where is the time spent?

### Phase 3: Hexagons and scores (≈60 min)
**Goal:** hexagon-level minutes, scores and weights, written to result files.
**Tasks:**
- [ ] `hexes.py` (§5.3): H3 assignment, medians, minutes, scores, boundary filter, both weights;
      ADR-007 residential proxy (decided with the Phase 1 inventory).
- [ ] `export.py`: `results/<city>_hex.geojson` with rounding and attribution; validation.
**Deliverables:** hexagon result files for both cities.
**Acceptance criteria:** fixture test with known nodes → known H3 cells → known scores; GeoJSON
files are valid (each geometry closed, coordinates in range, properties complete); the number of
excluded hexagons (no network) is recorded per city.
**Tests:** unit tests for minute conversion (1,200 m at 4.8 km/h = 15.0 min), scoring with `inf`,
median per hexagon, boundary filter; export schema test.
**Docs to write:** BUILD_LOG, PROGRESS, ADR-007, GLOSSARY (H3, resolution, hexagon, median,
proxy).
**Questions the owner must be able to answer after this phase:**
1. Why hexagons instead of squares or official districts?
2. Why the median distance per hexagon and not the mean?
3. What exactly is the residential proxy, and why is it not population?
4. How many hexagons does each city have, and how many were excluded (real numbers)?
5. What does a score of 5 mean for one hexagon, concretely?

### Phase 4: Comparison and sensitivity analysis (≈60 min)
**Goal:** the analysis of §7, written up honestly.
**Tasks:**
- [ ] Write the protocol section of `docs/ANALYSIS.md` **first** (copy of §7 with the final
      categories and proxy).
- [ ] `analysis.py`: tables of §5.4 for the main parameters and the full sensitivity grid; buffer
      run (destinations inside the boundary only) under the lock.
- [ ] `plots.py`: score histogram per city; per-category reachable share per city; sensitivity
      heat table; buffer effect by distance band.
- [ ] `docs/ANALYSIS.md`: results tables with real numbers (area- and proxy-weighted), H1–H4
      verdicts, interpretation, limitations, conclusion (what the numbers do and do not show).
**Deliverables:** result CSVs, plots, ANALYSIS.md.
**Acceptance criteria:** every number in ANALYSIS.md appears in a committed result file; the
sensitivity table has all 9 + 2 cells; H1–H4 each have a verdict with numbers.
**Tests:** analysis functions on the fixture with hand-computed shares; plots are created without
errors (smoke test).
**Docs to write:** ANALYSIS.md, BUILD_LOG, PROGRESS, GLOSSARY (sensitivity analysis, edge effect,
area-weighted vs population-weighted).
**Questions the owner must be able to answer after this phase:**
1. What is the main result for each city, area- and proxy-weighted (real numbers)?
2. Which category limits the score most in each city?
3. What changes more: the threshold or the walking speed (H3, real numbers)?
4. How big is the edge effect without the buffer (H4)?
5. Which comparison between the cities would you not trust, and why?

### Phase 5: Map site for GitHub Pages (≈90 min)
**Goal:** the static interactive map of §6.3.
**Tasks:**
- [ ] `python -m fifteen export-site` → `site/data/` (hexagons per city, `summary.json`).
- [ ] Vendor Leaflet with its licence; `index.html`, `style.css`, `js/scale.js`, `js/app.js`.
- [ ] `.github/workflows/pages.yml`.
- [ ] ADR-008 static site with Leaflet and no framework.
**Deliverables:** working map site and Pages workflow.
**Acceptance criteria:** `python -m http.server -d site` serves `index.html`, the vendored Leaflet
files and all data files with HTTP 200; data files parse as valid JSON/GeoJSON; a test scans
`site/` and finds no absolute URLs except the OSM tile URL and the attribution links; the site
data is identical when exported twice.
**Tests:** Python tests for the site export (schema, determinism, values equal to `results/`); if
Node.js is available, `node --test` for `js/scale.js`; otherwise recorded under "Not Verified Here".
**Docs to write:** BUILD_LOG, PROGRESS, ADR-008, README section "Map", owner tasks in PROGRESS:
- `- [ ] Owner: Settings → Pages → Source: GitHub Actions; make the repository public (or use Pro); run the "pages" workflow; open https://boonethomas.github.io/fifteen-minute-city/`
- `- [ ] Owner: check the map on a laptop and a phone (both cities, every layer, the 10/15/20 selector, the tooltip); take two screenshots for the README`
**Questions the owner must be able to answer after this phase:**
1. How does the browser recolour the map when you switch from 15 to 10 minutes?
2. Why is the site static, and what are the limits of that?
3. Why is Leaflet vendored instead of loaded from a CDN?
4. What does the Limitations box say, and why is it always visible?
5. What are the obligations of the OSM licence, and where does the site meet them?

### Phase 6: Hardening and reproducibility (≈30 min)
**Goal:** clear errors, logs and one command that reproduces every result.
**Tasks:**
- [ ] Clear error messages: unreachable endpoints, empty category, unknown city, corrupt cache,
      missing config keys.
- [ ] `scripts/reproduce.sh [--fixture]`: create venv if missing, install pinned deps, tests,
      `run --offline` when the cache exists (else download), `analyse`, `export-site`; prints the
      total time.
- [ ] Check every pin; run the CI commands locally with CI's environment variables.
**Deliverables:** hardened pipeline, reproduce script.
**Acceptance criteria:** `scripts/reproduce.sh --fixture` succeeds from a clean clone in `/tmp`;
running `run --offline` + `analyse` twice gives byte-identical result files.
**Tests:** error-path tests with their messages; determinism test on the fixture.
**Docs to write:** BUILD_LOG, PROGRESS, README "Reproduce".
**Questions the owner must be able to answer after this phase:**
1. What does `reproduce.sh` do, in order?
2. Why are the results reproducible from the cache but not from fresh OSM data?
3. What happens when Overpass is down?
4. Which inputs are rejected, and where is that checked?
5. How long does a full run take on this VM (real number)?

### Phase 7: Final polish (≈45 min)
**Goal:** a project a stranger can understand and run.
**Tasks:**
- [ ] README: link to the map at the top (`https://boonethomas.github.io/fifteen-minute-city/`,
      marked "after Pages is enabled"); what and why; method in a Mermaid diagram; main results
      table for both cities and one plot; how to run; limitations; ODbL attribution and the tile
      usage note.
- [ ] Run every README command from a fresh clone in `/tmp` (real-data steps may use the cache).
- [ ] Review all docs: numbers against result files, links, stale text; GLOSSARY complete;
      "Found and NOT Removed" table.
**Deliverables:** final README and reviewed docs.
**Acceptance criteria:** clean-clone run succeeds; every number in README is traceable to a result
file.
**Docs to write:** README, BUILD_LOG, PROGRESS.
**Questions the owner must be able to answer after this phase:**
1. Give the 30-second pitch.
2. What is the single most important limitation?
3. Where would a city planner find this useful, and where misleading?
4. How would you add a third city?
5. What would you do differently with more time?

### Phase 8: Study guide (≈40 min)
**Goal:** the owner can present and defend the project.
**Tasks:**
- [ ] `docs/STUDY_GUIDE.md` in Dutch (§14 of the method): pitch of 30 s and 2 min; one hexagon
      traced from OSM tags to its score; the ADR table (problem / chosen / rejected / choose
      differently if); 20 likely interview questions with first-person model answers and real
      numbers; weak points and how to say them; numbers to know; demo script for the map
      (action / expected result / what to say); basics of geospatial data, Dijkstra and H3
      explained with this project's code and 3 small exercises with checked answers; one-page
      cheat sheet; a section "Link with Eindhoven and Brainport".
**Deliverables:** study guide.
**Acceptance criteria:** every number in the guide is traceable to a result file or BUILD_LOG.
**Docs to write:** STUDY_GUIDE, BUILD_LOG, PROGRESS.
**Questions the owner must be able to answer after this phase:**
1. Explain the method to a non-specialist in three sentences.
2. Why is network distance better than straight-line distance here?
3. What is the most surprising result?
4. Which claim would you refuse to make based on this project?
5. How does this project relate to smart-city work in Eindhoven?

### Phase X: Optional extensions (only after Phase 8 is committed and pushed), in this order
- **X1 Population weighting:** official grids (Statbel 1 km for Belgium, CBS 100 m for the
  Netherlands; licences verified and recorded); population-weighted results next to the proxy;
  ADR.
- **X2 Fifteen minutes by bike:** osmnx `bike` network, 15 km/h; same pipeline; ADR.
- **X3 A third city through config only** (Leuven or Utrecht), to show the pipeline generalises.
- **X4 Headless screenshots** of the map with playwright for the README; ADR for the dependency.
- **X5 What-if:** add one hypothetical destination at given coordinates and measure how many
  residential hexagons improve their score.

### 9.10 Cut lines (Europe/Brussels time)
- **06:00** — Phase 1 not finished: drop category 6 (culture and community) and keep the data card
  to counts and densities.
- **07:45** — Phase 3 not finished: area weighting only; the residential proxy goes to "next steps".
- **08:30** — Phase 5 (map site) starts at the latest at this time; an unfinished Phase 4 keeps
  only the main result and the per-category table.
- **09:45** — Phase 6 starts at the latest; an unfinished map keeps the score layer and city toggle
  only.
- **10:15** — Phase 7 starts at the latest.
- **10:50** — Phase 8 starts at the latest, whatever is unfinished.
- **12:15** — everything committed and pushed.

---

## 10. Documentation system

| File | Purpose | When updated |
|---|---|---|
| `PROJECT_PLAN.md` | Intentions | Now; later only "Update" notes |
| `README.md` | Map link, method, results, run, limitations, attribution | When commands or results change; verified in Phase 7 |
| `docs/PROGRESS.md` | Checklist of all phases and tasks | After each task |
| `docs/BUILD_LOG.md` | What was built, how it works, real results, problems, owner checks | During each phase |
| `docs/OPEN_DECISIONS.md` | Every decision not settled by this plan: decision, chosen, main alternative, ADR, effort to reverse | At the moment of the decision |
| `docs/decisions/ADR-NNN-*.md` | One per non-trivial decision | At the moment of the decision |
| `docs/ENVIRONMENT.md` | Hardware, software, endpoint reachability | Phase 0, and when it changes |
| `docs/DATA.md` | Data card and snapshot | Phase 1 |
| `docs/ANALYSIS.md` | Protocol, results, sensitivity, interpretation, limitations | Phase 4 |
| `docs/GLOSSARY.md` | Terms in 2–4 sentences with an example from this project | When a term is first used |
| `docs/STUDY_GUIDE.md` | Interview preparation (Dutch) | Phase 8 |

**ADR format:** Status · Context (with real numbers) · Options Considered (pros/cons) · Decision ·
Consequences (measured / negative / risks) · When I Would Choose Differently. Status line for
decisions taken during the build: `Accepted (Phase N). Proposed by the builder; owner review pending.`

**BUILD_LOG headings per phase:** Decisions at the Start · What Was Built · How It Works (one
concrete flow) · Key Files · Code Explained (why, not what) · Results (real, with the command) ·
Deviations From the Plan · Problems Met and Solutions · Not Verified Here · Found and NOT Removed ·
How to Run / Test · Owner Check — 5 Questions (with model answers using the real results).

**Planned ADRs:** 001 stack and pins · 002 test strategy · 003 CRS and study areas · 004 reporting
area · 005 categories and geometry rules · 006 distances in metres, parameters and cutoff ·
007 residential proxy · 008 static site with Leaflet.

---

## 11. Working rules

- One phase at a time, in order; the phase's acceptance criteria must pass before the next starts.
- Decisions this plan does not settle: weigh 2–4 options, choose the recommended one, write the
  ADR and add a row to `docs/OPEN_DECISIONS.md`.
- Only real numbers from repeatable runs; hypotheses labelled; "Not Verified Here" in every phase;
  fixture or stand-in data labelled as such everywhere, including the map.
- Tests are written with the code; the suite is green at the end of every phase.
- No libraries outside §3 without an ADR with a measured reason. Non-goals stay non-goals.
- Report before removing: candidates go into the "Found and NOT Removed" table.
- Explainable beats clever: small functions, type hints, comments for the *why*.
- Heavy commands (downloads, routing on the real graphs, the buffer run) run under
  `flock /tmp/heavy-jobs.lock`, because the build machine is shared with another build and has
  only 2 cores. While waiting for the lock, work on tasks that do not need it (fixture tests, docs,
  the site).
- **Git:** commit at the end of every phase and at least every hour; `git status -uall` first;
  explicit paths (never `git add .` or `git add -A`); short imperative messages without emojis;
  code and docs in separate commits where natural; push to `origin main`; never `--force`, never
  rewrite history.
- Never in git: `data/` (OSM downloads, cache, per-node distances), `.venv`, caches, `.env`,
  secrets, files above 5 MB without a written reason.

---

## 12. Risks and mitigations

| # | Risk | Impact | Likelihood | Mitigation |
|---|---|---|---|---|
| R1 | Overpass endpoints blocked, slow or rate-limited | High | Medium | Three endpoints with retries; cache; the fixture fallback of §4.4 |
| R2 | Nominatim geocoding fails for the boundary | Medium | Low | Fetch the boundary relation through Overpass by name and `admin_level=8`; record it |
| R3 | Routing too slow in networkx | Medium | Medium | Performance rule of §5.2 (scipy behind the same function, equality test) |
| R4 | Memory pressure with two builds on 7.6 GiB | Medium | Medium | One city at a time; shared lock for heavy work; record peak memory |
| R5 | OSM tagging differs between BE and NL so much that a category is not comparable | Medium | High | Density table in Phase 1; ADR to exclude a category from the score with a visible note |
| R6 | Residential proxy is very uneven between the countries | Medium | Medium | Report area- and proxy-weighted side by side; X1 population grids |
| R7 | Running out of time | High | Medium | Priority order and cut lines (§9.10); commits every phase |
| R8 | GitHub Pages not available while the repository is private on a free account | Low | High | Map works locally; Pages workflow separate from CI; enabling Pages is an owner task |
| R9 | OSM tile usage policy | Low | Low | Light use, attribution, note in README; tiles can be swapped later |

---

## 13. Open questions for the owner — answered in planning

| Question | Answer |
|---|---|
| Which cities? | Ghent (BE) and Eindhoven (NL), municipal boundaries |
| Walking only? | Yes; cycling is optional X2 |
| Which categories? | The seven of §4.2, finalised after the Phase 1 inventory |
| Population data? | Residential proxy from OSM in the core; official grids in X1 |
| Frontend? | Static map on GitHub Pages (Leaflet, no framework) |
| Time budget? | Until 2026-12-11 12:15 Europe/Brussels, with the cut lines of §9.10 |
| Operating system / tools? | Linux cloud VM, 2 cores, 7.6 GiB RAM; Python venv; no Docker |
| Language of the files? | English; study guide in Dutch |
| Branching? | `main` only, commit per phase |
| Audience? | Job interviews and the Fontys MSc in Eindhoven; study guide on |
