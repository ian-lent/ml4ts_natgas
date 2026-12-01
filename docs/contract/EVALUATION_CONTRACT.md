# Evaluation contract (ML4TS Prompt Card 7.1)

**Frozen by the git commit that adds this file** (2026-11-30). Any later change to this file, the candidate set, the
selection rule, the metrics or the test-use policy must be a new commit recorded in the change log at the end. Results
produced under an amended contract are reported as such.

Written after the Card 7.7 audit of the preliminary run ([docs/audit/audit_7.7_preliminary.md](../audit/audit_7.7_preliminary.md)).
That means validation-period results already exist for some candidates; §8 discloses exactly which.

## 1. Task and data specification

| Item | Specification |
|---|---|
| Target | Weekly net change in Lower-48 working gas in underground storage, `d_l48` = S_t − S_{t−1}, in Bcf. Positive = net injection. |
| Timestamp | Week ending Friday t. EIA measures stocks "as of 9:00 a.m. Friday" (ir.eia.gov/ngs/methodology.html), so week t covers the gas days Friday t−7 through Thursday t−1. |
| Timezone | EIA releases at 10:30 a.m. ET (12:00 p.m. on shifted days). CPC days are calendar days. |
| Source and vintage | EIA dnav `NW2_EPG0_SWO_R48_BCF`, latest vintage. Revisions and reclassifications are folded in; this is a limitation, not modelled. |
| Missing values | None in L48. If one appears, the run fails loudly; nothing is imputed. Pacific after 2026-05-01 is recovered as L48 minus four regions (regional work only). |
| Predictors | Daily CONUS heating degree days weighted by homes heated with utility gas; daily CONUS population-weighted cooling degree days (NOAA CPC); calendar terms. Nothing else. |
| Frequency | Weekly target; daily weather aggregated to the target's Friday–Thursday window. |

## 2. Origins, horizons, information

| Item | Specification |
|---|---|
| Origin schedule | The release day of each report (`natgas.data.release_date`). This is EIA's published date for 2025–2026. Earlier years use the rule "Thursday holiday → Wednesday; Tuesday or Wednesday holiday → Friday; otherwise Thursday", which reproduces every regular-holiday shift EIA published for 2025–26. Each forecast row records whether its date is `official`, `rule` or `regular`. |
| Horizons | h = 1, 2, 4 report weeks. |
| Storage known at origin | Every week through the origin's last reported week. |
| Weather known at origin | Daily values through origin − 1 day (primary). A sensitivity run uses origin − 2 days. |
| Weather information sets | `observed_plus_normal` (deployable): observed days up to the cutoff, origin-safe climatology for the rest. `normal` (deployable, no weather skill). `oracle` (scenario only: never ranked against deployable forecasts and never used for selection). |
| Climatology | The same calendar day averaged over the 10 complete years before the origin's year, then smoothed over a centred 15-day window. |
| Known-future variables | Calendar terms only. |

## 3. Splits and cadence

| Period | Target weeks | Use |
|---|---|---|
| Training | 2010-01-08 → 2019-12-27 (521) | Fitting. Order and window choices were made here only (`results/window_choice.csv`, `results/arima_choice.csv`). |
| Validation | 2020-01-03 → 2023-12-29 (209 per horizon) | Selection, by the §5 rule only. |
| Final test | 2024-01-05 → 2026-11-20 (151) | Opened once (§6). |
| Prospective holdout | Reports released after 2026-11-30 | Forecasts logged before each release. This is the only fully untouched evidence (§6). |

- **Refitting:** parameters are refit at the first origin of each calendar year on an expanding window starting 2010-01-08.
- **Between refits:** TVP states are filtered weekly; ARIMA applies its fitted parameters to the longer history; the AR(1) correction takes the newest residual; static regressions stay fixed.

## 4. Candidates (all frozen, exact definitions in `natgas/models.py` at this commit)

