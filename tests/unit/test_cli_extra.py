"""Extra CLI tests: download-population dispatch, what-if with --fixture, edge cases."""

from __future__ import annotations

from unittest.mock import MagicMock

from fifteen.__main__ import main


def test_no_subcommand_prints_help() -> None:
    assert main([]) == 0


def test_download_population_dispatches(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    mock = MagicMock(return_value=0)
    monkeypatch.setattr("fifteen.population.cmd_download_population", mock)
    assert main(["download-population", "--city", "eindhoven"]) == 0
    mock.assert_called_once_with("eindhoven")


def test_city_keys_fallback_on_exception(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    """When load_config fails, _city_keys returns the hardcoded fallback list."""
    from fifteen.__main__ import _city_keys

    monkeypatch.setattr("fifteen.config.load_config", MagicMock(side_effect=RuntimeError("boom")))
    keys = _city_keys()
    assert keys == ["gent", "eindhoven", "leuven"]


def test_whatif_fixture_flag_dispatches(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    mock = MagicMock(return_value={"improved_hexagons": 0})
    monkeypatch.setattr("fifteen.whatif.what_if_fixture", mock)
    ret = main(
        [
            "what-if",
            "--category",
            "groceries",
            "--lat",
            "51.05",
            "--lng",
            "3.72",
            "--fixture",
        ]
    )
    assert ret == 0
    mock.assert_called_once()
