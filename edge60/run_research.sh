#!/usr/bin/env bash
# Rebuild everything from raw data to reports. Needs work/ from run_daily.sh (or run it first). About 10 minutes.
set -euo pipefail
cd "$(dirname "$0")/.."; W=${WORK:-work}
cp $W/features.parquet edge60/data/features_v3.parquet; cd edge60
python3 process/odds.py data/raw_odds.jsonl.gz ../$W/games.parquet data/odds.parquet reports/data_coverage_report.csv
python3 features/build.py data/features_v3.parquet data/odds.parquet ../$W/games.parquet data/table.parquet
python3 validate.py
python3 research/discovery.py
python3 backtest/walkforward.py
python3 backtest/evaluate.py
python3 backtest/robustness.py
python3 backtest/simulate.py
python3 reports_build.py
python3 -m pytest -q tests
