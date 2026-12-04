"""POST-TEST, exploratory diagnostics requested by the 2026-12-01 multi-agent audit (docs/audit/multi/SYNTHESIS.md, plan 2.1).

None of these is a contract result. The final test was opened once (run_test.py, 75f2c6b); everything here either reads the
saved forecast tables or re-runs the frozen protocol's own code for models that were never candidates. The list below is
fixed and complete: every item is written to posthoc/out/ whatever it shows.

  ablation            ols_nl_ar1 and tvp_nl_int vs tvp_nl and ols_ar1, h = 1, 2, 4, weather lag 1 and 2, validation and test
  refit_2026          the 2026 tvp_nl refit at a better optimum (many starts) vs the frozen local optimum, test rows with 2026 targets
  coverage_by_season  80 % / 95 % coverage by injection (Apr-Oct) / withdrawal (Nov-Mar) season: Gaussian (deployable and
                      perfect weather) and split conformal, validation and test
  lag2_inference      tvp_nl vs ols_ar1 at h = 1 with weather lag 2: DM, 8-week block bootstrap, Gaussian and split-conformal
                      coverage; validation (re-run at lag 2) and test (saved)
  by_period           tvp_nl - ols_ar1 absolute-error difference at h = 1 by year and season, validation and test, plus pooled
  stress_full         MAE of every model in every contract stress window (validation and test), h = 1, 2, 4
  boot_vs_avg5        8-week block bootstrap of every weather model vs avg5 at h = 1 (test)
  skill_vs_climreg    skill vs the climatology-fed regression (ols + normal), the contract metric never computed
  dm_bandwidth        tvp_nl vs ols_ar1 (h = 1) and tvp_nl vs ols_nl (§5.5) DM p for Newey-West lags 0..13
  drop_2021_06_11     validation tvp_nl vs ols_ar1 (h = 1) with the reclassification week removed
  block_length        8-week block bootstrap sensitivity: block lengths 1..26 for tvp_nl vs ols_ar1, h = 1, test
  summary_stats       variance explained at h = 1, validation power, loss-difference SD and holdout sample size
  mondrian_by_season  ADDED 2026-12-01 after the final audit (its optional item): split conformal calibrated within season
                      (the 52 most recent same-season scores, at least 26), coverage and width by season vs plain split
                      conformal, validation and test

Run from the repository root:  .venv/bin/python -W ignore posthoc/run_posthoc.py
Every item first reproduces a saved control (asserted with check() or assert_control()) before computing anything new.
"""
from __future__ import annotations

import os
import sys

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.stats import norm

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from natgas.backtest import Forecaster, dm_test, holm, run  # noqa: E402
from natgas.data import load_storage, load_weather  # noqa: E402
from natgas.intervals import mondrian_conformal, split_conformal  # noqa: E402
from natgas.models import OLSAR1, OLSNLAR1, TVPNL, TVPNLInt, kalman  # noqa: E402

OUT = os.path.join(os.path.dirname(__file__), "out")
DATES = ["origin", "last_week", "target", "refit_week", "weather_cutoff"]
VAL = ("2020-01-03", "2023-12-29")
TEST = ("2024-01-05", "2026-11-20")
INFO = "observed_plus_normal"
WEATHER_MODELS = ("ols", "ols_ar1", "ols_nl", "tvp", "tvp_nl")
WITHDRAWAL = (11, 12, 1, 2, 3)
BLOCK, NBOOT, SEED = 8, 2000, 20261130
STRESS = {"uri_2021": ("2021-02-05", "2021-03-05"), "freeport_2022": ("2022-06-10", "2023-02-24"),
          "jan_2024_cold": ("2024-01-12", "2024-01-26"), "jan_2025_cold": ("2025-01-10", "2025-01-31")}
ABLATION_MODELS = (OLSAR1, TVPNL, OLSNLAR1, TVPNLInt)


def saved(name: str) -> pd.DataFrame:
    return pd.read_csv(os.path.join("results", name), parse_dates=DATES)


def write(df: pd.DataFrame, name: str) -> pd.DataFrame:
    os.makedirs(OUT, exist_ok=True)
    df.assign(status="POST-TEST exploratory, not a contract result").to_csv(os.path.join(OUT, f"{name}.csv"), index=False)
    return df


