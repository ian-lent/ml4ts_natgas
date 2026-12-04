"""Regenerate every final-test table from the SAVED test forecasts and check it is byte-identical to the committed one.

The test was opened once (run_test.py --open, commit 75f2c6b); run_test.py now refuses to forecast it again. This script
never forecasts: it reruns only run_test.py's phase-2 analysis on results/test_forecasts.csv and results/test_forecasts_lag2.csv,
writes to results/regenerated/, compares, and removes the copies unless --keep is given.
    .venv/bin/python -W ignore regenerate_test_tables.py
"""
import filecmp
import os
import shutil
import sys

import pandas as pd

import run_test
from natgas.data import load_storage

TABLES = ("scores", "confirmation", "bootstrap", "subgroups", "intervals", "scores_lag2")


def main() -> int:
    os.makedirs("results/regenerated", exist_ok=True)
    storage = load_storage()
    val = pd.read_csv("results/validation_forecasts.csv", parse_dates=run_test.DATES)
    fc, lag2 = (pd.read_csv(f, parse_dates=run_test.DATES) for f in ("results/test_forecasts.csv", "results/test_forecasts_lag2.csv"))
    run_test.analyse("regenerated/test", fc, lag2, val, storage)
    bad = [t for t in TABLES if not filecmp.cmp(f"results/regenerated/test_{t}.csv", f"results/test_{t}.csv", shallow=False)]
    for t in TABLES:
        print(f"test_{t}.csv: {'identical' if t not in bad else 'DIFFERS'}")
    if "--keep" not in sys.argv:
        shutil.rmtree("results/regenerated")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
