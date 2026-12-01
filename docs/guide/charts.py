"""Teaching charts for the methods-and-results guide. Every number is read from the committed results or recomputed from
the raw data; nothing is typed in by hand."""
from __future__ import annotations

import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from natgas.data import load_storage, load_weather
from natgas.info import Climatology, realized_weekly, target_weather, week_days
from natgas.models import OLS, OLSNL, design

HERE = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(HERE, "fig")
ROOT = os.path.join(HERE, "..", "..")
INK, RUST, GRAY, PLUM, GREEN, GOLD = "#1f2a3a", "#8a3b12", "#6b7280", "#7a2e5c", "#2e7d5b", "#a07400"
SPLIT_COLORS = {"Training": "#e6ebf2", "Validation": "#f5e9cf", "Test": "#efdde8"}
SPLITS = {"Training": ("2010-01-08", "2019-12-27"), "Validation": ("2020-01-03", "2023-12-29"), "Test": ("2024-01-05", "2026-11-20")}
DATES = ["origin", "last_week", "target", "refit_week", "weather_cutoff"]
EXAMPLE_TARGET = pd.Timestamp("2024-01-19")

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.titlesize": 10, "axes.titleweight": "bold", "axes.titlelocation": "left", "legend.frameon": False,
                     "figure.dpi": 160, "savefig.bbox": "tight"})


def results(name: str, dates=True) -> pd.DataFrame:
    return pd.read_csv(os.path.join(ROOT, "results", name), parse_dates=DATES if dates else None)


def save(fig, name: str) -> None:
    os.makedirs(FIG, exist_ok=True)
    fig.savefig(os.path.join(FIG, name))
    plt.close(fig)


def shade_splits(ax) -> None:
    for name, (a, b) in SPLITS.items():
        ax.axvspan(pd.Timestamp(a), pd.Timestamp(b), color=SPLIT_COLORS[name], lw=0, zorder=0)


def series_overview(s: pd.DataFrame, w: pd.DataFrame) -> None:
    real = realized_weekly(w, s.index)
    fig, ax = plt.subplots(3, 1, figsize=(10, 6.6), sharex=True, gridspec_kw={"height_ratios": [1.1, 1.2, 0.9]})
    for a in ax:
        shade_splits(a)
    ax[0].plot(s.index, s["l48"], color=INK, lw=1)
    ax[0].set_ylabel("Working gas (Bcf)")
    ax[0].set_title("A. The stock: Lower-48 working gas in storage, measured 9:00 a.m. each Friday")
    ax[1].bar(s.index, s["d_l48"], width=6, color=np.where(s["d_l48"] >= 0, GREEN, RUST))
    ax[1].set_ylabel("Net change (Bcf/week)")
    ax[1].set_title("B. The target: the weekly net change (injections green, withdrawals rust)")
    ax[2].plot(real.index, real["hdd"], color=RUST, lw=0.8, label="HDD, utility-gas weighted")
    ax[2].plot(real.index, real["cdd"], color="#2f6db3", lw=0.8, label="CDD, population weighted")
    ax[2].set_ylabel("Degree days\n(°F·day per week)")
    ax[2].set_title("C. The input: weekly degree days over each report week's Friday–Thursday gas days")
    ax[2].legend(loc="upper left", ncol=2, fontsize=8)
    for name, (a, b) in SPLITS.items():
        ax[0].text(pd.Timestamp(a) + (pd.Timestamp(b) - pd.Timestamp(a)) / 2, ax[0].get_ylim()[1] * 0.98, name, ha="center", va="top",
                   fontsize=8, color=INK)
    save(fig, "g_series_overview.png")


