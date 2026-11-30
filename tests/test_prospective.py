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
