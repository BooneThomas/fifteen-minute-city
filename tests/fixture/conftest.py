"""Fixtures for the hand-made test graph and destinations.

The fixture city "testville" has:
- An 8-node walking network with known edge lengths
- A few destinations of different categories at known nodes
- Known H3 cells (picked from the graph node coordinates)

All expected distances are hand-computed in the test docstrings.
"""

from __future__ import annotations

import networkx as nx
import pytest


@pytest.fixture
def fixture_graph() -> nx.Graph:
    """8-node walking graph with edges in metres.

    Layout (undirected, length in metres):
        1 ---80--- 2 ---160--- 3 ---240--- 4
        |                      |
       120                    200
        |                      |
        5 ---160--- 6          7 ---80--- 8

    Node coordinates (projected, in metres for a fake UTM-like CRS):
        1: (0, 0)        5: (0, -120)
        2: (80, 0)       6: (160, -120)
        3: (240, 0)      7: (240, -200)
        4: (480, 0)      8: (320, -200)

    WGS84 coordinates (approximate, for H3 assignment):
        Centred near (3.72, 51.05) — roughly Ghent.
    """
    g = nx.Graph()

    # Projected coordinates (x, y in metres) and approximate WGS84
    nodes = {
        1: {"x": 0, "y": 0, "lat": 51.0500, "lon": 3.7200},
        2: {"x": 80, "y": 0, "lat": 51.0500, "lon": 3.7211},
        3: {"x": 240, "y": 0, "lat": 51.0500, "lon": 3.7234},
        4: {"x": 480, "y": 0, "lat": 51.0500, "lon": 3.7268},
        5: {"x": 0, "y": -120, "lat": 51.0489, "lon": 3.7200},
        6: {"x": 160, "y": -120, "lat": 51.0489, "lon": 3.7223},
        7: {"x": 240, "y": -200, "lat": 51.0482, "lon": 3.7234},
        8: {"x": 320, "y": -200, "lat": 51.0482, "lon": 3.7246},
    }
    for nid, attrs in nodes.items():
        g.add_node(nid, **attrs)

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
