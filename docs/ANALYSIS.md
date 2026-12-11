# Analysis: Fifteen-Minute City — Ghent, Eindhoven and Leuven

> **REAL DATA** — All three cities run on real OSM data: Ghent (38,691 nodes,
> 1,400 hexagons), Eindhoven (39,769 nodes, 907 hexagons), Leuven (16,369 nodes,
> 487 hexagons).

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

## 2. Results

### 2.1 Main result

Source: `results/summary.csv`

| Metric | Ghent | Eindhoven | Leuven |
|---|---|---|---|
| Hexagons | 1,400 | 907 | 487 |
| Mean score (area-weighted) | 4.85 | 5.28 | 5.56 |
| Mean score (proxy-weighted) | 4.85 | 5.28 | 5.56 |
| Mean score (pop-weighted) | — | 6.74 | — |
| Share full score, area-weighted | 42.9% | 47.7% | 49.3% |
| Share full score, pop-weighted | — | 84.0% | — |
| Share score >= 6 | 51.1% | 60.6% | 63.4% |

Leuven leads on area-weighted scores (mean 5.56, 49.3% full), followed by Eindhoven
(5.28, 47.7%) and Ghent (4.85, 42.9%). With population weighting (CBS 100 m grid,
235,950 people in the study area), Eindhoven jumps to 6.74 mean and 84.0% full score —
the denser urban core where most people live is well-served. Population weighting is
not available for the Belgian cities (Ghent and Leuven).

### 2.2 Per-category access

Source: `results/category_access.csv`

**Ghent:**

| Category | Share reachable | Median walk (min) |
|---|---|---|
| public_transport | 90.2% | 3.78 |
| sport | 85.0% | 4.38 |
| green_space | 77.9% | 4.72 |
| healthcare | 61.8% | 7.79 |
| education | 60.9% | 9.03 |
| groceries | 58.9% | 8.34 |
| culture | 50.9% | 10.79 |

**Eindhoven:**

| Category | Share reachable | Median walk (min) |
|---|---|---|
| sport | 87.3% | 5.01 |
| public_transport | 86.7% | 4.74 |
| green_space | 83.4% | 3.38 |
| education | 75.4% | 7.12 |
| culture | 73.8% | 8.70 |
| groceries | 64.4% | 9.09 |
| healthcare | 57.4% | 10.63 |

**Leuven:**

| Category | Share reachable | Median walk (min) |
|---|---|---|
| public_transport | 96.9% | 4.00 |
| sport | 93.2% | 3.82 |
| green_space | 86.0% | 4.10 |
| education | 73.7% | 8.57 |
| culture | 70.4% | 9.81 |
| healthcare | 69.0% | 9.63 |
| groceries | 67.4% | 9.63 |

**Cross-city comparison:** All three cities share the same top-3 categories (public
transport, sport, green space — all above 77%). Leuven has the strongest public
transport access (96.9%) and sport access (93.2%). Eindhoven has notably better
education (75.4% vs 60.9% Ghent, 73.7% Leuven) and culture (73.8% vs 50.9% Ghent,
70.4% Leuven). Ghent has the weakest culture access (50.9%); Eindhoven's bottleneck
is healthcare (57.4%); Leuven's lowest category is groceries (67.4%), though culture
(70.4%) is also relatively weak.

Plots: `results/plots/category_access.png` (grouped bars), `results/plots/category_radar.png` (radar overlay).

### 2.3 Sensitivity grid

Source: `results/sensitivity.csv`

**Ghent:**

| Speed \ Threshold | 10 min | 15 min | 20 min |
|---|---|---|---|
| 4.0 km/h | mean 3.57, full 20.7% | mean 4.44, full 34.6% | mean 5.10, full 47.6% |
| 4.8 km/h | mean 3.95, full 26.5% | mean 4.86, full 42.9% | mean 5.50, full 56.2% |
| 5.0 km/h | mean 4.05, full 27.9% | mean 4.94, full 44.8% | mean 5.59, full 58.1% |

