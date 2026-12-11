# ADR-007: Residential Proxy Weight

**Status:** Accepted (Phase 3). Proposed by the builder; owner review pending.

## Context

The area-weighted mean score treats all hexagons equally, including parks, industrial zones, and farmland. A residential weight should give more influence to hexagons where people actually live. Official population grids exist (Statbel 1 km for Belgium, CBS 100 m for the Netherlands) but require extra downloads, licence verification, and spatial joining — scope reserved for optional Phase X1.

## Options Considered

### Option A: Network node count per hexagon as a proxy
- Pros: Already available from the pipeline (no extra data). Denser street networks correlate with denser residential areas. Zero-cost to compute.
- Cons: Industrial areas with many roads get a high weight; parks with paths also contribute nodes.

### Option B: OSM building count per hexagon
- Pros: Better residential signal than roads.
- Cons: Requires an extra Overpass query; building coverage varies between countries; some residential buildings are not tagged.

### Option C: Skip residential weighting entirely
- Pros: Simplest.
- Cons: The area-weighted mean is misleading for cities with large non-residential zones.

## Decision

**Option A: `n_nodes` per hexagon** as the residential proxy weight. The weight is normalised so that all weights sum to 1 within each city.

- `weight_area`: 1.0 for every hexagon (equal weight).
- `weight_residential`: `n_nodes / sum(n_nodes)` for the city.

Both are reported side by side in every summary table. The proxy is explicitly labelled as a proxy, not as population.

## Consequences

- **Positive:** Available for free; better than equal-area for most hexagons; clearly labelled.
- **Negative:** Overstates industrial/commercial areas with dense road networks.
- **Risks:** The proxy may differ systematically between Belgian and Dutch cities if OSM road density coverage differs. This is noted in the analysis limitations.

## When I Would Choose Differently

With official population grid data (Phase X1), I would use actual population counts as the primary weight and keep `n_nodes` as a secondary proxy for comparison.
