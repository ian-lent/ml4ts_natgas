"""Interval evaluation under contract §4 / §5.6 and Amendment 1, on validation targets only.

Point forecasts for validation are the committed results/validation_forecasts.csv. Calibration warm-up cases (targets
2018-01-05 .. 2019-12-27) come from the same rolling-origin protocol and are never scored."""
import os
import time
import warnings

import pandas as pd
from scipy.stats import norm

from natgas.backtest import run
from natgas.data import load_storage, load_weather
from natgas.intervals import GAMMAS, aci, interval_metrics, split_conformal

warnings.filterwarnings("ignore")
WARMUP = ("2018-01-05", "2019-12-27")
INFO = "observed_plus_normal"
WEATHER_MODELS = ("ols", "ols_ar1", "ols_nl", "tvp", "tvp_nl")
EXTENSION = ("arima_fourier",)  # selected at h=2,4 but outside §4's "every weather model"; reported, never selected
LEVELS = (0.8, 0.95)
SELECTED_POINT = {1: "tvp_nl", 2: "arima_fourier", 4: "arima_fourier"}  # results/validation_selection.csv


def gaussian(rows: pd.DataFrame, level: float) -> pd.DataFrame:
    z = norm.ppf(0.5 + level / 2)
    return pd.DataFrame({"lo": rows["forecast"] - z * rows["sd"], "hi": rows["forecast"] + z * rows["sd"], "capped": False}, index=rows.index)


def sequence(warm: pd.DataFrame, val: pd.DataFrame, model: str, info: str, h: int) -> pd.DataFrame:
    pick = lambda f: f[(f["model"] == model) & (f["info"] == info) & (f["h"] == h)]
    return pd.concat([pick(warm).assign(warmup=True), pick(val).assign(warmup=False)], ignore_index=True)


if __name__ == "__main__":
    t0 = time.time()
    dates = ["origin", "last_week", "target", "refit_week", "weather_cutoff"]
    if not os.path.exists("results/warmup_forecasts.csv"):
        s, w = load_storage(), load_weather()
        run(s, w, *WARMUP, info_sets=(INFO,)).to_csv("results/warmup_forecasts.csv", index=False)
    warm = pd.read_csv("results/warmup_forecasts.csv", parse_dates=dates)
    val = pd.read_csv("results/validation_forecasts.csv", parse_dates=dates)
    metrics, rows_out = [], []
    for model in WEATHER_MODELS + EXTENSION:
        info = "none" if model in EXTENSION else INFO
        for h in (1, 2, 4):
            seq = sequence(warm, val, model, info, h)
            issue = seq[~seq["warmup"]]
            if len(issue) != 209:
                raise ValueError(f"{model} h={h}: {len(issue)} validation cases, expected 209")
            for level in LEVELS:
                methods = {"gauss": gaussian(issue, level), "split_conformal": split_conformal(seq, level)}
                methods.update({f"aci_{g}": aci(seq, level, g) for g in GAMMAS})
                for name, iv in methods.items():
                    r = issue[["target", "actual", "forecast"]].join(iv[["lo", "hi", "capped"]])
                    metrics.append({"model": model, "h": h, "level": level, "method": name,
                                    "in_contract_scope": model not in EXTENSION, **interval_metrics(r, level)})
                    rows_out.append(r.assign(model=model, h=h, level=level, method=name))
    m = pd.DataFrame(metrics)
    m.to_csv("results/validation_intervals.csv", index=False)
    pd.concat(rows_out).to_csv("results/validation_interval_rows.csv", index=False)

    aci_rows = m[m["method"].str.startswith("aci_")]
    best_gamma = aci_rows.loc[aci_rows.groupby(["model", "h", "level"])["interval_score"].idxmin()]
    best_gamma.to_csv("results/validation_aci_gamma.csv", index=False)
    candidates = pd.concat([m[m["method"].isin(["gauss", "split_conformal"])], best_gamma])
    chosen = []
    for h, model in SELECTED_POINT.items():
        c = candidates[(candidates["model"] == model) & (candidates["h"] == h) & (candidates["level"] == 0.8)]
        in_scope = c[c["method"] == "gauss"] if model in EXTENSION else c
        chosen.append({**in_scope.loc[in_scope["interval_score"].idxmin()].to_dict(), "note": "selected under §5.6"})
        if model in EXTENSION:
            chosen.append({**c.loc[c["interval_score"].idxmin()].to_dict(), "note": "extension, not selectable (outside §4 scope)"})
    pd.DataFrame(chosen).to_csv("results/validation_interval_selection.csv", index=False)
    pd.set_option("display.width", 220)
    view = candidates.pivot_table(index=["model", "method"], columns=["h", "level"], values="coverage").round(2)
    print(view.to_string())
    print(candidates.pivot_table(index=["model", "method"], columns=["h", "level"], values="interval_score").round(1).to_string())
    print(pd.DataFrame(chosen)[["h", "model", "method", "coverage", "width", "interval_score", "capped", "missing", "note"]].round(3).to_string(index=False))
    print(f"{time.time() - t0:.0f}s")
