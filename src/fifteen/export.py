"""Export result files and site data.

Copies and transforms result files into the format needed by the map site.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

from fifteen.config import load_config
from fifteen.logs import kv, setup

logger = logging.getLogger("fifteen")

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
RESULTS_DIR = PROJECT_ROOT / "results"
SITE_DATA_DIR = PROJECT_ROOT / "site" / "data"


def cmd_export_site() -> int:
    """Export results to site/data/."""
    setup()
    config = load_config()
    SITE_DATA_DIR.mkdir(parents=True, exist_ok=True)

    # Copy hex GeoJSON files
    for city_key in sorted(config.cities.keys()):
        src = RESULTS_DIR / f"{city_key}_hex.geojson"
        dst = SITE_DATA_DIR / f"{city_key}_hex.geojson"
        if src.exists():
            dst.write_text(src.read_text())
            logger.info(kv(action="export_geojson", city=city_key))
        else:
            logger.warning(kv(action="missing_geojson", city=city_key))

    # Build summary.json for the side panel
    summary_path = RESULTS_DIR / "summary.csv"
    category_path = RESULTS_DIR / "category_access.csv"

    summary_data: dict[str, Any] = {"cities": {}}

    if summary_path.exists():
        import pandas as pd

        df = pd.read_csv(summary_path)
        for _, row in df.iterrows():
            city_key = row["city_key"]
            city_entry: dict[str, Any] = {
                "name": row["city"],
                "n_hex": int(row["n_hex"]),
                "mean_score": float(row["mean_score"]),
                "share_max_score": float(row["share_max_score"]),
            }
            gini_val = row.get("gini_score")
            if gini_val is not None and not (isinstance(gini_val, float) and gini_val != gini_val):
                city_entry["gini_score"] = float(gini_val)
            summary_data["cities"][city_key] = city_entry
            if "weighted_mean_score" in row and not (
                isinstance(row.get("weighted_mean_score"), float)
                and (row["weighted_mean_score"] != row["weighted_mean_score"])
            ):
                summary_data["cities"][city_key]["weighted_mean_score"] = float(
                    row["weighted_mean_score"]
                )
            extra_float_cols = (
                "median_score",
                "share_desert",
                "p10_score",
                "p25_score",
                "p75_score",
                "p90_score",
                "inner_mean_score",
                "outer_mean_score",
                "walkability_index",
                "morans_i",
            )
            for col in extra_float_cols:
                val = row.get(col)
                if val is not None and not (isinstance(val, float) and val != val):
                    summary_data["cities"][city_key][col] = float(val)
            pop_cols = (
                "pop_weighted_mean_score",
                "pop_weighted_share_max_score",
                "total_population",
            )
            for col in pop_cols:
                val = row.get(col)
                if val is not None and not (isinstance(val, float) and val != val):
                    summary_data["cities"][city_key][col] = float(val)

    if category_path.exists():
        import pandas as pd

        cat_df = pd.read_csv(category_path)
        for city_key in summary_data["cities"]:
            city_cats = cat_df[cat_df["city_key"] == city_key]
            cats: dict[str, Any] = {}
            for _, row in city_cats.iterrows():
                cats[row["category"]] = {
                    "share_reachable": float(row["share_reachable"]),
                }
                median = row.get("median_min")
                is_nan = isinstance(median, float) and median != median
                if not is_nan and median is not None:
                    cats[row["category"]]["median_min"] = float(median)
            summary_data["cities"][city_key]["categories"] = cats

    # Add access profile, near-miss, and desert cluster data
    from fifteen.analysis import (
        access_profile,
        desert_clusters,
        load_hex_df,
        near_miss_analysis,
        score_stability,
    )

    for city_key in list(summary_data["cities"].keys()):
        try:
            hex_df = load_hex_df(city_key)
            profile = access_profile(hex_df, config.category_order)
            summary_data["cities"][city_key]["access_profile"] = profile
            nm = near_miss_analysis(hex_df, config.category_order)
            summary_data["cities"][city_key]["near_miss_count"] = nm["total_near_miss"]
            summary_data["cities"][city_key]["near_miss_share"] = nm["share_near_miss"]
            summary_data["cities"][city_key]["near_miss_categories"] = nm.get("per_category", {})
            dc = desert_clusters(hex_df)
            summary_data["cities"][city_key]["desert_cluster_count"] = len(dc)
            summary_data["cities"][city_key]["desert_largest_cluster"] = dc[0]["size"] if dc else 0
            ss = score_stability(hex_df, config.category_order)
            summary_data["cities"][city_key]["score_stability"] = ss["stable_share"]
        except FileNotFoundError:
            pass

    # Add snapshot info
    snapshot_path = RESULTS_DIR / "snapshot.json"
    if snapshot_path.exists():
        summary_data["snapshot"] = json.loads(snapshot_path.read_text())

    summary_data["attribution"] = "Data: OpenStreetMap contributors (ODbL 1.0)"

    out_path = SITE_DATA_DIR / "summary.json"
    out_path.write_text(json.dumps(summary_data, indent=2, sort_keys=True) + "\n")
    logger.info(kv(action="summary_json_written"))

    return 0
