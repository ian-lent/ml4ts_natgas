"""Origin safety and the test seal: changing anything after an origin's information cutoff must not change its forecast."""
import numpy as np
import pandas as pd
import pytest
from pandas.tseries.holiday import USFederalHolidayCalendar

from natgas.backtest import SealedTestError, run
from natgas.data import OFFICIAL_RELEASES, load_storage, load_weather, release_date
from natgas.info import Climatology, realized_weekly, target_weather
from natgas.models import OLSAR1, TVP, same_date_history

ORIGIN, TARGET = pd.Timestamp("2022-01-13"), pd.Timestamp("2022-01-14")


@pytest.fixture(scope="module")
def raw():
    return load_storage(), load_weather()


def test_observed_plus_normal_ignores_weather_after_cutoff(raw):
    _, w = raw
    before = target_weather(w, Climatology(w), ORIGIN, TARGET, "observed_plus_normal")
    w2 = w.copy()
    w2.loc[w2.index >= ORIGIN, "hdd"] += 50
    assert target_weather(w2, Climatology(w2), ORIGIN, TARGET, "observed_plus_normal") == before
    assert before["days_observed"] == 6  # gas days Fri 01-07 .. Wed 01-12 observed, Thu 01-13 is climatology


def test_two_day_lag_observes_one_day_fewer(raw):
    _, w = raw
    assert target_weather(w, Climatology(w), ORIGIN, TARGET, "observed_plus_normal", lag_days=2)["days_observed"] == 5


def test_training_week_with_a_missing_weather_day_raises(raw):
    _, w = raw
    with pytest.raises(ValueError, match="weather missing"):
        realized_weekly(w.drop(pd.Timestamp("2022-01-12")), pd.DatetimeIndex([TARGET]))


def test_oracle_does_use_the_target_week(raw):
    _, w = raw
    w2 = w.copy()
    w2.loc[w2.index >= ORIGIN - pd.Timedelta(days=1), "hdd"] += 50
    assert target_weather(w2, Climatology(w2), ORIGIN, TARGET, "oracle")["hdd"] == target_weather(w, Climatology(w), ORIGIN, TARGET, "oracle")["hdd"] + 100


def test_weather_models_ignore_storage_after_last_week(raw):
    s, w = raw
    kw = dict(horizons=(1, 2), info_sets=("observed_plus_normal",), models=(OLSAR1, TVP), arima=False)
    base = run(s, w, "2021-01-01", "2021-03-26", **kw)
    s2 = s.copy()
    cut = pd.Timestamp("2021-02-05")
    s2.loc[s2.index > cut, "d_l48"] += 1000
    bumped = run(s2, w, "2021-01-01", "2021-03-26", **kw)
    for model in ("ols_ar1", "tvp"):
        b, p = base[base.model == model], bumped[bumped.model == model]
        early = b["last_week"] <= cut
        np.testing.assert_allclose(b.loc[early, "forecast"], p.loc[early, "forecast"])
        assert not np.allclose(b.loc[~early, "forecast"], p.loc[~early, "forecast"]), f"{model} never saw the new weeks"


def test_test_period_is_sealed(raw):
    s, w = raw
    with pytest.raises(SealedTestError):
        run(s, w, "2023-12-01", "2024-01-05", models=(), arima=False)


def test_release_rule_reproduces_eia_regular_holiday_shifts():
    """The rule must agree with EIA's published 2025-26 shifts except the two irregular ones (a day of mourning, and the
    Monday release after Christmas 2025)."""
    hol = USFederalHolidayCalendar().holidays("2019-01-01", "2027-01-31")
    irregular = {"2025-01-03", "2025-12-19"}
    for week, official in OFFICIAL_RELEASES.items():
        if week in irregular:
            continue
        thursday = pd.Timestamp(week) + pd.Timedelta(days=6)
        rule = thursday - pd.Timedelta(days=1) if thursday in hol else (
            thursday + pd.Timedelta(days=1) if any(thursday - pd.Timedelta(days=d) in hol for d in (1, 2)) else thursday)
        assert rule == pd.Timestamp(official), week
    assert release_date(pd.Timestamp("2021-11-19"), hol)[0] == pd.Timestamp("2021-11-24")  # Thanksgiving week


def test_five_year_average_matches_calendar_date(raw):
    s, _ = raw
    hist = s.loc[:"2022-12-30", "d_l48"]
    target = pd.Timestamp("2023-01-13")
    expected = [s.loc[d, "d_l48"] for d in ("2022-01-14", "2021-01-15", "2020-01-10", "2019-01-11", "2018-01-12")]
    assert same_date_history(hist, target, 5) == expected
