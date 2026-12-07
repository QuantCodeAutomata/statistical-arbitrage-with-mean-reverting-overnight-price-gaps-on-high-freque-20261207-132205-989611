"""Shared fixtures: synthetic minute-price panels with known properties."""

import numpy as np
import pytest

from src import config as cfg


def pytest_configure(config):
    config.addinivalue_line("markers", "market_data: test needing live market data (skipped without API keys)")


def synthetic_panel(days: int, gap_days: dict[int, float], seed: int = 0, sigma: float = 2e-4) -> np.ndarray:
    """(days, 391) log-random-walk prices; ``gap_days`` maps day -> overnight log jump."""
    rng = np.random.default_rng(seed)
    prices = np.empty((days, cfg.MINUTES_PER_DAY))
    level = 0.0
    for d in range(days):
        level += gap_days.get(d, rng.normal(0, sigma * 3))
        steps = rng.normal(0, sigma, cfg.MINUTES_PER_DAY - 1)
        path = level + np.concatenate([[0.0], np.cumsum(steps)])
        prices[d] = 100.0 * np.exp(path)
        level = path[-1]
    return prices


@pytest.fixture(scope="session")
def gap_panel() -> np.ndarray:
    return synthetic_panel(60, {45: 0.02, 50: -0.02})


@pytest.fixture(scope="session")
def market_slice(request) -> dict[str, dict]:
    """Minute panels of two liquid stocks for Q1 2015, loaded once through data/data_loader.py (cached on disk)."""
    import os

    from dotenv import load_dotenv

    load_dotenv()
    if not os.environ.get("DATALOADER_API_KEY"):
        pytest.skip("DATALOADER_API_KEY not set")
    from data.data_loader import load_minute_panel

    return {t: load_minute_panel(t, "2015-01-02", "2015-03-31", "2015-03-31") for t in ("AAPL", "SPY")}
