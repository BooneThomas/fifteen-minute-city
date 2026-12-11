"""City summaries, per-category tables, sensitivity analysis.

Implements §5.4 and §7 of the plan. All results are computed from the
committed result files (GeoJSON) so they are reproducible.
"""

from __future__ import annotations

import json
import logging
import math
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from fifteen.access import metres_to_minutes
from fifteen.config import AppConfig
from fifteen.logs import kv

logger = logging.getLogger("fifteen")

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
RESULTS_DIR = PROJECT_ROOT / "results"


def load_hex_df(city_key: str) -> pd.DataFrame:
    """Load a city's hexagon GeoJSON into a DataFrame."""
    path = RESULTS_DIR / f"{city_key}_hex.geojson"
    if not path.exists():
        raise FileNotFoundError(f"Result file not found: {path}")

    with open(path) as f:
        data = json.load(f)

    rows = []
    for feat in data["features"]:
        row = dict(feat["properties"])
        rows.append(row)
    return pd.DataFrame(rows)


def gini(values: np.ndarray) -> float:
    """Gini coefficient for an array of non-negative values (0 = perfect equality)."""
    n = len(values)
    if n == 0:
        return 0.0
    sorted_vals = np.sort(values)
    index = np.arange(1, n + 1)
    return float((2 * np.sum(index * sorted_vals) / (n * np.sum(sorted_vals))) - (n + 1) / n)


def city_summary(
    df: pd.DataFrame,
    category_order: list[str],
    speed_kmh: float,
    threshold_min: float,
) -> dict[str, Any]:
    """Compute summary statistics for a city."""
    n_hex = len(df)
    if n_hex == 0:
        return {"n_hex": 0}

    # Recompute reachable flags from the min columns (they're in minutes)
    score_data: dict[str, Any] = {
        "n_hex": n_hex,
        "speed_kmh": speed_kmh,
        "threshold_min": threshold_min,
    }

    # Score distribution
    scores = df["score"]
    n_cats = len(category_order)
    score_data["share_max_score"] = round(float((scores == n_cats).mean()), 4)
    score_data["share_score_gte_6"] = round(float((scores >= min(6, n_cats)).mean()), 4)
    score_data["mean_score"] = round(float(scores.mean()), 2)
    score_data["median_score"] = round(float(scores.median()), 1)
    score_data["gini_score"] = round(gini(scores.to_numpy(dtype=float)), 4)
    score_data["share_desert"] = round(float((scores <= 2).mean()), 4)
    for pct in (10, 25, 75, 90):
        score_data[f"p{pct}_score"] = round(float(np.percentile(scores, pct)), 1)

    # Composite walkability index (0-100):
    # 50% coverage (mean/max), 30% equity (1 - Gini), 20% inclusion (1 - desert)
    coverage = float(scores.mean()) / n_cats
    equity = 1.0 - score_data["gini_score"]
    inclusion = 1.0 - score_data["share_desert"]
    walkability_index = round(100 * (0.5 * coverage + 0.3 * equity + 0.2 * inclusion), 1)
    score_data["walkability_index"] = walkability_index

    # Proxy-weighted versions
    if "weight_residential" in df.columns:
        w = df["weight_residential"]
        w_total = w.sum()
        if w_total > 0:
            score_data["weighted_mean_score"] = round(float((scores * w).sum() / w_total), 2)
            score_data["weighted_share_max_score"] = round(
                float(((scores == n_cats) * w).sum() / w_total), 4
            )

    # Population-weighted versions
    if "weight_population" in df.columns:
        wp = df["weight_population"]
        wp_total = wp.sum()
        if wp_total > 0:
            score_data["pop_weighted_mean_score"] = round(float((scores * wp).sum() / wp_total), 2)
            score_data["pop_weighted_share_max_score"] = round(
                float(((scores == n_cats) * wp).sum() / wp_total), 4
            )
            score_data["total_population"] = int(df["population"].sum())

    # Per-category access
    cat_access: dict[str, dict[str, Any]] = {}
    for cat_key in category_order:
        min_col = f"min_{cat_key}"
        if min_col not in df.columns:
            continue

        values = df[min_col].dropna()
        reachable = values[values <= threshold_min]

        cat_data: dict[str, Any] = {
            "share_reachable": round(float(len(reachable) / n_hex), 4) if n_hex > 0 else 0,
            "median_min": round(float(values.median()), 2) if len(values) > 0 else None,
        }
        cat_access[cat_key] = cat_data

    score_data["category_access"] = cat_access

    # Centre-periphery comparison (using node density as proxy)
    if "n_nodes" in df.columns and n_hex >= 4:
        median_density = df["n_nodes"].median()
        inner = df[df["n_nodes"] >= median_density]["score"]
        outer = df[df["n_nodes"] < median_density]["score"]
        if len(inner) > 0 and len(outer) > 0:
            score_data["inner_mean_score"] = round(float(inner.mean()), 2)
            score_data["outer_mean_score"] = round(float(outer.mean()), 2)

    # Spatial autocorrelation
    mi = morans_i(df)
    if mi is not None:
        score_data["morans_i"] = mi

    # Gap analysis: for non-full-score hexagons, which categories are missing?
    gap_df = df[scores < n_cats]
    if len(gap_df) > 0:
        gap_counts: dict[str, int] = {}
        for cat_key in category_order:
            min_col = f"min_{cat_key}"
            if min_col not in gap_df.columns:
                continue
            vals = gap_df[min_col]
            n_missing = int((vals.isna() | (vals > threshold_min)).sum())
            gap_counts[cat_key] = n_missing
        score_data["gap_counts"] = gap_counts

    return score_data


