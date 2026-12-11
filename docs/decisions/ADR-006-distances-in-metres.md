# ADR-006: Distances in Metres, Speed Applied Later

**Status:** Accepted (Phase 2). Proposed by the builder; owner review pending.

## Context

The pipeline computes shortest-path distances from every network node to the nearest destination of each category. These distances must eventually become walking minutes to compare against a threshold (e.g. 15 min). The sensitivity analysis varies both walking speed (4.0, 4.8, 5.0 km/h) and threshold (10, 15, 20 min).

## Options Considered

### Option A: Store distances in metres; convert to minutes at analysis time
- Pros: One Dijkstra run per category per city serves all speed/threshold combinations. The sensitivity grid (3 speeds x 3 thresholds = 9 cells) costs only arithmetic, not 9x the routing.
- Cons: An extra conversion step; minutes are not directly in the per-node output.

### Option B: Store distances in minutes at the main speed
- Pros: Slightly simpler downstream.
- Cons: Changing speed requires re-routing or back-converting (lossy if rounded).

## Decision

**Store all distances in metres.** The conversion formula is:

```
minutes = distance_m / (speed_kmh * 1000 / 60)
```

At 4.8 km/h: 80 m/min, so 1,200 m = 15.0 min exactly.

The GeoJSON result files store `min_<category>` in minutes (at the main speed, 4.8 km/h) for the map, but the sensitivity analysis converts back to metres first, then recomputes at each speed.

**Dijkstra cutoff:** 2,000 m. At the slowest speed (4.0 km/h = 66.7 m/min), 2,000 m = 30 min — well beyond the longest threshold (20 min). Nodes beyond the cutoff get `inf`, meaning the destination is unreachable within any reasonable walking time.

## Consequences

- **Positive:** The full 9-cell sensitivity grid plus the buffer variant cost zero extra routing. Clean separation between measurement (metres) and policy (speed, threshold).
- **Negative:** An extra conversion step in the hex/scoring module.
- **Risks:** None — the conversion is exact (no rounding until final output).

## When I Would Choose Differently

If the project only used one speed and one threshold, storing minutes directly would be simpler. But any sensitivity analysis makes the metres-first approach clearly better.
