"""Download OSM data: boundaries, walking networks, and destinations."""

from __future__ import annotations

import sys


def cmd_download(city: str) -> int:
    """Download OSM data for one or all cities."""
    print(f"download: city={city}", file=sys.stderr)
    # Implemented in Phase 1
    print("Error: download not yet implemented", file=sys.stderr)
    return 1


def cmd_inspect(city: str) -> int:
    """Print data card numbers for one or all cities."""
    print(f"inspect: city={city}", file=sys.stderr)
    # Implemented in Phase 1
    print("Error: inspect not yet implemented", file=sys.stderr)
    return 1
