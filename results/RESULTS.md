# Results

**Paper:** *Statistical Arbitrage with Mean-Reverting Overnight Price Gaps on High-Frequency Data of the S&P 500* (Endres and Stübinger).

All numbers below were read from the files saved in `results/` by the final run. Verdict rule: *reproduced* = same sign and within 10% of the paper's value (or within the paper's stated range/qualitative result); *not reproduced* = opposite sign or more than 50% away; otherwise *partially reproduced*.

**Executed configuration (all experiments).** Sample 2004-01-02 to 2015-12-31 (3021 trading days) instead of January 1998 - December 2015; the 100 most liquid S&P 500 members as of 2004-01-02 instead of the 984 stocks ever in the index, of which 78 could be loaded and are traded; the S&P 500 index is proxied by the ETF SPY. See "Deviations from the paper". Because sample, universe and data vendor differ from the paper, all comparisons are indicative.

## Event Study of the S&P 500 Index: Detecting Overnight Price Gaps with the BNS Jump Test and Testing Post-Gap Mean Reversion

Setup: daily BNS test (Huang-Tauchen ratio statistic, 0.1 percent level, M = 391 log returns, Andersen et al. timing) on SPY minute prices; an event day is a day whose largest absolute return is the overnight return; ACR and two-sided t-tests for minutes 0-390. Reproduces Table 1, Figures 1-3 and Table A1 (files `exp1_table1_gap_statistics.csv`, `exp1_yearly_gap_counts.csv`, `exp1_acr_positive.csv`, `exp1_acr_negative.csv`, `exp1_acr_summary.csv`, `exp1_fig1_gap_histogram.png`, `exp1_fig2_yearly_counts.png`, `exp1_fig3_acr.png`).

| Table 1 statistic | Paper positive | Run positive | Verdict | Paper negative | Run negative | Verdict |
|---|---|---|---|---|---|---|
| mean | 0.006 | 0.0060 | reproduced | -0.0067 | -0.0067 | reproduced |
| min | 0.0003 | 0.0010 | not reproduced | -0.0764 | -0.0767 | reproduced |
| median | 0.0045 | 0.0045 | reproduced | -0.0049 | -0.0047 | reproduced |
| max | 0.0602 | 0.0587 | reproduced | -0.0005 | -0.0008 | not reproduced |
| std | 0.0053 | 0.0052 | reproduced | 0.0063 | 0.0066 | reproduced |
| skewness | 3.2771 | 3.5247 | reproduced | -3.8289 | -3.7814 | reproduced |
| kurtosis | 20.8453 | 23.4335 | partially reproduced | 29.31 | 28.0489 | reproduced |
| count | 1154 | 922 | not comparable (shorter sample) | 974 | 760 | not comparable (shorter sample) |

Event days: 1682 of 3021 (55.7%) against 2128 of 4527 (47.0%) in the paper; positive/negative ratio 1.21 against 1.18.

| ACR metric (Table A1, Figure 3) | Paper | Run | Verdict |
|---|---|---|---|
| Positive gaps: minimum ACR (percent) | -0.0316 at 105 min | -0.0274 at 42 min | partially reproduced (value); timing differs |
| Positive gaps: ACR at the close (percent) | +0.0236 | 0.0468 | not reproduced |
| Negative gaps: maximum ACR (percent) | +0.0463 at about 90 min | 0.0492 at 59 min | reproduced (value); timing differs |
| Negative gaps: ACR at the close (percent) | -0.0052 | -0.0109 | not reproduced |
| Share of minutes before 115 significant at 10%, positive gaps | most | 25.4% | not reproduced |
| Share of minutes before 115 significant at 10%, negative gaps | most | 74.6% | reproduced |
| Share of minutes after 115 significant at 10%, both groups | none | 0.0% / 0.0% | reproduced |
| Positive gaps: p-value at 5 / 35 / 65 / 95 min (all above 10% in the paper) | > 0.10 | 0.314 / 0.151 / 0.207 / 0.312 | reproduced |

The brief continuation followed by a reversal after negative gaps, with the ACR peak within the first hour and a half and no significance after 115 minutes, is reproduced; for positive gaps the pattern is weaker and few minutes are significant. The 120-minute target time is supported for negative gaps and only partly for positive gaps.

## Backtesting the Jump-Diffusion Statistical Arbitrage Strategy (JDS) on S&P 500 Constituents

