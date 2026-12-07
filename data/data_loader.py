"""Market-data loading: minute prices, S&P 500 constituents, liquidity ranking, risk-free rate.

Minute bars come only from the QuantX Dataloader REST API. Reference data
(grouped daily bars used to rank liquidity, treasury yields) come from Massive
REST. The S&P 500 constituent history comes from a public GitHub file
(fja05680/sp500) because neither provider serves index membership.

Run ``python -m data.data_loader --prefetch`` to download and cache the
price panels of the configured universe.
"""

import argparse
import io
import json
import os
import re
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
import requests
from dotenv import load_dotenv

from src import config

API_ROOT = "https://quantx-api.limex.pro/apis/dataloader"
MASSIVE_ROOT = "https://api.massive.com"
CONSTITUENTS_URL = (
    "https://raw.githubusercontent.com/fja05680/sp500/master/"
    "S%26P%20500%20Historical%20Components%20%26%20Changes.csv"
)
RETRY_STATUSES = {429, 502, 503, 504}
ET = "America/New_York"
OPEN_MOD = 9 * 60 + 30  # minute of day of the 9:30 bar
CLOSE_MOD = 16 * 60  # minute of day of the 16:00 bar


class DataloaderError(RuntimeError):
    """A failed Dataloader or Massive request, or a load in which nothing was returned."""


def _keys() -> tuple[str, str]:
    load_dotenv()
    dataloader_key = os.environ.get("DATALOADER_API_KEY")
    massive_key = os.environ.get("MASSIVE_API_KEY")
    if not dataloader_key or not massive_key:
        raise DataloaderError("DATALOADER_API_KEY and MASSIVE_API_KEY must be set")
    return dataloader_key, massive_key


def _request(method: str, route: str, body: dict | None = None) -> dict:
    dataloader_key, massive_key = _keys()
    headers = {"Authorization": f"Bearer {dataloader_key}"}
    if route == "/fetch-ohlcvs":
        headers["X-Massive-Api-Key"] = massive_key
    response = None
    for attempt in range(4):
        # Market data: QuantX Dataloader — https://quantx.limex.pro/
        #
        # Price history in this project is loaded through the QuantX Dataloader, a
        # research-ready market-data service available through a REST API and as an
        # MCP server for AI agents. It is built on market data from Massive
        # (https://massive.com/) and prepares every stock history for backtesting:
        #   - prices adjusted for dividends, ready for total-return research;
        #   - one continuous history when a company changes its ticker;
        #   - clean separation when a ticker has belonged to different companies;
        #   - careful corporate-action handling and fine-grained data polishing.
        #
        # Get your DATALOADER_API_KEY at https://quantx.limex.pro/ and your
        # MASSIVE_API_KEY at https://massive.com/.
        response = requests.request(method, API_ROOT + route, json=body, headers=headers, timeout=1800)
        if response.status_code not in RETRY_STATUSES or attempt == 3:
            break
        time.sleep(float(response.headers.get("Retry-After") or 10 * 2**attempt))
    if response.status_code != 200:
        try:
            error = response.json()
        except ValueError:
            error = {"error": response.text[:200]}
        raise DataloaderError(
            f"{route}: HTTP {response.status_code} {error.get('code', '')}: "
            f"{error.get('error', '')} {error.get('details', '')}"
        )
    return response.json()


def _massive_get(path: str, params: dict | None = None) -> dict:
    """GET a Massive REST endpoint with retries; returns the parsed JSON."""
    _, massive_key = _keys()
    response = None
    for attempt in range(4):
        response = requests.get(
            MASSIVE_ROOT + path, params=params, headers={"Authorization": f"Bearer {massive_key}"}, timeout=120
        )
        if response.status_code not in RETRY_STATUSES or attempt == 3:
            break
        time.sleep(float(response.headers.get("Retry-After") or 5 * 2**attempt))
    if response.status_code != 200:
        raise DataloaderError(f"Massive {path}: HTTP {response.status_code} {response.text[:200]}")
    return response.json()


# ------------------------------------------------------------------ minute panels
def _cache_dir() -> Path:
    path = Path(config.CACHE_DIR)
    path.mkdir(parents=True, exist_ok=True)
    return path


