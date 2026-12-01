# Agent 7: realism, scope and adversarial review (2026-12-01)

Agent id: agent7. Role: a skeptical NeurIPS-style reviewer who assumes the work overstates its contribution.

**Read:** BRIEF.md; docs/PLAN.md (§1, §3, §5–§6, §8); docs/SCOPE_REVIEW.md; README.md; docs/contract/EVALUATION_CONTRACT.md; both prior audits; docs/guide/guide.html (§0 "short version", §9–§15, the claims ledger in §13); the natgas/ code paths for the information sets, the Forecaster, the models and the intervals.

**Recomputed:** every number below that is not cited to a file comes from my own scripts in `scratchpad/multi/agent7/` (a1.py–a6.py). They use only the saved `results/*.csv` (validation, test and warm-up forecasts) and the raw EIA/CPC files. I did not call `backtest.run` and I did not use `unseal`. I did not run `run_test.py`.

**Sanity anchors.** My code rebuilds the saved forecasts exactly:
- saved `ols_nl` forecasts (validation and test, every horizon): max |diff| = 0;
- saved `tvp_nl` h = 1 forecasts from my own Kalman refit and filter: max |diff| 5.7e-14 on validation and 8.5e-14 on test;
- the final audit's validation-only `ols_nl`+AR(1) figure: 14.32.

**Disclosure required by this audit (selection history).** This audit took further **post-test looks** at already-opened test data:
- an `ols_nl`+AR(1) comparator at h = 1, 2, 4;
- a `tvp_nl` variant in which only the intercept drifts, at h = 1;
- split-conformal coverage by season;
- a weather-skill degradation curve for `ols_nl` at h = 2.

None is proposed as a selected candidate. Under contract §6, these are post-test evidence. They are reported here as diagnostics of what the frozen result means, not as new claims.

---

## 1. Reviewer-style assessment

### Summary of the submission (as the write-ups present it)

**Task.** Forecast the weekly EIA Lower-48 working-gas storage change (Bcf) at h = 1, 2 and 4 report weeks, from EIA history and NOAA CPC degree days.

**Design.**
- Nine candidates: persistence, seasonal naive, five-year average, ARIMA + Fourier, a static weather regression, the regression + AR(1), a nonlinear regression, and linear and nonlinear random-walk-coefficient Kalman regressions.
- Three weather information sets (`observed_plus_normal`, `normal`, `oracle`).
- Three interval methods (Gaussian, split conformal, ACI).
- Evaluation under a contract frozen in a local git commit. Train 2010–19, validation 2020–23, a single opened test 2024-01 to 2026-11 (151 weeks), and a prospective holdout that has 0 scored weeks.

**Headline results.**
- At h = 1, `tvp_nl` has test MAE 13.26 Bcf, against 16.41 for `ols_ar1` (DM p = 0.0002) and 31.37 for the five-year average.
- At h ≥ 2, nothing beats the five-year average.
- In a perfect-weather scenario the h ≥ 2 MAE would be about 13–14 Bcf.
- Split-conformal intervals cover about 80 % where Gaussian intervals under-cover.
- The "drifting weather sensitivity" interpretation is explicitly marked "not supported".

### Strengths (real, and worth keeping in the paper)

1. **Origin-safe, calendar-aware evaluation.**
   - The Friday–Thursday weather window is chosen on training data only.
   - The release calendar has a holiday rule.
   - The cutoff is origin − 1 day, with a lag-2 sensitivity run.
   - Perturbation tests guard against leakage.
   - The final audit rebuilt 12,540 validation and 9,060 test rows from raw data with an independent implementation.

   This is a better-than-typical temporal evaluation for an applied forecasting paper.
2. **Honest negative results.**
   - The h ≥ 2 models fail to beat `avg5` on test.
   - ACI adds nothing over split conformal.
   - The §5.5 drift test was mis-specified, and this is reported as such.
   - The "drift" attribution was withdrawn.

   The claims ledger (guide §13) already marks most over-reaching claims "not supported".
3. **Within its window, the h = 1 superiority of `tvp_nl` over `ols_ar1` is statistically robust.**
   - The DM p-value is 0.0002 at the contract's HAC lag, and stays at 0.0004 or below for lags 4, 8 and 13.
   - The squared-error comparison agrees: MSE difference −178.
   - The sign test gives p = 0.003 (94 of 151 weeks).
   - The gain appears in every test year (2024 −2.74, 2025 −3.51, 2026 −3.20 Bcf).
   - It also appears in every validation year (−0.76, −1.80, −0.62, −2.56).
   - It was a single pre-specified comparison (selected model against the best non-novel model), so selection multiplicity does not inflate it.