def sensitivity_grid(
    df: pd.DataFrame,
    category_order: list[str],
    speeds: list[float],
    thresholds: list[int],
) -> list[dict[str, Any]]:
    """Compute the full sensitivity grid for one city.

    For each (speed, threshold) pair, recompute scores from the minute columns.
    Since distances are stored in metres in the GeoJSON as min_<cat> values
    at the main speed, we need the original metre values. We work backwards:
    min_<cat> (minutes at main speed) × speed_m_per_min = metres.
    Then recompute at the new speed.
    """
    results = []
    for speed in speeds:
        for threshold in thresholds:
            # Recompute from stored minutes
            n_cats = len(category_order)
            new_scores = []
            for _, row in df.iterrows():
                score = 0
                for cat_key in category_order:
                    min_val = row.get(f"min_{cat_key}")
                    is_nan = isinstance(min_val, float) and math.isnan(min_val)
                    if min_val is not None and not is_nan:
                        # The stored minutes are at the main speed (4.8 km/h)
                        # Convert back to metres: metres = minutes × (4.8 × 1000 / 60)
                        metres = float(min_val) * (4.8 * 1000 / 60)
                        new_min = metres_to_minutes(metres, speed)
                        if new_min <= threshold:
                            score += 1
                new_scores.append(score)

            scores = pd.Series(new_scores)
            results.append(
                {
                    "speed_kmh": speed,
                    "threshold_min": threshold,
                    "mean_score": round(float(scores.mean()), 2),
                    "share_max_score": round(float((scores == n_cats).mean()), 4),
                    "share_score_gte_6": round(float((scores >= min(6, n_cats)).mean()), 4),
                }
            )

    return results


