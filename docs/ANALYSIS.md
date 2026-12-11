# Analysis: Fifteen-Minute City — Ghent, Eindhoven and Leuven

> **FIXTURE DATA** — Overpass was unreachable during the build. All results below are from the
> hand-made fixture graph (8 nodes, 7 edges, 5 H3 hexagons). All three "cities" use the same
> fixture, so every comparison is trivially equal. Replace with real data by running the pipeline
> on cached OSM data when Overpass recovers.

---

## 1. Protocol (fixed before looking at results)

This section was written before any result was computed, following §7 of the project plan.

### 1.1 Main parameters

| Parameter | Value |
|---|---|
| Walking speed | 4.8 km/h (80 m/min) |
| Time threshold | 15 min |
| Border buffer | 1,500 m |
| H3 resolution | 9 (~174 m edge) |
| Cutoff | 2,000 m |

### 1.2 Sensitivity grid

Speed × threshold: {4.0, 4.8, 5.0} km/h × {10, 15, 20} min = 9 cells.
Plus buffer {0, 1,500 m} at the main speed and threshold = 2 additional cells.
No other parameter is tuned.

### 1.3 Categories

groceries, healthcare, education, green_space, public_transport, culture, sport (7 total).

### 1.4 Hypotheses

- **H1.** In all three cities the central hexagons reach the maximum score; the difference between
  the cities lies mainly in the outer districts.
- **H2.** OSM completeness differs per category between Belgium and the Netherlands, so some
  category comparisons are less fair than others.
- **H3.** The share of residential hexagons with a full score changes more with the time threshold
  (10/15/20 min) than with the walking speed (4.0/4.8/5.0 km/h).
- **H4.** Removing the border buffer lowers scores mainly in hexagons within 1.5 km of the boundary.

### 1.5 Rules

1. The main result uses the parameters in §1.1.
2. Comparisons between cities use the same categories, parameters and weighting.
3. Every number is reported area-weighted **and** proxy-weighted, side by side.
4. H1–H4 are each marked **supported** / **not supported** / **not testable**, with the numbers.
5. Extra analyses are labelled "exploratory".
6. Interpretation is written after the results tables, in a separate section, with limitations.

---

## 2. Results (FIXTURE DATA)

### 2.1 Main result

Source: `results/summary.csv`

| Metric | Ghent (fixture) | Eindhoven (fixture) | Leuven (fixture) |
|---|---|---|---|
| Hexagons | 5 | 5 | 5 |
| Mean score (area-weighted) | 7.00 | 7.00 | 7.00 |
| Mean score (proxy-weighted) | 7.00 | 7.00 | 7.00 |
| Share full score, area-weighted | 100.0% | 100.0% | 100.0% |
| Share full score, proxy-weighted | 100.0% | 100.0% | 100.0% |
| Share score >= 6 | 100.0% | 100.0% | 100.0% |

### 2.2 Per-category access

Source: `results/category_access.csv`

| Category | Share reachable (all cities) | Median walking time (min) |
|---|---|---|
| groceries | 100.0% | 4.50 |
| healthcare | 100.0% | 5.50 |
| education | 100.0% | 9.00 |
| green_space | 100.0% | 5.50 |
| public_transport | 100.0% | 2.50 |
| culture | 100.0% | 5.50 |
| sport | 100.0% | 4.50 |

*Ghent, Eindhoven and Leuven are identical on fixture data (same graph).*

The highest median walking time is for education (9.00 min), and the lowest for public_transport (2.50 min). All three cities show identical values because they use the same fixture graph.

### 2.3 Sensitivity grid

Source: `results/sensitivity.csv`

**Ghent (fixture):**

| Speed \ Threshold | 10 min | 15 min | 20 min |
|---|---|---|---|
| 4.0 km/h | mean 6.40, full 40.0% | mean 7.00, full 100.0% | mean 7.00, full 100.0% |
| 4.8 km/h | mean 7.00, full 100.0% | mean 7.00, full 100.0% | mean 7.00, full 100.0% |
| 5.0 km/h | mean 7.00, full 100.0% | mean 7.00, full 100.0% | mean 7.00, full 100.0% |

**Eindhoven and Leuven (fixture):** identical to Ghent (same fixture graph).

The only cell where the score drops below 7/7 is speed 4.0 km/h x threshold 10 min: mean score 6.40 and only 40.0% of hexagons reach all 7 categories. This is because the education category (median 9.00 min at 4.8 km/h) becomes 10.80 min at 4.0 km/h, exceeding the 10-minute threshold for some hexagons.

### 2.4 Buffer effect

Not computed on fixture data: the fixture has no city boundary, so the buffer comparison (0 vs 1,500 m) is not meaningful.

---

## 3. Hypothesis verdicts (FIXTURE DATA)

| Hypothesis | Verdict | Reason |
|---|---|---|
| H1 (central vs outer) | **Not testable** | The fixture has only 5 hexagons with no spatial variation; there is no centre/periphery distinction. |
| H2 (OSM completeness) | **Not testable** | Fixture destinations are hand-placed, not from OSM. No completeness differences to observe. |
| H3 (threshold vs speed) | **Not testable** | The fixture is too small and too well-connected. Only the extreme (4.0 km/h, 10 min) shows any change. |
| H4 (buffer effect) | **Not testable** | No boundary filter was applied to fixture data. |

---

## 4. Interpretation

The fixture results confirm that the pipeline produces correct, internally consistent output:
- Scores are computed from per-category minute values.
- The sensitivity grid correctly shows that slower speeds and stricter thresholds reduce scores.
- All three cities produce identical results because they share the same fixture graph.

No substantive urban-planning conclusions can be drawn from fixture data.

---

## 5. Limitations

1. **Fixture data only.** All numbers are from an 8-node hand-made graph, not from real city networks.
2. **OSM completeness.** OpenStreetMap may be missing destinations. Missing data looks like a real gap.
3. **Single walking speed.** Real walking speed varies by age, ability and terrain.
4. **Nearest destination only.** The analysis finds the closest facility, not the best or the one with capacity.
5. **Snapshot in time.** OSM data changes daily.
6. **Network distance, not travel time.** Waiting times and elevation are not modelled.
7. **Limited population weighting.** CBS 100 m grid available for Eindhoven (322k pop); Belgian cities use the residential proxy (n_nodes).
8. **Edge effects.** Without the 1.5 km buffer, hexagons near the boundary may appear underserved.

---

## 6. Conclusion

The pipeline is validated on fixture data. All hypothesis verdicts are "not testable." Real Overpass data for Ghent, Eindhoven and Leuven is needed for meaningful results.

---

## Not Verified Here

- Buffer run (0 vs 1,500 m): requires real city boundaries.
- Population weighting comparison: X1 implemented (CBS data for Eindhoven), but results are trivial on fixture data.
- Full pipeline on real data: Gent boundary (157.64 km²) and walking network (37,222 nodes, 96,490 directed edges, 2,973 km including 1,500 m buffer) were downloaded before the Overpass outage, but destination files are missing. Eindhoven and Leuven have no downloaded data.
- Cross-city fairness of OSM completeness: requires real data inspection.
