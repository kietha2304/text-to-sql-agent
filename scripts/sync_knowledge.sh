#!/usr/bin/env bash
# Bring everything in line with data/: the views, the metrics and the knowledge about them.
# Run it after changing anything in data/. It needs data/.env, gateway/.env and ClickHouse running.
set -euo pipefail
cd "$(dirname "$0")/.."

echo "1/4 Building and testing the views"
uv run --project data --env-file data/.env dbt build --project-dir data --profiles-dir data --quiet

echo "2/4 Writing the metrics and columns in each domain of knowledge/"
uv run --project gateway python scripts/build_table_cards.py

echo "3/4 Checking that the indexes are complete and every link works"
uv run --project gateway python scripts/build_table_cards.py --check

echo "4/4 Running every example and metric"
uv run --project gateway --env-file gateway/.env python scripts/check_queries.py
echo "Done. Restart the gateway, so that it reads the new definitions."