def season(t: pd.Series) -> np.ndarray:
    return np.where(t.dt.month.isin(WITHDRAWAL), "withdrawal", "injection")


def boot_ci(d: np.ndarray, rng: np.random.Generator) -> tuple[float, float]:
    n = len(d)
    starts = rng.integers(0, n - BLOCK + 1, size=(NBOOT, int(np.ceil(n / BLOCK))))
    idx = (starts[:, :, None] + np.arange(BLOCK)).reshape(NBOOT, -1)[:, :n]
    m = d[idx].mean(axis=1)
    return float(np.quantile(m, 0.025)), float(np.quantile(m, 0.975))


def wide(fc: pd.DataFrame, h: int, info=INFO) -> pd.DataFrame:
    keep = (fc["info"] == info) | (fc["info"] == "none")
    return fc[keep & (fc["h"] == h)].pivot_table(index="target", columns="model", values="error").sort_index()


def test_forecasts(storage, weather, models, lag: int) -> pd.DataFrame:
    """The frozen protocol's Forecaster stepped over the test origins for the given (non-candidate) models."""
    fc = Forecaster(storage, weather, models=models, arima=False, lag_days=lag)
    targets = fc.weeks[(fc.weeks >= TEST[0]) & (fc.weeks <= TEST[1])]
    origins = fc.weeks[(fc.weeks >= targets[0] - pd.Timedelta(weeks=4)) & (fc.weeks <= targets[-1] - pd.Timedelta(weeks=1))]
    rows = []
    for last_week in origins:
        fc.advance(last_week)
        for h in (1, 2, 4):
            t = last_week + pd.Timedelta(weeks=h)
            if t in targets:
                rows += [{**r, "actual": float(fc.y[t])} for r in fc.forecast(t, h, (INFO,))]
    out = pd.DataFrame(rows)
    out["error"] = out["actual"] - out["forecast"]
    return out[out["info"] == INFO]


def assert_control(new: pd.DataFrame, ref: pd.DataFrame, models: tuple[str, ...], label: str) -> None:
    key = ["target", "h", "model"]
    m = ref[ref["model"].isin(models) & (ref["info"] == INFO)].merge(new[key + ["forecast"]], on=key, suffixes=("_ref", "_new"))
    if len(m) != (ref["model"].isin(models) & (ref["info"] == INFO)).sum() or not np.allclose(m["forecast_ref"], m["forecast_new"], atol=1e-8):
        raise AssertionError(f"{label}: control does not reproduce the saved forecasts")


def ablation(storage, weather) -> pd.DataFrame:
    rows = []
    for period, lag, ref_file in (("validation", 1, "validation_forecasts.csv"), ("test", 1, "test_forecasts.csv"),
                                  ("test", 2, "test_forecasts_lag2.csv")):
        ref = saved(ref_file)
        if period == "validation":
            fc = run(storage, weather, *VAL, info_sets=(INFO,), models=ABLATION_MODELS, arima=False, lag_days=lag)
        else:
            fc = test_forecasts(storage, weather, ABLATION_MODELS, lag)
        assert_control(fc, ref, ("ols_ar1", "tvp_nl"), f"ablation {period} lag {lag}")
        for h in (1, 2, 4):
            e = wide(fc, h)
            for m in ("ols_nl_ar1", "tvp_nl_int"):
                for refm in ("tvp_nl", "ols_ar1"):
                    stat, p = dm_test(e[m].to_numpy(), e[refm].to_numpy(), h)
                    rows.append({"period": period, "weather_lag": lag, "h": h, "model": m, "reference": refm, "n": len(e),
                                 "mae": e[m].abs().mean(), "ref_mae": e[refm].abs().mean(), "dm_stat": stat, "p": p})
    return write(pd.DataFrame(rows), "ablation")


