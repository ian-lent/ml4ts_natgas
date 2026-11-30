# ml4ts_natgas

Forecasting the weekly EIA Lower-48 natural gas storage change from public data, for the ML4TS course project.

- [docs/PLAN.md](docs/PLAN.md): the plan and every result so far, with status labels.
- [docs/contract/EVALUATION_CONTRACT.md](docs/contract/EVALUATION_CONTRACT.md): the frozen evaluation contract (Card 7.1).
- [docs/audit/](docs/audit/): the Card 7.7 audit.
- [docs/prompt_cards/](docs/prompt_cards/): the course prompt cards.

## Reproduce (Python 3.12; versions pinned in requirements.txt)

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m natgas.fetch                      # EIA dnav storage .xls + NOAA CPC daily degree days 2007- -> data/raw/
.venv/bin/python -W ignore -m pytest -q tests         # origin safety, test seal, calendar, intervals, prospective (~1 min)
.venv/bin/python -W ignore choose_window.py           # training-only weather-window check -> results/window_choice.csv
.venv/bin/python -W ignore choose_arima.py            # training-only ARIMA order -> results/arima_choice.csv
.venv/bin/python -W ignore run_validation.py          # validation backtest, selection, subgroups, lag-2 (~3 min)
.venv/bin/python -W ignore run_intervals.py           # 2018-19 calibration warm-up + conformal intervals (~1 min)
.venv/bin/python -W ignore make_figures.py            # figures/fig1-fig4
```

**Data.** All raw data are U.S. government works (EIA, NOAA CPC). They are fetched by script, not committed. EIA's dnav
files hold the latest vintage, so a later fetch can differ slightly where EIA has revised history. Each prospective
issue records SHA-256 hashes of the raw files it read.

**Test seal.** Targets from 2024-01-05 onward are the final test period. `natgas.backtest.run` refuses them unless called
with `unseal=True`, which the contract (§6) allows once.

**Prospective holdout.** After each Thursday EIA release:

```bash
.venv/bin/python -m natgas.fetch && .venv/bin/python -W ignore -m natgas.prospective issue
git add results/prospective && git commit -m "Prospective issue <origin>"    # before the next release
.venv/bin/python -W ignore -m natgas.prospective score
```

## Layout

- `natgas/data.py`: storage (L48 + five regions; Pacific recovered after EIA's file stops carrying it on 2026-05-01), the release calendar, daily weather.
- `natgas/info.py`: what is known at each origin; the Friday-to-Thursday weather window; the three information sets; the origin-safe climatology.
- `natgas/models.py`: baselines, ARIMA with Fourier terms, the static and nonlinear weather regressions, and the time-varying-parameter state-space models (Kalman filter).
- `natgas/backtest.py`: `Forecaster` (the frozen protocol, one origin at a time), the rolling-origin backtest, scores, MASE, coverage, HLN Diebold-Mariano, Holm.
- `natgas/intervals.py`: split-conformal and adaptive conformal intervals.
- `natgas/prospective.py`: the prospective holdout.