Files: `exp2_jds_before_costs.csv`, `exp2_jds_after_costs.csv`, `exp2_jds_diagnostics.csv`, `exp2_universe_sensitivity.csv`. Evaluation window 2004-03-03 to 2015-12-31 (2980 days); on average 9.84 positions per traded day, 10 positions on 2793 days. Metric-by-metric comparison with Tables 3-4:

### JDS before costs (Table 3-4)
| Metric | Paper | This run | Verdict |
|---|---|---|---|
| mean | 0.0036 | 0.0013 | not reproduced |
| nw_t | 16.4912 | 13.0323 | partially reproduced |
| std | 0.0129 | 0.0053 | not reproduced |
| skewness | 2.7078 | 0.9054 | not reproduced |
| kurtosis | 29.7136 | 19.1625 | partially reproduced |
| var_1 | -0.0255 | -0.0112 | not reproduced |
| cvar_1 | -0.0346 | -0.0171 | not reproduced |
| max_drawdown | 0.2707 | 0.0718 | not reproduced |
| hit_rate | 0.6715 | 0.6232 | reproduced |
| ann_mean | 1.4472 | 0.3845 | not reproduced |
| ann_std | 0.2045 | 0.0846 | not reproduced |
| sharpe | 6.8392 | 4.3307 | partially reproduced |
| sortino | 15.2388 | 8.2367 | partially reproduced |

### JDS after costs (Table 3-4)
| Metric | Paper | This run | Verdict |
|---|---|---|---|
| mean | 0.0017 | -0.0007 | not reproduced |
| nw_t | 7.887 | -7.1428 | not reproduced |
| std | 0.0128 | 0.0053 | not reproduced |
| skewness | 2.699 | 0.9054 | not reproduced |
| kurtosis | 29.8425 | 19.1625 | partially reproduced |
| var_1 | -0.0275 | -0.0132 | not reproduced |
| cvar_1 | -0.0365 | -0.0191 | partially reproduced |
| max_drawdown | 0.6817 | 0.8962 | partially reproduced |
| hit_rate | 0.5841 | 0.4037 | partially reproduced |
| ann_mean | 0.5147 | -0.1635 | not reproduced |
| ann_std | 0.2037 | 0.0846 | not reproduced |
| sharpe | 2.3781 | -2.0637 | not reproduced |
| sortino | 4.7587 | -2.6311 | not reproduced |


Before costs, JDS earns a significant positive daily mean (0.0013, Newey-West t = 13.0) but about a third of the paper's size, with a much lower standard deviation, skewness and drawdown. After the 20 bps round-trip cost the mean is -0.0007, so the paper's headline result (51.47 percent p.a., Sharpe 2.38) is **not reproduced** (run: -0.1635 p.a., Sharpe -2.06).

Localization: the daily gross mean rises monotonically with the size of the liquidity-ranked universe (`exp2_universe_sensitivity.csv`):

| Ranked top-N | Universe loaded | Mean positions per day | Daily mean before costs | Daily mean after costs |
|---|---|---|---|---|
| 10 | 9 | 3.70 | 0.00066 | -0.00123 |
| 20 | 19 | 6.53 | 0.00088 | -0.00110 |
| 40 | 34 | 8.48 | 0.00100 | -0.00100 |
| 70 | 57 | 9.53 | 0.00124 | -0.00076 |
| 100 | 78 | 9.84 | 0.00129 | -0.00071 |

Results at five universe sizes move toward the paper's 0.0036 as the universe grows, so the small universe is a contributing cause; the paper's roughly 500 constituents per day were not run, and whether they close the gap, and the effects of the different sample period and data vendor, were not isolated. The index-hedge construction is not specified in the paper; the equal-notional pair hedge was used and alternatives were not evaluated in the final run.

## Benchmark Strategies on S&P 500 Constituents: Buy-and-Hold (BHS), Fixed Threshold (FTS), General Volatility (GVS), and Reverting Volatility (RVS)

Files: `exp3_benchmarks_before_costs.csv`, `exp3_benchmarks_after_costs.csv`. BHS is SPY over the executed sample (paper: the S&P 500 index over 1998-2015), so it is not like-for-like.

### FTS before costs
| Metric | Paper | This run | Verdict |
|---|---|---|---|
| mean | 0.0017 | 0.0015 | reproduced |
| nw_t | 17.9433 | 11.4269 | partially reproduced |
| ann_mean | 0.5456 | 0.4758 | partially reproduced |
| sharpe | 5.2312 | 3.9543 | partially reproduced |
| sortino | 11.138 | 7.6035 | partially reproduced |
| max_drawdown | 0.0667 | 0.1167 | not reproduced |
| hit_rate | 0.6327 | 0.6023 | reproduced |