def refit_2026(storage, weather) -> pd.DataFrame:
    """Re-run the 2026 tvp_nl refit with 40 extra random starts; keep the frozen cadence otherwise."""
    test = saved("test_forecasts.csv")
    fc = Forecaster(storage, weather, models=(TVPNL,), arima=False)
    targets = fc.weeks[(fc.weeks >= "2026-01-01") & (fc.weeks <= TEST[1])]
    first = storage.index[storage["release"].dt.year == 2026][0]
    origins = fc.weeks[(fc.weeks >= first) & (fc.weeks <= targets[-1] - pd.Timedelta(weeks=1))]
    fc.advance(origins[0])
    frozen = fc.fitted["tvp_nl"]
    X = fc.X_all[True].loc[fc.weeks[fc.weeks <= origins[0]]].to_numpy()
    y = fc.y[fc.weeks[fc.weeks <= origins[0]]].to_numpy()
    k = X.shape[1]

    def nll(theta):
        q = np.zeros(k)
        q[:3] = np.exp(theta[1:])
        return -kalman(X, y, q, np.exp(theta[0]), k + 1)[0]

    rng = np.random.default_rng(SEED)
    base = np.r_[np.log(np.var(y) / 4), np.zeros(3)]
    best = min((minimize(nll, base + rng.normal(0, 3, 4), method="Nelder-Mead", options={"maxiter": 6000, "xatol": 1e-5, "fatol": 1e-5})
                for _ in range(40)), key=lambda r: r.fun)
    rows = []
    for label, theta in (("frozen_local_optimum", None), ("better_optimum", best.x)):
        f2 = Forecaster(storage, weather, models=(TVPNL,), arima=False)
        f2.advance(origins[0])
        m = f2.fitted["tvp_nl"]
        if theta is not None:
            m.r = float(np.exp(theta[0]))
            m.q = np.zeros(k)
            m.q[:3] = np.exp(theta[1:])
            _, m.b, m.P = kalman(X, y, m.q, m.r, k + 1)
        recs = []
        for i, last_week in enumerate(origins):
            if i:
                f2.advance(last_week)
            for h in (1, 2, 4):
                t = last_week + pd.Timedelta(weeks=h)
                if t in targets:
                    recs += [r for r in f2.forecast(t, h, (INFO,)) if r["model"] == "tvp_nl" and r["info"] == INFO]
        new = pd.DataFrame(recs)
        if theta is None:
            assert_control(new.assign(info=INFO), test[test["last_week"] >= origins[0]], ("tvp_nl",), "refit_2026 frozen")
        sub = test.copy()
        repl = new.set_index(["target", "h"])["forecast"]
        mask = (sub["model"] == "tvp_nl") & (sub["info"] == INFO) & sub.set_index(["target", "h"]).index.isin(repl.index)
        sub.loc[mask, "forecast"] = repl.loc[list(zip(sub.loc[mask, "target"], sub.loc[mask, "h"]))].to_numpy()
        sub["error"] = sub["actual"] - sub["forecast"]
        for h in (1, 2, 4):
            e = wide(sub, h)
            stat, p = dm_test(e["tvp_nl"].to_numpy(), e["ols_ar1"].to_numpy(), h)
            rows.append({"fit": label, "nll": frozen.opt.fun if theta is None else best.fun,
                         "q_hdd": frozen.q[1] if theta is None else float(np.exp(best.x[2])), "h": h,
                         "tvp_nl_test_mae": e["tvp_nl"].abs().mean(), "ols_ar1_test_mae": e["ols_ar1"].abs().mean(), "dm_p": p,
                         "rows_replaced": int(mask.sum())})
    return write(pd.DataFrame(rows), "refit_2026")


def coverage_by_season(storage) -> pd.DataFrame:
    val, test, warm = saved("validation_forecasts.csv"), saved("test_forecasts.csv"), saved("warmup_forecasts.csv")
    ref_val, ref_test = (pd.read_csv(os.path.join("results", f)) for f in ("validation_intervals.csv", "test_intervals.csv"))
    rows = []
    for period, fc, calib, ref in (("validation", val, warm, ref_val), ("test", test, val, ref_test)):
        for model in WEATHER_MODELS:
            for h in (1, 2, 4):
                for level in (0.8, 0.95):
                    z = norm.ppf(0.5 + level / 2)
                    pick = lambda f, info=INFO: f[(f["model"] == model) & (f["info"] == info) & (f["h"] == h)]
                    seq = pd.concat([pick(calib).assign(warmup=True), pick(fc).assign(warmup=False)], ignore_index=True)
                    issue = seq[~seq["warmup"]]
                    sc = issue[["target", "actual", "forecast"]].join(split_conformal(seq, level)[["lo", "hi"]])
                    hit_sc = (sc["actual"] >= sc["lo"]) & (sc["actual"] <= sc["hi"])
                    overall = ref[(ref["model"] == model) & (ref["h"] == h) & (ref["level"] == level) & (ref["method"] == "split_conformal")]["coverage"].item()
                    if not np.isclose(hit_sc.mean(), overall):
                        raise AssertionError(f"coverage control failed: {period} {model} h={h} {level}")
                    methods = {"split_conformal": hit_sc.to_numpy()}
                    for info, label in ((INFO, "gauss_deployable"), ("oracle", "gauss_perfect_weather")):
                        g = pick(fc, info).set_index("target").loc[issue["target"]]
                        methods[label] = (g["error"].abs() <= z * g["sd"]).to_numpy()
                    seas = season(issue["target"])
                    for meth, hit in methods.items():
                        for s_ in ("injection", "withdrawal"):
                            sel = seas == s_
                            rows.append({"period": period, "model": model, "h": h, "level": level, "method": meth, "season": s_,
                                         "n": int(sel.sum()), "coverage": float(hit[sel].mean())})
    return write(pd.DataFrame(rows), "coverage_by_season")