def seasonal_profile(s: pd.DataFrame) -> None:
    d = s.loc[:"2019-12-27", "d_l48"]
    wk = d.index.isocalendar().week.clip(upper=52).to_numpy()
    g = pd.DataFrame({"wk": wk, "d": d.to_numpy()}).groupby("wk")["d"]
    fig, ax = plt.subplots(figsize=(10, 3.2))
    ax.fill_between(g.median().index, g.quantile(0.1), g.quantile(0.9), color=GRAY, alpha=0.25, lw=0, label="10th–90th percentile")
    ax.fill_between(g.median().index, g.quantile(0.25), g.quantile(0.75), color=GRAY, alpha=0.45, lw=0, label="Interquartile range")
    ax.plot(g.median().index, g.median(), color=INK, lw=1.6, label="Median")
    ax.axhline(0, color="k", lw=0.5)
    ax.set_xlabel("ISO week of year (week-ending Friday)")
    ax.set_ylabel("Net change (Bcf/week)")
    ax.set_title("The seasonal shape, training weeks 2010–2019 only: the spread is widest in winter")
    ax.legend(loc="lower left", ncol=3, fontsize=8)
    save(fig, "g_seasonal_profile.png")


def weather_response(s: pd.DataFrame, w: pd.DataFrame) -> None:
    weeks = s.index[(s.index >= "2010-01-08") & (s.index <= "2019-12-27")]
    real = realized_weekly(w, weeks)
    y = s.loc[weeks, "d_l48"].to_numpy()
    winter = np.isin(weeks.month, (11, 12, 1, 2, 3))
    fig, ax = plt.subplots(figsize=(10, 3.8))
    ax.scatter(real["hdd"][~winter], y[~winter], s=8, color=GREEN, alpha=0.6, label="April–October weeks")
    ax.scatter(real["hdd"][winter], y[winter], s=8, color=RUST, alpha=0.6, label="November–March weeks")
    lin = OLS().fit(design(weeks, real["hdd"].to_numpy(), real["cdd"].to_numpy()), y)
    nl = OLSNL().fit(design(weeks, real["hdd"].to_numpy(), real["cdd"].to_numpy(), nonlinear=True), y)
    grid = np.linspace(0, real["hdd"].max(), 60)
    jan = pd.DatetimeIndex([pd.Timestamp("2015-01-16")] * len(grid))
    ax.plot(grid, design(jan, grid, np.zeros_like(grid)) @ lin.beta, color=INK, lw=1.6, ls="--", label="Linear fit (ols), mid-January")
    ax.plot(grid, design(jan, grid, np.zeros_like(grid), nonlinear=True) @ nl.beta, color=INK, lw=1.8, label="Nonlinear fit (ols_nl), mid-January")
    ax.set_xlabel("Weekly heating degree days, utility-gas weighted (°F·day)")
    ax.set_ylabel("Net change (Bcf/week)")
    ax.set_title("Weather drives the winter withdrawal, and the response bends at the cold end (training weeks)")
    ax.legend(loc="lower left", fontsize=8)
    save(fig, "g_weather_response.png")


def information_timeline() -> None:
    fig, ax = plt.subplots(figsize=(10, 3.4))
    days = pd.date_range("2024-01-05", "2024-02-17", freq="D")
    ax.set_xlim(days[0], days[-1])
    ax.set_ylim(-0.5, 4.2)
    ax.axis("off")
    for d in days:
        ax.text(d, -0.25, d.strftime("%a")[0], ha="center", fontsize=6, color=GRAY)
        if d.weekday() == 4:
            ax.text(d, -0.45, d.strftime("%b %d"), ha="center", fontsize=6.5, color=INK)
    origin = pd.Timestamp("2024-01-18")
    ax.axvspan(days[0], origin - pd.Timedelta(days=1) + pd.Timedelta(hours=23), ymin=0.07, ymax=0.97, color="#e6ebf2", lw=0)
    ax.axvline(origin, color=RUST, lw=1.6)
    ax.text(origin + pd.Timedelta(days=0.6), 4.1, "Origin: Thu 18 Jan 2024, 10:30 ET\nEIA releases the week ending Fri 12 Jan", ha="left", va="top", fontsize=7.5, color=RUST)
    ax.text(days[1], 3.3, "Known at the origin:\nstorage through 12 Jan,\nweather through Wed 17 Jan", fontsize=7.5, color=INK, va="top")
    rows = [(1, "2024-01-19", "h = 1: target week ending Fri 19 Jan  (6 of 7 gas days observed)"),
            (2, "2024-01-26", "h = 2: week ending Fri 26 Jan  (no days observed: climatology)"),
            (4, "2024-02-09", "h = 4: week ending Fri 9 Feb  (no days observed: climatology)")]
    for i, (h, end, label) in enumerate(rows):
        y = 2.4 - i * 0.8
        gd = week_days(pd.Timestamp(end))
        for d in gd:
            known = d <= origin - pd.Timedelta(days=1)
            ax.add_patch(plt.Rectangle((mdates.date2num(d) - 0.45, y - 0.18), 0.9, 0.36, color=GREEN if known else GOLD, alpha=0.85 if known else 0.55, lw=0))
        ax.text(gd[-1] + pd.Timedelta(days=1.5), y, label, va="center", fontsize=7.5, color=INK)
        ax.annotate("", xy=(pd.Timestamp(end), y + 0.25), xytext=(pd.Timestamp(end), y + 0.45), arrowprops=dict(arrowstyle="->", color=INK, lw=0.6))
    ax.add_patch(plt.Rectangle((mdates.date2num(pd.Timestamp("2024-02-10")), 0.15), 0.9, 0.25, color=GREEN, alpha=0.85, lw=0))
    ax.text(pd.Timestamp("2024-02-11"), 0.27, "gas day observed at the origin", fontsize=7, va="center")
    ax.add_patch(plt.Rectangle((mdates.date2num(pd.Timestamp("2024-02-10")), -0.15 + 0.0), 0.9, 0.25, color=GOLD, alpha=0.55, lw=0))
    ax.text(pd.Timestamp("2024-02-11"), -0.03, "filled with climatology", fontsize=7, va="center")
    save(fig, "g_information_timeline.png")