4. **Strong baselines.**
   - The calendar-aligned five-year average.
   - An error-correcting baseline (`ols_ar1`).
   - A no-weather ARIMA.
   - A climatology-fed regression as the "no weather skill" reference.

   Adding error correction after the first audit is exactly the "test the cheap explanation" discipline that reviewers ask for.

### Weaknesses (detailed in §2)

1. **The model result that remains is mostly standard components.**
   - A nonlinear degree-day regression with an AR(1) residual correction (`ols_nl`+AR(1)) gets within 0.86 Bcf of `tvp_nl` on test (p = 0.087), and within 0.24 Bcf on validation (p = 0.67).
   - A `tvp_nl` in which only the intercept drifts gets within 0.21 Bcf (p = 0.68).
   - The "time-varying weather sensitivity" contributes about 0.2–0.4 Bcf, and that contribution is not significant (A7-01).
2. **"Calibrated" conformal intervals hold only marginally.** By season, 80 % split-conformal test coverage at h ≥ 2 is 0.97–0.99 in the injection season and 0.44–0.56 in the withdrawal season (A7-02).
3. **The h = 1 setup is framed as "the storage estimate the market trades on", but the forecast is issued a week before the consensus is formed.**
   - The "perfect-weather scenario" at h = 1 is in fact deployable one day later. It is the pre-release nowcast.
   - The paper-relevant comparison to professional consensus is never made (A7-03, A7-04).
4. **External validity.** There is one aggregate series and one ~3-winter test window. The gain is concentrated in the withdrawal season (A7-05).
5. **"Novel" is used for standard techniques**, and no references list exists (A7-06).
6. **The scope is too wide for six pages.** The pre-registration evidence is local timestamps only (A7-08).

### Questions a reviewer would ask the authors

1. What does `ols_nl` with an AR(1) residual correction score on your test? If it is within 1 Bcf of `tvp_nl` (it is: 14.13 vs 13.26), what is the contribution of the state-space formulation?
2. What is the h = 1 MAE when the forecast is issued after the target week ends (all 7 days observed), as an analyst's would be? Why is that number labelled "not deployable"?
3. How does 13 Bcf compare with the published weekly survey consensus error (Reuters, WSJ or Bloomberg)? Without that, how is "deploying `tvp_nl` is justified" meaningful?
4. What is interval coverage in winter, when storage surprises matter most?
5. How many of the 151 test weeks are effectively independent for a gain that lives mainly in about three winters?
6. Would a gradient-boosted model on the same features (lagged Δ, HDD, CDD, calendar) match `ols_nl`+AR(1)? None was run.
7. Can the commit order be verified externally (a public remote, an OSF registration)?

### Score

**NeurIPS main track: 3 (reject).** Confidence 4/5.

| Dimension | Score | Reason |
|---|---|---|
| Soundness | 3/4 | The evaluation protocol is careful. The attribution and the interval-calibration claims are not. |
| Presentation | n/a | No paper exists. The 34-page guide is clear but is not a paper. |
| Contribution | 1/4 | A single-series application with no methodological novelty. The best model reduces, within noise, to nonlinear degree-day regression with error correction. |

**Justification.** The method contribution does not meet the bar for a top ML venue. The evaluation methodology is sound but standard.

**As a time-series or applied workshop paper, or as a course project judged against the ML4TS rubric:** 6 (weak accept), conditional on narrowing the claims as in §5. The value lies in the careful, leakage-audited public benchmark and the honest negative results, not in the model.

---

## 2. Findings

`ID | Severity | Domain | Finding | Evidence | Why it matters | Confidence | Recommended fix | Rerun required?`

**A7-01 | HIGH | Attribution / novelty | The h = 1 test gain of `tvp_nl` is almost entirely reproduced by standard components. The "time-varying weather sensitivity" adds about 0.2–0.4 Bcf, and that is not significant.**

*Evidence* (scripts a2.py, a6.py; own code reproducing saved forecasts exactly):

| Comparison at h = 1 | Validation | Test |
|---|---|---|
| `ols_nl`+AR(1) (φ from training residuals at each refit, last residual at origin) vs `tvp_nl` | 14.32 vs 14.09; DM p = 0.67 | 14.13 vs 13.26; diff −0.86, DM p = 0.087, 8-week block bootstrap [−1.95, 0.22] |
| `ols_nl`+AR(1) vs `ols_ar1` | 14.32 vs 15.52; p = 0.017 | 14.13 vs 16.41; p = 0.0001 |
| `tvp_nl` with only the intercept drifting vs the full `tvp_nl` | 14.47 vs 14.09; p = 0.50 | 13.47 vs 13.26; p = 0.68 |
| The same, with full-week (7-day) weather: `ols_nl`+AR(1) vs `tvp_nl` | 13.15 vs 13.49; p = 0.56 | 12.10 vs 11.64; p = 0.37 |