### GVS before costs
| Metric | Paper | This run | Verdict |
|---|---|---|---|
| mean | 0.0019 | 0.0011 | partially reproduced |
| nw_t | 15.8454 | 8.1447 | partially reproduced |
| ann_mean | 0.5874 | 0.3126 | partially reproduced |
| sharpe | 4.5598 | 2.5126 | partially reproduced |
| sortino | 9.2757 | 4.5070 | not reproduced |
| max_drawdown | 0.086 | 0.1478 | not reproduced |
| hit_rate | 0.62 | 0.5779 | reproduced |

### RVS before costs
| Metric | Paper | This run | Verdict |
|---|---|---|---|
| mean | 0.0033 | 0.0009 | not reproduced |
| nw_t | 23.0251 | 8.4067 | not reproduced |
| ann_mean | 1.2959 | 0.2441 | not reproduced |
| sharpe | 8.7339 | 2.5550 | not reproduced |
| sortino | 18.6058 | 4.6209 | not reproduced |
| max_drawdown | 0.1012 | 0.1247 | partially reproduced |
| hit_rate | 0.6782 | 0.5695 | partially reproduced |

### FTS after costs
| Metric | Paper | This run | Verdict |
|---|---|---|---|
| mean | -0.0003 | -0.0005 | not reproduced |
| nw_t | -2.5816 | -3.3580 | partially reproduced |
| ann_mean | -0.0659 | -0.1082 | not reproduced |
| sharpe | -0.8592 | -1.0395 | partially reproduced |
| sortino | -1.0315 | -1.3922 | partially reproduced |
| max_drawdown | 0.8784 | 0.8801 | reproduced |
| hit_rate | 0.4179 | 0.4356 | reproduced |

### GVS after costs
| Metric | Paper | This run | Verdict |
|---|---|---|---|
| mean | -0.0001 | -0.0009 | not reproduced |
| nw_t | -1.1504 | -6.9371 | not reproduced |
| ann_mean | -0.0407 | -0.2070 | not reproduced |
| sharpe | -0.4904 | -1.8504 | not reproduced |
| sortino | -0.5229 | -2.4648 | not reproduced |
| max_drawdown | 0.8947 | 0.9408 | reproduced |
| hit_rate | 0.4288 | 0.3849 | partially reproduced |

### RVS after costs
| Metric | Paper | This run | Verdict |
|---|---|---|---|
| mean | 0.0013 | -0.0011 | not reproduced |
| nw_t | 9.2534 | -10.9858 | not reproduced |
| ann_mean | 0.3885 | -0.2485 | not reproduced |
| sharpe | 2.5211 | -2.9004 | not reproduced |
| sortino | 4.6719 | -3.5717 | not reproduced |
| max_drawdown | 0.5991 | 0.9677 | not reproduced |
| hit_rate | 0.5592 | 0.3738 | partially reproduced |

### BHS after costs
| Metric | Paper | This run | Verdict |
|---|---|---|---|
| mean | 0.0002 | 0.0003 | not reproduced |
| nw_t | 0.8617 | 1.6181 | not reproduced |
| ann_mean | 0.0181 | 0.0899 | not reproduced |
| sharpe | -0.011 | 0.3945 | not reproduced |
| sortino | 0.1256 | 0.6603 | not reproduced |
| max_drawdown | 0.6433 | 0.5520 | partially reproduced |
| hit_rate | 0.5313 | 0.5480 | reproduced |



Daily mean before costs: FTS 0.0015, GVS 0.0011, RVS 0.0009 (paper 0.0017, 0.0019, 0.0033); after costs: FTS -0.0005, GVS -0.0009, RVS -0.0011 (paper -0.0003, -0.0001, 0.0013). The paper's ordering with RVS best does not hold here (RVS is the lowest of the three before costs), and RVS does not survive costs, so the paper's central benchmark result (RVS 38.85 percent p.a. after costs) is **not reproduced**; FTS and GVS negative after costs is reproduced in sign. The cost drag equals 20 bps per day for every strategy, as in the paper.

## Sub-Period Stability Analysis: Development of a 1 USD Investment for BHS, FTS, GVS, RVS, and JDS

