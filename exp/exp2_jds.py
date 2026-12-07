"""Jump-diffusion statistical arbitrage strategy (JDS): Tables 3-4, JDS columns."""

import pandas as pd

import sys

from data.data_loader import load_study_inputs
from src import config
from src.pipeline import all_strategy_returns, evaluation_window, performance_tables, prepare_study, run_strategy


def main() -> None:
    study = prepare_study(load_study_inputs(full="--full" in sys.argv))
    keep = evaluation_window(study)
    res = all_strategy_returns(study)
    tables = performance_tables(res, keep, study["rf_daily"], ["JDS"])
    for label, table in tables.items():
        table.T.to_csv(f"{config.RESULTS_DIR}/exp2_jds_{label}.csv")
        print(label)
        print(table.T.round(4))
    jds = run_strategy(study, "JDS")
    npos = jds["n_positions"][keep]
    diag = pd.Series({
        "days": int(keep.sum()), "universe_size": len(study["tickers"]),
        "days_traded": int((npos > 0).sum()), "mean_positions_per_traded_day": float(npos[npos > 0].mean()),
        "days_with_10_positions": int((npos == config.TOP_N_STOCKS).sum()),
        "sample_start": str(study["dates"][keep][0]), "sample_end": str(study["dates"][keep][-1]),
    })
    diag.to_csv(f"{config.RESULTS_DIR}/exp2_jds_diagnostics.csv", header=["value"])
    print(diag)


if __name__ == "__main__":
    main()
