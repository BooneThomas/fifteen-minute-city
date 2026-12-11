# Data Description

**REAL DATA** — All three cities (Ghent, Eindhoven, Leuven) have full real OSM
data (network + all 7 destination categories).

---

## Study areas

| Field | Ghent (real) | Eindhoven (real) | Leuven (real) |
|---|---|---|---|
| Boundary area (km²) | 157.64 | 89.36 | 57.49 |
| OSM boundary query | `Gent, Oost-Vlaanderen, Belgium` | `Eindhoven, Noord-Brabant, Netherlands` | `Leuven, Vlaams-Brabant, Belgium` |
| CRS | EPSG:32631 (UTM 31N) | EPSG:32631 (UTM 31N) | EPSG:32631 (UTM 31N) |
| Buffer | 1,500 m | 1,500 m | 1,500 m |

## Walking network

### Ghent (real, with 1,500 m buffer)

| Metric | Value |
|---|---|
| Nodes | 38,691 |
| Edges (directed) | 99,346 |
| Edges (undirected) | 49,939 |
| Total network length | 2,972.9 km |
| Connected components | 1 (100%) |
| Network type | `walk` (osmnx) |

Source: `data/gent_network.graphml` (downloaded via `maps.mail.ru` Overpass mirror
at 06:05 CET, 43.3 s download time). Includes 1,500 m buffer around city boundary.

### Eindhoven (real, with 1,500 m buffer)

| Metric | Value |
|---|---|
| Nodes | 39,769 |
| Edges (directed) | 110,850 |
| Edges (undirected) | 55,545 |
| Total network length | 2,881.9 km |
| Connected components | 1 (100%) |
| Network type | `walk` (osmnx) |

Source: `data/eindhoven_network.graphml` (downloaded via `maps.mail.ru` Overpass mirror
at 06:18 CET, 114.3 s download time). Includes 1,500 m buffer around city boundary.

### Leuven (real, with 1,500 m buffer)

| Metric | Value |
|---|---|
| Nodes | 16,369 |
| Edges (directed) | 44,168 |
| Edges (undirected) | 22,136 |
| Total network length | 1,323.6 km |
| Connected components | 1 (100%) |
| Network type | `walk` (osmnx) |

Source: `data/leuven_network.graphml` (downloaded via `maps.mail.ru` Overpass mirror
at 07:20 CET). Includes 1,500 m buffer around city boundary.

## Destinations

### Ghent (real OSM data)

| Category | OSM features | Snapped points | Snap median (m) | Snap p95 (m) | >200 m |
|---|---|---|---|---|---|
| groceries | 473 | 492 | 19.5 | 55.9 | 0 |
| healthcare | 323 | 323 | 21.8 | 62.3 | 0 |
| education | 232 | 844 | 42.4 | 206.6 | 43 |
| green_space | 656 | 3,831 | 35.2 | 399.4 | 376 |
| public_transport | 1,731 | 1,109 | 19.8 | 77.8 | 23 |
| culture | 180 | 187 | 25.6 | 72.0 | 2 |
| sport | 1,373 | 1,858 | 43.8 | 162.9 | 62 |

### Eindhoven (real OSM data)

| Category | OSM features | Snapped points | Snap median (m) | Snap p95 (m) | >200 m |
|---|---|---|---|---|---|
| groceries | 194 | 194 | 23.8 | 94.8 | 4 |
| healthcare | 90 | 90 | 24.2 | 41.4 | 0 |
| education | 168 | 388 | 32.2 | 99.6 | 9 |
| green_space | 639 | 1,738 | 24.2 | 151.9 | 71 |
| public_transport | 757 | 488 | 17.5 | 56.0 | 2 |
| culture | 128 | 128 | 28.8 | 111.2 | 2 |
| sport | 735 | 1,216 | 39.6 | 120.0 | 15 |

### Leuven (real OSM data)

| Category | OSM features | Snapped points | Snap median (m) | Snap p95 (m) | >200 m |
|---|---|---|---|---|---|
| groceries | 173 | 173 | 22.4 | 437.1 | 12 |
| healthcare | 141 | 141 | 25.6 | 737.2 | 11 |
| education | 104 | 320 | 36.8 | 647.8 | 38 |
| green_space | 378 | 1,409 | 34.9 | 641.6 | 243 |
| public_transport | 697 | 455 | 26.3 | 960.5 | 64 |
| culture | 114 | 114 | 21.4 | 2,225.2 | 14 |
| sport | 958 | 1,048 | 55.2 | 1,526.5 | 176 |

