"""CLI entry point: python -m fifteen."""

from __future__ import annotations

import argparse
import sys

from fifteen import __version__


def _city_keys() -> list[str]:
    """Get available city keys from config (lazy to avoid import overhead)."""
    try:
        from fifteen.config import load_config

        return sorted(load_config().cities.keys())
    except Exception:
        return ["gent", "eindhoven", "leuven"]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="fifteen",
        description="15-minute city walking access analysis.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command")

    cities = _city_keys() + ["all"]

    dl = sub.add_parser("download", help="Download OSM data for a city")
    dl.add_argument("--city", required=True, choices=cities)

    insp = sub.add_parser("inspect", help="Print data card numbers")
    insp.add_argument("--city", required=True, choices=cities)

    run = sub.add_parser("run", help="Run the accessibility pipeline")
    run.add_argument("--city", choices=cities, default="all")
    run.add_argument("--offline", action="store_true", help="Refuse to download; use cache only")
    run.add_argument("--fixture", action="store_true", help="Run on the hand-made fixture")

    sub.add_parser("analyse", help="Compute summaries and sensitivity analysis")
    sub.add_parser("export-site", help="Export results to site/data/")
    sub.add_parser("plots", help="Generate result plots")

    pop = sub.add_parser("download-population", help="Download population grid (CBS for NL)")
    pop.add_argument("--city", choices=cities, default="all")

    sub.add_parser("stats", help="Print a quick summary of the latest results")
    sub.add_parser("validate", help="Validate result integrity")

    pri = sub.add_parser("priorities", help="Show most underserved hexagons")
    pri.add_argument("--city", choices=cities, default="gent", help="City to analyse")
    pri.add_argument("--top", type=int, default=10, help="Number of areas to show")

    wi = sub.add_parser("what-if", help="What-if: add a hypothetical destination")
    wi.add_argument("--category", required=True, help="Category (e.g. education)")
    wi.add_argument("--lat", required=True, type=float, help="Latitude (WGS84)")
    wi.add_argument("--lng", required=True, type=float, help="Longitude (WGS84)")
    wi.add_argument("--city", choices=cities, default="gent", help="City to analyse")
    wi.add_argument("--fixture", action="store_true", help="Use fixture graph")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command is None:
        parser.print_help()
        return 0

    # Lazy imports to keep --help fast
    if args.command == "download":
        from fifteen.osm import cmd_download

        return cmd_download(args.city)
    elif args.command == "inspect":
        from fifteen.osm import cmd_inspect

        return cmd_inspect(args.city)
    elif args.command == "run":
        from fifteen.pipeline import cmd_run

        return cmd_run(city=args.city, offline=args.offline, fixture=args.fixture)
    elif args.command == "analyse":
        from fifteen.pipeline import cmd_analyse

        return cmd_analyse()
    elif args.command == "export-site":
        from fifteen.export import cmd_export_site

        return cmd_export_site()
    elif args.command == "plots":
        from fifteen.plots import generate_all_plots

        return generate_all_plots()
    elif args.command == "download-population":
        from fifteen.population import cmd_download_population

        return cmd_download_population(args.city)
    elif args.command == "stats":
        from fifteen.analysis import cmd_stats

        return cmd_stats()
    elif args.command == "validate":
        from fifteen.analysis import cmd_validate

        return cmd_validate()
    elif args.command == "priorities":
        import json

        from fifteen.analysis import priority_areas
        from fifteen.config import load_config

        config = load_config()
        areas = priority_areas(
            args.city, config.category_order, float(config.parameters.time_threshold_min), args.top
        )
        print(json.dumps(areas, indent=2))
        return 0
    elif args.command == "what-if":
        import json

        if args.fixture:
            from fifteen.whatif import what_if_fixture

            result = what_if_fixture(
                category=args.category,
                lat=args.lat,
                lng=args.lng,
            )
        else:
            from fifteen.whatif import cmd_whatif

            result = cmd_whatif(
                city_key=args.city,
                category=args.category,
                lat=args.lat,
                lng=args.lng,
            )
        print(json.dumps(result, indent=2))
        return 0
    else:
        parser.print_help()
        return 1


if __name__ == "__main__":
    sys.exit(main())
