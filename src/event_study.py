"""Event study of overnight gaps (paper Section 3): gap table, ACR and t-tests."""

import numpy as np
import pandas as pd
from scipy import stats

from src import config


def gap_statistics(gaps: np.ndarray) -> dict[str, float]:
    """Table 1 characteristics of a set of overnight gaps (simple returns, fractions)."""
    g = np.asarray(gaps, dtype=float)
    return {
        "count": float(len(g)), "mean": g.mean(), "min": g.min(), "q1": np.quantile(g, 0.25),
        "median": np.median(g), "q3": np.quantile(g, 0.75), "max": g.max(), "std": g.std(ddof=1),
        "skewness": float(stats.skew(g, bias=False)), "kurtosis": float(stats.kurtosis(g, fisher=False, bias=False)),
    }


def cumulative_returns(prices: np.ndarray) -> np.ndarray:
    """CR_{i,t} = P_{i,t} / P_{i,0} - 1 for event-day price rows (events, 391)."""
    p = np.asarray(prices, dtype=float)
    return p / p[:, [0]] - 1.0


def acr_test(cr: np.ndarray) -> pd.DataFrame:
    """ACR_t and the two-sided t-test of H0: ACR_t = 0 (paper Section 3 / Table A1).

    Statistic sqrt(N) * ACR_t / S_{ACR_t}, t-distributed with N-1 degrees of freedom.
    Rows are minutes after the open (0..390).
    """
    n = cr.shape[0]
    if n < 2:
        raise ValueError("at least two event days are required")
    acr = cr.mean(axis=0)
    sd = cr.std(axis=0, ddof=1)
    with np.errstate(divide="ignore", invalid="ignore"):
        t_stat = np.sqrt(n) * acr / sd
    p_value = 2.0 * stats.t.sf(np.abs(t_stat), df=n - 1)
    return pd.DataFrame({"acr_pct": acr * 100.0, "t_stat": t_stat, "p_value": p_value}, index=pd.RangeIndex(cr.shape[1], name="minute"))


def yearly_counts(dates: np.ndarray, gap: np.ndarray) -> pd.DataFrame:
    """Number of positive and negative gap events per calendar year (Figure 2)."""
    years = pd.DatetimeIndex(dates).year
    return pd.DataFrame({"positive": pd.Series(gap > 0).groupby(years).sum(), "negative": pd.Series(gap < 0).groupby(years).sum()}).astype(int)
