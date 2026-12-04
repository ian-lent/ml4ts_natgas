# Claims for the paper (authoritative, 2026-12-01)

Draft the paper from **this file**, not from `docs/PLAN.md`, which is a dated working history. Every number below is copied
from the committed file named beside it.

Source of this file: the multi-agent audit's corrected claim set (`docs/audit/multi/SYNTHESIS.md` §6), checked against the
committed outputs.

Status labels:
- **Confirmatory:** the one pre-specified test.
- **Contract:** computed under the frozen contract.
- **Post-test:** exploratory, `posthoc/`.
- **Descriptive:** no inference.

## Research question (use this wording everywhere)

> Using only public data available at each EIA release (storage history, and NOAA daily degree days observed up to the
> release and climatology after it), how much more accurately than the five-year-average benchmark can the weekly
> Lower-48 storage change be forecast one, two and four reports ahead? And does a Kalman-filter regression with drifting
> coefficients improve the one-report-ahead forecast beyond a static weather regression with one-week error correction?

## Setup facts that every headline must respect

- **When forecasts are made.** A forecast is issued at a release. The h = 1 target is the *next* week, and it is released
  seven days later. h = 1 is therefore not the market's "storage estimate", which is formed the day before the target's
  release.
- **Gas days per target week.** EIA measures stocks at 9:00 a.m. **Central** time on Friday, so a target week covers the
  gas days Friday–Thursday.
  - At h = 1, **5–7** of the 7 gas days are observed under the assumed weather lag 1 (6 on a regular Thursday), and 4–7
    under the realistic lag 2 (one Monday release gives 7).
  - At h ≥ 2 the weather is climatology. The exception is one test case with 3 observed days.
- **Weather lag.**
  - "Lag 1" means weather through the day before the release. It is the pre-registered primary and assumes NOAA posts
    each day by the next morning.
  - Local evidence (three file snapshots) shows posting at D+2, so "lag 2", the pre-registered sensitivity, is the
    realistic deployable figure.
  - **Report both for every h = 1 headline.**
- **Target.** EIA's weekly net change in Lower-48 working gas, latest vintage, *including reclassifications* (for example,
  the week ending 2021-06-11 contains a 51 Bcf Pacific reclassification).
- **Five-year average.** `avg5` is a calendar-aligned *approximation* of EIA's five-year average.
- **Periods.**
  - Training: 2010-01-08 – 2019-12-27.
  - Validation: 2020-01-03 – 2023-12-29, 209 targets per horizon.
  - Test: 2024-01-05 – 2026-11-20, 151 targets per horizon, opened once.

## The single confirmatory comparison

| | Lag 1 (assumed posting) | Lag 2 (realistic) | Source |
|---|---|---|---|
| `tvp_nl` test h = 1 MAE | 13.26 Bcf | 16.02 Bcf | `results/test_scores.csv`, `results/test_scores_lag2.csv` |
| `ols_ar1` (linear weather regression + one-week error correction) | 16.41 | 18.75 | same |
| Difference; DM p (Holm) | −3.15; 0.00022 (0.00066) | −2.72; 0.0001 | `results/test_confirmation.csv`, `posthoc/out/lag2_inference.csv` |
| 8-week block bootstrap, 95 % | [−4.88, −1.30] | [−4.16, −1.32] | `results/test_bootstrap.csv`, `posthoc/out/lag2_inference.csv` |
| Five-year average (approx.) | 31.37 | 31.37 | `results/test_scores.csv` |

**Variance explained (test, h = 1):** the five-year-average approximation alone explains 0.785 of the variance, `tvp_nl` at lag 1 explains 0.967 and `ols_ar1` 0.949 (`posthoc/out/summary_stats.csv`). `tvp_nl` beat `ols_ar1` in 62 % of test weeks and 58 % of validation weeks (`posthoc/out/by_period.csv`).

**How to report it (Contract):**
- `tvp_nl` was selected on validation. On validation it was *inconclusive* against `ols_ar1`: 14.09 vs 15.52, Holm
  p = 0.080, power ≈ 0.49 (`posthoc/out/summary_stats.csv`).
- It was then significantly better on the single pre-registered test.
- Under contract §5.3 it is "selected and test-significant, not 'supported'", and the contract gives it no route to
  "established".
