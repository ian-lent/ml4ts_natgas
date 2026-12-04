"""What is known at a forecast origin, and the weather each information set supplies for a target week.

Origin: the release day R of the latest report (week ending F; R from natgas.data.release_date). At R the storage record
runs through F and the daily weather record runs through R - WEATHER_LAG_DAYS. The frozen primary assumes CPC posts a
day's degree days by the next morning (lag 1). Local evidence (three file snapshots, docs/audit/multi/) shows posting at D+2,
so the pre-registered lag-2 sensitivity is the realistic deployable case (contract Amendment 2).

Target-week weather is the WINDOW of gas days whose flows a report covers. Working gas is measured at 9:00 a.m. Central time on Friday, so
the week ending F covers Friday F-7 through Thursday F-1 (WINDOW_END_OFFSET = 1). This was fixed from EIA's methodology
and checked on training data only (choose_window.py, results/window_choice.csv).

Weather for a target week under three information sets:
  observed_plus_normal  observed days up to R - lag, origin-safe climatology for the rest  (deployable at the realistic lag)
  normal                climatology for every day                                       (no weather skill at all)
  oracle                every day as observed                                           (a scenario, NOT deployable:
                                                                                         the value of a perfect forecast)
Climatology for a calendar day is the mean over the CLIM_YEARS complete years before the origin's year, smoothed over a
centred CLIM_WINDOW-day window, so it uses nothing at or after the origin.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

CLIM_YEARS = 10
WINDOW_END_OFFSET = 1  # days between the last gas day of the window and the week-ending Friday
WEATHER_LAG_DAYS = 1
CLIM_WINDOW = 15
INFO_SETS = ("observed_plus_normal", "normal", "oracle")
WEATHER_COLS = ("hdd", "cdd")


def _md(index: pd.DatetimeIndex) -> np.ndarray:
    """Calendar-day key (month*100 + day), Feb 29 folded into Feb 28."""
    md = index.month * 100 + index.day
    return np.where(md == 229, 228, md)


class Climatology:
    """Origin-safe daily normals, cached per origin year."""

    def __init__(self, weather: pd.DataFrame):
        self.weather = weather
        self._cache: dict[int, pd.DataFrame] = {}

    def for_year(self, year: int) -> pd.DataFrame:
        if year not in self._cache:
            past = self.weather[(self.weather.index.year >= year - CLIM_YEARS) & (self.weather.index.year < year)]
            if past.index.year.nunique() < CLIM_YEARS:
                raise ValueError(f"climatology for {year} needs {CLIM_YEARS} prior years; have {past.index.year.nunique()}")
            by_md = past.groupby(_md(past.index))[list(WEATHER_COLS)].mean()
            wrapped = pd.concat([by_md.iloc[-CLIM_WINDOW:], by_md, by_md.iloc[:CLIM_WINDOW]])
            self._cache[year] = wrapped.rolling(CLIM_WINDOW, center=True).mean().iloc[CLIM_WINDOW:-CLIM_WINDOW]
        return self._cache[year]


def week_days(week_end: pd.Timestamp, offset: int = WINDOW_END_OFFSET) -> pd.DatetimeIndex:
    end = week_end - pd.Timedelta(days=offset)
    return pd.date_range(end - pd.Timedelta(days=6), end, freq="D")


def target_weather(weather: pd.DataFrame, clim: Climatology, origin: pd.Timestamp, week_end: pd.Timestamp, info: str,
                   lag_days: int = WEATHER_LAG_DAYS) -> dict:
    """Weekly HDD and CDD sums for the target week, plus how many of its days were observed at the origin."""
    days = week_days(week_end)
    cutoff = origin - pd.Timedelta(days=lag_days)
    if info == "oracle":
        known = np.ones(len(days), dtype=bool)
    elif info == "observed_plus_normal":
        known = days <= cutoff
    elif info == "normal":
        known = np.zeros(len(days), dtype=bool)
    else:
        raise ValueError(f"info set {info!r} not in {INFO_SETS}")
    obs = weather.reindex(days)
    if obs[known].isna().any().any():
        raise ValueError(f"weather missing for observed days of week ending {week_end.date()}")
    normal = clim.for_year(origin.year).loc[_md(days)].set_axis(days)
    vals = obs[list(WEATHER_COLS)].where(np.repeat(np.asarray(known)[:, None], len(WEATHER_COLS), axis=1), normal[list(WEATHER_COLS)])
    return {"hdd": float(vals["hdd"].sum()), "cdd": float(vals["cdd"].sum()), "days_observed": int(known.sum())}


def realized_weekly(weather: pd.DataFrame, week_ends: pd.DatetimeIndex, offset: int = WINDOW_END_OFFSET) -> pd.DataFrame:
    """Observed weekly sums, used only for training rows (weeks that ended before the origin). A week with any day missing
    raises rather than summing to a silently low value."""
    out = {}
    for we in week_ends:
        obs = weather.reindex(week_days(we, offset))[list(WEATHER_COLS)]
        if obs.isna().any().any():
            raise ValueError(f"weather missing for days of week ending {we.date()}")
        out[we] = obs.sum()
    return pd.DataFrame(out).T
