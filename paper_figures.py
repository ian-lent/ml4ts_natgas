"""Paper-width figures (NeurIPS text block 5.5 in; every font >= 7 pt at print size), as vector PDF and 300 dpi PNG in
figures/paper/. Drawn from committed results only; nothing is forecast here. Figure 3's season-conditional bars are
POST-TEST (posthoc/out/mondrian_by_season.csv) and are labelled so.
"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from natgas.info import week_days

OUT = "figures/paper"
WIDTH = 5.5
INK, RUST, GRAY, GREEN, GOLD = "#1f2a3a", "#8a3b12", "#6b7280", "#2e7d5b", "#a07400"
PERIODS = {"Validation 2020–2023": "validation", "Test 2024–2026": "test"}
HORIZONS = (1, 2, 4)

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 7.5, "axes.titlesize": 8, "axes.labelsize": 7.5,
                     "xtick.labelsize": 7, "ytick.labelsize": 7, "legend.fontsize": 7, "legend.frameon": False,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.titlelocation": "left",
                     "savefig.bbox": "tight", "pdf.fonttype": 42})


def save(fig, name: str) -> None:
    os.makedirs(OUT, exist_ok=True)
    fig.savefig(os.path.join(OUT, f"{name}.pdf"))
    fig.savefig(os.path.join(OUT, f"{name}.png"), dpi=300)
    plt.close(fig)


def information_timeline() -> None:
    """What is known at a Thursday release for each horizon, at weather lag 1 (assumed) and lag 2 (realistic)."""
    origin = pd.Timestamp("2024-01-18")
    targets = {1: "2024-01-19", 2: "2024-01-26", 4: "2024-02-09"}
    fig, ax = plt.subplots(figsize=(WIDTH, 1.55))
    for row, (h, end) in enumerate(targets.items()):
        for d in week_days(pd.Timestamp(end)):
            lag = (origin - d).days
            color, alpha = (GREEN, 0.9) if lag >= 2 else (GREEN, 0.35) if lag == 1 else (GOLD, 0.45)
            ax.add_patch(plt.Rectangle((mdates.date2num(d) - 0.42, -row - 0.32), 0.84, 0.64, color=color, alpha=alpha, lw=0))
    ax.axvline(origin + pd.Timedelta(hours=10.5), color=RUST, lw=1.2)
    ax.text(origin + pd.Timedelta(hours=10), 0.55, "origin: Thu 18 Jan, 10:30 ET\n(week ending 12 Jan released)", color=RUST,
            fontsize=7, va="bottom")
    ax.set_yticks([0, -1, -2], [f"h = {h}" for h in targets])
    ax.set_ylim(-2.6, 1.35)
    ax.set_xlim(pd.Timestamp("2024-01-11"), pd.Timestamp("2024-02-09"))
    ax.xaxis.set_major_locator(mdates.WeekdayLocator(byweekday=mdates.FR))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("Fri %d %b"))
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0)
    handles = [plt.Rectangle((0, 0), 1, 1, color=GREEN, alpha=0.9), plt.Rectangle((0, 0), 1, 1, color=GREEN, alpha=0.35),
               plt.Rectangle((0, 0), 1, 1, color=GOLD, alpha=0.45)]
    ax.legend(handles, ["observed at both weather lags", "observed at lag 1 only", "climatology"], ncol=3,
              loc="upper center", bbox_to_anchor=(0.5, -0.28))
    save(fig, "p1_information_timeline")


def mae(period: str, model: str, info: str, lag2: bool = False) -> pd.Series:
    sc = pd.read_csv(f"results/{period}_scores{'_lag2' if lag2 else ''}.csv")
    return sc[(sc["model"] == model) & (sc["info"] == info)].set_index("h")["mae"]


def info_ladder() -> None:
    """MAE by horizon: benchmark, best baselines, and the selected weather model under each information set."""
    lines = (("avg5", "none", dict(color=INK, lw=2.2, alpha=0.35), "five-year average (benchmark)"),
             ("arima_fourier", "none", dict(color=GRAY, ls="-", marker="s"), "ARIMA + Fourier (no weather)"),
             ("ols_ar1", "observed_plus_normal", dict(color="#2f6db3", marker="D"), "ols_ar1, observed + normal"),
             ("tvp_nl", "normal", dict(color=RUST, ls=":", marker="s"), "tvp_nl, climatology only"),
             ("tvp_nl", "observed_plus_normal", dict(color=RUST, marker="o"), "tvp_nl, observed + normal (lag 1)"),
             ("tvp_nl", "oracle", dict(color=RUST, ls="--", marker="^", alpha=0.6), "tvp_nl, realized weather (not deployable)"))
    fig, axes = plt.subplots(1, 2, figsize=(WIDTH, 2.3), sharey=True)
    for ax, (title, period) in zip(axes, PERIODS.items()):
        for model, info, style, label in lines:
            v = mae(period, model, info)
            ax.plot(v.index, v.values, label=label, **{"ms": 3.5, "lw": 1.1, **style})
        lag2 = mae(period, "tvp_nl", "observed_plus_normal", lag2=True).loc[1]
        ax.plot([1], [lag2], "o", mfc="white", mec=RUST, ms=5, mew=1.2, label="tvp_nl, observed + normal (lag 2)")
        ax.set_xticks(HORIZONS)
        ax.set_xlabel("Horizon h (report weeks)")
        ax.set_title(title)
    axes[0].set_ylabel("MAE (Bcf)")
    axes[0].set_ylim(0, None)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, ncol=2, loc="upper center", bbox_to_anchor=(0.5, 0.0))
    fig.tight_layout()
    save(fig, "p2_information_ladder")


def coverage_by_season() -> None:
    """80 % interval coverage of tvp_nl by season: contract split conformal vs post-test season-conditional conformal."""
    d = pd.read_csv("posthoc/out/mondrian_by_season.csv")
    d = d[(d["model"] == "tvp_nl") & (d["level"] == 0.8)]
    bars = (("split_conformal", "injection", "#c9ccd3", "split conformal, injection (Apr–Oct)"),
            ("split_conformal", "withdrawal", GRAY, "split conformal, withdrawal (Nov–Mar)"),
            ("mondrian_season", "injection", "#e0b49c", "season-conditional, injection (post-test)"),
            ("mondrian_season", "withdrawal", RUST, "season-conditional, withdrawal (post-test)"))
    fig, axes = plt.subplots(1, 2, figsize=(WIDTH, 2.2), sharey=True)
    x = np.arange(len(HORIZONS))
    for ax, (title, period) in zip(axes, PERIODS.items()):
        p = d[d["period"] == period]
        for k, (method, season, color, label) in enumerate(bars):
            v = p[(p["method"] == method) & (p["season"] == season)].set_index("h").loc[list(HORIZONS), "coverage"]
            ax.bar(x + (k - 1.5) * 0.2, v.values, 0.2, color=color, label=label)
        ax.axhline(0.8, color="k", ls="--", lw=0.8)
        ax.set_xticks(x, [f"h = {h}" for h in HORIZONS])
        ax.set_ylim(0.4, 1.0)
        ax.set_title(title)
    axes[0].set_ylabel("Coverage of 80 % intervals")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, ncol=2, loc="upper center", bbox_to_anchor=(0.5, 0.0))
    fig.tight_layout()
    save(fig, "p3_coverage_by_season")


if __name__ == "__main__":
    information_timeline()
    info_ladder()
    coverage_by_season()
