# Progress

> **Blocker:** Overpass API was unreachable throughout the entire build session (02:39–05:00+ CET).
> Status endpoints returned 200 intermittently, but all actual queries failed — overpass-api.de
> timed out, kumi and private.coffee returned database errors ("open64: 2 No such file or directory").
> A retry script ran continuously (120s intervals). All results use fixture data.
> See "Steps for real data" below.

## Phase 0: Setup and environment (≈30 min) ✓
- [x] Install Python 3.12 and create `.venv`; `pyproject.toml` with src layout, exact pins, extra `dev`; `pip install -e ".[dev]"`
- [x] `.gitignore`; ruff, mypy (strict on `src/`), pytest with markers `data` and `slow`, coverage threshold 90%
- [x] `src/fifteen/__init__.py` (`__version__ = "0.1.0"`), `__main__.py` with `--help`; one test
- [x] `config/*.yaml` with the values of §4; `config.py` with validation and tests
- [x] `.github/workflows/ci.yml`: install, ruff check, ruff format --check, mypy src, pytest -m "not data" with coverage
- [x] Doc templates: PROGRESS, BUILD_LOG, OPEN_DECISIONS, GLOSSARY, ADR-000-template.md
- [x] `docs/ENVIRONMENT.md`: nproc, CPU model, RAM, disk, OS, Python version, endpoint reachability
- [x] ADR-001 language, stack and pins; ADR-002 test strategy

## Phase 1: Data acquisition and inspection (≈60 min) ✓ (fixture only)
- [x] `osm.py`: boundary, walking network and features per city with endpoint fallback, retries, cache, user agent; `snapshot.json`
- [ ] Download all three cities under the shared lock — **BLOCKED: Overpass unreachable**
- [x] `docs/DATA.md`: labelled as FIXTURE DATA
- [x] "Deviations From the Plan" table (Overpass outage)
- [x] ADR-003 CRS and study areas; ADR-004 reporting area; ADR-005 category definitions and geometry rules

## Phase 2: Accessibility core (≈90 min) ✓
- [x] `network.py` and `destinations.py` snapping
- [x] `access.py` as pure functions; fixture graph tests with hand-computed distances
- [ ] Run all categories for all three cities under the lock — **BLOCKED: no real data**

## Phase 3: Hexagons and scores (≈60 min) ✓
- [x] `hexes.py`: H3 assignment, medians, minutes, scores, boundary filter, both weights; ADR-007 residential proxy
- [x] `export.py`: `results/<city>_hex.geojson` with rounding and attribution; validation
- [x] Fixture pipeline produces 5 hexagons, all score 7/7

## Phase 4: Comparison and sensitivity analysis (≈60 min) ✓ (fixture only)
- [x] Write the protocol section of `docs/ANALYSIS.md` first
- [x] `analysis.py`: tables for main parameters and sensitivity grid
- [x] `plots.py`: score histogram, per-category share, sensitivity heat table (implemented, generates from fixture data)
- [x] `docs/ANALYSIS.md`: results tables, H1–H4 verdicts (all "not testable" on fixture), interpretation, limitations, conclusion

## Phase 5: Map site for GitHub Pages (≈90 min) ✓
- [x] `python -m fifteen export-site` → `site/data/`
- [x] Vendor Leaflet; `index.html`, `style.css`, `js/scale.js`, `js/app.js`
- [x] `.github/workflows/pages.yml`
- [x] ADR-008 static site with Leaflet and no framework

## Phase 6: Hardening and reproducibility (≈30 min) ✓
- [x] Error-path tests (missing files, zero sources, unknown commands)
- [x] `scripts/reproduce.sh [--fixture]` — runs in 5s on fixture
- [x] Quality checks pass: 187 tests (99% coverage), ruff clean, mypy clean

## Phase 7: Final polish (≈45 min) ✓
- [x] README: map link, method, results, how to run, limitations, attribution
- [x] Run every README command from a fresh clone in `/tmp` — reproduce.sh --fixture passes (15s)
- [x] GLOSSARY complete (all terms from plan)
- [x] BUILD_LOG updated through Phase 5

## Phase 8: Study guide (≈40 min) ✓
- [x] `docs/STUDY_GUIDE.md` in Dutch (446 lines)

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
- [ ] Owner: Run `python -m fifteen download --city all` when Overpass recovers, then `python -m fifteen run --city all && python -m fifteen analyse && python -m fifteen export-site` to generate real results
- [ ] Owner: Review all 10 ADRs in `docs/OPEN_DECISIONS.md`
- [ ] Owner: Download Statbel 1 km population grid for Ghent and Leuven (web portal, manual) → save as `data/population/gent_population.json` and `leuven_population.json` in the same format as `eindhoven_population.json`

## Steps for real data

When Overpass recovers:

```bash
# Download real data
python -m fifteen download --city all

# Run full pipeline
python -m fifteen run --city all
python -m fifteen analyse
python -m fifteen export-site
python -m fifteen plots

# Verify
python -m pytest -q
```

Then update ANALYSIS.md, DATA.md, README results table, and STUDY_GUIDE numbers.
