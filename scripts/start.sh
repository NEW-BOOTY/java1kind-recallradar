#!/usr/bin/env bash
# Copyright © 2026 Devin B. Royal. All Rights Reserved.
# No-Docker demo path: run tests, ingest the live CPSC sample, search it.
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONPATH=src
python3 -m unittest discover -s tests
DB="${1:-/tmp/recallradar-demo.db}"
rm -f "$DB"
python3 -m recallradar.cli ingest-file "$DB" tests/fixtures/cpsc_live_sample_oct2026.json
python3 -m recallradar.cli search "$DB" heater
python3 -m recallradar.cli health "$DB"
# Copyright © 2026 Devin B. Royal. All Rights Reserved.
