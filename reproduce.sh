#!/usr/bin/env bash
# Runs the tests and all experiments. Add --full to the experiment commands for the paper's universe.
set -u
pip install -r requirements.txt
python -m pytest -m "not market_data" -q
python -m data.data_loader --prefetch
for e in exp1_event_study exp2_jds exp3_benchmarks exp4_subperiods exp5_robustness; do
  python -m exp.$e || exit 1
done
