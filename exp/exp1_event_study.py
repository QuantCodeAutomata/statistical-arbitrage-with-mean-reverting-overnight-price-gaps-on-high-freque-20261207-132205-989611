"""Event study of the S&P 500 index: BNS-detected overnight gaps and post-gap ACR (Table 1, Figures 1-3, Table A1)."""

import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from data.data_loader import load_minute_panel
from src import config
from src.event_study import acr_test, cumulative_returns, gap_statistics, yearly_counts
from src.formation import fill_within_day, stock_formation
from src.jumps import critical_value

OUT = config.RESULTS_DIR


def main() -> None:
    panel = load_minute_panel(config.INDEX_PROXY_TICKER)
    dates, prices = panel["dates"], fill_within_day(panel["prices"])
    form = stock_formation(panel["prices"])
    event = (form["z"] > critical_value()) & form["overnight_max"]
    gap = form["gap"]
    print(f"days={len(dates)} range={dates[0]}..{dates[-1]} events={event.sum()}")
    pos, neg = event & (gap > 0), event & (gap < 0)

    table1 = pd.DataFrame({"positive": gap_statistics(gap[pos]), "negative": gap_statistics(gap[neg])})
    table1.to_csv(f"{OUT}/exp1_table1_gap_statistics.csv")
    yearly = yearly_counts(dates[event], gap[event])
    yearly.to_csv(f"{OUT}/exp1_yearly_gap_counts.csv")

    acr = {}
    for name, mask in (("positive", pos), ("negative", neg)):
        acr[name] = acr_test(cumulative_returns(prices[mask]))
        acr[name].to_csv(f"{OUT}/exp1_acr_{name}.csv")
    summary = {}
    for name, df in acr.items():
        sig = df.index[df["p_value"] < config.ACR_SIGNIFICANCE]
        summary[name] = {
            "events": int((pos if name == "positive" else neg).sum()),
            "acr_min_pct": df["acr_pct"].min(), "acr_min_minute": int(df["acr_pct"].idxmin()),
            "acr_max_pct": df["acr_pct"].max(), "acr_max_minute": int(df["acr_pct"].idxmax()),
            "acr_close_pct": df["acr_pct"].iloc[-1],
            "share_significant_10pct_before_115": float((df["p_value"].iloc[1:115] < config.ACR_SIGNIFICANCE).mean()),
            "share_significant_10pct_after_115": float((df["p_value"].iloc[115:] < config.ACR_SIGNIFICANCE).mean()),
            "p_at_5": df["p_value"].loc[5], "p_at_35": df["p_value"].loc[35], "p_at_65": df["p_value"].loc[65], "p_at_95": df["p_value"].loc[95],
            "p_at_120": df["p_value"].loc[120], "n_significant_minutes": len(sig),
        }
    pd.DataFrame(summary).to_csv(f"{OUT}/exp1_acr_summary.csv")
    print(table1.round(4)); print(pd.DataFrame(summary).round(4))

    fig, ax = plt.subplots(figsize=(7, 4))
    bins = np.arange(-8, 8.01, config.HISTOGRAM_BIN_PERCENT)
    ax.hist(gap[pos] * 100, bins=bins, color="tab:green", alpha=0.7, label="positive gaps")
    ax.hist(gap[neg] * 100, bins=bins, color="tab:red", alpha=0.7, label="negative gaps")
    ax.set(xlabel="overnight gap (percent)", ylabel="number of gaps", title="Figure 1: histogram of overnight gaps (0.1% bins)"); ax.legend()
    fig.tight_layout(); fig.savefig(f"{OUT}/exp1_fig1_gap_histogram.png", dpi=130); plt.close(fig)

    fig, ax = plt.subplots(figsize=(7, 4))
    yearly.plot.bar(ax=ax, color=["tab:green", "tab:red"])
    ax.set(xlabel="year", ylabel="number of gaps", title="Figure 2: yearly number of overnight gaps")
    fig.tight_layout(); fig.savefig(f"{OUT}/exp1_fig2_yearly_counts.png", dpi=130); plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(12, 4), sharex=True)
    for ax, (name, df) in zip(axes, acr.items()):
        ax.plot(df.index, df["acr_pct"], color="k", label=f"ACR ({name} gaps)")
        sig = (df["p_value"] < config.ACR_SIGNIFICANCE).to_numpy()
        ax.fill_between(df.index, df["acr_pct"].min(), df["acr_pct"].max(), where=sig, color="tab:blue", alpha=0.15, label="significant at 10%")
        ax.axvline(120, color="grey", ls="--", label="120 min"); ax.axhline(0, color="grey", lw=0.5)
        ax.set(xlabel="minutes after the open", ylabel="ACR (percent)", title=f"Figure 3: ACR after {name} gaps"); ax.legend()
    fig.tight_layout(); fig.savefig(f"{OUT}/exp1_fig3_acr.png", dpi=130); plt.close(fig)


if __name__ == "__main__":
    main()
