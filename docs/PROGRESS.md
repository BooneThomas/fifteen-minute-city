# Progress

## Phase 0: Setup and environment (≈30 min) ✓
- [x] Install Python 3.12 and create `.venv`; `pyproject.toml` with src layout, exact pins, extra `dev`; `pip install -e ".[dev]"`
- [x] `.gitignore`; ruff, mypy (strict on `src/`), pytest with markers `data` and `slow`, coverage threshold 80%
- [x] `src/fifteen/__init__.py` (`__version__ = "0.1.0"`), `__main__.py` with `--help`; one test
- [x] `config/*.yaml` with the values of §4; `config.py` with validation and tests
- [x] `.github/workflows/ci.yml`: install, ruff check, ruff format --check, mypy src, pytest -m "not data" with coverage
- [x] Doc templates: PROGRESS, BUILD_LOG, OPEN_DECISIONS, GLOSSARY, ADR-000-template.md
- [x] `docs/ENVIRONMENT.md`: nproc, CPU model, RAM, disk, OS, Python version, endpoint reachability
- [x] ADR-001 language, stack and pins; ADR-002 test strategy

## Phase 1: Data acquisition and inspection (≈60 min)
- [ ] `osm.py`: boundary, walking network and features per city with endpoint fallback, retries, cache, user agent; `snapshot.json`
- [ ] Download both cities under the shared lock, one city at a time
- [ ] `docs/DATA.md`: boundary area, node/edge counts, destination counts and density, tag values, snap distances, building tags, licence, snapshot timestamps
- [ ] "Deviations From the Plan" table
- [ ] ADR-003 CRS and study areas; ADR-004 reporting area; ADR-005 category definitions and geometry rules

## Phase 2: Accessibility core (≈90 min)
- [ ] `network.py` and `destinations.py` snapping
- [ ] `access.py` as pure functions; measurement of one category on Ghent; performance rule if needed
- [ ] Run all categories for both cities under the lock; store per-node distances; record timings

## Phase 3: Hexagons and scores (≈60 min)
- [ ] `hexes.py`: H3 assignment, medians, minutes, scores, boundary filter, both weights; ADR-007 residential proxy
- [ ] `export.py`: `results/<city>_hex.geojson` with rounding and attribution; validation

## Phase 4: Comparison and sensitivity analysis (≈60 min)
- [ ] Write the protocol section of `docs/ANALYSIS.md` first
- [ ] `analysis.py`: tables for main parameters and sensitivity grid; buffer run under the lock
- [ ] `plots.py`: score histogram, per-category share, sensitivity heat table, buffer effect
- [ ] `docs/ANALYSIS.md`: results tables, H1–H4 verdicts, interpretation, limitations, conclusion

## Phase 5: Map site for GitHub Pages (≈90 min)
- [ ] `python -m fifteen export-site` → `site/data/`
- [ ] Vendor Leaflet; `index.html`, `style.css`, `js/scale.js`, `js/app.js`
- [ ] `.github/workflows/pages.yml`
- [ ] ADR-008 static site with Leaflet and no framework

## Phase 6: Hardening and reproducibility (≈30 min)
- [ ] Clear error messages for all error paths
- [ ] `scripts/reproduce.sh [--fixture]`
- [ ] Check every pin; run CI commands locally

## Phase 7: Final polish (≈45 min)
- [ ] README: map link, method, results, how to run, limitations, attribution
- [ ] Run every README command from a fresh clone in `/tmp`
- [ ] Review all docs: numbers against result files, links, stale text; GLOSSARY complete

## Phase 8: Study guide (≈40 min)
- [ ] `docs/STUDY_GUIDE.md` in Dutch

## Optional Phases
- [ ] X1: Population weighting
- [ ] X2: Fifteen minutes by bike
- [ ] X3: A third city through config only
- [ ] X4: Headless screenshots
- [ ] X5: What-if analysis

## Owner Tasks
- [ ] Owner: Push `.github/workflows/ci.yml` and `.github/workflows/pages.yml` manually (the PAT lacks `workflow` scope). The files are in the repo locally under `.github/workflows/`. Steps: `git add -f .github/workflows/ci.yml .github/workflows/pages.yml && git commit -m "Add CI and Pages workflows" && git push`
- [ ] Owner: Settings → Pages → Source: GitHub Actions; make the repository public (or use Pro); run the "pages" workflow; open https://boonethomas.github.io/fifteen-minute-city/
- [ ] Owner: Check the map on a laptop and a phone (both cities, every layer, the 10/15/20 selector, the tooltip); take two screenshots for the README
- [ ] Owner: Check CI on GitHub after first push
