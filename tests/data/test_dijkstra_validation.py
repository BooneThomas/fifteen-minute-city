"""Brute-force validation: multi-source Dijkstra == min(single-source)."""

from __future__ import annotations

from pathlib import Path

import pytest

DATA_DIR = Path(__file__).resolve().parent.parent.parent / "data"

pytestmark = pytest.mark.data

_network_exists = (DATA_DIR / "gent_network.graphml").exists()
_dests_exist = (DATA_DIR / "gent_dest_groceries.gpkg").exists()


@pytest.mark.skipif(
    not (_network_exists and _dests_exist),
    reason="Gent network or grocery data not downloaded",
)
class TestDijkstraValidation:
    def test_multi_source_matches_single_source(self) -> None:
        """Multi-source Dijkstra gives the same result as min of single-source."""
        import random

        import geopandas as gpd
        import networkx as nx
        import numpy as np
        import osmnx as ox
        from scipy.spatial import cKDTree

        g = ox.load_graphml(DATA_DIR / "gent_network.graphml")
        g_undir = g.to_undirected()
        largest_cc = max(nx.connected_components(g_undir), key=len)
        g_sub = g_undir.subgraph(largest_cc).copy()

        dests = gpd.read_file(DATA_DIR / "gent_dest_groceries.gpkg")
        nodes = list(g_sub.nodes)
        node_coords = np.array(
            [(float(g_sub.nodes[n]["y"]), float(g_sub.nodes[n]["x"])) for n in nodes]
        )
        tree = cKDTree(node_coords)

        source_nodes: set[int] = set()
        for _, row in dests.iterrows():
            c = row.geometry.centroid
            _, idx = tree.query([c.y, c.x])
            source_nodes.add(nodes[idx])

        multi = nx.multi_source_dijkstra_path_length(
            g_sub, source_nodes, weight="length", cutoff=2000
        )

        random.seed(42)
        targets = random.sample(nodes, 5)
        for t in targets:
            multi_d = multi.get(t, float("inf"))
            best = min(
                (
                    nx.shortest_path_length(g_sub, s, t, weight="length")
                    if nx.has_path(g_sub, s, t)
                    else float("inf")
                )
                for s in source_nodes
            )
            if best > 2000:
                best = float("inf")
            assert abs(multi_d - best) < 0.01 or (
                multi_d == float("inf") and best == float("inf")
            ), f"Node {t}: multi={multi_d}, single_min={best}"