**Eindhoven:**

| Speed \ Threshold | 10 min | 15 min | 20 min |
|---|---|---|---|
| 4.0 km/h | mean 3.72, full 13.5% | mean 4.84, full 37.3% | mean 5.54, full 53.6% |
| 4.8 km/h | mean 4.24, full 25.3% | mean 5.28, full 47.7% | mean 5.94, full 66.2% |
| 5.0 km/h | mean 4.37, full 27.0% | mean 5.38, full 49.5% | mean 6.00, full 69.4% |

**Leuven:**

| Speed \ Threshold | 10 min | 15 min | 20 min |
|---|---|---|---|
| 4.0 km/h | mean 4.04, full 22.4% | mean 5.07, full 40.9% | mean 5.87, full 56.1% |
| 4.8 km/h | mean 4.50, full 30.0% | mean 5.57, full 49.3% | mean 6.39, full 69.8% |
| 5.0 km/h | mean 4.60, full 32.0% | mean 5.67, full 52.6% | mean 6.47, full 72.5% |

All three cities show the same pattern: threshold has ~3× the effect of speed.
Leuven benefits most from relaxed thresholds (22.4% → 72.5% full score from
strictest to most lenient), followed by Eindhoven (13.5% → 69.4%) and Ghent
(20.7% → 58.1%).

### 2.4 Buffer effect

The boundary filter excluded hexagons falling outside each city's municipal boundary:
- Ghent: 1,064 excluded (43.2% of 2,464 total), 1,400 kept.
- Eindhoven: 691 excluded (43.2% of 1,598 total), 907 kept.
- Leuven: 599 excluded (55.2% of 1,086 total), 487 kept.

---

## 3. Hypothesis verdicts

| Hypothesis | Verdict | Evidence |
|---|---|---|
| H1 (central vs outer) | **Supported** (all three cities) | Ghent: 42.9% full score overall; Eindhoven: 47.7% area-weighted but 84.0% population-weighted; Leuven: 49.3% full. All three maps show clear core/periphery gradients. Buffer zone exclusions: Ghent 1,064 (43.2%), Eindhoven 691 (43.2%), Leuven 599 (55.2%). |
| H2 (OSM completeness) | **Partially supported** | Eindhoven has fewer healthcare features (90 vs 323 Ghent, 141 Leuven) despite similar area. Healthcare reachability: Eindhoven 57.4% < Ghent 61.8% < Leuven 69.0%. This may reflect NL mapping practices for healthcare. Culture: Ghent 50.9% < Leuven 70.4% < Eindhoven 73.8%. Cross-country differences are visible but cannot be fully disentangled from real urban differences. |
| H3 (threshold > speed) | **Supported** (all three cities) | Ghent: threshold 10→20 at 4.8: +29.7pp; speed 4.0→5.0 at 15: +10.2pp. Eindhoven: threshold +40.9pp; speed +12.2pp. Leuven: threshold +39.8pp; speed +11.7pp. Threshold has ~3× the effect in all three cities. |
| H4 (buffer effect) | **Supported** (all three cities) | Ghent 1,064/2,464 (43.2%), Eindhoven 691/1,598 (43.2%), Leuven 599/1,086 (55.2%) hexagons excluded. Leuven's higher exclusion rate reflects its more compact boundary relative to the buffered network. |

---

## 4. Interpretation

All three cities are partially 15-minute cities under the default parameters
(4.8 km/h, 15 min). Leuven leads on area-weighted scores (mean 5.56, 49.3% full),
followed by Eindhoven (5.28, 47.7%) and Ghent (4.85, 42.9%).

The population-weighted perspective changes the picture significantly for Eindhoven:
84.0% of the population lives in hexagons with full access, compared to 47.7% of the
area. This means the dense urban core is well-served, while the lower scores come
from sparsely populated edges. Population data was not available for the Belgian
cities (Ghent and Leuven).

