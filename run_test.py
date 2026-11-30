"""The final test, opened ONCE under contract §6 (targets 2024-01-05 .. 2026-11-20). This file is committed before it is run.

Phase 1 (runs once): the frozen protocol forecasts every candidate and information set on the test targets, plus the
lag-2 sensitivity, and writes results/test_forecasts.csv and results/test_forecasts_lag2.csv. If those files exist,
phase 1 refuses to run again.

Phase 2 (pure analysis of the saved forecasts; every statistic below was fixed before the test was opened):
  - MAE / RMSE / MASE / skill for every candidate (contract §5 metrics)
  - §5.4 confirmation: for each horizon, the validation-selected model and each novel candidate against the
    validation's best non-novel candidate (ols_ar1 at h=1 and h=2, arima_fourier at h=4): MAE difference, HLN
    Diebold-Mariano, Holm over the three novel candidates; whether the sign matches validation
  - §5.5: tvp_nl vs ols_nl at h=1 (reported; the criterion's known flaw is in PLAN §5c, the contract is unchanged)
  - §7 block bootstrap (8-week blocks, 2000 resamples, seed 20261130): 95 % interval of the MAE difference of the
    selected model vs avg5 and vs the best non-novel candidate, per horizon
  - §7 subgroups and test stress periods (2024-01-12..2024-01-26, 2025-01-10..2025-01-31)
  - intervals: Gaussian for every model; split conformal and ACI (gamma fixed per model/horizon/level from
    results/validation_aci_gamma.csv) for weather models, calibrated on validation cases plus earlier reported test
    cases (ACI restarts at nominal alpha at the first test origin); the §5.6 selected interval per horizon
  - the lag-2 sensitivity

The analysis functions are first dry-run on the committed validation forecasts (`python run_test.py --dry-run`), which
must reproduce the validation selection; only then is the test opened (`python run_test.py --open`).

Known protocol detail, the same in validation: `run` refits at its first processed origin, which for the first
h - 1 targets of a period is in the preceding December rather than at the first origin of that calendar year.
"""
import argparse
import os
import warnings

import numpy as np
import pandas as pd
from scipy.stats import norm

from natgas.backtest import TEST_START, dm_test, holm, run, scores, training_mase_scale
from natgas.data import load_storage, load_weather
from natgas.intervals import aci, interval_metrics, split_conformal
from natgas.models import OLS, OLSAR1, OLSNL, TVP, TVPNL

warnings.filterwarnings("ignore")
TEST = (TEST_START.strftime("%Y-%m-%d"), "2026-11-20")
DATES = ["origin", "last_week", "target", "refit_week", "weather_cutoff"]
NOVEL = ("ols_nl", "tvp", "tvp_nl")
INFO = "observed_plus_normal"
WEATHER_MODELS = ("ols", "ols_ar1", "ols_nl", "tvp", "tvp_nl")
# Frozen from validation (results/validation_selection.csv, results/validation_interval_selection.csv).
SELECTED = {1: "tvp_nl", 2: "arima_fourier", 4: "arima_fourier"}
BEST_NON_NOVEL = {1: "ols_ar1", 2: "ols_ar1", 4: "arima_fourier"}
SELECTED_INTERVAL = {1: "gauss", 2: "gauss", 4: "gauss"}
STRESS = {"jan_2024_cold": ("2024-01-12", "2024-01-26"), "jan_2025_cold": ("2025-01-10", "2025-01-31"),
          "uri_2021": ("2021-02-05", "2021-03-05"), "freeport_2022": ("2022-06-10", "2023-02-24")}
BOOT_BLOCK, BOOT_N, BOOT_SEED = 8, 2000, 20261130


def errors_wide(fc: pd.DataFrame, h: int) -> pd.DataFrame:
    keep = (fc["info"] == INFO) | ((fc["info"] == "none") & (fc["model"] != "avg5_52"))
    return fc[keep & (fc["h"] == h)].pivot_table(index="target", columns="model", values="error").sort_index()


