"""Formation-period inputs per stock and day (paper Section 4.2-4.3).

All quantities of day t use prices up to the 9:30 open of day t only: the 390 intraday
returns of day t-1 plus the overnight return (16:00 of t-1 to 9:30 of t).
"""

import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

from src import config
from src.jumps import bns_statistic


def fill_within_day(prices: np.ndarray) -> np.ndarray:
    """Forward-fill missing minute prices inside each day (no trade = unchanged price).

    Leading gaps (no bar at 9:30) stay NaN, so such days are not tradable or testable.
    ``prices`` has shape (days, 391).
    """
    frame = pd.DataFrame(np.asarray(prices, dtype=np.float64).T)
    return frame.ffill().to_numpy().T


def return_vectors(prices: np.ndarray) -> np.ndarray:
    """M=391 log-return vectors per day: [390 intraday returns of day t-1, overnight return of day t].

    ``prices`` has shape (days, 391) with ffilled minute prices. Row 0 is NaN (no previous day).
    """
    logp = np.log(prices)
    out = np.full((prices.shape[0], prices.shape[1]), np.nan)
    intraday = np.diff(logp, axis=1)  # (days, 390)
    overnight = logp[1:, 0] - logp[:-1, -1]
    out[1:, :-1] = intraday[:-1]
    out[1:, -1] = overnight
    return out


def rolling_vol_and_crossings(overnight: np.ndarray, window: int) -> tuple[np.ndarray, np.ndarray]:
    """Std (ddof=1) and zero-crossing count of the last ``window`` overnight returns before each day.

    For day t the window covers days t-window .. t-1 (known before the open of t).
    Zero-crossings = sign changes of the demeaned window series (Section 4.3, RVS).
    """
    n = len(overnight)
    vol = np.full(n, np.nan)
    cross = np.full(n, np.nan)
    if n <= window:
        return vol, cross
    win = sliding_window_view(overnight, window)[: n - window]  # windows ending at t-1 for t = window..n-1
    finite = np.all(np.isfinite(win), axis=1)
    demeaned = win - win.mean(axis=1, keepdims=True)
    signs = np.sign(demeaned)
    crossings = np.sum(signs[:, 1:] * signs[:, :-1] < 0, axis=1).astype(float)
    std = win.std(axis=1, ddof=1)
    vol[window:] = np.where(finite, std, np.nan)
    cross[window:] = np.where(finite, crossings, np.nan)
    return vol, cross


def stock_formation(prices: np.ndarray) -> dict[str, np.ndarray]:
    """Per-day formation quantities of one stock from its (days, 391) minute prices.

    Returns arrays of length days: z (BNS statistic), overnight_max (jump timing),
    gap (simple overnight return), vol (40-day overnight std), cross (40-day zero crossings).
    """
    filled = fill_within_day(prices)
    vectors = return_vectors(filled)
    valid = np.all(np.isfinite(vectors), axis=1)
    z = np.full(len(vectors), np.nan)
    overnight_max = np.zeros(len(vectors), dtype=bool)
    if valid.any():
        res = bns_statistic(vectors[valid])
        z[valid] = res["z"]
        overnight_max[valid] = res["overnight_max"]
    gap = filled[:, 0] / np.concatenate([[np.nan], filled[:-1, -1]]) - 1.0
    vol, cross = rolling_vol_and_crossings(vectors[:, -1], config.VOL_WINDOW_DAYS)
    return {"z": z, "overnight_max": overnight_max, "gap": gap, "vol": vol, "cross": cross}


def stack_formation(panels: list[np.ndarray]) -> dict[str, np.ndarray]:
    """Formation arrays of shape (stocks, days) for a list of (days, 391) price panels."""
    parts = [stock_formation(p) for p in panels]
    return {key: np.stack([p[key] for p in parts]) for key in parts[0]}
