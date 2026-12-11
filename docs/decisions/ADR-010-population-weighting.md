# ADR-010: Population Weighting Data Sources

**Status:** Accepted (Phase X1). Proposed by the builder; owner review pending.

## Context

The residential proxy (n_nodes from the street network) is a rough stand-in for where people actually live. Official population grids give real counts per grid cell, enabling population-weighted accessibility scores that better reflect how many people are served.

## Options Considered

### Option A: CBS 100 m grid via PDOK WFS (Netherlands) + Statbel 1 km grid (Belgium)
- Pros: Official government data, open licence (CC-BY 4.0 for CBS), high resolution (100 m for NL). PDOK WFS requires no authentication.
- Cons: Statbel requires manual download (web portal behind access controls, not machine-accessible). Two different grid resolutions to handle.

### Option B: European GEOSTAT 1 km grid (Eurostat/GISCO)
- Pros: Uniform 1 km grid for all countries, single source.
- Cons: 1 km resolution is coarser than CBS 100 m; download URLs are unstable; aggregation to H3 is less precise.

### Option C: WorldPop or GHS-POP raster grids
- Pros: Global coverage, high resolution (100 m or 250 m).
- Cons: Model-based estimates (not census), require raster processing (rasterio dependency), larger downloads.

## Decision

**Option A: CBS via PDOK WFS for Eindhoven; Statbel for Ghent and Leuven when manually provided.** The CBS data is downloaded programmatically via WFS. For Belgian cities, the pipeline gracefully falls back to the residential proxy when population data is not available. Population-weighted results are reported alongside area-weighted and proxy-weighted results.

## Data Sources and Licences

| Source | Country | Resolution | Licence | Access |
|---|---|---|---|---|
| CBS Vierkantstatistieken 100 m (2022) | NL | 100 m | CC-BY 4.0 | PDOK WFS (programmatic) |
| Statbel Pop 1 km² (2023) | BE | 1 km | Open data (Statbel) | Manual download (web portal) |

## Consequences

- **Positive:** Population-weighted scores give a fairer picture of who benefits from walkability. Three weight types (area, proxy, population) allow comparison.
- **Negative:** Belgian cities lack population weighting until the owner manually downloads Statbel data. CBS -99997 values (privacy suppression for < 5 people) are treated as zero population.
- **Risks:** Population counts are from 2022 (CBS) / 2023 (Statbel); new housing developments since then are not captured.

## When I Would Choose Differently

If both countries had reliable WFS or API access, I would download everything programmatically. If the project needed real-time population data, I would use a modelled grid like WorldPop.
