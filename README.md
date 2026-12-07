# Statistical Arbitrage with Mean-Reverting Overnight Price Gaps on High-Frequency Data of the S&P 500

Paper: Endres and Stübinger, *Statistical Arbitrage with Mean-Reverting Overnight Price Gaps on High-Frequency Data of the S&P 500*.

The repository implements the paper's event study of overnight gaps in the S&P 500 (BNS jump test with the Huang-Tauchen ratio statistic, Andersen et al. jump timing, average cumulative returns), the jump-diffusion statistical arbitrage strategy (JDS), the benchmark strategies (BHS, FTS, GVS, RVS), the sub-period analysis (Figure 4, Table A2) and the robustness checks (Tables 5-6, breakeven transaction costs, intraday index benchmark).

## Layout

- `src/` library modules: `config.py` (all parameters), `jumps.py` (BNS test), `formation.py` (per-stock-day formation inputs), `strategies.py` (selection, trading, costs), `performance.py` (risk-return metrics), `pipeline.py` (shared formation-to-returns pipeline), `event_study.py`.
- `data/data_loader.py` loads minute bars (QuantX Dataloader), constituent history, liquidity ranking and the risk-free rate.
- `exp/` experiment scripts: `exp1_event_study`, `exp2_jds`, `exp3_benchmarks`, `exp4_subperiods`, `exp5_robustness`.
- `tests/` pytest suite; `results/` aggregate tables, figures and `RESULTS.md`.

## Usage

```
cp .env.example .env   # fill in DATALOADER_API_KEY and MASSIVE_API_KEY
pip install -r requirements.txt
python -m pytest -m "not market_data"     # unit tests
python -m pytest -m market_data           # tests on a live data slice (need the keys)
python -m exp.exp1_event_study            # likewise exp2_jds, exp3_benchmarks, exp4_subperiods, exp5_robustness
./reproduce.sh                            # tests, download and all experiments (executed configuration)
./reproduce.sh --full                     # paper universe size (984 stocks)
```

Executed configuration: sample 2004-2015 (minute bars are available from September 2003), the 100 most liquid S&P 500 members as of 2004-01-02, SPY as index proxy. The full 984-stock download would take roughly 15 hours. Findings, deviations from the paper and verdicts are in `results/RESULTS.md`.