def worked_example(s: pd.DataFrame, w: pd.DataFrame) -> dict:
    T = EXAMPLE_TARGET
    last = T - pd.Timedelta(weeks=1)
    origin = s.loc[last, "release"]
    clim = Climatology(w)
    days = week_days(T)
    normal = clim.for_year(origin.year)
    md = [228 if (d.month, d.day) == (2, 29) else d.month * 100 + d.day for d in days]
    obs = w.loc[days, "hdd"].to_numpy()
    nrm = normal.loc[md, "hdd"].to_numpy()
    known = days <= origin - pd.Timedelta(days=1)
    t = results("test_forecasts.csv")
    rows = t[(t["target"] == T) & (t["h"] == 1)]
    fig, ax = plt.subplots(1, 2, figsize=(10, 3.4), gridspec_kw={"width_ratios": [1, 1.25]})
    x = np.arange(len(days))
    ax[0].bar(x - 0.2, obs, 0.4, color=[GREEN if k else "#b9c9b9" for k in known], label="Observed HDD")
    ax[0].bar(x + 0.2, nrm, 0.4, color=GOLD, alpha=0.6, label="Climatology (2014–2023, 15-day smooth)")
    ax[0].set_xticks(x, [d.strftime("%a\n%d %b") for d in days], fontsize=7)
    ax[0].set_ylabel("HDD (°F·day)")
    ax[0].set_title("The target week's gas days")
    ax[0].legend(fontsize=7, loc="upper left")
    ax[0].text(6, obs[6] + 1, "not yet\nobserved", ha="center", fontsize=6.5, color=GRAY)
    models = ["avg5", "arima_fourier", "ols", "ols_ar1", "ols_nl", "tvp", "tvp_nl"]
    infos = [("normal", GOLD, "climatology only"), ("observed_plus_normal", GREEN, "observed + climatology (deployable)"),
             ("oracle", PLUM, "perfect weather (scenario)")]
    ypos = np.arange(len(models))
    weather_models = [m for m in models if m not in ("avg5", "arima_fourier")]
    for j, (info, col, lab) in enumerate(infos):
        vals = [rows[(rows["model"] == m) & (rows["info"] == info)]["forecast"].item() for m in weather_models]
        ax[1].scatter(vals, [models.index(m) + (j - 1) * 0.2 for m in weather_models], color=col, s=22, label=lab, zorder=3)
    base = [rows[(rows["model"] == m) & (rows["info"] == "none")]["forecast"].item() for m in ("avg5", "arima_fourier")]
    ax[1].scatter(base, [0, 1], color=GRAY, s=22, label="no weather input", zorder=3)
    actual = rows["actual"].iloc[0]
    ax[1].axvline(actual, color=INK, lw=1.4)
    ax[1].text(actual + 3, 2.3, f"EIA reported\n{actual:.0f} Bcf", fontsize=7.5, color=INK)
    ax[1].set_yticks(ypos, models, fontsize=8)
    ax[1].set_xlim(actual - 15, max(base) + 15)
    fig.subplots_adjust(wspace=0.4)
    ax[1].set_xlabel("Forecast net change (Bcf)")
    ax[1].set_title("h = 1 forecasts, week ending 19 Jan 2024")
    ax[1].legend(fontsize=7, loc="lower right")
    save(fig, "g_worked_example.png")
    return {"origin": origin, "last": last, "days": days, "obs": obs, "normal": nrm, "known": known, "rows": rows}