*Why it matters.*
- Of the 3.15 Bcf test gain over `ols_ar1`, 2.28 Bcf (72 %) comes from adding the nonlinear degree-day terms to the existing AR(1) baseline.
- At most 0.86 Bcf (not significant) is left for the state-space machinery, and about 0.2 Bcf for drifting weather coefficients.
- The paper's title, "a weather-input state-space approach", and the "novel model wins" framing do not survive this ablation.
- A reviewer who computes this one comparison will treat the h = 1 result as "HDD² + error correction works", which is long-established practice in gas-demand modelling.

*Confidence:* high (exact reproduction of saved forecasts; standard DM and bootstrap).

*Recommended fix.*
- Report both ablations in the paper as clearly labelled **post-test diagnostics** (not contract candidates), next to Table 4.
- Retitle and reframe around the information ladder and the evaluation.
- State: "the gain over the linear error-correcting baseline is explained by a nonlinear weather response plus error correction; drift in the weather coefficients adds ≤ 0.4 Bcf (n.s.)."
- Add this audit's test looks to the selection history.

*Rerun:* no new backtest. Report from the scratch computations, or re-derive them in a committed diagnostics script that reads only saved forecasts and raw data.

---

**A7-02 | HIGH | Interval claims | "Conformal intervals give calibrated coverage" (ledger: Supported) holds only marginally. Conditional on season, coverage fails badly in the withdrawal season, on both validation and test. Coverage by season, flagged as unreported by both prior audits, is still missing.**

*Evidence* (a3.py). Test split-conformal coverage was reconstructed with `natgas.intervals.split_conformal` on warm-up, validation and test forecasts. The overall values match `test_intervals.csv` (for example `tvp_nl` h = 1: 0.83; `tvp` h = 4: 0.76). Validation values come from `validation_interval_rows.csv`.

80 % split-conformal coverage, injection (Apr–Oct) vs withdrawal (Nov–Mar):

| Period | Horizon | Model(s) | Injection | Withdrawal | Note |
|---|---|---|---|---|---|
| Test | h = 1 | `tvp_nl` | 0.96 | 0.63 | 59 withdrawal weeks |
| Test | h = 1 | `ols_ar1` | 0.90 | 0.64 | |
| Test | h = 2, 4 | every weather model | 0.96–0.99 | 0.44–0.56 | |
| Test | h = 2, 4 | the 95 % level | 1.00 | 0.86–0.91 | |
| Validation | h ≥ 2 | every weather model | 0.92–0.98 | 0.58–0.65 | same pattern |

The interval half-widths are nearly the same in both seasons (for example `tvp_nl` h = 2: 95.7 vs 87.6 Bcf). The method is symmetric and pools both seasons in one absolute-residual window, so it over-covers summer to compensate for winter.

Already noted, unresolved: audit_7.7_final.md:136 ("Coverage by season is still not reported"); guide §15 "still not reported". Yet the ledger (guide §13, row "Conformal intervals…") says "Supported", and SCOPE_REVIEW marks error analysis "MET".

*Why it matters.* The withdrawal season is when storage surprises are large and the intervals are most needed. "Calibrated uncertainty is achievable" (guide, short version) is the kind of statement a reviewer checks first, by season. Marginal coverage under strong heteroskedasticity is a known weakness of unnormalized split conformal.

*Confidence:* high.

*Recommended fix.*
- Add a coverage-by-season table (it is descriptive, so the contract allows it).
- Reword the claim to: "split conformal restores marginal coverage; it over-covers the injection season and under-covers the withdrawal season."
- Name the remedies (season-stratified/Mondrian conformal, or normalizing the score by the model SD or the season) as future work, judged prospectively only (post-test).

*Rerun:* no (descriptive).

---

**A7-03 | MEDIUM | Framing / realism of the h = 1 task | The h = 1 forecast is issued at the release of week T−1, six days before the market forms its consensus for report T. The h = 1 "perfect-weather scenario" uses exactly the information available from Friday T until the release (all 7 days observed; the state is filtered on storage through T−1). It is a deployable pre-release nowcast, not an unattainable bound.**

*Evidence.*
- `natgas/info.py:66-67`: the oracle uses all 7 window days.
- `natgas/backtest.py:62-85`: the state and the storage history are those of the same origin.
- PLAN.md:25: "h = 1 is the 'storage estimate' the market trades on: six of the target week's seven gas days are already observed".
- Guide §1: "Deployable: could actually have been produced on the origin day."
- Test h = 1 with 7-day weather (a1.py): `tvp_nl` 11.64, `ols_ar1` 14.89, `ols_nl` 14.81, `ols_nl`+AR(1) 12.10. Validation: `tvp_nl` 13.49.
- The deployable-vs-oracle gap at h = 1 is one day of weather, worth 0.6 Bcf (validation) and 1.6 Bcf (test).

