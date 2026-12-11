# Fifteen-Minute City: Ghent, Eindhoven and Leuven

> **Map:** [https://boonethomas.github.io/fifteen-minute-city/](https://boonethomas.github.io/fifteen-minute-city/) *(after Pages is enabled)*

An open, reproducible analysis of "15-minute city" walking access in **Ghent (Belgium)**, **Eindhoven (Netherlands)** and **Leuven (Belgium)**, built from OpenStreetMap data.

For every small hexagon (H3 resolution 9, ~0.1 km²): which everyday destinations can be reached within 15 minutes on foot over the real street network?

## Method

```mermaid
flowchart LR
    A["OSM Data<br/>(Overpass API)"] --> B["Walking<br/>Network"]
    A --> C["Destinations<br/>(7 categories)"]
    B --> D["Multi-source<br/>Dijkstra"]
    C --> D
    D --> E["H3 Hexagons<br/>(res 9)"]
    E --> F["Score<br/>(0–7)"]
    F --> G["Compare &<br/>Sensitivity"]
    G --> H["Map &<br/>Analysis"]
```

1. **Download** the walking network and destinations from OpenStreetMap (7 categories: groceries, healthcare, education, green space, public transport, culture, sport).
2. **Route** using multi-source Dijkstra: for every street-network node, compute the shortest walking distance to the nearest destination of each category.
3. **Aggregate** to H3 hexagons: take the median distance per hexagon, convert metres to minutes at 4.8 km/h.
4. **Score** each hexagon: how many of the 7 categories are reachable within 15 minutes (0–7).
5. **Compare** the three cities and test sensitivity to walking speed (4.0–5.0 km/h) and time threshold (10–20 min).

### Main results

| Metric | Ghent | Eindhoven | Leuven |
|---|---|---|---|
| Hexagons | 1,400 | 907 | 487 |
| Mean score | 4.85 | 5.28 | 5.56 |
| Share full score | 42.9% | 47.7% | 49.3% |
| Pop-weighted mean | — | 6.74 | — |
| Gini (equity) | 0.262 | 0.214 | 0.168 |
| Desert (score ≤ 2) | 19.7% | 15.0% | 8.8% |
| Walkability index | 72.9 | 78.3 | 82.9 |
| Moran's I (clustering) | 0.740 | 0.703 | 0.720 |
| Near miss (≤ 2 min) | 312 (22.3%) | 194 (21.4%) | 133 (27.3%) |
| Desert clusters | 50 (max 47) | 24 (max 78) | 10 (max 12) |
| Score stability (±1 min) | 75.7% | 76.0% | 72.1% |
| Bottleneck | Culture (50.9%) | Healthcare (57.4%) | Groceries (67.4%) |

*Source: `results/summary.csv`. All three cities use real OSM data.*

## How to run

```bash
# Clone and install
git clone https://github.com/BooneThomas/fifteen-minute-city.git
cd fifteen-minute-city
~/.local/bin/uv venv --python 3.12 .venv
~/.local/bin/uv pip install -e ".[dev]" --python .venv/bin/python

# Run on fixture data (no network needed)
.venv/bin/python -m fifteen run --fixture
.venv/bin/python -m fifteen analyse
.venv/bin/python -m fifteen export-site

# Or use the reproduce script
bash scripts/reproduce.sh --fixture

# Run with real data (requires Overpass API)
.venv/bin/python -m fifteen download --city all
.venv/bin/python -m fifteen run --city all
.venv/bin/python -m fifteen analyse
.venv/bin/python -m fifteen export-site

# View the map locally
python -m http.server -d site 8000
# Open http://localhost:8000

# Quick results summary
.venv/bin/python -m fifteen stats

# What-if: test impact of adding a hypothetical destination
.venv/bin/python -m fifteen what-if --category education --lat 51.05 --lng 3.72 --fixture

# Download population data (CBS grid for Eindhoven)
.venv/bin/python -m fifteen download-population --city eindhoven

# Identify most underserved hexagons
.venv/bin/python -m fifteen priorities --city gent --top 10

# Validate result integrity
.venv/bin/python -m fifteen validate

# Generate plots
.venv/bin/python -m fifteen plots
```

## Project structure

```
config/           YAML configuration (cities, categories, parameters)
src/fifteen/      Python pipeline
  osm.py          OSM data download with endpoint fallback
  network.py      Walking network preparation
  destinations.py Snap destinations to network
  access.py       Multi-source Dijkstra shortest paths
  hexes.py        H3 aggregation, scoring, weighting
  analysis.py     Summary tables and sensitivity analysis
  export.py       Export results to map site
  pipeline.py     CLI pipeline orchestration
  whatif.py       What-if analysis (hypothetical destinations)
  population.py   Population weighting from CBS/Statbel grids
  plots.py        Result visualizations
results/          Generated result files (committed)
site/             Static map site for GitHub Pages
  vendor/leaflet/ Vendored Leaflet 1.9.4 (BSD-2-Clause)
docs/             Documentation, ADRs, analysis
tests/            Four test layers: unit, fixture, interface, data
scripts/          Reproduce and retry scripts
```

## Tests

```bash
# All tests (310 total, 99% coverage)
.venv/bin/python -m pytest -q

# Only fast tests (no network required)
.venv/bin/python -m pytest -m "not data" -q

# Quality checks
.venv/bin/ruff check src/ tests/
.venv/bin/mypy src/
```

## Limitations

- **OSM completeness.** Missing destinations in OpenStreetMap appear as real gaps in coverage.
- **Single walking speed.** The analysis uses 4.8 km/h; not everyone walks the same speed. The sensitivity analysis explores 4.0 and 5.0 km/h.
- **Nearest destination only.** Quality, capacity and opening hours are not measured.
- **Snapshot.** Results reflect one moment in time; OSM changes daily.
- **Limited population data.** CBS 100 m grid is available for Eindhoven; Belgian cities use the residential proxy (network node density) until Statbel data is provided.

## Documentation

- [ANALYSIS.md](docs/ANALYSIS.md) — Protocol, results, hypothesis verdicts
- [DATA.md](docs/DATA.md) — Data inventory and quality
- [BUILD_LOG.md](docs/BUILD_LOG.md) — Phase-by-phase build record
- [STUDY_GUIDE.md](docs/STUDY_GUIDE.md) — Study guide in Dutch
- [GLOSSARY.md](docs/GLOSSARY.md) — Technical terms explained
- [OPEN_DECISIONS.md](docs/OPEN_DECISIONS.md) — Architectural decisions (ADR-001 to ADR-011)

## Attribution

Data: © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors, available under the [Open Database License](https://opendatacommons.org/licenses/odbl/) (ODbL 1.0).

Map tiles: © OpenStreetMap contributors. Tile usage follows the [OpenStreetMap tile usage policy](https://operations.osmfoundation.org/policies/tiles/).

Map library: [Leaflet](https://leafletjs.com/) 1.9.4 (BSD-2-Clause), vendored in `site/vendor/leaflet/`.

Population data: CBS Vierkantstatistieken 100 m (2022), via [PDOK](https://www.pdok.nl/), CC-BY 4.0.
