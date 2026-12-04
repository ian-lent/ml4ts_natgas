"""Rolling-origin backtest (Ch. 7, Card 7.2), governed by docs/contract/EVALUATION_CONTRACT.md.

Cases are (target week, horizon). The origin for horizon h is the release day of the report for week target - h weeks, so
every model and information set is scored on the same cases. Parameters are refit at the first origin of each calendar
year on every week reported by then (expanding window); between refits the TVP state is filtered weekly, the AR(1)
correction takes the newest residual, ARIMA applies its fitted parameters to the longer history, and the static
regressions stay fixed. Each row records its information cutoffs, so any score can be recomputed from the forecast table.

The final test period is sealed: `run` refuses any target on or after TEST_START unless called with unseal=True, which the
contract allows exactly once, after the freeze commit.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from natgas.info import INFO_SETS, WEATHER_LAG_DAYS, Climatology, realized_weekly, target_weather
from natgas.models import OLS, OLSAR1, OLSNL, TVP, TVPNL, ARIMAFourier, design, same_date_history, same_week_history

TARGET = "d_l48"
TEST_START = pd.Timestamp("2024-01-05")
WEATHER_MODELS = (OLS, OLSAR1, OLSNL, TVP, TVPNL)
BASELINES = ("persistence", "snaive", "avg5", "avg5_52", "arima_fourier")


class SealedTestError(RuntimeError):
    pass


class Forecaster:
    """The frozen protocol's state, stepped one origin at a time. `advance` refits at the first origin of each calendar
    year (expanding window) and otherwise updates with the newly reported weeks; `forecast` issues every candidate for one
    target. Used by the backtest and, unchanged, by the prospective holdout."""

    def __init__(self, storage: pd.DataFrame, weather: pd.DataFrame, models=WEATHER_MODELS, arima: bool = True,
                 lag_days: int = WEATHER_LAG_DAYS, train_start: str = "2010-01-08"):
        self.storage, self.weather, self.models, self.arima, self.lag_days = storage, weather, models, arima, lag_days
        self.y = storage[TARGET]
        self.weeks = storage.index[storage.index >= train_start]
        real = realized_weekly(weather, self.weeks)
        self.X_all = {nl: pd.DataFrame(design(self.weeks, real["hdd"].to_numpy(), real["cdd"].to_numpy(), nonlinear=nl),
                                       index=self.weeks) for nl in (False, True)}
        self.clim = Climatology(weather)
        self.fitted: dict[str, object] = {}
        self.arima_model = None
        self.refit_year = self.refit_week = self.last_week = None

    def advance(self, last_week: pd.Timestamp) -> None:
        origin = self.storage.loc[last_week, "release"]
        train = self.weeks[self.weeks <= last_week]
        if origin.year != self.refit_year:
            self.fitted = {m.name: m().fit(self.X_all[m.nonlinear].loc[train].to_numpy(), self.y[train].to_numpy())
                           for m in self.models}
            self.arima_model = ARIMAFourier().fit(train, self.y[train].to_numpy()) if self.arima else None
            self.refit_year, self.refit_week = origin.year, last_week
        else:
            new = self.weeks[(self.weeks > self.last_week) & (self.weeks <= last_week)]
            for m in self.fitted.values():
                m.update(self.X_all[m.nonlinear].loc[new].to_numpy(), self.y[new].to_numpy())
        self.last_week = last_week

    def forecast(self, target: pd.Timestamp, h: int, info_sets) -> list[dict]:
        if target != self.last_week + pd.Timedelta(weeks=h):
            raise ValueError(f"target {target.date()} is not {h} weeks after the last reported week {self.last_week.date()}")
        origin = self.storage.loc[self.last_week, "release"]
        train = self.weeks[self.weeks <= self.last_week]
        hist = self.y[train]
        base = {"origin": origin, "release_source": self.storage.loc[self.last_week, "release_source"],
                "last_week": self.last_week, "target": target, "h": h, "refit_week": self.refit_week,
                "weather_cutoff": origin - pd.Timedelta(days=self.lag_days)}
        simple = [("persistence", float(hist.iloc[-1]), np.nan),
                  ("snaive", same_date_history(hist, target, 1)[0], np.nan),
                  ("avg5", float(np.mean(same_date_history(hist, target, 5))), np.nan),
                  ("avg5_52", float(np.mean(same_week_history(hist, target, 5))), np.nan)]
        if self.arima_model is not None:
            simple.append(("arima_fourier", *self.arima_model.predict_path(train, hist.to_numpy(), target, h)))
        rows = [{**base, "model": name, "info": "none", "forecast": f, "sd": sd, "days_observed": 0} for name, f, sd in simple]
        for info in info_sets:
            wx = target_weather(self.weather, self.clim, origin, target, info, self.lag_days)
            for name, m in self.fitted.items():
                x = design(pd.DatetimeIndex([target]), [wx["hdd"]], [wx["cdd"]], nonlinear=m.nonlinear)[0]
                f, sd = m.predict(x, h)
                rows.append({**base, "model": name, "info": info, "forecast": f, "sd": sd,
                             "days_observed": wx["days_observed"], "hdd_in": wx["hdd"], "cdd_in": wx["cdd"]})
        return rows


def run(storage: pd.DataFrame, weather: pd.DataFrame, first_target: str, last_target: str, horizons=(1, 2, 4),
        info_sets=INFO_SETS, models=WEATHER_MODELS, arima: bool = True, lag_days: int = WEATHER_LAG_DAYS,
        train_start: str = "2010-01-08", unseal: bool = False) -> pd.DataFrame:
    if pd.Timestamp(last_target) >= TEST_START and not unseal:
        raise SealedTestError(f"targets from {TEST_START.date()} are the sealed test period (contract §6)")
    fc = Forecaster(storage, weather, models, arima, lag_days, train_start)
    targets = fc.weeks[(fc.weeks >= first_target) & (fc.weeks <= last_target)]
    hmax = max(horizons)
    origins = fc.weeks[(fc.weeks >= targets[0] - pd.Timedelta(weeks=hmax)) & (fc.weeks <= targets[-1] - pd.Timedelta(weeks=1))]
    rows = []
    for last_week in origins:
        fc.advance(last_week)
        for h in horizons:
            target = last_week + pd.Timedelta(weeks=h)
            if target in targets:
                rows += [{**r, "actual": float(fc.y[target])} for r in fc.forecast(target, h, info_sets)]
    out = pd.DataFrame(rows)
    out["error"] = out["actual"] - out["forecast"]
    return out


def training_mase_scale(storage: pd.DataFrame, train_end: str = "2019-12-27") -> float:
    """Card 7.3: the MASE denominator is the in-sample MAE of the 52-week seasonal naive on TRAINING weeks only."""
    y = storage.loc[:train_end, TARGET]
    return float((y - y.shift(52)).abs().dropna().mean())


def scores(fc: pd.DataFrame, mase_scale: float, reference: str = "avg5") -> pd.DataFrame:
    """MAE, RMSE (Bcf) and MASE per model, information set and horizon, with MAE skill against `reference` on the same cases."""
    if fc["error"].isna().any():
        raise ValueError(f"{int(fc['error'].isna().sum())} forecast rows have no error (missing actual or forecast)")
    g = fc.groupby(["h", "model", "info"])["error"]
    s = pd.DataFrame({"n": g.size(), "mae": g.apply(lambda e: e.abs().mean()), "rmse": g.apply(lambda e: np.sqrt((e ** 2).mean()))})
    s["mase"] = s["mae"] / mase_scale
    ref = s.xs(reference, level="model")["mae"].droplevel("info")
    s["skill_vs_" + reference] = 1 - s["mae"] / s.index.get_level_values("h").map(ref).to_numpy()
    return s.reset_index()


def coverage(fc: pd.DataFrame, levels=(0.8, 0.95)) -> pd.DataFrame:
    """Empirical coverage, mean width and mean interval (Winkler) score of the models' own Gaussian intervals."""
    from scipy.stats import norm
    m = fc.dropna(subset=["sd"]).copy()
    out = []
    for lv in levels:
        z = norm.ppf(0.5 + lv / 2)
        alpha = 1 - lv
        lo, hi = m["forecast"] - z * m["sd"], m["forecast"] + z * m["sd"]
        m["hit"] = (m["actual"] >= lo) & (m["actual"] <= hi)
        m["width"] = hi - lo
        m["interval_score"] = m["width"] + (2 / alpha) * ((lo - m["actual"]).clip(lower=0) + (m["actual"] - hi).clip(lower=0))
        g = m.groupby(["h", "model", "info"]).agg(coverage=("hit", "mean"), width=("width", "mean"),
                                                  interval_score=("interval_score", "mean"), n=("hit", "size"))
        out.append(g.assign(level=lv).reset_index())
    return pd.concat(out)


