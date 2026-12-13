"""Build the methods-and-results guide: charts, tables and key numbers from the committed results, filled into
guide_template.html, rendered to PDF with headless Chrome.

    .venv/bin/python -W ignore docs/guide/build_guide.py

Every {{token}} in the template must be filled (a missing one stops the build). Tables and most headline numbers come from
tokens read out of results/ and posthoc/out/. Some ranges and a few post-test figures in the prose are typed into the
template; the 2026-12-01 audit (docs/audit/multi/agent5_numbers.md) checked them, and the paper must take its numbers from
docs/CLAIMS.md or the CSVs.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, ROOT)
os.chdir(ROOT)

import charts  # noqa: E402
from natgas.data import load_storage  # noqa: E402
from natgas.backtest import training_mase_scale  # noqa: E402

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
PDF = os.path.join(HERE, "ML4TS_natgas_methods_and_results.pdf")
MODEL_ORDER = ["persistence", "snaive", "avg5", "avg5_52", "arima_fourier", "ols", "ols_ar1", "ols_nl", "tvp", "tvp_nl"]
NO_WEATHER = ("persistence", "snaive", "avg5", "avg5_52", "arima_fourier")
NOVEL = ("ols_nl", "tvp", "tvp_nl")


def r(name: str) -> pd.DataFrame:
    return pd.read_csv(os.path.join("results", name))


def fmt(x, nd=2) -> str:
    if isinstance(x, str):
        return x
    if pd.isna(x):
        return "—"
    if isinstance(x, (int, np.integer)):
        return f"{x:,d}".replace("-", "−")
    return f"{x:,.{nd}f}".replace("-", "−")


def table(df: pd.DataFrame, cls: str = "", nd=2, highlight: dict | None = None) -> str:
    head = "".join(f"<th>{c}</th>" for c in df.columns)
    rows = []
    for i, row in df.iterrows():
        cells = []
        for c in df.columns:
            v = row[c]
            txt = fmt(v, nd) if isinstance(v, (int, float, np.floating, np.integer)) and not isinstance(v, bool) else str(v)
            mark = highlight and highlight.get((i, c))
            cells.append(f'<td class="{mark}">{txt}</td>' if mark else f"<td>{txt}</td>")
        rows.append("<tr>" + "".join(cells) + "</tr>")
    return f'<table class="{cls}"><thead><tr>{head}</tr></thead><tbody>{"".join(rows)}</tbody></table>'


def mae_table(scores: pd.DataFrame, selected: dict) -> str:
    rows = []
    for m in MODEL_ORDER:
        info = "none" if m in NO_WEATHER else "observed_plus_normal"
        v = scores[(scores["model"] == m) & (scores["info"] == info)].set_index("h")
        rows.append({"Model": m + (" ★" if m in NOVEL else ""), "Kind": "no weather" if m in NO_WEATHER else "weather (deployable)",
                     **{f"h = {h} MAE": v.loc[h, "mae"] for h in (1, 2, 4)}, **{f"h = {h} MASE": v.loc[h, "mase"] for h in (1,)}})
    for m in ("ols", "tvp_nl"):
        for info, lab in (("normal", "climatology only"), ("oracle", "perfect weather (scenario)")):
            v = scores[(scores["model"] == m) & (scores["info"] == info)].set_index("h")
            rows.append({"Model": f"{m} — {lab}", "Kind": "reference" if info == "normal" else "not deployable",
                         **{f"h = {h} MAE": v.loc[h, "mae"] for h in (1, 2, 4)}, "h = 1 MASE": v.loc[1, "mase"]})
    df = pd.DataFrame(rows)
    hl = {}
    for h in (1, 2, 4):
        idx = df.index[df["Model"].str.replace(" ★", "") == selected[h]][0]
        hl[(idx, f"h = {h} MAE")] = "sel"
    return table(df, "num", highlight=hl)


def tokens() -> dict:
    t: dict[str, str] = {}
    s = load_storage()
    vs, ts = r("validation_scores.csv"), r("test_scores.csv")
    sel = r("validation_selection.csv")
    selected = {int(h): g["selected"].iloc[0] for h, g in sel.groupby("h")}
    t["table_val_mae"] = mae_table(vs, selected)
    t["table_test_mae"] = mae_table(ts, selected)
    t["mase_scale"] = fmt(training_mase_scale(s))

    def mae(sc, m, h, info=None):
        info = info or ("none" if m in NO_WEATHER else "observed_plus_normal")
        return sc[(sc["model"] == m) & (sc["info"] == info) & (sc["h"] == h)]["mae"].item()

    for lab, sc in (("v", vs), ("t", ts)):
        for m in MODEL_ORDER:
            for h in (1, 2, 4):
                t[f"{lab}_{m}_{h}"] = fmt(mae(sc, m, h))
        for m in ("ols", "ols_ar1", "ols_nl", "tvp", "tvp_nl"):
            for h in (1, 2, 4):
                t[f"{lab}_{m}_{h}_oracle"] = fmt(mae(sc, m, h, "oracle"))
                t[f"{lab}_{m}_{h}_normal"] = fmt(mae(sc, m, h, "normal"))
    t["t_tvpnl_vs_avg5_pct"] = fmt(100 * (1 - mae(ts, "tvp_nl", 1) / mae(ts, "avg5", 1)), 0)
    t["t_tvpnl_vs_olsar1_pct"] = fmt(100 * (1 - mae(ts, "tvp_nl", 1) / mae(ts, "ols_ar1", 1)), 0)

    sel_view = sel[["h", "selected", "best_non_novel", "best_non_novel_mae", "novel", "novel_mae", "dm_stat", "p_raw", "p_holm", "supported"]].copy()
    sel_view.columns = ["h", "Selected", "Best non-novel", "Its MAE", "Novel candidate", "Its MAE ", "DM stat", "p (raw)", "p (Holm)", "Supported?"]
    t["table_selection"] = table(sel_view, "num small", nd=4)

    conf = r("test_confirmation.csv")
    cv = conf[["h", "model", "reference", "n", "mae", "ref_mae", "mae_diff", "dm_stat", "p_raw", "p_holm"]].copy()
    cv.columns = ["h", "Model", "Reference", "n", "MAE", "Ref. MAE", "Difference", "DM stat", "p (raw)", "p (Holm)"]
    t["table_test_confirmation"] = table(cv, "num small", nd=4)
    c1 = conf[(conf["h"] == 1) & (conf["model"] == "tvp_nl") & (conf["reference"] == "ols_ar1")].iloc[0]
    t["t_dm_p"] = f"{c1['p_raw']:.4f}"
    t["t_dm_holm"] = f"{c1['p_holm']:.4f}"
    c55 = conf[conf["reference"].str.startswith("ols_nl")].iloc[0]
    t["t_55_p"] = f"{c55['p_raw']:.4f}"
    v55 = r("dryrun_validation_confirmation.csv")
    v55 = v55[v55["reference"].str.startswith("ols_nl")].iloc[0]
    t["v_55_p"] = f"{v55['p_raw']:.4f}"
    vc = sel[(sel["h"] == 1) & (sel["novel"] == "tvp_nl")].iloc[0]
    t["v_dm_p"] = f"{vc['p_raw']:.3f}"
    t["v_dm_holm"] = f"{vc['p_holm']:.3f}"

    boot = pd.concat([r("dryrun_validation_bootstrap.csv").assign(Period="Validation"), r("test_bootstrap.csv").assign(Period="Test")])
    bv = boot[["Period", "h", "model", "reference", "mae_diff", "ci_lo", "ci_hi"]].copy()
    bv.columns = ["Period", "h", "Selected model", "Reference", "MAE difference", "95% low", "95% high"]
    t["table_bootstrap"] = table(bv.reset_index(drop=True), "num small")
    tb = r("test_bootstrap.csv")
    b1 = tb[(tb["h"] == 1) & (tb["reference"] == "ols_ar1")].iloc[0]
    t["t_boot_lo"], t["t_boot_hi"] = fmt(b1["ci_lo"]), fmt(b1["ci_hi"])

    wc = r("window_choice.csv")
    wc.columns = ["Offset (days)", "Gas-day window", "Weeks", "RMSE (Bcf)", "BIC", "HDD coefficient (Bcf/HDD)"]
    t["table_window"] = table(wc, "num", nd=3)
    ac = r("arima_choice.csv").head(6)
    ac.columns = ["p", "q", "AIC", "BIC", "Converged"]
    t["table_arima"] = table(ac, "num", nd=1)

    def coverage_table(file):
        iv = r(file)
        g = r("validation_aci_gamma.csv")
        rows = []
        for m in ("ols", "ols_ar1", "ols_nl", "tvp", "tvp_nl"):
            row = {"Model": m}
            for h in (1, 2, 4):
                for meth, lab in (("gauss", "G"), ("split_conformal", "SC")):
                    row[f"h{h} {lab}"] = iv[(iv["model"] == m) & (iv["h"] == h) & (iv["level"] == 0.8) & (iv["method"] == meth)]["coverage"].item()
                gm = g[(g["model"] == m) & (g["h"] == h) & (g["level"] == 0.8)]["method"].item()
                row[f"h{h} ACI"] = iv[(iv["model"] == m) & (iv["h"] == h) & (iv["level"] == 0.8) & (iv["method"] == gm)]["coverage"].item()
            rows.append(row)
        return table(pd.DataFrame(rows), "num small")
    t["table_cov_val"] = coverage_table("validation_intervals.csv")
    t["table_cov_test"] = coverage_table("test_intervals.csv")
    isel = pd.concat([r("validation_interval_selection.csv").assign(Period="Validation")])
    iv = isel[["Period", "h", "model", "method", "coverage", "width", "interval_score", "note"]].copy()
    iv.columns = ["Period", "h", "Model", "Method", "Coverage (80%)", "Mean width (Bcf)", "Interval score", "Status"]
    t["table_interval_selection"] = table(iv, "num small")
    tiv = r("test_intervals.csv")
    tsel = tiv[tiv["selected"]][["h", "model", "level", "method", "coverage", "width", "interval_score"]].copy()
    tsel.columns = ["h", "Model", "Level", "Method", "Coverage", "Mean width (Bcf)", "Interval score"]
    t["table_test_selected_intervals"] = table(tsel, "num small", nd=3)

    sg = r("test_subgroups.csv")
    st = sg[(sg["by"] == "stress") & sg["model"].isin(["avg5", "arima_fourier", "ols_ar1", "tvp_nl"]) & (sg["group"] != "none")]
    pv = st.pivot_table(index=["h", "group"], columns="model", values="mae").reset_index()
    nn = st.groupby(["h", "group"])["n"].first().reset_index()
    pv = pv.merge(nn, on=["h", "group"])[["h", "group", "n", "avg5", "arima_fourier", "ols_ar1", "tvp_nl"]]
    pv.columns = ["h", "Stress period", "Weeks", "avg5", "arima_fourier", "ols_ar1", "tvp_nl"]
    t["table_stress"] = table(pv, "num small", nd=1)

    l2v, l2t = r("validation_scores_lag2.csv"), r("test_scores_lag2.csv")
    rows = []
    for m in ("ols", "ols_ar1", "ols_nl", "tvp", "tvp_nl"):
        rows.append({"Model": m, "Validation lag 1": mae(vs, m, 1), "Validation lag 2": l2v[(l2v["model"] == m) & (l2v["h"] == 1)]["mae"].item(),
                     "Test lag 1": mae(ts, m, 1), "Test lag 2": l2t[(l2t["model"] == m) & (l2t["h"] == 1)]["mae"].item()})
    t["table_lag2"] = table(pd.DataFrame(rows), "num")

    oos = r("diagnostics_out_of_sample.csv")
    d1 = oos[oos["h"] == 1][["period", "model", "bias", "bias_t_hac", "excess_kurtosis", "jarque_bera_p", "ljung_box_p_lag4",
                             "ljung_box_p_lag13", "ljung_box_p_lag52", "mz_b", "mz_joint_p"]].copy()
    d1.columns = ["Period", "Model", "Bias", "Bias t (HAC)", "Excess kurtosis", "JB p", "LB p (4)", "LB p (13)", "LB p (52)", "MZ slope", "MZ joint p"]
    t["table_diag_oos"] = table(d1, "num small", nd=3)
    ins = r("diagnostics_in_sample.csv")[["model", "series", "mean", "variance", "excess_kurtosis", "ljung_box_p_lag4", "ljung_box_p_lag13", "ljung_box_p_lag52"]].copy()
    ins.columns = ["Model", "Series (training 2010–2019)", "Mean", "Variance", "Excess kurtosis", "LB p (4)", "LB p (13)", "LB p (52)"]
    t["table_diag_ins"] = table(ins, "num small", nd=3)

    fc = pd.concat([pd.read_csv(f"results/{n}_forecasts.csv", parse_dates=["target"]) for n in ("validation", "test")])
    top = fc[(fc["model"] == "tvp_nl") & (fc["info"] == "observed_plus_normal") & (fc["h"] == 1)].copy()
    top["abs"] = top["error"].abs()
    top = top.nlargest(8, "abs")[["target", "actual", "forecast", "error", "days_observed", "release_source"]]
    top["target"] = top["target"].dt.strftime("%Y-%m-%d")
    top.columns = ["Week ending", "EIA reported", "tvp_nl forecast", "Error (actual − forecast)", "Days observed", "Release date source"]
    t["table_top_misses"] = table(top.reset_index(drop=True), "num small", nd=1)

    ex = charts.build_all()
    days = ex["days"]
    dd = pd.DataFrame({"Gas day": [d.strftime("%a %d %b %Y") for d in days], "Observed HDD": ex["obs"],
                       "Climatology HDD": ex["normal"], "Used at the origin": ["observed" if k else "climatology" for k in ex["known"]]})
    t["table_example_days"] = table(dd, "num", nd=1)
    used = np.where(ex["known"], ex["obs"], ex["normal"]).sum()
    t["ex_hdd_used"] = fmt(used, 1)
    t["ex_hdd_oracle"] = fmt(ex["obs"].sum(), 1)
    t["ex_hdd_normal"] = fmt(ex["normal"].sum(), 1)
    rows = ex["rows"].copy()
    rows["model"] = pd.Categorical(rows["model"], MODEL_ORDER)
    ev = rows.sort_values(["info", "model"])[["model", "info", "forecast", "sd", "days_observed", "hdd_in"]]
    ev.columns = ["Model", "Information set", "Forecast (Bcf)", "Model SD (Bcf)", "Days observed", "HDD input"]
    t["table_example_models"] = table(ev.reset_index(drop=True), "num small", nd=2)
    t["ex_actual"] = fmt(rows["actual"].iloc[0], 0)
    t["ex_origin"] = ex["origin"].strftime("%A %d %B %Y")
    t["ex_last"] = ex["last"].strftime("%d %B %Y")
    t["ex_refit"] = pd.Timestamp(rows["refit_week"].iloc[0]).strftime("%d %B %Y")
    from natgas.info import realized_weekly
    from natgas.models import OLS, design
    from natgas.data import load_weather
    w = load_weather()
    rw = pd.Timestamp(rows["refit_week"].iloc[0])
    weeks = s.index[(s.index >= "2010-01-08") & (s.index <= rw)]
    real = realized_weekly(w, weeks)
    m = OLS().fit(design(weeks, real["hdd"].to_numpy(), real["cdd"].to_numpy()), s.loc[weeks, "d_l48"].to_numpy())
    x = design(pd.DatetimeIndex([charts.EXAMPLE_TARGET]), [used], [rows[rows["model"] == "ols"]["cdd_in"].iloc[0]])[0]
    names = ["intercept", "HDD / 100", "CDD / 100", "sin(2πd/365.25)", "cos(2πd/365.25)", "sin(4πd/365.25)", "cos(4πd/365.25)"]
    hc = pd.DataFrame({"Column": names, "x (this week)": x, "β (fit through refit week)": m.beta, "x × β": x * m.beta})
    t["table_hand_calc"] = table(hc, "num", nd=4)
    t["hand_sum"] = fmt(float(x @ m.beta), 3)
    t["hand_saved"] = fmt(rows[(rows["model"] == "ols") & (rows["info"] == "observed_plus_normal")]["forecast"].item(), 3)
    t["hand_n"] = str(len(weeks))

    log = subprocess.run(["git", "log", "--reverse", "--format=%h|%ad|%s", "--date=format:%Y-%m-%d %H:%M"], capture_output=True, text=True, check=True).stdout
    gl = pd.DataFrame([l.split("|", 2) for l in log.strip().splitlines()], columns=["Commit", "Time (local)", "What it records"])
    t["table_git"] = table(gl, "small")
    t["head"] = gl["Commit"].iloc[-1]
    collected = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider", "tests"],
                               capture_output=True, text=True, check=True).stdout
    t["n_tests"] = re.search(r"(\d+) tests? collected", collected).group(1)

    issued = sorted(f for f in os.listdir("results/prospective") if re.fullmatch(r"issued_\d{4}-\d{2}-\d{2}\.csv", f))
    pr = pd.read_csv(os.path.join("results/prospective", issued[-1]))
    pv = pr[pr["model"].isin(["avg5", "arima_fourier", "ols_ar1", "tvp_nl"]) & pr["info"].isin(["none", "observed_plus_normal"])]
    pv = pv[["target", "h", "model", "forecast", "lo80", "hi80", "days_observed"]]
    pv.columns = ["Target week", "h", "Model", "Forecast (Bcf)", "80% low", "80% high", "Days observed"]
    t["table_prospective"] = table(pv.reset_index(drop=True), "num small", nd=1)
    t["prospective_issued"] = pr["issued_at"].iloc[0][:16].replace("T", " ")

    ph = lambda n: pd.read_csv(os.path.join("posthoc", "out", f"{n}.csv")).drop(columns="status")
    l2 = ph("lag2_inference").set_index("period").loc["test"]
    t["lag2_tvpnl"], t["lag2_olsar1"], t["lag2_p"] = fmt(l2["tvp_nl_mae"]), fmt(l2["ols_ar1_mae"]), f"{l2['p']:.4f}"
    t["lag2_lo"], t["lag2_hi"], t["lag2_cov"] = fmt(l2["boot_lo"]), fmt(l2["boot_hi"]), fmt(l2["tvp_nl_gauss80_coverage"])
    ab = ph("ablation")
    pick = lambda period, lag, m, ref: ab[(ab["period"] == period) & (ab["weather_lag"] == lag) & (ab["h"] == 1) & (ab["model"] == m) & (ab["reference"] == ref)].iloc[0]
    t["abl_olsnlar1_test"], t["abl_olsnlar1_p"] = fmt(pick("test", 1, "ols_nl_ar1", "tvp_nl")["mae"]), f"{pick('test', 1, 'ols_nl_ar1', 'tvp_nl')['p']:.3f}"
    t["abl_tvpint_test"], t["abl_tvpint_p"] = fmt(pick("test", 1, "tvp_nl_int", "tvp_nl")["mae"]), f"{pick('test', 1, 'tvp_nl_int', 'tvp_nl')['p']:.3f}"
    av = ab[ab["h"] == 1][["period", "weather_lag", "model", "reference", "n", "mae", "ref_mae", "dm_stat", "p"]].copy()
    av.columns = ["Period", "Weather lag", "Comparator", "Against", "n", "Comparator MAE", "Against MAE", "DM stat", "p"]
    t["table_ablation"] = table(av.reset_index(drop=True), "num small", nd=3)
    rf = ph("refit_2026")[["fit", "nll", "q_hdd", "h", "tvp_nl_test_mae", "ols_ar1_test_mae", "dm_p"]].copy()
    rf.columns = ["2026 refit", "nll", "q_HDD", "h", "tvp_nl test MAE", "ols_ar1 test MAE", "DM p vs ols_ar1"]
    t["table_refit"] = table(rf, "num small", nd=4)
    cs = ph("coverage_by_season")
    cs = cs[cs["level"] == 0.8].groupby(["period", "method", "season", "h"])["coverage"].agg(lambda x: f"{x.min():.2f}–{x.max():.2f}").unstack("h").reset_index()
    cs.columns = ["Period", "Method", "Season", "h = 1", "h = 2", "h = 4"]
    t["table_cov_season"] = table(cs, "small")
    mo = ph("mondrian_by_season")
    mo = mo[mo["level"] == 0.8].groupby(["period", "method", "season", "h"]).agg(
        coverage=("coverage", lambda x: f"{x.min():.2f}–{x.max():.2f}"), width=("width", lambda x: f"{x.min():.0f}–{x.max():.0f}"))
    mo = mo.unstack("h")
    mo.columns = [f"{'Coverage' if c == 'coverage' else 'Width'}, h = {h}" for c, h in mo.columns]
    t["table_mondrian"] = table(mo.reset_index().rename(columns={"period": "Period", "method": "Method", "season": "Season"}), "small")
    sc = pd.read_csv(os.path.join(ROOT, "results", "prospective", "scored.csv"))
    def err(m: str, lag: int, role: str) -> float:
        e = sc[(sc["model"] == m) & (sc["weather_lag_days"] == lag) & (sc["role"] == role)
               & (sc["info"].isin(["observed_plus_normal", "none"]))]["error"]
        if e.empty:
            raise KeyError(f"no scored prospective rows for {m}, lag {lag}, {role}")
        return e.abs().mean()
    t["pro_n"] = str(sc["target"].nunique())
    t["pro_targets"] = ", ".join(sorted(sc["target"].unique()))
    t["pro_tvp1"], t["pro_tvp2"] = fmt(err("tvp_nl", 1, "frozen_issue"), 1), fmt(err("tvp_nl", 2, "frozen_model_lag2"), 1)
    t["pro_ar1_1"], t["pro_ar1_2"] = fmt(err("ols_ar1", 1, "frozen_issue"), 1), fmt(err("ols_ar1", 2, "frozen_model_lag2"), 1)
    t["pro_avg5"] = fmt(err("avg5", 1, "frozen_issue"), 1)
    audit = os.path.join(HERE, "audit_section.html")
    t["audit_section"] = open(audit).read() if os.path.exists(audit) else "<p class='pending'>The final audit is still running.</p>"
    return t


def render(t: dict) -> str:
    html = open(os.path.join(HERE, "guide_template.html")).read()
    missing = sorted(set(re.findall(r"\{\{(\w+)\}\}", html)) - set(t))
    if missing:
        raise KeyError(f"unfilled tokens: {missing}")
    return re.sub(r"\{\{(\w+)\}\}", lambda m_: t[m_.group(1)], html)


def main() -> None:
    for f in ("fig1_series.png", "fig2_validation_mae.png", "fig3_tvp_hdd_path.png", "fig4_interval_coverage.png",
              "fig5_stress_forecasts.png", "fig6_error_diagnostics.png"):
        shutil.copy(os.path.join("figures", f), os.path.join(HERE, "fig", f))
    for f in ("p1_information_timeline.png", "p2_information_ladder.png", "p3_coverage_by_season.png"):
        shutil.copy(os.path.join("figures", "paper", f), os.path.join(HERE, "fig", f))
    out = os.path.join(HERE, "guide.html")
    with open(out, "w") as f:
        f.write(render(tokens()))
    subprocess.run([CHROME, "--headless", "--disable-gpu", "--no-pdf-header-footer", "--virtual-time-budget=15000",
                    f"--print-to-pdf={PDF}", "file://" + out], check=True, capture_output=True)
    print(PDF)


if __name__ == "__main__":
    main()
