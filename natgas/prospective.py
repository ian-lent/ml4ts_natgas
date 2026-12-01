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

from natgas.backtest import TARGET, WEATHER_MODELS, Forecaster
from natgas.data import RAW, load_storage, load_weather
from natgas.models import TVP, OLSNLAR1, TVPNLInt

OUT = os.path.join(os.path.dirname(__file__), "..", "results", "prospective")
HORIZONS = (1, 2, 4)
DEPLOYABLE = ("observed_plus_normal", "normal")
LEVELS = (0.8, 0.95)


def _first_origin_of_year(storage: pd.DataFrame, year: int) -> pd.Timestamp:
    return storage.index[storage["release"].dt.year == year][0]


COMPARATORS = (OLSNLAR1, TVPNLInt)
OPTIMIZER_LOG: list[dict] = []  # every start of every Kalman refit made by issue_amend2 (Amendment 2 logging)
AMEND2_LAGS = (1, 2)


def _replayed(storage: pd.DataFrame, weather: pd.DataFrame, **kw) -> Forecaster:
    """A Forecaster stepped through the frozen cadence up to the latest reported week: refit at the first origin of the
    origin's calendar year, then updated weekly."""
    last_week = storage.index[-1]
    origin = storage.loc[last_week, "release"]
    fc = Forecaster(storage, weather, **kw)
    for week in storage.index[(storage.index >= _first_origin_of_year(storage, origin.year)) & (storage.index <= last_week)]:
        fc.advance(week)
    return fc


def _forecast_all(fc: Forecaster, info_sets) -> pd.DataFrame:
    rows = []
    for h in HORIZONS:
        rows += fc.forecast(fc.last_week + pd.Timedelta(weeks=h), h, info_sets)
    return pd.DataFrame(rows)


def _add_bands(out: pd.DataFrame) -> pd.DataFrame:
    for lv in LEVELS:
        z = norm.ppf(0.5 + lv / 2)
        out[f"lo{int(lv * 100)}"] = out["forecast"] - z * out["sd"]
        out[f"hi{int(lv * 100)}"] = out["forecast"] + z * out["sd"]
    return out


def issue_amend2(storage: pd.DataFrame, weather: pd.DataFrame, now: pd.Timestamp) -> pd.DataFrame:
    """Contract Amendment 2 rows, written to their own file: every frozen weather model at weather lag 2 (the realistic
    CPC posting), and the two post-test comparators at lag 2 and, when the day before the release is already on file,
    at lag 1. The frozen lag-1 issue is unchanged and separate."""
    origin = storage.loc[storage.index[-1], "release"]
    parts = []
    for lag in AMEND2_LAGS:
        if origin - pd.Timedelta(days=lag) > weather.index.max():
            continue
        groups = ((COMPARATORS, "post_test_comparator"),) if lag == 1 else ((WEATHER_MODELS, "frozen_model_lag2"), (COMPARATORS, "post_test_comparator"))
        for models, role in groups:
            fc = _replayed(storage, weather, models=models, arima=False, lag_days=lag)
            OPTIMIZER_LOG.extend({"weather_lag_days": lag, "model": name, "refit_week": fc.refit_week, **st}
                                 for name, m in fc.fitted.items() if isinstance(m, TVP) for st in m.starts)
            out = _forecast_all(fc, ("observed_plus_normal",))
            out = out[out["info"] == "observed_plus_normal"]
            parts.append(out.assign(weather_lag_days=lag, role=role))
    if not parts:
        raise ValueError(f"no weather on file through {(origin - pd.Timedelta(days=max(AMEND2_LAGS))).date()} for origin {origin.date()}")
    out = _add_bands(pd.concat(parts, ignore_index=True))
    out["issued_at"] = now.isoformat()
    out["weather_last_day_on_file"] = weather.index.max()
    return out


def issue(storage: pd.DataFrame, weather: pd.DataFrame, now: pd.Timestamp) -> pd.DataFrame:
    out = _forecast_all(_replayed(storage, weather), DEPLOYABLE)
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


def _read_issue(path: str) -> pd.DataFrame:
    """Frozen issues are lag 1 by the contract; Amendment 2 files carry their own lag and role columns."""
    f = pd.read_csv(path, parse_dates=["origin", "last_week", "target"]).assign(file=os.path.basename(path))
    if "role" not in f.columns:
        f = f.assign(role="frozen_issue", weather_lag_days=1)
    return f


def score(storage: pd.DataFrame) -> pd.DataFrame:
    issued = [_read_issue(f) for f in sorted(glob.glob(os.path.join(OUT, "issued_*.csv")))]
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
    p.add_argument("command", choices=("issue", "issue-amend2", "score"))
    args = p.parse_args()
    os.makedirs(OUT, exist_ok=True)
    storage = load_storage()
    if args.command in ("issue", "issue-amend2"):
        maker, prefix = {"issue": (issue, "issued"), "issue-amend2": (issue_amend2, "issued_amend2")}[args.command]
        out = maker(storage, load_weather(), pd.Timestamp.now(tz="America/New_York"))
        origin = out["origin"].iloc[0].strftime("%Y-%m-%d")
        path = os.path.join(OUT, f"{prefix}_{origin}.csv")
        if os.path.exists(path):
            raise FileExistsError(f"{path} exists: an issue is written once and never overwritten")
        out.to_csv(path, index=False)
        if OPTIMIZER_LOG:
            pd.DataFrame(OPTIMIZER_LOG).to_csv(os.path.join(OUT, f"optimizer_{prefix}_{origin}.csv"), index=False)
        raw_manifest().to_csv(os.path.join(OUT, f"manifest_{prefix}_{origin}.csv" if prefix != "issued" else f"manifest_{origin}.csv"), index=False)
        print(f"wrote {path}: last reported week {out['last_week'].iloc[0].date()}, origin {origin}, "
              f"targets {sorted(out['target'].dt.date.unique())}")
    else:
        s = score(storage)
        s.to_csv(os.path.join(OUT, "scored.csv"), index=False)
        print(s.groupby(["role", "weather_lag_days", "h", "model", "info"])["error"].agg(n="size", mae=lambda e: e.abs().mean()).round(2).to_string())


if __name__ == "__main__":
    main()