| Name | Kind | Definition |
|---|---|---|
| `persistence` | Baseline | Δ at the last reported week |
| `snaive` | Baseline | Δ in the week ending nearest the same calendar date one year earlier |
| `avg5` | Baseline (industry reference) | Mean Δ over the weeks ending nearest the same calendar date in each of the previous five years |
| `avg5_52` | Disclosure only | The preliminary 52-week-step version; never selected |
| `arima_fourier` | Baseline (Card 4.1) | ARIMA(1,0,2) with a constant and 2 annual Fourier pairs, no weather. Order chosen by training AIC. |
| `ols` | Baseline | Static regression on [1, HDD, CDD, 2 Fourier pairs] |
| `ols` + `normal` | No-skill weather reference | The same regression fed climatology |
| `ols_ar1` | Baseline (error-correcting) | `ols` + φ^h × last residual, with φ from the training residuals |
| `ols_nl` | Novel | `ols` + HDD², HDD × winter (Nov–Mar), CDD² |
| `tvp` | Novel | Random-walk coefficients on intercept, HDD, CDD; Fourier terms constant; variances by MLE (3 starts); Kalman filter |
| `tvp_nl` | Novel | `tvp` on the `ols_nl` design |

**Interval methods**, applied to every weather model:
- **`gauss`:** the model's own predictive SD.
- **`split_conformal`:** empirical quantiles of the absolute errors at the same horizon, over the 104 most recent scored validation-style cases available at the origin. During validation, those cases come from validation origins strictly before the current one.
- **`aci`:** Gibbs & Candès adaptive conformal on `split_conformal`, with γ ∈ {0.005, 0.01, 0.05}. γ is chosen by the validation interval score at 80 %.

Interval methods are implemented after this freeze, to exactly this specification.

**Amendment 1 (2026-11-30, committed before any interval result was computed).** It settles details the frozen text left open:
- **Calibration warm-up.** Literally applied, "validation origins strictly before the current one" leaves the first validation weeks with no calibration cases. The pool therefore also includes a warm-up: the same rolling-origin protocol run on targets 2018-01-05 → 2019-12-27 (out-of-sample forecasts of training-period weeks). These warm-up cases are used only as calibration scores, never scored or used for selection.
- **Availability.** A case (target T) enters the pool at an origin only once T's report has been released by that origin, i.e. T ≤ the origin's last reported week.
- **Score and quantile.**
  - The conformity score is |actual − forecast|; intervals are symmetric about the point forecast.
  - The quantile is the ⌈(n + 1)(1 − α)⌉-th smallest of the n pooled scores.
  - When that rank exceeds n, the largest score is used, a finite stand-in for Gibbs & Candès' infinite interval, so that interval scores stay finite. Cases where this cap binds are counted and reported.
  - A case gets no interval if fewer than 52 scores are available; such cases are reported.
- **ACI feedback.** The update α ← α + γ(α_nominal − miss) is applied for a case only once its target is released, in target order, so feedback is delayed by h − 1 weeks.
- **γ selection.** γ is chosen per (model, horizon, level) by the validation interval score. The interval method for the selected point model at each horizon is then chosen by the 80 % interval score, as in §5.6.

No other candidate may enter the comparison without a contract amendment.

## 5. Metrics and selection rule

**Metrics (Card 7.3).**

| Metric | Decision it represents |
|---|---|
| **MAE, Bcf (primary)** | The size of the miss a storage-report user experiences. It targets the conditional median. |
| RMSE, Bcf | Sensitivity to cold-snap misses. It targets the conditional mean. |
| MASE | MAE divided by the training-period MAE of the 52-week seasonal naive (fixed, computed on training weeks only) |
| Skill vs `avg5`, and vs `ols` + `normal` | Gain over the industry reference, and over a model with no weather information |
| Interval coverage, width and interval (Winkler) score at 80 % and 95 % | Calibration (Card 7.4). Never reward width without calibration. |

MAPE and sMAPE are excluded: the target crosses zero.

