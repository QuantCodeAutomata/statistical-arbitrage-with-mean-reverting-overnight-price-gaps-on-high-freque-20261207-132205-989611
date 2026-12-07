"""Sub-period stability analysis: growth of 1 USD (Figure 4) and 3-year windows (Table A2)."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import sys

from data.data_loader import load_study_inputs
from src import config
from src.pipeline import all_strategy_returns, evaluation_window, performance_tables, prepare_study

NAMES = ["BHS", "FTS", "GVS", "RVS", "JDS"]


def growth_summary(res: dict, study: dict) -> pd.DataFrame:
    """Final value of 1 USD (after costs) at the end of each sub-period; rows = sub-period, columns = strategy."""
    rows = {}
    for start, end in config.SUBPERIODS:
        keep = evaluation_window(study, start, end)
        rows[f"{start}/{end}"] = {n: float(np.prod(1.0 + res[n]["net"][keep])) for n in NAMES}
    return pd.DataFrame(rows).T


def plot_growth(res: dict, study: dict, path: str) -> None:
    """Figure 4: cumulative value of 1 USD after costs per sub-period (left: active strategies, right: BHS)."""
    fig, axes = plt.subplots(len(config.SUBPERIODS), 2, figsize=(12, 3.2 * len(config.SUBPERIODS)))
    for row, (start, end) in enumerate(config.SUBPERIODS):
        keep = evaluation_window(study, start, end)
        dates = study["dates"][keep]
        for name in NAMES:
            curve = np.cumprod(1.0 + res[name]["net"][keep])
            axes[row, 1 if name == "BHS" else 0].plot(dates, curve, label=name)
        axes[row, 0].set_yscale("log")
        axes[row, 0].set_title(f"Active strategies, {start} to {end}")
        axes[row, 1].set_title(f"BHS, {start} to {end}")
        for ax in axes[row]:
            ax.set_ylabel("Value of 1 USD (after costs)")
            ax.set_xlabel("Date")
            ax.legend()
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)


def main() -> None:
    study = prepare_study(load_study_inputs(full="--full" in sys.argv))
    res = all_strategy_returns(study)
    growth = growth_summary(res, study)
    growth.to_csv(f"{config.RESULTS_DIR}/exp4_growth_of_1usd.csv")
    print(growth.round(3))
    plot_growth(res, study, f"{config.RESULTS_DIR}/exp4_fig4_growth.png")
    frames = []
    for start, end in config.WINDOWS_3Y:
        keep = evaluation_window(study, start, end)
        for label, table in performance_tables(res, keep, study["rf_daily"], NAMES).items():
            part = table[["ann_mean", "ann_mean_excess", "ann_std", "ann_downside_dev", "sharpe", "sortino"]].copy()
            part.insert(0, "costs", label)
            part.insert(0, "window", f"{start}/{end}")
            frames.append(part)
    table_a2 = pd.concat(frames)
    table_a2.index.name = "strategy"
    table_a2.to_csv(f"{config.RESULTS_DIR}/exp4_table_a2_windows.csv")
    print(table_a2.round(4))


if __name__ == "__main__":
    main()
