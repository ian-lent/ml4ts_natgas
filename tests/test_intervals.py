"""Conformal intervals: the finite-sample rank, availability at the origin, and ACI's adaptation."""
import numpy as np
import pandas as pd

from natgas.intervals import aci, conformal_quantile, mondrian_conformal, split_conformal


def _cases(errors, h=1, warmup=0):
    """A synthetic sequence: weekly targets, origin last_week = target - h weeks, forecast 0 so the score is |actual|."""
    t = pd.date_range("2018-01-05", periods=len(errors), freq="7D")
    return pd.DataFrame({"target": t, "last_week": t - pd.Timedelta(weeks=h), "forecast": 0.0, "actual": np.asarray(errors, float),
                         "warmup": np.arange(len(errors)) < warmup})


def test_quantile_rank_and_cap():
    scores = np.arange(1.0, 101.0)  # n = 100
    assert conformal_quantile(scores, 0.2) == (81.0, False)  # ceil(101 * 0.8) = 81
    assert conformal_quantile(scores, 0.005) == (100.0, True)  # rank 101 > n: the cap binds and is flagged
    assert conformal_quantile(scores, 1.0) == (0.0, False)


def test_interval_uses_only_reported_targets():
    rng = np.random.default_rng(0)
    errs = rng.normal(0, 10, 200)
    base = split_conformal(_cases(errs, h=2, warmup=104), 0.8)
    bumped_errs = errs.copy()
    bumped_errs[150] = 10_000  # target index 150 is reported at the origin of target index 152 (h = 2), not before
    bumped = split_conformal(_cases(bumped_errs, h=2, warmup=104), 0.8)
    rows = _cases(errs, h=2, warmup=104)
    before = rows.index[(rows["last_week"] < rows.loc[150, "target"]) & ~rows["warmup"]]
    after = rows.index[(rows["last_week"] >= rows.loc[150, "target"]) & ~rows["warmup"]]
    np.testing.assert_array_equal(base.loc[before, "half_width"], bumped.loc[before, "half_width"])
    assert (bumped.loc[after, "half_width"] >= base.loc[after, "half_width"]).all()
    assert bumped.loc[after, "capped"].any() or (bumped.loc[after, "half_width"] > base.loc[after, "half_width"]).any()


def test_aci_with_zero_gamma_is_split_conformal():
    errs = np.random.default_rng(1).normal(0, 10, 220)
    c = _cases(errs, warmup=104)
    np.testing.assert_allclose(aci(c, 0.8, 0.0)["half_width"], split_conformal(c, 0.8)["half_width"])


def test_aci_widens_after_a_regime_shift():
    """Errors jump to 5x their scale: ACI's level rises, so it ends wider than split conformal on the same pool."""
    rng = np.random.default_rng(2)
    errs = np.r_[rng.normal(0, 10, 160), rng.normal(0, 50, 60)]
    c = _cases(errs, warmup=104)
    s, a = split_conformal(c, 0.8), aci(c, 0.8, 0.05)
    assert a["alpha_used"].iloc[-1] < 0.2
    assert a["half_width"].iloc[-10:].mean() > s["half_width"].iloc[-10:].mean()


def test_too_few_cases_gives_no_interval():
    c = _cases(np.ones(60), warmup=10)
    out = split_conformal(c, 0.8)
    assert out["lo"].isna().iloc[0] and out["n_cal"].iloc[0] < 52


def test_mondrian_calibrates_each_group_on_its_own_scores():
    """Winter errors 10x summer errors: each group's interval comes from its own group's scores only."""
    c = _cases(np.ones(300), warmup=150)
    c["season"] = np.where(c["target"].dt.month.isin((11, 12, 1, 2, 3)), "withdrawal", "injection")
    c.loc[c["season"] == "withdrawal", "actual"] = 10.0
    iv = mondrian_conformal(c, 0.8, "season").join(c["season"])
    assert (iv.loc[iv["season"] == "injection", "half_width"] == 1.0).all()
    assert (iv.loc[iv["season"] == "withdrawal", "half_width"] == 10.0).all()