Snapped points differ from OSM features because large polygons (>= 1 ha) are
sampled along their boundary every 50 m, increasing the count for categories
with large geometries (education, green_space, sport). Public transport count
decreases because duplicate stops at the same node are merged.

**Density per km²:**
- Ghent (157.64 km²): groceries 3.0, healthcare 2.0, education 1.5, green_space 4.2, public_transport 11.0, culture 1.1, sport 8.7.
- Eindhoven (89.36 km²): groceries 2.2, healthcare 1.0, education 1.9, green_space 7.2, public_transport 8.5, culture 1.4, sport 8.2.
- Leuven (57.49 km²): groceries 3.0, healthcare 2.5, education 1.8, green_space 6.6, public_transport 12.1, culture 2.0, sport 16.7.

Leuven's high sport density (16.7/km²) reflects its compact university-city layout. Eindhoven has notably low healthcare density (1.0/km²), consistent with its healthcare bottleneck (57.4% reachable).

### Tag values

See `config/categories.yaml` for the OSM tag filters used per category.

### Geometry rules

- Points stay as points.
- Polygons < 1 ha: centroid.
- Polygons >= 1 ha: boundary samples every 50 m.

### Snap distances

Education and green_space have the highest snap distances (p95 > 200 m) because
their polygons are large and located away from the walking network. The pipeline
flags these but includes them (ADR-006: distances in metres, speed applied
afterwards).

## Building tags (residential proxy)

Residential proxy weighting is computed per H3 cell using OSM building footprints.
For Ghent, the pipeline uses the proxy weight; population-weighted scores require
Belgian Statbel data (not programmatically available).

## Licence and attribution

All real data comes from OpenStreetMap under the
[Open Data Commons Open Database License (ODbL) 1.0](https://opendatacommons.org/licenses/odbl/).

Attribution: **© OpenStreetMap contributors**.

## Snapshot

| Field | Value |
|---|---|
| Download time (UTC) | 2026-12-11T06:05:55Z |
| Overpass endpoint | `maps.mail.ru/osm/tools/overpass/api` |
| osmnx version | 2.2.0 |
| File checksums | see `results/snapshot.json` |

---

## Deviations From the Plan

| Deviation | Reason | Impact |
|---|---|---|
| Primary Overpass endpoints down for 4+ hours | Server-side database errors on overpass-api.de, kumi.systems, private.coffee | Used Mail.ru mirror (ADR-011); data quality equivalent |
| Leuven GPKG field name crash | OSM `ref:apb` column contains colon, unsupported by GPKG | Stripped colon-containing columns before save; no data loss for analysis |
| No Belgian population grid | Statbel requires manual download | Ghent and Leuven use residential proxy weighting instead of population weighting |

## Steps to regenerate data

```bash
# Download boundaries, networks and destinations for all three cities
python -m fifteen download --city all

# Run the pipeline
python -m fifteen run --city all

# Analyse and export
python -m fifteen analyse
python -m fifteen export-site
python -m fifteen plots
```

---

## Population data (Phase X1)

| City | Source | Resolution | Grid cells | Total population | Licence |
|---|---|---|---|---|---|
| Eindhoven | CBS Vierkantstatistieken 2022 | 100 m | 5,810 | 322,195 | CC-BY 4.0 |
| Ghent | Statbel Pop 1 km² 2023 | 1 km | — | — | Open data (manual download required) |
| Leuven | Statbel Pop 1 km² 2023 | 1 km | — | — | Open data (manual download required) |

CBS data is downloaded programmatically via the PDOK WFS endpoint. Privacy-suppressed cells
(fewer than 5 inhabitants, coded as -99997) are excluded. The 5,810 CBS cells map to 967 H3
hexagons at resolution 9; the densest hexagon contains 1,715 people.

The population grid is used to compute population-weighted accessibility scores: how many
*people* (not just hexagons) have 15-minute access to all 7 categories.

**To download:** `python -m fifteen download-population --city eindhoven`

**File:** `data/population/eindhoven_population.json` (not committed; regenerated by the command above).