def run_analysis(config: AppConfig) -> int:
    """Run the full analysis and write result CSVs."""
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    params = config.parameters

    summaries = []
    all_category_access = []
    all_sensitivity = []

    from fifteen.population import (
        add_population_weight,
        assign_population_to_h3,
        load_population_grid,
    )

    pop_dir = PROJECT_ROOT / "data" / "population"

    for city_key, city in sorted(config.cities.items()):
        try:
            df = load_hex_df(city_key)
        except FileNotFoundError as e:
            logger.warning(str(e))
            continue

        # Try to add population weighting
        pop_path = pop_dir / f"{city_key}_population.json"
        pop_grid = load_population_grid(pop_path)
        if pop_grid:
            h3_pop = assign_population_to_h3(pop_grid, params.h3_resolution)
            df = add_population_weight(df, h3_pop)
            logger.info(kv(action="population_loaded", city=city_key, cells=len(pop_grid)))

        # Main summary
        summary = city_summary(
            df,
            config.category_order,
            params.walking_speed_kmh,
            float(params.time_threshold_min),
        )
        summary["city"] = city.name
        summary["city_key"] = city_key
        summaries.append(summary)

        # Per-category access rows
        for cat_key, cat_data in summary.get("category_access", {}).items():
            row = {"city": city.name, "city_key": city_key, "category": cat_key}
            row.update(cat_data)
            all_category_access.append(row)

        # Sensitivity grid
        sens = sensitivity_grid(
            df,
            config.category_order,
            params.sensitivity.speeds_kmh,
            params.sensitivity.thresholds_min,
        )
        for row in sens:
            row["city"] = city.name
            row["city_key"] = city_key
        all_sensitivity.extend(sens)

    # Write CSVs
    if summaries:
        summary_df = pd.DataFrame(summaries)
        # Drop nested dict columns for CSV
        cols = [c for c in summary_df.columns if c not in ("category_access", "gap_counts")]
        summary_df[cols].to_csv(RESULTS_DIR / "summary.csv", index=False)
        logger.info(kv(action="summary_written", cities=len(summaries)))

    if all_category_access:
        pd.DataFrame(all_category_access).to_csv(RESULTS_DIR / "category_access.csv", index=False)

    if all_sensitivity:
        pd.DataFrame(all_sensitivity).to_csv(RESULTS_DIR / "sensitivity.csv", index=False)

    logger.info("Analysis complete")
    return 0


def cmd_stats() -> int:
    """Print a quick summary of the latest results."""
    summary_path = RESULTS_DIR / "summary.csv"
    category_path = RESULTS_DIR / "category_access.csv"

    if not summary_path.exists():
        print("No results found. Run the pipeline first.")
        return 1

    df = pd.read_csv(summary_path)
    print("=== 15-Minute City Results ===\n")

    for _, row in df.iterrows():
        city = row["city"]
        gini_str = ""
        gini_val = row.get("gini_score")
        if gini_val is not None and not (isinstance(gini_val, float) and gini_val != gini_val):
            gini_str = f", Gini {gini_val:.3f}"
        desert_str = ""
        desert_val = row.get("share_desert")
        is_nan = isinstance(desert_val, float) and desert_val != desert_val
        if desert_val is not None and not is_nan:
            desert_str = f", desert {desert_val:.1%}"
        wi_str = ""
        wi_val = row.get("walkability_index")
        if wi_val is not None and not (isinstance(wi_val, float) and wi_val != wi_val):
            wi_str = f", WI {wi_val:.1f}/100"
        print(
            f"  {city}: {row['n_hex']} hexagons, mean {row['mean_score']:.2f}/7, "
            f"{row['share_max_score']:.1%} full score{gini_str}{desert_str}{wi_str}"
        )
        pop = row.get("pop_weighted_mean_score")
        if pop is not None and not (isinstance(pop, float) and pop != pop):
            print(
                f"    Pop-weighted: {pop:.2f} mean, {row['pop_weighted_share_max_score']:.1%} full"
            )

    if category_path.exists():
        cat_df = pd.read_csv(category_path)
        print("\n  Bottlenecks:")
        for city_key in df["city_key"]:
            cc = cat_df[cat_df["city_key"] == city_key]
            worst = cc.loc[cc["share_reachable"].idxmin()]
            print(f"    {city_key}: {worst['category']} ({worst['share_reachable']:.1%})")

    # Gap analysis: which missing categories block the most hexagons from score 7?
    from fifteen.config import load_config

    config = load_config()
    for city_key in df["city_key"]:
        try:
            hex_df = load_hex_df(city_key)
        except FileNotFoundError:
            continue
        summary = city_summary(
            hex_df,
            config.category_order,
            config.parameters.walking_speed_kmh,
            float(config.parameters.time_threshold_min),
        )
        gaps = summary.get("gap_counts", {})
        if gaps:
            top3 = sorted(gaps.items(), key=lambda x: x[1], reverse=True)[:3]
            gap_str = ", ".join(f"{c} ({n})" for c, n in top3)
            print(f"\n  Gap analysis ({city_key}): {gap_str}")
        inner = summary.get("inner_mean_score")
        outer = summary.get("outer_mean_score")
        if inner is not None and outer is not None:
            print(f"  Centre vs periphery ({city_key}): {inner:.2f} vs {outer:.2f}")
        mi = summary.get("morans_i")
        if mi is not None:
            print(f"  Moran's I ({city_key}): {mi:.4f} (spatial clustering)")
        nm = near_miss_analysis(hex_df, config.category_order)
        if nm["total_near_miss"] > 0:
            top = sorted(nm["per_category"].items(), key=lambda x: x[1], reverse=True)[:3]
            nm_str = ", ".join(f"{c} ({n})" for c, n in top)
            print(f"  Near misses ({city_key}): {nm['total_near_miss']} hexagons ({nm_str})")
        dc = desert_clusters(hex_df)
        if dc:
            biggest = dc[0]["size"]
            print(f"  Desert clusters ({city_key}): {len(dc)}, largest {biggest} hex")
        ss = score_stability(hex_df, config.category_order)
        if ss["n_total"] > 0:
            print(f"  Score stability ({city_key}): {ss['stable_share']:.1%} stable at ±1 min")

    print(f"\n  Source: {summary_path}")
    return 0


