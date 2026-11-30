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
fig, ax = plt.subplots(figsize=(8, 4))
order = [("avg5", "none", "5-year average (baseline)"), ("snaive", "none", "Seasonal naive"), ("persistence", "none", "Persistence"),
         ("ols", "observed_plus_normal", "Static weather regression"), ("tvp", "observed_plus_normal", "TVP state-space (novel)"),
         ("tvp", "oracle", "TVP, perfect-weather scenario")]
hs = [1, 2, 4]
width = 0.13
for i, (m, info, label) in enumerate(order):
    vals = [sc[(sc.h == h) & (sc.model == m) & (sc["info"] == info)]["mae"].item() for h in hs]
    ax.bar(np.arange(3) + (i - 2.5) * width, vals, width, label=label, hatch="//" if info == "oracle" else None)
ax.set_xticks(np.arange(3), [f"h = {h} week{'s' if h > 1 else ''}" for h in hs])
ax.set_ylabel("MAE (Bcf)")
ax.set_title("Figure 2. Validation MAE by horizon (209 target weeks, 2020-2023)")
ax.legend(fontsize=7, frameon=False, ncol=2)
fig.tight_layout()
fig.savefig("figures/fig2_validation_mae.png", dpi=150)

# Filtered weather sensitivity through the end of validation, with variances fitted on 2010-2019 only.
train = s.index[s.index <= "2019-12-27"]
upto = s.index[s.index <= "2023-12-29"]
X = design(upto, real.loc[upto, "hdd"].to_numpy(), real.loc[upto, "cdd"].to_numpy())
m = TVP().fit(X[: len(train)], s.loc[train, "d_l48"].to_numpy())
ll, *_ = kalman(X, s.loc[upto, "d_l48"].to_numpy(), m.q, m.r, X.shape[1] + 1)
Q = np.diag(m.q)
b, P = np.zeros(X.shape[1]), np.eye(X.shape[1]) * 1e6
path, band = [], []
for x, yt in zip(X, s.loc[upto, "d_l48"].to_numpy()):
    P = P + Q
    f = x @ P @ x + m.r
    K = P @ x / f
    b = b + K * (yt - x @ b)
    P = P - np.outer(K, x @ P)
    path.append(b[1] / 100)
    band.append(np.sqrt(P[1, 1]) / 100)
path, band = np.array(path), np.array(band)
keep = upto >= "2011-01-07"
fig, ax = plt.subplots(figsize=(9, 3.6))
ax.plot(upto[keep], path[keep], color="#8a3b12")
ax.fill_between(upto[keep], (path - 1.96 * band)[keep], (path + 1.96 * band)[keep], color="#8a3b12", alpha=0.2, lw=0)
ax.axvline(pd.Timestamp("2020-01-03"), color="k", lw=0.6, ls="--")
ax.set_ylabel("Bcf per HDD")
ax.set_title("Figure 3. Filtered HDD coefficient, TVP model (variances fit 2010-2019; 95% state band)")
fig.tight_layout()
fig.savefig("figures/fig3_tvp_hdd_path.png", dpi=150)
print("variances:", "r", round(m.r, 1), "q", np.round(m.q[:3], 4), "converged", m.opt.success)
print("HDD coef 2011, 2019, 2023:", [round(float(path[upto.get_indexer([pd.Timestamp(d)], method='nearest')[0]]), 3) for d in ("2011-06-03", "2019-06-07", "2023-06-02")])