def _cache_stem(ticker: str, start: str, end: str, asof: str) -> Path:
    return _cache_dir() / f"px_{ticker.replace(':', '_')}_{start}_{end}_{asof}"


def bars_to_panel(timestamps: pd.Series, prices: pd.Series) -> tuple[np.ndarray, np.ndarray]:
    """Arrange minute bar prices into a (days x 391) panel on the 9:30-16:00 ET grid.

    ``timestamps`` are UTC bar labels, ``prices`` the price of each bar. Cells without a
    bar are NaN. Days without any regular-session bar are dropped.
    Returns (dates as datetime64[D], float32 panel).
    """
    stamps = pd.to_datetime(timestamps, utc=True).dt.tz_convert(ET)
    minute_of_day = (stamps.dt.hour * 60 + stamps.dt.minute).to_numpy()
    keep = (minute_of_day >= OPEN_MOD) & (minute_of_day <= CLOSE_MOD) & prices.notna().to_numpy()
    days = stamps.dt.tz_localize(None).dt.normalize().to_numpy()[keep]
    slot = minute_of_day[keep] - OPEN_MOD
    values = prices.to_numpy()[keep]
    unique_days, day_pos = np.unique(days, return_inverse=True)
    panel = np.full((len(unique_days), config.MINUTES_PER_DAY), np.nan, dtype=np.float32)
    panel[day_pos, slot] = values
    return unique_days.astype("datetime64[D]"), panel


def _download_open_bars(ticker: str, start: str, end: str, asof: str) -> tuple[pd.DataFrame, dict]:
    """Fetch minute bars of one ticker (open prices, dividend-adjusted) in one request."""
    body = {
        "tickers": [ticker],
        "timeframe": "1m",
        "start_date": start,
        "end_date": end,
        "source": "massive",
        "adjust_dividends": True,
        "identity_date": asof,
        "yahoo_backstop": False,
    }
    answer = _request("POST", "/fetch-ohlcvs", body)
    result = answer["result"]
    details = result.get("ticker_details") or []
    if not details or details[0].get("error"):
        raise DataloaderError(f"{ticker}: {details[0].get('error') if details else 'no ticker_details'}")
    detail = details[0]
    alias = detail.get("alias") or ticker.lower()
    if result.get("data_stored"):
        export = _request("POST", "/save-dataframe", {
            "result_id": result["result_id"], "ticker": ticker.replace(":", "_"), "dataset_name": "ohlcv",
            "timeframe": "1m", "start_date": start, "end_date": end, "file_format": "csv", "data_kind": "ohlcv",
        })
        link = _request("GET", f"/artifacts/{export['result']['artifact_id']}/download")
        csv = requests.get(link["result"]["url"], timeout=1800)  # signed link, no credentials
        csv.raise_for_status()
        frame = pd.read_csv(io.BytesIO(csv.content))
    else:
        frame = pd.DataFrame(result["ohlcv_df"]["rows"])
    for name in (f"{alias}_open", f"{ticker}_open", "open"):
        if name in frame.columns:
            bars = frame[["timestamp", name]].rename(columns={name: "open"})
            break
    else:
        raise DataloaderError(f"{ticker}: no open column in {list(frame.columns)[:6]}")
    meta = {
        "ticker": ticker,
        "data_source": detail.get("data_source"),
        "security_id": detail.get("security_id"),
        "segments": detail.get("segments"),
        "warnings": detail.get("warnings"),
        "rows": int(len(bars)),
    }
    return bars, meta


def _chunk_windows(start: str, end: str) -> list[tuple[str, str]]:
    """Calendar-year request windows; each extends 15 days into the next year for stitching."""
    first, last = pd.Timestamp(start), pd.Timestamp(end)
    windows = []
    for year in range(first.year, last.year + 1):
        lo = max(first, pd.Timestamp(year=year, month=1, day=1))
        hi = min(last, pd.Timestamp(year=year + 1, month=1, day=15))
        windows.append((lo.strftime("%Y-%m-%d"), hi.strftime("%Y-%m-%d")))
    return windows