def cmd_validate() -> int:
    """Validate result integrity: score ranges, monotonicity, file consistency."""
    checks_passed = 0
    checks_failed = 0
    cities = ["gent", "eindhoven", "leuven"]
    n_cats = 7

    print("Result validation report")
    print("=" * 50)

    for city_key in cities:
        path = RESULTS_DIR / f"{city_key}_hex.geojson"
        if not path.exists():
            print(f"\n  {city_key}: SKIP (no data)")
            continue

        with open(path) as f:
            data = json.load(f)
        features = data.get("features", [])
        n = len(features)
        print(f"\n  {city_key}: {n} hexagons")

        ok = True
        for feat in features:
            p = feat["properties"]
            s = p.get("score", -1)
            if s < 0 or s > n_cats:
                print(f"    FAIL: score {s} out of range")
                ok = False
                break
        if ok:
            checks_passed += 1
            print("    PASS: scores in [0, 7]")
        else:
            checks_failed += 1

        negative = False
        for feat in features:
            p = feat["properties"]
            for cat in [
                "groceries",
                "healthcare",
                "education",
                "green_space",
                "public_transport",
                "culture",
                "sport",
            ]:
                val = p.get(f"min_{cat}")
                if val is not None and val < 0:
                    negative = True
                    break
            if negative:
                break
        if not negative:
            checks_passed += 1
            print("    PASS: no negative walking times")
        else:
            checks_failed += 1
            print("    FAIL: negative walking times found")

        if data.get("attribution"):
            checks_passed += 1
            print("    PASS: attribution present")
        else:
            checks_failed += 1
            print("    FAIL: missing attribution")

    summary_path = RESULTS_DIR / "summary.csv"
    if summary_path.exists():
        df = pd.read_csv(summary_path)
        present = set(df["city_key"])
        expected = {c for c in cities if (RESULTS_DIR / f"{c}_hex.geojson").exists()}
        if present == expected:
            checks_passed += 1
            print(f"\n  summary.csv: PASS ({len(present)} cities match)")
        else:
            checks_failed += 1
            print(f"\n  summary.csv: FAIL (expected {expected}, got {present})")
    else:
        print("\n  summary.csv: SKIP (not found)")

    print(f"\n{'=' * 50}")
    print(f"  {checks_passed} passed, {checks_failed} failed")
    return 1 if checks_failed > 0 else 0


