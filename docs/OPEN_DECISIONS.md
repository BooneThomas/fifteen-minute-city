# Open Decisions

Decisions taken during the build that were not settled by the plan. Each has an ADR with full reasoning.

| # | Decision | Chosen | Main alternative | ADR | Effort to reverse |
|---|---|---|---|---|---|
| 1 | Language, stack and version pins | Python 3.12, exact pins as of 2026-12-11 | Python 3.9 with older pins | ADR-001 | Medium: would need to adjust type hints and test all deps |
| 2 | Test strategy | Four layers: unit, fixture, interface, data; `data` marker skipped in CI | All tests require network | ADR-002 | Low: change pytest marker config |
| 3 | CRS and study areas | EPSG:32631 (UTM 31N) for metric work, WGS84 for I/O; municipal boundaries from OSM with 1.5 km buffer | EPSG:3035 (LAEA Europe) | ADR-003 | Medium: re-project all cached data |
| 4 | Reporting area | Whole municipality + residential proxy weight | Only residential hexagons | ADR-004 | Low: change filter |
| 5 | Category definitions and geometry rules | 7 categories; small polygons → centroid, large → boundary samples every 50 m | Fewer categories; all centroids | ADR-005 | Medium: re-download destinations |
| 6 | Distances in metres | Store metres once, apply speed/threshold later; cutoff 2000 m | Store minutes at one speed | ADR-006 | High: re-run all routing |
| 7 | Residential proxy | n_nodes per hexagon as proxy; no population data | Download population grids | ADR-007 | Low: add population column |
| 8 | Static site | Vendored Leaflet 1.9.4, no framework, no CDN, no build step | React + Mapbox GL | ADR-008 | Medium: rewrite frontend |
| 9 | Third city: Leuven | Config-only addition of Leuven | Utrecht (second NL city) | ADR-009 | Low: remove 6 lines from cities.yaml |
| 10 | Population weighting data | CBS 100 m via PDOK WFS (NL); Statbel manual (BE) | European GEOSTAT 1 km grid | ADR-010 | Low: swap data source in population.py |
| 11 | Add Mail.ru Overpass endpoint | First in fallback list during outage | Wait for primary endpoints | ADR-011 | Low: remove one line from parameters.yaml |
| 12 | Desert threshold for clustering | Score ≤ 2 for desert clusters | Score ≤ 1 (stricter) or ≤ 3 (broader) | — | Low: change threshold parameter |
| 13 | Near-miss margin | 2 minutes above threshold | 1 min (stricter) or 5 min (broader) | — | Low: change margin_min parameter |
| 14 | Spatial autocorrelation method | Moran's I with H3 ring-1 neighbours | Getis-Ord Gi* (hot/cold spots) | — | Medium: different spatial weights |
