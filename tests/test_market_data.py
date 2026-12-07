"""Checks of the data path and of the formation step on a reduced slice of real minute bars."""

import numpy as np
import pytest

from src import config
from src.formation import fill_within_day, stock_formation

pytestmark = pytest.mark.market_data


def test_panels_have_391_minutes_and_positive_prices(market_slice):
    for panel in market_slice.values():
        prices = panel["prices"]
        assert prices.shape[1] == config.MINUTES_PER_DAY
        assert prices.shape[0] > 55
        assert np.nanmin(prices) > 0
        assert np.isfinite(prices[:, 0]).mean() > 0.95


def test_overnight_gap_uses_previous_close_and_current_open(market_slice):
    prices = fill_within_day(market_slice["AAPL"]["prices"])
    form = stock_formation(prices)
    expected = prices[1:, 0] / prices[:-1, -1] - 1.0
    np.testing.assert_allclose(form["gap"][1:], expected, rtol=1e-9, equal_nan=True)
    assert np.isnan(form["gap"][0])


def test_jump_statistic_is_finite_and_formation_has_no_lookahead(market_slice):
    prices = market_slice["AAPL"]["prices"].copy()
    base = stock_formation(prices)
    assert np.isfinite(base["z"][1:]).sum() > 50
    changed = prices.copy()
    changed[-1, 1:] *= 1.05  # alter the last day after its open
    after = stock_formation(changed)
    np.testing.assert_allclose(after["z"][-1], base["z"][-1])
    np.testing.assert_allclose(after["gap"][-1], base["gap"][-1])
