# ADR-004: Reporting Area

**Status:** Accepted (Phase 1). Proposed by the builder; owner review pending.

## Context

The hex grid covers the whole municipality, but not every hexagon is residential. Reporting a city-wide average score gives one picture; weighting by residential density gives another. We need to decide what to report and how to weight it.

## Options Considered

### Option A: Whole municipality with dual weighting
- Pros: Transparent — the reader sees both the unweighted (area) and weighted (residential proxy) numbers side by side. No hexagons are silently dropped.
- Cons: Industrial and agricultural hexagons dilute the score. Requires a residential proxy.

### Option B: Only residential hexagons
- Pros: Focuses on where people live.
- Cons: Defining "residential" requires a threshold (how many buildings?), which is an extra assumption. Drops hexagons the reader might want to see on the map.

### Option C: Only city centre
- Pros: Avoids rural edge hexagons.
- Cons: Arbitrary boundary; different definition per city; hides the suburbs.

## Decision

Report on the **whole municipality** (every hexagon whose centre falls inside the OSM boundary). Two weight columns in every result:

- `weight_area`: 1.0 for every hexagon (equal area weight; H3 resolution 9 cells are roughly equal in area).
- `weight_residential`: a proxy for residential density (see ADR-007).

Summary statistics are reported both area-weighted (simple mean) and proxy-weighted, side by side.

## Consequences

- **Positive:** No hexagons are hidden; the reader can compare both perspectives.
- **Negative:** The area-weighted mean is pulled down by parks and industrial zones.
- **Risks:** The proxy may not reflect true population density; clearly labelled.

## When I Would Choose Differently

With official population grid data (see optional Phase X1), I would add a third weight column (`weight_population`) and use it as the primary residential weight.