def dm_test(e1: np.ndarray, e2: np.ndarray, h: int) -> tuple[float, float]:
    """Diebold-Mariano on absolute-error differences with a Newey-West variance (lag max(h - 1, 1)) and the
    Harvey-Leybourne-Newbold small-sample correction, referred to Student t(n - 1). Positive: model 1 has larger errors."""
    from scipy.stats import t as student_t
    d = np.abs(e1) - np.abs(e2)
    n = len(d)
    dc = d - d.mean()
    lag = max(h - 1, 1)
    var = dc @ dc / n + 2 * sum((1 - k / (lag + 1)) * (dc[k:] @ dc[:-k]) / n for k in range(1, lag + 1))
    stat = d.mean() / np.sqrt(var / n)
    stat *= np.sqrt((n + 1 - 2 * h + h * (h - 1) / n) / n)
    return float(stat), float(2 * (1 - student_t.cdf(abs(stat), n - 1)))


def holm(pvalues: dict[str, float]) -> dict[str, float]:
    """Holm-adjusted p-values over a family of comparisons."""
    keys = sorted(pvalues, key=pvalues.get)
    m, out, running = len(keys), {}, 0.0
    for i, k in enumerate(keys):
        running = max(running, min(1.0, (m - i) * pvalues[k]))
        out[k] = running
    return out