def mondrian_by_season() -> pd.DataFrame:
    val, test, warm = saved("validation_forecasts.csv"), saved("test_forecasts.csv"), saved("warmup_forecasts.csv")
    ref_val, ref_test = (pd.read_csv(os.path.join("results", f)) for f in ("validation_intervals.csv", "test_intervals.csv"))
    rows = []
    for period, fc, calib, ref in (("validation", val, warm, ref_val), ("test", test, val, ref_test)):
        for model in WEATHER_MODELS:
            for h in (1, 2, 4):
                for level in (0.8, 0.95):
                    pick = lambda f: f[(f["model"] == model) & (f["info"] == INFO) & (f["h"] == h)]
                    seq = pd.concat([pick(calib).assign(warmup=True), pick(fc).assign(warmup=False)], ignore_index=True)
                    seq["season"] = season(seq["target"])
                    issue = seq[~seq["warmup"]][["target", "actual", "season"]]
                    methods = {"split_conformal": issue.join(split_conformal(seq, level)[["lo", "hi"]]),
                               "mondrian_season": issue.join(mondrian_conformal(seq, level, "season")[["lo", "hi"]])}
                    hit = {m: (r["actual"] >= r["lo"]) & (r["actual"] <= r["hi"]) for m, r in methods.items()}
                    overall = ref[(ref["model"] == model) & (ref["h"] == h) & (ref["level"] == level) & (ref["method"] == "split_conformal")]["coverage"].item()
                    check(np.isclose(hit["split_conformal"].mean(), overall), f"mondrian control {period} {model} h={h} {level}")
                    for meth, r in methods.items():
                        for s_ in ("injection", "withdrawal", "all"):
                            sel = (r["season"] == s_) if s_ != "all" else np.ones(len(r), dtype=bool)
                            rows.append({"period": period, "model": model, "h": h, "level": level, "method": meth, "season": s_,
                                         "n": int(sel.sum()), "missing": int(r.loc[sel, "lo"].isna().sum()),
                                         "coverage": float(hit[meth][sel].mean()), "width": float((r.loc[sel, "hi"] - r.loc[sel, "lo"]).mean())})
    return write(pd.DataFrame(rows), "mondrian_by_season")


def check(ok: bool, label: str) -> None:
    if not ok:
        raise AssertionError(f"control failed: {label}")


def result_table(name: str) -> pd.DataFrame:
    return pd.read_csv(os.path.join("results", name))


