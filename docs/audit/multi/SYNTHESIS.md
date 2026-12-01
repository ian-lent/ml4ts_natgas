# Adversarial synthesis of the multi-agent audit (2026-12-01)

Agent id: synth. Inputs: `BRIEF.md` and the eight agent reports in this folder (agent1–agent8). Rules followed: `run_test.py --open`
was not run and `natgas.backtest.run(..., unseal=True)` was not called. `natgas.backtest.run` was called once, on validation
targets only. Every test-period number below was recomputed with my own code from the saved `results/test_*.csv` files and raw
data. No project file other than this report was written. Nothing was committed. No network was used: where I rely on Agent 6's
network observations, I say so.

My scratch scripts and outputs are in
`/private/tmp/claude-501/-Users-ianlent-tal-rep/bc2ee21c-c048-4c0d-8ed7-9c9fde9df7bd/scratchpad/multi/synth/`:
- `s_misc.py`/`.out`: CPC posting and vintage, the 2021-06-11 week, the lag-2 bootstrap, variance explained;
- `s_olsnlar1.py`/`.out`: `ols_nl` + AR(1) on validation and test, and the counterfactual selection;
- `s_refit2026.py`/`.out`: the 2026 `tvp_nl` multi-start fit and the h-step sensitivity;
- `s_coverage.py`/`.out`: coverage by season, and Gaussian coverage under `oracle` vs `observed_plus_normal`.

Method: I did not average the agents or take a majority view. Several agents share evidence: Agents 2 and 6 share the CPC file
timestamps, and Agents 1, 4, 5 and 7 share one `ols_nl` + AR(1) specification. Agreement among them is therefore not
independent confirmation. Every disputed or high-impact item was re-derived (§1). The verdicts in §2–§3 rest on that
re-derivation.

---

## 1. Independent re-derivations (what I checked myself)

| # | Check | My result | Verdict on the agents |
|---|---|---|---|
| a | **CPC posting time.** Local mtime and last date column of each file. | `data/raw/cpc/2026_UtilityGas.Heating.txt`: written **Mon 2026-11-30 16:28 EST**, last day **2026-11-28**. `~/infra_atlas/vendor/degree_days/2026.Heating.txt` (Population weights, same CPC directory): written **Thu 2026-11-05 06:30 EST**, last day **2026-11-03**. Agent 6's live download (`agent6/dl_cpc/ug.txt`): **Tue 2026-12-01 08:52 EST**, last day **2026-11-29**. Agent 6 also reports `Last-Modified` 08:07 GMT (03:07 ET), which I cannot re-check offline. | Confirmed. The three snapshots fall on Mon, Tue and Thu. All three fit one mechanism, a single overnight update that adds day D−2. None fits "D posted by the morning of D+1". An update between 08:52 and 10:30 ET is not excluded, but no observation shows one. The prior audit's "CONDITIONAL, unverifiable offline" was too weak, because the local evidence was available offline. |
| a′ | **CPC revisions (weather vintage).** Cell-by-cell comparison of vintages. | 2026 Population HDD/CDD, Nov-5 vintage vs Nov-30 vintage: 307 overlapping days × 10 regions, **0 differences**. UtilityGas HDD, Nov-30 vs Dec-1 vintage: 0 differences over 332 days. 2016–2025 files, Sep-21 vintage vs Nov-30 vintage: **0 differences**. | **New evidence.** It largely resolves Q10 and A2-08: no revision appears once a value is posted. It cannot say whether values are revised within the first day of posting. |
| b | **`ols_nl` + AR(1)**, own class (`OLSAR1` with the nonlinear design). Validation via `run`; test via own code from raw data and saved `hdd_in`/`cdd_in`. Saved `ols_ar1` is reproduced as a control (validation max\|Δ\| 0.0; test 5.7e-14). | Validation 14.321 / 26.430 / 26.956. Test **14.128** / 31.282 / 32.132. Test h = 1: DM `tvp_nl` vs it p = **0.087**; it vs `ols_ar1` p = 0.0001. Test h = 1 by season (it vs `tvp_nl`): injection 9.67 vs 9.36, withdrawal 21.08 vs 19.35. | Agents 1, 4, 5 and 7 agree on these numbers, and they are confirmed. **Agent 4's consequence is partly wrong.** Under the frozen rule (`run_validation.py:17-18`: ties within 0.5 Bcf go to the simpler model), adding `ols_nl_ar1` would change the selection only at h = 1. At h = 2 the rule picks **`ols_ar1`** (26.77, within 0.34 and simpler). At h = 4 it still picks **`arima_fourier`** (27.07, within 0.12). The h ≥ 2 conclusion is unaffected. |
| c | **2026 `tvp_nl` refit.** `Forecaster.X_all[True]` on weeks ≤ 2026-01-02. The project's `TVPNL().fit`, then 10 random starts (N(0, 3) on log θ) with Nelder–Mead → L-BFGS-B, and a profile in q_HDD. | The project fit has nll **3408.1286** (r 148.6, q_int 14.7, **q_HDD 0.648**, q_CDD 1.80). The best multi-start fit has nll **3403.7547** (r 101.1, q_int 10.36, **q_HDD 36.16**, q_CDD 2.45), reached by 4 of 10 starts. 3 starts end at the project point, and 3 more at worse points (3420.99, 3421.73). The q_HDD profile is bimodal, with a small barrier near q_HDD ≈ 2 (nll 3408.26), so the project point is a genuine local optimum and not a non-convergence. My filter reproduces the saved 2026 rows to 0.0. Refiltering 2026 with the better optimum gives a full-test h = 1 MAE of **13.561** (saved 13.265), h = 2 30.314, h = 4 31.895. | Agent 3's numbers are confirmed exactly. The interpretation is disputed in §2.3. |
| d | **Coverage by season.** Validation from `validation_interval_rows.csv`. Test split conformal recomputed from the saved forecasts with `natgas.intervals`, calibrated on validation as in `run_test.py`. Gaussian coverage under `oracle` vs `observed_plus_normal`. | 80 % split conformal, test, h ≥ 2: injection **0.96–0.99**, withdrawal **0.44–0.56**. At h = 1: injection 0.86–0.96, withdrawal 0.59–0.73. Gaussian, h ∈ {2, 4}, all weather models pooled, test: `oracle` inj/wd **0.80 / 0.75** (overall 0.78); `observed_plus_normal` **0.72 / 0.34** (overall 0.58). Validation: `oracle` 0.77 / 0.73; `observed_plus_normal` 0.71 / 0.45. | Agents 3, 4 and 7 are all right, and they describe **one** mechanism (§2.4). |
| e | **2021-06-11.** Regional changes in the raw EIA files. | Week 2021-06-11: `d_l48` **+16** (98 and 55 in the neighbouring weeks). `d_pacific` **−40**, against a 5-week rolling median of +5 (about 30 robust SDs). Every other region is normal. A screen of all regions over 2010–2026 finds no other summer jump of this kind. Winter outliers are weather-driven. The h = 1 errors that week are −53 to −82 for every model. Dropping the week moves the validation `tvp_nl` vs `ols_ar1` p-value from 0.0399 to 0.0442. | Agent 6 is confirmed from the project's own data. The data are consistent with a ~51 Bcf working-to-base reclassification (−40 = +11 flow − 51); the 51 Bcf figure itself is from EIA's text, which Agent 6 read online. The numerical impact is small. |
| f | Other spot checks. | Lag-2 test h = 1: Δ −2.722, bootstrap 95 % CI [−4.16, −1.32], DM p 0.00014 (Agent 2 confirmed). Lag-2 test ranking: `tvp_nl` 16.02 < `ols_ar1` 18.75 < `tvp` 18.98 < `ols_nl` 19.67 < `ols` 21.73, so Agent 5's "ranking unchanged is false on test" is confirmed. Validation→test h ≥ 2 rises for weather/ARIMA models are 2.17 (`tvp_nl`, h = 4) to 7.25 (`tvp`, h = 4), so Agent 5's "2–6 Bcf is wrong" is confirmed. Test h = 1, 1 − MSE/Var: `avg5` 0.785, `tvp_nl` 0.967, oracle 0.977 (Agent 1 confirmed). Quoted texts at guide_template.html:429/441/497/505, build_guide.py:6 and PLAN.md:150/206/209/284/290/303 match the agents' quotations. | Confirmed. |