*Why it matters.*
1. The practical comparison with analyst consensus (formed Monday to Wednesday before the release, with the whole week observed) should use the 7-day nowcast, about 11.6–12.1 Bcf on test, not 13.26.
2. The "information ladder" at h = 1 measures the value of Thursday's weather, not the value of a weather forecast.
3. Labelling the h = 1 oracle "not deployable" understates what public data can do.

*Confidence:* high on the code reading. Medium on the deployability, which assumes CPC posts Thursday's value by Friday morning (the same assumption as the primary run) and that CPC's early values equal the final ones (unverified).

*Recommended fix.*
- Reword PLAN:25 and the guide: h = 1 is "a forecast issued one week before the report"; add "a pre-release nowcast (all target-week days observed)" as an explicitly labelled post-test scenario row.
- Do not rank it in the contract selection.
- In the paper, treat the h = 1 oracle as attainable with a one-day later origin.

*Rerun:* no.

---

**A7-04 | MEDIUM | Practical usefulness | No comparison with the professional consensus. 13 Bcf MAE is probably about twice the typical consensus miss. "Deploying `tvp_nl` is justified" is contract-internal language with no decision evaluation behind it. "The consensus is not public" is overstated.**

*Evidence.*
- PLAN.md:150: "roughly single-digit Bcf (citation needed before the paper)". This is still uncited; no references list exists (BRIEF).
- Ledger row: "Not tested: the consensus is not public".
- Ledger row: "Deploying `tvp_nl` one week ahead is justified … Supported, conditionally".
- Domain knowledge, **unverified offline (no network)**: weekly survey medians (Reuters, WSJ, Bloomberg) are published in news coverage each week, and their mean absolute miss is commonly cited at roughly 5–8 Bcf.
- Test h = 1 R² of `tvp_nl` is 0.967 (actual SD 101 Bcf). R² is uninformative here because seasonality dominates.

*Why it matters.* A reviewer will ask "useful to whom?" A public-data model with 2× the consensus error is useful as a transparent reference and teaching benchmark. It is not useful as a trading signal. "Deployment" implies a use case that was never evaluated.

*Confidence:* medium. The consensus magnitude needs a citation.

*Recommended fix.*
- Cite a source for the consensus error, or hand-collect a small sample of publicly reported survey medians as a qualitative reference, labelled as such.
- Replace "deployment is justified" with "meets the contract's deployment condition (selected and sign-stable on test)".
- Replace "not public" with "not collected (not freely available as a dataset)".
- Avoid R² in the paper.

*Rerun:* no.

---

**A7-05 | MEDIUM | Statistical certainty and generalizability | The test p-value is robust within the window, but the window holds about three winters of one aggregate series. The h = 1 gain is twice as large in the withdrawal season. The bootstrap's 8-week blocks cannot represent winter-to-winter variation.**

*Evidence* (a1.py):

| Check | Result |
|---|---|
| Test h = 1 gain vs `ols_ar1`, by season | withdrawal −4.66 Bcf per week (59 weeks); injection −2.18 (92) |
| Validation, by season | −1.14 / −1.64 |
| Validation vs test gain | 1.44 vs 3.15 (the test gain is larger than validation's: winner's-curse reasoning would predict smaller) |
| DM p at HAC lag 1 / 4 / 8 / 13 | 0.0002 / 0.0004 / 0.0004 / 0.0001 |
| Stress weeks | `ols_nl` beats `tvp_nl` (audit_7.7_final.md:116) |

Spatial scope: CONUS-aggregate weather only; the regional extension was dropped (SCOPE_REVIEW).

*Why it matters.* Claims of the form "the nonlinear TVP is the best one-week-ahead forecaster" read as general. The evidence covers one target series in 2020–2026, a period with Uri, the Freeport outage and the LNG export ramp.

*Confidence:* high on the numbers; the external-validity concern is a judgement.

*Recommended fix.*
- Scope every claim to "Lower-48 aggregate, 2024–2026 test window".
- Report per-winter differences (descriptive).
- State that the effective sample for the winter effect is about 3 seasons.
- Do not generalize to regions or other periods.

*Rerun:* no.

---

**A7-06 | MEDIUM | Novelty | Every "novel" label covers a standard technique. The write-ups have no related-work positioning or references.**

*Evidence.* PLAN.md:69–83 labels four things novel:

| PLAN label | What it is |
|---|---|
| "Novel candidate 1": TVP regression | A random-walk-coefficient Kalman regression, textbook state-space |
| "Novel candidate 2": information-set ladder | An input ablation |
| "Novel candidate 3": ACI | Gibbs & Candès (2021), applied as published |
| "Novel candidate 4": HDD², HDD × winter, CDD² | Standard degree-day nonlinearity |

