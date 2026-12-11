"""H3 hexagon aggregation, scores, and weights.

Assigns each network node to an H3 cell, aggregates distances per hexagon,
computes scores, and applies boundary filtering and weighting.
"""

from __future__ import annotations

import logging
import math
from typing import Any

import h3
import numpy as np
import pandas as pd

from fifteen.access import metres_to_minutes
from fifteen.logs import kv

logger = logging.getLogger("fifteen")


def assign_h3(
    graph: Any,
    resolution: int,
) -> dict[int, str]:
    """Map each node to its H3 cell at the given resolution.

    Returns {node_id: h3_index}.
    Requires the graph to have 'y' (lat) and 'x' (lng) on projected nodes,
    so we convert back to WGS84 coordinates.
    """
    result: dict[int, str] = {}
    for node_id, data in graph.nodes(data=True):
        lat = data.get("lat") or data["y"]
        lng = data.get("lon") or data["x"]
        # h3.latlng_to_cell expects WGS84 lat, lng
        cell = h3.latlng_to_cell(float(lat), float(lng), resolution)
        result[node_id] = cell
    return result


def aggregate_distances(
    node_h3: dict[int, str],
    distances: dict[str, dict[int, float]],
    category_order: list[str],
) -> pd.DataFrame:
    """Aggregate per-node distances to per-hexagon medians.

    Returns a DataFrame with columns: h3, n_nodes, and median_m_<category> for each category.
    """
    rows: list[dict[str, Any]] = []

    # Group nodes by H3 cell
    cell_nodes: dict[str, list[int]] = {}
    for node_id, cell in node_h3.items():
        cell_nodes.setdefault(cell, []).append(node_id)

    for cell, nodes in sorted(cell_nodes.items()):
        row: dict[str, Any] = {"h3": cell, "n_nodes": len(nodes)}
        for cat_key in category_order:
            cat_dists = distances.get(cat_key, {})
            node_values = [cat_dists.get(n, math.inf) for n in nodes]
            # Separate finite and infinite values
            finite = [v for v in node_values if not math.isinf(v)]
            if finite:
                row[f"median_m_{cat_key}"] = float(np.median(finite))
            else:
                row[f"median_m_{cat_key}"] = math.inf
        rows.append(row)

    return pd.DataFrame(rows)


def compute_scores(
    hex_df: pd.DataFrame,
    category_order: list[str],
    speed_kmh: float,
    threshold_min: float,
) -> pd.DataFrame:
    """Add minute columns, reachable flags, and score to the hexagon DataFrame.

    For each category:
    - min_<category>: minutes at the given speed (None if inf)
    - reachable_<category>: True if minutes <= threshold
    Score is the number of reachable categories (0 to len(category_order)).
    """
    df = hex_df.copy()

    score_cols: list[str] = []
    for cat_key in category_order:
        m_col = f"median_m_{cat_key}"
        min_col = f"min_{cat_key}"
        reach_col = f"reachable_{cat_key}"

        df[min_col] = df[m_col].apply(
            lambda m, s=speed_kmh: metres_to_minutes(m, s) if not math.isinf(m) else None
        )
        df[reach_col] = df[min_col].apply(lambda v, t=threshold_min: v is not None and v <= t)
        score_cols.append(reach_col)

    df["score"] = df[score_cols].sum(axis=1).astype(int)
    return df


def filter_boundary(
    hex_df: pd.DataFrame,
    boundary_gdf: Any,
) -> tuple[pd.DataFrame, int]:
    """Keep only hexagons whose centre lies inside the city boundary.

    Returns the filtered DataFrame and the count of excluded hexagons.
    """
    import geopandas as gpd
    from shapely.geometry import Point

    # Get hex centres in WGS84
    centres = []
    for _, row in hex_df.iterrows():
        lat, lng = h3.cell_to_latlng(row["h3"])
        centres.append(Point(lng, lat))

    hex_gdf = gpd.GeoDataFrame(hex_df, geometry=centres, crs="EPSG:4326")

    # Ensure boundary is in WGS84
    boundary_wgs = boundary_gdf.to_crs("EPSG:4326")
    boundary_union = boundary_wgs.union_all()

    inside = hex_gdf.geometry.within(boundary_union)
    n_excluded = int((~inside).sum())

    result = hex_df.loc[inside].reset_index(drop=True)
    logger.info(kv(action="boundary_filter", kept=len(result), excluded=n_excluded))
    return result, n_excluded


def add_residential_weight(
    hex_df: pd.DataFrame,
    building_counts: dict[str, int] | None = None,
) -> pd.DataFrame:
    """Add area and residential proxy weights.

    - weight_area: 1.0 for every hexagon (equal weight).
    - weight_residential: based on building counts if available, else 1.0.
    """
    df = hex_df.copy()
    df["weight_area"] = 1.0

    if building_counts is not None and len(building_counts) > 0:
        df["weight_residential"] = df["h3"].map(building_counts).fillna(0).astype(float)
        total = df["weight_residential"].sum()
        if total > 0:
            df["weight_residential"] = df["weight_residential"] / total
        else:
            df["weight_residential"] = 1.0 / len(df)
    else:
        df["weight_residential"] = 1.0 / len(df) if len(df) > 0 else 0.0

    return df
