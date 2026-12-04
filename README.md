# ml4ts_natgas

Forecasting the weekly EIA Lower-48 natural gas storage change from public data, for the ML4TS course project.

- [docs/PLAN.md](docs/PLAN.md): the plan and every result so far, with status labels.
- [docs/contract/EVALUATION_CONTRACT.md](docs/contract/EVALUATION_CONTRACT.md): the frozen evaluation contract (Card 7.1).
- [docs/audit/](docs/audit/): both Card 7.7 audits and the 8-agent audit (`multi/SYNTHESIS.md`).
- `docs/prompt_cards/`: the course prompt cards, kept locally and not published (course material).
- [docs/COMMIT_MAP.md](docs/COMMIT_MAP.md): old → new commit hashes after the 2026-12-04 history rewrite.

## Reproduce (Python 3.12.2; direct dependencies in requirements.txt, full environment in requirements.lock)

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.lock
tar -xzf data/raw_snapshot_2026-11-30.tar.gz -C data   # the exact raw files the results were computed from (public domain)
shasum -a 256 -c <(tail -n +2 data/MANIFEST.csv | awk -F, '{print $3"  data/raw/"$1}')   # must print OK x67
# optional: .venv/bin/python -m natgas.fetch  re-downloads the latest vintage, which adds weeks and so will NOT match the manifest
.venv/bin/python -W ignore -m pytest -q tests         # 17 tests, ~1.5 min
.venv/bin/python -W ignore choose_window.py           # training-only weather window -> results/window_choice.csv
.venv/bin/python -W ignore choose_arima.py            # training-only ARIMA order -> results/arima_choice.csv
.venv/bin/python -W ignore run_validation.py          # validation backtest, selection, subgroups, lag 2 (~3 min)
.venv/bin/python -W ignore run_intervals.py           # 2018-19 calibration warm-up + conformal intervals
.venv/bin/python -W ignore run_test.py --dry-run      # the test analysis code, run on validation forecasts
.venv/bin/python -W ignore regenerate_test_tables.py  # every test table from the SAVED test forecasts; must print "identical" x6
.venv/bin/python -W ignore run_diagnostics.py         # residual and innovation diagnostics, figures 5-6
.venv/bin/python -W ignore posthoc/run_posthoc.py     # POST-TEST exploratory diagnostics (see posthoc/README.md)
.venv/bin/python -W ignore make_figures.py            # figures 1-4
.venv/bin/python -W ignore paper_figures.py           # the three paper-width (5.5 in) figures -> figures/paper/
.venv/bin/python -W ignore docs/guide/build_guide.py  # the methods-and-results guide (PDF)
```

**Data.** All raw data are U.S. government works (EIA, NOAA CPC). They are fetched by script and not committed.
`data/raw_snapshot_2026-11-30.tar.gz` (0.3 MB, committed) holds the exact 67 raw files the committed results were computed
from, and `data/MANIFEST.csv` their SHA-256. A fresh fetch returns the latest vintage (new weeks, and any EIA revisions),
so it will not match the manifest; use the snapshot to reproduce the committed results exactly.
`data/fetch_log.csv` records when each file was fetched and its HTTP Last-Modified time.

**Test seal.** The final test (targets from 2024-01-05) was opened once with `run_test.py --open` (commit 75f2c6b), which
now refuses to run again. `regenerate_test_tables.py` reproduces every test table from the saved forecasts without
forecasting.

**Prospective holdout** (contract §6 and Amendment 2). After each Thursday EIA release:

```bash
.venv/bin/python -m natgas.fetch
.venv/bin/python -W ignore -m natgas.prospective issue-amend2   # lag-2 rows + post-test comparators (release day)
.venv/bin/python -W ignore -m natgas.prospective issue          # frozen lag-1 rows, once the day before the release is posted
git add results/prospective data/fetch_log.csv && git commit -m "Prospective issue <origin>"   # before the next release
.venv/bin/python -W ignore -m natgas.prospective score
```

## Layout

- `natgas/data.py`: storage (L48 + five regions; Pacific recovered after EIA's file stops carrying it on 2026-05-01), the release calendar, daily weather.
- `natgas/info.py`: what is known at each origin; the Friday-to-Thursday weather window; the three information sets; the origin-safe climatology.
- `natgas/models.py`: baselines, ARIMA with Fourier terms, the static and nonlinear weather regressions, and the time-varying-parameter state-space models (Kalman filter).
- `natgas/backtest.py`: `Forecaster` (the frozen protocol, one origin at a time), the rolling-origin backtest, scores, MASE, coverage, HLN Diebold-Mariano, Holm.
- `natgas/intervals.py`: split-conformal and adaptive conformal intervals; season-conditional (Mondrian) conformal, post-test.
- `natgas/prospective.py`: the prospective holdout (frozen lag-1 issue; Amendment 2 issue; scoring).
- `posthoc/`: post-test exploratory diagnostics requested by the multi-agent audit.
- `docs/audit/`: the Card 7.7 audits and the 8-agent audit with its synthesis.