Files: `exp4_fig4_growth.png`, `exp4_growth_of_1usd.csv`, `exp4_table_a2_windows.csv`. The executed sample starts in 2004, so the paper's first sub-period (March 1998 - December 2006) and the windows 1998-2000 and 2001-2003 are replaced by 2004-2006 and cannot be compared. Terminal value of 1 USD after costs, with the paper's approximate Figure 4 end points:

| Sub-period | BHS (paper) | FTS (paper) | GVS (paper) | RVS (paper) | JDS (paper) |
|---|---|---|---|---|---|
| 2004-01-01/2006-12-31 | 1.28 (1) | 0.72 (0) | 0.51 (1) | 0.48 (28) | 0.74 (2) |
| 2007-01-01/2009-12-31 | 0.84 (0.68) | 1.92 (1) | 1.23 (2) | 0.87 (10) | 1.08 (70) |
| 2010-01-01/2015-12-31 | 2.07 (1.68) | 0.17 (0.1) | 0.09 (0.2) | 0.08 (1.0) | 0.15 (4.8) |

(The first paper row is the end of the 1998-2006 sub-period, which is not the same window as the executed 2004-2006.) The claims that JDS and RVS grow strongly in 2007-2009 and that JDS reaches about 5 USD in 2010-2015 are **not reproduced**: after costs both strategies end below 1.1 USD in every executed sub-period. The decline of FTS and GVS after 2010 is reproduced in direction. Table A2 annualized after-cost mean returns:

### Table A2, annualized mean return after costs
| Strategy | Window | Paper | This run | Verdict |
|---|---|---|---|---|
| JDS | 2004-01-01/2006-12-31 | 0.4035 | -0.1008 | not reproduced |
| JDS | 2007-01-01/2009-12-31 | 3.1502 | 0.0343 | not reproduced |
| JDS | 2010-01-01/2012-12-31 | 0.0215 | -0.3026 | not reproduced |
| JDS | 2013-01-01/2015-12-31 | 0.6838 | -0.2425 | not reproduced |
| RVS | 2007-01-01/2009-12-31 | 1.172 | -0.0370 | not reproduced |
| RVS | 2010-01-01/2012-12-31 | -0.1789 | -0.3609 | not reproduced |
| RVS | 2013-01-01/2015-12-31 | 0.2272 | -0.3294 | not reproduced |
| FTS | 2007-01-01/2009-12-31 | 0.2735 | 0.2623 | reproduced |
| GVS | 2007-01-01/2009-12-31 | 0.3701 | 0.0912 | not reproduced |


## Robustness Checks: Target-Time Sensitivity, Breakeven Transaction Costs, and the Intraday Index Benchmark

Files: `exp5_table5_target_times.csv`, `exp5_table6_target_times.csv`, `exp5_breakeven_costs.csv`, `exp5_benchmark_and_breakeven.csv`. The target-time sweep re-uses the same daily selections and changes only the exit minute.

### Target-time sweep, annualized return after costs (Tables 5-6)
| Strategy | Minutes | Paper | This run | Verdict |
|---|---|---|---|---|
| JDS | 5 | 0.3174 | -0.1664 | not reproduced |
| JDS | 20 | 0.6261 | -0.1298 | not reproduced |
| JDS | 35 | 0.6134 | -0.1420 | not reproduced |
| JDS | 40 | 0.6104 | -0.1443 | not reproduced |
| JDS | 60 | 0.6068 | -0.1548 | not reproduced |
| JDS | 65 | 0.5956 | -0.1499 | not reproduced |
| JDS | 80 | 0.5628 | -0.1574 | not reproduced |
| JDS | 95 | 0.5589 | -0.1571 | not reproduced |
| JDS | 100 | 0.5634 | -0.1591 | not reproduced |
| JDS | 120 | 0.5147 | -0.1635 | not reproduced |
| JDS | 140 | 0.5241 | -0.1630 | not reproduced |
| JDS | 160 | 0.5229 | -0.1655 | not reproduced |
| JDS | 180 | 0.5061 | -0.1717 | not reproduced |
| JDS | 200 | 0.4965 | -0.1752 | not reproduced |
| JDS | 220 | 0.5014 | -0.1724 | not reproduced |
| FTS | 5 | -0.2015 | -0.1897 | reproduced |
| FTS | 20 | -0.0937 | -0.0935 | reproduced |
| FTS | 35 | -0.0795 | -0.0912 | partially reproduced |
| FTS | 40 | -0.0918 | -0.0918 | reproduced |
| FTS | 120 | -0.0659 | -0.1082 | not reproduced |
| FTS | 220 | -0.0836 | -0.1024 | partially reproduced |
| GVS | 5 | -0.2432 | -0.3270 | partially reproduced |
| GVS | 20 | -0.097 | -0.2312 | not reproduced |
| GVS | 35 | -0.0725 | -0.2081 | not reproduced |
| GVS | 40 | -0.0704 | -0.2052 | not reproduced |
| GVS | 120 | -0.0407 | -0.2070 | not reproduced |
| GVS | 220 | -0.0428 | -0.1975 | not reproduced |
| RVS | 5 | 0.2327 | -0.3411 | not reproduced |
| RVS | 20 | 0.4638 | -0.2705 | not reproduced |
| RVS | 35 | 0.4531 | -0.2556 | not reproduced |
| RVS | 40 | 0.4589 | -0.2539 | not reproduced |
| RVS | 120 | 0.3885 | -0.2485 | not reproduced |
| RVS | 220 | 0.3521 | -0.2482 | not reproduced |



