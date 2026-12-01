#!/bin/sh
# One command to rebuild everything: market data -> synthetic data -> Supabase -> report data.
set -e
cd "$(dirname "$0")"
(cd data && python3 fetch_market.py && python3 generate_clients.py)
python3 scripts/load_supabase.py
python3 scripts/build_report.py
python3 scripts/check_scenarios.py