def lag2_inference(storage, weather) -> pd.DataFrame:
    """tvp_nl vs ols_ar1 at h = 1 with weather lag 2: DM, bootstrap, Gaussian and split-conformal coverage. Test uses the
    saved lag-2 forecasts; validation re-runs the frozen protocol at lag 2 (validation dates only) for the two models."""
    val2 = run(storage, weather, *VAL, horizons=(1,), info_sets=(INFO,), models=(OLSAR1, TVPNL), arima=False, lag_days=2)
    test2 = saved("test_forecasts_lag2.csv")
    for period, fc, scores in (("validation", val2, "validation_scores_lag2.csv"), ("test", test2, "test_scores_lag2.csv")):
        sc = result_table(scores)
        for m in ("ols_ar1", "tvp_nl"):
            saved_mae = sc[(sc["model"] == m) & (sc["h"] == 1)]["mae"].item()
            check(np.isclose(fc[(fc["model"] == m) & (fc["h"] == 1)]["error"].abs().mean(), saved_mae), f"lag2 {period} {m} MAE")
    rows = []
    for period, fc, calib in (("validation", val2, None), ("test", test2, val2)):
        e = wide(fc, 1)
        d = (e["tvp_nl"].abs() - e["ols_ar1"].abs()).to_numpy()
        stat, p = dm_test(e["tvp_nl"].to_numpy(), e["ols_ar1"].to_numpy(), 1)
        lo, hi = boot_ci(d, np.random.default_rng(SEED))
        g = fc[(fc["model"] == "tvp_nl") & (fc["h"] == 1)]
        row = {"period": period, "n": len(e), "tvp_nl_mae": e["tvp_nl"].abs().mean(), "ols_ar1_mae": e["ols_ar1"].abs().mean(),
               "diff": d.mean(), "dm_stat": stat, "p": p, "boot_lo": lo, "boot_hi": hi,
               "tvp_nl_gauss80_coverage": float((g["error"].abs() <= norm.ppf(0.9) * g["sd"]).mean())}
        if calib is not None:
            pick = lambda f: f[(f["model"] == "tvp_nl") & (f["h"] == 1) & (f["info"] == INFO)]
            seq = pd.concat([pick(calib).assign(warmup=True), pick(fc).assign(warmup=False)], ignore_index=True)
            iv = seq[~seq["warmup"]].join(split_conformal(seq, 0.8)[["lo", "hi"]])
            row["tvp_nl_split_conformal80_coverage"] = float(((iv["actual"] >= iv["lo"]) & (iv["actual"] <= iv["hi"])).mean())
        rows.append(row)
    return write(pd.DataFrame(rows), "lag2_inference")


def by_period() -> pd.DataFrame:
    conf = result_table("test_confirmation.csv")
    saved_diff = conf[(conf["h"] == 1) & (conf["model"] == "tvp_nl") & (conf["reference"] == "ols_ar1")]["mae_diff"].item()
    rows = []
    for period, f in (("validation", "validation_forecasts.csv"), ("test", "test_forecasts.csv")):
        e = wide(saved(f), 1)
        d = e["tvp_nl"].abs() - e["ols_ar1"].abs()
        if period == "test":
            check(np.isclose(d.mean(), saved_diff), "by_period test difference")
        frame = pd.DataFrame({"d": d, "year": d.index.year, "season": season(d.index.to_series())})
        for key in ("year", "season"):
            for g, part in frame.groupby(key):
                stat, p = dm_test(e.loc[part.index, "tvp_nl"].to_numpy(), e.loc[part.index, "ols_ar1"].to_numpy(), 1)
                rows.append({"period": period, "by": key, "group": str(g), "n": len(part), "mean_diff": part["d"].mean(), "dm_p": p})
        rows.append({"period": period, "by": "all", "group": "all", "n": len(d), "mean_diff": d.mean(),
                     "share_weeks_tvp_nl_better": float((d < 0).mean()),
                     "dm_p": dm_test(e["tvp_nl"].to_numpy(), e["ols_ar1"].to_numpy(), 1)[1]})
    pooled = pd.concat([wide(saved(f), 1) for f in ("validation_forecasts.csv", "test_forecasts.csv")])
    dp = pooled["tvp_nl"].abs() - pooled["ols_ar1"].abs()
    rows.append({"period": "validation+test", "by": "all", "group": "pooled", "n": len(dp), "mean_diff": dp.mean(),
                 "dm_p": dm_test(pooled["tvp_nl"].to_numpy(), pooled["ols_ar1"].to_numpy(), 1)[1]})
    return write(pd.DataFrame(rows), "by_period")


def stress_full() -> pd.DataFrame:
    sub = result_table("test_subgroups.csv")
    rows = []
    for period, f in (("validation", "validation_forecasts.csv"), ("test", "test_forecasts.csv")):
        fc = saved(f)
        fc = fc[(fc["info"] == INFO) | (fc["info"] == "none")]
        for name, (a, b) in STRESS.items():
            sel = fc[(fc["target"] >= a) & (fc["target"] <= b)]
            if sel.empty:
                continue
            g = sel.groupby(["h", "model"])["error"].agg(n="size", mae=lambda x: x.abs().mean()).reset_index()
            if period == "test":
                ref = sub[(sub["by"] == "stress") & (sub["group"] == name) & (sub["model"] == "tvp_nl") & (sub["h"] == 1)]["mae"].item()
                check(np.isclose(g[(g["h"] == 1) & (g["model"] == "tvp_nl")]["mae"].item(), ref), f"stress {name}")
            rows.append(g.assign(period=period, window=name))
    return write(pd.concat(rows, ignore_index=True), "stress_full")