FTS has the highest after-cost annualized return at every target time; JDS is never the best active strategy, and every after-cost annualized return is negative (JDS between -0.175 and -0.130), against 49.65-62.61 percent for JDS in the paper, so the sweep is **not reproduced**. The 5-minute target time is the worst for FTS, GVS and RVS, in line with the paper's direction, but not for JDS (5 minutes: -0.166; worst at 200 minutes: -0.175). Annualized returns of FTS, GVS and RVS change little between 35 and 220 minutes.



| Metric | Paper | Run | Verdict |
|---|---|---|---|
| JDS breakeven round-trip cost (bps) | between 35 and 40 | 12.9 | not reproduced |
| Intraday index benchmark, 120 min, annualized return | 0.0103 | -0.0028 | not reproduced (opposite sign) |
| BHS annualized return | 0.0181 | 0.0899 | not reproduced (different sample, SPY) |

The intraday benchmark is below BHS in both the paper and the run, as the paper states.

## Deviations from the paper

- **Sample period.** 2004-01-02 to 2015-12-31 (3021 days; strategy window from 2004-03-03) instead of January 1998 - December 2015 (4527 days). The minute-bar provider serves minute data only from September 2003, so the 1998-2003 part of the paper's sample cannot be loaded; Table A2 windows 1998-2003 and the first part of Figure 4 are therefore not reproduced.
- **Universe.** Paper: 984 stocks ever in the S&P 500. Run: the 100 most liquid members as of 2004-01-02 (average dollar volume over 20 trading days, from Massive grouped daily bars), of which 78 loaded. Constituent membership over time comes from the public fja05680/sp500 historical-components file because neither provider serves index membership; the paper used the QuantQuote list. The following ranked names returned no minute bars (HTTP 502, unknown identifier or no overlap) and are excluded: DELL, WM, MXIM, NXTL, FDC, S, NVLS, MER, MEDI, WYE, FBF, VRTS, CFC, NSM, BLS, CTX, FRX, WB, GENZ, CCU, ONE, CE. Several are delisted or renamed names; the survivorship effect of dropping them was not measured.
- **Data source.** Paper: QuantQuote minute data adjusted for splits and dividends. Run: QuantX Dataloader minute bars (source massive, dividend-adjusted); every loaded series came from source massive. The price at minute t is the open of bar t. The index is proxied by SPY because the cash index is not entitled.
- **Risk-free rate.** Not specified in the paper; the 3-month Treasury yield from Massive is used.
- **Interpretations of unspecified details.** Equal-notional pair hedge with the index; 20 bps charged per pair round trip; zero-crossings counted as sign changes of the demeaned 40-day overnight returns; log returns in the BNS test; entry at the 9:30 bar and exit at the bar 120 minutes later.
- **Universe-size effect.** Gross JDS returns rise with the universe size (exp_2 table); no run at the paper's universe size exists, so the remaining gap to the paper is not attributed to a cause.

## Not reproduced

- Figure 4 and Table A2 windows before 2004 (1998-2003) and the paper's headline return levels of exp_2-exp_5: the executed data do not support them (see verdicts above).
- Results for the full 984-stock universe and the 1998-2015 sample: not run: the full 984-stock download exceeds the replication's time limit (about 430 s per stock in the executed download, i.e. roughly 15 hours with 8 parallel workers for 984 stocks); the command for the paper's universe size is `./reproduce.sh --full` (the 1998-2003 minute data remain unavailable).
