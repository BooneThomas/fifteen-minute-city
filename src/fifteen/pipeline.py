"""Pipeline orchestration for the CLI commands."""

from __future__ import annotations

import sys


def cmd_run(city: str, offline: bool, fixture: bool) -> int:
    """Run the accessibility pipeline."""
    if fixture:
        print("run: mode=fixture", file=sys.stderr)
    else:
        print(f"run: city={city} offline={offline}", file=sys.stderr)
    # Implemented in Phase 2+
    print("Error: run not yet implemented", file=sys.stderr)
    return 1


def cmd_analyse() -> int:
    """Compute summaries and sensitivity analysis."""
    print("Error: analyse not yet implemented", file=sys.stderr)
    return 1
