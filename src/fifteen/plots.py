"""Visualization: score histograms, category access, sensitivity table.

Writes PNG plots to results/plots/. Uses matplotlib only (no interactive display).
"""

from __future__ import annotations

import json
import logging
import warnings
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from fifteen.logs import kv, setup

logger = logging.getLogger("fifteen")

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
RESULTS_DIR = PROJECT_ROOT / "results"
PLOTS_DIR = RESULTS_DIR / "plots"


def plot_score_histogram(out: Path) -> None:
    """Score distribution histogram per city."""
    fig, axes = plt.subplots(1, 3, figsize=(14, 4), sharey=True)
    cities = ["gent", "eindhoven", "leuven"]
    names = ["Ghent", "Eindhoven", "Leuven"]

    for ax, city_key, name in zip(axes, cities, names, strict=False):
        geojson_path = RESULTS_DIR / f"{city_key}_hex.geojson"
        if not geojson_path.exists():
            ax.set_title(f"{name} (no data)")
            continue

        with open(geojson_path) as f:
            data = json.load(f)
        scores = [feat["properties"]["score"] for feat in data["features"]]

        ax.hist(scores, bins=range(9), align="left", color="#0d6efd", edgecolor="white")
        ax.set_title(name)
        ax.set_xlabel("Score (0–7)")
        ax.set_xticks(range(8))

    axes[0].set_ylabel("Number of hexagons")
    fig.suptitle("Score distribution", fontsize=13)
    fig.tight_layout()
    fig.savefig(out, dpi=150, bbox_inches="tight")
    plt.close(fig)
    logger.info(kv(action="plot_saved", path=str(out)))


def plot_category_access(category_csv: Path, out: Path) -> None:
    """Per-category reachable share as grouped bars."""
    if not category_csv.exists():
        return

    df = pd.read_csv(category_csv)
    categories = list(df["category"].unique())
    cities = list(df["city_key"].unique())

    fig, ax = plt.subplots(figsize=(12, 5))
    n_cities = len(cities)
    width = 0.8 / max(n_cities, 1)
    x = list(range(len(categories)))

    for i, city_key in enumerate(cities):
        city_data = df[df["city_key"] == city_key]
        shares: list[float] = []
        for c in categories:
            match = city_data[city_data["category"] == c]
            shares.append(float(match["share_reachable"].iloc[0]) if len(match) > 0 else 0.0)
        offset = (i - (n_cities - 1) / 2) * width
        bars = ax.bar([xi + offset for xi in x], shares, width, label=city_key.title())
        for bar, val in zip(bars, shares, strict=False):
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                bar.get_height() + 0.01,
                f"{val:.0%}",
                ha="center",
                va="bottom",
                fontsize=8,
            )

    ax.set_ylabel("Share reachable")
    ax.set_xticks(x)
    ax.set_xticklabels([c.replace("_", " ") for c in categories], rotation=30, ha="right")
    ax.set_ylim(0, 1.15)
    ax.legend()
    ax.set_title("Per-category reachable share (within 15 min)")
    fig.tight_layout()
    fig.savefig(out, dpi=150, bbox_inches="tight")
    plt.close(fig)
    logger.info(kv(action="plot_saved", path=str(out)))


def plot_sensitivity_table(sensitivity_csv: Path, out: Path) -> None:
    """Sensitivity heat table as a figure."""
    if not sensitivity_csv.exists():
        return

    df = pd.read_csv(sensitivity_csv)

    fig, axes = plt.subplots(1, 3, figsize=(18, 4))
    cities = list(df["city_key"].unique())
    names: dict[str, str] = {"gent": "Ghent", "eindhoven": "Eindhoven", "leuven": "Leuven"}

    im: Any = None
    for ax, city_key in zip(axes, cities, strict=False):
        city_df = df[df["city_key"] == city_key]
        pivot = city_df.pivot_table(
            index="speed_kmh", columns="threshold_min", values="mean_score"
        )
        im = ax.imshow(pivot.values, cmap="RdYlGn", vmin=0, vmax=7, aspect="auto")
        ax.set_xticks(range(len(pivot.columns)))
        ax.set_xticklabels([f"{int(c)} min" for c in pivot.columns])
        ax.set_yticks(range(len(pivot.index)))
        ax.set_yticklabels([f"{v} km/h" for v in pivot.index])
        ax.set_xlabel("Threshold")
        ax.set_ylabel("Speed")
        ax.set_title(names.get(city_key, city_key))

        for i in range(len(pivot.index)):
            for j in range(len(pivot.columns)):
                ax.text(j, i, f"{pivot.values[i, j]:.1f}", ha="center", va="center", fontsize=9)

    fig.suptitle("Sensitivity: mean score by speed × threshold", fontsize=13)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)
        fig.tight_layout(rect=(0, 0, 0.92, 0.95))
    if im is not None:
        cbar_ax = fig.add_axes((0.93, 0.15, 0.015, 0.65))
        fig.colorbar(im, cax=cbar_ax, label="Mean score")
    fig.savefig(out, dpi=150, bbox_inches="tight")
    plt.close(fig)
    logger.info(kv(action="plot_saved", path=str(out)))


