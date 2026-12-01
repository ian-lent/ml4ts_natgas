"""A prospective issue must equal what the frozen backtest produces at the same origin, and ignore everything after it."""
import numpy as np
import pandas as pd
import pytest

from natgas.data import load_storage, load_weather
from natgas.prospective import issue

LAST = pd.Timestamp("2021-02-05")
NOW = pd.Timestamp("2021-02-10", tz="America/New_York")


@pytest.fixture(scope="module")
def raw():
    return load_storage(), load_weather()


@pytest.fixture(scope="module")
def issued(raw):
    s, w = raw
    return issue(s.loc[:LAST], w, NOW)


def test_issue_matches_the_committed_validation_rows(issued):
    old = pd.read_csv("results/validation_forecasts.csv", parse_dates=["last_week", "target"])
    old = old[(old["last_week"] == LAST) & old["info"].isin(["observed_plus_normal", "none"])]
    key = ["target", "h", "model", "info"]
    m = old.merge(issued[key + ["forecast", "sd"]], on=key, suffixes=("_bt", "_pr"))
    assert len(m) == len(old) > 0
    np.testing.assert_allclose(m["forecast_bt"], m["forecast_pr"], atol=1e-9)


def test_issue_ignores_weather_after_cutoff_and_later_reports(raw, issued):
    s, w = raw
    w2 = w.copy()
    cutoff = issued["weather_cutoff"].iloc[0]
    w2.loc[w2.index > cutoff, ["hdd", "cdd"]] += 40
    again = issue(s.loc[:LAST], w2, NOW)
    np.testing.assert_allclose(again["forecast"], issued["forecast"])
    assert (issued["target"] > LAST).all() and (issued["origin"] == s.loc[LAST, "release"]).all()


def test_amendment2_rows_match_the_lag2_backtest_and_skip_unposted_days(raw):
    """Amendment 2: lag-2 rows equal the lag-2 backtest at the same origin; lag-1 comparator rows appear only when the day
    before the release is on file."""
    from natgas.backtest import run
    from natgas.models import OLSAR1
    from natgas.prospective import issue_amend2
    s, w = raw
    origin = s.loc[LAST, "release"]
    w_d2 = w.loc[: origin - pd.Timedelta(days=2)]
    out = issue_amend2(s.loc[:LAST], w_d2, NOW)
    assert set(out["weather_lag_days"]) == {2}
    bt = run(s, w, "2021-01-29", "2021-03-05", info_sets=("observed_plus_normal",), models=(OLSAR1,), arima=False, lag_days=2)
    bt = bt[(bt["last_week"] == LAST) & (bt["model"] == "ols_ar1")].set_index("target")["forecast"]
    pr = out[(out["model"] == "ols_ar1")].set_index("target")["forecast"]
    np.testing.assert_allclose(pr.loc[bt.index], bt, atol=1e-9)
    assert {"ols_nl_ar1", "tvp_nl_int"} <= set(out["model"])
    full = issue_amend2(s.loc[:LAST], w, NOW)
    assert set(full[full["role"] == "post_test_comparator"]["weather_lag_days"]) == {1, 2}
