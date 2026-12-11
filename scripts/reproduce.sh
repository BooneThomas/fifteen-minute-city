#!/usr/bin/env bash
# Reproduce every result from the cached data snapshot.
# Usage: scripts/reproduce.sh [--fixture]
set -euo pipefail

cd "$(dirname "$0")/.."
START=$(date +%s)

FIXTURE=0
for arg in "$@"; do
  case "$arg" in
    --fixture) FIXTURE=1 ;;
    *) echo "Unknown argument: $arg"; echo "Usage: scripts/reproduce.sh [--fixture]"; exit 1 ;;
  esac
done

echo "=== Step 1: Create venv and install dependencies ==="
if [ ! -d .venv ]; then
  ~/.local/bin/uv venv --python 3.12 .venv
fi
~/.local/bin/uv pip install -e ".[dev]" -q --python .venv/bin/python

echo "=== Step 2: Quality checks ==="
.venv/bin/ruff check src/ tests/
.venv/bin/ruff format --check src/ tests/
.venv/bin/mypy src/

echo "=== Step 3: Tests ==="
if [ "$FIXTURE" -eq 1 ]; then
  .venv/bin/python -m pytest -m "not data" --tb=short -q
else
  .venv/bin/python -m pytest --tb=short -q
fi

echo "=== Step 4: Run pipeline ==="
BACKED_UP=0
if [ "$FIXTURE" -eq 1 ]; then
  # Back up real results so the fixture run does not overwrite them
  if [ -f results/gent_hex.geojson ] && ! grep -q '"fixture"' results/gent_hex.geojson 2>/dev/null; then
    cp -r results results.bak
    cp -r site/data site/data.bak 2>/dev/null || true
    BACKED_UP=1
  fi
  .venv/bin/python -m fifteen run --fixture
else
  if [ -f data/gent_network.graphml ] && [ -f data/eindhoven_network.graphml ] && [ -f data/leuven_network.graphml ]; then
    .venv/bin/python -m fifteen run --city all --offline
  else
    echo "No cached data found. Run 'python -m fifteen download --city all' first,"
    echo "or use --fixture to run on the hand-made fixture."
    exit 1
  fi
fi

echo "=== Step 5: Analysis ==="
.venv/bin/python -m fifteen analyse

echo "=== Step 6: Export site data ==="
.venv/bin/python -m fifteen export-site

echo "=== Step 7: Generate plots ==="
.venv/bin/python -m fifteen plots

# Restore real results if we backed them up
if [ "$BACKED_UP" -eq 1 ]; then
  echo "=== Restoring real data results ==="
  rm -rf results
  mv results.bak results
  if [ -d site/data.bak ]; then
    rm -rf site/data
    mv site/data.bak site/data
  fi
fi

echo "=== Step 8: Validate results ==="
.venv/bin/python -m fifteen validate

echo "=== Step 9: Node.js scale tests ==="
if command -v node &> /dev/null; then
  node --test tests/js/test_scale.mjs
else
  echo "Node.js not available; skipping JS tests"
fi

END=$(date +%s)
ELAPSED=$((END - START))
echo ""
echo "=== Done in ${ELAPSED}s ==="
echo "Results in results/"
echo "Site data in site/data/"
