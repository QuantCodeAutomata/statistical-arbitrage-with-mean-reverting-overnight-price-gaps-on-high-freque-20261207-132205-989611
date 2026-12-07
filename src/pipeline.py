"""Shared backtest pipeline used by all strategy experiments (paper Section 4)."""

import numpy as np
import pandas as pd

from src import config
from src.formation import fill_within_day, stack_formation
from src.performance import performance_table
from src.strategies import (
    STRATEGIES, buy_and_hold_returns, daily_returns, eligible_mask, intraday_index_returns,
    pair_returns, scores, select_top,
)


def prepare_study(inputs: dict) -> dict:
    """Forward-fill minute prices within days and compute all formation quantities once.

    ``inputs`` is the dict returned by ``data.data_loader.load_study_inputs``. The result
    holds the filled prices, the formation arrays, the eligibility mask and the first day
    on which every strategy can trade (the 40-day overnight window must be complete).
    """
    prices = np.stack([fill_within_day(p).astype(np.float32) for p in inputs["prices"]])
    index_prices = fill_within_day(inputs["index_prices"]).astype(np.float32)
    form = stack_formation([p for p in inputs["prices"]])
    eligible = eligible_mask(form, inputs["member"], prices[:, :, 0])
    return {
        "dates": inputs["dates"], "tickers": inputs["tickers"], "prices": prices,
        "index_prices": index_prices, "form": form, "eligible": eligible,
        "rf_daily": inputs["rf_daily"], "first_day": config.VOL_WINDOW_DAYS + 1,
    }


def run_strategy(
    study: dict, strategy: str, target_minutes: int | None = None, round_trip_cost_bps: float | None = None
) -> dict[str, np.ndarray]:
    """Daily gross/net returns of one stock-selection strategy over all days of the study.

    Returns gross, net, n_positions, mask (stocks, days) and pairs (stocks, days).
    """
    if strategy not in STRATEGIES:
        raise ValueError(f"unknown strategy {strategy}")
    target = config.TARGET_MINUTES if target_minutes is None else target_minutes
    score = scores(strategy, study["form"], study["eligible"])
    mask = select_top(score)
    mask[:, : study["first_day"]] = False
    pairs = pair_returns(study["prices"], study["index_prices"], study["form"]["gap"], target)
    mask &= np.isfinite(pairs)
    out = daily_returns(mask, np.where(mask, pairs, 0.0), round_trip_cost_bps)
    out.update({"mask": mask, "pairs": pairs})
    return out


def evaluation_window(study: dict, start: str | None = None, end: str | None = None) -> np.ndarray:
    """Boolean day mask: from ``first_day`` of the study, optionally clipped to [start, end]."""
    dates = study["dates"]
    keep = np.arange(len(dates)) >= study["first_day"]
    if start is not None:
        keep &= dates >= np.datetime64(start)
    if end is not None:
        keep &= dates <= np.datetime64(end)
    return keep


def all_strategy_returns(study: dict, target_minutes: int | None = None) -> dict[str, dict[str, np.ndarray]]:
    """Gross and net daily returns of BHS, FTS, GVS, RVS and JDS: {name: {'gross','net'}} on the study calendar."""
    out = {}
    bhs = buy_and_hold_returns(study["index_prices"])
    out["BHS"] = {"gross": bhs, "net": bhs}
    for name in STRATEGIES:
        res = run_strategy(study, name, target_minutes)
        out[name] = {"gross": res["gross"], "net": res["net"], "n_positions": res["n_positions"]}
    return out


def performance_tables(
    returns: dict[str, dict[str, np.ndarray]], keep: np.ndarray, rf_daily: np.ndarray, names: list[str]
) -> dict[str, pd.DataFrame]:
    """Tables 3-4 layout: rows = strategies, columns = daily and annual statistics, before and after costs.

    ``returns`` is the output of ``all_strategy_returns``; ``keep`` the day mask of the evaluation window.
    BHS has no transaction costs (its gross and net series coincide).
    """
    out = {}
    for kind, label in (("gross", "before_costs"), ("net", "after_costs")):
        series = {n: returns[n][kind][keep] for n in names}
        out[label] = performance_table(series, rf_daily[keep])
    return out


def intraday_benchmark(study: dict, target_minutes: int | None = None) -> np.ndarray:
    """Daily returns of the intraday index benchmark (buy 9:30, sell after the target time)."""
    return intraday_index_returns(study["index_prices"], config.TARGET_MINUTES if target_minutes is None else target_minutes)