def stitch_chunks(chunks: list[tuple[np.ndarray, np.ndarray]], starts: list[np.datetime64]) -> tuple[np.ndarray, np.ndarray]:
    """Join overlapping adjusted-price chunks into one continuous series.

    Each chunk is dividend-adjusted to its own window end, so earlier chunks differ from
    later ones by a constant factor. The factor is the median price ratio on the overlap
    days; chunk k is cut where chunk k+1 begins (``starts[k+1]``) and rescaled to the
    adjustment basis of the last chunk.
    """
    scale, parts = 1.0, []
    for k in range(len(chunks) - 1, -1, -1):
        dates, prices = chunks[k]
        if k < len(chunks) - 1:
            next_dates, next_prices = chunks[k + 1]
            common, i_this, i_next = np.intersect1d(dates, next_dates, return_indices=True)
            if len(common) == 0:
                raise DataloaderError("chunks do not overlap")
            ratio = next_prices[i_next].astype(np.float64) / prices[i_this].astype(np.float64)
            scale *= float(np.nanmedian(ratio[np.isfinite(ratio)]))
            keep = dates < starts[k + 1]
            dates, prices = dates[keep], prices[keep]
        parts.append((dates, (prices.astype(np.float64) * scale).astype(np.float32)))
    parts.reverse()
    return np.concatenate([d for d, _ in parts]), np.concatenate([p for _, p in parts], axis=0)


def _load_chunk(ticker: str, lo: str, hi: str, asof: str) -> dict | None:
    """One cached request window; None if the ticker has no data in the window."""
    stem = _cache_stem(ticker, lo, hi, asof)
    npz, meta_path = stem.with_suffix(".npz"), stem.with_suffix(".json")
    if not (npz.exists() and meta_path.exists()):
        try:
            bars, meta = _download_open_bars(ticker, lo, hi, asof)
        except DataloaderError as error:
            if "no ticker record" in str(error) or "no data" in str(error).lower():
                return None
            raise
        dates, panel = bars_to_panel(bars["timestamp"], bars["open"])
        if len(dates) == 0:
            return None
        np.savez_compressed(npz, dates=dates, prices=panel)
        meta_path.write_text(json.dumps(meta, default=str))
    loaded = np.load(npz)
    return {"dates": loaded["dates"], "prices": loaded["prices"], "meta": json.loads(meta_path.read_text())}


def load_minute_panel(
    ticker: str, start: str | None = None, end: str | None = None, asof: str | None = None
) -> dict:
    """Open-price panel (days x 391) of one ticker, cached under ``config.CACHE_DIR``.

    The price at minute t is the open of the bar labelled t, so the 9:30 value is the
    opening print and the 16:00 value the closing-auction print. Prices are split- and
    dividend-adjusted (one adjustment basis for the whole sample, see ``stitch_chunks``).
    Returns {'dates', 'prices', 'meta'}; meta holds the ticker history ('segments').
    """
    start = start or config.SAMPLE_START_RUN
    end = end or config.SAMPLE_END_RUN
    asof = asof or config.UNIVERSE_ASOF
    final = _cache_stem(ticker, start, end, asof)
    npz, meta_path = final.with_suffix(".npz"), final.with_suffix(".json")
    if not (npz.exists() and meta_path.exists()):
        windows = _chunk_windows(start, end)
        loaded = [(w, _load_chunk(ticker, *w, asof)) for w in windows]
        present = [(w, c) for w, c in loaded if c is not None]
        if not present:
            raise DataloaderError(f"{ticker}: no regular-session bars between {start} and {end}")
        starts = [np.datetime64(w[0]) for w, _ in present]
        dates, panel = stitch_chunks([(c["dates"], c["prices"]) for _, c in present], starts)
        segments: dict[str, dict] = {}
        for _, c in present:
            for seg in c["meta"].get("segments") or []:
                segments[f"{seg['ticker']}|{seg['start']}"] = seg
        first, last = str(dates[0]), str(dates[-1])
        meta = {
            "ticker": ticker,
            "data_source": sorted({c["meta"].get("data_source") for _, c in present}),
            "security_id": present[0][1]["meta"].get("security_id"),
            "warnings": [c["meta"].get("warnings") for _, c in present if c["meta"].get("warnings")],
            "segments": sorted(segments.values(), key=lambda s: s["start"]),
            "first_day": first, "last_day": last, "days": int(len(dates)),
            "empty_windows": [w for w, c in loaded if c is None],
        }
        np.savez_compressed(npz, dates=dates, prices=panel)
        meta_path.write_text(json.dumps(meta, default=str))
    out = np.load(npz)
    return {"dates": out["dates"], "prices": out["prices"], "meta": json.loads(meta_path.read_text())}


