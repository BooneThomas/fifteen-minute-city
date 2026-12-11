# Progress

> **Data status:** All three cities have full real OSM data downloaded via Mail.ru Overpass mirror (ADR-011).
> Results: Ghent 4.85/7 (1,400 hex), Eindhoven 5.28/7 (907 hex, pop-weighted 6.74), Leuven 5.56/7 (487 hex).

## Phase 0: Setup and environment (≈30 min) ✓
- [x] Install Python 3.12 and create `.venv`; `pyproject.toml` with src layout, exact pins, extra `dev`; `pip install -e ".[dev]"`
- [x] `.gitignore`; ruff, mypy (strict on `src/`), pytest with markers `data` and `slow`, coverage threshold 90%
- [x] `src/fifteen/__init__.py` (`__version__ = "0.1.0"`), `__main__.py` with `--help`; one test
- [x] `config/*.yaml` with the values of §4; `config.py` with validation and tests
- [x] `.github/workflows/ci.yml`: install, ruff check, ruff format --check, mypy src, pytest -m "not data" with coverage
- [x] Doc templates: PROGRESS, BUILD_LOG, OPEN_DECISIONS, GLOSSARY, ADR-000-template.md
- [x] `docs/ENVIRONMENT.md`: nproc, CPU model, RAM, disk, OS, Python version, endpoint reachability
- [x] ADR-001 language, stack and pins; ADR-002 test strategy

## Phase 1: Data acquisition and inspection (≈60 min) ✓
- [x] `osm.py`: boundary, walking network and features per city with endpoint fallback, retries, cache, user agent; `snapshot.json`
- [x] Gent: all data downloaded (38,691 nodes, 7 destination categories)
- [x] Eindhoven: all data downloaded (39,769 nodes, 7 destination categories)
- [x] Leuven: all data downloaded (16,369 nodes, 7 destination categories)
- [x] `docs/DATA.md`: updated with real data for all 3 cities
- [x] ADR-003 CRS and study areas; ADR-004 reporting area; ADR-005 category definitions and geometry rules; ADR-011 Mail.ru endpoint

## Phase 2: Accessibility core (≈90 min) ✓
- [x] `network.py` and `destinations.py` snapping
- [x] `access.py` as pure functions; fixture graph tests with hand-computed distances
- [x] All 3 cities routed on real data

## Phase 3: Hexagons and scores (≈60 min) ✓
- [x] `hexes.py`: H3 assignment, medians, minutes, scores, boundary filter, both weights; ADR-007 residential proxy
- [x] `export.py`: `results/<city>_hex.geojson` with rounding and attribution; validation
- [x] Real data: Ghent 1,400 hex, Eindhoven 907 hex, Leuven 487 hex

## Phase 4: Comparison and sensitivity analysis (≈60 min) ✓
- [x] Write the protocol section of `docs/ANALYSIS.md` first
- [x] `analysis.py`: tables for main parameters and sensitivity grid
- [x] `plots.py`: score histogram, per-category share, sensitivity heat table (all 3 cities)
- [x] `docs/ANALYSIS.md`: real 3-city results, all 4 hypotheses tested

## Phase 5: Map site for GitHub Pages (≈90 min) ✓
- [x] `python -m fifteen export-site` → `site/data/`
- [x] Vendor Leaflet; `index.html`, `style.css`, `js/scale.js`, `js/app.js`
- [x] `.github/workflows/pages.yml`
- [x] ADR-008 static site with Leaflet and no framework

## Phase 6: Hardening and reproducibility (≈30 min) ✓
- [x] Error-path tests (missing files, zero sources, unknown commands)
- [x] `scripts/reproduce.sh [--fixture]` — runs in 13s on fixture (backs up and restores real data)
- [x] Quality checks pass: 313 tests (225 unit + 75 data + 13 JS, 99% coverage), ruff clean, mypy clean

## Phase 7: Final polish (≈45 min) ✓
- [x] README: map link, method, results, how to run, limitations, attribution
- [x] Run every README command from a fresh clone in `/tmp` — reproduce.sh --fixture passes
- [x] GLOSSARY complete (45 terms)
- [x] BUILD_LOG updated through all phases

## Phase 8: Study guide (≈40 min) ✓
- [x] `docs/STUDY_GUIDE.md` in Dutch (535 lines, 29 vragen)

## Optional Phases
- [x] X1: Population weighting — CBS 100m grid via PDOK WFS for Eindhoven (5810 cells, 322k population); Belgian cities use residential proxy (Statbel not machine-accessible). ADR-010.
- [x] X2: Bike config parameters added (15 km/h, 5000 m cutoff); bike pipeline deferred (needs Overpass for bike network)
- [x] X3: Leuven added through config only (ADR-009); 6 lines in cities.yaml
- [ ] X4: Headless screenshots — deferred (missing system libraries for Chromium: libatk-1.0.so.0 etc.; cannot install on this machine)
- [x] X5: What-if analysis (whatif.py, CLI command, 6 tests including edge cases)

## Owner Tasks
- [ ] Owner: Push `.github/workflows/ci.yml` and `.github/workflows/pages.yml` manually (the PAT lacks `workflow` scope). The files are in the repo locally under `.github/workflows/`. Steps: `git add -f .github/workflows/ci.yml .github/workflows/pages.yml && git commit -m "Add CI and Pages workflows" && git push`
- [ ] Owner: Settings → Pages → Source: GitHub Actions; make the repository public (or use Pro); run the "pages" workflow; open https://boonethomas.github.io/fifteen-minute-city/
- [ ] Owner: Check the map on a laptop and a phone (all three cities, every layer, the 10/15/20 selector, the tooltip); take two screenshots for the README
- [ ] Owner: Check CI on GitHub after first push
- [ ] Owner: Review all 14 decisions in `docs/OPEN_DECISIONS.md` (11 with ADRs, 3 implicit)
- [ ] Owner: Download Statbel 1 km population grid for Ghent and Leuven (web portal, manual) → save as `data/population/gent_population.json` and `leuven_population.json` in the same format as `eindhoven_population.json`
