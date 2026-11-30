"""Preliminary figures (validation-period evidence only; nothing here reads a test-period forecast)."""
import warnings

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from natgas.data import load_storage, load_weather
from natgas.info import realized_weekly
from natgas.models import TVP, design, kalman

warnings.filterwarnings("ignore")
SPLITS = {"train": ("2010-01-08", "2019-12-27"), "validation": ("2020-01-03", "2023-12-29"), "test (sealed)": ("2024-01-05", "2026-11-20")}
COLORS = {"train": "#dfe7f2", "validation": "#f6e7c8", "test (sealed)": "#e9d6e3"}

s, w = load_storage(), load_weather()
real = realized_weekly(w, s.index)
seen = s.index <= "2023-12-29"  # the test period stays sealed, even in exploratory plots

fig, ax = plt.subplots(2, 1, figsize=(11, 6), sharex=True)
for name, (a, b) in SPLITS.items():
    for x in ax:
        x.axvspan(pd.Timestamp(a), pd.Timestamp(b), color=COLORS[name], lw=0, label=name if x is ax[0] else None)
ax[0].plot(s.index[seen], s.loc[seen, "d_l48"], lw=0.8, color="#1f3b5c")
ax[0].axhline(0, color="k", lw=0.5)
ax[0].set_ylabel("Net change (Bcf/week)")
ax[0].set_title("Figure 1. Weekly L48 net change in working gas and degree days (test period withheld)")
ax[0].legend(loc="lower left", ncol=3, fontsize=8, frameon=False)
ax[1].plot(real.index[seen], real.loc[seen, "hdd"], lw=0.8, color="#8a3b12", label="HDD (utility-gas weighted)")
ax[1].plot(real.index[seen], real.loc[seen, "cdd"], lw=0.8, color="#2e7d5b", label="CDD (population weighted)")
ax[1].set_ylabel("Degree days (F-days/week)")
ax[1].legend(loc="upper left", fontsize=8, frameon=False)
fig.tight_layout()
fig.savefig("figures/fig1_series.png", dpi=150)

sc = pd.read_csv("results/validation_scores.csv")
fig, ax = plt.subplots(figsize=(10, 4.6))
order = [("avg5", "none", "5-year average (calendar-aligned)"), ("arima_fourier", "none", "ARIMA(1,0,2) + Fourier, no weather"),
         ("ols", "normal", "Weather regression, climatology only"), ("ols", "observed_plus_normal", "Weather regression"),
         ("ols_ar1", "observed_plus_normal", "Weather regression + AR(1) correction"), ("ols_nl", "observed_plus_normal", "Nonlinear weather (novel)"),
         ("tvp", "observed_plus_normal", "TVP state-space (novel)"), ("tvp_nl", "observed_plus_normal", "TVP, nonlinear (novel)"),
         ("ols_nl", "oracle", "Nonlinear, perfect-weather scenario")]
hs = [1, 2, 4]
width = 0.095
for i, (m, info, label) in enumerate(order):
    vals = [sc[(sc.h == h) & (sc.model == m) & (sc["info"] == info)]["mae"].item() for h in hs]
    ax.bar(np.arange(3) + (i - 4) * width, vals, width, label=label, hatch="//" if info == "oracle" else None)
ax.set_xticks(np.arange(3), [f"h = {h} week{'s' if h > 1 else ''}" for h in hs])
ax.set_ylabel("MAE (Bcf)")
ax.set_title("Figure 2. Validation MAE by horizon, frozen contract (209 target weeks per horizon, 2020-2023)")
ax.legend(fontsize=7, frameon=False, ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.1))
fig.tight_layout()
fig.savefig("figures/fig2_validation_mae.png", dpi=150)

