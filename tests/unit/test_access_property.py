"""Hypothesis property tests for access.py: multi-source = min of single-source."""

from __future__ import annotations

import math

import networkx as nx
from hypothesis import given, settings
from hypothesis import strategies as st

from fifteen.access import nearest_distance_m


@st.composite
def random_graph_and_sources(draw: st.DrawFn) -> tuple[nx.Graph, set[int]]:
    """Generate a small random graph with positive edge weights and 1+ sources."""
    n_nodes = draw(st.integers(min_value=3, max_value=12))
    g = nx.Graph()
    for i in range(n_nodes):
        g.add_node(i)

    n_edges = draw(st.integers(min_value=n_nodes - 1, max_value=min(n_nodes * 2, 30)))
    for _ in range(n_edges):
        u = draw(st.integers(min_value=0, max_value=n_nodes - 1))
        v = draw(st.integers(min_value=0, max_value=n_nodes - 1))
        if u != v:
            length = draw(st.floats(min_value=1.0, max_value=1000.0, allow_nan=False))
            g.add_edge(u, v, length=length)

    node_list = list(g.nodes())
    n_sources = draw(st.integers(min_value=1, max_value=max(1, len(node_list) // 2)))
    sources: set[int] = set()
    for _ in range(n_sources):
        sources.add(draw(st.sampled_from(node_list)))

    return g, sources


@given(data=random_graph_and_sources())
@settings(max_examples=50, deadline=2000)
def test_multi_source_equals_min_single_source(
    data: tuple[nx.Graph, set[int]],
) -> None:
    """Multi-source distance for each node equals the minimum single-source distance."""
    graph, sources = data

    multi = nearest_distance_m(graph, sources, cutoff_m=None)

    for node in graph.nodes():
        best_single = math.inf
        for src in sources:
            try:
                d = nx.shortest_path_length(graph, src, node, weight="length")
                best_single = min(best_single, d)
            except nx.NetworkXNoPath:
                pass

        if math.isinf(best_single):
            assert math.isinf(multi[node]), f"Node {node}: expected inf, got {multi[node]}"
        else:
            assert abs(multi[node] - best_single) < 1e-9, (
                f"Node {node}: multi={multi[node]}, min_single={best_single}"
            )
