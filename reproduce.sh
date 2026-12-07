#!/usr/bin/env bash
# Runs the tests and all experiments.
#   ./reproduce.sh          executed configuration (UNIVERSE_SIZE_RUN stocks)
#   ./reproduce.sh --full   paper universe size (UNIVERSE_SIZE_PAPER stocks; the download exceeds the time limit)
set -eu
FLAG="${1:-}"
pip install -r requirements.txt
python -m pytest -m "not market_data" -q
if [ "$FLAG" = "--full" ]; then
  N=$(python -c "from src import config; print(config.UNIVERSE_SIZE_PAPER)")
else
  N=$(python -c "from src import config; print(config.UNIVERSE_SIZE_RUN)")
fi
python -m data.data_loader --prefetch --n "$N" --workers 8
for e in exp1_event_study exp2_jds exp3_benchmarks exp4_subperiods exp5_robustness; do
  python -m exp.$e $FLAG
done
