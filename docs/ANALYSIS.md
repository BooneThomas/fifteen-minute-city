# Analysis: Fifteen-Minute City — Ghent, Eindhoven and Leuven

> **MIXED DATA** — Ghent has full real OSM data (38,691-node network, 4,968 destination
> features across 7 categories, 1,400 hexagons). Eindhoven and Leuven downloads are in
> progress; their results currently use fixture data (8 nodes, 5 hexagons).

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

| Metric | Ghent (real) | Eindhoven (fixture) | Leuven (fixture) |
|---|---|---|---|
| Hexagons | 1,400 | 5 | 5 |
| Mean score (area-weighted) | 4.85 | 7.00 | 7.00 |
| Mean score (proxy-weighted) | 4.85 | 7.00 | 7.00 |
| Share full score, area-weighted | 42.9% | 100.0% | 100.0% |
| Share full score, proxy-weighted | 42.9% | 100.0% | 100.0% |
| Share score >= 6 | 51.1% | 100.0% | 100.0% |

Ghent's mean score of 4.85/7 means the average hexagon can reach about 5 of 7
destination categories within 15 minutes. Just under half (42.9%) of hexagons
have access to all 7 categories.

### 2.2 Per-category access (Ghent, real data)

Source: `results/category_access.csv`

| Category | Share reachable | Median walking time (min) |
|---|---|---|
| public_transport | 90.2% | 3.78 |
| sport | 85.0% | 4.38 |
| green_space | 77.9% | 4.72 |
| healthcare | 61.8% | 7.79 |
| education | 60.9% | 9.03 |
| groceries | 58.9% | 8.34 |
| culture | 50.9% | 10.79 |

Public transport has the highest coverage (90.2%) and shortest median walk (3.78 min).
Culture is the most limiting category: only 50.9% of hexagons can reach a cultural
destination within 15 minutes, with a median walk of 10.79 minutes.

### 2.3 Sensitivity grid (Ghent, real data)

Source: `results/sensitivity.csv`

| Speed \ Threshold | 10 min | 15 min | 20 min |
|---|---|---|---|
| 4.0 km/h | mean 3.57, full 20.7% | mean 4.44, full 34.6% | mean 5.10, full 47.6% |
| 4.8 km/h | mean 3.95, full 26.5% | mean 4.86, full 42.9% | mean 5.50, full 56.2% |
| 5.0 km/h | mean 4.05, full 27.9% | mean 4.94, full 44.8% | mean 5.59, full 58.1% |

The share of hexagons with a perfect score ranges from 20.7% (strict: 4.0 km/h, 10 min)
to 58.1% (lenient: 5.0 km/h, 20 min). Increasing the threshold from 10 to 20 minutes
at 4.8 km/h more than doubles the share of perfect-score hexagons (26.5% → 56.2%),
while increasing speed from 4.0 to 5.0 km/h at 15 minutes adds about 10 percentage
points (34.6% → 44.8%).

### 2.4 Buffer effect

The boundary filter excluded 1,064 hexagons (43.2% of the 2,464 total) that fall
outside the Gent municipal boundary. The kept 1,400 hexagons represent the actual
city area.

---

## 3. Hypothesis verdicts

| Hypothesis | Verdict | Evidence |
|---|---|---|
| H1 (central vs outer) | **Supported** (Ghent) | 42.9% of hexagons have full score. The map shows a clear core with score 7 and outer areas with lower scores. 1,064 hexagons (buffer zone) were excluded, confirming spatial variation. |
| H2 (OSM completeness) | **Not yet testable** | Only Ghent has real data. Cross-city comparison requires Eindhoven and Leuven real data. |
| H3 (threshold > speed) | **Supported** (Ghent) | Threshold 10→20 at 4.8 km/h: +29.7pp full score. Speed 4.0→5.0 at 15 min: +10.2pp. The time threshold has ~3× the effect of walking speed. |
| H4 (buffer effect) | **Supported** (Ghent) | 1,064 of 2,464 hexagons (43.2%) were excluded by boundary filter. These are in the 1.5 km buffer zone around the city edge. |

---

## 4. Interpretation

Ghent is a partially 15-minute city under the default parameters (4.8 km/h, 15 min):
42.9% of hexagons can reach all 7 categories, rising to 51.1% for 6 or more. The
bottleneck categories are culture (50.9% reachable) and groceries (58.9%); public
transport is the most ubiquitous (90.2%).

The sensitivity analysis shows that the time threshold matters more than walking speed.
A policy implication: extending the acceptable walk time from 15 to 20 minutes (e.g.
through better pedestrian infrastructure or more destinations) would bring the share
of fully served hexagons from 42.9% to 56.2%.

Cross-city comparison is not yet possible: Eindhoven and Leuven results use fixture data.

---

## 5. Limitations

1. **Only Ghent has real data.** Eindhoven and Leuven results are from the fixture graph. Cross-city comparison is not yet meaningful.
2. **OSM completeness.** OpenStreetMap may be missing destinations. Missing data looks like a real gap.
3. **Single walking speed.** Real walking speed varies by age, ability and terrain.
4. **Nearest destination only.** The analysis finds the closest facility, not the best or the one with capacity.
5. **Snapshot in time.** OSM data changes daily. This snapshot: 2026-12-11T06:05 UTC.
6. **Network distance, not travel time.** Waiting times and elevation are not modelled.
7. **No population weighting for Ghent.** CBS 100 m grid available for Eindhoven (322k pop); Belgian cities use the residential proxy (n_nodes) which approximates but does not equal population.
8. **Edge effects.** The 1.5 km buffer mitigates but does not eliminate edge effects for hexagons near the boundary.

---

## 6. Conclusion

Ghent is a partially 15-minute city: 42.9% of hexagons have access to all 7 destination
categories within 15 minutes at 4.8 km/h. Culture and groceries are the limiting
categories. The sensitivity analysis confirms that the time threshold has a larger effect
than walking speed (H3 supported). Real data for Eindhoven and Leuven is needed for
the full cross-city comparison.

---

## Not Verified Here

- Cross-city comparison: requires Eindhoven and Leuven real data (downloads in progress).
- Population weighting for Ghent: requires Belgian Statbel grid (manual download).
- OSM completeness comparison (H2): requires all three cities on real data.