def plot_city_comparison(summary_csv: Path, out: Path) -> None:
    """Side-by-side city comparison on key metrics."""
    if not summary_csv.exists():
        return

    df = pd.read_csv(summary_csv).sort_values("city_key")
    cities = list(df["city"])
    colours = ["#0d6efd", "#fd7e14", "#198754"]

    metrics: list[tuple[str, str, float]] = [
        ("mean_score", "Mean score (0–7)", 7.0),
        ("share_max_score", "Share full score", 1.0),
    ]
    if "gini_score" in df.columns:
        metrics.append(("gini_score", "Gini (lower = more equal)", 0.5))
    if "walkability_index" in df.columns:
        metrics.append(("walkability_index", "Walkability index", 100.0))

    fig, axes = plt.subplots(1, len(metrics), figsize=(4 * len(metrics), 3.5))
    if len(metrics) == 1:
        axes = [axes]

    for ax, (col, label, max_val) in zip(axes, metrics, strict=False):
        vals = list(df[col])
        bars = ax.barh(cities, vals, color=colours[: len(cities)])
        ax.set_xlim(0, max_val * 1.15)
        ax.set_title(label, fontsize=10)
        for bar, val in zip(bars, vals, strict=False):
            if col == "mean_score":
                fmt = f"{val:.2f}"
            elif col == "share_max_score":
                fmt = f"{val:.1%}"
            elif col == "walkability_index":
                fmt = f"{val:.1f}"
            else:
                fmt = f"{val:.3f}"
            ax.text(
                bar.get_width() + max_val * 0.02,
                bar.get_y() + bar.get_height() / 2,
                fmt,
                va="center",
                fontsize=9,
            )

    fig.suptitle("City comparison", fontsize=13)
    fig.tight_layout()
    fig.savefig(out, dpi=150, bbox_inches="tight")
    plt.close(fig)
    logger.info(kv(action="plot_saved", path=str(out)))


def plot_gap_heatmap(out: Path) -> None:
    """Heatmap: number of hexagons missing each category, per city."""
    cities = ["gent", "eindhoven", "leuven"]
    names = {"gent": "Ghent", "eindhoven": "Eindhoven", "leuven": "Leuven"}
    categories = [
        "groceries",
        "healthcare",
        "education",
        "green_space",
        "public_transport",
        "culture",
        "sport",
    ]
    cat_labels = [c.replace("_", " ").title() for c in categories]
    threshold = 15.0

    data: list[list[int]] = []
    valid_cities: list[str] = []
    for city_key in cities:
        geojson_path = RESULTS_DIR / f"{city_key}_hex.geojson"
        if not geojson_path.exists():
            continue
        with open(geojson_path) as f:
            gj = json.load(f)

        gaps = []
        for cat in categories:
            col = f"min_{cat}"
            count = sum(
                1
                for feat in gj["features"]
                if feat["properties"]["score"] < 7
                and (feat["properties"].get(col) is None or feat["properties"][col] > threshold)
            )
            gaps.append(count)
        data.append(gaps)
        valid_cities.append(names.get(city_key, city_key))

    if not data:
        return

    import numpy as np

    arr = np.array(data)
    fig, ax = plt.subplots(figsize=(10, 3.5))
    im = ax.imshow(arr, cmap="YlOrRd", aspect="auto")
    ax.set_xticks(range(len(cat_labels)))
    ax.set_xticklabels(cat_labels, rotation=30, ha="right")
    ax.set_yticks(range(len(valid_cities)))
    ax.set_yticklabels(valid_cities)

    for i in range(len(valid_cities)):
        for j in range(len(cat_labels)):
            ax.text(
                j,
                i,
                str(arr[i, j]),
                ha="center",
                va="center",
                fontsize=9,
                color="white" if arr[i, j] > arr.max() * 0.6 else "black",
            )

    fig.colorbar(im, ax=ax, label="Hexagons missing category")
    ax.set_title("Gap analysis: missing categories per city")
    fig.tight_layout()
    fig.savefig(out, dpi=150, bbox_inches="tight")
    plt.close(fig)
    logger.info(kv(action="plot_saved", path=str(out)))


