"""Tests for the CLI entry point."""

from __future__ import annotations

import pytest

from fifteen.__main__ import main


def test_help_exits_zero() -> None:
    with pytest.raises(SystemExit) as exc_info:
        main(["--help"])
    assert exc_info.value.code == 0


def test_version_exits_zero(capsys) -> None:  # type: ignore[no-untyped-def]
    with pytest.raises(SystemExit) as exc_info:
        main(["--version"])
    assert exc_info.value.code == 0
    captured = capsys.readouterr()
    assert "0.1.0" in captured.out


def test_no_command_returns_zero() -> None:
    assert main([]) == 0


def test_analyse_dispatches(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    from unittest.mock import MagicMock

    mock = MagicMock(return_value=0)
    monkeypatch.setattr("fifteen.pipeline.cmd_analyse", mock)
    assert main(["analyse"]) == 0
    mock.assert_called_once()


def test_stats_dispatches(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    from unittest.mock import MagicMock

    mock = MagicMock(return_value=0)
    monkeypatch.setattr("fifteen.analysis.cmd_stats", mock)
    assert main(["stats"]) == 0
    mock.assert_called_once()


def test_export_site_dispatches(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    from unittest.mock import MagicMock

    mock = MagicMock(return_value=0)
    monkeypatch.setattr("fifteen.export.cmd_export_site", mock)
    assert main(["export-site"]) == 0
    mock.assert_called_once()


def test_plots_dispatches(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    from unittest.mock import MagicMock

    mock = MagicMock(return_value=0)
    monkeypatch.setattr("fifteen.plots.generate_all_plots", mock)
    assert main(["plots"]) == 0
    mock.assert_called_once()


def test_run_dispatches(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    from unittest.mock import MagicMock

    mock = MagicMock(return_value=0)
    monkeypatch.setattr("fifteen.pipeline.cmd_run", mock)
    assert main(["run", "--fixture"]) == 0
    mock.assert_called_once_with(city="all", offline=False, fixture=True)


def test_download_dispatches(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    from unittest.mock import MagicMock

    mock = MagicMock(return_value=0)
    monkeypatch.setattr("fifteen.osm.cmd_download", mock)
    assert main(["download", "--city", "gent"]) == 0
    mock.assert_called_once_with("gent")


def test_inspect_dispatches(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    from unittest.mock import MagicMock

    mock = MagicMock(return_value=0)
    monkeypatch.setattr("fifteen.osm.cmd_inspect", mock)
    assert main(["inspect", "--city", "gent"]) == 0
    mock.assert_called_once_with("gent")


def test_validate_dispatches(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    from unittest.mock import MagicMock

    mock = MagicMock(return_value=0)
    monkeypatch.setattr("fifteen.analysis.cmd_validate", mock)
    assert main(["validate"]) == 0
    mock.assert_called_once()


def test_priorities_dispatches(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    from unittest.mock import MagicMock

    mock = MagicMock(return_value=[{"h3": "abc", "score": 1}])
    monkeypatch.setattr("fifteen.analysis.priority_areas", mock)
    assert main(["priorities", "--city", "gent", "--top", "5"]) == 0
    mock.assert_called_once()


def test_whatif_dispatches_fixture(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    from unittest.mock import MagicMock

    mock = MagicMock(return_value={"delta": 0.1})
    monkeypatch.setattr("fifteen.whatif.what_if_fixture", mock)
    args = ["what-if", "--category", "education", "--lat", "51.05", "--lng", "3.72", "--fixture"]
    ret = main(args)
    assert ret == 0
    mock.assert_called_once_with(category="education", lat=51.05, lng=3.72)


def test_whatif_dispatches_real(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    from unittest.mock import MagicMock

    mock = MagicMock(return_value={"improved_hexagons": 5})
    monkeypatch.setattr("fifteen.whatif.cmd_whatif", mock)
    args = [
        "what-if",
        "--category",
        "culture",
        "--lat",
        "51.05",
        "--lng",
        "3.72",
        "--city",
        "gent",
    ]
    ret = main(args)
    assert ret == 0
    mock.assert_called_once_with(city_key="gent", category="culture", lat=51.05, lng=3.72)
