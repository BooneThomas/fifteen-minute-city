#!/bin/bash
# Retry downloading OSM data until Overpass comes back.
# Run as: bash scripts/retry_download.sh
set -e
cd "$(dirname "$0")/.."

for attempt in $(seq 1 20); do
    echo "Attempt $attempt at $(date)"
    if curl -s --max-time 10 "https://overpass-api.de/api/status" > /dev/null 2>&1; then
        echo "Overpass is up! Downloading..."
        flock /tmp/heavy-jobs.lock .venv/bin/python -m fifteen download --city gent
        echo "Gent done. Downloading Eindhoven..."
        flock /tmp/heavy-jobs.lock .venv/bin/python -m fifteen download --city eindhoven
        echo "Eindhoven done. Downloading Leuven..."
        flock /tmp/heavy-jobs.lock .venv/bin/python -m fifteen download --city leuven
        echo "All downloads complete!"
        exit 0
    else
        echo "Overpass still down. Waiting 120s..."
        sleep 120
    fi
done

echo "Gave up after 20 attempts"
exit 1
