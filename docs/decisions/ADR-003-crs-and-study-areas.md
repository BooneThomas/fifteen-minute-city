# ADR-003: CRS and Study Areas

**Status:** Accepted (Phase 1). Proposed by the builder; owner review pending.

## Context

The project computes walking distances in metres on a street network. Geographic coordinates (WGS84, EPSG:4326) use degrees, which do not map to constant metre distances. We need a projected CRS for all metric operations, and a consistent definition of the study area for each city.

## Options Considered

### Option A: UTM 31N (EPSG:32631) for all three cities
- Pros: Ghent (3.72°E), Leuven (4.70°E) and Eindhoven (5.47°E) all fall in UTM zone 31 (0–6°E). Metre-based, well-understood, minimal distortion at these latitudes. One CRS for all cities simplifies comparisons.
- Cons: Eindhoven is near the zone boundary; distortion is still small (<1 m/km) but non-zero.

### Option B: Separate UTM zones per city
- Pros: Slightly less distortion for Eindhoven (zone 31 is correct for both, so this is moot).
- Cons: Two CRS to manage for no measurable benefit.

### Option C: Local CRS (e.g. Belgian Lambert, Dutch RD)
- Pros: Official national CRS.
- Cons: Different CRS per city; harder to compare; no practical accuracy gain at city scale.

## Decision

**UTM 31N (EPSG:32631)** for all metric operations (network prep, snapping, distance computation). **WGS84 (EPSG:4326)** for all I/O: config files, GeoJSON results, Leaflet map. Conversion happens at the boundary of each module.

**Study areas** are the municipal boundaries downloaded from OpenStreetMap via osmnx (`geocode_to_gdf`). The walking network is downloaded with a 1,500 m buffer around each boundary to avoid edge effects (destinations just outside the border are still reachable).

## Consequences

- **Positive:** Consistent metres everywhere; one CRS for all three cities; edge effects reduced by the buffer.
- **Negative:** The buffer increases download size and routing time by roughly 30–50%.
- **Risks:** OSM boundaries may not match official cadastral boundaries exactly; for a portfolio project this is acceptable.

## When I Would Choose Differently

If comparing cities across multiple UTM zones (e.g. Lisbon and Helsinki), I would use a local CRS per city and convert to a common system only for summary statistics.