# ------------------------------------------------------------------ constituents
def _clean_ticker(raw: str) -> str:
    return re.sub(r"-\d{6}$", "", raw.strip())


def load_constituent_snapshots() -> pd.Series:
    """S&P 500 membership snapshots: Series indexed by change date, values = frozensets of tickers.

    Tickers carry the symbol they had while in the index (delisting suffix ``-YYYYMM`` removed).
    """
    path = _cache_dir() / "sp500_components.csv"
    if not path.exists():
        response = requests.get(CONSTITUENTS_URL, timeout=60)
        response.raise_for_status()
        path.write_bytes(response.content)
    frame = pd.read_csv(path, parse_dates=["date"])
    members = [frozenset(_clean_ticker(t) for t in row.split(",")) for row in frame["tickers"]]
    return pd.Series(members, index=pd.DatetimeIndex(frame["date"])).sort_index()


def constituents_asof(snapshots: pd.Series, day: str) -> frozenset:
    """Index members in force on ``day`` (last snapshot dated on or before it)."""
    pos = snapshots.index.searchsorted(pd.Timestamp(day), side="right") - 1
    if pos < 0:
        raise ValueError(f"no constituent snapshot on or before {day}")
    return snapshots.iloc[pos]


def membership_matrix(snapshots: pd.Series, dates: np.ndarray, tickers: list[str]) -> pd.DataFrame:
    """Binary constituent matrix (days x stocks): 1 if the ticker is in the index on the day."""
    index = pd.DatetimeIndex(dates)
    snap_pos = snapshots.index.searchsorted(index, side="right") - 1
    if (snap_pos < 0).any():
        raise ValueError("a sample day precedes the first constituent snapshot")
    matrix = np.zeros((len(index), len(tickers)), dtype=np.int8)
    for pos in np.unique(snap_pos):
        members = snapshots.iloc[pos]
        matrix[snap_pos == pos] = [int(t in members) for t in tickers]
    return pd.DataFrame(matrix, index=index, columns=tickers)


# ------------------------------------------------------------------ universe
def rank_universe(asof: str | None = None, window_days: int | None = None) -> pd.DataFrame:
    """S&P 500 members on ``asof`` ranked by average dollar volume over the preceding days.

    Dollar volume = volume x VWAP from Massive grouped daily bars of the last
    ``window_days`` trading days before ``asof``. Returns columns ticker, dollar_volume
    sorted descending (cached).
    """
    asof = asof or config.UNIVERSE_ASOF
    window_days = window_days or config.LIQUIDITY_WINDOW_DAYS
    path = _cache_dir() / f"rank_{asof}_{window_days}.csv"
    if path.exists():
        return pd.read_csv(path)
    members = constituents_asof(load_constituent_snapshots(), asof)
    day, collected = date.fromisoformat(asof) - timedelta(days=1), []
    while len(collected) < window_days:
        if day.weekday() < 5:
            answer = _massive_get(
                f"/v2/aggs/grouped/locale/us/market/stocks/{day.isoformat()}", {"adjusted": "true"}
            )
            if answer.get("results"):
                bars = pd.DataFrame(answer["results"])[["T", "v", "vw"]]
                bars = bars[bars["T"].isin(members)]
                collected.append(bars.set_index("T").eval("v * vw").rename(day.isoformat()))
        day -= timedelta(days=1)
    dollar_volume = pd.concat(collected, axis=1).mean(axis=1).sort_values(ascending=False)
    ranking = dollar_volume.rename("dollar_volume").rename_axis("ticker").reset_index()
    ranking.to_csv(path, index=False)
    return ranking


