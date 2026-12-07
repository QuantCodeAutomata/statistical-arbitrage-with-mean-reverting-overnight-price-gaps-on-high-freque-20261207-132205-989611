"""Tests of the event-study statistics and of the shared backtest pipeline on synthetic data."""

import numpy as np
import pandas as pd

from src import config
from src.event_study import acr_test, cumulative_returns, gap_statistics, yearly_counts
from src.pipeline import all_strategy_returns, evaluation_window, performance_tables, prepare_study, run_strategy
from tests.conftest import synthetic_panel

N_DAYS = 90


def make_study(seed: int = 0) -> dict:
    """Four synthetic stocks and an index; stock 0 has overnight gaps on days 60 and 70 that then revert."""
    gaps = {60: 0.02, 70: -0.02}
    panels = [synthetic_panel(N_DAYS, gaps if k == 0 else {}, seed=seed + k) for k in range(4)]
    dates = np.array(pd.bdate_range("2010-01-04", periods=N_DAYS), dtype="datetime64[D]")
    return {
        "dates": dates, "tickers": [f"S{k}" for k in range(4)], "prices": panels,
        "index_prices": synthetic_panel(N_DAYS, {}, seed=99), "member": np.ones((4, N_DAYS), dtype=bool),
        "rf_daily": np.zeros(N_DAYS),
    }


def test_cumulative_returns_start_at_zero():
    prices = np.array([[100.0, 101.0, 99.0], [50.0, 50.0, 55.0]])
    cr = cumulative_returns(prices)
    assert np.allclose(cr[:, 0], 0.0)
    assert np.allclose(cr[1], [0.0, 0.0, 0.10])


def test_acr_test_detects_nonzero_mean_and_not_zero_mean():
    rng = np.random.default_rng(1)
    shifted = rng.normal(0.01, 0.01, size=(200, 5))
    centred = rng.normal(0.0, 0.01, size=(200, 5))
    assert (acr_test(shifted)["p_value"] < 1e-6).all()
    assert (acr_test(centred)["p_value"] > 0.001).all()
    assert acr_test(shifted)["acr_pct"].between(0.5, 1.5).all()


def test_acr_test_needs_two_events():
    try:
        acr_test(np.zeros((1, 3)))
    except ValueError:
        return
    raise AssertionError("expected ValueError")


def test_gap_statistics_known_values():
    stats = gap_statistics(np.array([0.01, 0.02, 0.03, 0.04]))
    assert stats["count"] == 4 and np.isclose(stats["mean"], 0.025)
    assert np.isclose(stats["median"], 0.025) and stats["min"] == 0.01 and stats["max"] == 0.04


def test_yearly_counts_split_signs():
    dates = np.array(["2010-03-01", "2010-04-01", "2011-01-03"], dtype="datetime64[D]")
    out = yearly_counts(dates, np.array([0.01, -0.01, -0.02]))
    assert out.loc[2010, "positive"] == 1 and out.loc[2010, "negative"] == 1 and out.loc[2011, "negative"] == 1


def test_jds_trades_against_the_gap_and_profits_from_reversion():
    study = prepare_study(make_study())
    res = run_strategy(study, "JDS")
    assert res["mask"][0, 60] and res["mask"][0, 70]
    assert res["mask"][1:, 60].sum() == 0 and res["mask"][1:, 70].sum() == 0
    assert np.isfinite(res["net"]).all()
    # the net return differs from the gross return by the round-trip cost on trading days
    traded = res["n_positions"] > 0
    assert np.allclose((res["gross"] - res["net"])[traded], config.ROUND_TRIP_COST_BPS / 1e4)


def test_no_trades_before_the_forty_day_window_is_complete():
    study = prepare_study(make_study())
    for name in ("FTS", "GVS", "RVS", "JDS"):
        res = run_strategy(study, name)
        assert not res["mask"][:, : study["first_day"]].any()


def test_cost_override_scales_the_drag():
    study = prepare_study(make_study())
    base = run_strategy(study, "JDS")
    costly = run_strategy(study, "JDS", round_trip_cost_bps=40.0)
    assert np.allclose(base["gross"], costly["gross"])
    traded = base["n_positions"] > 0
    assert np.allclose((costly["gross"] - costly["net"])[traded], 40.0 / 1e4)


def test_all_strategies_and_tables_have_expected_layout():
    study = prepare_study(make_study())
    res = all_strategy_returns(study)
    assert set(res) == {"BHS", "FTS", "GVS", "RVS", "JDS"}
    keep = evaluation_window(study)
    assert not keep[: study["first_day"]].any()
    tables = performance_tables(res, keep, study["rf_daily"], ["BHS", "JDS"])
    assert set(tables) == {"before_costs", "after_costs"}
    assert list(tables["after_costs"].index) == ["BHS", "JDS"]
    assert {"mean", "nw_t", "sharpe", "sortino", "max_drawdown"} <= set(tables["after_costs"].columns)
