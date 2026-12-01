"""Residual and innovation diagnostics (Cards 4.1 and 5.1) and Figures 5 and 6. Pure analysis of saved forecasts and of
training-period fits; nothing here selects a model or re-runs the test.

A. Out-of-sample forecast errors, validation and test separately: bias (HAC t), skewness, excess kurtosis, Jarque-Bera,
   Ljung-Box at lags 4, 13, 52 for h = 1 (errors of an efficient one-step forecast should be uncorrelated), and the
   Mincer-Zarnowitz regression actual = a + b * forecast (HAC errors, lag h) at every horizon.
B. In-sample, training 2010-2019: standardized one-step innovations of tvp and tvp_nl (variances by MLE on training),
   ARIMA(1,0,2) residuals, and the static regression's residual autocorrelation (which motivated ols_ar1).
"""
import warnings

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats
from statsmodels.stats.diagnostic import acorr_ljungbox
from statsmodels.tsa.stattools import acf

from natgas.data import load_storage, load_weather
from natgas.info import realized_weekly
from natgas.intervals import split_conformal
from natgas.models import ARIMA_ORDER, OLS, TVP, design, fourier

warnings.filterwarnings("ignore")
DATES = ["origin", "last_week", "target", "refit_week", "weather_cutoff"]
MODELS = {"tvp_nl": "observed_plus_normal", "ols_ar1": "observed_plus_normal", "arima_fourier": "none", "avg5": "none"}
LB_LAGS = (4, 13, 52)
TRAIN = ("2010-01-08", "2019-12-27")
WINDOWS = {"Winter Storm Uri (validation)": ("2021-01-08", "2021-04-02"),
           "Summer 2022, Freeport outage (validation)": ("2022-06-03", "2022-08-26"),
           "January 2024 cold (test)": ("2023-12-15", "2024-03-01"),
           "January 2025 cold (test)": ("2024-12-13", "2025-02-28")}


def pick(fc: pd.DataFrame, model: str, h: int) -> pd.DataFrame:
    return fc[(fc["model"] == model) & (fc["info"] == MODELS[model]) & (fc["h"] == h)].sort_values("target")


def error_stats(e: np.ndarray, h: int) -> dict:
    ols = sm.OLS(e, np.ones(len(e))).fit(cov_type="HAC", cov_kwds={"maxlags": max(h, 1)})
    lb = acorr_ljungbox(e, lags=list(LB_LAGS), return_df=True)["lb_pvalue"] if h == 1 else pd.Series(np.nan, index=LB_LAGS)
    return {"n": len(e), "bias": e.mean(), "bias_t_hac": float(ols.tvalues[0]), "skew": stats.skew(e),
            "excess_kurtosis": stats.kurtosis(e), "jarque_bera_p": stats.jarque_bera(e).pvalue,
            **{f"ljung_box_p_lag{k}": float(lb[k]) for k in LB_LAGS}}


def mincer_zarnowitz(r: pd.DataFrame, h: int) -> dict:
    X = sm.add_constant(r["forecast"].to_numpy())
    fit = sm.OLS(r["actual"].to_numpy(), X).fit(cov_type="HAC", cov_kwds={"maxlags": max(h, 1)})
    joint = fit.wald_test("const = 0, x1 = 1", scalar=True)
    return {"mz_a": fit.params[0], "mz_b": fit.params[1], "mz_b_se": fit.bse[1], "mz_joint_p": float(joint.pvalue)}