# Filtered HDD state through the end of validation, variances fitted on 2010-2019 only, for the linear and the nonlinear
# design. In the nonlinear design the HDD state is the drifting part of the linear HDD term (HDD^2 and HDD x winter are
# constant states), so a flatter path and a smaller q_HDD mean the static nonlinearity absorbed the seasonal swing.
train = s.index[s.index <= "2019-12-27"]
upto = s.index[s.index <= "2023-12-29"]
y_up = s.loc[upto, "d_l48"].to_numpy()
keep = upto >= "2011-01-07"
fig, axes = plt.subplots(2, 1, figsize=(9, 5.6), sharex=True)
for ax, nl, label in ((axes[0], False, "linear design (tvp)"), (axes[1], True, "nonlinear design (tvp_nl)")):
    X = design(upto, real.loc[upto, "hdd"].to_numpy(), real.loc[upto, "cdd"].to_numpy(), nonlinear=nl)
    m = TVP().fit(X[: len(train)], y_up[: len(train)])
    Q = np.diag(m.q)
    b, P = np.zeros(X.shape[1]), np.eye(X.shape[1]) * 1e6
    path, band = [], []
    for x, yt in zip(X, y_up):
        P = P + Q
        f = x @ P @ x + m.r
        K = P @ x / f
        b = b + K * (yt - x @ b)
        P = P - np.outer(K, x @ P)
        path.append(b[1] / 100)
        band.append(np.sqrt(P[1, 1]) / 100)
    path, band = np.array(path), np.array(band)
    ax.plot(upto[keep], path[keep], color="#8a3b12")
    ax.fill_between(upto[keep], (path - 1.96 * band)[keep], (path + 1.96 * band)[keep], color="#8a3b12", alpha=0.2, lw=0)
    ax.axvline(pd.Timestamp("2020-01-03"), color="k", lw=0.6, ls="--")
    ax.set_ylabel("Bcf per HDD")
    ax.set_title(f"{label}: q_HDD = {m.q[1]:.1f}, converged = {m.opt.success}", fontsize=9)
    print(label, "r", round(m.r, 1), "q", np.round(m.q[:3], 3), "converged", m.opt.success)
fig.suptitle("Figure 3. Filtered HDD state (variances fit 2010-2019; 95% state band; dashed = start of validation)", fontsize=10)
fig.tight_layout()
fig.savefig("figures/fig3_tvp_hdd_path.png", dpi=150)

# Figure 4: 80 % interval coverage on validation, Gaussian vs conformal, per weather model and horizon.
iv = pd.read_csv("results/validation_intervals.csv")
gam = pd.read_csv("results/validation_aci_gamma.csv")
models = ["ols", "ols_ar1", "ols_nl", "tvp", "tvp_nl"]
fig, axes = plt.subplots(1, 3, figsize=(12, 3.8), sharey=True)
for ax, h in zip(axes, (1, 2, 4)):
    sel = iv[(iv.h == h) & (iv.level == 0.8)]
    g = gam[(gam.h == h) & (gam.level == 0.8)].set_index("model")
    series = {"Gaussian (model SD)": [sel[(sel.model == m) & (sel.method == "gauss")]["coverage"].item() for m in models],
              "Split conformal": [sel[(sel.model == m) & (sel.method == "split_conformal")]["coverage"].item() for m in models],
              "ACI (best gamma)": [g.loc[m, "coverage"] for m in models]}
    for i, (label, vals) in enumerate(series.items()):
        ax.bar(np.arange(len(models)) + (i - 1) * 0.27, vals, 0.27, label=label)
    ax.axhline(0.8, color="k", lw=0.8, ls="--")
    ax.set_xticks(np.arange(len(models)), models, rotation=30, fontsize=8)
    ax.set_ylim(0.4, 1.0)
    ax.set_title(f"h = {h}", fontsize=10)
axes[0].set_ylabel("Empirical coverage (nominal 0.80, dashed)")
handles, labels = axes[0].get_legend_handles_labels()
fig.legend(handles, labels, fontsize=8, frameon=False, loc="lower center", ncol=3)
fig.suptitle("Figure 4. Validation coverage of 80% intervals (209 cases per cell; weather information: observed + normal)", fontsize=10)
fig.tight_layout()
fig.subplots_adjust(bottom=0.27)
fig.savefig("figures/fig4_interval_coverage.png", dpi=150)
