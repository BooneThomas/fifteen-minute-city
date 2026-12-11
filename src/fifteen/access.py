"""Accessibility: multi-source shortest-path distances.

Pure functions that compute, for every node in a graph, the shortest distance
(in metres) to the nearest node in a set of source nodes. Uses networkx
multi-source Dijkstra. The cutoff limits computation to reachable nodes only.

Distances are always in metres. Walking speed and time threshold are applied
later (ADR-006), so the sensitivity analysis costs no extra routing.
"""

from __future__ import annotations

import logging
import math
from typing import Any

import networkx as nx

from fifteen.logs import kv

logger = logging.getLogger("fifteen")


def nearest_distance_m(
    graph: Any,
    source_nodes: set[int],
    cutoff_m: float | None = None,
) -> dict[int, float]:
    """Metres from every node to its nearest source node.

    Uses one multi-source Dijkstra run. Nodes beyond the cutoff get inf.
    A category with zero sources gives inf for every node, with a warning.
    """
    all_nodes = set(graph.nodes())

    if not source_nodes:
        logger.warning("nearest_distance_m called with zero source nodes; all distances are inf")
        return {n: math.inf for n in all_nodes}

    # Ensure sources are in the graph
    valid_sources = source_nodes & all_nodes
    if not valid_sources:
        logger.warning("No source nodes found in the graph; all distances are inf")
        return {n: math.inf for n in all_nodes}

    # Multi-source Dijkstra: returns {node: distance} for reachable nodes
    distances = nx.multi_source_dijkstra_path_length(
        graph, valid_sources, weight="length", cutoff=cutoff_m
    )

    # Fill unreachable nodes with inf
    result: dict[int, float] = {}
    for n in all_nodes:
        d = distances.get(n, math.inf)
        result[n] = float(d)

    reachable = sum(1 for d in result.values() if d < math.inf)
    logger.info(
        kv(
            action="dijkstra_done",
            sources=len(valid_sources),
            reachable=reachable,
            unreachable=len(result) - reachable,
            cutoff_m=cutoff_m,
        )
    )

    return result


def metres_to_minutes(distance_m: float, speed_kmh: float) -> float:
    """Convert a distance in metres to minutes at a given walking speed.

    speed_kmh: kilometres per hour (e.g. 4.8)
    Returns minutes. inf stays inf.
    """
    if math.isinf(distance_m):
        return math.inf
    speed_m_per_min = speed_kmh * 1000 / 60
    return distance_m / speed_m_per_min
