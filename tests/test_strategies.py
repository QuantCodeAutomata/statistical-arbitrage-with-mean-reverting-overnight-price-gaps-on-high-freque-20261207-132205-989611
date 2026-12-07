import numpy as np

from src import config
from src.performance import annual_statistics, daily_statistics, max_drawdown, newey_west_t, var_cvar
from src.pipeline import prepare_study, run_strategy
from src.strategies import daily_returns, pair_returns, scores, select_top
from tests.conftest import synthetic_panel


def make_inputs(days: int = 70, stocks: int = 12) -> dict:
    gaps = {45: 0.03, 50: -0.03}
    panels = [synthetic_panel(days, {d: g * (1 + 0.1 * s) for d, g in gaps.items()}, seed=s) for s in range(stocks)]
    index = synthetic_panel(days, {}, seed=99)
    return {
        "dates": np.datetime64("2010-01-04") + np.arange(days),
        "tickers": np.array([f"S{i}" for i in range(stocks)]),
        "prices": np.stack(panels).astype(np.float32),
        "index_prices": index.astype(np.float32),
        "member": np.ones((stocks, days), dtype=bool),
        "rf_daily": np.zeros(days),
    }


def test_select_top_picks_highest_and_respects_nan():
    score = np.array([[1.0, np.nan], [5.0, np.nan], [3.0, 2.0], [np.nan, 1.0]])
    mask = select_top(score, top_n=2)
    assert mask[:, 0].tolist() == [False, True, True, False]
    assert mask[:, 1].tolist() == [False, False, True, True]
    assert select_top(np.full((4, 2), np.nan), 2).sum() == 0


def test_pair_return_direction_and_hedge():
    prices = np.full((1, 2, 391), 100.0)
    prices[0, 0, 120] = 101.0
    prices[0, 1, 120] = 101.0
    index = np.full((2, 391), 100.0)
    index[:, 120] = 100.5
    gap = np.array([[0.01, -0.01]])
    pr = pair_returns(prices, index, gap, 120)
    assert np.isclose(pr[0, 0], -(0.01 - 0.005))  # short after a positive gap
    assert np.isclose(pr[0, 1], 0.01 - 0.005)  # long after a negative gap


def test_costs_are_20bps_per_active_day():
    mask = np.array([[True, False], [True, False]])
    pairs = np.array([[0.01, 0.0], [0.03, 0.0]])
    res = daily_returns(mask, pairs)
    assert np.isclose(res["gross"][0], 0.02) and np.isclose(res["net"][0], 0.02 - 0.0020)
    assert res["gross"][1] == 0.0 and res["net"][1] == 0.0


def test_jds_selects_gap_days_and_trades_against_gap():
    study = prepare_study(make_inputs())
    res = run_strategy(study, "JDS")
    assert res["mask"][:, 45].sum() > 0 and res["mask"][:, 50].sum() > 0
    assert res["mask"][:, :study["first_day"]].sum() == 0
    assert res["mask"].sum(axis=0).max() <= config.TOP_N_STOCKS


def test_fts_threshold_filter():
    study = prepare_study(make_inputs())
    sc = scores("FTS", study["form"], study["eligible"])
    finite = np.isfinite(sc)
    assert np.all(np.abs(study["form"]["gap"][finite]) >= config.FTS_THRESHOLD)


def test_rvs_and_gvs_use_only_past_overnight_returns():
    inputs = make_inputs()
    base = prepare_study(inputs)
    inputs["prices"][:, 60:, :] *= 1.5
    changed = prepare_study(inputs)
    np.testing.assert_allclose(base["form"]["vol"][:, :60], changed["form"]["vol"][:, :60], equal_nan=True)
    np.testing.assert_allclose(base["form"]["cross"][:, :60], changed["form"]["cross"][:, :60], equal_nan=True)


def test_rvs_rank_prefers_high_vol_and_high_crossings():
    form = {"vol": np.array([[0.3], [0.2], [0.1]]), "cross": np.array([[10.0], [10.0], [1.0]])}
    sc = scores("RVS", form, np.ones((3, 1), dtype=bool))
    assert sc[0, 0] > sc[1, 0] > sc[2, 0]


def test_performance_metrics_known_values():
    r = np.array([0.01, -0.01, 0.02, -0.005, 0.0])
    assert np.isclose(max_drawdown(np.array([0.1, -0.5, 0.1])), 0.5)
    var, cvar = var_cvar(np.arange(-100, 100) / 1000, 0.05)
    assert cvar <= var < 0
    stats = daily_statistics(r)
    assert stats["hit_rate"] == 0.6 and stats["min"] == -0.01
    ann = annual_statistics(r, np.zeros(5))
    assert np.isclose(ann["ann_std"], r.std(ddof=1) * np.sqrt(252))
    assert np.isclose(ann["sharpe"], ann["ann_mean"] / ann["ann_std"])


def test_newey_west_t_matches_iid_t_for_white_noise():
    r = np.random.default_rng(0).normal(0.001, 0.01, 4000)
    assert abs(newey_west_t(r) - r.mean() / (r.std(ddof=1) / np.sqrt(len(r)))) < 0.3
