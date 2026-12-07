"""All experiment parameters (module-level variables).

Paper: "Statistical Arbitrage with Mean-Reverting Overnight Price Gaps on
High-Frequency Data of the S&P 500".
"""

# ---------------------------------------------------------------- data / sample
SAMPLE_START_PAPER = "1998-01-01"  # first day of the paper's sample (Sections 3-4)
SAMPLE_END_PAPER = "2015-12-31"  # last day of the paper's sample (Sections 3-4)
SAMPLE_START_RUN = "2004-01-01"  # first day of the executed sample (minute bars are served from September 2003 only)
SAMPLE_END_RUN = "2015-12-31"  # last day of the executed sample
UNIVERSE_ASOF = "2004-01-02"  # as-of date of the stock universe / identity date of tickers (first executed sample day)
UNIVERSE_SIZE_PAPER = 984  # stocks ever in the S&P 500 over 1998-2015 (Section 4.1)
UNIVERSE_SIZE_RUN = 100  # top-N S&P 500 members at UNIVERSE_ASOF by average dollar volume (reduced to fit the download time limit)
SENSITIVITY_UNIVERSE_SIZES = [10, 20, 40, 70, 100]  # liquidity-ranked universe sizes of the JDS sensitivity check (not in the paper)
LIQUIDITY_WINDOW_DAYS = 20  # trading days before UNIVERSE_ASOF used to rank dollar volume (not specified in the paper)
INDEX_PROXY_TICKER = "SPY"  # ETF tracking the S&P 500 (the cash index is not entitled)
MINUTES_PER_DAY = 391  # price points per day, 9:30-16:00 ET inclusive (Section 3)
OPEN_MINUTE = "09:30"  # market open (ET)
CLOSE_MINUTE = "16:00"  # market close (ET)
DAYS_PER_YEAR = 252  # annualisation factor (Section 5)
CACHE_DIR = "/tmp/qa_cache"  # on-disk cache of price panels, outside the repository
RESULTS_DIR = "results"  # output directory for tables and figures

# ---------------------------------------------------------------- jump test (Section 2)
BNS_SIGNIFICANCE = 0.001  # significance level of the right-sided BNS test (Section 2.1, 0.1 percent)
TOP_N_STOCKS = 10  # stocks transferred to the trading period per day (Section 4.2)

# ---------------------------------------------------------------- trading (Section 4.3)
TARGET_MINUTES = 120  # minutes after the open at which positions are reversed (Section 4.3)
HALF_TURN_COST_BPS = 5.0  # transaction cost per share per half-turn, basis points (Section 4.3)
ROUND_TRIP_COST_BPS = 20.0  # round trip per (stock + index) pair = 4 half-turns (Section 5.3)
FTS_THRESHOLD = 0.002  # fixed threshold on the absolute overnight change, 0.20 percent (Section 4.3)
VOL_WINDOW_DAYS = 40  # window of overnight returns for GVS / RVS (Section 4.3)

# ---------------------------------------------------------------- exp_1 event study (Section 3)
ACR_SIGNIFICANCE = 0.10  # significance level for ACR shading (Table A1, Figure 3)
HISTOGRAM_BIN_PERCENT = 0.1  # histogram bin width of gap sizes, percent (Figure 1)

# ---------------------------------------------------------------- exp_4 sub-periods (Section 5.2)
SUBPERIODS = [("2004-01-01", "2006-12-31"), ("2007-01-01", "2009-12-31"), ("2010-01-01", "2015-12-31")]  # executed sub-periods (paper: Mar 1998-2006, 2007-2009, 2010-2015)
WINDOWS_3Y = [("2004-01-01", "2006-12-31"), ("2007-01-01", "2009-12-31"), ("2010-01-01", "2012-12-31"), ("2013-01-01", "2015-12-31")]  # 3-year windows of Table A2 covered by the executed sample

# ---------------------------------------------------------------- exp_5 robustness (Section 5.3)
TARGET_TIMES_TABLE5 = [20, 40, 60, 80, 100, 120, 140, 160, 180, 200, 220]  # Table 5 target times, minutes
TARGET_TIMES_TABLE6 = [5, 35, 65, 95]  # Table 6 target times, minutes
BREAKEVEN_GRID_BPS = [0, 2.5, 5, 7.5, 10, 12.5, 15, 17.5, 20, 25, 30, 35, 40, 45, 50, 60, 70, 80]  # round-trip cost grid for the breakeven search, bps (the paper reports 35-40)
