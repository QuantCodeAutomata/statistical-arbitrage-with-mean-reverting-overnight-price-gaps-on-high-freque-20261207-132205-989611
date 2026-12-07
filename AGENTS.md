# Guide for coding agents

Implements the replication of Endres and Stübinger, *Statistical Arbitrage with Mean-Reverting Overnight Price Gaps on High-Frequency Data of the S&P 500* (event study, JDS, benchmarks BHS/FTS/GVS/RVS, sub-periods, robustness).

## Layout
- `src/` flat library modules (`config.py`, `jumps.py`, `formation.py`, `strategies.py`, `performance.py`, `pipeline.py`, `event_study.py`).
- `data/data_loader.py` is the only market-data entry point; caches go to a directory outside version control.
- `exp/` scripts run as `python -m exp.<name>` from the repository root.
- `tests/` pytest files; `results/` aggregate tables, `.png` figures and `RESULTS.md`.

## Commands
- Setup: `pip install -r requirements.txt`; copy `.env.example` to `.env` and fill in the keys.
- Tests: `python -m pytest -m "not market_data"` (no keys needed); `python -m pytest` runs the live-data tests too.
- Experiments: `./reproduce.sh` (executed configuration) or `./reproduce.sh --full` (paper universe size).

## Conventions
- All parameters live in `src/config.py` as module-level variables; paper and executed values are adjacent (`*_PAPER`, `*_RUN`).
- Data only through `data/`; API keys only in the uncommitted `.env`.
- No raw or date-indexed series, caches or `.html` files in the repository; `results/` holds aggregate metrics and static figures.
- After a rerun the experiment commands overwrite the files in `results/`; the numbers and verdicts in `results/RESULTS.md` must be checked against the new files and updated by hand.