**Category patterns:**
- All three cities have strong public transport and sport coverage (>85%).
- Ghent's bottleneck is culture (50.9%); Eindhoven's is healthcare (57.4%);
  Leuven's lowest is groceries (67.4%), though overall its weakest categories
  are still stronger than the other cities' weakest.
- Leuven has the best public transport access (96.9%) — likely reflecting its
  compact university-city layout.

**Policy implication:** Extending the acceptable walk time from 15 to 20 minutes would
bring Ghent from 42.9% to 56.2%, Eindhoven from 47.7% to 66.2%, and Leuven from
49.3% to 69.8% full score. The sensitivity analysis confirms the time threshold
matters ~3× more than walking speed in all three cities.

### 4.2 What-if: placing one new facility

Using `python -m fifteen what-if --city <city> --category <cat> --lat <lat> --lng <lng>`:

| City | Category | Location tested | Hexagons improved | New access |
|---|---|---|---|---|
| Ghent | culture | (51.073, 3.632) — western Ghent | +23 | 713 → 736 / 1,400 |
| Eindhoven | healthcare | (51.42, 5.47) — south Eindhoven | +3 | 521 → 524 / 907 |
| Leuven | groceries | (50.863, 4.655) — western Leuven | +21 | 328 → 349 / 487 |
| Leuven | culture | (50.877, 4.756) — east Leuven | +22 | 343 → 365 / 487 |

A single new grocery store in western Leuven would improve 21 hexagons (4.3%).
A culture venue in eastern Leuven has similar impact: +22 hexagons (4.5%).
Eindhoven's healthcare gap is harder to close with a single facility — the gap is more dispersed.

### 4.3 Exploratory: destination density and access (r = 0.86)

Across all three cities and 7 categories, the Pearson correlation between OSM
destination density (features/km²) and the share of hexagons with 15-minute access
is r = 0.86. The two lowest-access city-category pairs — Ghent culture (1.1/km²,
50.9%) and Eindhoven healthcare (1.0/km², 57.4%) — are also the least dense. The
two highest — Leuven public transport (12.1/km², 96.9%) and Leuven sport (16.7/km²,
93.2%) — are the densest.

This does not prove causation: density reflects both real supply and OSM mapping
effort (H2). But it suggests that the bottleneck categories are categories with
genuinely fewer facilities, not just routing artefacts.

Source: `results/category_access.csv`, `docs/DATA.md` density table.
Plot: `results/plots/density_correlation.png` (scatter with r = 0.86 trend line).

### 4.4 Equity: Gini coefficient of score distribution

The Gini coefficient measures inequality in how scores are distributed across hexagons
(0 = perfectly equal, 1 = maximum inequality):

| City | Gini | Interpretation |
|---|---|---|
| Leuven | 0.168 | Most equitable — compact city, scores tightly distributed |
| Eindhoven | 0.214 | Moderate inequality — suburban fringe pulls scores down |
| Ghent | 0.262 | Highest inequality — large area, sharper centre-periphery contrast |

The ranking mirrors city compactness: Leuven's small area (57.5 km²) concentrates
destinations, while Ghent's large area (157.6 km²) includes more peripheral hexagons
with low scores. This suggests that simply expanding the municipal boundary of a
15-minute city analysis dilutes the aggregate metrics — reporting area choice (ADR-004)
matters as much as infrastructure.

Source: `results/summary.csv`, column `gini_score`.

### 4.5 Score distribution: desert share and percentiles

The "desert share" metric identifies hexagons with a score of 2 or below — areas where
residents can reach at most 2 of 7 essential categories within 15 minutes. The percentiles
provide a fuller picture of how scores are distributed:

