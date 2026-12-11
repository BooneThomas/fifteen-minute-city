"""Network preparation: projection, connected components, edge lengths.

Implements §5.1 of the plan: project to UTM, keep largest connected component,
ensure edge lengths in metres. The graph is treated as undirected for walking.
"""

from __future__ import annotations

import logging
from typing import Any

import networkx as nx
import osmnx as ox

from fifteen.config import CityConfig
from fifteen.logs import kv

logger = logging.getLogger("fifteen")


def prepare_network(graph: Any, city: CityConfig) -> tuple[Any, dict[str, int]]:
    """Prepare a walking network: project, keep largest component, record stats.

    Returns the prepared graph and a stats dict with node/edge counts.
    """
    # Store WGS84 coordinates as lat/lon before projecting (H3 needs them)
    for _node_id, data in graph.nodes(data=True):
        if "lat" not in data:
            data["lat"] = data["y"]
        if "lon" not in data:
            data["lon"] = data["x"]

    # Project to the city's metric CRS
    graph_proj = ox.project_graph(graph, to_crs=city.crs)

    # Keep the largest weakly connected component
    n_before = graph_proj.number_of_nodes()
    components = list(nx.weakly_connected_components(graph_proj))
    largest = max(components, key=len)
    dropped = n_before - len(largest)
    graph_proj = graph_proj.subgraph(largest).copy()

    # Ensure all edges have a length attribute
    for _, _, data in graph_proj.edges(data=True):
        if "length" not in data:
            data["length"] = 0.0

    # For walking, treat the graph as undirected
    graph_undirected = ox.convert.to_undirected(graph_proj)

    stats = {
        "nodes_total": n_before,
        "nodes_largest_component": len(largest),
        "nodes_dropped": dropped,
        "components_count": len(components),
        "edges": graph_undirected.number_of_edges(),
    }

    total_length_m = sum(
        float(d.get("length", 0)) for _, _, d in graph_undirected.edges(data=True)
    )
    stats["total_length_km"] = round(total_length_m / 1000, 1)

    logger.info(kv(action="network_prepared", city=city.key, **stats))
    return graph_undirected, stats
