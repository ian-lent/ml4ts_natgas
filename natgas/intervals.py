"""Conformal prediction intervals on the rolling-origin forecast table (contract §4 and Amendment 1).

Each function takes the cases of ONE (model, information set, horizon) sequence: warm-up rows (calibration only) and the
rows to issue intervals for, with columns target, last_week, forecast, actual, warmup. The conformity score is the absolute
error; a case's score is usable at an origin only once its target has been reported, i.e. target <= that origin's
last_week.
"""
from __future__ import annotations

import math

import numpy as np
import pandas as pd

WINDOW = 104
MIN_CASES = 52
GAMMAS = (0.005, 0.01, 0.05)
# Post-test (2026-12-01): season-conditional pools hold ~22 withdrawal and ~30 injection weeks a year, so the pool is the
# 52 most recent same-season scores, with at least 26.
MONDRIAN_WINDOW = 52
MONDRIAN_MIN_CASES = 26


def conformal_quantile(scores: np.ndarray, alpha: float) -> tuple[float, bool]:
    """The ceil((n+1)(1-alpha))-th smallest score, and whether that rank exceeded n (then the largest score stands in for
    an unbounded interval). alpha >= 1 gives a zero-width interval."""
    n = len(scores)
    rank = math.ceil((n + 1) * (1 - alpha))
    if rank < 1:
        return 0.0, False
    ordered = np.sort(scores)
    return float(ordered[min(rank, n) - 1]), rank > n


def _pools(cases: pd.DataFrame, group: str | None = None, window: int = WINDOW):
    """For each row to issue (in origin order), the scores available at its origin: the `window` most recent reported
    targets, restricted to targets in the row's own `group` when one is given."""
    c = cases.sort_values("target")
    targets = c["target"].to_numpy()
    scores = (c["actual"] - c["forecast"]).abs().to_numpy()
    groups = None if group is None else c[group].to_numpy()
    issue = cases[~cases["warmup"]].sort_values(["last_week", "target"])
    for idx, row in issue.iterrows():
        k = np.searchsorted(targets, np.datetime64(row["last_week"]), side="right")
        pool = scores[:k] if groups is None else scores[:k][groups[:k] == row[group]]
        yield idx, row, pool[max(0, len(pool) - window):]


def _record(row, q: float, capped: bool, n: int, alpha_used: float) -> dict:
    return {"lo": row["forecast"] - q, "hi": row["forecast"] + q, "half_width": q, "capped": capped, "n_cal": n,
            "alpha_used": alpha_used}


def split_conformal(cases: pd.DataFrame, level: float) -> pd.DataFrame:
    return _split(_pools(cases), level, MIN_CASES)


def mondrian_conformal(cases: pd.DataFrame, level: float, group: str) -> pd.DataFrame:
    """Post-test: split conformal calibrated within each value of `group` (e.g. season), so coverage holds per group rather
    than only on average."""
    return _split(_pools(cases, group, MONDRIAN_WINDOW), level, MONDRIAN_MIN_CASES)


def _split(pools, level: float, min_cases: int) -> pd.DataFrame:
    alpha = 1 - level
    out = {}
    for idx, row, pool in pools:
        if len(pool) < min_cases:
            out[idx] = {"lo": np.nan, "hi": np.nan, "half_width": np.nan, "capped": False, "n_cal": len(pool), "alpha_used": alpha}
            continue
        q, capped = conformal_quantile(pool, alpha)
        out[idx] = _record(row, q, capped, len(pool), alpha)
    return pd.DataFrame.from_dict(out, orient="index")


def aci(cases: pd.DataFrame, level: float, gamma: float) -> pd.DataFrame:
    """Gibbs & Candes adaptive conformal inference with delayed feedback: a case's miss updates alpha only once its target
    is reported, applied in target order."""
    alpha_nominal = 1 - level
    alpha_t = alpha_nominal
    pending: list[tuple[pd.Timestamp, bool]] = []
    out = {}
    for idx, row, pool in _pools(cases):
        due = sorted(p for p in pending if p[0] <= row["last_week"])
        for target, miss in due:
            alpha_t += gamma * (alpha_nominal - float(miss))
        pending = [p for p in pending if p[0] > row["last_week"]]
        if len(pool) < MIN_CASES:
            out[idx] = {"lo": np.nan, "hi": np.nan, "half_width": np.nan, "capped": False, "n_cal": len(pool), "alpha_used": alpha_t}
            continue
        q, capped = conformal_quantile(pool, alpha_t)
        out[idx] = _record(row, q, capped, len(pool), alpha_t)
        pending.append((row["target"], abs(row["actual"] - row["forecast"]) > q))
    return pd.DataFrame.from_dict(out, orient="index")


def interval_metrics(rows: pd.DataFrame, level: float) -> dict:
    """Coverage, mean width and mean interval (Winkler) score over rows that received an interval."""
    r = rows.dropna(subset=["lo"])
    alpha = 1 - level
    below = (r["lo"] - r["actual"]).clip(lower=0)
    above = (r["actual"] - r["hi"]).clip(lower=0)
    return {"n": len(r), "missing": int(rows["lo"].isna().sum()), "capped": int(r["capped"].sum()),
            "coverage": float(((r["actual"] >= r["lo"]) & (r["actual"] <= r["hi"])).mean()),
            "width": float((r["hi"] - r["lo"]).mean()),
            "interval_score": float(((r["hi"] - r["lo"]) + (2 / alpha) * (below + above)).mean())}
