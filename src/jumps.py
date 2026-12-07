"""Barndorff-Nielsen and Shephard jump test with the Huang-Tauchen ratio statistic (paper Section 2).

Custom implementation of the paper's formulas: no maintained Python package provides
the ratio z-statistic on a return vector with the overnight return as last element.
"""

import numpy as np
from scipy.special import gamma
from scipy.stats import norm

from src import config

MU_1 = np.sqrt(2.0 / np.pi)  # E|N(0,1)|, Section 2.1
MU_43 = 2.0 ** (2.0 / 3.0) * gamma(7.0 / 6.0) / gamma(0.5)  # E|N(0,1)|^(4/3), Section 2.1
HT_CONSTANT = (np.pi / 2.0) ** 2 + np.pi - 5.0  # asymptotic variance constant of the ratio statistic


def critical_value(significance: float | None = None) -> float:
    """Right-sided critical value of the standard normal (3.0902 at the 0.1 percent level)."""
    significance = config.BNS_SIGNIFICANCE if significance is None else significance
    if not 0.0 < significance < 1.0:
        raise ValueError("significance must lie in (0, 1)")
    return float(norm.ppf(1.0 - significance))


def realized_measures(returns: np.ndarray) -> dict[str, np.ndarray]:
    """Realized variance, bipower variation and tripower quarticity along the last axis.

    ``returns`` has shape (..., M) with M >= 3 and chronological order.
    RV = sum r_j^2; BPV = mu_1^-2 sum_{j=1}^{M-1} |r_j||r_{j+1}|;
    TP = M mu_{4/3}^-3 M/(M-2) sum_{j=3}^{M} |r_j|^{4/3}|r_{j-1}|^{4/3}|r_{j-2}|^{4/3}.
    """
    r = np.asarray(returns, dtype=np.float64)
    m = r.shape[-1]
    if m < 3:
        raise ValueError("at least 3 returns are required")
    a = np.abs(r)
    rv = np.sum(r**2, axis=-1)
    bpv = MU_1**-2 * np.sum(a[..., 1:] * a[..., :-1], axis=-1)
    a43 = a ** (4.0 / 3.0)
    tp = m * MU_43**-3 * (m / (m - 2.0)) * np.sum(a43[..., 2:] * a43[..., 1:-1] * a43[..., :-2], axis=-1)
    return {"rv": rv, "bpv": bpv, "tp": tp}


def bns_statistic(returns: np.ndarray) -> dict[str, np.ndarray]:
    """Huang-Tauchen ratio z-statistic and Andersen et al. (2010) jump timing.

    Z = ((RV-BPV)/RV) / sqrt(HT_CONSTANT (1/M) max(1, TP/BPV^2)).
    Returns z (NaN where RV or BPV is not positive or any return is NaN), the index of
    the largest absolute return (``argmax``), whether it is the last (overnight) element
    (``overnight_max``) and the signed jump size sign(r*) sqrt(max(RV-BPV, 0)).
    """
    r = np.asarray(returns, dtype=np.float64)
    m = r.shape[-1]
    measures = realized_measures(r)
    rv, bpv, tp = measures["rv"], measures["bpv"], measures["tp"]
    ok = np.isfinite(rv) & (rv > 0) & np.isfinite(bpv) & (bpv > 0) & np.isfinite(tp)
    with np.errstate(divide="ignore", invalid="ignore"):
        ratio_adj = np.maximum(1.0, tp / bpv**2)
        z = ((rv - bpv) / rv) / np.sqrt(HT_CONSTANT * (1.0 / m) * ratio_adj)
    z = np.where(ok, z, np.nan)
    abs_r = np.where(np.isfinite(r), np.abs(r), -np.inf)
    argmax = np.argmax(abs_r, axis=-1)
    last = np.take_along_axis(r, argmax[..., None], axis=-1)[..., 0]
    jump = np.sign(last) * np.sqrt(np.maximum(rv - bpv, 0.0))
    return {"z": z, "argmax": argmax, "overnight_max": argmax == m - 1, "jump": jump}


def overnight_gap_flag(z: np.ndarray, overnight_max: np.ndarray, significance: float | None = None) -> np.ndarray:
    """Event/selection flag: the null of no jumps is rejected AND the jump is the overnight return."""
    with np.errstate(invalid="ignore"):
        return (z > critical_value(significance)) & overnight_max
