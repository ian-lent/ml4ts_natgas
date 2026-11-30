# ml4ts_natgas

Forecasting the weekly EIA Lower-48 natural gas storage change from public data, for the ML4TS course project.
The plan, with status labels, is in [docs/PLAN.md](docs/PLAN.md). The course prompt cards used to drive and audit each stage
are in [docs/prompt_cards/](docs/prompt_cards/).

## Reproduce

```bash
python3 -m venv .venv && .venv/bin/pip install pandas numpy scipy statsmodels scikit-learn xlrd matplotlib pytest
.venv/bin/python -m natgas.fetch          # EIA dnav storage .xls + NOAA CPC daily degree days -> data/raw/ (public domain)
.venv/bin/python -W ignore -m pytest -q tests
.venv/bin/python -W ignore run_validation.py   # validation backtest -> results/validation_*.csv (~45 s)
.venv/bin/python -W ignore make_figures.py     # figures/
```

Raw data are U.S. government works (EIA, NOAA CPC) and are fetched by script rather than committed. The test period
(targets 2024-01-05 onward) is sealed: no script in this repository scores it until the evaluation contract is frozen.

## Layout

- `natgas/data.py`: loads storage (L48 + five regions; Pacific recovered after EIA's file stops carrying it on 2026-05-01) and daily weather.
- `natgas/info.py`: what is known at each origin; the three weather information sets; origin-safe climatology.
- `natgas/models.py`: the static weather regression and the time-varying-parameter state-space model (Kalman filter).
- `natgas/backtest.py`: the rolling-origin backtest, scores, interval coverage and Diebold-Mariano tests.
