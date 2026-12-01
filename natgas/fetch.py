"""Download the public raw files: EIA weekly working-gas storage (key-free dnav .xls) and NOAA CPC daily degree days.

Both are U.S. government works in the public domain. Raw files are not committed. EIA's dnav files hold the latest
vintage, so a later fetch can differ where EIA has revised history; data/MANIFEST.csv records the SHA-256 of the files the
committed results were computed from. Each fetch appends the time, HTTP Last-Modified and last data day of every file to
data/fetch_log.csv (contract Amendment 2: monitoring when NOAA CPC actually posts each day).
    python -m natgas.fetch
"""
from __future__ import annotations

import os
import time
import urllib.request

UA = "ml4ts-natgas-research/0.1 (academic coursework)"
RAW = os.path.join(os.path.dirname(__file__), "..", "data", "raw")
EIA_URL = "https://www.eia.gov/dnav/ng/hist_xls/{code}w.xls"
CPC_URL = "https://ftp.cpc.ncep.noaa.gov/htdocs/degree_days/weighted/daily_data/{year}/{name}.txt"
# Lower 48 and the five EIA storage regions (EIA's own codes; R33 is South Central, R34 Mountain, R35 Pacific).
EIA_CODES = [f"NW2_EPG0_SWO_{r}_BCF" for r in ("R48", "R31", "R32", "R33", "R34", "R35")]
CPC_FILES = ("UtilityGas.Heating", "Population.Cooling", "Population.Heating")
YEARS = range(2007, 2027)  # climatology for the 2017 warm-up origins needs 2007 onward


LOG = os.path.join(os.path.dirname(__file__), "..", "data", "fetch_log.csv")


def _get(url: str, path: str) -> str:
    """Download url to path and return the server's Last-Modified header."""
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r, open(path, "wb") as f:
        f.write(r.read())
        return r.headers["Last-Modified"]


def _last_cpc_day(path: str) -> str:
    with open(path) as f:
        header = next(line for line in f if line.startswith("Region|"))
    return header.strip().split("|")[-1]


def _log(rows: list[dict]) -> None:
    import csv
    new = not os.path.exists(LOG)
    with open(LOG, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["fetched_at", "file", "last_modified", "last_data_day"])
        if new:
            w.writeheader()
        w.writerows(rows)


def main() -> None:
    from datetime import datetime, timezone
    os.makedirs(os.path.join(RAW, "cpc"), exist_ok=True)
    rows = []
    for code in EIA_CODES:
        modified = _get(EIA_URL.format(code=code), os.path.join(RAW, f"{code}w.xls"))
        rows.append({"fetched_at": datetime.now(timezone.utc).isoformat(), "file": f"{code}w.xls", "last_modified": modified, "last_data_day": ""})
        time.sleep(1)
    for year in YEARS:
        for name in CPC_FILES:
            path = os.path.join(RAW, "cpc", f"{year}_{name}.txt")
            modified = _get(CPC_URL.format(year=year, name=name), path)
            rows.append({"fetched_at": datetime.now(timezone.utc).isoformat(), "file": f"cpc/{year}_{name}.txt",
                         "last_modified": modified, "last_data_day": _last_cpc_day(path)})
            time.sleep(0.5)
    _log(rows)


if __name__ == "__main__":
    main()
