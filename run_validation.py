"""Validation run under docs/contract/EVALUATION_CONTRACT.md (targets 2020-01-03 .. 2023-12-29). The test period is sealed
by natgas.backtest.run. Writes results/validation_*.csv and prints the contract's §5 selection outcome."""
import time
import warnings

import numpy as np
import pandas as pd

from natgas.backtest import coverage, dm_test, holm, run, scores, training_mase_scale
from natgas.data import load_storage, load_weather
from natgas.models import OLS, OLSAR1, OLSNL, TVP, TVPNL

warnings.filterwarnings("ignore")
VAL = ("2020-01-03", "2023-12-29")
NOVEL = ("ols_nl", "tvp", "tvp_nl")
NON_NOVEL = ("persistence", "snaive", "avg5", "arima_fourier", "ols", "ols_ar1")
SIMPLICITY = ("persistence", "snaive", "avg5", "arima_fourier", "ols", "ols_ar1", "ols_nl", "tvp", "tvp_nl")
TIE_BCF = 0.5


def eligible(fc: pd.DataFrame) -> pd.DataFrame:
    keep = (fc["info"] == "observed_plus_normal") | ((fc["info"] == "none") & (fc["model"] != "avg5_52"))
    return fc[keep]


def select(fc: pd.DataFrame) -> pd.DataFrame:
    out = []
    for h, g in eligible(fc).groupby("h"):
        errs = g.pivot_table(index="target", columns="model", values="error")
        mae = errs.abs().mean()
        best = mae.min()
        near = [m for m in SIMPLICITY if m in mae and mae[m] <= best + TIE_BCF]
        ref = mae[list(NON_NOVEL)].idxmin()
        raw = {m: dm_test(errs[m].to_numpy(), errs[ref].to_numpy(), h)[1] for m in NOVEL}
        adj = holm(raw)
        for m in NOVEL:
            stat = dm_test(errs[m].to_numpy(), errs[ref].to_numpy(), h)[0]
            out.append({"h": h, "selected": near[0], "best_non_novel": ref, "best_non_novel_mae": mae[ref],
                        "novel": m, "novel_mae": mae[m], "dm_stat": stat, "p_raw": raw[m], "p_holm": adj[m],
                        "supported": bool(mae[m] < mae[ref] and adj[m] < 0.05)})
    return pd.DataFrame(out)


def subgroups(fc: pd.DataFrame, storage: pd.DataFrame) -> pd.DataFrame:
    thresh = storage.loc[:"2019-12-27", "d_l48"].abs().quantile(0.9)
    f = eligible(fc).copy()
    f["season"] = np.where(f["target"].dt.month.isin([11, 12, 1, 2, 3]), "withdrawal", "injection")
    f["extreme"] = f["actual"].abs() > thresh
    rows = []
    for col in ("season", "extreme", "release_source"):
        g = f.groupby(["h", "model", col])["error"]
        rows.append(pd.DataFrame({"n": g.size(), "mae": g.apply(lambda e: e.abs().mean())}).reset_index().rename(columns={col: "group"}).assign(by=col))
    return pd.concat(rows)


if __name__ == "__main__":
    t0 = time.time()
    s, w = load_storage(), load_weather()
    fc = run(s, w, *VAL)
    fc.to_csv("results/validation_forecasts.csv", index=False)
    scale = training_mase_scale(s)
    sc = scores(fc, scale)
    sc.to_csv("results/validation_scores.csv", index=False)
    coverage(fc).to_csv("results/validation_coverage.csv", index=False)
    sel = select(fc)
    sel.to_csv("results/validation_selection.csv", index=False)
    subgroups(fc, s).to_csv("results/validation_subgroups.csv", index=False)
    lag2 = run(s, w, *VAL, info_sets=("observed_plus_normal",), models=(OLS, OLSAR1, OLSNL, TVP, TVPNL), arima=False, lag_days=2)
    scores(lag2, scale).to_csv("results/validation_scores_lag2.csv", index=False)
    pd.set_option("display.width", 220)
    print(f"MASE scale (training seasonal-naive MAE): {scale:.2f} Bcf")
    print(sc[sc["info"].isin(["none", "observed_plus_normal"])].pivot_table(index="model", columns="h", values="mae").round(2))
    print(sel.round(4).to_string(index=False))
    print(f"{time.time() - t0:.0f}s")