def boot_vs_avg5() -> pd.DataFrame:
    """Each model gets a fresh generator with the contract seed, as run_test.py's h = 1 bootstrap did, so tvp_nl's interval
    reproduces results/test_bootstrap.csv exactly."""
    tb = result_table("test_bootstrap.csv")
    saved_ci = tb[(tb["h"] == 1) & (tb["reference"] == "avg5")][["ci_lo", "ci_hi"]].iloc[0].to_numpy()
    e = wide(saved("test_forecasts.csv"), 1)
    rows = []
    for m in WEATHER_MODELS:
        d = (e[m].abs() - e["avg5"].abs()).to_numpy()
        lo, hi = boot_ci(d, np.random.default_rng(SEED))
        if m == "tvp_nl":
            check(np.allclose([lo, hi], saved_ci), "boot_vs_avg5 tvp_nl interval")
        rows.append({"period": "test", "h": 1, "model": m, "reference": "avg5", "mae_diff": d.mean(), "boot_lo": lo, "boot_hi": hi})
    return write(pd.DataFrame(rows), "boot_vs_avg5")


def block_length() -> pd.DataFrame:
    tb = result_table("test_bootstrap.csv")
    saved_ci = tb[(tb["h"] == 1) & (tb["reference"] == "ols_ar1")][["ci_lo", "ci_hi"]].iloc[0].to_numpy()
    e = wide(saved("test_forecasts.csv"), 1)
    d = (e["tvp_nl"].abs() - e["ols_ar1"].abs()).to_numpy()
    rows = []
    global BLOCK
    contract_block = BLOCK
    for L in range(1, 27):
        BLOCK = L
        lo, hi = boot_ci(d, np.random.default_rng(SEED))  # run_test.py reused one draw of block starts for both references
        if L == contract_block:
            check(np.allclose([lo, hi], saved_ci), "block_length L=8 reproduces the saved interval")
        rows.append({"period": "test", "h": 1, "comparison": "tvp_nl vs ols_ar1", "block": L, "boot_lo": lo, "boot_hi": hi})
    BLOCK = contract_block
    return write(pd.DataFrame(rows), "block_length")


def skill_vs_climreg() -> pd.DataFrame:
    rows = []
    for period, f, fcf in (("validation", "validation_scores.csv", "validation_forecasts.csv"), ("test", "test_scores.csv", "test_forecasts.csv")):
        sc = result_table(f)
        fc = saved(fcf)
        ref = sc[(sc["model"] == "ols") & (sc["info"] == "normal")].set_index("h")["mae"]
        check(np.isclose(fc[(fc["model"] == "ols") & (fc["info"] == "normal") & (fc["h"] == 1)]["error"].abs().mean(), ref[1]), f"skill {period}")
        for _, r in sc[(sc["info"] == INFO) | (sc["info"] == "none")].iterrows():
            rows.append({"period": period, "h": r["h"], "model": r["model"], "info": r["info"], "mae": r["mae"],
                         "skill_vs_ols_normal": 1 - r["mae"] / ref[r["h"]]})
    return write(pd.DataFrame(rows), "skill_vs_climreg")


def dm_bandwidth() -> pd.DataFrame:
    conf = result_table("test_confirmation.csv")
    saved_stat = conf[(conf["h"] == 1) & (conf["model"] == "tvp_nl") & (conf["reference"] == "ols_ar1")]["dm_stat"].item()
    rows = []
    for period, f in (("validation", "validation_forecasts.csv"), ("test", "test_forecasts.csv")):
        e = wide(saved(f), 1)
        for a, b in (("tvp_nl", "ols_ar1"), ("tvp_nl", "ols_nl")):
            d = (e[a].abs() - e[b].abs()).to_numpy()
            n, dc = len(d), d - d.mean()
            for lag in range(0, 14):
                var = dc @ dc / n + 2 * sum((1 - k / (lag + 1)) * (dc[k:] @ dc[:-k]) / n for k in range(1, lag + 1))
                stat = d.mean() / np.sqrt(var / n)
                if period == "test" and b == "ols_ar1" and lag == 1:
                    check(np.isclose(stat * np.sqrt((n - 1) / n), saved_stat), "dm_bandwidth lag 1 reproduces the saved HLN statistic")
                rows.append({"period": period, "comparison": f"{a} vs {b}", "h": 1, "nw_lag": lag,
                             "p_normal": float(2 * (1 - norm.cdf(abs(stat))))})
    return write(pd.DataFrame(rows), "dm_bandwidth")