def rolling_origin(s: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(10, 3.4))
    origins = [pd.Timestamp(d) for d in ("2020-01-03", "2020-07-03", "2021-01-01", "2021-07-02", "2022-01-07")]
    for i, last in enumerate(origins):
        y = len(origins) - i
        ax.barh(y, (last - pd.Timestamp("2010-01-08")).days, left=pd.Timestamp("2010-01-08"), height=0.5, color="#c9d3e0")
        year = s.loc[last, "release"].year
        refit = s.index[s["release"].dt.year == year][0]
        ax.barh(y, (refit - pd.Timestamp("2010-01-08")).days, left=pd.Timestamp("2010-01-08"), height=0.5, color="#7f93ad")
        for h, c in ((1, RUST), (2, GOLD), (4, PLUM)):
            ax.plot(last + pd.Timedelta(weeks=h), y, "o", color=c, ms=4)
        ax.text(pd.Timestamp("2009-06-01"), y, f"origin after\nweek {last.date()}", ha="right", va="center", fontsize=6.5)
    ax.plot([], [], "s", color="#7f93ad", label="weeks used to estimate parameters (refit at the year's first origin)")
    ax.plot([], [], "s", color="#c9d3e0", label="weeks used only to update the state / residual since the refit")
    for h, c in ((1, RUST), (2, GOLD), (4, PLUM)):
        ax.plot([], [], "o", color=c, label=f"target, h = {h}")
    ax.set_yticks([])
    ax.set_xlim(pd.Timestamp("2006-01-01"), pd.Timestamp("2022-06-01"))
    ax.legend(fontsize=7, loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=3)
    ax.set_title("Rolling origin with an expanding window: every forecast uses only weeks reported before it")
    save(fig, "g_rolling_origin.png")


def avg5_drift(s: pd.DataFrame) -> None:
    years = np.arange(1, 6)
    drift = 365.2425 * years - 364 * years
    fig, ax = plt.subplots(figsize=(5.2, 2.8))
    ax.bar(years, drift, color=RUST, width=0.55)
    for x, d in zip(years, drift):
        ax.text(x, d + 0.1, f"{d:.1f} d", ha="center", fontsize=7.5)
    ax.set_xlabel("Years back (k)")
    ax.set_ylabel("Calendar drift (days)")
    ax.set_title("Stepping back 52k weeks lands 1.24k days early")
    save(fig, "g_avg5_drift.png")


def info_ladder() -> None:
    fig, ax = plt.subplots(1, 2, figsize=(10, 3.3), sharey=True)
    for a, (period, file) in zip(ax, (("Validation 2020–2023", "validation_scores.csv"), ("Test 2024–2026", "test_scores.csv"))):
        sc = results(file, dates=False)
        for model, col in (("ols", GRAY), ("tvp_nl", RUST)):
            for info, ls, mk in (("normal", ":", "s"), ("observed_plus_normal", "-", "o"), ("oracle", "--", "^")):
                v = sc[(sc["model"] == model) & (sc["info"] == info)].set_index("h")["mae"]
                a.plot(v.index, v.values, ls=ls, marker=mk, color=col, ms=4, label=f"{model}, {info.replace('_', ' ')}")
        avg = sc[sc["model"] == "avg5"].set_index("h")["mae"]
        a.plot(avg.index, avg.values, color=INK, lw=2, alpha=0.4, label="avg5 (benchmark)")
        a.set_xticks([1, 2, 4])
        a.set_xlabel("Horizon h (weeks)")
        a.set_title(period)
    ax[0].set_ylabel("MAE (Bcf)")
    handles, labels = ax[0].get_legend_handles_labels()
    fig.legend(handles, labels, fontsize=7, loc="lower center", ncol=4, bbox_to_anchor=(0.5, -0.12))
    save(fig, "g_info_ladder.png")