def out_of_sample(val: pd.DataFrame, test: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for period, fc in (("validation", val), ("test", test)):
        for model in MODELS:
            for h in (1, 2, 4):
                r = pick(fc, model, h)
                rows.append({"period": period, "model": model, "h": h, **error_stats(r["error"].to_numpy(), h), **mincer_zarnowitz(r, h)})
    return pd.DataFrame(rows)


def innovations(model_cls, X: np.ndarray, y: np.ndarray) -> np.ndarray:
    m = model_cls().fit(X, y)
    Q = np.diag(m.q)
    b, P = np.zeros(X.shape[1]), np.eye(X.shape[1]) * 1e6
    z = []
    for x, yt in zip(X, y):
        P = P + Q
        f = x @ P @ x + m.r
        z.append((yt - x @ b) / np.sqrt(f))
        K = P @ x / f
        b = b + K * (yt - x @ b)
        P = P - np.outer(K, x @ P)
    return np.array(z)[X.shape[1] + 1:]


def in_sample(storage: pd.DataFrame, weather: pd.DataFrame) -> pd.DataFrame:
    from statsmodels.tsa.statespace.sarimax import SARIMAX
    weeks = storage.index[(storage.index >= TRAIN[0]) & (storage.index <= TRAIN[1])]
    y = storage.loc[weeks, "d_l48"].to_numpy()
    real = realized_weekly(weather, weeks)
    rows = []
    for name, nl in (("tvp", False), ("tvp_nl", True)):
        X = design(weeks, real["hdd"].to_numpy(), real["cdd"].to_numpy(), nonlinear=nl)
        z = innovations(TVP, X, y)
        rows.append({"model": name, "series": "standardized one-step innovations", "mean": z.mean(), "variance": z.var(ddof=1),
                     **error_stats(z, 1)})
    res = SARIMAX(y, exog=fourier(weeks), order=ARIMA_ORDER, trend="c").fit(disp=False).resid[ARIMA_ORDER[2] + 1:]
    rows.append({"model": "arima_fourier", "series": "residuals", "mean": res.mean(), "variance": res.var(ddof=1), **error_stats(res, 1)})
    X = design(weeks, real["hdd"].to_numpy(), real["cdd"].to_numpy())
    e = y - X @ OLS().fit(X, y).beta
    rows.append({"model": "ols", "series": f"residuals (lag-1 autocorrelation {acf(e, nlags=1)[1]:.2f})", "mean": e.mean(),
                 "variance": e.var(ddof=1), **error_stats(e, 1)})
    return pd.DataFrame(rows)


def conformal_band(calib: pd.DataFrame, fc: pd.DataFrame, level: float) -> pd.DataFrame:
    seq = pd.concat([pick(calib, "tvp_nl", 1).assign(warmup=True), pick(fc, "tvp_nl", 1).assign(warmup=False)], ignore_index=True)
    iv = split_conformal(seq, level)
    return seq[~seq["warmup"]].join(iv[["lo", "hi"]])


def figure5(warm, val, test):
    z = stats.norm.ppf(0.9)
    band = pd.concat([conformal_band(warm, val, 0.8), conformal_band(val, test, 0.8)])
    fc = pd.concat([val, test])
    fig, axes = plt.subplots(2, 2, figsize=(12, 7))
    for ax, (title, (a, b)) in zip(axes.flat, WINDOWS.items()):
        t = pick(fc, "tvp_nl", 1)
        t = t[(t["target"] >= a) & (t["target"] <= b)]
        c = band[(band["target"] >= a) & (band["target"] <= b)]
        avg = pick(fc, "avg5", 1)
        avg = avg[(avg["target"] >= a) & (avg["target"] <= b)]
        ax.fill_between(t["target"], t["forecast"] - z * t["sd"], t["forecast"] + z * t["sd"], color="#8a3b12", alpha=0.18, lw=0,
                        label="tvp_nl Gaussian 80 % (selected)")
        ax.plot(c["target"], c["lo"], color="#8a3b12", lw=0.8, ls="--", label="tvp_nl split-conformal 80 %")
        ax.plot(c["target"], c["hi"], color="#8a3b12", lw=0.8, ls="--")
        ax.plot(t["target"], t["forecast"], color="#8a3b12", marker="o", ms=3, lw=1.2, label="tvp_nl forecast, h = 1")
        ax.plot(avg["target"], avg["forecast"], color="#6b7280", lw=1.2, label="Five-year average")
        ax.plot(t["target"], t["actual"], color="k", marker="s", ms=3, lw=1.2, label="EIA reported change")
        ax.axhline(0, color="k", lw=0.4)
        ax.set_title(title, fontsize=9)
        ax.set_ylabel("Net change (Bcf/week)")
        ax.tick_params(axis="x", labelsize=7, rotation=30)
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=5, fontsize=8, frameon=False)
    fig.suptitle("One-week-ahead forecasts around stress periods (each point is a separate origin)", fontsize=10)
    fig.tight_layout(rect=(0, 0.05, 1, 0.97))
    fig.savefig("figures/fig5_stress_forecasts.png", dpi=150)


def figure6(val, test):
    models = ("tvp_nl", "ols_ar1", "arima_fourier")
    fig, axes = plt.subplots(3, 3, figsize=(12, 8.5))
    for row, model in zip(axes, models):
        v, t = pick(val, model, 1), pick(test, model, 1)
        e = pd.concat([v, t])
        row[0].plot(v["target"], v["error"], color="#1f3b5c", lw=0.8, label="validation")
        row[0].plot(t["target"], t["error"], color="#7a2e5c", lw=0.8, label="test")
        row[0].axhline(0, color="k", lw=0.4)
        row[0].set_ylabel(f"{model}\nerror (Bcf)")
        a = acf(e["error"], nlags=26)[1:]
        row[1].bar(np.arange(1, 27), a, color="#1f3b5c", width=0.6)
        row[1].axhline(1.96 / np.sqrt(len(e)), color="k", ls="--", lw=0.6)
        row[1].axhline(-1.96 / np.sqrt(len(e)), color="k", ls="--", lw=0.6)
        row[1].set_ylim(-0.4, 0.4)
        stats.probplot(e["error"], dist="norm", plot=row[2])
        row[2].get_lines()[0].set_markersize(2.5)
        row[2].set_title("")
    for row in axes:
        row[0].set_xlabel("Target week")
        row[1].set_xlabel("Lag (weeks)")
        row[1].set_ylabel("Autocorrelation")
        row[2].set_xlabel("Normal quantile")
        row[2].set_ylabel("Error quantile (Bcf)")
    axes[0, 0].set_title("h = 1 errors over time", fontsize=9)
    axes[0, 1].set_title("ACF of h = 1 errors (lags 1-26 weeks; dashed = ±1.96/√n)", fontsize=9)
    axes[0, 2].set_title("Normal Q-Q of h = 1 errors", fontsize=9)
    axes[0, 0].legend(fontsize=7, frameon=False)
    fig.suptitle("Out-of-sample error diagnostics, validation + test (360 one-week-ahead cases per model)", fontsize=10)
    fig.tight_layout()
    fig.savefig("figures/fig6_error_diagnostics.png", dpi=150)


if __name__ == "__main__":
    storage, weather = load_storage(), load_weather()
    warm, val, test = (pd.read_csv(f"results/{n}_forecasts.csv", parse_dates=DATES) for n in ("warmup", "validation", "test"))
    oos = out_of_sample(val, test)
    oos.to_csv("results/diagnostics_out_of_sample.csv", index=False)
    ins = in_sample(storage, weather)
    ins.to_csv("results/diagnostics_in_sample.csv", index=False)
    figure5(warm, val, test)
    figure6(val, test)
    pd.set_option("display.width", 240)
    print(oos[oos["h"] == 1].drop(columns=["h"]).round(3).to_string(index=False))
    print(oos[oos["h"] > 1][["period", "model", "h", "bias", "bias_t_hac", "mz_a", "mz_b", "mz_joint_p"]].round(3).to_string(index=False))
    print(ins.round(3).to_string(index=False))
