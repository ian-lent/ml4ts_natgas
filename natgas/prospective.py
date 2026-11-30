"""Prospective holdout (contract §6): forecasts issued by the frozen protocol before EIA releases the target weeks, committed
to git before release, scored once the reports appear. This is the only evidence untouched by any selection.

    python -m natgas.fetch                       # refresh EIA + CPC raw files
    python -m natgas.prospective issue           # forecasts as of the latest release -> results/prospective/issued_<origin>.csv
    git add results/prospective && git commit    # BEFORE the first target's release
    python -m natgas.prospective score           # after releases -> results/prospective/scored.csv

An issue reproduces what the protocol would have produced on the latest release day: models refit at the first origin of
that calendar year and updated weekly to the latest reported week; target-week weather observed only through the
protocol's cutoff (release day minus the weather lag), climatology after it. Only deployable information sets are issued.
Intervals are the models' Gaussian ones (80 %, 95 %); conformal intervals need recent scored cases, which exist only once
the final test is opened, so they are added to the prospective record then.
"""
from __future__ import annotations

import argparse
import glob
import hashlib
import os
import warnings

import pandas as pd
from scipy.stats import norm

from natgas.backtest import TARGET, Forecaster
from natgas.data import RAW, load_storage, load_weather

OUT = os.path.join(os.path.dirname(__file__), "..", "results", "prospective")
HORIZONS = (1, 2, 4)
DEPLOYABLE = ("observed_plus_normal", "normal")
LEVELS = (0.8, 0.95)


def _first_origin_of_year(storage: pd.DataFrame, year: int) -> pd.Timestamp:
    return storage.index[storage["release"].dt.year == year][0]


def issue(storage: pd.DataFrame, weather: pd.DataFrame, now: pd.Timestamp) -> pd.DataFrame:
    last_week = storage.index[-1]
    origin = storage.loc[last_week, "release"]
    fc = Forecaster(storage, weather)
    for week in storage.index[(storage.index >= _first_origin_of_year(storage, origin.year)) & (storage.index <= last_week)]:
        fc.advance(week)
    rows = []
    for h in HORIZONS:
        rows += fc.forecast(last_week + pd.Timedelta(weeks=h), h, DEPLOYABLE)
    out = pd.DataFrame(rows)
    for lv in LEVELS:
        z = norm.ppf(0.5 + lv / 2)
        out[f"lo{int(lv * 100)}"] = out["forecast"] - z * out["sd"]
        out[f"hi{int(lv * 100)}"] = out["forecast"] + z * out["sd"]
    out["issued_at"] = now.isoformat()
    out["weather_last_day_on_file"] = weather.index.max()
    return out


def raw_manifest() -> pd.DataFrame:
    """SHA-256 of every raw file the issue read, so the vintage behind each forecast can be checked later."""
    files = sorted(glob.glob(os.path.join(RAW, "*.xls")) + glob.glob(os.path.join(RAW, "cpc", "*.txt")))
    return pd.DataFrame({"file": [os.path.relpath(f, RAW) for f in files],
                         "sha256": [hashlib.sha256(open(f, "rb").read()).hexdigest() for f in files]})


def score(storage: pd.DataFrame) -> pd.DataFrame:
    issued = [pd.read_csv(f, parse_dates=["origin", "last_week", "target"]) for f in sorted(glob.glob(os.path.join(OUT, "issued_*.csv")))]
    if not issued:
        raise FileNotFoundError("no issued prospective forecasts")
    f = pd.concat(issued)
    reported = f[f["target"].isin(storage.index)].copy()
    reported["actual"] = storage.loc[reported["target"], TARGET].to_numpy()
    reported["error"] = reported["actual"] - reported["forecast"]
    return reported


def main() -> None:
    warnings.filterwarnings("ignore")
    p = argparse.ArgumentParser()
    p.add_argument("command", choices=("issue", "score"))
    args = p.parse_args()
    os.makedirs(OUT, exist_ok=True)
    storage = load_storage()
    if args.command == "issue":
        out = issue(storage, load_weather(), pd.Timestamp.now(tz="America/New_York"))
        origin = out["origin"].iloc[0].strftime("%Y-%m-%d")
        path = os.path.join(OUT, f"issued_{origin}.csv")
        if os.path.exists(path):
            raise FileExistsError(f"{path} exists: an issue is written once and never overwritten")
        out.to_csv(path, index=False)
        raw_manifest().to_csv(os.path.join(OUT, f"manifest_{origin}.csv"), index=False)
        print(f"wrote {path}: last reported week {out['last_week'].iloc[0].date()}, origin {origin}, "
              f"targets {sorted(out['target'].dt.date.unique())}")
    else:
        s = score(storage)
        s.to_csv(os.path.join(OUT, "scored.csv"), index=False)
        print(s.groupby(["h", "model", "info"])["error"].agg(n="size", mae=lambda e: e.abs().mean()).round(2).to_string())


if __name__ == "__main__":
    main()
