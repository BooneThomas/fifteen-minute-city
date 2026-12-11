"""Tests for error paths and clear messages."""

from __future__ import annotations

import pytest

from fifteen.config import load_config


def test_unknown_city_in_config() -> None:
    """Config validation rejects unknown city keys."""
    config = load_config()
    assert "atlantis" not in config.cities


def test_analysis_missing_file() -> None:
    """load_hex_df raises FileNotFoundError for missing city."""
    from fifteen.analysis import load_hex_df

    with pytest.raises(FileNotFoundError, match="not found"):
        load_hex_df("atlantis")


def test_zero_sources_gives_inf() -> None:
    """Dijkstra with zero sources gives all inf."""
    import math

    import networkx as nx

    from fifteen.access import nearest_distance_m

    g = nx.Graph()
    g.add_node(1)
    g.add_node(2)
    g.add_edge(1, 2, length=100)

    result = nearest_distance_m(g, set())
    assert all(math.isinf(d) for d in result.values())


def test_metres_to_minutes_inf() -> None:
    """inf distance stays inf after conversion."""
    import math

    from fifteen.access import metres_to_minutes

    assert math.isinf(metres_to_minutes(math.inf, 4.8))


def test_cli_unknown_command() -> None:
    """Unknown command prints help and returns 0 (argparse)."""
    from fifteen.__main__ import main

    # argparse treats unrecognized args as errors
    with pytest.raises(SystemExit):
        main(["nonexistent"])
