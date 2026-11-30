# Scope review against the course requirements (2026-11-30)

Status: **MET** (evidence on disk and committed) · **PARTLY** (started; named gap) · **NOT YET** (no result exists).

| Requirement | Status | Evidence | Gap / next action |
|---|---|---|---|
| A clearly defined time-series question | MET | PLAN §1; contract §1–2 | Fix the paper's headline to one question: *How much of the weekly storage change can public weather data forecast before EIA's report, and does a weather model whose sensitivity drifts add anything beyond a regression with error correction?* The drift and interval findings answer parts of it. |
| A documented dataset with genuine temporal ordering | MET | PLAN §2; contract §1; `natgas/data.py`; release calendar | The paper needs a short data table (source, units, coverage, vintage) and must state that the data are the latest vintage, not first prints. |
| A target variable and forecast horizon | MET | `d_l48` (Bcf), h = 1, 2, 4 weeks; origins = EIA release days | — |
| At least one appropriate baseline | MET | persistence, seasonal naive, calendar-aligned 5-year average (the industry reference), ARIMA + Fourier, weather regression on climatology, regression + AR(1) | — |
| At least one more advanced statistical or ML model | MET | Kalman-filter TVP regression (linear and nonlinear), nonlinear weather regression, conformal intervals | No ML model. It is not required, and adding one now would widen the scope (see the scope note below). |
| A temporal training, validation and test design | PARTLY | Contract §3 is frozen in commit 90531dd; validation complete; test sealed in code; prospective holdout started (1 issue, 0 scored) | **The final test has not been opened.** It is the single most important remaining step. |
| Quantitative model comparison | PARTLY | Validation MAE, RMSE, MASE and skill; HLN Diebold–Mariano with Holm; selection under §5; interval scores | Test-period table (one run). Block-bootstrap CIs on MAE differences (contract §7) not run. Stress periods (Uri, Freeport, Jan 2024–25) not reported. |
| Analysis of errors, uncertainty or limitations | PARTLY | Subgroups (season, extreme weeks, holiday-rule weeks); Gaussian vs conformal coverage (Figure 4); lag-2 sensitivity; Card 7.7 audit; limitations drafted in PLAN §6 | Residual and innovation diagnostics (ACF of residuals, Cards 4.1 and 5.1) not done. Worst-week table and Figure 5 (forecasts around origins, including Uri) not done. The flawed §5.5 drift test still needs a decision. |
| A reproducible description of the workflow | PARTLY | README with every command; pinned requirements; fetch script; 14 tests; contract, amendment and results committed | No accessible code link: the repository is local only. An AI disclosure is drafted (PLAN §8) but the "what I personally checked" part is yours to write. |

## Scope note: "a careful study of a focused question"

The project is now at the edge of that guidance. It has nine candidates, three information sets, three horizons, three interval methods and a prospective holdout. Every one of them is evaluated on the same cases under one contract, so nothing is half-evaluated yet. Adding more would change that.

Recommendations:
- **Drop** the stretch items in PLAN §3: hierarchical regional reconciliation, and the gradient-boosting and GRU comparators. Also drop the unused Henry Hub series from the data table.
- **Do not add** the refit-cadence or climatology-window robustness checks that the old outline promised. They are not in the contract (§7 lists lag-2, `avg5_52` and the bootstrap), and adding them now would be an unplanned search.
- **Report** the novel-model result honestly as validation-supported only at h = 1, and not significant against error correction.

## Remaining work, in order

1. Decide on the §5.5 drift-test amendment (or leave it and report the flaw).
2. Open the final test once, under contract §6, scoring every candidate.
3. Contract §7 items: block-bootstrap CIs; stress-period table; residual and innovation diagnostics; Figure 5.
4. Rerun the Card 7.7 audit on the complete evaluation (fresh sub-agent).
5. Write the paper's five sections from PLAN §5c, §5d and the test results.
6. Make the code accessible (push to a repository you choose, or attach a zip without data/raw), and finish the AI disclosure.
7. Keep issuing the prospective holdout each Thursday. Report however many weeks are scored by the deadline, labelled as a small sample.