Further evidence:
- The PLAN title: "a weather-input state-space approach".
- The contract uses "Novel" (§4) as a role label.
- The guide's table 4 marks the same three model candidates with ★ as novel.
- No references list exists (BRIEF).

*Why it matters.* A NeurIPS reviewer reads "novel" literally. Here it means "candidate beyond the baselines".

*Confidence:* high.

*Recommended fix.*
- In the paper, call them "candidate models" or "extensions".
- Put the contribution in the evaluation (origin-safe, release-calendar-aware benchmark; information ladder; honest pre-specified test).
- Add related work: energy and gas demand degree-day models, TVP and dynamic regression, conformal methods for time series, forecast-evaluation practice (DM/HLN, Holm).

*Rerun:* no.

---

**A7-07 | MEDIUM | Causal / mechanistic interpretation | Residual drift language and mechanism stories outrun the evidence.**

*Evidence.*

| Statement | Location | Problem |
|---|---|---|
| "This is suggestive of real drift" | PLAN.md:206 | Contradicted by the ledger and by A7-01 |
| "The same measurement says where the remaining error lives: supply, LNG exports, power burn, or reporting noise" | PLAN.md:41 | No experiment decomposes the error into these sources |
| "a holiday drop in industrial and commercial demand" | PLAN.md:299 | A plausible hypothesis; one validation case is confounded with Winter Storm Elliott (audit_7.7_final.md:104) |
| "a weather forecast is the largest missing input" | PLAN.md:267 | See A7-10 |

My training-only likelihood check (a5.py, nonlinear design, 2010–2019):
- static −2251.5;
- intercept-only drift −2092.7;
- intercept + HDD + CDD drift −2082.0.

So LR = 21.4 for weather-coefficient drift. Weather drift is "detectable" in-sample under a Gaussian likelihood, but Jarque–Bera p ≈ 0 and annual autocorrelation in the TVP innovations remains (guide Table 23), so that LR is likely inflated by misspecification. Out of sample it adds 0.2–0.4 Bcf, n.s. (A7-01).

*Why it matters.* Mechanism claims invite causal reading. The data identify neither the drift nor the supply-side sources.

*Confidence:* high.

*Recommended fix.*
- Delete PLAN:206 or mark it superseded.
- Replace PLAN:41 with "what remains unexplained by weather".
- Phrase the holiday and LNG explanations as hypotheses.
- Optionally report the in-sample LR alongside the out-of-sample null as a nice contrast: "detectable in-sample, worthless out of sample".

*Rerun:* no.

---

**A7-08 | MEDIUM | Scope / forking paths / pre-registration | The design space is large, and the material before the contract shows real forking paths. "Pre-registered" rests on local git timestamps only.**

*Evidence.*
- Scale of the test outputs:
  - `test_forecasts.csv` holds 60 model × information-set × horizon series;
  - `test_scores.csv` has 60 rows;
  - `test_intervals.csv` has 96 rows;
  - `test_subgroups.csv` has 270 rows;
  - plus confirmation and bootstrap tables: well over 500 test statistics.
- Validation adds 180 interval cells and 36 γ choices.
- Pre-contract history:
  - two looks at validation;
  - the rule written "about three minutes after the first validation scores" (PLAN.md:159);
  - `ols_nl` and `tvp_nl` designed from a validation figure (contract §8);
  - the baseline set changed by the audit;
  - freeze 17:20 → test 18:13 on one day (guide table of commits).
- The prospective README says the "Git commit times are recorded by this machine's clock … do not prove the timing to an outside reader".

*Why it matters.*
- The contract does protect the single h = 1 test comparison: one pre-specified comparison, robust p.
- But a reviewer scanning nine candidates × three information sets × three horizons × three interval methods will suspect a garden of forking paths, unless the paper says plainly which single comparison was confirmatory and which results are descriptive.
- The scope also cannot fit in six pages with all of this.

*Confidence:* high.

*Recommended fix.*
- In the paper, name exactly one confirmatory test (h = 1, selected vs best non-novel) and label everything else descriptive.
- Say "pre-specified in a version-controlled contract committed before the test was opened (local timestamps)" rather than "pre-registered".
- Push the repository now so the hash chain at least gets an outside timestamp.
- Put ACI, lag-2, `avg5_52`, subgroups and diagnostics in the appendix.

*Rerun:* no.

---

**A7-09 | MEDIUM | Missing evidence: ML comparator | There is no learned nonlinear model (gradient boosting or GRU) at all.**

*Evidence.* PLAN.md:85–87 lists GBM and GRU as stretch work. SCOPE_REVIEW recommends dropping them; the guide §14 lists the regional extension as dropped.

*Why it matters.* For an ML venue, a reviewer will ask whether a GBM on lagged Δ, HDD, CDD and calendar features would capture the nonlinearity and error correction automatically. A7-01 suggests the decisive ingredients are exactly the ones a tree model learns cheaply. The course does not require ML, but the venue framing invites the question.

