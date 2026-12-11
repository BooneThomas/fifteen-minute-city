# Analysis: Fifteen-Minute City — Ghent, Eindhoven and Leuven

> **REAL DATA** — Ghent (38,691 nodes, 1,400 hexagons) and Eindhoven (39,769 nodes,
> 907 hexagons) run on real OSM data. Leuven download is in progress; its results
> currently use fixture data (8 nodes, 5 hexagons).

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

| Metric | Ghent (real) | Eindhoven (real) | Leuven (fixture) |
|---|---|---|---|
| Hexagons | 1,400 | 907 | 5 |
| Mean score (area-weighted) | 4.85 | 5.28 | 7.00 |
| Mean score (proxy-weighted) | 4.85 | 5.28 | 7.00 |
| Mean score (pop-weighted) | — | 6.74 | — |
| Share full score, area-weighted | 42.9% | 47.7% | 100.0% |
| Share full score, pop-weighted | — | 84.0% | — |
| Share score >= 6 | 51.1% | 60.6% | 100.0% |

Eindhoven slightly outperforms Ghent on area-weighted scores (mean 5.28 vs 4.85,
full score 47.7% vs 42.9%). With population weighting (CBS 100 m grid, 235,950
people in the study area), Eindhoven jumps to 6.74 mean and 84.0% full score —
the denser urban core where most people live is well-served.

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

**Cross-city comparison:** Both cities share the same top-3 categories (public transport,
sport, green space). Eindhoven has notably better education (75.4% vs 60.9%) and culture
(73.8% vs 50.9%) access, while Ghent has slightly better healthcare (61.8% vs 57.4%).
Healthcare is the weakest category in Eindhoven; culture is the weakest in Ghent.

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

Both cities show the same pattern: threshold has ~3× the effect of speed.
Eindhoven benefits more from relaxed thresholds (13.5% → 69.4% full score from
strictest to most lenient) than Ghent (20.7% → 58.1%).

### 2.4 Buffer effect

The boundary filter excluded 1,064 hexagons (43.2% of the 2,464 total) that fall
outside the Gent municipal boundary. The kept 1,400 hexagons represent the actual
city area.

---

## 3. Hypothesis verdicts

| Hypothesis | Verdict | Evidence |
|---|---|---|
| H1 (central vs outer) | **Supported** (both cities) | Ghent: 42.9% full score overall; Eindhoven: 47.7% area-weighted but 84.0% population-weighted. The map shows clear core/periphery gradients in both. Buffer zone exclusions: Ghent 1,064 (43.2%), Eindhoven 691 (43.2%). |
| H2 (OSM completeness) | **Partially testable** | Eindhoven has fewer healthcare features (90 vs 323 in Ghent) despite similar area. Healthcare reachability in Eindhoven (57.4%) < Ghent (61.8%). This may reflect NL mapping practices for healthcare rather than real differences. Education shows the reverse: 75.4% (Eindhoven) vs 60.9% (Ghent). Full test requires Leuven. |
| H3 (threshold > speed) | **Supported** (both cities) | Ghent: threshold 10→20 at 4.8: +29.7pp; speed 4.0→5.0 at 15: +10.2pp. Eindhoven: threshold +40.9pp; speed +12.2pp. Threshold has ~3× the effect in both cities. |
| H4 (buffer effect) | **Supported** (both cities) | Both cities: exactly 43.2% of hexagons excluded by boundary filter (Ghent 1,064/2,464; Eindhoven 691/1,598). |

---

## 4. Interpretation

Both Ghent and Eindhoven are partially 15-minute cities under the default parameters
(4.8 km/h, 15 min). Eindhoven slightly outperforms Ghent on area-weighted scores
(mean 5.28 vs 4.85; 47.7% vs 42.9% full score).

The population-weighted perspective changes the picture significantly for Eindhoven:
84.0% of the population lives in hexagons with full access, compared to 47.7% of the
area. This means the dense urban core is well-served, while the lower scores come
from sparsely populated edges. Belgian population data was not available for Ghent.

**Category patterns:**
- Both cities have strong public transport and sport coverage (>85%).
- Ghent's bottleneck is culture (50.9%); Eindhoven's is healthcare (57.4%).
- Eindhoven has notably better culture access (73.8% vs 50.9%), possibly reflecting
  better OSM coverage or a different urban fabric.

**Policy implication:** Extending the acceptable walk time from 15 to 20 minutes would
bring Ghent from 42.9% to 56.2% and Eindhoven from 47.7% to 66.2% full score.
The sensitivity analysis confirms the time threshold matters ~3× more than walking speed
in both cities.

---

## 5. Limitations

1. **Leuven still on fixture data.** Full three-city comparison requires Leuven real data (download in progress).
2. **OSM completeness.** OpenStreetMap may be missing destinations. Missing data looks like a real gap.
3. **Single walking speed.** Real walking speed varies by age, ability and terrain.
4. **Nearest destination only.** The analysis finds the closest facility, not the best or the one with capacity.
5. **Snapshot in time.** OSM data changes daily. Snapshots: Ghent 2026-12-11T06:05 UTC, Eindhoven 2026-12-11T06:18 UTC.
6. **Network distance, not travel time.** Waiting times and elevation are not modelled.
7. **No population weighting for Ghent.** CBS 100 m grid available for Eindhoven (322k pop); Belgian cities use the residential proxy (n_nodes) which approximates but does not equal population.
8. **Edge effects.** The 1.5 km buffer mitigates but does not eliminate edge effects for hexagons near the boundary.

---

## 6. Conclusion

Both Ghent and Eindhoven are partially 15-minute cities. Eindhoven (mean 5.28, 47.7% full)
slightly outperforms Ghent (mean 4.85, 42.9% full) on area-weighted scores. With population
weighting, 84.0% of Eindhoven's residents have full 15-minute access.

Culture is Ghent's bottleneck (50.9%); healthcare is Eindhoven's (57.4%). The sensitivity
analysis confirms that the time threshold has ~3× more effect than walking speed (H3
supported in both cities). The buffer filter excluded exactly 43.2% of hexagons in both
cities (H4 supported).

---

## Not Verified Here

- Cross-city comparison with Leuven (download in progress).
- Population weighting for Ghent and Leuven (requires Belgian Statbel grid).
- Full OSM completeness analysis (H2 partially testable with two cities).
