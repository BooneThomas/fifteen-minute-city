# Data Description

**FIXTURE DATA** — Overpass was unreachable during the build. All numbers below
are from the hand-made fixture graph (8 nodes, 7 edges, Ghent-area coordinates).
Replace with real data by running `python -m fifteen download --city all` when
Overpass recovers.

---

## Study areas

| Field | Ghent (fixture) | Eindhoven (fixture) | Leuven (fixture) |
|---|---|---|---|
| Boundary area (km²) | N/A | N/A | N/A |
| OSM boundary query | `Gent, Oost-Vlaanderen, Belgium` | `Eindhoven, Noord-Brabant, Netherlands` | `Leuven, Vlaams-Brabant, Belgium` |
| CRS | EPSG:32631 (UTM 31N) | EPSG:32631 (UTM 31N) | EPSG:32631 (UTM 31N) |
| Buffer | 1,500 m | 1,500 m | 1,500 m |

Boundary data was not downloaded because all three Overpass endpoints were
unreachable. The fixture graph uses coordinates near Ghent (lat ≈ 51.05,
lon ≈ 3.72) for all three cities.

## Walking network

| Metric | Fixture value |
|---|---|
| Nodes | 8 |
| Edges | 7 |
| Total network length | 1,040 m |
| Largest connected component | 100% (single component) |
| Network type | Undirected, `walk` equivalent |

Edge lengths: 80, 160, 240, 120, 160, 200, 80 m.

## Destinations

| Category | Count | Nodes |
|---|---|---|
| Groceries | 1 | 2 |
| Healthcare | 1 | 4 |
| Education | 1 | 6 |
| Green space | 1 | 1 |
| Public transport | 2 | 3, 5 |
| Culture | 1 | 8 |
| Sport | 1 | 7 |

**Density per km²:** N/A (fixture — no real area).

### Tag values

N/A — the fixture does not use OSM tags. See `config/categories.yaml` for the
tag filters that will be used on real data.

### Geometry rules

N/A — destinations in the fixture are placed directly at graph nodes. On real
data the pipeline applies:
- Points stay as points.
- Polygons < 1 ha: centroid.
- Polygons >= 1 ha: boundary samples every 50 m.

### Snap distances

N/A — fixture destinations sit on graph nodes (snap distance = 0 m for all).
On real data, `python -m fifteen inspect` reports median, p95 and the count
above 200 m.

## Building tags (residential proxy)

N/A — the fixture assigns equal residential weight to all hexagons. On real
data, building tags from OSM will be counted per H3 cell.

## Licence and attribution

All real data comes from OpenStreetMap under the
[Open Data Commons Open Database License (ODbL) 1.0](https://opendatacommons.org/licenses/odbl/).

Attribution: **© OpenStreetMap contributors**.

## Snapshot

| Field | Value |
|---|---|
| Download time (UTC) | N/A (fixture) |
| Overpass endpoint | N/A (fixture) |
| `osm_base` timestamp | N/A (fixture) |
| osmnx version | N/A (fixture) |
| File checksums | N/A (fixture) |

---

## Deviations From the Plan

| Deviation | Reason | Impact |
|---|---|---|
| No real OSM data downloaded | All three Overpass endpoints unreachable during the build (overpass-api.de: connection refused; kumi.systems and private.coffee: HTTP 500) | Full pipeline tested on fixture only; real data numbers are absent |
| No `results/snapshot.json` with real metadata | No download occurred | Owner must run the download and re-run the pipeline |
| Boundary not buffered | No boundary downloaded | Buffer logic is implemented but untested on real geometry |

## Steps to generate real data

When Overpass is available again:

```bash
# Download boundaries, networks and destinations for all three cities
python -m fifteen download --city all

# Inspect counts, densities and snap distances
python -m fifteen inspect

# Run the pipeline
python -m fifteen run --city all

# Analyse and export
python -m fifteen analyse
python -m fifteen export-site
```

Then update this document with the real numbers from `python -m fifteen inspect`
and commit the updated `results/snapshot.json`.
