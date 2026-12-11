"""Smoke tests for plot generation."""

from __future__ import annotations

from pathlib import Path

from fifteen.plots import (
    plot_category_access,
    plot_score_histogram,
    plot_sensitivity_table,
)


def test_score_histogram_smoke(tmp_path: Path) -> None:
    """Score histogram runs without errors."""
    out = tmp_path / "hist.png"
    plot_score_histogram(out)
    assert out.exists()
    assert out.stat().st_size > 100


def test_category_access_missing_file(tmp_path: Path) -> None:
    """Missing CSV is handled gracefully."""
    out = tmp_path / "cat.png"
    plot_category_access(tmp_path / "nonexistent.csv", out)
    assert not out.exists()


def test_sensitivity_missing_file(tmp_path: Path) -> None:
    """Missing CSV is handled gracefully."""
    out = tmp_path / "sens.png"
    plot_sensitivity_table(tmp_path / "nonexistent.csv", out)
    assert not out.exists()