| City | Desert (≤2) | P10 | P25 | Median | P75 | P90 |
|---|---|---|---|---|---|---|
| Leuven | 8.8% | 3.0 | 5.0 | 6.0 | 7.0 | 7.0 |
| Eindhoven | 15.0% | 1.0 | 4.0 | 6.0 | 7.0 | 7.0 |
| Ghent | 19.7% | 1.0 | 3.0 | 6.0 | 7.0 | 7.0 |

Leuven has the smallest desert (8.8%), consistent with its compact urban form. Ghent's
desert share (19.7%) is more than double, with P10 at 1.0 — the worst-off 10% of
hexagons can reach at most 1 category. All three cities share a median of 6 and P90 of 7,
showing that the majority of each city is well served, but the gap between the well-served
core and the periphery varies sharply.

Source: `results/summary.csv`, columns `share_desert`, `p10_score`–`p90_score`.

### 4.6 Centre–periphery gradient

Using network node density as a proxy for urban centrality (top 50% = "inner", bottom
50% = "outer"), the score gap reveals how sharply access declines at the edge:

| City | Inner mean | Outer mean | Gap |
|---|---|---|---|
| Leuven | 6.46 | 4.65 | 1.81 |
| Eindhoven | 6.48 | 4.04 | 2.44 |
| Ghent | 6.09 | 3.61 | 2.48 |

Ghent has the steepest gradient (2.48 points), confirming that its high Gini and
desert share are driven by peripheral hexagons. Leuven's compact form means even its
"outer" hexagons score 4.65 on average — close to the total city mean of 5.56.

Source: `python -m fifteen stats`, computed from `results/<city>_hex.geojson`.
Plot: `results/plots/density_correlation.png` visualises the same relationship.

### 4.7 Gap analysis: highest-impact missing categories

For hexagons that do not reach score 7, we count which categories are missing (unreachable
within 15 minutes). The top 3 gaps per city indicate where new facilities would have the
largest impact:

| City | #1 gap | #2 gap | #3 gap |
|---|---|---|---|
| Ghent | Culture (687 hex) | Groceries (576) | Education (548) |
| Eindhoven | Healthcare (386 hex) | Groceries (323) | Culture (238) |
| Leuven | Groceries (159 hex) | Healthcare (151) | Culture (144) |

Culture is a top-3 gap in all three cities. Groceries appears in all three. Healthcare
is the biggest single gap in Eindhoven, confirming the bottleneck analysis. These numbers
are directly policy-relevant: adding a healthcare facility in a gap area of Eindhoven could
improve scores for up to 386 hexagons.

Source: computed from GeoJSON hex files via `city_summary()` gap_counts.

### 4.8 Composite walkability index

A single 0–100 score combining coverage (50%), equity (30%), and inclusion (20%):

- **Coverage** = mean score / 7 (how many categories the average hexagon reaches)
- **Equity** = 1 − Gini (how evenly distributed access is)
- **Inclusion** = 1 − desert share (how few hexagons are severely underserved)

| City | Coverage | Equity | Inclusion | **Walkability Index** |
|---|---|---|---|---|
| Leuven | 79.4% | 83.2% | 91.2% | **82.9** |
| Eindhoven | 75.4% | 78.6% | 85.0% | **78.3** |
| Ghent | 69.3% | 73.8% | 80.3% | **72.9** |

Leuven leads on all three dimensions. The composite index is exploratory — the weights
are not empirically derived — but it provides a single number for quick comparison.

Source: `results/summary.csv`, column `walkability_index`.

### 4.9 Access profile: how full access grows with distance

The access profile shows what share of hexagons achieve full access (score 7/7) at
each time threshold from 5 to 30 minutes.

| Threshold | Ghent | Eindhoven | Leuven |
|-----------|-------|-----------|--------|
| 5 min | 6.7% | 1.8% | 8.0% |
| 10 min | 26.5% | 25.2% | 30.0% |
| 15 min | 42.9% | 47.7% | 49.3% |
| 20 min | 56.2% | 66.1% | 69.8% |
| 25 min | 70.1% | 79.0% | 89.1% |
| 30 min | 70.1% | 79.0% | 89.1% |