**Selection rule (applied separately at each horizon, validation only).**
1. **Eligible:** every candidate in §4 under `observed_plus_normal`, plus the no-weather baselines. `oracle` is never eligible, and neither is `avg5_52`.
2. **Selected:** the eligible candidate with the lowest validation MAE. If several are within 0.5 Bcf of the lowest, the simplest wins, in the order persistence < snaive < avg5 < arima_fourier < ols < ols_ar1 < ols_nl < tvp < tvp_nl.
3. **When a novel candidate counts as supported (validation).** A novel candidate (`ols_nl`, `tvp`, `tvp_nl`) is "supported at h" only if two conditions hold:
   - its validation MAE is below that of the best non-novel candidate at h;
   - the Diebold–Mariano test on absolute errors against that candidate rejects at 5 %. The test uses a Newey–West variance at lag max(h − 1, 1) and the Harvey–Leybourne–Newbold correction, referred to Student t, and is Holm-adjusted over the three novel candidates at that horizon.
4. **Confirmation on test.** A supported claim is confirmed only if the same comparison on the final test has the same sign, with the DM p-value reported. It is "established" only if the prospective holdout also agrees.
5. **The drifting-coefficient claim.** "Weather sensitivity drifts" is reported only if `tvp_nl` is supported over `ols_nl` at h = 1. Otherwise the TVP is described as short-memory error correction.
6. **Interval method.** The lowest validation interval score at 80 % wins, per horizon. Coverage is reported against nominal without guarantee language.

## 6. Test-use policy

- The final test is opened once, with `run(..., unseal=True)`, only after this file is committed. Every candidate in §4 is scored, not only the selected ones.
- After the test is opened, no specification, design, γ or rule may change for any claim about the final test. A post-test change is labelled "post-test", and its evidence is the prospective holdout only.
- The prospective holdout works as follows. Before each EIA release after 2026-11-30, forecasts from the frozen models are written to `results/prospective/` and committed before the release time. They are scored when the report appears. This is the only evidence untouched by any selection.

## 7. Subgroups, stress periods, sensitivity

- **Subgroups (reported, never used for selection):**
  - injection season (April–October) against withdrawal season (November–March);
  - extreme weeks, where |Δ| is above the 90th percentile of training |Δ| (a fixed threshold);
  - weeks whose release date came from the holiday rule.
- **Validation stress periods:**
  - Winter Storm Uri, weeks ending 2021-02-05 to 2021-03-05;
  - the Freeport LNG outage, weeks ending 2022-06-10 to 2023-02-24.
- **Test stress periods:** the January 2024 and January 2025 cold weeks (weeks ending 2024-01-12 to 2024-01-26, and 2025-01-10 to 2025-01-31).
- **Sensitivity:**
  - weather available one day later (lag 2);
  - `avg5_52` in place of `avg5`, as disclosure;
  - a block bootstrap (blocks of 8 weeks, 2,000 resamples) for MAE differences against the best baseline.

## 8. What invalidates the comparison, and selection history

**Invalidates:**
- any information past an origin's cutoff in its inputs (guarded by `tests/test_origin_safety.py`);
- unequal case sets across candidates;
- a selection made on test or prospective data;
- any change to §4 or §5 without an amendment commit.

**Selection history before this freeze (disclosed):**
- Validation MAEs exist from the preliminary run (2026-11-30) for persistence, snaive, avg5_52, ols and tvp. Those used the old Saturday–Friday window and the Thursday-only calendar.
- The Card 7.7 auditor reported validation MAEs for an `ols` + one-week residual correction (15.9 at h = 1) and for a calendar-aligned five-year average (29.5). `ols_ar1` and the aligned `avg5` were adopted because of that audit.
- `ols_nl` and `tvp_nl` were designed after seeing Figure 3 (the validation-period filtered HDD coefficient).
- Raw test-period storage values for a few 2026 weeks were printed while diagnosing the Pacific series.
- No test-period forecast or error has been computed.

Because of this history, validation results are not untouched evidence for the novel candidates. The final test and the prospective holdout carry the confirmatory weight (§5.4).

**What permits deployment:** a candidate selected under §5 that also holds its sign on the final test. **What permits a claim of novelty:** §5.3 to §5.5.

