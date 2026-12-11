# Open Decisions

Decisions taken during the build that were not settled by the plan. Each has an ADR with full reasoning.

| # | Decision | Chosen | Main alternative | ADR | Effort to reverse |
|---|---|---|---|---|---|
| 1 | Language, stack and version pins | Python 3.12, exact pins as of 2026-12-11 | Python 3.9 with older pins | ADR-001 | Medium: would need to adjust type hints and test all deps |
| 2 | Test strategy | Four layers: unit, fixture, interface, data; `data` marker skipped in CI | All tests require network | ADR-002 | Low: change pytest marker config |
| 3 | CRS and study areas | EPSG:32631 (UTM 31N) for metric work, WGS84 for I/O; municipal boundaries from OSM | EPSG:3035 (LAEA Europe) | ADR-003 | Low: change CRS in config |
| 4 | Reporting area | Whole municipality + residential proxy weight | Only residential hexagons | ADR-004 | Low: change filter |
| 5 | Category definitions and geometry rules | 7 categories; small polygons → centroid, large → boundary samples | Fewer categories; all centroids | ADR-005 | Medium: re-download destinations |
| 6 | Distances in metres | Store metres once, apply speed/threshold later; cutoff 2000 m | Store minutes at one speed | ADR-006 | High: re-run all routing |
| 7 | Residential proxy | n_nodes per hexagon as proxy; no population data | Download population grids | ADR-007 | Low: add population column |
| 8 | Static site | Vendored Leaflet 1.9.4, no framework, no CDN, no build step | React + Mapbox GL | ADR-008 | Medium: rewrite frontend |
| 3 | CRS and study areas | UTM 31N (EPSG:32631) for metric work, WGS84 for I/O; municipal boundaries from OSM with 1.5 km buffer | Separate UTM zones or national CRS per city | ADR-003 | Medium: would need to re-project all cached data |
| 4 | Reporting area | Whole municipality with dual weighting (area + residential proxy) | Only residential hexagons | ADR-004 | Low: add a filter column |
| 5 | Category definitions and geometry rules | 7 categories; small polygons → centroid, large → boundary samples every 50 m | Fewer categories or fine-grained subcategories | ADR-005 | Medium: re-download and re-process destinations |
| 6 | Distances in metres, speed applied later | Store metres once; convert to minutes at analysis time; cutoff 2,000 m | Store minutes at main speed | ADR-006 | Low: change conversion step |
| 7 | Residential proxy weight | n_nodes per hexagon as proxy for residential density | OSM building count or skip weighting | ADR-007 | Low: replace weight column |
| 8 | Static site with vendored Leaflet | HTML/CSS/JS, Leaflet 1.9.4 vendored, no CDN, no framework | React SPA or CDN-loaded Leaflet | ADR-008 | Medium: would need build tooling |