def forest() -> None:
    rows = []
    for period, f in (("Validation", "dryrun_validation_bootstrap.csv"), ("Test", "test_bootstrap.csv")):
        b = results(f, dates=False)
        rows += [(period, r) for _, r in b.iterrows()]
    fig, ax = plt.subplots(figsize=(10, 3.4))
    for i, (period, r) in enumerate(rows):
        y = len(rows) - i
        col = INK if period == "Validation" else RUST
        ax.plot([r["ci_lo"], r["ci_hi"]], [y, y], color=col, lw=2)
        ax.plot(r["mae_diff"], y, "o", color=col)
    ax.axvline(0, color="k", lw=0.8)
    ax.set_yticks([len(rows) - i for i in range(len(rows))],
                  [f"{p}: {r['model']} − {r['reference']}, h = {int(r['h'])}" for p, r in rows], fontsize=7.5)
    ax.set_xlabel("Difference in MAE (Bcf); left of zero = the selected model is better. Bars: 95% block-bootstrap interval")
    ax.set_title("How sure are we? Block-bootstrap intervals for the selected model against its references")
    save(fig, "g_forest.png")


def test_coverage() -> None:
    iv = results("test_intervals.csv", dates=False)
    models = ["ols", "ols_ar1", "ols_nl", "tvp", "tvp_nl"]
    fig, ax = plt.subplots(1, 3, figsize=(10, 3.1), sharey=True)
    for a, h in zip(ax, (1, 2, 4)):
        sel = iv[(iv["h"] == h) & (iv["level"] == 0.8)]
        for k, (meth, col) in enumerate((("gauss", "#2f6db3"), ("split_conformal", RUST))):
            vals = [sel[(sel["model"] == m) & (sel["method"] == meth)]["coverage"].item() for m in models]
            a.bar(np.arange(5) + (k - 0.5) * 0.36, vals, 0.36, color=col, label={"gauss": "Gaussian (model SD)", "split_conformal": "Split conformal"}[meth])
        a.axhline(0.8, color="k", ls="--", lw=0.8)
        a.set_xticks(np.arange(5), models, rotation=30, fontsize=7)
        a.set_ylim(0.4, 1.0)
        a.set_title(f"Test, h = {h}")
    ax[0].set_ylabel("Coverage of 80% intervals")
    handles, labels = ax[0].get_legend_handles_labels()
    fig.legend(handles, labels, fontsize=7.5, loc="lower center", ncol=2, bbox_to_anchor=(0.5, -0.08))
    save(fig, "g_test_coverage.png")


def val_vs_test() -> None:
    v, t = results("validation_scores.csv", dates=False), results("test_scores.csv", dates=False)
    models = ["avg5", "arima_fourier", "ols", "ols_ar1", "ols_nl", "tvp", "tvp_nl"]
    fig, ax = plt.subplots(1, 3, figsize=(10, 3.2), sharey=True)
    for a, h in zip(ax, (1, 2, 4)):
        for k, (sc, col, lab) in enumerate(((v, INK, "Validation"), (t, RUST, "Test"))):
            vals = [sc[(sc["h"] == h) & (sc["model"] == m) & (sc["info"] == ("none" if m in ("avg5", "arima_fourier") else "observed_plus_normal"))]["mae"].item() for m in models]
            a.scatter(vals, np.arange(len(models)) + (k - 0.5) * 0.25, color=col, s=18, label=lab)
        a.set_yticks(np.arange(len(models)), models, fontsize=8)
        a.set_title(f"h = {h}")
        a.set_xlabel("MAE (Bcf)")
    ax[0].legend(fontsize=7)
    save(fig, "g_val_vs_test.png")


def build_all() -> dict:
    s, w = load_storage(), load_weather()
    series_overview(s, w)
    seasonal_profile(s)
    weather_response(s, w)
    information_timeline()
    ex = worked_example(s, w)
    rolling_origin(s)
    avg5_drift(s)
    info_ladder()
    forest()
    test_coverage()
    val_vs_test()
    return ex
