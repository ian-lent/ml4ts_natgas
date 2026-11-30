"""Download the public raw files: EIA weekly working-gas storage (key-free dnav .xls) and NOAA CPC daily degree days.

Both are U.S. government works in the public domain. Raw files are not committed; this script rebuilds data/raw/ exactly.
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


def _get(url: str, path: str) -> None:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r, open(path, "wb") as f:
        f.write(r.read())


def main() -> None:
    os.makedirs(os.path.join(RAW, "cpc"), exist_ok=True)
    for code in EIA_CODES:
        _get(EIA_URL.format(code=code), os.path.join(RAW, f"{code}w.xls"))
        time.sleep(1)
    for year in YEARS:
        for name in CPC_FILES:
            _get(CPC_URL.format(year=year, name=name), os.path.join(RAW, "cpc", f"{year}_{name}.txt"))
            time.sleep(0.5)


if __name__ == "__main__":
    main()
