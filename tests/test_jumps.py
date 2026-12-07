import numpy as np
from scipy.stats import norm

from src import config
from src.formation import return_vectors, stock_formation
from src.jumps import HT_CONSTANT, bns_statistic, critical_value, realized_measures


def test_critical_value_matches_normal_quantile():
    assert abs(critical_value() - 3.0902) < 1e-3
    assert abs(critical_value(0.05) - norm.ppf(0.95)) < 1e-12


def test_constants():
    assert abs(HT_CONSTANT - 0.6090) < 1e-3


def test_gaussian_returns_rarely_rejected():
    rng = np.random.default_rng(1)
    z = bns_statistic(rng.normal(0, 1e-3, (2000, 391)))["z"]
    assert np.mean(z > critical_value()) < 0.02


def test_overnight_jump_detected_and_timed():
    rng = np.random.default_rng(2)
    r = rng.normal(0, 1e-3, (50, 391))
    r[:, -1] = 0.02
    res = bns_statistic(r)
    assert np.all(res["z"] > critical_value())
    assert res["overnight_max"].all()
    r2 = rng.normal(0, 1e-3, (50, 391))
    r2[:, 100] = 0.02
    res2 = bns_statistic(r2)
    assert not res2["overnight_max"].any()


def test_realized_measures_known_values():
    r = np.full((1, 391), 0.001)
    m = realized_measures(r)
    assert np.isclose(m["rv"][0], 391e-6)
    assert np.isclose(m["bpv"][0], np.pi / 2 * 390e-6)


def test_return_vector_layout(gap_panel):
    vec = return_vectors(gap_panel)
    assert np.isnan(vec[0]).all()
    logp = np.log(gap_panel)
    assert np.isclose(vec[45, -1], logp[45, 0] - logp[44, -1])
    assert np.isclose(vec[45, 0], logp[44, 1] - logp[44, 0])
    assert vec[45, -1] > 0.019


def test_formation_flags_only_gap_days(gap_panel):
    form = stock_formation(gap_panel)
    hit = (form["z"] > critical_value()) & form["overnight_max"]
    assert hit[45] and hit[50]
    assert hit.sum() <= 4
    assert form["gap"][45] > 0 > form["gap"][50]


def test_formation_has_no_lookahead(gap_panel):
    full = stock_formation(gap_panel)
    cut = stock_formation(gap_panel[:48])
    for key in ("z", "gap", "vol", "cross"):
        np.testing.assert_allclose(full[key][:47], cut[key][:47], equal_nan=True)