def confirmation(fc: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for h in (1, 2, 4):
        e = errors_wide(fc, h)
        ref = BEST_NON_NOVEL[h]
        raw = {m: dm_test(e[m].to_numpy(), e[ref].to_numpy(), h) for m in NOVEL}
        adj = holm({m: raw[m][1] for m in NOVEL})
        for m in sorted(set(NOVEL) | {SELECTED[h]}):
            stat, p = dm_test(e[m].to_numpy(), e[ref].to_numpy(), h) if m != ref else (np.nan, np.nan)
            rows.append({"h": h, "model": m, "selected": m == SELECTED[h], "reference": ref, "n": len(e),
                         "mae": e[m].abs().mean(), "ref_mae": e[ref].abs().mean(), "mae_diff": e[m].abs().mean() - e[ref].abs().mean(),
                         "dm_stat": stat, "p_raw": p, "p_holm": adj.get(m, np.nan)})
    e = errors_wide(fc, 1)
    stat, p = dm_test(e["tvp_nl"].to_numpy(), e["ols_nl"].to_numpy(), 1)
    rows.append({"h": 1, "model": "tvp_nl", "selected": True, "reference": "ols_nl (§5.5)", "n": len(e), "mae": e["tvp_nl"].abs().mean(),
                 "ref_mae": e["ols_nl"].abs().mean(), "mae_diff": e["tvp_nl"].abs().mean() - e["ols_nl"].abs().mean(),
                 "dm_stat": stat, "p_raw": p, "p_holm": np.nan})
    return pd.DataFrame(rows)


def block_bootstrap(fc: pd.DataFrame) -> pd.DataFrame:
    rng = np.random.default_rng(BOOT_SEED)
    rows = []
    for h in (1, 2, 4):
        e = errors_wide(fc, h).abs()
        n = len(e)
        starts = rng.integers(0, n - BOOT_BLOCK + 1, size=(BOOT_N, int(np.ceil(n / BOOT_BLOCK))))
        idx = (starts[:, :, None] + np.arange(BOOT_BLOCK)).reshape(BOOT_N, -1)[:, :n]
        for ref in ("avg5", BEST_NON_NOVEL[h]):
            if ref == SELECTED[h]:
                continue
            d = (e[SELECTED[h]] - e[ref]).to_numpy()
            boot = d[idx].mean(axis=1)
            rows.append({"h": h, "model": SELECTED[h], "reference": ref, "mae_diff": d.mean(),
                         "ci_lo": np.quantile(boot, 0.025), "ci_hi": np.quantile(boot, 0.975)})
    return pd.DataFrame(rows)


def groups(fc: pd.DataFrame, storage: pd.DataFrame) -> pd.DataFrame:
    thresh = storage.loc[:"2019-12-27", "d_l48"].abs().quantile(0.9)
    f = fc[(fc["info"] == INFO) | ((fc["info"] == "none") & (fc["model"] != "avg5_52"))].copy()
    f["season"] = np.where(f["target"].dt.month.isin([11, 12, 1, 2, 3]), "withdrawal", "injection")
    f["extreme"] = np.where(f["actual"].abs() > thresh, "extreme", "ordinary")
    f["stress"] = "none"
    for name, (a, b) in STRESS.items():
        f.loc[(f["target"] >= a) & (f["target"] <= b), "stress"] = name
    out = []
    for col in ("season", "extreme", "release_source", "stress"):
        g = f.groupby(["h", "model", col])["error"]
        out.append(pd.DataFrame({"n": g.size(), "mae": g.apply(lambda x: x.abs().mean())}).reset_index().rename(columns={col: "group"}).assign(by=col))
    return pd.concat(out)


def intervals(calib: pd.DataFrame, fc: pd.DataFrame, gammas: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for model in WEATHER_MODELS + ("arima_fourier",):
        info = "none" if model == "arima_fourier" else INFO
        for h in (1, 2, 4):
            pick = lambda f: f[(f["model"] == model) & (f["info"] == info) & (f["h"] == h)]
            seq = pd.concat([pick(calib).assign(warmup=True), pick(fc).assign(warmup=False)], ignore_index=True)
            issue = seq[~seq["warmup"]]
            for level in (0.8, 0.95):
                z = norm.ppf(0.5 + level / 2)
                methods = {"gauss": pd.DataFrame({"lo": issue["forecast"] - z * issue["sd"], "hi": issue["forecast"] + z * issue["sd"],
                                                  "capped": False}, index=issue.index)}
                if model != "arima_fourier":
                    g = gammas[(gammas["model"] == model) & (gammas["h"] == h) & (gammas["level"] == level)]["method"].item()
                    methods["split_conformal"] = split_conformal(seq, level)
                    methods[g] = aci(seq, level, float(g.split("_")[1]))
                for name, iv in methods.items():
                    r = issue[["target", "actual", "forecast"]].join(iv[["lo", "hi", "capped"]])
                    rows.append({"model": model, "h": h, "level": level, "method": name,
                                 "selected": model == SELECTED[h] and name == SELECTED_INTERVAL[h], **interval_metrics(r, level)})
    return pd.DataFrame(rows)


def analyse(label: str, fc: pd.DataFrame, lag2: pd.DataFrame | None, calib: pd.DataFrame, storage: pd.DataFrame) -> dict:
    gammas = pd.read_csv("results/validation_aci_gamma.csv")
    scale = training_mase_scale(storage)
    out = {"scores": scores(fc, scale), "confirmation": confirmation(fc), "bootstrap": block_bootstrap(fc),
           "subgroups": groups(fc, storage), "intervals": intervals(calib, fc, gammas)}
    if lag2 is not None:
        out["scores_lag2"] = scores(lag2, scale)
    for name, df in out.items():
        df.to_csv(f"results/{label}_{name}.csv", index=False)
    return out


def show(out: dict) -> None:
    pd.set_option("display.width", 220)
    sc = out["scores"]
    print(sc[sc["info"].isin(["none", INFO])].pivot_table(index="model", columns="h", values="mae").round(2).to_string())
    print(sc[sc["info"] == "oracle"].pivot_table(index="model", columns="h", values="mae").round(2).to_string())
    print(out["confirmation"].round(4).to_string(index=False))
    print(out["bootstrap"].round(2).to_string(index=False))
    iv = out["intervals"]
    print(iv.pivot_table(index=["model", "method"], columns=["h", "level"], values="coverage").round(2).to_string())
    print(iv[iv["selected"]].round(3).to_string(index=False))
    sg = out["subgroups"]
    print(sg[(sg["by"] == "stress") & sg["model"].isin(["avg5", "arima_fourier", "ols_ar1", "tvp_nl"])].pivot_table(
        index=["h", "group"], columns="model", values="mae").round(1).to_string())
    if "scores_lag2" in out:
        print(out["scores_lag2"][out["scores_lag2"]["h"] == 1].set_index("model")["mae"].round(2).to_string())


def main() -> None:
    p = argparse.ArgumentParser()
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--dry-run", dest="mode", action="store_const", const="--dry-run")
    g.add_argument("--open", dest="mode", action="store_const", const="--open")
    mode = p.parse_args().mode
    storage = load_storage()
    val = pd.read_csv("results/validation_forecasts.csv", parse_dates=DATES)
    warm = pd.read_csv("results/warmup_forecasts.csv", parse_dates=DATES)
    if mode == "--dry-run":
        out = analyse("dryrun_validation", val, None, warm, storage)
        conf = out["confirmation"]
        show(out)
        assert set(SELECTED.values()) <= set(conf["model"]), "dry run did not cover the selected models"
        return
    if os.path.exists("results/test_forecasts.csv"):
        raise FileExistsError("the test has been opened; rerun phase 2 only from the saved forecasts")
    weather = load_weather()
    fc = run(storage, weather, *TEST, unseal=True)
    fc.to_csv("results/test_forecasts.csv", index=False)
    lag2 = run(storage, weather, *TEST, info_sets=(INFO,), models=(OLS, OLSAR1, OLSNL, TVP, TVPNL), arima=False, lag_days=2, unseal=True)
    lag2.to_csv("results/test_forecasts_lag2.csv", index=False)
    fc, lag2 = (pd.read_csv(f, parse_dates=DATES) for f in ("results/test_forecasts.csv", "results/test_forecasts_lag2.csv"))
    show(analyse("test", fc, lag2, val, storage))


if __name__ == "__main__":
    main()
