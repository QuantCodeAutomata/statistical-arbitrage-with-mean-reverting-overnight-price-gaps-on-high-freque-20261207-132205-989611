"""Performance evaluation of daily return series (paper Section 5, Tables 3-4, A2)."""

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy.stats import kurtosis, skew

from src import config


def newey_west_t(returns: np.ndarray, lags: int = 1) -> float:
    """t-statistic of the mean daily return with Newey-West (HAC, ``lags`` lags) standard errors."""
    r = np.asarray(returns, dtype=float)
    fit = sm.OLS(r, np.ones((len(r), 1))).fit(cov_type="HAC", cov_kwds={"maxlags": lags})
    return float(fit.tvalues[0])


def max_drawdown(returns: np.ndarray) -> float:
    """Maximum drawdown of the compounded equity curve, as a positive fraction."""
    equity = np.cumprod(1.0 + np.asarray(returns, dtype=float))
    peak = np.maximum.accumulate(np.concatenate([[1.0], equity]))[1:]
    return float(np.max(1.0 - equity / peak))


def var_cvar(returns: np.ndarray, level: float) -> tuple[float, float]:
    """Historical VaR (empirical ``level`` quantile) and CVaR (mean of returns at or below VaR)."""
    r = np.asarray(returns, dtype=float)
    var = float(np.quantile(r, level))
    return var, float(r[r <= var].mean())


def annualised_return(returns: np.ndarray) -> float:
    """Compounded annualisation of the mean daily return: (1 + mean)^252 - 1."""
    return float((1.0 + np.mean(returns)) ** config.DAYS_PER_YEAR - 1.0)


def downside_deviation(returns: np.ndarray) -> float:
    """Annualised downside deviation with a zero target: sqrt(mean(min(r, 0)^2)) * sqrt(252)."""
    r = np.asarray(returns, dtype=float)
    return float(np.sqrt(np.mean(np.minimum(r, 0.0) ** 2)) * np.sqrt(config.DAYS_PER_YEAR))


def daily_statistics(returns: np.ndarray) -> dict[str, float]:
    """Table 3 statistics of a daily return series."""
    r = np.asarray(returns, dtype=float)
    var1, cvar1 = var_cvar(r, 0.01)
    var5, cvar5 = var_cvar(r, 0.05)
    return {
        "mean": float(r.mean()), "nw_t": newey_west_t(r), "min": float(r.min()),
        "q1": float(np.quantile(r, 0.25)), "median": float(np.median(r)),
        "q3": float(np.quantile(r, 0.75)), "max": float(r.max()), "std": float(r.std(ddof=1)),
        "skewness": float(skew(r)), "kurtosis": float(kurtosis(r, fisher=False)),
        "var_1": var1, "cvar_1": cvar1, "var_5": var5, "cvar_5": cvar5,
        "max_drawdown": max_drawdown(r), "hit_rate": float(np.mean(r >= 0.0)),
    }


def annual_statistics(returns: np.ndarray, rf_daily: np.ndarray) -> dict[str, float]:
    """Table 4 statistics: annualised mean, mean excess return, SD, downside deviation, Sharpe, Sortino.

    Annualised SD = daily SD * sqrt(252); Sharpe = annualised mean excess return / SD;
    Sortino = annualised mean return / downside deviation.
    """
    r = np.asarray(returns, dtype=float)
    mean_ann = annualised_return(r)
    excess_ann = annualised_return(r - np.asarray(rf_daily, dtype=float))
    sd = float(r.std(ddof=1) * np.sqrt(config.DAYS_PER_YEAR))
    dd = downside_deviation(r)
    return {
        "ann_mean": mean_ann, "ann_mean_excess": excess_ann, "ann_std": sd, "ann_downside_dev": dd,
        "sharpe": excess_ann / sd, "sortino": mean_ann / dd,
    }


def performance_table(series: dict[str, np.ndarray], rf_daily: np.ndarray) -> pd.DataFrame:
    """Rows = series names, columns = daily and annual statistics."""
    rows = {name: {**daily_statistics(r), **annual_statistics(r, rf_daily)} for name, r in series.items()}
    return pd.DataFrame(rows).T
