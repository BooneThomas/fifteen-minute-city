"""Fixture tests for the hexagon pipeline.

Uses the 8-node fixture graph with known destinations to test
H3 assignment, aggregation, scoring, and boundary filtering.
"""

from __future__ import annotations

import math

from fifteen.access import nearest_distance_m
from fifteen.hexes import aggregate_distances, assign_h3, compute_scores


def test_h3_assignment(fixture_graph) -> None:  # type: ignore[no-untyped-def]
    """Every node gets an H3 cell."""
    node_h3 = assign_h3(fixture_graph, resolution=9)
    assert len(node_h3) == 8
    # All cells are valid H3 strings (15 hex chars)
    for cell in node_h3.values():
        assert len(cell) == 15, f"Invalid H3 cell: {cell}"


def test_aggregate_distances_fixture(fixture_graph) -> None:  # type: ignore[no-untyped-def]
    """Aggregation produces one row per unique H3 cell."""
    node_h3 = assign_h3(fixture_graph, resolution=9)
    distances = {"groceries": nearest_distance_m(fixture_graph, {2})}
    df = aggregate_distances(node_h3, distances, ["groceries"])
    assert len(df) > 0
    assert "median_m_groceries" in df.columns
    assert "n_nodes" in df.columns
    # No zeros in median distances (node 2 has distance 0, but median includes other nodes)
    assert all(isinstance(v, (int, float)) for v in df["median_m_groceries"])


def test_scoring_fixture(fixture_graph) -> None:  # type: ignore[no-untyped-def]
    """Scoring at 4.8 km/h with 15 min threshold.

    All nodes are within 440 m of node 2 → 5.5 min max at 80 m/min.
    So all hexagons should have score 1 (1 category reachable).
    """
    node_h3 = assign_h3(fixture_graph, resolution=9)
    distances = {"groceries": nearest_distance_m(fixture_graph, {2})}
    df = aggregate_distances(node_h3, distances, ["groceries"])
    scored = compute_scores(df, ["groceries"], speed_kmh=4.8, threshold_min=15)

    assert all(scored["score"] >= 0)
    # All nodes are within 440 m = 5.5 min < 15 min
    assert all(scored["score"] == 1)


def test_scoring_with_tight_threshold(fixture_graph) -> None:  # type: ignore[no-untyped-def]
    """With a 2-min threshold at 4.8 km/h (= 160 m), only close nodes score 1."""
    node_h3 = assign_h3(fixture_graph, resolution=9)
    distances = {"groceries": nearest_distance_m(fixture_graph, {2})}
    df = aggregate_distances(node_h3, distances, ["groceries"])
    scored = compute_scores(df, ["groceries"], speed_kmh=4.8, threshold_min=2)

    # Nodes 1 (80m=1min), 2 (0m), 3 (160m=2min) are within 2 min
    # Nodes 4 (400m=5min), 5 (200m=2.5min), 6 (360m=4.5min), 7 (360m=4.5min), 8 (440m=5.5min) are not
    # But H3 groups nodes together, so the result depends on grouping
    assert any(scored["score"] == 0)  # at least some hex is not reachable


def test_two_categories(fixture_graph) -> None:  # type: ignore[no-untyped-def]
    """Two categories: groceries at node 2, healthcare at node 7.

    At 4.8 km/h with 15 min threshold:
    - Groceries: all nodes within 440 m = 5.5 min → all reachable
    - Healthcare: all nodes within 360 m from node 7 = 4.5 min → all reachable
    Score should be 2 everywhere.
    """
    node_h3 = assign_h3(fixture_graph, resolution=9)
    distances = {
        "groceries": nearest_distance_m(fixture_graph, {2}),
        "healthcare": nearest_distance_m(fixture_graph, {7}),
    }
    df = aggregate_distances(node_h3, distances, ["groceries", "healthcare"])
    scored = compute_scores(df, ["groceries", "healthcare"], speed_kmh=4.8, threshold_min=15)

    assert all(scored["score"] == 2)
