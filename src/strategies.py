"""Stock selection and one-day trading of JDS, FTS, GVS, RVS, BHS (paper Section 4.2-4.3).

Arrays are indexed (stocks, days). ``score`` arrays hold NaN for stocks that are not
eligible on a day; the top-N selection takes the largest scores.
"""

import numpy as np
from scipy.stats import rankdata

from src import config
from src.jumps import critical_value

STRATEGIES = ("JDS", "FTS", "GVS", "RVS")


def eligible_mask(form: dict[str, np.ndarray], member: np.ndarray, open_price: np.ndarray) -> np.ndarray:
    """Stocks that may be traded on a day: index member, finite gap, finite 9:30 price, non-zero gap."""
    gap = form["gap"]
    return member & np.isfinite(gap) & (gap != 0.0) & np.isfinite(open_price)


def scores(strategy: str, form: dict[str, np.ndarray], eligible: np.ndarray) -> np.ndarray:
    """Selection score (stocks, days); higher is better, NaN = not selectable.

    JDS: BNS z-statistic among stocks whose null of no jump is rejected and whose largest
         absolute return is the overnight return (Section 4.2).
    FTS: absolute overnight change among stocks with |change| >= 0.20 percent (Section 4.3).
    GVS: standard deviation of the last 40 overnight returns (Section 4.3).
    RVS: minus the sum of the descending ranks of that standard deviation and of the number
         of zero-crossings; ties broken by the volatility rank (Section 4.3).
    """
    if strategy == "JDS":
        with np.errstate(invalid="ignore"):
            hit = (form["z"] > critical_value()) & form["overnight_max"]
        return np.where(eligible & hit, form["z"], np.nan)
    if strategy == "FTS":
        with np.errstate(invalid="ignore"):
            hit = np.abs(form["gap"]) >= config.FTS_THRESHOLD
        return np.where(eligible & hit, np.abs(form["gap"]), np.nan)
    ok = eligible & np.isfinite(form["vol"]) & np.isfinite(form["cross"])
    if strategy == "GVS":
        return np.where(ok, form["vol"], np.nan)
    if strategy == "RVS":
        out = np.full(ok.shape, np.nan)
        for day in np.flatnonzero(ok.any(axis=0)):
            sel = ok[:, day]
            rank_vol = rankdata(-form["vol"][sel, day], method="average")
            rank_cross = rankdata(-form["cross"][sel, day], method="average")
            out[sel, day] = -(rank_vol + rank_cross) - 1e-6 * rank_vol
        return out
    raise ValueError(f"unknown strategy {strategy}")


def select_top(score: np.ndarray, top_n: int | None = None) -> np.ndarray:
    """Boolean mask (stocks, days) of the ``top_n`` highest finite scores per day (fewer if fewer qualify)."""
    top_n = top_n or config.TOP_N_STOCKS
    filled = np.where(np.isfinite(score), score, -np.inf)
    order = np.argsort(-filled, axis=0, kind="stable")[:top_n]
    mask = np.zeros(score.shape, dtype=bool)
    np.put_along_axis(mask, order, True, axis=0)
    return mask & np.isfinite(score)


def pair_returns(
    prices: np.ndarray, index_prices: np.ndarray, gap: np.ndarray, target_minutes: int
) -> np.ndarray:
    """Return of each (stock position + index hedge) pair per stock and day, before costs.

    Long the stock after a negative overnight gap, short after a positive one, entered at
    the 9:30 price and reversed at the 9:30 + ``target_minutes`` price; the position is
    hedged with an equal-notional opposite position in the S&P 500 index over the same
    window: r = direction * (r_stock - r_index), direction = -sign(gap).
    """
    if not 0 < target_minutes < prices.shape[2]:
        raise ValueError("target_minutes must lie within the trading day")
    stock_ret = prices[:, :, target_minutes].astype(np.float64) / prices[:, :, 0] - 1.0
    index_ret = index_prices[:, target_minutes].astype(np.float64) / index_prices[:, 0] - 1.0
    return -np.sign(gap) * (stock_ret - index_ret[None, :])


def daily_returns(
    mask: np.ndarray, pairs: np.ndarray, round_trip_cost_bps: float | None = None
) -> dict[str, np.ndarray]:
    """Daily portfolio returns on committed capital before and after transaction costs.

    Capital is split equally over the selected pairs of a day: the daily return is the
    mean pair return; each pair pays ``round_trip_cost_bps`` (4 half-turns, stock + index
    legs). Days without a position earn zero. Returns gross, net and n_positions (days,).
    """
    cost = (config.ROUND_TRIP_COST_BPS if round_trip_cost_bps is None else round_trip_cost_bps) * 1e-4
    n = mask.sum(axis=0)
    total = np.where(mask, pairs, 0.0).sum(axis=0)
    with np.errstate(invalid="ignore", divide="ignore"):
        gross = np.where(n > 0, total / n, 0.0)
    net = np.where(n > 0, gross - cost, 0.0)
    return {"gross": gross, "net": net, "n_positions": n}


def buy_and_hold_returns(index_prices: np.ndarray) -> np.ndarray:
    """BHS: daily close-to-close (16:00) returns of the index; day 0 is NaN."""
    close = index_prices[:, -1].astype(np.float64)
    out = np.full(len(close), np.nan)
    out[1:] = close[1:] / close[:-1] - 1.0
    return out


def intraday_index_returns(index_prices: np.ndarray, target_minutes: int) -> np.ndarray:
    """Intraday index benchmark: buy at 9:30, sell ``target_minutes`` later, flat overnight."""
    return index_prices[:, target_minutes].astype(np.float64) / index_prices[:, 0] - 1.0
