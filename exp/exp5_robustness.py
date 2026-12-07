"""Robustness checks: target-time sweep (Tables 5-6), JDS breakeven costs, intraday index benchmark."""

import numpy as np
import pandas as pd

import sys

from data.data_loader import load_study_inputs
from src import config
from src.performance import annualised_return
from src.pipeline import evaluation_window, intraday_benchmark, prepare_study, run_strategy
from src.strategies import STRATEGIES, buy_and_hold_returns


def target_time_sweep(study: dict, keep: np.ndarray, targets: list[int]) -> pd.DataFrame:
    """Annualised mean return per strategy, target time and cost setting (rows = target time)."""
    bhs = annualised_return(buy_and_hold_returns(study["index_prices"])[keep])
    rows = {}
    for target in targets:
        row = {"BHS": bhs}
        for name in STRATEGIES:
            res = run_strategy(study, name, target)
            row[f"{name}_before"] = annualised_return(res["gross"][keep])
            row[f"{name}_after"] = annualised_return(res["net"][keep])
        rows[target] = row
    out = pd.DataFrame(rows).T
    out.index.name = "target_minutes"
    return out


def breakeven_costs(study: dict, keep: np.ndarray) -> pd.DataFrame:
    """JDS annualised return after costs for a grid of round-trip costs, plus the interpolated zero crossing."""
    rows = {}
    for cost in config.BREAKEVEN_GRID_BPS:
        res = run_strategy(study, "JDS", config.TARGET_MINUTES, float(cost))
        rows[cost] = {"ann_return_after_costs": annualised_return(res["net"][keep])}
    out = pd.DataFrame(rows).T
    out.index.name = "round_trip_cost_bps"
    return out


def interpolate_zero(costs: np.ndarray, values: np.ndarray) -> float:
    """Cost level at which the (decreasing) return series crosses zero, by linear interpolation."""
    for i in range(len(costs) - 1):
        if values[i] > 0 >= values[i + 1]:
            return float(costs[i] + (costs[i + 1] - costs[i]) * values[i] / (values[i] - values[i + 1]))
    return float("nan")


def main() -> None:
    study = prepare_study(load_study_inputs(full="--full" in sys.argv))
    keep = evaluation_window(study)
    table5 = target_time_sweep(study, keep, config.TARGET_TIMES_TABLE5)
    table5.to_csv(f"{config.RESULTS_DIR}/exp5_table5_target_times.csv")
    print(table5.round(4))
    table6 = target_time_sweep(study, keep, config.TARGET_TIMES_TABLE6)
    table6.to_csv(f"{config.RESULTS_DIR}/exp5_table6_target_times.csv")
    print(table6.round(4))
    breakeven = breakeven_costs(study, keep)
    zero = interpolate_zero(breakeven.index.to_numpy(float), breakeven["ann_return_after_costs"].to_numpy())
    breakeven.to_csv(f"{config.RESULTS_DIR}/exp5_breakeven_costs.csv")
    print(breakeven.round(4))
    print(f"JDS breakeven round-trip cost (bps): {zero:.1f}")
    benchmark = pd.Series({
        "intraday_index_120min_ann_return": annualised_return(intraday_benchmark(study)[keep]),
        "bhs_ann_return": annualised_return(buy_and_hold_returns(study["index_prices"])[keep]),
        "jds_breakeven_round_trip_bps": zero,
    })
    benchmark.to_csv(f"{config.RESULTS_DIR}/exp5_benchmark_and_breakeven.csv", header=["value"])
    print(benchmark)


if __name__ == "__main__":
    main()