---

## 2. Disagreements and how I resolve them

### 2.1 The `ols_nl` + AR(1) numbers (Agents 1, 4, 5, 7; also Agent 8)
There is no numerical disagreement. Validation is 14.32 / 26.43 / 26.96, and test h = 1 is 14.13 (p = 0.087), all reproduced
in (b). The disagreement is about what follows from them.
- **Agent 4 (A4-01):** "the frozen rule would have selected it at h = 1, 2, 4". **Incorrect for h = 2 and h = 4** (see (b)).
  Only the h = 1 selection depends on this omission. "Nothing beats avg5 at h ≥ 2" does not.
- **Agent 7 (A7-01):** "the gain … is explained by a nonlinear weather response plus error correction". This is too strong.
  The post-test comparator recovers 2.28 of 3.15 Bcf (72 %). The remaining 0.86 Bcf favours `tvp_nl` (p = 0.087, bootstrap
  [−1.95, 0.22]): not significant, but not zero. The correct phrasing is "most of the gain is reproduced by …; the residual
  advantage of the TVP is not significant".
- **Agent 8 (A8-06 gap):** "`ols_nl_ar1` is untested". It is now tested by four agents and by me, but only post-test. It still
  cannot enter any confirmatory claim (contract §6, line 109).

### 2.2 NOAA/CPC availability: Agents 2 and 6 vs the final audit's "conditional"
The two agents share their first piece of evidence (the project file's mtime). Agent 2's second piece is the infra_atlas file;
Agent 6's is the live header. Together with my reading, that makes three snapshots on three different weekdays, all
consistent with D+2.
- **My verdict:** the next-morning assumption is **probably false**. Confidence is medium-high: there are three observations
  from one week and no observation of a later-morning update.
- The final audit's "deployment justified, conditional on next-morning posting" should now read "the condition appears not to
  hold".
- The pre-registered lag-2 sensitivity is the realistic deployable result: `tvp_nl` test h = 1 **16.02** vs `ols_ar1` 18.75,
  p = 0.00014.
- This does **not** invalidate the confirmatory comparison, because the sign and significance hold at lag 2.
- **A consequence no agent drew:** `natgas/info.py:76-77` raises `ValueError` when an "observed" day is missing. Under D+2
  posting, the frozen prospective procedure therefore **cannot run on the release morning**. The 2026-11-25 issue worked only
  because it ran 5 days late (`issued_at` 2026-11-30 17:45, `weather_last_day_on_file` 2026-11-28). The holdout therefore
  measures the lag-1 protocol, which is not deployable, not a real-time forecast.

### 2.3 Agent 3's 2026 local optimum: are the published test numbers "wrong"?
The facts are confirmed (c). I **disagree with the HIGH rating and with "not what the stated method produces" as a finding of
error in the results.**
- The frozen, pre-registered estimator is the code: three Nelder–Mead starts and the best of them (`models.py:129-135`). The
  saved test rows are exactly what that estimator produces on these data, so **they are one valid run of the frozen protocol,
  not wrong numbers.**
- What is wrong is the *description*. "Maximum-likelihood estimates" (contract §4; guide §5.5) is false for the 2026 refit.
  Any statement about 2026 q_HDD or about drift in 2026 is also unsupported.
- Replacing the 2026 rows with the better optimum would be a post-test change (contract §6), and so would a new "official"
  13.56. The same applies to an optimizer change for the existing prospective rows.
- Report the sensitivity beside Table 4: 13.56, DM p = 0.00073 per Agent 3, conclusions unchanged.
- The sensitivity *worsens* `tvp_nl`. So the frozen run favoured the headline by 0.30 Bcf, and disclosure matters more than if
  it went the other way.
- Severity: **MEDIUM** (S-08). It would be HIGH only if left undisclosed.

### 2.4 Under-coverage of intervals: Agent 3 (weather-input variance) vs Agents 4 and 7 (season)
These are not competing explanations. The seasonal coverage table (d) shows one mechanism.
- **Gaussian intervals.** With perfect weather, the h ≥ 2 Gaussian intervals cover 0.78 overall and 0.75 in the withdrawal
  season. With climatology they cover 0.58 overall and 0.34 in the withdrawal season. So the model SDs are roughly right for
  *known* weather. Most of the h ≥ 2 Gaussian under-coverage is the omitted variance of weather that is unknown at the origin
  (Agent 3, confirmed). That variance is concentrated in winter.
- **Split conformal.** The conformity scores are realized errors with climatology weather, so they *include* the winter
  weather variance. Because the pool is season-blind, conformal intervals spread that variance evenly across the year. They
  over-cover summer and under-cover winter (Agents 4 and 7, confirmed). The marginal coverage near 0.80 is an average of the
  two.
- **The fix is one fix.** Make the interval scale depend on season, or on the predicted weather uncertainty. Agent 4's
  validation-only Mondrian conformal is one form of it. Any test use is post-test.
- PLAN.md:303 says the Gaussian band under-covers "in summer". That is reversed (Agent 5, confirmed).

### 2.5 Agent 6's reclassification finding (2021-06-11)
- **Confirmed** from the project's own regional files (e).
- **Agreed:** it is a target-definition issue. `d_l48` is EIA's net change, reclassifications included. One of the guide's
  "eight largest misses" is a data artifact.
- **Disputed:** its weight. It moves no p-value materially (0.0399 → 0.0442) and no test number. It belongs in the target
  definition, together with the latest-vintage issue (S-09), at MEDIUM, and is not a standalone HIGH or MEDIUM.
- **A small extra:** in the following week (2021-06-18), the dynamic models carry that −50 residual. Their errors that week
  are near 0, against −25 to −30 for the static models. This is a coincidental help, so the artifact does not obviously favour
  the headline model.

### 2.6 Agent 5's corrections vs the guide text
Every Agent 5 "Incorrect" item I spot-checked reproduces:
- "2–6 Bcf" at guide_template.html:429 (true range 2.17–7.25);
- "The ranking is unchanged" at :441 (false on test);
- PLAN.md:303 (reversed);
- PLAN.md:284 slope range (`avg5` validation 0.938);
- build_guide.py:6 "no number in the guide is typed by hand" (false).

These are prose errors. No results table is wrong. I adopt Agent 5's corrections list unchanged. One addition: guide :497
("bootstrap intervals exclude zero … every weather model") should cite Agent 1's recomputation if it is kept, and that
recomputation must be committed (S-05).

### 2.7 Smaller disagreements
- **Lag 2 as primary.** Agent 2 says "co-primary or primary"; the contract makes lag 1 primary. Resolve by reporting
  **both** in the main results table, with lag 1 labelled "pre-registered primary (assumes next-morning posting)" and lag 2
  "pre-registered sensitivity; realistic availability". Do not relabel lag 2 as the confirmatory test after the fact. Both
  give the same verdict, so nothing is gained by switching.
- **The consensus benchmark.** Agent 7 asserts that consensus misses are "commonly cited at roughly 5–8 Bcf", but marks this
  unverified. Agent 6 searched online and found **no** published magnitude. Agent 7's figure is therefore as unsupported as
  PLAN.md:150 and must not enter the paper (S-15).
- **Severity of the research-question inconsistency.** Agent 1 rates it HIGH. I rate it MEDIUM: no paper exists yet, so it
  is a drafting fix with no effect on results.
- **The oracle at h = 1 as a "day-before-release nowcast"** (Agents 1 and 7). This is correct even under lag-2 posting: all 7
  target-week days are posted by the Saturday after the week, and no storage report arrives between the two releases. It is
  however issued at a *different origin* from the pre-registered cases. Report it as a labelled descriptive row: test 11.64,
  validation 13.49. Never rank it.

---

## 3. Criticism I reject or narrow; issues the agents missed; fixes that would cause new problems

**Criticism narrowed or rejected.**
1. **A4-01, selection consequence.** Only h = 1 changes (§2.1).
2. **A7-01, "explained by".** Write "mostly reproduced by" (§2.1).
3. **A3-H1, "headline numbers are not the stated method's output".** The numbers are the frozen estimator's output; the
   estimator is mis-described (§2.3).
4. **Q10 / A2-08, CPC revisions.** The vintage comparison (a′) finds no revisions across months. This is downgraded to a LOW
   residual caveat (S-27).
5. **A7-04's 5–8 Bcf consensus figure.** Unsupported; drop it (§2.7).
6. **The A8-14 premise.** "The only review artifacts are AI audits" is true of this machine. Whether human feedback exists is
   the student's knowledge, not an audit finding of non-compliance.
7. **A4-06 / A7-03.** "13 Bcf is probably worse than consensus" cannot be asserted. Without a cited benchmark, the paper
   should scope its claims to public-data baselines and say nothing either way.

**Missed by every agent.**
1. **The frozen prospective procedure fails in real time under D+2 posting.** `info.py:76-77` raises an error. The holdout
   therefore scores the non-deployable lag-1 protocol (§2.2). This is time-critical, because the first holdout target
   (week ending 2026-11-27) is released **Thu 2026-12-03 10:30 ET**. Any holdout amendment (lag-2 rows, post-test
   comparators, a decision rule, CPC logging) must be committed before then to keep that week clean.
2. **The audit itself created a menu of post-test analyses.** The test period has now been re-analysed with:
   - `ols_nl` + AR(1) (four agents and me);
   - an intercept-only TVP;
   - a true-MLE refit;
   - seasonal coverage;
   - Mondrian conformal (validation);
   - an EIA-style `avg5`;
   - an implied-flow adjustment;
   - lag-3 (validation);
   - a degradation curve.

   Reporting only the flattering subset would be a new forking path. The paper must report a **fixed, complete list** of
   post-test diagnostics, chosen now and not by outcome, and the AI-use disclosure must state that these were produced by an AI
   audit after the test was opened.
3. **Contract §5.5 was formally satisfied, but the project declined the claim.** On validation `tvp_nl` beats `ols_nl`,
   p = 0.0009; on test, p = 0.0015. By the contract text that "permits" the drift wording. The project withdrew it as a badly
   specified test. That is conservative and correct, but it is a deviation from the contract and should be stated as one in
   the paper (S-28).
4. **The infra_atlas file uses Population-weighted HDD, not UtilityGas.** It is the same CPC directory and the same update
   cycle, so this is a caveat on Agent 2's evidence, not a reversal.
5. **The h = 1 interval story and S-01 interact.** The selected h = 1 Gaussian interval (validation coverage 0.742) and all
   h = 1 coverage numbers use lag-1 errors. If lag 2 is the realistic condition, h = 1 interval coverage should also be
   reported on `test_forecasts_lag2.csv`. Agent 2 mentions this only in passing.

**Proposed fixes that would introduce new problems (do not do them).**
1. Do not swap in the better 2026 optimum, or any optimizer change, as the reported test result or for the issued prospective
   rows. That is a post-test change. A *labelled additional* prospective row is acceptable.
2. Do not add `ols_nl_ar1`, the intercept-only TVP or Mondrian conformal to the candidate set and re-run the validation
   selection as if it were the frozen design. Do not report "selected `ols_nl_ar1`". At most: "under the frozen rule, a
   post-hoc `ols_nl_ar1` would have been selected at h = 1 only".
3. Do not re-choose the DM lag, the Holm family (one-sided) or the bootstrap block length after the fact to flip the
   validation verdict. Agent 4 rightly says the same.
4. Do not make lag 2 the confirmatory test retroactively. Report both lags (§2.7).
5. Do not delete `results/test_forecasts.csv` to regenerate phase 2. Agent 8 warns that this would re-open the test. Use an
   analysis-only path that reads the saved forecasts, and verify that its output CSVs are byte-identical.
6. Do not add a GBM or GRU now (A7-09) except as a prospective-only, labelled entry. Do not add a holiday dummy except
   prospectively (Q5).
7. Do not cite the unverified items: the consensus magnitude, the HughFOD repository as evidence, or Liu & Singh (1992).

---

## 4. Consolidated findings (de-duplicated, ordered by severity)

"Rerun?" says whether new computation is needed and whether it would touch the sealed test. "Saved" means recomputation from
saved CSVs or raw data only, with no new test forecasts from the frozen pipeline.

| ID | Sev | Domain | Finding | Evidence (sources + my check) | Why it matters | Conf. | Recommended correction | Rerun? |
|---|---|---|---|---|---|---|---|---|
| S-01 | HIGH | Feature availability / deployability | The primary h = 1 information set assumes CPC posts day D by 10:30 ET on D+1. The local evidence says D+2. Every h = 1 headline is therefore the non-deployable lag-1 number. The deployable figure is the pre-registered lag-2 sensitivity: test `tvp_nl` 16.02 vs `ols_ar1` 18.75 (validation 15.74 vs 17.14). The frozen holdout cannot be issued on release morning (`info.py:76-77` raises). | A2-01, A6-01, Q10, A7-03. My check (a): 3 snapshots, Mon/Tue/Thu, all D+2. Lag-2 DM p 0.00014; bootstrap [−4.16, −1.32] (f). | Overstates the deployable accuracy by 2.8 Bcf (21 %) on test. "6 of 7 days observed" becomes 5 of 7 (4 on a Wednesday). The deployment verdict was conditional on exactly this assumption. | Med-high | Report lag 1 and lag 2 side by side in every h = 1 headline, with labels (§2.7). Reword `info.py:4-5`, guide :155/:521 and PLAN:22-25 as "assumed; local evidence indicates D+2". Recompute h = 1 interval coverage on the lag-2 rows. Holdout amendment before 2026-12-03 10:30 ET: issue lag-2 rows next to the frozen lag-1 rows, and log fetch time, the last CPC day and `Last-Modified` in the manifest. Keep logging CPC posting for 4+ weeks. | No test rerun (saved lag-2 rows). Prospective procedure change only. |
| S-02 | HIGH | Baselines / attribution / question validity | No pre-registered candidate combines a nonlinear weather response with error correction, and none isolates intercept drift. Post-test, an `ols_nl` + AR(1) reproduces 72 % of `tvp_nl`'s 3.15 Bcf test gain over `ols_ar1` (14.13 vs 13.26, p = 0.087). An intercept-only TVP matches `tvp_nl` (validation 14.47 vs 14.09, p = 0.50; test 13.47, p = 0.68, per Agent 7). Drifting weather coefficients are not identified. | A4-01, A7-01, Q3, A8-06, final audit. My check (b) reproduces val 14.32 / test 14.13 / p 0.087. **Correction to A4-01:** the frozen rule would change only the h = 1 selection (h = 2 → `ols_ar1`, h = 4 → `arima_fourier`). | The headline "19 % below the strongest simple model" depends on the candidate set. The "state-space approach" framing does not survive the ablation. | High | Keep the confirmatory claim exactly as frozen. Name the comparator in every headline ("vs `ols_ar1`, a linear regression with one-week error correction"). Add a labelled post-test ablation table (`ols_nl` + AR(1); intercept-only TVP; validation and test). Phrase it as "most of the gain is reproduced by standard components; the TVP's residual 0.86 Bcf is not significant". Drop the "state-space approach" title idea. Add both comparators to the holdout by amendment before scoring. | Saved/raw only (done). Prospective addition by amendment. |
| S-03 | HIGH | Interval claims | Calibration is marginal only. Test 80 % split conformal at h ≥ 2: injection 0.96–0.99, withdrawal 0.44–0.56. Misses cluster (Christoffersen p < 0.001, A4). Gaussian h ≥ 2 under-coverage is mostly omitted weather-input variance (oracle 0.78 vs climatology 0.58). The selected h = 1 Gaussian interval under-covers on validation (0.742, binomial p = 0.048). PLAN.md:303 says the opposite of the data. The ledger says "Supported"; SCOPE_REVIEW says "MET". | A4-02, A4-07, A7-02, A5-02, A3-M3. My check (d) (§2.4). | Winter, when storage surprises matter, is where intervals fail. "Calibrated uncertainty is achievable" is checked first by any reviewer. | High | Add a coverage-by-season table: validation and test; Gaussian (o+n and oracle) and split conformal. Reword to "split conformal restores *marginal* coverage; it over-covers injection weeks and under-covers withdrawal weeks". Describe the Gaussian intervals as "conditional on target-week weather". Fix PLAN:303. Describe Mondrian or weather-variance-scaled intervals as validation-only, post-hoc; any test or holdout use is labelled post-test. | Saved only. Mondrian on test = post-test exploratory. |
| S-04 | HIGH | Compliance (req 1–5, 8) | No manuscript, NeurIPS template, `.bib`, video or link exists. The material is about 4× the 6-page budget (guide 34 pp / 12.4 k words). | A8-01, A8-02, A8-09, A8-17, A6-05. Not re-searched by me; the BRIEF states the same. | Submission blocker. | High | Write the paper to Agent 8's nine-section outline and page budget. Use Agent 6's verified reference list (only entries whose content was checked). Record the video and link it on page 1. | No |
| S-05 | HIGH | Reproducibility (req 11) | There is no code remote. The final audit, the guide, this multi-agent audit and the PLAN/SCOPE corrections are uncommitted. No command regenerates the test tables from saved forecasts (`run_test.py` `--open` refuses). Raw data are gitignored and latest-vintage, so a refetch differs, and `fetch.py` claims "exactly" and omits `RNGWHHDw.xls`. Every post-hoc number (14.32/14.13, 62 %, ~80 weeks, seasonal coverage, 13.56, lag-2 bootstrap) lives only in scratch directories that may be wiped. | A8-03…A8-07, A3-M4, A2-09. Confirmed: `git status` shows ` M docs/PLAN.md`, `?? docs/audit/audit_7.7_final.md`, `?? docs/guide/`, `?? docs/audit/multi/`. | An outside reader can reproduce neither the results nor the rebuttal numbers. Scratch evidence cannot be cited. | High | (i) Commit (student's decision) and push to a remote the student controls; cite the commit. (ii) Add an analysis-only phase-2 command and verify byte-identical output CSVs. (iii) Archive the 67 raw files, or their hashes plus fetch dates, with the release; fix the `fetch.py` docstring. (iv) Create `posthoc/` with committed scripts and outputs for every post-test diagnostic in S-11's fixed list. (v) Complete the README steps (`run_test.py`, `run_diagnostics.py`, `build_guide.py`) and lock the environment (`pip freeze`, Python 3.12.2). | Saved only. Phase-2 regeneration must diff to zero. |
| S-06 | HIGH | Compliance (req 10, 12) | The AI-use disclosure is an unfinished draft (`PLAN.md:357-371`): no verification record and no corrections list. It omits that the contract, plan, scope review, guide and every audit (the two Card 7.7 audits and this 8-agent audit) are AI-generated by the same model family, and that the audits ran post-test analyses. PLAN §7 describes a card pipeline that never produced outputs. No human review feedback is on disk. | A8-14, A8-15, A8-16. 10/10 commits co-authored by Claude (A8). | Two required sections cannot be written from what exists. | High | The student runs and records the guide §16 personal checks. Write the four-part disclosure: tools; tasks; what was verified and how; important corrections (preliminary-audit failures, final-audit errors, this synthesis's corrections to agents, e.g. A4-01's selection claim). The student supplies any human feedback, or states that none was received. Never present AI audits as course review. | No |
| S-07 | MEDIUM | Research question / task framing | Four inconsistent research questions (PLAN §1 still says "linear", "static regression" and "baseline drift"). h = 1 is described as "the storage estimate the market trades on", but it is issued at the *previous* release. The oracle h = 1 row equals a deployable day-before-release nowcast at a later origin. Days observed are 5, 6 or 7 at h = 1 (one h = 2 case has 3); h ≥ 2 is climatology only. | Q1, Q2, Q4, Q13, A7-03, A2-07, A5-11. Logic re-checked against `info.py` and `backtest.py` (§2.7). | Reviewers can read the question as trivially true or as unanswerable. The headline misdescribes what h = 1 measures. | High | Adopt one question (Agent 1 §5 wording, with "beyond a static regression with one-week error correction"). Say the drift mechanism is not identifiable with the frozen candidates. State each horizon's day window. Present the h = 1 oracle as a labelled descriptive "pre-release nowcast" row (11.64 test / 13.49 val), never ranked. Qualify every h ≥ 2 statement with "without a weather forecast". | No |
| S-08 | MEDIUM | Estimation / disclosure | The 2026 `tvp_nl` refit (used for the 134 `tvp_nl` test rows with 2026 targets, h = 1, 2 and 4 combined, and for the prospective issue) is a local optimum: nll 3408.13 vs 3403.75; q_HDD 0.65 vs 36.2. Multi-start dependence is routine: start spreads up to 47 nll units at the 12 refits. No θ, nll or convergence status is logged. | A3-H1 (downgraded), A3-M2. My check (c): bimodal profile; sensitivity h = 1 13.56. | The saved results are valid frozen-protocol output (§2.3). "MLE" is mis-stated for 2026, and the frozen local fit flatters the headline by 0.30 Bcf. | High | Disclose next to Table 4: "the 2026 refit reached a local optimum; at the better optimum h = 1 MAE is 13.56, DM p 0.0007; conclusions unchanged". Do not replace the numbers. Log θ, nll and per-start nll per refit (tooling only). Any optimizer change applies to new, labelled prospective rows only. | Saved/raw sensitivity (done). No test rerun. |
| S-09 | MEDIUM | Target definition / data vintage | The target is the latest-vintage level difference, i.e. EIA's net change *including* reclassifications. 2021-06-11 (Pacific −40, `d_l48` +16 vs ~67 implied flow) is listed as a model failure among the "eight largest misses". Revisions after an origin flow into the inputs of the dynamic models (persistence, AR(1), TVP, ARIMA). First-print magnitude is unquantified. | A6-02, A2-02, Q9. My check (e). | Mislabels a data artifact. An unmeasured look-ahead path favours the dynamic models. | High (2021-06-11); unknown (revisions) | In the Data section, define the target as "EIA net change (latest vintage), including reclassifications". Annotate 2021-06-11 in the misses table. List the first-print gap as a limitation. Optionally build a first-print or implied-flow sensitivity from EIA's revisions file (needs network) on validation, plus a labelled post-test test sensitivity. | Optional (saved + new data). |
| S-10 | MEDIUM | Inference / power / holdout design | Validation "not supported" (Holm 0.080) is a power failure (power ≈ 0.49; MDE 2.07 Bcf), not a negative. The h = 1 gain is period-heterogeneous: validation −1.44 (significant only in injection), test −3.15 (uniform); pooled −2.15. The holdout needs 87–417 weeks for 80 % power, and the contract's "agrees" is undefined. | A4-03, A4-04, A4-14, A7-05, A7-13, A5-14. Not recomputed by me; internally consistent with A5's SD 10.11/10.69. | Readers will read "not supported" as "no effect", and expect a holdout resolution that cannot come. | High | Call validation "inconclusive (power ≈ 0.5)". Add the per-year/per-season table and the pooled effect. Before 2026-12-03 10:30 ET, commit a holdout amendment that defines "agrees" (e.g. same sign plus a stated n, or an anytime-valid test) and calls the holdout descriptive monitoring. State the power formula and assumptions. | No (amendment, before holdout data). |
| S-11 | MEDIUM | Selection integrity / forking paths | `tvp_nl`, `ols_nl`, `ols_ar1` and aligned `avg5` were specified after validation exposure (disclosed). "Pre-registration" rests on local-clock commits only. The output volume (> 500 test statistics) invites forking-path suspicion. **New:** this audit added many post-test analyses (§3, missed item 2). | A2-04, A7-08, contract §8, plus my own listing. | Without one named confirmatory test and a fixed post-test list, selective reporting is possible and hard to rule out. | High | Name exactly one confirmatory test (h = 1, selected vs best non-novel, lag 1, with lag-2 sensitivity). Label everything else descriptive or post-test. Publish a fixed, complete post-test diagnostic list (S-05 iv) regardless of outcome. Write "pre-specified in a version-controlled contract (local timestamps)", not "pre-registered". Push for an outside timestamp. | No |
| S-12 | MEDIUM | Numbers in prose | Hand-typed ranges and summary statements are wrong in places: "2–6 Bcf" (2.2–7.3); "every model 27→32"; "ranking unchanged" at lag 2 (false on test); MZ slope 0.97–1.03 (0.94); ACF "about 0.17 … expected by chance" (4–5 exceedances, negative lag-12); "ACI equal to split conformal" (usually slightly worse); "3.5 Bcf" (validation only; 2.9 on test); "52–65 %" (validation); assorted rounding. `build_guide.py:6` claims "no number is typed by hand". | A5-01, -04 to -07, -09, -10, -16. Spot-checked by me (f). | The class of numbers the build never checks is where the errors are. | High | Apply Agent 5's corrections list (items 1–19). Either tokenise the ranges or reword the build claim. In the paper, take every number from a committed CSV or `posthoc/` output. | No |
| S-13 | MEDIUM | Selective reporting | The stress tables omit that static `ols_nl` beats `tvp_nl` in both test cold spells at h = 1 (24.7 vs 26.9; 31.1 vs 37.8). "Others do worse" at h ≥ 2 is false. Contract §7 subgroups (validation Uri/Freeport, season, extreme weeks) are computed but not tabulated. | A5-03, A5-15, final audit :116-119. | It credits `tvp_nl` with cold-snap skill that comes from the nonlinear response, the same point as S-02. | High | Report the full 9-model stress table (appendix) and the sentence in the main text. Add the subgroup appendix and the gain-concentration sentence (77 % val / 55 % test from the top 10 weeks). | No |
| S-14 | MEDIUM | Interpretation / causal language | Claims beyond the evidence: | Q4, Q5, Q6, Q12, A7-07, A7-10, A6-13, A5-08. Training-residual pattern per Agent 1, not re-checked. | Mechanistic language on correlational or scenario evidence. | High | Use Agent 1 §4 and Agent 7 §5 rewordings. Call the oracle a "realized-weather reference scenario (model-specific)". Report the variance decomposition (0.785 → 0.967, about 85 % of non-seasonal variance at h = 1). | No |
|  |  |  | - Christmas weeks as "a systematic holiday drop in demand": visible in training 9 of 10 years, and 2022-12-30 is confounded by Elliott; |  |  |  |  |  |
|  |  |  | - "a weather forecast is the largest missing input": other inputs were never tested; |  |  |  |  |  |
|  |  |  | - the perfect-weather "bound" or "floor": model-specific; `tvp_nl` oracle 11.64 breaks the claimed 16–19 floor; |  |  |  |  |  |
|  |  |  | - "where the remaining error lives: supply, LNG, power burn"; |  |  |  |  |  |
|  |  |  | - "suggestive of real drift"; |  |  |  |  |  |
|  |  |  | - "weather explains most of the variance": the calendar cycle alone gives 0.785; |  |  |  |  |  |
|  |  |  | - h ≥ 2 negatives stated without "no weather forecast". |  |  |  |  |  |
| S-15 | MEDIUM | Unsupported claim / practical value | "Analyst consensus misses are roughly single-digit Bcf … because analysts use pipeline flows" has no source. Agent 7's "5–8 Bcf" is equally unsourced. "Deploying `tvp_nl` is justified" has no decision evaluation behind it. The 58 % skill is against a reference that ignores current weather. | A6-03, A4-06, A7-04, A7-11. Agent 6's online search found no magnitude. | It would put a fabricated comparison point in the paper. | High | Delete the magnitude and the causal "because". Say the consensus was not collected. Cite Gay et al. (2009) and Ederington et al. (2019) only for what their abstracts say. Replace "deployment justified" with "meets the contract's deployment condition". Lead with the information ladder, not the 58 %. | No |
| S-16 | MEDIUM | Novelty / related work | "Novel" labels cover textbook methods: random-walk-coefficient regression, degree-day nonlinearity, split conformal, ACI. Weather-based storage models exist (EIA STEO; Chen, Hartley & Lan 2023). No related-work section exists. | A6-04, A6-05, A7-06. | An easy rejection reason. | High | Use "proposed candidates" (explain the contract label once). Claim only the evaluation design as the contribution (Agent 6 / Agent 7 contribution statements). Do not cite the unreviewed GitHub repository as evidence. | No |
| S-17 | MEDIUM | Source-text accuracy | PLAN.md is stale and contradictory: | Q7, A5-12, A8-12, A7-12, A3-L9. | The paper will be drafted from it. | High | Write Methods and Evaluation from contract §4–§5 and guide §5/§7. Move PLAN §5/§5b to a dated "history" appendix with a banner. Fix the listed lines. Describe only the audits that actually ran. | No |
|  |  |  | - `ols_nl` "CDD × summer" (the code uses CDD²); |  |  |  |  |  |
|  |  |  | - snaive "52 weeks earlier"; |  |  |  |  |  |
|  |  |  | - CPC from 2009 (actually 2007); |  |  |  |  |  |
|  |  |  | - PRELIMINARY/PLANNED labels on done work; |  |  |  |  |  |
|  |  |  | - line 207 "no model beats ARIMA at h ≥ 2" (false on validation h = 2); |  |  |  |  |  |
|  |  |  | - the bootstrap "not yet run"; |  |  |  |  |  |
|  |  |  | - pre-audit numbers left unbannered; |  |  |  |  |  |
|  |  |  | - PLAN §7 describes a pipeline that was not run. |  |  |  |  |  |
| S-18 | MEDIUM | Figures and tables (req 7–8) | No figure is legible at a 5.5 in width (3–6 pt text). Titles are baked in. fig1 still says "test (sealed)". fig3 has the debug text "converged = True" and q without units. fig6 has unlabelled axes and pools validation and test. fig2 ranks an oracle bar not in Table 11. The validation bootstrap forest (excludes 0) sits beside "not supported" without a caveat. `g_val_vs_test` axes are unshared. | A8-10, A8-11, A8-20, A5-13. | Requirement 8; apparent contradiction in the central claim. | High | Re-render at 5.5 / 2.7 in with ≥ 8 pt fonts; captions in LaTeX. Main-text figures: information timeline, information ladder, coverage (val + test, with a season split). Caption the forest plot "unadjusted sensitivity, not the §5.3 gate". | Figures only. |
| S-19 | LOW | DM / multiplicity specification | DM uses the HLN factor with a Bartlett kernel at lag max(h−1, 1) (a hybrid). The lag is short when d_t is persistent: §5.5 test p 0.0015 → 0.008–0.017; h = 4 0.035 → 0.09. The Holm family is per-horizon and two-sided: one-sided gives 0.060, and a wrong-direction rejection lowers the multiplier. Giacomini–White/nested caveats apply. The headline p ≤ 0.0004 at every lag. | A3-L6, A4-05, A4-10, A4-13, A6-06. | Reported p-values for persistent comparisons are too small; family definition unstated. | High | Describe the test exactly. Add a data-driven-bandwidth sensitivity column; keep the pre-registered lag primary. State the family explicitly. One sentence on GW. | No |
| S-20 | LOW | TVP likelihood | The burn-in of k + 1 steps does not remove the diffuse prior's influence, because the first 8–11 design rows are rank-deficient (January starts). Impact ≤ 0.5 Bcf per forecast, ≤ 0.03 Bcf MAE. | A3-M1 (downgraded). | Paper-to-code wording. | High | Write "approximate-diffuse likelihood"; cite the burn = 52 sensitivity. | No |
| S-21 | LOW | ACI | γ is grid-bound: 0.005 in 25 of 30 in-contract cells (29 of 36 overall). Delayed h-step feedback and the finite cap fall outside Gibbs–Candès theory. "Equal to split conformal" is inaccurate: ACI is usually slightly worse (24 of 30 val cells, 25 of 30 test). | A4-08, A6-07, A5-10, A3-L3. | The negative result is grid-conditional and mis-described. | High | "On this grid, ACI was no better and usually slightly worse"; describe it as an extension without the guarantee. | No |
| S-22 | LOW | Benchmark fidelity | `avg5` is a calendar-aligned approximation to EIA's day-interpolated five-year average. The EIA-style MAE is 0.4–0.6 Bcf lower (skill 57.2 % vs 57.7 %). | A6-10 (not re-checked). | "Industry benchmark" wording. | Med-high | "A calendar-aligned approximation to EIA's five-year average"; report the difference. | No |
| S-23 | LOW | Calendar and timing facts | Pre-2025 release dates come from a rule (bound ≤ 0.09 Bcf MAE). The holiday subgroup on test has n = 4, because shifted 2025–26 weeks are labelled "official". Friday shifted releases are at 10:30, not 12:00. Stocks are as of 9:00 a.m. *Central*. Ad-hoc closures (e.g. 2020-12-24) are unverified. | A2-03, A3-L2, A3-L10, A6-09. | Minor protocol precision. | High (bound) | Wording fixes; optionally add a `shifted` subgroup (descriptive); verify historical dates when online. | No |
| S-24 | LOW | Contract deliverables | The contract metric "skill vs `ols` + `normal`" is never computed. On test, `avg5` beats that reference (+0.06). Contract §4 vs Amendment 1 on γ per level is inconsistent (the code follows the amendment). | A4-09, A3-L5, A3-L4. | A missing deliverable; text inconsistency. | High | Add the column from the saved scores; state that the amendment governs. | No |
| S-25 | LOW | Protocol details and guards | Backtests depend on their start date (4 December-refit cases per period). Warm-up calibration cases overlap the training-period design choices. No NaN guard on `l48`: `realized_weekly` turns missing days into 0 silently. | A2-05, A4-11, A2-06, A3-L1. | Negligible now; a risk for the holdout if CPC lags > 6 days. | High | Disclose; add asserts (tooling, no forecast change). | No |
| S-26 | LOW | h ≥ 2 inference wording | "No model beats avg5" rests on non-rejection: CIs reach +4.4 Bcf, so this is not equivalence. The validation "ARIMA beats avg5" touches 0 at block length L = 13. On test, `avg5` has the lowest RMSE at h = 4. | A4-12, A4-16, A4 §2. | Absence of evidence stated as parity. | High | "Not distinguishable from"; optional TOST with a pre-stated margin. | No |
| S-27 | LOW | Weather vintage | Whether CPC's preliminary values are revised was raised as unverified. **My check finds 0 revisions across vintages from weeks to months apart, all regions** (a′). Only revisions within the first day of posting remain unobserved. | Q10, A2-08; my check (a′). | The concern is largely resolved. | Med-high | One sentence: "values on file were identical across vintages (Sep, Nov, Dec 2026)". Keep archiving files at issue time. | No |
| S-28 | LOW | Contract adherence (conservative deviation) | The §5.5 condition for the drift claim was met (validation p 0.0009; test 0.0015), but the project withdrew the claim as badly specified. This is correct, but it is a deviation that should be stated as such. | Contract :103; A5 C26/C54; Q3. | Transparency of contract use. | High | One sentence in Evaluation design or Limitations. | No |

**Counts: CRITICAL 0 · HIGH 6 · MEDIUM 12 · LOW 10 (28).** No finding invalidates the pre-registered confirmatory result. The
HIGH items concern its deployable magnitude (S-01), its attribution (S-02), the interval claims (S-03), and the missing
deliverables (S-04–S-06).

---

## 5. Prioritized correction plan

### Group 1: must fix before submission (text, packaging, compliance; no experiment)
| # | What changes | Why | Where | How | Verify | Downstream |
|---|---|---|---|---|---|---|
| 1.1 | **Holdout amendment (time-critical: before Thu 2026-12-03 10:30 ET).** Issue lag-2 rows beside the frozen lag-1 rows. Add `ols_nl_ar1` and intercept-only TVP as labelled post-test comparators. Define "agrees" and n (or an anytime-valid test). Log CPC fetch time, last day and `Last-Modified`. | S-01, S-02, S-10; contract §6 makes the holdout the only place post-test changes can be judged. | `docs/contract/EVALUATION_CONTRACT.md` (Amendment 2), `natgas/prospective.py` (new rows only; frozen rows unchanged) | Commit the amendment text and code before the release. Write the new rows to separate columns or files. | Commit time < release time. Frozen rows of `issued_2026-11-25.csv` unchanged (hash). | Future `scored.csv`; paper Limitations. |
| 1.2 | Report lag 1 and lag 2 together in every h = 1 headline. Reword the availability assumption. | S-01 | PLAN §1/§5e; guide :116, :155, :499, :521; `info.py:4-5` docstring | Use `results/*_scores_lag2.csv`. The lag-2 DM/bootstrap goes into `posthoc/` (see 2.1). | Numbers equal 16.02 / 18.75 / p 0.00014 / [−4.16, −1.32]. | Abstract, Results table, ledger. |
| 1.3 | Name the comparator; add the labelled post-test ablation; drop the "state-space approach" framing; fix the A4-01 consequence ("only h = 1 selection would change"). | S-02 | Paper Results and Intro; guide ledger; PLAN §5e.2 | Text, plus the table from `posthoc/` | Values 14.32/14.13/0.087; 14.47/13.47. | Title, contribution statement. |
| 1.4 | Interval claims: seasonal coverage table; "marginal" wording; Gaussian "conditional on known weather"; fix PLAN:303; selected h = 1 interval reported with its validation calibration test. | S-03 | Guide §11, ledger row, PLAN §5d/§5f, SCOPE_REVIEW "MET" | From `posthoc/coverage_by_season.csv` | Matches §1 (d). | Figure 3 in the paper. |
| 1.5 | One research question; h = 1 timing; day windows; pre-release nowcast row; "without a weather forecast" qualifiers. | S-07, S-14 | Paper §1–§2; PLAN §1 | Agent 1 §5 wording | Consistent across abstract, intro, ledger. | All claims. |
| 1.6 | Remove or soften the unsupported, causal and overreaching claims (consensus, Christmas, floor/bound, LNG attribution, "suggestive of drift", "novel"). | S-14, S-15, S-16 | PLAN:41, :83, :150, :206, :267, :299; guide :118, :126, :263, :487, :503, :506, :526 | Rewordings from Agents 1, 6 and 7 | grep for "novel", "floor", "single-digit", "systematic", "suggestive". | Ledger rows. |
| 1.7 | Fix the prose numbers and the "no number typed by hand" claim; full stress table; subgroup appendix; 2026 local-optimum disclosure; 2021-06-11 annotation; target definition. | S-12, S-13, S-08, S-09 | guide_template.html :117–119, :429, :441, :453, :456, :497–505, :535; audit_section.html; PLAN §5d–§5f; `build_guide.py:6` | Agent 5 corrections list; tokens or reworded claim | Rebuild the guide; diff the numbers against the CSVs. | Guide PDF, paper. |
| 1.8 | Write the paper to the nine-section outline and 6-page budget; verified references; video link on page 1. | S-04 | New `paper/` | Agent 8 §4–§5; Agent 6 §6 | Compiled main text ≤ 6 pp; links clicked while logged out. | — |
| 1.9 | Reproducibility package: commit, remote, cite the commit; phase-2 analysis-only command; raw-data archive and manifest; README steps; lock file. | S-05 | repo root, `run_test.py`, README, `fetch.py` | See S-05 | Phase-2 outputs byte-identical to `results/test_*.csv`. | Paper reproducibility statement. |
| 1.10 | AI-use disclosure and review-feedback section; personal verification checks recorded. | S-06 | Paper §7; PLAN §7 | Four-part disclosure; student-supplied feedback | Each listed check has a recorded result. | — |
| 1.11 | Re-render the figures; caption the forest plot; fix stale labels. | S-18 | `make_figures.py`, `run_diagnostics.py`, `docs/guide/charts.py` | Re-render at 5.5 in | Visual check at 100 % zoom in the compiled PDF. | Paper figures. |
| 1.12 | Clean PLAN.md (history appendix, method definitions). | S-17 | `docs/PLAN.md` | Edit | grep "CDD × summer", "PRELIMINARY", "not yet run". | Paper Methods. |

### Group 2: experiments that must be (re)run, without contaminating the test
| # | Experiment | Why | How, without touching the sealed test | Verify | Downstream |
|---|---|---|---|---|---|
| 2.1 | **Commit a `posthoc/` folder with a fixed, complete list of post-test diagnostics.** The list: `ols_nl` + AR(1) (val via `run`; test from saved inputs); intercept-only TVP (val + test); 2026 better-optimum sensitivity; coverage by season (val + test; Gaussian o+n/oracle; split); lag-2 DM/bootstrap and lag-2 h = 1 coverage; every weather model vs `avg5` bootstrap at h = 1; implied-flow 2021-06-11 sensitivity; EIA-style `avg5`; DM bandwidth and block-length sensitivity; per-year/season table; skill vs `ols` + `normal`. | S-02, S-03, S-05, S-08, S-11, S-24, S-26. Scratch evidence must become citable, and the full list prevents selective reporting. | Scripts read only `results/*.csv` and `data/raw`. No `run(..., unseal=True)`, no `--open`. Test analyses use saved `hdd_in`/`cdd_in` and own model code, as Agents 1/3/7 and I did. Every output file header says "POST-TEST, exploratory, not a contract result". | Each script reproduces its control first: saved `ols_ar1` max\|Δ\| < 1e-10; saved `tvp_nl` 2026 rows to 0.0; `test_intervals.csv` cells. Outputs match the numbers in this report. | Paper ablation table, coverage table, Limitations. |
| 2.2 | **Phase-2 regeneration from saved test forecasts.** | S-05 | Add `run_test.py --analyse-saved` that calls `analyse("test", …)` on `results/test_forecasts.csv`, writes to a temporary directory, and never calls `run`. | `cmp` against `results/test_{scores,confirmation,bootstrap,subgroups,intervals}.csv` → identical. | README. |
| 2.3 | **Prospective issuance under Amendment 2.** Frozen lag-1 rows (unchanged), plus lag-2 rows, plus labelled comparators, plus optimizer logging. Issue on release day before 10:30 ET where the data allow. | S-01, S-02, S-08, S-10 | Prospective only. The frozen rows' code path is untouched. New rows go in separate files. | Manifest includes fetch time, last CPC day and `Last-Modified`. Commit precedes each target's release. | Holdout reporting ("N weeks scored; descriptive"). |
| 2.4 | **Optional, validation-only:** Mondrian or weather-variance-scaled intervals. | S-03 | Validation plus warm-up only (Agent 4 a9 already does this). Label "post-hoc method comparison". Test application at most exploratory, holdout for evidence. | Reproduce Agent 4's validation table. | Future work paragraph. |
| 2.5 | **Optional, needs network:** first-print vintage sensitivity from EIA's revisions file. | S-09 | Validation rerun with first-print targets and as-of-R inputs. Test as a labelled post-test sensitivity from saved forecasts (targets swapped) only. | List of reclassification weeks 2010–2026. | Limitations. |

### Group 3: should fix
- S-19: describe DM exactly, add a bandwidth-sensitivity column, state the Holm family, one GW sentence.
- S-20: write "approximate-diffuse likelihood".
- S-21: ACI wording.
- S-22: `avg5` wording plus the 0.4–0.6 Bcf difference.
- S-23: timing facts and the `shifted` subgroup.
- S-24: the skill column and "the amendment governs".
- S-25: asserts and disclosure.
- S-26: "not distinguishable".
- S-27: one-line vintage statement.
- S-28: the §5.5 deviation sentence.

All are text or tooling changes with no forecast change. Verify by grep and rebuild. They feed the Methods, Evaluation and
Limitations sections.

### Group 4: optional
- TOST at h ≥ 2 with a stated margin.
- A model confidence set per horizon.
- A hand-collected, cited consensus sample, labelled qualitative.
- The realized-weather degradation curve (Agent 7 A7-10) as a descriptive appendix.
- GBM or holiday-dummy entries, **prospective only, via amendment**.
- A regional extension (out of scope for 6 pages).

---

## 6. A corrected, defensible set of headline claims

Periods: train 2010-01-08..2019-12-27; validation 2020-01-03..2023-12-29 (209 targets per horizon); test 2024-01-05..2026-11-20
(151 targets per horizon, opened once). Horizons count EIA report weeks; an h = 1 forecast is issued at the previous report's
release. "Lag 1" means weather through the day before release (pre-registered primary; assumes next-morning posting, which local
evidence contradicts). "Lag 2" means one day later (pre-registered sensitivity; realistic).

1. **How much is forecastable one week ahead.**
   - On test, public degree days observed before the release cut h = 1 MAE from 31.37 Bcf (calendar-aligned approximation to
     EIA's five-year average) to:
     - 13.26 Bcf with `tvp_nl` at lag 1;
     - **16.02 Bcf** at lag 2;
     - 19.31 with a static linear regression (lag 1).
   - The seasonal calendar alone explains 0.785 of test variance. `tvp_nl` at lag 1 reaches 0.967, about 85 % of the
     non-seasonal variance.
2. **The single confirmatory comparison.**
   - The validation-selected `tvp_nl` beat the best pre-specified baseline, `ols_ar1` (a linear weather regression with
     one-week error correction), on test:
     - lag 1: 13.26 vs 16.41, Δ −3.15 Bcf, DM p = 0.00022 (Holm 0.00066), 8-week block bootstrap [−4.88, −1.30];
     - lag 2: 16.02 vs 18.75, p = 0.00014, [−4.16, −1.32].
   - The gain is negative in every test year (−2.7 to −3.5).
   - On validation the same comparison was inconclusive: 14.09 vs 15.52, Holm p = 0.080, power ≈ 0.5. Under the contract the
     claim is therefore "selected and test-significant, not 'supported'".
   - Disclosure: the 2026 refit reached a local optimum. At the better optimum the test h = 1 MAE is 13.56, p = 0.0007.
3. **What drives the gain (post-test, exploratory, not a contract result).**
   - A static nonlinear regression with one-week error correction reaches 14.13 on test and 14.32 on validation. It recovers
     about 72 % of the gain. `tvp_nl`'s remaining 0.86 Bcf advantage is not significant (p = 0.087).
   - Letting only the intercept drift matches `tvp_nl` (validation 14.47 vs 14.09, p = 0.50).
   - Drift in the weather coefficients is not shown to improve forecasts.
4. **Two and four weeks ahead, without a weather forecast**, no model is distinguishable from the five-year average on test.
   The selected `arima_fourier` is 32.62 / 32.83 vs 31.37: Δ +1.25 [−1.34, 4.35] and +1.46 [−0.98, 4.44]. This holds in
   2024–2026. On validation, `arima_fourier` was lower (27.07 vs 29.48, a fragile interval).
5. **Realized-weather reference scenario (not deployable, model-specific).** With the target week's weather known, `tvp_nl`
   test MAE would be 12.97 (h = 2) and 13.91 (h = 4). The value of a real weather forecast was not measured. The h = 1 version
   (11.64 test, 13.49 validation) equals a day-before-release nowcast at a later origin. It is reported descriptively.
6. **Intervals.**
   - Model-based Gaussian 80 % intervals under-cover at h ≥ 2 (test 0.52–0.61), mainly because they ignore uncertainty in
     the unobserved weather. With known weather they cover 0.78.
   - Split conformal restores *marginal* 80 % coverage (test 0.76–0.84). By season it covers 0.96–0.99 in injection weeks and
     0.44–0.56 in withdrawal weeks at h ≥ 2.
   - ACI was no better than split conformal on this γ grid.
7. **Scope.** Lower-48 aggregate, CONUS degree days, one test window of about three winters. The target is EIA's net change
   (latest vintage, reclassifications included). There was no comparison with the analyst consensus. The prospective holdout
   is running with N scored weeks (descriptive only).

Contribution statement: Agent 7 §5 wording, with "explained by" replaced by "largely reproduced by" and the lag-2 figure added.

---

## 7. Submission readiness

**(i) Experimental work: substantially complete and sound for the pre-registered question. Ready after packaging; no rerun of
the sealed test is needed or allowed.**
- **What holds.** The mechanics are origin-safe (Agent 2's perturbation tests). The validation and test numbers reproduce
  exactly (Agents 3, 4 and 5, and my checks). The single confirmatory comparison is robust to DM lag, block length, year and
  data-availability lag.
- **Outstanding before the work can be cited:**
  - (a) commit the post-test diagnostics as a fixed list (2.1) and the phase-2 regeneration (2.2);
  - (b) the holdout amendment before 2026-12-03 10:30 ET (1.1/2.3).
- **Will not be resolved before submission:**
  - mechanism attribution (S-02; holdout power is far too low);
  - first-print vintage (S-09; needs network);
  - CPC posting-time confirmation beyond three snapshots (S-01; needs 4+ weeks of logging).

  These go in Limitations as unresolved experiments.

**(ii) Paper: not started, so not submission-ready.**
- **Blockers:** no manuscript, template, references, video or link (S-04); disclosure and feedback sections (S-06); a code
  link (S-05).
- **Needed in the text before drafting from the existing write-ups:** the claim corrections in §6 and Group 1. As written,
  PLAN.md and the guide would carry the h = 1 timing misframing, the lag-1 magnitudes as deployable, the seasonal-coverage
  overclaim, the unsupported consensus figure, "novel" language and about ten wrong prose numbers into the paper.

---

## Summary

- **Counts:** CRITICAL 0 · HIGH 6 · MEDIUM 12 · LOW 10 (28 consolidated findings from about 120 agent findings).
- **Top 5 findings:**
  1. **S-01.** CPC posts at about D+2: three snapshots on Mon, Tue and Thu, re-read. The deployable h = 1 result is the lag-2
     sensitivity (test `tvp_nl` 16.02 vs `ols_ar1` 18.75, p = 0.00014), not 13.26. The frozen holdout cannot be issued on
     release morning.
  2. **S-02.** A post-test nonlinear + AR(1) regression reproduces about 72 % of the h = 1 gain (14.13 vs 13.26, p = 0.087).
     Weather-coefficient drift is unidentified. Agent 4's "selection changes at every horizon" is wrong: only h = 1 would
     change.
  3. **S-03.** Interval calibration is marginal only. At h ≥ 2 on test, coverage is 0.96–0.99 in injection weeks and
     0.44–0.56 in withdrawal weeks. Agent 3's weather-variance account and Agents 4/7's seasonal account are one mechanism
     (oracle Gaussian 0.78 vs climatology 0.58).
  4. **S-04/S-05/S-06.** No paper, video, references or code remote. Post-hoc evidence sits only in scratch. The AI disclosure
     and review-feedback sections are missing.
  5. **S-08.** The 2026 `tvp_nl` refit is a confirmed local optimum (nll 3408.13 vs 3403.75). The saved numbers are valid
     frozen-protocol output, not errors; disclose the 13.56 sensitivity and do not replace them.
- **Three most important corrections:**
  1. Before 2026-12-03 10:30 ET, commit a holdout amendment: lag-2 rows, labelled post-test comparators, a defined decision
     rule, and CPC posting logs.
  2. Report every h = 1 headline at both lags, with the comparator named and the post-test ablation and seasonal-coverage
     tables taken from a committed `posthoc/` folder with a fixed, complete list of diagnostics.
  3. Write the 6-page paper from the corrected claim set in §6 (not from PLAN.md as it stands), with the code link, verified
     references, the video and a complete AI-use disclosure.
- **Report:** `/Users/ianlent/ml4ts_natgas/docs/audit/multi/SYNTHESIS.md`
