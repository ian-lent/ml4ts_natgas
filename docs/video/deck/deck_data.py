"""Every number the slide deck shows, read from the committed results (run from the repository root)."""
import json
import os

import pandas as pd

from natgas.data import load_storage

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "deck_data.json")
WEATHER = "observed_plus_normal"
H1_MODELS = ("snaive", "persistence", "avg5", "arima_fourier", "ols", "ols_ar1", "tvp_nl")


def mae(scores: pd.DataFrame, model: str, info: str, h: int) -> float:
    return float(scores[(scores["model"] == model) & (scores["info"] == info) & (scores["h"] == h)]["mae"].item())


def info_of(model: str) -> str:
    return "none" if model in ("snaive", "persistence", "avg5", "arima_fourier") else WEATHER


def main() -> None:
    test, val = pd.read_csv("results/test_scores.csv"), pd.read_csv("results/validation_scores.csv")
    lag2 = pd.read_csv("results/test_scores_lag2.csv")
    abl = pd.read_csv("posthoc/out/ablation.csv")
    conf = pd.read_csv("results/test_confirmation.csv")
    sel = pd.read_csv("results/validation_selection.csv")
    l2 = pd.read_csv("posthoc/out/lag2_inference.csv").set_index("period").loc["test"]
    mo = pd.read_csv("posthoc/out/mondrian_by_season.csv")
    s = load_storage()["d_l48"].loc["2010-01-08":"2026-11-20"]

    ab = abl[(abl["period"] == "test") & (abl["weather_lag"] == 1) & (abl["h"] == 1)]
    sel_row = conf[(conf["h"] == 1) & (conf["selected"]) & (conf["reference"] == "ols_ar1")].iloc[0]
    cov = mo[(mo["period"] == "test") & (mo["model"] == "tvp_nl") & (mo["level"] == 0.8) & (mo["season"] != "all")]
    d = {
        "series": {"dates": [x.strftime("%Y-%m-%d") for x in s.index], "values": [float(v) for v in s.values]},
        "series_min": float(s.min()), "series_max": float(s.max()), "n_weeks": int(len(s)),
        "test_h1": {m: mae(test, m, info_of(m), 1) for m in H1_MODELS},
        "val_h1": {m: mae(val, m, info_of(m), 1) for m in H1_MODELS},
        "lag2_h1": {"tvp_nl": float(l2["tvp_nl_mae"]), "ols_ar1": float(l2["ols_ar1_mae"]), "p": float(l2["p"])},
        "horizons": {name: [mae(test, m, i, h) for h in (1, 2, 4)] for name, (m, i) in {
            "avg5": ("avg5", "none"), "arima_fourier": ("arima_fourier", "none"), "ols_ar1": ("ols_ar1", WEATHER),
            "tvp_nl": ("tvp_nl", WEATHER), "tvp_nl_climatology": ("tvp_nl", "normal"), "tvp_nl_oracle": ("tvp_nl", "oracle")}.items()},
        "confirm_h1": {"p_raw": float(sel_row["p_raw"]), "p_holm": float(sel_row["p_holm"])},
        "val_holm_selected": float(sel[(sel["h"] == 1) & (sel["novel"] == "tvp_nl")]["p_holm"].item()),
        "ablation": {m: {"mae": float(g["mae"].iloc[0]), **{f"p_vs_{r}": float(p) for r, p in zip(g["reference"], g["p"])}}
                     for m, g in ab.groupby("model")},
        "coverage": {f"{r['method']}|{r['season']}|{int(r['h'])}": {"coverage": float(r["coverage"]), "width": float(r["width"])}
                     for _, r in cov.iterrows()},
        "test_table": {m: [mae(test, m, info_of(m), h) for h in (1, 2, 4)] for m in
                       ("persistence", "snaive", "avg5", "arima_fourier", "ols", "ols_ar1", "ols_nl", "tvp", "tvp_nl")},
    }
    with open(OUT, "w") as f:
        json.dump(d, f, indent=1)
    print({k: v for k, v in d.items() if k not in ("series", "coverage", "test_table")})
    print({k: round(v["coverage"], 3) for k, v in d["coverage"].items()})


if __name__ == "__main__":
    main()