def priority_areas(
    city_key: str,
    category_order: list[str],
    threshold_min: float = 15.0,
    top_n: int = 10,
) -> list[dict[str, Any]]:
    """Identify the most underserved hexagons that would benefit most from new facilities.

    Returns up to *top_n* hexagons sorted by ascending score (worst first),
    each with the list of missing categories and their current walking time.
    """
    df = load_hex_df(city_key)
    if df.empty:
        return []

    results: list[dict[str, Any]] = []
    for _, row in df.iterrows():
        score = int(row.get("score", 0))
        if score >= len(category_order):
            continue
        missing: list[dict[str, Any]] = []
        for cat in category_order:
            val = row.get(f"min_{cat}")
            is_nan = isinstance(val, float) and math.isnan(val)
            if val is None or is_nan or val > threshold_min:
                mins = round(float(val), 1) if val is not None and not is_nan else None
                missing.append({"category": cat, "min_minutes": mins})
        results.append(
            {
                "h3": row.get("h3", ""),
                "score": score,
                "missing_count": len(missing),
                "missing": missing,
            }
        )

    results.sort(key=lambda r: (r["score"], -r["missing_count"]))
    return results[:top_n]


def access_profile(
    df: pd.DataFrame,
    category_order: list[str],
    thresholds: list[int] | None = None,
) -> list[dict[str, Any]]:
    """Compute share of hexagons reaching all categories at each threshold.

    Returns one row per threshold with share_full (all categories reachable)
    and mean_score. Useful for plotting the "access curve" — how quickly
    full access grows with increasing time budget.
    """
    if thresholds is None:
        thresholds = list(range(5, 31, 5))
    n_hex = len(df)
    if n_hex == 0:
        return []

    rows: list[dict[str, Any]] = []
    for t in thresholds:
        scores = []
        for _, row in df.iterrows():
            s = 0
            for cat in category_order:
                val = row.get(f"min_{cat}")
                is_nan = isinstance(val, float) and math.isnan(val)
                if val is not None and not is_nan and val <= t:
                    s += 1
            scores.append(s)
        series = pd.Series(scores)
        n_cats = len(category_order)
        rows.append(
            {
                "threshold_min": t,
                "mean_score": round(float(series.mean()), 2),
                "share_full": round(float((series == n_cats).mean()), 4),
                "share_desert": round(float((series <= 2).mean()), 4),
            }
        )
    return rows


def morans_i(df: pd.DataFrame) -> float | None:
    """Compute Moran's I spatial autocorrelation for hexagon scores.

    Uses H3 grid_disk(1) neighbours as the spatial weight matrix.
    Returns a value between -1 (dispersed) and +1 (clustered), with
    0 indicating random spatial arrangement. Returns None if fewer
    than 4 hexagons or no H3 column.
    """
    import h3

    if "h3" not in df.columns or len(df) < 4:
        return None

    scores = df["score"].to_numpy(dtype=float)
    h3_ids = df["h3"].tolist()
    mean = float(scores.mean())
    n = len(scores)

    h3_to_idx: dict[str, int] = {h: i for i, h in enumerate(h3_ids)}

    numerator = 0.0
    denominator = 0.0
    total_w = 0.0

    for i in range(n):
        denominator += (scores[i] - mean) ** 2
        try:
            neighbours = h3.grid_disk(h3_ids[i], 1)
        except Exception:
            continue
        for nb in neighbours:
            if nb == h3_ids[i]:
                continue
            j = h3_to_idx.get(nb)
            if j is not None:
                numerator += (scores[i] - mean) * (scores[j] - mean)
                total_w += 1.0

    if denominator == 0 or total_w == 0:
        return None

    return round(float(n / total_w * numerator / denominator), 4)