def plot_walking_times_boxplot(out: Path) -> None:
    """Boxplot of walking times per category for each city."""
    cities = ["gent", "eindhoven", "leuven"]
    names = {"gent": "Ghent", "eindhoven": "Eindhoven", "leuven": "Leuven"}
    categories = [
        "groceries",
        "healthcare",
        "education",
        "green_space",
        "public_transport",
        "culture",
        "sport",
    ]
    cat_labels = [c.replace("_", " ").title() for c in categories]

    fig, axes = plt.subplots(1, 3, figsize=(16, 5), sharey=True)

    for ax, city_key in zip(axes, cities, strict=False):
        geojson_path = RESULTS_DIR / f"{city_key}_hex.geojson"
        if not geojson_path.exists():
            ax.set_title(f"{names.get(city_key, city_key)} (no data)")
            continue

        with open(geojson_path) as f:
            data = json.load(f)

        box_data: list[list[float]] = []
        for cat in categories:
            col = f"min_{cat}"
            vals = [
                feat["properties"][col]
                for feat in data["features"]
                if feat["properties"].get(col) is not None
            ]
            box_data.append(vals)

        bp = ax.boxplot(
            box_data,
            orientation="vertical",
            patch_artist=True,
            showfliers=False,
            widths=0.6,
        )
        for patch in bp["boxes"]:
            patch.set_facecolor("#0d6efd")
            patch.set_alpha(0.5)

        ax.axhline(y=15, color="red", linestyle="--", linewidth=0.8, alpha=0.7)
        ax.set_xticklabels(cat_labels, rotation=45, ha="right", fontsize=8)
        ax.set_title(names.get(city_key, city_key))

    axes[0].set_ylabel("Walking time (minutes)")
    fig.suptitle("Walking time distribution per category", fontsize=13)
    fig.tight_layout()
    fig.savefig(out, dpi=150, bbox_inches="tight")
    plt.close(fig)
    logger.info(kv(action="plot_saved", path=str(out)))


def plot_category_radar(category_csv: Path, out: Path) -> None:
    """Radar chart: per-category reachable share for each city."""
    if not category_csv.exists():
        return

    import numpy as np

    df = pd.read_csv(category_csv)
    categories = list(df["category"].unique())
    cities = list(df["city_key"].unique())
    names = {"gent": "Ghent", "eindhoven": "Eindhoven", "leuven": "Leuven"}
    colours = {"gent": "#0d6efd", "eindhoven": "#fd7e14", "leuven": "#198754"}

    n = len(categories)
    if n == 0:
        return
    angles = np.linspace(0, 2 * np.pi, n, endpoint=False).tolist()
    angles.append(angles[0])

    fig, ax = plt.subplots(figsize=(7, 7), subplot_kw={"projection": "polar"})

    for city_key in cities:
        city_data = df[df["city_key"] == city_key]
        values: list[float] = []
        for cat in categories:
            match = city_data[city_data["category"] == cat]
            values.append(float(match["share_reachable"].iloc[0]) if len(match) > 0 else 0.0)
        values.append(values[0])
        ax.plot(
            angles,
            values,
            "o-",
            linewidth=2,
            markersize=4,
            label=names.get(city_key, city_key),
            color=colours.get(city_key, "#333"),
        )
        ax.fill(angles, values, alpha=0.1, color=colours.get(city_key, "#333"))

    ax.set_xticks(angles[:-1])
    ax.set_xticklabels([c.replace("_", " ").title() for c in categories], fontsize=9)
    ax.set_ylim(0, 1.05)
    ax.set_yticks([0.25, 0.50, 0.75, 1.00])
    ax.set_yticklabels(["25%", "50%", "75%", "100%"], fontsize=8)
    ax.set_title("Category access profile", y=1.08, fontsize=13)
    ax.legend(loc="upper right", bbox_to_anchor=(1.3, 1.1))
    fig.tight_layout()
    fig.savefig(out, dpi=150, bbox_inches="tight")
    plt.close(fig)
    logger.info(kv(action="plot_saved", path=str(out)))