*Confidence:* high (that it is absent).

*Recommended fix.* Do not add it now: it would be a post-test addition and widen the scope. State it as an explicit limitation and future work. If one is ever run, judge it on the prospective holdout only.

*Rerun:* no.

---

**A7-10 | MEDIUM | Information ladder / perfect-weather scenario | "Supported, as a bound" and "a good weather forecast would sharply improve accuracy" claim more than a realized-weather scenario shows. The scenario is model-specific, not a bound on achievable error, and perfect weather is unattainable at h ≥ 2.**

*Evidence.*
- Ledger row "A good weather forecast…: Supported, as a bound".
- Guide short version: "a perfect-weather scenario would cut the h = 2 error to about 12.97 Bcf".
- Oracle h = 4 MAE ranges from 13.9 (`tvp_nl`) through 14.8 (`ols_nl`) to 23.1 (`tvp`) (test_run_log.txt).

My degradation curve for `ols_nl` at h = 2 (a4.py; it reproduces the climatology MAE of 32.17 and the perfect-weather MAE of 14.82 on test):

| Weather input | Test MAE | Validation MAE |
|---|---|---|
| Perfect weather | 14.82 | 16.95 |
| 75 % of the weekly HDD/CDD anomaly captured | 18.16 | 17.81 |
| 50 % captured | 22.43 | 20.05 |
| 25 % captured | 27.16 | 23.43 |
| Climatology only | 32.17 | 27.34 |
| Realized + noise at 0.5 × the anomaly SD | 17.98 | 18.53 |

*Why it matters.*
- The gain decays smoothly. So the qualitative claim survives, but "about 13 Bcf" is not a realistic target.
- "Bound" wrongly suggests no model could do better with perfect weather, or that it caps a realistic forecast.

*Confidence:* high (scenario arithmetic); medium on the mapping to real NWP skill (not measured).

*Recommended fix.*
- Call it a "realized-weather reference scenario" (an upper reference for this model class).
- Report the degradation curve as a descriptive sensitivity, or say explicitly that realistic week-2 forecasts would recover only part of the gap.
- Drop "sharply" unless forecast skill is quantified.

*Rerun:* no.

---

**A7-11 | LOW | Headline comparator | The headline "58 % below the five-year average" mostly measures the value of the observed weather days, which any weather regression has.**

*Evidence.* Test h = 1 MAE: `ols` with observed weather 19.31 (38 % below `avg5`); `tvp_nl` 13.26 (58 %); `ols` with climatology only 33.28 (test_run_log.txt; guide Table 13).

*Why it matters.* Leading with the gap to a no-information yardstick inflates the apparent model contribution.

*Confidence:* high.

*Recommended fix.* Lead with the information ladder (avg5 → climatology regression → observed-weather regression → error correction → nonlinear → TVP), attributing each step.

*Rerun:* no.

---

**A7-12 | LOW | Status labels / implied completion | Stale status labels could lead the paper to describe dropped or completed work wrongly.**

*Evidence.* The PLAN still says, in places:

| Location | Stale text | Actual status |
|---|---|---|
| PLAN.md:76 | ACI "(PLANNED)" | Done |
| PLAN.md:81 | candidate 4 "(PLANNED…)" | Done |
| PLAN.md:315 | block bootstrap "(not yet run)" | Done, §5e |
| PLAN.md:51 | Henry Hub in the data table ("downloaded, not yet used") | Unused |
| PLAN.md:48, 55 | Regions described as data for the "regional extension" | The extension was dropped |
| PLAN §5 Table 1 | Pre-fix numbers (avg5 31.3, "five observed days") | Superseded; flagged by §5b but not bannered |

Elsewhere:
- SCOPE_REVIEW marks "Analysis of errors… MET" despite the seasonal-coverage gap (A7-02).
- The prospective holdout has 0 scored weeks (results/prospective/ holds only `issued_2026-11-25.csv`; no `scored.csv`).

*Why it matters.* Requirement 9 is to label unfinished work. A paper drafted from PLAN could imply that the regional, ML or prospective evidence exists.

*Confidence:* high.

*Recommended fix.*
- Mark the superseded PLAN sections.
- In the paper, state "prospective holdout: protocol running, N scored weeks (small sample, no inference)".
- Leave regional, ML and Henry Hub data out of the data table.

*Rerun:* no.

---

**A7-13 | LOW | Prospective holdout cannot answer the open questions on any course timeline.**

