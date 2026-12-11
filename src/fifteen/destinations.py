"""Destination extraction: tag matching, polygon handling, deduplication, snapping.

Snap destinations to their nearest network node. Record snap distances so
large snaps (> 200 m) can be flagged as potential data quality issues.
"""

from __future__ import annotations

import logging
from typing import Any

import geopandas as gpd
import numpy as np
from scipy.spatial import cKDTree

from fifteen.config import CityConfig, GeometryConfig
from fifteen.logs import kv

logger = logging.getLogger("fifteen")


def snap_to_network(
    destinations: gpd.GeoDataFrame,
    graph: Any,
    city: CityConfig,
    geom_config: GeometryConfig,
    category: str,
) -> tuple[gpd.GeoDataFrame, dict[str, Any]]:
    """Snap destination points to their nearest network node.

    Returns a GeoDataFrame with added columns 'nearest_node' and 'snap_distance_m',
    and a stats dict with snap distance distribution.
    """
    if len(destinations) == 0:
        return destinations.assign(nearest_node=[], snap_distance_m=[]), {
            "count": 0,
            "median_snap_m": 0.0,
            "p95_snap_m": 0.0,
            "above_flag_m": 0,
        }

    # Project destinations to the city's metric CRS
    dest_proj = destinations.to_crs(city.crs)

    # Get node coordinates from the graph
    nodes = graph.nodes(data=True)
    node_ids = list(nodes)
    node_coords = np.array([(data["x"], data["y"]) for _, data in nodes])

    # Build KD-tree for fast nearest-neighbour lookup
    tree = cKDTree(node_coords)

    # Find nearest node for each destination
    dest_coords = np.array([(g.x, g.y) for g in dest_proj.geometry])
    distances, indices = tree.query(dest_coords)

    nearest_nodes = [node_ids[i][0] for i in indices]  # node_ids are (osmid, data) tuples
    snap_distances = distances.astype(float)

    result = destinations.copy()
    result["nearest_node"] = nearest_nodes
    result["snap_distance_m"] = snap_distances

    # Stats
    above_flag = int(np.sum(snap_distances > geom_config.snap_flag_m))
    stats: dict[str, Any] = {
        "count": len(result),
        "median_snap_m": round(float(np.median(snap_distances)), 1),
        "p95_snap_m": round(float(np.percentile(snap_distances, 95)), 1),
        "above_flag_m": above_flag,
    }

    if above_flag > 0:
        logger.warning(
            kv(
                action="snap_flag",
                city=city.key,
                category=category,
                above_200m=above_flag,
            )
        )

    logger.info(
        kv(
            action="snap_done",
            city=city.key,
            category=category,
            count=stats["count"],
            median_m=stats["median_snap_m"],
            p95_m=stats["p95_snap_m"],
        )
    )

    return result, stats


def get_source_nodes(snapped: gpd.GeoDataFrame) -> set[int]:
    """Extract the set of unique nearest network nodes for Dijkstra sources."""
    if len(snapped) == 0:
        return set()
    return set(snapped["nearest_node"].unique())