def plot_density_correlation(out: Path) -> None:
    """Scatter: node density (nodes per hex) vs score, all cities."""
    cities = ["gent", "eindhoven", "leuven"]
    names = {"gent": "Ghent", "eindhoven": "Eindhoven", "leuven": "Leuven"}
    colours = {"gent": "#0d6efd", "eindhoven": "#fd7e14", "leuven": "#198754"}

    fig, ax = plt.subplots(figsize=(8, 5))
    all_density: list[float] = []
    all_scores: list[float] = []

    for city_key in cities:
        geojson_path = RESULTS_DIR / f"{city_key}_hex.geojson"
        if not geojson_path.exists():
            continue

        with open(geojson_path) as f:
            data = json.load(f)

        density = [feat["properties"]["n_nodes"] for feat in data["features"]]
        scores = [feat["properties"]["score"] for feat in data["features"]]
        all_density.extend(density)
        all_scores.extend(scores)

        ax.scatter(
            density,
            scores,
            alpha=0.3,
            s=10,
            color=colours.get(city_key, "#333"),
            label=names.get(city_key, city_key),
        )

    if all_density:
        import numpy as np

        d = np.array(all_density, dtype=float)
        s = np.array(all_scores, dtype=float)
        r = float(np.corrcoef(d, s)[0, 1])
        z = np.polyfit(d, s, 1)
        p = np.poly1d(z)
        x_line = np.linspace(d.min(), d.max(), 100)
        ax.plot(x_line, p(x_line), "r--", linewidth=1, alpha=0.7)
        ax.text(
            0.95,
            0.05,
            f"r = {r:.2f}",
            transform=ax.transAxes,
            ha="right",
            va="bottom",
            fontsize=11,
            bbox={"facecolor": "white", "alpha": 0.8, "edgecolor": "gray"},
        )

    ax.set_xlabel("Network nodes per hexagon")
    ax.set_ylabel("Score (0–7)")
    ax.set_title("Density–access correlation")
    if all_density:
        ax.legend()
    fig.tight_layout()
    fig.savefig(out, dpi=150, bbox_inches="tight")
    plt.close(fig)
    logger.info(kv(action="plot_saved", path=str(out)))


def plot_access_profile(out: Path) -> None:
    """Line chart: share of hexagons with full access at each threshold (5–30 min)."""
    from fifteen.analysis import access_profile, load_hex_df
    from fifteen.config import load_config

    config = load_config()
    cities = sorted(config.cities.keys())
    names = {"gent": "Ghent", "eindhoven": "Eindhoven", "leuven": "Leuven"}
    colours = {"gent": "#0d6efd", "eindhoven": "#fd7e14", "leuven": "#198754"}

    fig, ax = plt.subplots(figsize=(8, 5))
    has_data = False

    for city_key in cities:
        try:
            df = load_hex_df(city_key)
        except FileNotFoundError:
            continue
        profile = access_profile(df, config.category_order)
        if not profile:
            continue
        has_data = True
        thresholds = [r["threshold_min"] for r in profile]
        shares = [r["share_full"] * 100 for r in profile]
        ax.plot(
            thresholds,
            shares,
            marker="o",
            color=colours.get(city_key, "#333"),
            label=names.get(city_key, city_key),
            linewidth=2,
        )

    ax.set_xlabel("Threshold (minutes)")
    ax.set_ylabel("Hexagons with full access (%)")
    ax.set_title("Access profile: full-score share by threshold")
    if has_data:
        ax.legend()
    ax.set_xlim(5, 30)
    ax.set_ylim(0, 100)
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(out, dpi=150, bbox_inches="tight")
    plt.close(fig)
    logger.info(kv(action="plot_saved", path=str(out)))