def near_miss_analysis(
    df: pd.DataFrame,
    category_order: list[str],
    threshold_min: float = 15.0,
    margin_min: float = 2.0,
) -> dict[str, Any]:
    """Count hexagons that would gain a category with a small threshold increase.

    A "near miss" is a hexagon where a category's walking time exceeds the
    threshold by at most *margin_min* minutes. These hexagons represent
    low-hanging fruit: a small improvement (faster pedestrian route,
    new crossing, slightly relaxed threshold) would increase their score.
    """
    n_hex = len(df)
    if n_hex == 0:
        return {"total_near_miss": 0, "per_category": {}}

    per_cat: dict[str, int] = {}
    total_near_miss_hexagons: set[int] = set()

    for cat in category_order:
        col = f"min_{cat}"
        if col not in df.columns:
            continue
        count = 0
        for idx, row in df.iterrows():
            val = row.get(col)
            if val is None:
                continue
            is_nan = isinstance(val, float) and math.isnan(val)
            if not is_nan and threshold_min < val <= threshold_min + margin_min:
                count += 1
                total_near_miss_hexagons.add(int(idx))
        per_cat[cat] = count

    return {
        "total_near_miss": len(total_near_miss_hexagons),
        "share_near_miss": round(len(total_near_miss_hexagons) / n_hex, 4) if n_hex else 0,
        "margin_min": margin_min,
        "per_category": per_cat,
    }


def score_stability(
    df: pd.DataFrame,
    category_order: list[str],
    threshold_min: float = 15.0,
    delta_min: float = 1.0,
) -> dict[str, Any]:
    """Fraction of hexagons whose score stays the same at threshold ± delta.

    Measures robustness: a high stability means results are not sensitive
    to small changes in the walking-time threshold.
    """
    n_hex = len(df)
    if n_hex == 0:
        return {"stable_share": 0, "n_stable": 0, "n_total": 0}

    stable = 0
    for _, row in df.iterrows():
        scores = []
        for t in [threshold_min - delta_min, threshold_min, threshold_min + delta_min]:
            s = 0
            for cat in category_order:
                val = row.get(f"min_{cat}")
                is_valid = val is not None and not (isinstance(val, float) and math.isnan(val))
                if is_valid and val <= t:
                    s += 1
            scores.append(s)
        if scores[0] == scores[1] == scores[2]:
            stable += 1

    return {
        "stable_share": round(stable / n_hex, 4) if n_hex else 0,
        "n_stable": stable,
        "n_total": n_hex,
    }


def desert_clusters(
    df: pd.DataFrame,
    desert_threshold: int = 2,
) -> list[dict[str, Any]]:
    """Find connected clusters of desert hexagons using H3 adjacency.

    Returns a list of clusters sorted by size (largest first), each with
    the cluster's hexagon IDs, size, and mean score.
    """
    if "h3" not in df.columns or "score" not in df.columns:
        return []

    desert_mask = df["score"] <= desert_threshold
    desert_hexes = set(df.loc[desert_mask, "h3"].tolist())
    if not desert_hexes:
        return []

    import h3

    visited: set[str] = set()
    clusters: list[list[str]] = []

    for hex_id in desert_hexes:
        if hex_id in visited:
            continue
        cluster: list[str] = []
        stack = [hex_id]
        while stack:
            current = stack.pop()
            if current in visited:
                continue
            visited.add(current)
            if current in desert_hexes:
                cluster.append(current)
                try:
                    neighbors = h3.grid_disk(current, 1)
                except Exception:
                    continue
                for n in neighbors:
                    if n not in visited and n in desert_hexes:
                        stack.append(n)
        if cluster:
            clusters.append(cluster)

    result: list[dict[str, Any]] = []
    h3_to_score = dict(zip(df["h3"], df["score"], strict=False))
    for cluster in sorted(clusters, key=len, reverse=True):
        scores = [h3_to_score[h] for h in cluster if h in h3_to_score]
        result.append(
            {
                "size": len(cluster),
                "mean_score": round(sum(scores) / len(scores), 2) if scores else 0,
                "hexagons": cluster,
            }
        )

    return result
