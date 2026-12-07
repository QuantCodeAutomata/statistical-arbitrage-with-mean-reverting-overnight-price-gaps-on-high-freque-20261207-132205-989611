"""Benchmark strategies BHS, FTS, GVS, RVS: Tables 3-4 benchmark columns."""

import sys

from data.data_loader import load_study_inputs
from src import config
from src.pipeline import all_strategy_returns, evaluation_window, performance_tables, prepare_study

NAMES = ["BHS", "FTS", "GVS", "RVS"]


def main() -> None:
    study = prepare_study(load_study_inputs(full="--full" in sys.argv))
    keep = evaluation_window(study)
    res = all_strategy_returns(study)
    tables = performance_tables(res, keep, study["rf_daily"], NAMES)
    for label, table in tables.items():
        table.T.to_csv(f"{config.RESULTS_DIR}/exp3_benchmarks_{label}.csv")
        print(label)
        print(table.T.round(4))


if __name__ == "__main__":
    main()
