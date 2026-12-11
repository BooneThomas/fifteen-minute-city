"""Fixture tests for the accessibility module.

A hand-made graph with 8 nodes and known edge lengths. Every expected distance
is computed by hand so the correctness argument is independent of the library.

Graph layout (all edges are undirected, length in metres):
    1 ---80--- 2 ---160--- 3 ---240--- 4
    |                      |
   120                    200
    |                      |
    5 ---160--- 6          7 ---80--- 8

Hand-computed shortest distances from node 2 (a "grocery store"):
    1: 80 m (1→2 direct)
    2: 0 m (source)
    3: 160 m (2→3)
    4: 400 m (2→3→4)
    5: 200 m (2→1→5)
    6: 360 m (2→1→5→6)
    7: 360 m (2→3→7)
    8: 440 m (2→3→7→8)

Multi-source from {2, 7} ("two grocery stores"):
    1: 80 m (via 2)
    2: 0 m (source)
    3: 160 m (via 2)
    4: 400 m (via 2: 2→3→4) or (via 7: 7→3→4 = 440) → 400
    5: 200 m (via 2: 2→1→5)
    6: 360 m (via 2: 2→1→5→6)
    7: 0 m (source)
    8: 80 m (via 7: 7→8)

At 4.8 km/h = 80 m/min:
    80 m = 1.0 min
    160 m = 2.0 min
    200 m = 2.5 min
    360 m = 4.5 min
    400 m = 5.0 min
    440 m = 5.5 min
"""

from __future__ import annotations

import math

import networkx as nx

from fifteen.access import metres_to_minutes, nearest_distance_m


def _make_fixture_graph() -> nx.Graph:
    """Build the 8-node test graph."""
    g = nx.Graph()
    edges = [
        (1, 2, 80),
        (2, 3, 160),
        (3, 4, 240),
        (1, 5, 120),
        (5, 6, 160),
        (3, 7, 200),
        (7, 8, 80),
    ]
    for u, v, length in edges:
        g.add_edge(u, v, length=length)
    return g


def test_single_source_distances() -> None:
    """Single source from node 2: all distances match hand-computed values."""
    g = _make_fixture_graph()
    result = nearest_distance_m(g, {2})

    assert result[1] == 80.0
    assert result[2] == 0.0
    assert result[3] == 160.0
    assert result[4] == 400.0
    assert result[5] == 200.0
    assert result[6] == 360.0
    assert result[7] == 360.0
    assert result[8] == 440.0


def test_multi_source_distances() -> None:
    """Multi-source from {2, 7}: distances equal the minimum of single-source."""
    g = _make_fixture_graph()
    result = nearest_distance_m(g, {2, 7})

    assert result[1] == 80.0  # via 2
    assert result[2] == 0.0  # source
    assert result[3] == 160.0  # via 2 (160) < via 7 (200)
    assert result[4] == 400.0  # via 2 (400) < via 7 (440)
    assert result[5] == 200.0  # via 2
    assert result[6] == 360.0  # via 2
    assert result[7] == 0.0  # source
    assert result[8] == 80.0  # via 7


def test_multi_source_equals_min_of_single() -> None:
    """The multi-source result equals min(single-source distances) for every node."""
    g = _make_fixture_graph()
    multi = nearest_distance_m(g, {2, 7})

    single_2 = nearest_distance_m(g, {2})
    single_7 = nearest_distance_m(g, {7})

    for node in g.nodes():
        expected = min(single_2[node], single_7[node])
        assert multi[node] == expected, (
            f"Node {node}: {multi[node]} != min({single_2[node]}, {single_7[node]})"
        )


def test_cutoff_produces_inf() -> None:
    """Nodes beyond the cutoff distance get inf."""
    g = _make_fixture_graph()
    result = nearest_distance_m(g, {2}, cutoff_m=250)

    assert result[1] == 80.0  # within cutoff
    assert result[2] == 0.0  # source
    assert result[3] == 160.0  # within cutoff
    assert result[5] == 200.0  # within cutoff
    assert math.isinf(result[4])  # 400 m > 250 cutoff
    assert math.isinf(result[6])  # 360 m > 250 cutoff
    assert math.isinf(result[7])  # 360 m > 250 cutoff
    assert math.isinf(result[8])  # 440 m > 250 cutoff


def test_zero_sources_gives_all_inf() -> None:
    """A category with zero destinations gives inf for every node."""
    g = _make_fixture_graph()
    result = nearest_distance_m(g, set())

    for node in g.nodes():
        assert math.isinf(result[node]), f"Node {node} should be inf"


def test_unreachable_never_zero() -> None:
    """Unreachable nodes must be inf, never 0."""
    g = _make_fixture_graph()
    # Add an isolated node
    g.add_node(99)
    result = nearest_distance_m(g, {2})

    assert math.isinf(result[99])
    assert result[99] != 0.0


def test_metres_to_minutes() -> None:
    """1200 m at 4.8 km/h = 15.0 minutes exactly."""
    assert metres_to_minutes(1200, 4.8) == 15.0
    assert metres_to_minutes(80, 4.8) == 1.0
    assert metres_to_minutes(0, 4.8) == 0.0
    assert math.isinf(metres_to_minutes(math.inf, 4.8))


def test_metres_to_minutes_different_speeds() -> None:
    """Check conversion at the sensitivity grid speeds."""
    # 4.0 km/h = 66.67 m/min → 1200 m = 18.0 min
    assert abs(metres_to_minutes(1200, 4.0) - 18.0) < 0.01
    # 5.0 km/h = 83.33 m/min → 1200 m = 14.4 min
    assert abs(metres_to_minutes(1200, 5.0) - 14.4) < 0.01