def plot_equity_curve(out: Path) -> None:
    """Lorenz-style curve: cumulative share of hexagons vs cumulative share of score.

    A perfectly equal city follows the diagonal; the area between the curve
    and the diagonal is the Gini coefficient.
    """
    import numpy as np

    cities = ["gent", "eindhoven", "leuven"]
    names = {"gent": "Ghent", "eindhoven": "Eindhoven", "leuven": "Leuven"}
    colours = {"gent": "#0d6efd", "eindhoven": "#fd7e14", "leuven": "#198754"}

    fig, ax = plt.subplots(figsize=(6, 6))
    ax.plot([0, 1], [0, 1], "k--", linewidth=0.8, alpha=0.5, label="Perfect equality")
    has_data = False

    for city_key in cities:
        geojson_path = RESULTS_DIR / f"{city_key}_hex.geojson"
        if not geojson_path.exists():
            continue

        with open(geojson_path) as f:
            data = json.load(f)
        scores = sorted(feat["properties"]["score"] for feat in data["features"])
        if not scores:
            continue
        has_data = True
        n = len(scores)
        cum_pop = np.arange(1, n + 1) / n
        cum_score = np.cumsum(scores) / sum(scores) if sum(scores) > 0 else cum_pop
        ax.plot(
            cum_pop,
            cum_score,
            color=colours.get(city_key, "#333"),
            label=names.get(city_key, city_key),
            linewidth=2,
        )

    ax.set_xlabel("Cumulative share of hexagons")
    ax.set_ylabel("Cumulative share of total score")
    ax.set_title("Equity curve (Lorenz)")
    if has_data:
        ax.legend(loc="upper left")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.set_aspect("equal")
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(out, dpi=150, bbox_inches="tight")
    plt.close(fig)
    logger.info(kv(action="plot_saved", path=str(out)))


def plot_desert_clusters(out: Path) -> None:
    """Bar chart: desert cluster size distribution per city."""
    from fifteen.analysis import desert_clusters, load_hex_df

    cities = ["gent", "eindhoven", "leuven"]
    names = {"gent": "Ghent", "eindhoven": "Eindhoven", "leuven": "Leuven"}
    colours = {"gent": "#0d6efd", "eindhoven": "#fd7e14", "leuven": "#198754"}

    fig, axes = plt.subplots(1, 3, figsize=(12, 4), sharey=True)
    has_data = False

    for ax, city_key in zip(axes, cities, strict=False):
        try:
            df = load_hex_df(city_key)
        except FileNotFoundError:
            ax.set_visible(False)
            continue
        clusters = desert_clusters(df)
        if not clusters:
            ax.text(0.5, 0.5, "No desert", ha="center", va="center", transform=ax.transAxes)
            ax.set_title(names.get(city_key, city_key))
            continue
        has_data = True
        sizes = sorted([c["size"] for c in clusters], reverse=True)
        ax.bar(
            range(len(sizes)),
            sizes,
            color=colours.get(city_key, "#333"),
            alpha=0.8,
        )
        ax.set_title(f"{names.get(city_key, city_key)} ({len(clusters)} clusters)")
        ax.set_xlabel("Cluster rank")
        if ax == axes[0]:
            ax.set_ylabel("Hexagons in cluster")

    if not has_data:
        plt.close(fig)
        return
    fig.suptitle("Desert cluster sizes (score ≤ 2)", fontsize=13, y=1.02)
    fig.tight_layout()
    fig.savefig(out, dpi=150, bbox_inches="tight")
    plt.close(fig)
    logger.info(kv(action="plot_saved", path=str(out)))


def generate_all_plots() -> int:
    """Generate all plots."""
    setup()
    PLOTS_DIR.mkdir(parents=True, exist_ok=True)

    plot_score_histogram(PLOTS_DIR / "score_histogram.png")
    plot_category_access(
        RESULTS_DIR / "category_access.csv",
        PLOTS_DIR / "category_access.png",
    )
    plot_sensitivity_table(
        RESULTS_DIR / "sensitivity.csv",
        PLOTS_DIR / "sensitivity.png",
    )
    plot_city_comparison(
        RESULTS_DIR / "summary.csv",
        PLOTS_DIR / "city_comparison.png",
    )
    plot_gap_heatmap(PLOTS_DIR / "gap_heatmap.png")
    plot_walking_times_boxplot(PLOTS_DIR / "walking_times.png")
    plot_density_correlation(PLOTS_DIR / "density_correlation.png")
    plot_category_radar(
        RESULTS_DIR / "category_access.csv",
        PLOTS_DIR / "category_radar.png",
    )
    plot_access_profile(PLOTS_DIR / "access_profile.png")
    plot_equity_curve(PLOTS_DIR / "equity_curve.png")
    plot_desert_clusters(PLOTS_DIR / "desert_clusters.png")
    logger.info("All plots generated")
    return 0