## Amendment 2: prospective holdout (2026-12-01, committed before the first holdout target is released on 2026-12-03 10:30 ET)

This amendment is post-test. The final test (§6) is closed, and nothing here changes any test result or any frozen row. It
responds to the multi-agent audit of 2026-12-01 (docs/audit/multi/SYNTHESIS.md, findings S-01, S-02, S-08, S-10).

1. **Weather availability.** Local evidence (three snapshots, docs/audit/multi/) indicates that NOAA CPC posts day D on D+2,
   not D+1 as §2 assumed. The frozen lag-1 rows (`issued_<origin>.csv`) keep being issued, unchanged, as soon as the day
   before the release is on file and before the first target is released. They are labelled "lag 1 (assumed posting)".
   The realistic, deployable rows are issued at **weather lag 2** for every frozen weather model
   (`issued_amend2_<origin>.csv`, role `frozen_model_lag2`).
2. **Post-test comparators.** Two models are issued alongside, at lag 2 and, when the day before the release is on file,
   at lag 1 (role `post_test_comparator`). They are not candidates:
   - `ols_nl_ar1`: the nonlinear design with the one-week residual correction;
   - `tvp_nl_int`: the nonlinear design with only the intercept drifting.

   They exist so that the holdout, the only untouched evidence, can test whether `tvp_nl`'s gain is more than nonlinear
   weather plus error correction.
3. **When the holdout "agrees" (defined now, before any holdout week is scored).**
   - The primary holdout comparison is `tvp_nl` against `ols_ar1` at h = 1, weather lag 2.
   - It is evaluated once, when 87 h = 1 targets have been scored. That is the sample giving 80 % power at the test-sized
     effect (3.15 Bcf, loss-difference SD ≈ 10 Bcf, two-sided 5 %, weeks treated as independent).
   - It uses the §5 Diebold–Mariano test.
   - "Agrees" means the same sign as the test **and** p < 0.05 at n = 87.
   - Secondary, at the same n: `tvp_nl` against `ols_nl_ar1` and against `tvp_nl_int`, Holm-adjusted over the two.
   - Before n = 87 the holdout is **descriptive monitoring only**: n, mean loss difference and its sign, with no test and
     no claim.
4. **Logging.**
   - Each fetch appends the fetch time, HTTP Last-Modified and last data day of every raw file to `data/fetch_log.csv`, so
     the posting lag is measured, not assumed.
   - Each Amendment 2 issue writes every optimizer start of every Kalman refit (start, nll, θ, success) to
     `optimizer_issued_amend2_<origin>.csv`.
   - The frozen optimizer (three Nelder–Mead starts) is unchanged. The local optimum found at the 2026 refit (audit S-08) is
     disclosed, not corrected.
5. **Correction to item 3 (2026-12-01, before any holdout week is scored).** The stated justification for n = 87 was
   inaccurate. At the test-sized effect (3.15 Bcf, test loss-difference SD 10.1 Bcf), 80 % power at two-sided 5 % needs 81
   scored weeks if weeks are independent, and 83–85 if the Newey–West lag-1/2 long-run variance is used
   (posthoc/out/summary_stats.csv). n = 87 is therefore slightly conservative and **is kept unchanged**, so the evaluation
   point was not moved after any data were seen. No holdout week had been scored when this correction was written.
6. **Late issue disclosure.** The 2026-11-25 origin's lag-2 and comparator rows are issued on 2026-12-01, six days after that
   origin and before its first target's release. They use only information through each row's cutoff.

## Change log

- 2026-11-30: initial freeze.
- 2026-11-30: Amendment 1 (interval implementation details, §4), committed before any conformal interval was computed. The Gaussian-interval coverage from the post-freeze run was already known; it is what motivated these methods.
- 2026-12-01: Amendment 2 (prospective holdout: lag-2 rows, post-test comparators, a defined "agrees" rule at n = 87, posting-time and optimizer logging). Post-test; changes no test result.