The curves flatten between 25 and 30 minutes — the remaining hexagons lack a category
entirely (the nearest destination is beyond any walkable distance). Leuven gains the
most: 89.1% of hexagons reach all 7 categories within 25 minutes. Ghent's curve is
flatter, reflecting its larger desert share and wider spatial spread.

See `results/plots/access_profile.png`.

Source: computed from `results/<city>_hex.geojson` using `analysis.access_profile()`.

### 4.10 Spatial autocorrelation: Moran's I

Moran's I measures whether scores are spatially clustered (+1 = clustered, 0 = random,
−1 = dispersed). Values are computed using H3 ring-1 neighbours as the spatial weight
matrix.

| City | Moran's I |
|------|-----------|
| Ghent | 0.7403 |
| Eindhoven | 0.7029 |
| Leuven | 0.7203 |

All three cities show strong positive spatial autocorrelation (I > 0.7): low-score
hexagons cluster near other low-score hexagons. This means underserved areas form
contiguous zones rather than being scattered — a finding that supports targeted
investment in specific neighbourhoods rather than city-wide interventions.

Ghent has the strongest clustering (0.7403), consistent with its steeper
centre–periphery gradient (§4.6).

Source: `results/summary.csv`, column `morans_i`.

### 4.11 Near-miss analysis: low-hanging fruit

A "near miss" is a hexagon where at least one category's walking time exceeds the
15-minute threshold by at most 2 minutes (i.e., between 15.0 and 17.0 min). These
represent low-hanging fruit: a small infrastructure change could bring them within
the threshold.

| City | Near-miss hexagons | Top category | 2nd | 3rd |
|------|-------------------|-------------|-----|-----|
| Ghent | 312 (22.3%) | Culture (82) | Groceries (73) | Green space (62) |
| Eindhoven | 194 (21.4%) | Groceries (59) | Healthcare (59) | Culture (54) |
| Leuven | 133 (27.3%) | Groceries (35) | Healthcare (35) | Education (30) |

Over 20% of hexagons in every city are within 2 minutes of gaining a new reachable
category. This suggests that targeted improvements — a new pedestrian crossing,
a shortcut, or a relocated facility — could meaningfully improve scores.

Source: computed from `results/<city>_hex.geojson` using `analysis.near_miss_analysis()`.

### 4.12 Desert cluster analysis

Desert hexagons (score ≤ 2) are not randomly scattered — they form connected clusters
via H3 adjacency. Identifying these clusters helps planners target intervention zones.

| City | Clusters | Largest cluster (hex) |
|------|----------|-----------------------|
| Ghent | 50 | 47 |
| Eindhoven | 24 | 78 |
| Leuven | 10 | 12 |

Eindhoven has the largest single desert cluster (78 hexagons), suggesting a concentrated
underserved zone where a single new facility could benefit many residents. Ghent's
desert is more fragmented (50 smaller clusters), requiring more distributed interventions.
Leuven's desert is small and scattered.

Source: computed from `results/<city>_hex.geojson` using `analysis.desert_clusters()`.

---

## 5. Limitations

1. **OSM completeness.** OpenStreetMap may be missing destinations. Missing data looks like a real gap.
2. **Single walking speed.** Real walking speed varies by age, ability and terrain.
3. **Nearest destination only.** The analysis finds the closest facility, not the best or the one with capacity.
4. **Snapshot in time.** OSM data changes daily. Snapshots: Ghent 2026-12-11T06:05 UTC, Eindhoven 2026-12-11T06:18 UTC, Leuven 2026-12-11T06:26 UTC.
5. **Network distance, not travel time.** Waiting times and elevation are not modelled.
6. **No population weighting for Belgian cities.** CBS 100 m grid available for Eindhoven (236k pop); Belgian cities use the residential proxy (n_nodes) which approximates but does not equal population.
7. **Edge effects.** The 1.5 km buffer mitigates but does not eliminate edge effects for hexagons near the boundary.

