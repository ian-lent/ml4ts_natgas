# Scope review against the course requirements (2026-11-30)

Status: **MET** (evidence on disk and committed) · **PARTLY** (started; named gap) · **NOT YET** (no result exists).

| Requirement | Status | Evidence | Gap / next action |
|---|---|---|---|
| A clearly defined time-series question | MET | PLAN §1; contract §1–2 | Fix the paper's headline to one question: *How much of the weekly storage change can public weather data forecast before EIA's report, and does a weather model whose sensitivity drifts add anything beyond a regression with error correction?* The drift and interval findings answer parts of it. |
| A documented dataset with genuine temporal ordering | MET | PLAN §2; contract §1; `natgas/data.py`; release calendar | The paper needs a short data table (source, units, coverage, vintage) and must state that the data are the latest vintage, not first prints. |
| A target variable and forecast horizon | MET | `d_l48` (Bcf), h = 1, 2, 4 weeks; origins = EIA release days | — |
| At least one appropriate baseline | MET | persistence, seasonal naive, calendar-aligned 5-year average (the industry reference), ARIMA + Fourier, weather regression on climatology, regression + AR(1) | — |
| At least one more advanced statistical or ML model | MET | Kalman-filter TVP regression (linear and nonlinear), nonlinear weather regression, conformal intervals | No ML model. It is not required, and adding one now would widen the scope (see the scope note below). |
| A temporal training, validation and test design | MET (2026-11-30) | Contract §3 is frozen in commit ebc1180; validation complete; test sealed in code; prospective holdout started (1 issue, 0 scored) | Test opened once (PLAN §5e). The prospective holdout continues weekly. |
| Quantitative model comparison | MET (2026-11-30) | Validation MAE, RMSE, MASE and skill; HLN Diebold–Mariano with Holm; selection under §5; interval scores | Test table, HLN Diebold–Mariano with Holm, block bootstrap and stress periods are all in PLAN §5e. |
| Analysis of errors, uncertainty or limitations | MET (2026-11-30) | Subgroups (season, extreme weeks, holiday-rule weeks); Gaussian vs conformal coverage (Figure 4); lag-2 sensitivity; Card 7.7 audit; limitations drafted in PLAN §6 | Residual and innovation diagnostics, the largest misses (Christmas weeks), and Figures 5 and 6 are in PLAN §5f. The §5.5 flaw is reported as is. |
| A reproducible description of the workflow | PARTLY | README with every command; pinned requirements; fetch script; 14 tests; contract, amendment and results committed | No accessible code link: the repository is local only. An AI disclosure is drafted (PLAN §8) but the "what I personally checked" part is yours to write. |

## Scope note: "a careful study of a focused question"

The project is now at the edge of that guidance. It has nine candidates, three information sets, three horizons, three interval methods and a prospective holdout. Every one of them is evaluated on the same cases under one contract, so nothing is half-evaluated yet. Adding more would change that.

Recommendations:
- **Drop** the stretch items in PLAN §3: hierarchical regional reconciliation, and the gradient-boosting and GRU comparators. Also drop the unused Henry Hub series from the data table.
- **Do not add** the refit-cadence or climatology-window robustness checks that the old outline promised. They are not in the contract (§7 lists lag-2, `avg5_52` and the bootstrap), and adding them now would be an unplanned search.
- **Report** the novel-model result honestly. At h = 1, `tvp_nl` was selected on validation but not "supported" there (Holm p = 0.080), then won significantly on the single pre-registered test. The drifting-coefficient explanation is not supported (a nonlinear regression with error correction does as well on validation).

## Remaining work, in order

1. ~~§5.5 amendment~~: left as is; the flaw is reported (decided 2026-11-30).
2. ~~Open the final test~~: DONE, PLAN §5e.
3. ~~Residual diagnostics and Figure 5~~: DONE, PLAN §5f.
4. Rerun the Card 7.7 audit on the complete evaluation (fresh sub-agent).
5. Write the paper's five sections from PLAN §5c, §5d and the test results.
6. Make the code accessible (push to a repository you choose, or attach a zip without data/raw), and finish the AI disclosure.
7. Keep issuing the prospective holdout each Thursday. Report however many weeks are scored by the deadline, labelled as a small sample.

## Update after the 2026-12-01 multi-agent audit

The audit is in [docs/audit/multi/SYNTHESIS.md](audit/multi/SYNTHESIS.md) and found 0 critical, 6 high, 12 medium and 10 low
issues. Status changes:

- **Research question.** The audit found four inconsistent wordings. One wording is now fixed in
  [docs/CLAIMS.md](CLAIMS.md); use it everywhere.
- **Advanced model.** Still met. The post-test ablation shows that most of the selected Kalman model's h = 1 gain is
  reproduced by a nonlinear regression with error correction, so the paper must not credit drifting coefficients.
- **Quantitative comparison.** Still met. Every h = 1 headline must be reported at weather lag 1 *and* lag 2, because NOAA
  appears to post at D+2.
- **Error and uncertainty analysis.** Met, with a correction: conformal intervals are calibrated only *marginally* (on test
  at h ≥ 2 they cover 0.96–0.99 in injection weeks and 0.44–0.56 in withdrawal weeks; `posthoc/out/coverage_by_season.csv`).
- **Reproducibility.** Partly met, improved:
  - every test table regenerates byte-identically from the saved forecasts (`regenerate_test_tables.py`);
  - the raw-data hashes are in `data/MANIFEST.csv`, the full environment is in `requirements.lock`, and the README is
    complete;
  - **still missing: an accessible code link** (no git remote).
- **Paper deliverables. Not started:** paper, NeurIPS template, page 1 video link, references, AI-use disclosure, and the
  record of human review feedback. See SYNTHESIS §7.