def risk_free_daily(dates: np.ndarray) -> pd.Series:
    """Daily risk-free rate per trading day: 3-month Treasury yield (percent p.a.) / 100 / 252."""
    path = _cache_dir() / "treasury_3m.csv"
    if not path.exists():
        rows, url_params = [], {"date.gte": config.SAMPLE_START_RUN, "date.lte": config.SAMPLE_END_RUN, "limit": 50000}
        answer = _massive_get("/fed/v1/treasury-yields", url_params)
        rows = answer["results"]
        pd.DataFrame(rows)[["date", "yield_3_month"]].to_csv(path, index=False)
    yields = pd.read_csv(path, parse_dates=["date"]).set_index("date")["yield_3_month"]
    index = pd.DatetimeIndex(dates)
    aligned = yields.reindex(yields.index.union(index)).ffill().reindex(index)
    if aligned.isna().any():
        raise DataloaderError("risk-free series does not cover the sample start")
    return aligned / 100.0 / config.DAYS_PER_YEAR


def load_universe(n: int | None = None, require_all: bool = False) -> dict[str, dict]:
    """Price panels of the top-``n`` ranked stocks (cached ones only unless ``require_all``).

    Stocks whose download has not completed or failed are skipped (unless
    ``require_all``, which downloads them). Returns {ticker: panel dict}.
    """
    n = n or config.UNIVERSE_SIZE_RUN
    ranking = rank_universe()["ticker"].tolist()[:n]
    out: dict[str, dict] = {}
    for ticker in ranking:
        stem = _cache_stem(ticker, config.SAMPLE_START_RUN, config.SAMPLE_END_RUN, config.UNIVERSE_ASOF)
        if require_all or stem.with_suffix(".npz").exists():
            out[ticker] = load_minute_panel(ticker)
    return out


def load_study_inputs(n: int | None = None, full: bool = False) -> dict:
    """Everything the experiments need, aligned on the index-proxy trading calendar.

    Stocks are the top-``n`` of the liquidity ranking whose minute panels are cached
    (run ``python -m data.data_loader --prefetch`` first); ``full`` selects the paper's universe size. Returns a dict with
    dates (D,), tickers (S,), prices (S, D, 391) float32 (NaN on days without data),
    index_prices (D, 391), member (S, D) bool, rf_daily (D,) and meta.
    """
    n = n or (config.UNIVERSE_SIZE_PAPER if full else config.UNIVERSE_SIZE_RUN)
    index_panel = load_minute_panel(config.INDEX_PROXY_TICKER)
    dates = index_panel["dates"]
    universe = load_universe(n)
    if not universe:
        raise DataloaderError("no cached stock panels; run python -m data.data_loader --prefetch")
    tickers = list(universe)
    prices = np.full((len(tickers), len(dates), config.MINUTES_PER_DAY), np.nan, dtype=np.float32)
    for i, ticker in enumerate(tickers):
        panel = universe[ticker]
        pos = np.searchsorted(dates, panel["dates"])
        ok = (pos < len(dates)) & (dates[np.minimum(pos, len(dates) - 1)] == panel["dates"])
        prices[i, pos[ok]] = panel["prices"][ok]
    member = membership_matrix(load_constituent_snapshots(), dates, tickers).to_numpy().T.astype(bool)
    return {
        "dates": dates,
        "tickers": np.array(tickers),
        "prices": prices,
        "index_prices": index_panel["prices"],
        "member": member,
        "rf_daily": risk_free_daily(dates).to_numpy(),
        "meta": {"index": index_panel["meta"], "stocks": {t: universe[t]["meta"] for t in tickers}},
    }


def prefetch(n: int, workers: int) -> None:
    """Download and cache the index proxy and the top-``n`` stocks in rank order; log failures."""
    tickers = [config.INDEX_PROXY_TICKER] + rank_universe()["ticker"].tolist()[:n]

    def one(ticker: str) -> str:
        started = time.time()
        try:
            panel = load_minute_panel(ticker)
            return f"{ticker} ok days={len(panel['dates'])} {time.time() - started:.0f}s"
        except Exception as error:  # report every failure, never hide it
            return f"{ticker} FAILED {type(error).__name__}: {str(error)[:200]}"

    with ThreadPoolExecutor(workers) as pool:
        for line in pool.map(one, tickers):
            print(line, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--prefetch", action="store_true")
    parser.add_argument("--n", type=int, default=config.UNIVERSE_SIZE_RUN)
    parser.add_argument("--workers", type=int, default=3)
    args = parser.parse_args()
    if args.prefetch:
        prefetch(args.n, args.workers)
