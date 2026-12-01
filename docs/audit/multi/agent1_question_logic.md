# Agent 1: research question and logical coherence audit (2026-12-01)

Scope: whether the research question is well defined and whether the methodology, as run, answers it. Sources audited:
docs/PLAN.md (working tree, uncommitted edits), docs/SCOPE_REVIEW.md, docs/contract/EVALUATION_CONTRACT.md, README.md,
docs/guide/guide.html, natgas/{info,models,backtest,data}.py, results/*.csv. No project file other than this report was
changed. The test was not re-opened; `backtest.run` was called on validation dates only.

Scratch scripts (audit-only, reproducible):
- `/private/tmp/claude-501/-Users-ianlent-tal-rep/bc2ee21c-c048-4c0d-8ed7-9c9fde9df7bd/scratchpad/multi/agent1/olsnl_ar1.py`:
  rebuilds `ols_nl` + AR(1) from raw data and the saved forecast rows. It first reproduces the saved `ols_nl` and `ols_ar1`
  forecasts (max abs difference 5.7e-14). Its HLN-DM matches the project's `dm_test` (tvp_nl vs ols_ar1, test h=1:
  p = 0.000221, same as results/test_confirmation.csv).
- `/private/tmp/claude-501/-Users-ianlent-tal-rep/bc2ee21c-c048-4c0d-8ed7-9c9fde9df7bd/scratchpad/multi/agent1/level_only.py`:
  a validation-only `backtest.run` (2020-01-03..2023-12-29) of `tvp_nl` against a nonlinear TVP in which only the intercept
  drifts. It reproduces the saved `tvp_nl` MAEs exactly (14.09 / 27.82 / 29.25).

Status labels in this report: **Confirmed** (recomputed), **Suspected** (inferred, not fully verified), **Unverified**
(an assumption that cannot be checked offline).

---

## 1. Research-question assessment

**Four non-equivalent versions of the question exist.**

| Source | Question | Comparator for the "drift" half |
|---|---|---|
| PLAN.md:12-14 | "How much of the week-to-week movement … can be forecast from information available before EIA's Thursday report, and does a **linear** state-space model whose weather sensitivity **and baseline balance** drift over time beat (a) the industry's five-year-average benchmark and (b) a **static weather regression**?" | `ols` (static, no error correction) |
| SCOPE_REVIEW.md:7 | "How much of the weekly storage change can **public weather data** forecast before EIA's report, and does a weather model whose sensitivity drifts add anything beyond **a regression with error correction**?" | a regression with error correction |
| guide.html:127 | "… does a state-space model whose weather sensitivity drifts over time add anything beyond **a well-specified regression**?" | not defined |
| Contract §5.3-5.5 (EVALUATION_CONTRACT.md:99-103) | operationally: is a novel model better than the best non-novel model (`ols_ar1` at h=1), and is `tvp_nl` better than `ols_nl` (the drift test) | `ols_ar1` (linear) and `ols_nl` (no error correction) |

**Verdict.**
- The **target, horizons, origins, splits and metric are precise and measurable.** `d_l48` is in Bcf; h = 1, 2, 4 report
  weeks; origins are release days; the splits are frozen; MAE is primary; DM with Holm is used.
- The **prediction task operationalizes the first half** ("how much is forecastable") reasonably, with three caveats:
  - "How much" is never turned into one reported quantity. The write-ups give MAE and skill against `avg5`, but no
    statement such as "x % of the non-seasonal variance".
  - The h = 1 origin does not match the stated market motivation (finding Q2).
  - "Public information" is narrowed to climatology beyond the observed days, which excludes public weather forecasts
    (finding Q4).
- The **second half (drift) is not answerable by the frozen design under any of the four wordings.** PLAN §1's comparator
  (b) is the weak one that the first audit rejected. SCOPE_REVIEW's and the guide's comparator ("regression with error
  correction" / "well-specified regression") is, in the like-for-like nonlinear form, not a contract candidate. And no
  candidate separates **sensitivity** drift from **baseline (intercept)** drift (finding Q3).
- **Scope.** Intervals (split conformal, ACI) take up a large share of the results (PLAN §5d, §5e.5, guide 119, 504-505),
  yet appear in no version of the question.

---

## 2. Findings

Format: `ID | Severity | Domain | Finding | Evidence | Why it matters | Confidence | Recommended fix | Rerun required?`

### Q1 | HIGH | Question definition
**Finding.** The research question is stated four different ways (table in §1). None matches what the frozen evaluation
can answer:
- PLAN §1 still names a **linear** model, comparator (b) = **static** regression, and "baseline balance" drift. The selected
  model is nonlinear in weather; the comparator was replaced by `ols_ar1` after audit; and baseline drift is never tested.
- "How much" is not operationalized as a single quantity.

**Evidence.** PLAN.md:12-14; SCOPE_REVIEW.md:7; guide.html:127; EVALUATION_CONTRACT.md:99-103. Under PLAN §1's literal
comparator the answer is a trivial "yes" (test h = 1: `tvp_nl` 13.26 vs `ols` 19.31, results/test_scores.csv). Under the
contract's comparator, validation gives "not supported" (Holm p = 0.080, results/validation_selection.csv row 3).

**Why it matters.** The paper's required "Introduction and research question" section has no single question that the
experiments answer. A reviewer can pick the version that makes the result look weakest or strongest.

**Confidence.** Confirmed.

**Fix.** Adopt one question (§5 gives a recommendation). Delete PLAN §1's "linear" and "(b) a static weather regression",
or keep them only as history. Define "how much" as MAE skill against `avg5`, with variance explained as a descriptive
companion (see Q12).

**Rerun required?** No.

### Q2 | HIGH | Task operationalization (origin vs motivation)
**Finding.** The h = 1 forecast is issued at the **previous** report's release, a week before the target is published. The
write-ups instead present h = 1 as the number the market trades on:
- PLAN.md:25: "h = 1 is the 'storage estimate' the market trades on".
- guide.html:126: "The market reacts to the gap between the forecast and the print".

**Evidence.**
- The target window is gas days origin−6 … origin (info.py:56-58 with WINDOW_END_OFFSET = 1; origin = last_week + 6).
- No storage data arrive between two releases: `Forecaster.advance` updates only at release origins (backtest.py:48-60).
- So a forecast made the day before the target's release has exactly the `oracle` h = 1 inputs: all 7 days observed, and
  the same state and parameters.
- That deployable day-before-release nowcast scores 11.64 Bcf on test and 13.49 on validation for `tvp_nl` (oracle rows,
  results/test_scores.csv, results/validation_scores.csv).
- Yet PLAN.md:34 labels `oracle` "**No.** … never ranked against deployable forecasts".
- PLAN.md:150 compares the model with analyst consensus misses ("roughly single-digit Bcf (citation needed …)"). Those
  estimates are formed the day before release, so the comparison is inconsistent in timing, as well as uncited.

**Why it matters.**
- The headline framing misdescribes what h = 1 measures.
- The forecast most relevant to the motivating use case is hidden as a "non-deployable scenario".
- The consensus comparison mixes origins.

**Confidence.** Confirmed for the information mapping. The scores already exist. That CPC posts Thursday's value by
Wednesday of the next week is assumed; it is a weaker assumption than next-morning availability.

**Fix.** Either:
- (a) reword: h = 1 is "a forecast issued at the previous release, six days before the target's release"; or
- (b) add a clearly defined fourth row, "day-before-release nowcast (= `oracle` at h = 1; deployable at the later origin)".
  Do not relabel h ≥ 2 `oracle`, which remains a scenario.

Drop or cite the consensus comparison, and state its timing.

**Rerun required?** No. These are relabelled existing numbers. Any new ranking would be post-test and must be labelled so.

### Q3 | HIGH | Methods vs question (the drift hypothesis)
**Finding.** The design cannot isolate "weather sensitivity drifts":
- `tvp_nl` lets the **intercept, HDD and CDD** coefficients drift together (models.py:32, 126).
- The §5.5 comparator (`ols_nl`) has no error correction. This is acknowledged at PLAN.md:203 and 263.
- There is also no **intercept-only-drift** comparator. A random-walk intercept is itself a form of error correction. This
  part is **not** acknowledged.

The h = 1 test headline "19 % below the strongest simple model" (guide.html:116; PLAN.md:260) also depends on the candidate
set: the strongest simple model in the set (`ols_ar1`) has a linear weather response.

**Evidence (new).**
1. **Validation only, own run** (`level_only.py`). A nonlinear TVP with only the intercept drifting (q_HDD = q_CDD = 0)
   compared with `tvp_nl`:

   | h | Intercept-only TVP | `tvp_nl` | HLN-DM p |
   |---|---|---|---|
   | 1 | 14.47 | 14.09 | 0.50 |
   | 2 | 26.84 | 27.82 | 0.21 |
   | 4 | 27.46 | 29.25 | 0.18 |

   Sensitivity drift adds nothing detectable beyond level drift, and the intercept-only model is better at h ≥ 2.
2. **Post-test, exploratory only** (`olsnl_ar1.py`, rebuilt from raw data and saved rows; not a contract candidate; it
   cannot support any confirmatory claim).

   | Period, h = 1 | `ols_nl` + AR(1) | `tvp_nl` | DM p (`tvp_nl` vs `ols_nl` + AR(1)) |
   |---|---|---|---|
   | Validation | 14.32 (reproduces the final audit's figure) | 14.09 | 0.67 |
   | Test | 14.13 | 13.26 | 0.087 |

   Of `tvp_nl`'s 3.15 Bcf test gain over `ols_ar1`, 2.28 Bcf (72 %) is reproduced by a static nonlinear regression plus a
   one-week residual correction (φ ≈ 0.57). That model is also significantly better than `ols_ar1` on test (p < 0.001).
3. **In-sample, training 2010-2019.** A likelihood-ratio test of q_HDD = 0 within `tvp_nl` gives LR ≈ 21.4 (`tvp`: 39.6),
   so the drift variance is not zero in sample. The MLE q values reproduce PLAN.md:206 (75.3 → 33.6). TVP innovations keep
   annual autocorrelation (PLAN.md:295), however, so this cannot separate drift from residual misspecification.

**Why it matters.**
- The mechanism named in the question cannot be identified.
- The h = 1 headline is the gain over a linear comparator.
- The write-ups oscillate between "suggestive of real drift" (PLAN.md:206) and "explanation is unsupported"
  (guide.html:586). They also conflate "no forecast value beyond error correction" with "no drift", which is the confusion
  between predictive accuracy and explanation.

**Confidence.** The confirmed numbers are confirmed. The interpretation (that level adaptation and nonlinearity explain most
of the gain) is suspected but well supported.

**Fix.**
- Keep the frozen claim exactly as frozen: selected; significant against `ols_ar1` on test; not "supported".
- Name the comparator in every headline ("19 % below `ols_ar1`, a linear regression with one-week error correction").
- Report, labelled post-hoc or post-test, that `ols_nl` + AR(1) and an intercept-only nonlinear TVP match `tvp_nl` on
  validation.
- Add both as labelled post-test comparators in the prospective holdout, which contract §6 allows.
- Rephrase the drift result as "drifting weather coefficients were not shown to improve forecasts beyond level adaptation
  and error correction". Do not say "drift is absent".

**Rerun required?** No new test run. A prospective-holdout addition is optional.

### Q4 | MEDIUM | Conclusions vs information-set design (h ≥ 2)
**Finding.** The h ≥ 2 conclusions are about climatology, but some are stated as if they were about public data:
- "Two and four weeks ahead, nothing reliably beats the five-year average" (guide.html:118, unqualified first sentence)
  holds only because the deployable information set beyond the observed days is pure climatology. Public NOAA forecasts
  are public information under the stated question ("public information available before the report", guide.html:127;
  "public weather data", SCOPE_REVIEW.md:7), but they are excluded.
- The h = 2 target window is gas days **origin+1 … origin+7**, which is the short-range forecast window. The h = 4 window
  is origin+15 … origin+21 (info.py:56-58; target = last_week + 7h; origin = last_week + 6).
- "A weather forecast is the largest missing input" (PLAN.md:267; guide.html:118) ranks weather against inputs that were
  never tested (production, LNG, pipeline flows).

**Evidence.**
- results/test_scores.csv, h = 2: `tvp_nl` `observed_plus_normal` 30.42 vs `oracle` 12.97.
- guide.html:503 "A good weather forecast would sharply improve accuracy beyond one week … Supported, as a bound". "Good"
  is not "perfect", and no realistic forecast was evaluated.

**Why it matters.** It is a negative result stated more generally than the design supports. The h = 2 oracle gap is
plausibly largely recoverable with a public 1–7-day forecast; the h = 4 gap mostly is not. The write-up treats the two the
same.

**Confidence.** Confirmed for the window arithmetic and wording. That h = 2 skill is recoverable is suspected (not tested).

**Fix.**
- Always qualify: "without a weather forecast (climatology beyond the observed days)".
- State the day-ahead window of each horizon.
- Replace "largest missing input" with "the only missing input we tested, worth up to ~17 Bcf at h = 2 under perfect
  knowledge".
- List archived NOAA forecasts as future work.

**Rerun required?** No.

### Q5 | MEDIUM | Causal claim from residuals (Christmas weeks)
**Finding.** Christmas-week misses are attributed causally to a holiday drop in demand:
- guide.html:487: "That is a systematic holiday drop in industrial and commercial demand, which neither weather nor
  harmonics can represent."
- PLAN.md:299: "points to a holiday drop in industrial and commercial demand".

No demand data are used; the evidence is the sign of the residuals. Two things go unsaid:
- **The effect was visible in the training data before any model was frozen.** It is a known omitted calendar effect,
  not a discovery.
- One of the three cited weeks is confounded.

**Evidence.**
- Training-only in-sample `ols_nl` fit, 2010-2019 (own computation). Residuals for weeks whose gas-day window contains
  25 December are positive in 9 of 10 years, mean +27.8 Bcf, against an overall residual SD of 18.4 (2010-12-31 +41.1,
  2014-12-26 +49.5, 2018-12-28 +66.4; only 2016-01-01 is negative, at −21.5).
- The pattern continues out of sample at h = 1 for `tvp_nl`: 2021-01-01 +44.8, 2021-12-31 +66.4, 2022-12-30 +56.8,
  2023-12-29 +59.8, 2024-12-27 +36.3, 2025-12-26 +44.9 (results/validation_forecasts.csv, results/test_forecasts.csv).
- The `oracle` errors are similar (57.9, 43.0, 48.7, 36.3, 44.9), so the miss is in the model's response, not in the
  weather input.
- Week ending 2022-12-30 spans Winter Storm Elliott (HDD 251–256, actual −221 Bcf). Elliott-era supply and demand
  disruptions are an alternative explanation; the final audit also notes this (audit_7.7_final.md:168).
- Alternatives that are not ruled out: holiday-period supply or reporting effects; Elliott in 2022.

**Why it matters.** The claim is mechanistic language from correlational evidence. Calling it a post-test finding also
hides a design omission that was visible in training.

**Confidence.** Confirmed that the effect exists in training. The mechanism is unverified.

**Fix.**
- Reword: "a recurring Christmas-week residual (positive in 9 of 10 training years and every validation and test year),
  consistent with, but not shown to be, reduced holiday demand".
- Disclose that it was visible in training residuals.
- Test a holiday dummy only on the prospective holdout, labelled post-test.

**Rerun required?** No.

### Q6 | MEDIUM | The objective promises an attribution the design cannot deliver
**Finding.** PLAN §1 promises to say "where the remaining error lives: supply, LNG exports, power burn, or reporting noise"
(PLAN.md:39-42). The ladder is said to isolate "the part no weather can explain (the oracle's residual error)"
(PLAN.md:74). The oracle residual is called "the floor for any weather-only model" (PLAN.md:150).

**Evidence.**
- The contract allows only HDD, CDD and calendar predictors (EVALUATION_CONTRACT.md:19). No supply, LNG or power-burn
  series exists in data/raw.
- The oracle residual depends on the model: on test at h = 4 it is 13.91 for `tvp_nl` and 23.14 for `tvp`. On test at
  h = 1 `tvp_nl` oracle reaches 11.64, below the claimed 16–19 "floor" (results/test_scores.csv).
- Only CONUS aggregate degree days are used, so "weather-only" is really "CONUS-HDD/CDD-only".

**Why it matters.** It states an aim the methods cannot meet, and a "floor" that the project's own later results break.

**Confidence.** Confirmed.

**Fix.** Remove the error-attribution sentence and the "floor" claim. Define the ladder as "error of model m given perfect
target-week CONUS degree days", which is model-specific.

**Rerun required?** No.

### Q7 | MEDIUM | Internal inconsistencies in the only manuscript-like document
**Finding.** PLAN.md still carries superseded or false statements next to the corrected ones. The final audit says these
were "reworded here and in the plan" (guide.html:569), but PLAN.md still contains:
- **§5 (preliminary) not struck.**
  - Line 148: "Five observed days" (it is 6).
  - Line 150: "floor" (see Q6).
  - Line 149: "not a better weather model". This is true for `tvp` but contradicted by `tvp_nl`.
- **Line 207:**
  - "At h ≥ 2 no model beats a no-weather ARIMA". This is false as written: on validation at h = 2, `ols_ar1` scores 26.77
    against `arima_fourier` 27.07 (results/validation_scores.csv).
  - "a weather forecast is the missing input, not a better model". This contradicts §5e.3 (PLAN.md:267) and was flagged
    at audit_7.7_final.md:160.
- **Status labels.** §3 still marks done items "PRELIMINARY" or "PLANNED" (lines 69, 74, 76, 81). Line 58 says quantifying
  vintage is "PLANNED"; it was never done.
- **Model definition.** Line 82 defines `ols_nl` with "a CDD × summer indicator"; the code and contract use CDD²
  (models.py:50; EVALUATION_CONTRACT.md:58).
- **Bootstrap status.** Line 315 says the block bootstrap is "not yet run"; results/test_bootstrap.csv exists.

**Why it matters.** The paper will be drafted from this file, and stale claims will propagate.

**Confidence.** Confirmed.

**Fix.** Consolidate PLAN into "frozen design + final results". Move §5/§5b to a dated history appendix with a banner.
Correct line 207, line 82 and the status labels.

**Rerun required?** No.

### Q8 | MEDIUM | Alternative explanation ignored: the "harder test period at h ≥ 2"
**Finding.** PLAN.md:268 reports "The test period is harder at h ≥ 2 … The five-year average degrades less" but gives no
explanation. The data point to weather anomalies, not to model decay. Separately, the summer biases point to level drift,
which is the untested half of the PLAN §1 hypothesis.

**Evidence** (own computation from results/{validation,test}_forecasts.csv).

The rise is entirely in winter (Nov–Mar) MAE at h = 2:

| Model, h = 2 | Validation winter MAE | Test winter MAE |
|---|---|---|
| `ols` | 42.4 | 55.5 |
| `tvp_nl` | 44.8 | 55.1 |
| `avg5` | 47.1 | 53.6 |

- Summer MAE is unchanged (`ols` 16.8 → 19.3; `tvp_nl` 15.9 → 14.6; `avg5` 17.1 → 17.1).
- With oracle weather, winter MAE does not rise (`ols` 20.6 → 20.0; `tvp_nl` 19.5 → 16.3).
- The SD of the target-week HDD anomaly (oracle − normal) rises from 19.4 to 21.6, and the target SD from 93.9 to 101.1.
- The two cold stress windows produce 65–93 Bcf misses (results/test_run_log.txt).
- Separately, the static regressions are biased in the test summers: mean error −8.0 for `ols` (−8.6 with oracle weather)
  against −1.3 for `tvp_nl`. This fits a shifted baseline balance that an expanding-window intercept cannot track.

**Why it matters.**
- Without the decomposition, readers may infer that the models degraded.
- The summer-bias pattern is the only evidence bearing on the "baseline balance drift" part of the question, and it goes
  unused.

**Confidence.** The decomposition is confirmed. The structural interpretation of the summer bias is suspected.

**Fix.** Add a two-line decomposition (winter/summer × deployable/oracle). Report the summer bias descriptively, as
evidence about level adaptation, not as a causal LNG claim.

**Rerun required?** No.

### Q9 | MEDIUM | Target ≠ "the number EIA publishes"
**Finding.** The target is the difference of **latest-vintage** stock levels (data.py:63-64). The question and guide frame
it as the weekly headline that EIA publishes and the market reacts to (guide.html:114, 126). That headline is the
first-print net change, which can differ through revisions and reclassifications. PLAN.md:58 calls quantifying this
"PLANNED"; it was never done.

**Evidence.** EVALUATION_CONTRACT.md:17; PLAN.md:58. No first-print series exists in data/raw.

**Why it matters.** It is an unmeasured gap between the operationalized target and the stated one. The effect is likely
small on most weeks but concentrated in reclassification weeks.

**Confidence.** Unverified (no network; magnitude unknown).

**Fix.** Either restate the target as "week-on-week difference in latest-vintage L48 working gas", or quantify the
difference on a sample of archived WNGSR first prints. List it in Limitations either way.

**Rerun required?** No (quantifying it would be a data check, not a model rerun).

### Q10 | MEDIUM | Assumptions are explicit but unverified, and the h = 1 claim depends on them
**Finding.**
- **Next-morning CPC availability** is an explicit assumption (info.py:4-5). The h = 1 result is sensitive to it: one day
  later moves `tvp_nl` from 13.26 to 16.02 Bcf on test (results/test_scores_lag2.csv).
- **Weather vintage.** The backtest feeds today's CPC archive values as the "observed" days. Whether CPC's next-morning
  values are preliminary and later revised is not discussed anywhere (grep of info.py, data.py, fetch.py, the contract,
  PLAN and the guide finds no mention of CPC revisions or vintage).

**Evidence.** Commands as cited. guide.html:499 conditions deployment on NOAA timing, but not on vintage.

**Why it matters.** The deployable h = 1 accuracy may be optimistic in real time.

**Confidence.** Unverified.

**Fix.** State both as assumptions in the paper. The prospective holdout, which records SHA-256 hashes of the raw files
(README), is the natural place to measure real-time vintage. Note that this check exists.

**Rerun required?** No.

### Q11 | LOW | A claim cites evidence that is not on disk
**Finding.** guide.html:497 says: "Validation and test, every weather model; bootstrap intervals exclude zero". The block
bootstrap on disk covers only `tvp_nl` against `avg5` and `ols_ar1` at h = 1 (results/test_bootstrap.csv,
results/dryrun_validation_bootstrap.csv).

**Evidence.** Own recomputation (8-week moving blocks, 2,000 resamples): every weather model's 95 % interval for
(|e_model| − |e_avg5|) at h = 1 excludes zero, on validation and on test. Examples: test `ols` [−20.25, −4.53]; validation
`ols` [−14.49, −4.14]. All DM p < 3e-6.

**Why it matters.** The claim is true but unsourced.

**Confidence.** Confirmed.

**Fix.** Add the table to results, or reword the claim to cite the DM tests.

**Rerun required?** No.

### Q12 | LOW | Explanatory language for predictive results; "how much" never answered as a share
**Finding.**
- guide.html:526: "Weather explains most, but not all, of the variance."
- guide.html:128: "the weather that drives it".
- PLAN.md:83, natgas/models.py:19-22 (uncommitted docstring edit) and guide.html:263 motivate drift by "production, LNG
  exports and power burn", with no data on any of them.

**Evidence** (own computation, test, 1 − MSE/Var(actual)).

| Model, information | Variance explained |
|---|---|
| `avg5` (no weather) | 0.785 |
| `tvp_nl` `observed_plus_normal`, h = 1 | 0.967 |
| `tvp_nl` `oracle`, h = 1 | 0.977 |
| `tvp_nl` `observed_plus_normal`, h = 2 | 0.789 |
| `tvp_nl` `oracle`, h = 2 | 0.973 |

Validation is similar. Most of the variance is the seasonal calendar cycle. Weather information explains about 85 % of the
**non-seasonal** variance at h = 1 ((0.967 − 0.785) / 0.215).

**Why it matters.** It answers the "how much" half of the question directly. The current wording credits weather with
variance that the calendar alone captures.

**Confidence.** Confirmed.

**Fix.** Use predictive phrasing ("adding weather reduces MAE by …"). Report the two-level variance decomposition. Mark
the LNG and production story as motivation, not finding.

**Rerun required?** No.

### Q13 | LOW | Scope and description precision
**Finding.**
1. Intervals are a major results block (PLAN §5d, §5e.5) but are outside every version of the research question.
2. "Six of seven gas days observed" (guide.html:116; PLAN.md:25) is typical, not universal:

   | Period | h = 1 cases with 7 observed days (oracle-equivalent) | with 5 observed days | other |
   |---|---|---|---|
   | Validation (209) | 3 | 5 | — |
   | Test (151) | 6 | 6 | one h = 2 case (target 2026-01-02) had 3 observed days |

**Evidence.** results/{validation,test}_forecasts.csv, `days_observed` by h.

**Why it matters.** It is a precision issue. The 6-page limit forces a choice.

**Confidence.** Confirmed.

**Fix.** Make calibrated intervals an explicit secondary aim in one clause, or move them to an appendix. Say "six of seven
on a regular Thursday release".

**Rerun required?** No.

---

## 3. Unsupported or untested assumptions (summary)

| Assumption | Where stated | Status |
|---|---|---|
| CPC posts day d's degree days by the morning of d+1 | info.py:4-5; contract §2 | Unverified; h = 1 is sensitive (+2.8 Bcf at lag 2, test) |
| CPC values used as "observed" equal what was available in real time | never stated | Unverified, unmentioned (Q10) |
| Latest-vintage stock difference ≈ EIA's published weekly change | contract §1 (as a limitation) | Unquantified (Q9) |
| h = 1 = "the storage estimate the market trades on" | PLAN.md:25 | Incorrect timing (Q2) |
| Calendar-aligned `avg5` = "the industry benchmark" | PLAN §1; contract §4 | Approximate; acknowledged (PLAN.md:325); EIA's own published average not compared |
| "Weather sensitivity drifts" | contract §5.5 | Explicit hypothesis, but not identifiable by the candidate set (Q3) |
| "Baseline balance drifts" | PLAN.md:13 | Stated in the question, never given a test (Q3, Q8) |
| Holiday demand causes the Christmas misses | PLAN.md:299; guide.html:487 | Untested mechanism; effect visible in training (Q5) |
| Analyst consensus misses are single-digit Bcf | PLAN.md:150 | Uncited ("citation needed"), and timing-inconsistent (Q2) |

---

## 4. Claims exceeding the evidence (quoted, with file:line)

| # | Claim | Problem | Finding |
|---|---|---|---|
| 1 | guide.html:487 "That is a systematic holiday drop in industrial and commercial demand" | mechanism untested; Elliott confound | Q5 |
| 2 | PLAN.md:299 "That points to a holiday drop in industrial and commercial demand" | as above, softer | Q5 |
| 3 | PLAN.md:25 "h = 1 is the 'storage estimate' the market trades on" | wrong origin | Q2 |
| 4 | PLAN.md:150 "Even the oracle leaves about 16–19 Bcf of error, which is the floor for any weather-only model" | contradicted: test `tvp_nl` oracle h = 1 is 11.64 | Q6 |
| 5 | PLAN.md:41-42 "The same measurement says where the remaining error lives: supply, LNG exports, power burn, or reporting noise." | no such inputs | Q6 |
| 6 | PLAN.md:207 "At h ≥ 2 no model beats a no-weather ARIMA … a weather forecast is the missing input, not a better model" | false on validation h = 2; contradicts PLAN.md:267 | Q7 |
| 7 | PLAN.md:267 / guide.html:118 "A weather forecast is the largest missing input" | other inputs not tested | Q4 |
| 8 | guide.html:118 "Two and four weeks ahead, nothing reliably beats the five-year average." | true only without a weather forecast | Q4 |
| 9 | guide.html:503 "A good weather forecast would sharply improve accuracy beyond one week … Supported, as a bound" | only a perfect forecast was evaluated | Q4 |
| 10 | guide.html:116 / PLAN.md:260 "19 % below the strongest simple model (16.41)" | "strongest" within a set lacking nonlinear + error correction; such a model reproduces 72 % of the gain (post-test, exploratory) | Q3 |
| 11 | PLAN.md:206 "This is suggestive of real drift" | a moving filtered state does not prove drift (guide.html:279 itself says so); level-only TVP matches | Q3 |
| 12 | guide.html:526 "Weather explains most, but not all, of the variance." | the calendar cycle explains about 79 % | Q12 |
| 13 | guide.html:497 "every weather model; bootstrap intervals exclude zero" | true, but no such file on disk | Q11 |
| 14 | PLAN.md:83 "so that any remaining drift is structural (production, LNG exports, power burn)" | a random-walk state cannot attribute cause | Q12 |

Checked and **accurate**: test MAEs, the DM and bootstrap figures in PLAN §5e.1-5e.7, "62 % of weeks / every year"
(test yearly means −2.74 / −3.51 / −3.20), lag-2 "+2.2–2.9", stress-week misses, the conformal coverage ranges,
q_HDD 75 → 34, and the §5.5 validation DM p = 0.0009. All were recomputed from results/*.csv or training data.

---

## 5. Recommendations

1. **One research question.** Recommended sentence for the paper:
   > *Using only public data available at each EIA release (storage history and NOAA daily degree days observed through the
   > previous day, climatology thereafter), how much more accurately than the industry five-year average can the weekly
   > Lower-48 storage change be forecast one, two and four reports ahead, and does a Kalman-filter regression with drifting
   > coefficients improve the one-report-ahead forecast beyond a static weather regression with one-week error correction?*

   Then state in one line that the drift mechanism itself is not identifiable with the frozen candidates (Q3), and that
   intervals are a secondary aim.
2. **Fix the timing framing (Q2).** Describe h = 1 as issued at the previous release. Present `oracle` at h = 1 as the
   "day-before-release nowcast" (11.64 Bcf on test), separate from the h ≥ 2 perfect-forecast scenario. Drop or cite the
   consensus comparison.
3. **Name the comparator in every headline (Q3).** Report the post-hoc evidence, clearly labelled:
   - `ols_nl` + AR(1): 14.32 vs 14.09 on validation; 14.13 vs 13.26 on test, exploratory and post-test;
   - intercept-only nonlinear TVP: 14.47 on validation.

   Write: "the gain is consistent with nonlinear weather response plus level adaptation; drifting weather coefficients add
   no detectable forecast value". Add both comparators to the prospective holdout as labelled post-test entries.
4. **Qualify every h ≥ 2 statement** with "without a weather forecast". Give each horizon's day-ahead window. Remove
   "largest missing input" and "floor" (Q4, Q6).
5. **Christmas weeks (Q5).** Use correlational wording. Disclose that the effect was visible in training (9 of 10 years,
   +27.8 Bcf mean). Treat the missing holiday term as a design omission, testable only on the holdout.
6. **Explain the harder test period (Q8)** with the winter/summer × deployable/oracle decomposition. Report the
   static-model summer bias as descriptive evidence on level drift.
7. **Answer "how much" directly (Q12).** The seasonal cycle accounts for about 79 % of variance; observed weather adds
   enough to reach about 97 % at h = 1, which is about 85 % of the non-seasonal variance.
8. **Clean PLAN.md before drafting (Q7).** Move the preliminary sections to a dated history appendix. Fix line 207,
   line 82 (CDD² not CDD × summer), the status labels, and the bootstrap "not yet run" line.
9. **Limitations (Q9, Q10).** List latest-vintage storage, CPC real-time vintage and next-morning availability as
   unverified assumptions, each with its sensitivity or a plan to check it.

---

## Summary

Counts by severity: **CRITICAL 0, HIGH 3, MEDIUM 7, LOW 3** (13 findings).

Top findings:
- **Q1.** Four inconsistent versions of the research question; none is answerable as worded by the frozen design.
- **Q2.** The h = 1 origin is the previous release, not the market's day-before-release estimate. The market-relevant
  nowcast is the existing `oracle` h = 1 row (11.64 Bcf on test), mislabelled "non-deployable".
- **Q3.** The drift hypothesis cannot be identified. An intercept-only nonlinear TVP matches `tvp_nl` on validation (14.47
  vs 14.09, p = 0.50). Post-test, exploratory: `ols_nl` + AR(1) reproduces 72 % of the 3.15 Bcf test gain (14.13 vs 13.26,
  p = 0.087).
- **Q4–Q6.** h ≥ 2 negatives are overgeneralized to "public data". The Christmas-week claim is causal, although the effect
  was already visible in training. The "floor" and error-attribution claims exceed the design.

Report path: /Users/ianlent/ml4ts_natgas/docs/audit/multi/agent1_question_logic.md