*Evidence.*
- The guide's own power estimate: about 80 weeks to confirm 3.1 Bcf against `ols_ar1`.
- For the mechanism question that matters (`tvp_nl` vs `ols_nl`+AR(1)), the test-period SD of the paired abs-error difference is 6.08 and the mean 0.86, which needs about 390 weeks for 80 % power. On validation the figures (0.24, 8.77) need more than 10,000 weeks.
- The first issue was made 5 days after its origin, with CPC data through 2026-11-28 on file, although the code limited inputs to the 11-24 cutoff (results/prospective/README.md).

*Why it matters.* Presenting the holdout as the path to "established" status implies a resolution that cannot come.

*Confidence:* high.

*Recommended fix.* Describe the holdout as ongoing monitoring, not confirmation. Issue on release day so the "untouched" label is clean.

*Rerun:* no.

---

## 3. Major conclusions: strongest counterargument and the evidence that would answer it

| Conclusion as written | Strongest reasonable counterargument | Evidence that answers it (status) |
|---|---|---|
| Observed weather makes h = 1 far more forecastable than `avg5` | Trivially true: 6 of 7 days of the driving variable are known. Any weather regression gets most of it. | Information ladder by model (on disk). The claim survives; frame it as "how much", not "whether". |
| `tvp_nl` is the best h = 1 forecaster | Its gain is nonlinear degree days + error correction, which standard models deliver; the TVP adds ≤ 0.9 Bcf n.s. | `ols_nl`+AR(1) and intercept-only-drift ablations (computed here, A7-01). **The counterargument largely wins.** |
| It holds out of sample with p = 0.0002 | One window of about three winters; the gain is concentrated in winter. | HAC-lag robustness and per-year signs (done here: robust). Per-winter dispersion (not reported). Another period or region (not available). |
| Drift is not supported | (Agreeing) In-sample LR is 21 but the out-of-sample gain is ≈ 0. | Done here (a5, a6). Report both. |
| Nothing beats `avg5` at h ≥ 2 | Could be a property of 2024–26 (the h ≥ 2 MAE of every model rose by about 5 Bcf while `avg5` rose by 1.9). Validation had the ARIMA beating `avg5`. | Both periods on disk. State it as period-dependent. |
| A weather forecast is the missing input | Perfect weather is unattainable; the realistic gain is unknown. | Degradation curve (done here, A7-10). Real archived NWP or CPC 6–10/8–14-day outlooks would settle it (not done). |
| Conformal intervals are calibrated | Only marginally; withdrawal-season coverage is 0.44–0.65. | Seasonal coverage (done here, A7-02). **The counterargument wins** for conditional calibration. |
| ACI adds nothing | γ grid lower edge = 0.005 chosen, so maybe the grid was too coarse or feedback too delayed. | A finer grid would be post-test. Report it as "on this grid". |
| Public data can't match consensus (not tested) | The consensus is publicly reported weekly. | A citation or a hand-collected sample (not done, A7-04). |

## 4. Alternative interpretations the paper should acknowledge

1. **The TVP is a convenient error-correcting nonlinear regression.**
   - The random-walk intercept carries recent residuals, and that is where the in-sample likelihood gain is (LR = 318 for intercept drift vs 21 for weather drift).
   - A stationary AR(1) on the static nonlinear residual delivers the same out-of-sample accuracy.
2. **The test-period advantage reflects the test period.**
   - `ols_nl` improves from 17.69 (validation) to 16.76 (test), while `ols_ar1` worsens from 15.52 to 16.41.
   - So the nonlinear design happened to matter more in 2024–26: two severe January cold snaps and a mild winter.
   - Explaining it as a better model is less certain than the p-value suggests.
3. **Conformal "calibration" is calendar averaging.** Near-nominal marginal coverage comes from summer over-coverage offsetting winter under-coverage.
4. **The h ≥ 2 failure is a feature of the origin design, not of the models.** Without weather forecasts, any weather model reduces to a climatology regression; the comparison measures climatology against the five-year average.

## 5. Recommended narrowing: claims to keep, soften or drop, and a contribution statement

**Keep (well supported):**
1. On a leakage-audited, release-calendar-aware rolling-origin benchmark, public degree-day data observed before the release cut one-week-ahead MAE from 31.4 (five-year average) to 13–19 Bcf on a 2024–2026 test. The 19.3 → 13.3 Bcf improvement over the static regression comes from error correction and a nonlinear (heating-season, quadratic) weather response.
2. The validation-selected model beat the strongest pre-specified baseline on the single pre-specified test comparison (3.15 Bcf, p = 0.0002, robust to HAC lag, positive in every year).
3. Beyond one week, without a weather forecast, no model reliably beats the five-year average in 2024–2026.
4. Model-based Gaussian intervals under-cover beyond one week (0.52–0.65 at 80 %).