- It meets the contract's *deployment condition* at h = 1 (§8). That is a contract term, not a decision analysis.

**Disclosures that must sit next to this result:**
- **2026 refit.** It reached a local optimum. At the better optimum the test h = 1 MAE is 13.56 and p = 0.0007
  (`posthoc/out/refit_2026.csv`). The saved numbers are the valid output of the frozen estimator.
- **By year.** The test gain is −2.7 to −3.5 Bcf in each year. The validation gain is −1.44. Pooled over both periods it
  is −2.15 (`posthoc/out/by_period.csv`).

## What drives the gain (Post-test)

- **Nonlinear weather plus error correction.** A static nonlinear weather regression with one-week error correction
  (`ols_nl_ar1`) scores 14.13 on test, against `tvp_nl` 13.26 (p = 0.087), and 14.32 against 14.09 on validation
  (p = 0.67). It recovers about 72 % of `tvp_nl`'s test gain over `ols_ar1` (`posthoc/out/ablation.csv`).
- **Intercept-only drift.** Letting only the intercept drift (`tvp_nl_int`) scores 13.47 on test (p = 0.68) and 14.47 on
  validation (p = 0.50).
- **Cold spells.** In both test cold spells the static nonlinear regression `ols_nl` beats `tvp_nl` at h = 1 (January 2024: 24.7 vs 26.9; January 2025: 31.1 vs 37.8; `posthoc/out/stress_full.csv`). The cold-snap skill comes from the nonlinear response, not from drift.
- **Conclusion.** Drift in the weather coefficients is **not shown to improve forecasts**. Say "most of the gain is
  reproduced by standard components (a nonlinear degree-day response and error correction); the remaining difference is
  not significant".
- **The contract's drift condition.** Contract §5.5 was formally met (`tvp_nl` vs `ols_nl`: validation p = 0.0009, test
  p = 0.0015), but the project withdrew the drift claim because that comparator lacks error correction. State this as a
  deliberate, conservative deviation.

## Beyond one week (Contract)

- **Test.** Without a weather forecast, no model is distinguishable from the five-year average. The selected
  `arima_fourier` scores 32.62 (h = 2) and 32.83 (h = 4) against 31.37. The differences are +1.25 [−1.34, 4.35] and +1.46
  [−0.98, 4.44] (`results/test_bootstrap.csv`). This is non-rejection, not equivalence.
- **Validation.** `arima_fourier` was lower: 27.07 against 29.48.
- **Realized-weather reference scenario.** This is model-specific and not deployable. With the target week's weather
  known, `tvp_nl` scores 12.97 (h = 2) and 13.91 (h = 4) on test (`results/test_scores.csv`, info `oracle`). The value of
  a real weather forecast was not measured.
- **The h = 1 version** of the scenario is 11.64 on test and 13.49 on validation. It equals a day-before-release nowcast at
  a later origin. Report it descriptively and never rank it.

## Intervals (Contract and post-test)

- **Gaussian.** Model-based 80 % intervals under-cover at h ≥ 2 (test 0.52–0.61) because they treat the target week's
  weather as known. With perfect weather they cover 0.64–0.86 in withdrawal weeks (`posthoc/out/coverage_by_season.csv`).
- **Split conformal.** It restores *marginal* 80 % coverage (test 0.76–0.83 across weather models and horizons, `results/test_intervals.csv`).
  - **It is not calibrated by season.** At h ≥ 2 on test it covers 0.96–0.99 in injection weeks and 0.44–0.56 in
    withdrawal weeks (`posthoc/out/coverage_by_season.csv`, Post-test).
- **Selected h = 1 interval.** `tvp_nl` Gaussian covers 0.742 on validation (155 of 209; exact binomial p = 0.038 against 0.80), 0.77 on test,
  and 0.68 on test at lag 2.
- **ACI.** On the γ grid used it was no better than split conformal, and usually slightly worse.
- **Season-conditional (Mondrian) conformal, Post-test.** Calibrating within season (the 52 most recent same-season
  scores) restores 80 % coverage *in each season*: test 0.75–0.85 in both injection and withdrawal weeks at every horizon
  and weather model (validation 0.78–0.84). The price is honest width: test withdrawal intervals widen from 85–113 to
  165–209 Bcf at h ≥ 2, and injection intervals narrow from 94–126 to 45–64 (`posthoc/out/mondrian_by_season.csv`).
  It was added after the final audit and is not a contract result; present it as the remedy, not as a finding.