def drop_2021_06_11() -> pd.DataFrame:
    sel = result_table("validation_selection.csv")
    saved_p = sel[(sel["h"] == 1) & (sel["novel"] == "tvp_nl")]["p_raw"].item()
    e = wide(saved("validation_forecasts.csv"), 1)
    rows = []
    for label, part in (("all", e), ("without 2021-06-11", e.drop(pd.Timestamp("2021-06-11")))):
        stat, p = dm_test(part["tvp_nl"].to_numpy(), part["ols_ar1"].to_numpy(), 1)
        if label == "all":
            check(np.isclose(p, saved_p), "drop_2021_06_11 full-sample p")
        rows.append({"sample": label, "n": len(part), "tvp_nl_mae": part["tvp_nl"].abs().mean(), "ols_ar1_mae": part["ols_ar1"].abs().mean(), "p": p})
    return write(pd.DataFrame(rows), "drop_2021_06_11")


def summary_stats() -> pd.DataFrame:
    """Numbers quoted in docs/CLAIMS.md that no other table holds: variance explained and validation power."""
    sc = result_table("test_scores.csv")
    rows = []
    fc = saved("test_forecasts.csv")
    for m, info in (("avg5", "none"), ("tvp_nl", INFO), ("ols_ar1", INFO)):
        g = fc[(fc["model"] == m) & (fc["info"] == info) & (fc["h"] == 1)]
        check(np.isclose(g["error"].abs().mean(), sc[(sc["model"] == m) & (sc["info"] == info) & (sc["h"] == 1)]["mae"].item()), f"summary {m}")
        r2 = 1 - (g["error"] ** 2).sum() / ((g["actual"] - g["actual"].mean()) ** 2).sum()
        rows.append({"stat": f"test h=1 variance explained, {m}", "value": r2})
    e = wide(saved("validation_forecasts.csv"), 1)
    d = (e["tvp_nl"].abs() - e["ols_ar1"].abs()).to_numpy()
    se = d.std(ddof=1) / np.sqrt(len(d))
    rows.append({"stat": "validation h=1 power at the observed effect (normal approx., two-sided 5%)",
                 "value": float(norm.cdf(abs(d.mean()) / se - norm.ppf(0.975)))})
    t = wide(saved("test_forecasts.csv"), 1)
    dt = (t["tvp_nl"].abs() - t["ols_ar1"].abs()).to_numpy()
    sd = dt.std(ddof=1)
    rows.append({"stat": "test loss-difference SD (Bcf)", "value": sd})
    rows.append({"stat": "holdout weeks for 80% power at the test effect (two-sided 5%, independent weeks)",
                 "value": float(np.ceil(((norm.ppf(0.975) + norm.ppf(0.8)) * sd / abs(dt.mean())) ** 2))})
    return write(pd.DataFrame(rows), "summary_stats")


if __name__ == "__main__":
    import warnings
    warnings.filterwarnings("ignore")
    storage, weather = load_storage(), load_weather()
    for name, fn in (("lag2_inference", lambda: lag2_inference(storage, weather)), ("by_period", by_period),
                     ("stress_full", stress_full), ("boot_vs_avg5", boot_vs_avg5), ("block_length", block_length),
                     ("skill_vs_climreg", skill_vs_climreg), ("dm_bandwidth", dm_bandwidth), ("drop_2021_06_11", drop_2021_06_11),
                     ("summary_stats", summary_stats), ("coverage_by_season", lambda: coverage_by_season(storage)),
                     ("refit_2026", lambda: refit_2026(storage, weather)), ("ablation", lambda: ablation(storage, weather)),
                     ("mondrian_by_season", mondrian_by_season)):
        print(f"== {name}")
        print(fn().round(4).to_string(index=False)[:3000])