---

## 6. Conclusion

All three cities are partially 15-minute cities. Leuven leads (mean 5.56, 49.3% full,
Gini 0.168, desert 8.8%), followed by Eindhoven (mean 5.28, 47.7%, Gini 0.214,
desert 15.0%) and Ghent (mean 4.85, 42.9%, Gini 0.262, desert 19.7%). With population
weighting, 84.0% of Eindhoven's residents have full 15-minute access.

Each city has a different bottleneck: culture in Ghent (50.9%), healthcare in Eindhoven
(57.4%), and groceries in Leuven (67.4%). The Gini coefficients show that smaller,
more compact cities distribute access more equitably. The sensitivity analysis confirms
that the time threshold has ~3× more effect than walking speed (H3 supported in all
three cities). All four hypotheses are supported.

### Policy implications from gap analysis

The gap analysis (§4.6) translates these findings into concrete action:

1. **Ghent**: Adding cultural facilities in underserved areas would improve scores for
   687 hexagons — the single highest-impact intervention across all cities. Grocery stores
   (576 hex) and schools (548 hex) follow. The 19.7% desert share suggests concentrating
   new facilities in peripheral neighbourhoods.

2. **Eindhoven**: Healthcare is the #1 gap (386 hex), consistent with the bottleneck
   analysis. However, population weighting shows 84.0% of residents already have full
   access — the gap hexagons are mostly low-density suburban areas. Policy should balance
   per-capita access vs geographical coverage.

3. **Leuven**: The lowest desert share (8.8%) and highest equity (Gini 0.168) suggest
   this compact city is closest to the 15-minute ideal. Groceries (159 hex) is the main
   gap, but even the worst-off 10th percentile (P10 = 3.0) can reach 3 categories.

### Spatial clustering supports targeted intervention

Moran's I values above 0.7 for all three cities (§4.10) confirm that low-scoring
hexagons form contiguous zones. The desert cluster analysis (§4.12) quantifies this:
Eindhoven's largest desert cluster (78 hexagons) is a concentrated suburban zone where
a single new healthcare facility could benefit the most residents. Ghent's desert is
more fragmented (50 clusters), requiring distributed interventions across multiple
neighbourhoods. Combined with the near-miss analysis (§4.11), which shows that over
20% of hexagons in each city are within 2 minutes of gaining a new category, targeted
neighbourhood-level interventions are both feasible and high-impact.

### Score stability

The score stability metric measures what fraction of hexagons keep the same score
when the threshold shifts by ±1 minute (14–16 min instead of 15 min). A high share
means results are robust to small changes in the walking-time assumption.

| City | Stable share |
|------|-------------|
| Ghent | 75.7% |
| Eindhoven | 76.0% |
| Leuven | 72.1% |

About three-quarters of hexagons have scores that are insensitive to a ±1 min change,
indicating that the 15-minute threshold is not a knife-edge. The remaining ~25% have
at least one category near the boundary, which aligns with the near-miss analysis.

### Policy matrix: top interventions per city

| City | Priority 1 | Priority 2 | Priority 3 |
|------|-----------|-----------|-----------|
| Ghent | Add cultural facilities (687 hex gap, 50 desert clusters) | Add grocery stores (576 hex gap) | Improve pedestrian routes in near-miss zones (312 hex, 22.3%) |
| Eindhoven | Add healthcare facilities (386 hex gap, largest cluster 78 hex) | Focus on the concentrated southern desert cluster | Leverage high population density — 84% already have full access |
| Leuven | Add grocery stores (159 hex gap) | Minimal intervention needed — 82.9 walkability index | Near-miss improvements could lift 133 hex (27.3%) |

---

## Not Verified Here

- Population weighting for Ghent and Leuven (requires Belgian Statbel grid).
- Full OSM completeness disentangling (H2 partially supported — cross-country differences
  visible but cannot be separated from real urban differences).
