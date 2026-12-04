"""Load the raw files into two tidy frames.

storage: one row per EIA report week (week ending Friday), working gas in Bcf for L48 and the five regions, the weekly
net change (the target), and the release date the change became public.

weather: one row per day, gas-weighted HDD and population-weighted CDD for CONUS (and the nine census divisions).

Working gas is reported "as of 9:00 a.m. Friday" (EIA, ir.eia.gov/ngs/methodology.html), so a report week's flows are the
gas days Friday through Thursday before the week-ending Friday F. The report is normally released the following Thursday
(F + 6 days) at 10:30 ET. Holiday shifts come from `release_date`: EIA's published dates where we have them (2025-2026,
ir.eia.gov/ngs/schedule.html, read 2026-11-30) and otherwise a rule that reproduces every regular-holiday entry on that
schedule: a federal holiday on the release Thursday moves the release to Wednesday; one on the Tuesday or Wednesday before
it moves it to Friday; Monday and Friday holidays leave it on Thursday.
"""
from __future__ import annotations

import os

import pandas as pd

RAW = os.path.join(os.path.dirname(__file__), "..", "data", "raw")
REGIONS = {"R48": "l48", "R31": "east", "R32": "midwest", "R33": "south_central", "R34": "mountain", "R35": "pacific"}
SUB = ["east", "midwest", "south_central", "mountain", "pacific"]
RELEASE_LAG_DAYS = 6
# EIA's published non-Thursday releases, keyed by the week-ending Friday (schedule.html; the last row is also on ngs.html).
OFFICIAL_RELEASES = {
    "2024-12-27": "2025-01-03", "2025-01-03": "2025-01-08", "2025-06-13": "2025-06-18", "2025-11-07": "2025-11-14",
    "2025-11-21": "2025-11-26", "2025-12-19": "2025-12-29", "2025-12-26": "2025-12-31", "2026-11-06": "2026-11-13",
    "2026-11-20": "2026-11-25",
}
OFFICIAL_YEARS = (2025, 2026)


def release_date(week_end: pd.Timestamp, holidays: pd.DatetimeIndex) -> tuple[pd.Timestamp, str]:
    """The release day of the report for `week_end`, and where it came from ("official", "rule" or "regular")."""
    key = week_end.strftime("%Y-%m-%d")
    if key in OFFICIAL_RELEASES:
        return pd.Timestamp(OFFICIAL_RELEASES[key]), "official"
    thursday = week_end + pd.Timedelta(days=RELEASE_LAG_DAYS)
    if thursday.year in OFFICIAL_YEARS:
        return thursday, "official"
    if thursday in holidays:
        return thursday - pd.Timedelta(days=1), "rule"
    if any(thursday - pd.Timedelta(days=d) in holidays for d in (1, 2)):
        return thursday + pd.Timedelta(days=1), "rule"
    return thursday, "regular"


def _eia(code: str) -> pd.Series:
    d = pd.read_excel(os.path.join(RAW, f"NW2_EPG0_SWO_{code}_BCFw.xls"), sheet_name="Data 1", header=2, engine="xlrd")
    d.columns = ["week_end", "stock"]
    return d.set_index(pd.to_datetime(d["week_end"]))["stock"].astype(float)


def load_storage() -> pd.DataFrame:
    """Weekly stocks in Bcf. EIA's dnav file stops carrying the Pacific region after 2026-05-01 while L48 still includes it,
    so Pacific is recovered as L48 minus the other four after that date (flagged in `pacific_implied`)."""
    s = pd.DataFrame({name: _eia(code) for code, name in REGIONS.items()})
    if not (s.index.to_series().diff().dropna() == pd.Timedelta(days=7)).all():
        raise ValueError("EIA weeks are not consecutive Fridays")
    reported = s[["l48", "east", "midwest", "south_central", "mountain"]]
    if reported.isna().any().any():
        raise ValueError(f"missing EIA stocks: {reported[reported.isna().any(axis=1)].index[:5].tolist()}")
    s["pacific_implied"] = s["pacific"].isna()
    s.loc[s["pacific_implied"], "pacific"] = s["l48"] - s[["east", "midwest", "south_central", "mountain"]].sum(axis=1)
    for col in ["l48", *SUB]:
        s[f"d_{col}"] = s[col].diff()
    from pandas.tseries.holiday import USFederalHolidayCalendar
    holidays = USFederalHolidayCalendar().holidays(s.index.min(), s.index.max() + pd.Timedelta(days=14))
    rel = [release_date(we, holidays) for we in s.index]
    s["release"] = [r for r, _ in rel]
    s["release_source"] = [src for _, src in rel]
    return s.iloc[1:]


def _cpc(name: str) -> pd.DataFrame:
    frames = []
    for f in sorted(os.listdir(os.path.join(RAW, "cpc"))):
        if not f.endswith(f"_{name}.txt"):
            continue
        t = pd.read_csv(os.path.join(RAW, "cpc", f), sep="|", skiprows=3, index_col=0)
        frames.append(t.T)
    d = pd.concat(frames)
    d.index = pd.to_datetime(d.index, format="%Y%m%d")
    return d.astype(float).sort_index()


def load_weather() -> pd.DataFrame:
    """Daily degree days: hdd = heating degree days weighted by homes heated with utility gas, cdd = cooling degree days
    weighted by population, both CONUS (degrees F x days, base 65F)."""
    hdd, cdd = _cpc("UtilityGas.Heating"), _cpc("Population.Cooling")
    w = pd.DataFrame({"hdd": hdd["CONUS"], "cdd": cdd["CONUS"]})
    if w.isna().any().any():
        raise ValueError(f"missing CPC days: {w[w.isna().any(axis=1)].index[:5].tolist()}")
    if not (w.index.to_series().diff().dropna() == pd.Timedelta(days=1)).all():
        raise ValueError("CPC days are not consecutive")
    return w