## Methods wording for the paper (exact)

- **Diebold–Mariano.** Loss = absolute error. Variance: Newey–West with Bartlett weights at lag max(h − 1, 1), then the
  Harvey–Leybourne–Newbold small-sample factor, referred to Student t(n − 1), two-sided. This is a hybrid (HLN's factor
  assumes a rectangular kernel at lag h − 1); say so. The Holm family is the three pre-specified candidates (`ols_nl`,
  `tvp`, `tvp_nl`) against the best pre-specified baseline, separately at each horizon. For the headline (`tvp_nl` vs
  `ols_ar1`, test h = 1) p ≤ 0.0004 at every Newey–West lag 0–13 (`posthoc/out/dm_bandwidth.csv`). For persistent loss
  differences the short lag understates p (on test the §5.5 comparison, p = 0.0015 at the pre-registered lag, ranges 0.0003–0.016 over lags 0–13). The
  models are nested and estimated on expanding windows, so this is a test of equal forecast accuracy at the estimated
  parameters, in the Giacomini–White sense, not of the population models.
- **TVP likelihood.** "Approximate-diffuse likelihood": the state starts at 0 with variance 10⁶·I, and the first k + 1
  innovations are dropped. Because January-start design rows are rank-deficient, the diffuse prior still affects a few
  early steps; with an exact-diffuse start (burn = 52) validation forecasts move by ≤ 0.5 Bcf and validation MAE by ≤ 0.03 Bcf (`docs/audit/multi/agent3_code.md`).
- **Missing data.** A missing EIA stock, a missing weather day in any training week, or a missing forecast error raises
  an error; nothing is filled silently (S-25, added 2026-12-01; all committed results were unaffected).

## Scope and limits that must appear

- **Coverage of the study.**
  - The Lower-48 aggregate and CONUS degree days only.
  - One test window of about three winters.
  - No supply, LNG, power-burn or holiday inputs.
  - No comparison with the analyst consensus (it was not collected; do **not** state its accuracy).
- **Data limits.**
  - Latest-vintage EIA data, not the first print.
  - Release dates before 2025 come from a rule.
  - "Pre-specified in a version-controlled contract (local timestamps)", not independently timestamped.
- **Holdout and reporting.**
  - The prospective holdout is descriptive until 87 h = 1 weeks are scored (Amendment 2; 81–85 weeks give 80 % power at the test effect, `posthoc/out/summary_stats.csv`). State N at submission.
  - Every post-test analysis is in `posthoc/` and is reported in full; none is a contract result.

## Wording that must not appear

These phrases overclaim, or have no source:
- "novel" (for the TVP, the nonlinear terms or the conformal intervals)
- "state-space approach" as the contribution
- "untouched test"
- "established"
- "pre-registered" without the local-timestamp qualifier
- "floor" or "bound" for the perfect-weather scenario
- "a weather forecast is the largest missing input"
- "weather explains most of the variance" (the calendar alone explains 0.785 of test variance)
- "systematic holiday drop in demand" (write: "Christmas weeks show large positive errors in validation and test,
  consistent with an omitted holiday effect; 2022-12-30 is confounded by Winter Storm Elliott")
- any analyst-consensus magnitude
- "distribution-free calibration" for time-series conformal intervals
- "calibrated" without "marginally" (for the contract's split conformal intervals)

## Contribution statement (suggested)

A leakage-audited, release-calendar-aware public benchmark for the weekly U.S. storage report, with:
- pre-specified evaluation;
- an information ladder by horizon;
- intervals checked by season.

The honest findings:
- Observed weather more than halves one-week-ahead error against the five-year average. The realistic lag-2 figure is
  16.02 against 31.37.
- Most of the remaining gain from the selected Kalman model is reproduced by a nonlinear response plus error correction.
- Without a weather forecast nothing beats the five-year average beyond one week.
- Conformal intervals are calibrated only marginally, not by season; calibrating within season (post-test) fixes this.