**Soften (true only in narrowed form):**
- "Split conformal restores *marginal* coverage; it under-covers in the withdrawal season (0.44–0.65 at 80 %)."
- "In a realized-weather reference scenario, h = 2 MAE would fall to about 13–15 Bcf; capturing half of the weekly weather anomaly would recover roughly half of that gap (descriptive)."
- "`tvp_nl` meets the contract's deployment condition at h = 1", not "deploying it is justified".
- "Pre-specified (local commits)", not "pre-registered".

**Drop:**
- Any "novel" language for the models.
- "A weather-input state-space approach" as the title idea.
- "Weather sensitivity drifts", and PLAN:206 "suggestive of real drift".
- "Where the remaining error lives: supply, LNG, power burn".
- "h = 1 is the storage estimate the market trades on".
- Any statement about the prospective holdout beyond "running, N weeks scored".
- The regional, ML and Henry Hub mentions.

**Add (as labelled post-test diagnostics; no selection):**
- the `ols_nl`+AR(1) and intercept-only-drift ablations;
- coverage by season;
- the 7-day pre-release nowcast row;
- the weather-skill degradation curve.

**Suggested contribution statement.**
> We build a leakage-audited, release-calendar-aware public benchmark for the weekly EIA natural gas storage change and use it to measure, horizon by horizon, how much of the change public weather data can forecast before the report. Evaluated under a contract committed before a single opening of a 2024–2026 test, observed degree days cut one-week-ahead error by more than half relative to the industry's five-year average. Most of the remaining gain over a static weather regression comes from two standard ingredients, error correction and a nonlinear heating-season response; letting the weather coefficients drift over time adds nothing detectable out of sample. Beyond one week, no model beats the five-year average without a weather forecast. Split-conformal intervals restore marginal but not seasonal calibration. The contribution is the evaluation design and these (largely negative) findings, not a new model.

**Is the contribution meaningful even though the novel-model result is weak?** Yes, for a course project or an applied workshop:
- the benchmark design (timing, calendar, leakage tests, information ladder) is reusable;
- the negative findings (no drift, no h ≥ 2 skill, no ACI gain, seasonal miscalibration) are informative;
- the audit trail is an unusually honest case study.

For a NeurIPS main-track paper it is not meaningful enough. There is no methodological novelty, one series, and the evaluation techniques are standard.

**Six-page allocation suggestion.**

| Section | Pages | Content |
|---|---|---|
| Introduction and setup | 1 | Question; timing diagram |
| Methods and baselines | 1 | Compact; the "novel" label replaced |
| Evaluation design | 1 | Contract; one confirmatory test |
| Results | 2 | Ladder table (validation and test side by side), the ablation, intervals with seasonal coverage, one stress figure |
| Limitations, AI disclosure, conclusion | 1 | |
| Appendix | — | ACI, lag-2, `avg5_52`, diagnostics, subgroups, selection history |

---

## Summary

**Counts by severity:** CRITICAL 0 · HIGH 2 · MEDIUM 8 · LOW 3 (13 findings).

**Top findings.**
1. **A7-01 (HIGH).** The h = 1 test win of `tvp_nl` is mostly standard components.
   - `ols_nl`+AR(1), rebuilt from raw data, scores 14.13 vs `tvp_nl` 13.26 on test (p = 0.087, bootstrap [−1.95, 0.22]).
   - Freezing the weather coefficients (intercept-only drift) gives 13.47 vs 13.26 (p = 0.68).
   - 72 % of the 3.15 Bcf gain over `ols_ar1` is the nonlinear degree-day design. The "time-varying weather sensitivity" adds about 0.2 Bcf.
2. **A7-02 (HIGH).** Conformal coverage is calibrated only marginally. On test, 80 % split-conformal coverage is 0.96–0.99 in the injection season and 0.44–0.56 in the withdrawal season at h ≥ 2 (0.63 for `tvp_nl` at h = 1). Coverage by season is still unreported, yet the ledger says "Supported".
3. **A7-03 / A7-04 (MEDIUM).**
   - The h = 1 forecast is issued a week before the consensus forms.
   - The "not deployable" h = 1 oracle (11.64 test) is actually the pre-release nowcast.
   - There is no consensus comparison or citation. 13 Bcf is probably about twice the consensus miss (unverified).
4. **A7-05 to A7-08 (MEDIUM).**
   - Single 3-winter window.
   - "Novel" used for standard methods.
   - Residual drift and mechanism language.
   - Forking-paths optics and pre-registration resting on local timestamps.
5. **Score.** NeurIPS main track 3 (reject; confidence 4). Workshop or course: weak accept if the claims are narrowed as in §5.

**Report path:** /Users/ianlent/ml4ts_natgas/docs/audit/multi/agent7_adversarial.md. Scratch scripts are in /private/tmp/claude-501/-Users-ianlent-tal-rep/bc2ee21c-c048-4c0d-8ed7-9c9fde9df7bd/scratchpad/multi/agent7/.
