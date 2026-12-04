# Agent 4: Statistical and evaluation methodology audit

Agent id: agent4. Date: 2026-12-01. Scope: whether the experimental design, metrics and inference support the conclusions in
docs/PLAN.md §5c–§5f and the contract (docs/contract/EVALUATION_CONTRACT.md).

**How the numbers here were produced.** The scripts are a1.py to a9.py in
`/private/tmp/claude-501/-Users-ianlent-tal-rep/bc2ee21c-c048-4c0d-8ed7-9c9fde9df7bd/scratchpad/multi/agent4/`.
- They were run with `.venv/bin/python -W ignore` from the repository root.
- Every test-period number is recomputed from the saved `results/test_forecasts.csv`.
- The test was not reopened and no project file was changed.
- One new model run was made, over validation targets only (a8.py: `natgas.backtest.run(..., '2020-01-03', '2023-12-29')`, sealed). It fitted a nonlinear regression with error correction. It took 3 seconds, and it reproduced the saved `ols_ar1` validation errors exactly (max |diff| = 0.0).

---

## 1. Evaluation-validity assessment

**What holds.**
- **Case sets are identical.**
  - Every model and information set has exactly 209 validation and 151 test targets per horizon (a1.py).
  - No forecast or actual is NaN.
  - `error = actual − forecast` in every row (max |diff| = 0).
  - So the `pivot_table` in `run_validation.py:29` and `run_test.py:57` cannot silently drop cases.
  - Horizons share the same targets, so h = 1/2/4 compare like with like.
- **All headline numbers reproduce.**
  - Every validation and test MAE in `results/*_scores.csv`, PLAN Table 4, every DM statistic and p-value in `results/validation_selection.csv` and `results/test_confirmation.csv` reproduce exactly.
  - So does the 8-week block bootstrap (`results/test_bootstrap.csv`, `results/dryrun_validation_bootstrap.csv`); my a3.py with L = 8 and seed 20261130 gives the same bounds.
- **The temporal design is sound for a weekly target.**
  - Rolling origins at each release day.
  - An expanding window from 2010-01-08.
  - An annual refit at the first origin of each calendar year (`backtest.py:51`).
  - Weekly TVP filtering and AR(1) residual updates between refits.
- **The "December refit" is real but negligible.** The `refit_week` column shows that exactly 4 (h, target) cases per period use a refit fitted in the preceding December:
  - validation: refit 2019-12-06; h = 2 target 2020-01-03; h = 4 targets 2020-01-03, 01-10, 01-17;
  - test: refit 2023-12-08; same pattern for 2024;
  - warm-up: same pattern for 2018.
  - That is 4 of 627 cases per period. It applies equally to all weather models and ARIMA, and not to the avg5/snaive/persistence baselines. PLAN §5e discloses it.
- **Contract hygiene is good.**
  - The test was opened once with pre-committed statistics (`run_test.py`, commit 75f2c6b).
  - Selection is validation-only.
  - The h = 1 novel model was designed after seeing validation (contract §8 discloses this).
  - The test's larger effect (−3.15 vs −1.44 Bcf) shows no sign of a winner's curse from that selection.

**What limits validity.** These are ranked, and detailed in §4 and in the findings table.
1. **A missing baseline.** A nonlinear regression with error correction (`ols_nl` + AR(1)) is not in the candidate set. On validation it changes both the h = 1 selection and the h ≥ 2 conclusion (A4-01).
2. **Interval calibration is marginal only.** Coverage fails badly by season at every horizon (A4-02).
3. **The validation-stage "not supported" verdict is a power failure, not a negative finding** (A4-04). The prospective holdout cannot realistically add confirmatory evidence within a course timeline (A4-03).

## 2. Metric correctness

| Metric | Code | Verdict |
|---|---|---|
| MAE (primary) | `backtest.py:118` | Correct; recomputed exactly. MAE targets the median, while OLS/Kalman forecasts target the mean. This is a standard, minor mismatch: the test distributions are heavy-tailed (excess kurtosis 1.5–5.6, PLAN §5f), so MAE is the more robust choice. |
| RMSE | `backtest.py:118` | Correct. It reverses one reading. At test h = 4, avg5 has the **lowest RMSE of all models** (46.73, against arima 46.74, tvp_nl 48.03, ols_nl 47.31). At h = 2, tvp_nl 46.34 is just below avg5 46.73. This supports the PLAN's "no model reliably beats avg5 at h ≥ 2". |
| MASE | `backtest.py:109-112`, `:119` | Correct. The scale is 40.582 Bcf: the 52-week-shift naive over 469 training pairs, 2010–2019. A calendar-aligned seasonal naive gives the same 40.58 (a7.py). MASE is a constant rescaling of MAE, so it adds no ranking information; it is fine as a unit-free display. |
| Skill vs avg5 | `backtest.py:121` | Correct. But avg5 is a weak reference at h = 1: the "58 % gain" is against a forecast that ignores current weather. |
| Skill vs `ols` + `normal` | **Not computed** anywhere, although contract §5 (line 91) lists it as a metric. | Omission (A4-09). My recomputation is in §4.6. |
| MAPE/sMAPE excluded | contract line 94 | Correct: d_l48 crosses zero. |
| Interval (Winkler) score | `intervals.py:89`, `backtest.py:136` | Correct form: width + (2/α)(undershoot + overshoot). It is proper for the central (α/2, 1 − α/2) quantile pair. |
| Coverage | `intervals.py:88` | Correct, but marginal only. Conditional coverage is not reported (A4-02). |

## 3. Baseline-fairness assessment

**The baselines that are present are fair.**
- persistence, snaive and the calendar-aligned avg5 are correct. The calendar alignment fixes the preliminary audit's 1.25-day drift.
- ARIMA(1,0,2) with a constant and 2 Fourier pairs has its order chosen by training AIC (`results/arima_choice.csv`).
- `ols`, and `ols_ar1` with φ from the training residuals, are fitted on the same expanding window and refit cadence as the novel models.
- No baseline is handicapped in its information set.

**Notes on the ARIMA baseline.**
- At h ≥ 2 the ARIMA forecasts are essentially the Fourier mean: the h = 2 and h = 4 forecasts correlate at 0.9986, with a mean |diff| of 3.3 Bcf.
- The "selected arima_fourier at h = 2, 4" is therefore a smooth seasonal-mean model, sitting about 8.5–9.9 Bcf from `ols` + `normal`.
- That is a legitimate baseline, but the paper should describe it that way.

**The missing baseline (A4-01).** The obvious control for "nonlinear weather response + TVP" is "nonlinear weather response + one-week error correction", that is, `ols_nl` with the same AR(1) residual term as `ols_ar1`. I ran it on validation only (a8.py):

| Validation MAE (Bcf) | h = 1 | h = 2 | h = 4 |
|---|---|---|---|
| `ols_nl_ar1` (not a candidate) | 14.32 | **26.43** | **26.96** |
| `tvp_nl` | **14.09** | 27.82 | 29.25 |
| `ols_ar1` | 15.52 | 26.77 | 27.08 |
| `arima_fourier` (selected h = 2, 4) | 25.42 | 27.07 | 27.07 |

| DM (HLN, project `dm_test`) | h = 1 | h = 2 | h = 4 |
|---|---|---|---|
| `tvp_nl` vs `ols_nl_ar1` | stat −0.43, p = 0.67 | +1.36, p = 0.18 | +1.53, p = 0.13 |
| `ols_nl_ar1` vs `ols_ar1` | −2.40, p = 0.017 | −0.99, p = 0.32 | −0.31, p = 0.75 |

What this shows:
- At h = 1, `ols_nl_ar1` is 0.235 Bcf from `tvp_nl`, inside the 0.5 Bcf tie band (`run_validation.py:18`). As the simpler model it would have been **selected instead of `tvp_nl`**.
- At h = 2 and h = 4 it has the lowest validation MAE of any model, so it would have displaced `arima_fourier`.
- The nonlinearity is significant once error correction is present (p = 0.017 vs `ols_ar1`), while TVP adds nothing detectable over it.
- The prior final audit and PLAN §5e.2 already report the 14.32 figure. The consequences for the **h = 1 selection** and the **h ≥ 2 selection** are not stated anywhere.

## 4. Uncertainty and robustness (recomputed)

### 4.1 Serial dependence of the loss differential and DM lag adequacy

The loss differential is d_t = |e_A| − |e_B|. Its autocorrelations at lags 1–4, and the HLN-DM p-value (Bartlett kernel) at each truncation lag (a2.py):

| Comparison | ρ1..ρ4 of d_t | p at lag 0 / 1 (project) / 4 / 8 / 13 | NW-auto (lag 4) / Andrews AR(1) |
|---|---|---|---|
| TEST h1 tvp_nl − ols_ar1 | .02 .03 .01 .04 | .0002 / **.0002** / .0004 / .0004 / .0001 | .0004 / .0002 |
| TEST h1 tvp_nl − ols_nl (§5.5) | **.26 .17 .21 .15** | .0004 / **.0015** / .0082 / .0165 / .0144 | .0082 / .0082 |
| TEST h2 tvp_nl − ols_ar1 | .03 −.03 −.04 −.02 | .0055 / .0063 / .0051 / .0043 / .0034 | .0051 / .0063 |
| TEST h4 tvp − arima_fourier | .34 .24 .09 −.02 | .0048 / .0346 (lag 3) / .0397 / .0593 / .0895 | .0397 / .0437 |
| VAL h1 tvp_nl − ols_ar1 | −.12 .05 −.11 .15 | .0534 / **.0399** / .0362 / .0298 / .0188 | .0362 / .0335 |
| VAL h4 tvp_nl − arima_fourier | .35 .06 .05 .08 | .109 / .167 / .218 / .273 / .314 | .218 / .242 |

Verdict:
- **The headline test result is insensitive to the lag**: p ≤ 0.0004 at every lag from 0 to 13.
- **The lag max(h − 1, 1) is too short wherever d_t is persistent.** That covers the §5.5 test on test data (ρ1 to ρ3 = 0.26 / 0.17 / 0.21) and the h = 4 comparisons (ρ1 ≈ 0.35).
  - In the §5.5 test, p moves from 0.0015 to 0.008–0.017. It is still below 0.05, so that conclusion stands, but the reported p is about 5× too small.
  - At test h = 4, tvp vs arima moves from 0.035 to 0.06–0.09. This is not a claim the PLAN makes.
- The textbook MA(h − 1) argument applies to errors of optimal forecasts. It does not apply to absolute-loss differentials between misspecified models, which carry seasonal heteroskedasticity.
- Recommendation: report a data-driven bandwidth (Newey–West 1994 or Andrews) as a sensitivity alongside the pre-registered lag. Do not replace the pre-registered lag.
- The HLN factor (`backtest.py:153`) is derived for a rectangular kernel truncated at h − 1, while the code uses Bartlett. The rectangular variant changes nothing material (the last column of the a2.py output).

### 4.2 Holm family and multiplicity

- **The family is the 3 novel candidates within one horizon** (`run_validation.py:34-35`, `run_test.py:65-66`). That matches contract line 101.
- **Across horizons.** Holm over all 9 novel × horizon tests on test (computed with the project's `holm`):
  - tvp_nl h = 1: p_adj = 0.002, so it survives any reasonable family;
  - tvp_nl h = 2: p_adj = 0.050, borderline (the PLAN already declines to claim it).
- **Across information sets.** `oracle` is never ranked and `normal` is a reference only, so there is no hidden multiplicity there.
- **A quirk of the two-sided family.** On validation h = 1, `ols_nl` is significantly *worse* than `ols_ar1` (p = 0.010). That wrong-direction rejection takes the first Holm step and lowers tvp_nl's multiplier from 3 to 2.
  - A one-sided family, matching the directional claim, gives tvp_nl p_one = 0.020 and Holm 0.060, against the contract's 0.080.
  - The verdict is unchanged, but the family definition should say whether it is two-sided or directional.
- **Lag sensitivity of the validation verdict.**
  - With data-driven bandwidths the validation Holm p is 0.067 (Andrews, lag 3) or 0.072 (NW, lag 4), so it is still not supported.
  - Only at lag ≥ 13 does it fall below 0.05 (0.038).
  - So the pre-registered verdict is robust to reasonable choices. It must not be re-chosen post hoc.

### 4.3 Moving-block bootstrap: block-length adequacy

Politis–White (2004, with the 2009 correction) automatic block lengths for d_t range from 0.4 to 8.4 (a3.py). L = 8 is therefore at the conservative end. The 95 % bootstrap intervals by block length (2,000 resamples):

| Comparison | L = 1 | L = 4 | **L = 8 (project)** | L = 13 | L = 26 | circular, L = 8 |
|---|---|---|---|---|---|---|
| TEST h1 tvp_nl − ols_ar1 | [−4.72, −1.50] | [−4.77, −1.49] | **[−4.88, −1.30]** | [−4.69, −1.47] | [−4.28, −1.83] | [−4.89, −1.49] |
| TEST h1 tvp_nl − avg5 | [−23.2, −13.2] | [−25.2, −12.3] | **[−26.3, −10.8]** | [−26.1, −9.5] | [−25.7, −10.2] | [−25.9, −11.1] |
| TEST h2 arima − avg5 | [−1.53, 3.91] | [−1.34, 4.36] | **[−1.34, 4.46]** | [−0.89, 4.70] | [−0.76, 4.28] | [−1.41, 4.22] |
| VAL h2 arima − avg5 | [−4.62, −0.17] | [−4.86, −0.18] | **[−4.58, −0.07]** | [−4.51, **+0.05**] | [−4.32, −0.13] | [−4.76, −0.19] |
| VAL h1 tvp_nl − ols_ar1 | [−2.85, −0.02] | [−2.89, −0.19] | **[−2.83, −0.23]** | [−2.80, −0.32] | [−2.39, −0.35] | [−2.82, −0.18] |

Verdict:
- Every test conclusion is stable across block lengths 1 to 26.
- Monte-Carlo noise from 20 seeds has an SD of 0.03–0.27 Bcf on the endpoints.
- One fragile claim: "arima beats avg5 at h ≥ 2 **on validation**" (its interval touches 0 at L = 13).
- The blocks are non-circular (`run_test.py:86`), so end weeks are under-sampled. The circular version is nearly identical.
- 8-week blocks cannot preserve the annual pattern of heteroskedasticity. A season-stratified block bootstrap would be the principled check. It is low priority given this stability.

### 4.4 Robustness by year and by season: tvp_nl − ols_ar1 at h = 1 (a4.py)

"Diff" is the MAE difference in Bcf; negative favours tvp_nl. "Win" is the share of weeks in which |e_tvp_nl| < |e_ols_ar1|.

| Period | n | MAE tvp_nl | MAE ols_ar1 | Diff (naive SE) | Win |
|---|---|---|---|---|---|
| VAL 2020 | 52 | 13.81 | 14.57 | −0.76 (1.50) | .58 |
| VAL 2021 | 53 | 15.82 | 17.61 | −1.80 (1.53) | .53 |
| VAL 2022 | 52 | 14.51 | 15.13 | −0.62 (1.58) | .54 |
| VAL 2023 | 52 | 12.18 | 14.74 | −2.56 (1.32) | .67 |
| VAL injection (Apr–Oct) | 123 | 10.70 | 12.34 | −1.64 (0.84); DM p = .034 | .58 |
| VAL withdrawal (Nov–Mar) | 86 | 18.93 | 20.07 | −1.14 (1.35); DM p = .38 | .58 |
| TEST 2024 | 52 | 15.30 | 18.04 | −2.74 (1.54) | .63 |
| TEST 2025 | 52 | 14.23 | 17.74 | −3.51 (1.35) | .62 |
| TEST 2026 | 47 | 9.95 | 13.15 | −3.20 (1.39) | .62 |
| TEST injection | 92 | 9.36 | 11.54 | −2.18 (0.86); DM p = .014 | .59 |
| TEST withdrawal | 59 | 19.35 | 24.01 | −4.66 (1.61); DM p = .005 | .68 |

**Validation: the sign is the same in all 4 years, but the effect is weak and patchy.**
- Year × season cells go against tvp_nl in 2020 withdrawal (+1.87), 2022 injection (+0.27) and the partial winter 2023-24 (+2.32).
- The effect is significant only in injection season.

**Test: the effect is larger and uniform.**
- It is negative in every year and every year × season cell.
- It is significant in both seasons.
- Median d = −2.03 Bcf; the 5 %-trimmed mean is −2.82.
- The 10 most favourable weeks make up 55 % of the net sum of differences. So the gain is broad-based, not driven only by the January cold snaps.

**The gap between periods is unexplained.**
- −1.44 on validation against −3.15 on test.
- Pooled over both periods: −2.15 Bcf, SD 10.5.
- This is a period effect that should be reported, not averaged away.

**At h = 2:** tvp_nl is behind on validation (+1.05 Bcf; 2020 withdrawal +12.5) and ahead on test (−2.31, every year). This confirms the PLAN's "does not replicate".

### 4.5 Practical vs statistical significance

| Measure (test, h = 1) | tvp_nl | ols_ar1 |
|---|---|---|
| MAE | 13.26 | 16.41 |
| Median \|e\| / 75th pct / 90th pct | 9.7 / 17.3 / 29.7 | 12.7 / 20.1 / 36.6 |
| Share of weeks with \|e\| ≤ 5 Bcf | 0.28 | 0.21 |
| Share of weeks with \|e\| ≤ 10 Bcf | 0.51 | 0.42 |
| Weeks where this model is better by ≥ 5 Bcf | 0.39 | 0.17 |

- **Size of the gain.** The 3.15 Bcf gain is a 19 % cut in MAE, about one third of a median miss. It is 4 % of the mean weekly |Δ| (77.9 Bcf on test, a7.py).
- **Statistically:** clear (p = 0.0002, with a bootstrap interval of −4.9 to −1.3).
- **Economically: unknown.** The market prices the surprise against the *survey consensus*, not against avg5 or `ols_ar1`.
  - PLAN line 150 says consensus misses are "roughly single-digit Bcf", but marks it "citation needed". I could not verify it offline.
  - If true, tvp_nl's 13.3 MAE is likely *worse* than consensus, which also sees the 7th weather day and pipeline flows.
  - The 58 % skill against avg5 is against a reference that ignores current weather. Without a consensus benchmark, it should not be presented as practical value.

### 4.6 Skill against the no-skill weather reference (contract metric, not reported; a7.py)

Skill is 1 − MAE / MAE(`ols` + `normal`).

| | `ols` + `normal` MAE | tvp_nl skill | ols_ar1 skill | arima skill | avg5 skill |
|---|---|---|---|---|---|
| VAL h1 / h2 / h4 | 27.25 / 27.31 / 27.20 | .483 / −.019 / −.075 | .430 / .020 / .004 | .067 / .009 / .005 | −.082 / −.079 / −.084 |
| TEST h1 / h2 / h4 | 33.28 / 33.39 / 33.45 | .601 / .089 / .061 | .507 / .020 / .001 | .108 / .023 / .018 | **+.057 / +.060 / +.062** |

On test, the climatology-fed regression is worse than avg5. So on test it is a weaker "no-skill" reference than the industry benchmark.

### 4.7 Interval evaluation by season (a5.py recomputes test intervals from saved forecasts with `natgas.intervals`; it matches `results/test_intervals.csv`)

| Period / model / h / level / method | Coverage | Injection | Withdrawal | Width inj / wd | Exact-binomial p | Christoffersen independence p |
|---|---|---|---|---|---|---|
| VAL tvp_nl h1 80 % gauss (**selected**) | .742 | .780 | .686 | 31.7 / 44.3 | **.048** | .93 |
| VAL tvp_nl h1 95 % gauss (selected) | .904 | .951 | .837 | 48.5 / 67.7 | **.009** | .11 |
| TEST tvp_nl h1 80 % gauss (selected) | .768 | .826 | .678 | 34.1 / 43.2 | .38 | .98 |
| TEST tvp_nl h1 80 % split conformal | .828 | **.957** | **.627** | 42.2 / 39.4 | .46 | **.003** |
| TEST tvp_nl h2 80 % split conformal | .815 | **.989** | **.542** | 95.7 / 87.6 | .74 | **<.001** |
| TEST tvp_nl h4 80 % split conformal | .795 | **.989** | **.492** | 93.9 / 88.8 | .94 | **<.001** |
| TEST arima h2 80 % gauss (selected) | .848 | 1.000 | .610 | 101.7 / 101.5 | .17 | .002 |
| TEST arima h4 80 % gauss (selected) | .808 | .989 | **.525** | 102.2 / 101.9 | .90 | **<.001** |
| TEST arima h2 / h4 95 % gauss (selected) | .887 / .887 | 1.0 / 1.0 | .712 / .712 | 155.6 | **.003 / .003** | .03 / .13 |

**The calibration claim is marginal only.**
- The conformal pool is the last 104 scores regardless of season (`intervals.py:31-39`), so the width is the same in both seasons.
- The result is roughly 99 % coverage in injection and about 50–60 % in withdrawal at h ≥ 2, with misses clustered (Christoffersen p < 0.001).
- PLAN line 270 ("Conformal coverage holds out of sample") is true only marginally.

**A fix exists on validation alone (a9.py; not reopening the test).** Split conformal calibrated within season ("Mondrian"), using the same 104-case window and the same warm-up:

| VAL, 80 % | Pooled split: cov inj / wd, interval score | Season-Mondrian split: cov inj / wd, interval score |
|---|---|---|
| tvp_nl h1 | .911 / .698, 70.9 | .797 / .791, **67.4** |
| tvp_nl h2 | .976 / .605, 152.2 | .813 / .837, **132.0** |
| arima h2 | .919 / .640, 140.4 | .789 / .860, **131.7** |
| arima h4 | .911 / .605, 141.3 | .797 / .849, **132.8** |

At 95 % it also lowers the interval score: tvp_nl h2 from 267 to 198; arima h4 from 242 to 204. Normalised conformal (|e| / sd) helps tvp_nl only partly, and does nothing for arima, whose SD is not seasonal.

**ACI's γ selection is grid-bound.**
- 25 of the 30 in-contract cells pick γ = 0.005, the grid minimum (`results/validation_aci_gamma.csv`).
- The interval score usually rises monotonically in γ (`results/validation_intervals.csv`).
- At γ = 0.005, α_t moves only within about [0.17, 0.24] at 80 %, so ACI is essentially split conformal.
- PLAN line 234's "negative result for the adaptive method" is conditional on this grid.

### 4.8 Power: validation and prospective holdout (a6.py, a7.py)

**Validation power.**
- Validation SD of d is 10.69; long-run SD at lag 4 is 9.83.
- The power to detect the observed −1.44 Bcf at α = 0.05 was **0.49**, and 0.38 at α = 0.025 (Holm step 2).
- The 80 %-power minimum detectable effect is 2.07 Bcf on validation and 2.30 Bcf on test.
- So validation's "not supported" says little. It is inconclusive, not negative.

**Prospective holdout.** Two-sided 5 %, SD 10.5. Winter weeks have SD ≈ 12.4, and the holdout starts in December, so these figures are optimistic.

| Assumed true gain | Weeks for 80 % power | Power at n = 13 / 26 / 52 | P(same sign) at n = 13 / 26 |
|---|---|---|---|
| 1.44 (validation estimate) | 417 | .08 / .11 / .17 | .69 / .76 |
| 2.15 (pooled estimate) | 185 | .12 / .18 / .32 | .77 / .85 |
| 3.15 (test estimate) | 87 | .19 / .33 / .58 | .86 / .94 |

- PLAN line 262's "about 80 scored weeks" assumes the test-period effect, the most favourable of the three. The pooled estimate needs about 3.5 years.
- Contract line 102 ("established only if the prospective holdout also **agrees**") does not define "agrees".
- If "agrees" means only "same sign", the check fails 15–30 % of the time *even when the effect is real*, at the sample sizes reachable before submission.
- PLAN line 262 itself notes that a never-"supported" claim cannot become "established". The holdout is therefore descriptive evidence only.

### 4.9 Selection effects

- **The h = 1 winner was designed after seeing validation.**
  - `tvp_nl` and `ols_nl` were built after Figure 3, so validation is not clean evidence for them (contract §8).
  - The pre-registered test is the evidence that counts, and it shows a larger effect. There is no sign of selection optimism.
  - But the test-period winner and its 0.5 Bcf margin over a non-candidate (`ols_nl_ar1`) cannot be checked without reopening the test (A4-01).
- **The h = 2 tie rule.**
  - It picked `arima_fourier` (27.07) over `ols_ar1` (26.77).
  - On test the two are tied (32.62 vs 32.72, p = 0.91), so the rule cost nothing.
  - The 0.5 Bcf band is below one SE of the h = 2 MAE difference (9.05 / √209 = 0.63), which is sensible.
  - The "simplicity" order putting the MLE-fitted ARIMA(1,0,2) with 4 Fourier terms below a 5-coefficient OLS (`run_validation.py:17`) is debatable. Disclose it as a convention.

---

## 5. Additional experiments required

"Reopen?" means whether the experiment needs new test-period forecasts.

| # | Experiment | Why it is the appropriate test | Reopen? |
|---|---|---|---|
| E1 | Add `ols_nl_ar1` (nonlinear design + one-week residual correction) to the validation tables at every horizon. State that the frozen rule would have picked it at h = 1, 2 and 4. Add it to the prospective log. | It is the minimal control that separates "drifting coefficients" from "nonlinearity + error correction". | **Validation: no** (done here: a8.py, 3 s). Test: yes, so only as a labelled post-test exploratory analysis, or prospective only (contract §6). |
| E2 | Per-year and per-season table of the h = 1 (and h = 2) MAE differences, with season-split DM. | Shows the period heterogeneity (−1.44 vs −3.15). Subgroup DM is valid because it uses the same loss differential. | No: saved CSVs (§4.4). |
| E3 | DM bandwidth sensitivity: pre-registered lag, plus Newey–West-auto and Andrews AR(1). | d_t is autocorrelated beyond h − 1 in the §5.5 and h = 4 comparisons; a HAC bandwidth should follow the data. | No (§4.1). |
| E4 | Block-length sensitivity of the bootstrap (1, 4, 8, 13, 26; circular), plus Politis–White automatic length. | Shows that L = 8 is adequate. | No (§4.3). |
| E5 | Conditional interval calibration: coverage by season and by stress window, exact binomial, and Christoffersen independence tests. Then season-Mondrian conformal, chosen on validation. | Marginal coverage hides roughly 50 % withdrawal coverage. Mondrian conformal is the standard remedy for group-conditional coverage. | Validation: no (a9.py). Applying it to the saved test forecasts is post-test methodology, so label it exploratory. Confirmatory evidence only from the holdout. |
| E6 | Power analysis and a pre-registered holdout decision rule (a fixed n with α, or an anytime-valid sequential test such as an e-value / mixture-martingale on d_t). Commit it before more holdout weeks are scored. | "Agrees" is undefined, and the sign check is weak at small n. | No: a contract amendment, before the holdout data. |
| E7 | A consensus benchmark (archived survey consensus per report week), scored on the same targets. | It is the only benchmark that answers "practically useful?" | No new model forecasts, but it adds a baseline after the test, so label it post-test. |
| E8 | TOST / non-inferiority of `arima_fourier` and `tvp_nl` against avg5 at h ≥ 2, with a pre-stated margin. | "No model beats avg5" is not equivalence: the intervals span about −1.3 to +4.4 Bcf. | No. |
| E9 | Model confidence set (Hansen–Lunde–Nason, block bootstrap) per horizon over all candidates. | A multiplicity-robust summary of "which models are indistinguishable", valid under dependence. | No. |
| E10 | Christmas-week and holiday-rule-week exclusion sensitivity. | 3 of the 8 largest tvp_nl misses are Christmas weeks. The rule-dated subgroup has only 4 test weeks per horizon (`results/test_subgroups.csv`), so do not interpret it. | No. |

Inference I do **not** recommend:
- IID t-tests or IID bootstraps on weekly errors (dependent).
- Re-choosing the DM lag or the Holm family post hoc to flip the validation verdict.
- Coverage "guarantees": exchangeability fails for overlapping h ≥ 2 errors and seasonal scores.
- Clark–McCracken-style nested tests as the primary test. The comparisons are between forecasting *procedures* with refits, so the DM / Giacomini–White-type unconditional test is the right reading. The caveat is that GW formally assumes a rolling, not expanding, window (A4-13).

---

## 6. Findings

ID | Severity | Domain | Finding | Evidence | Why it matters | Confidence | Recommended fix | Rerun required?
---|---|---|---|---|---|---|---|---
A4-01 | HIGH | Baselines / selection | A nonlinear regression with error correction (`ols_nl_ar1`) is missing from the candidate set, and it changes the selection at every horizon on validation. | a8.py: val MAE `ols_nl_ar1` 14.32 / 26.43 / 26.96 vs `tvp_nl` 14.09 / 27.82 / 29.25 vs `arima_fourier` 25.42 / 27.07 / 27.07. DM `tvp_nl` vs it: p = 0.67 / 0.18 / 0.13. Tie band `run_validation.py:18`. | The h = 1 headline ("tvp_nl is the best model") and the h ≥ 2 conclusion ("no weather model beats a no-weather ARIMA") both depend on this omission. The drift attribution is already withdrawn (PLAN §5e.2), but the selection consequence is not stated. | High (validation recomputed; `ols_ar1` reproduced to 0.0) | Report `ols_nl_ar1` as a post-hoc validation baseline. State that the frozen rule would have selected it at h = 1, 2, 4. Phrase tvp_nl's test win as "vs the pre-registered baselines". Log `ols_nl_ar1` prospectively. | Validation only (done). Test only as a labelled post-test analysis.
A4-02 | HIGH | Intervals | Interval coverage is calibrated only marginally. By season it fails badly, and misses cluster. | a5.py: TEST split conformal 80 % tvp_nl h2 inj .989 / wd .542; h4 .989 / .492; arima gauss h4 .989 / .525. Christoffersen p < .001. Pool ignores season (`intervals.py:31-39`). PLAN line 270. | "Conformal coverage holds out of sample" overstates calibration: winter intervals, the ones that matter, cover about 50–60 %. | High | Report conditional coverage and independence tests. Evaluate season-Mondrian conformal on validation (a9.py: fixes coverage, interval score 141 → 133 at arima h4 80 %). Any test use is labelled post-test. | No (saved CSVs). Mondrian on test = post-test exploratory.
A4-03 | MEDIUM | Power / design | The prospective holdout is badly underpowered, and its "agrees" criterion is undefined. | a6.py: 80 % power needs 87 / 185 / 417 weeks at gains of 3.15 / 2.15 / 1.44. P(same sign) at n = 13 is .86 / .77 / .69. Contract line 102; PLAN line 262 ("about 80"). | The holdout cannot add confirmatory weight before submission. "About 80 weeks" uses the most favourable effect size. | High | Pre-register the holdout decision rule and sample size (or an anytime-valid sequential test) before scoring more weeks. Describe the holdout as descriptive. | No (amendment).
A4-04 | MEDIUM | Inference | Validation's "not supported" (Holm p = 0.080) reflects low power, not absence of an effect. The two-sided Holm family lets a wrong-direction rejection lower tvp_nl's multiplier. | Power .49 at α = .05, .38 at α = .025. MDE 2.07 Bcf. One-sided Holm 0.060. NW-auto / Andrews Holm 0.072 / 0.067; lag 13 gives 0.038. | Readers may read "not supported" as "no effect". The family's directionality is unstated. | High | Call validation inconclusive (with power) and keep the pre-registered verdict. State in the contract text whether the family is two-sided or directional. | No.
A4-05 | LOW | Inference | The DM lag max(h − 1, 1) is too short when d_t is persistent (§5.5 test, h = 4). The headline result is unaffected. | a2.py: TEST tvp_nl − ols_nl ρ1..3 = .26 / .17 / .21; p .0015 → .008 (lag 4) → .017 (lag 8). TEST h4 tvp − arima .035 → .09 (lag 13). TEST h1 tvp_nl − ols_ar1 p ≤ .0004 at every lag. `backtest.py:150`. | The reported p-values for persistent comparisons are about 5× too small. | High | Add a data-driven-bandwidth sensitivity column. Keep the pre-registered lag as primary. | No.
A4-06 | MEDIUM | Practical significance | The 3.15 Bcf gain is clear statistically, but its economic value is unestablished. No consensus benchmark exists, and the consensus claim is uncited. | §4.5: median \|e\| 9.7 vs 12.7; 4 % of mean weekly \|Δ\| (77.9). PLAN line 150 "citation needed". | The 58 % skill vs avg5 is against a weak reference, so practical usefulness may be overstated. | Medium (consensus level unverified offline) | Add a consensus benchmark (E7), or explicitly scope the claim to public-data baselines. Report the error-quantile and ≤ 5 Bcf shares. | No (post-test label for the new baseline).
A4-07 | MEDIUM | Intervals / rule | The §5.6 rule selects an under-covering Gaussian interval at h = 1, in tension with the contract's "Never reward width without calibration". | VAL tvp_nl gauss 80 %: .742 (binomial p = .048), withdrawal .686. 95 %: .904 (p = .009). Contract line 92; `run_intervals.py:71`. | The selected interval is significantly miscalibrated on the selection data. | High | Report it as is (pre-registered), with the calibration test. Discuss a coverage-constrained selection as future work. | No.
A4-08 | LOW | Intervals | The ACI γ grid does not bracket the optimum: 25 of 30 cells sit at γ = 0.005, so ACI ≈ split conformal. | `results/validation_aci_gamma.csv`; interval score rises in γ (`results/validation_intervals.csv`); α_t ∈ [.17, .24]. | The "negative result for ACI" (PLAN line 234) is grid-conditional. | High | Qualify the claim to this grid. | No.
A4-09 | LOW | Metrics | The contract metric "skill vs `ols` + `normal`" is never computed. | `backtest.py:121` computes avg5 only; contract line 91. §4.6 has the recomputed values; on test avg5 beats `ols` + `normal`. | A contract deliverable is missing, and the no-skill reference behaves unexpectedly on test. | High | Add the column from the saved scores. | No.
A4-10 | LOW | Multiplicity | Holm is applied within horizon only. Across 9 tests on test, tvp_nl h = 1 survives (0.002) and h = 2 is borderline (0.050). | Project `holm` over `results/test_confirmation.csv`. | Claims across horizons share targets and information, so they are not independent. | High | State the family explicitly. Optionally add a cross-horizon Holm or an MCS (E9). | No.
A4-11 | LOW | Temporal design | The "December refit" affects 4 (h, target) cases per period (h = 2: 1; h = 4: 3). It applies equally across weather models and ARIMA. | `refit_week` column: 2019-12-06, 2023-12-08, 2017-12-08 each n = 4. | Negligible; the disclosure is correct (PLAN §5e). | High | None beyond disclosure. | No.
A4-12 | LOW | Bootstrap | Block length 8 is adequate (Politis–White 0.4–8.4), and the conclusions are stable across L = 1–26. The validation claim "arima beats avg5 at h ≥ 2" is fragile (it touches 0 at L = 13). Blocks are non-circular. | a3.py table §4.3; `run_test.py:86`. | Only a validation-period secondary claim is affected. | High | Report the sensitivity row. Soften the validation h ≥ 2 vs avg5 claim. | No.
A4-13 | LOW | Inference theory | The DM / HLN test is used with expanding-window refits and some nested pairs (tvp_nl vs ols_nl). Giacomini–White validity formally needs limited-memory (rolling) estimation. | `backtest.py:39,50-55` (expanding); `run_test.py:72-76`. | Asymptotic size for nested pairs is not guaranteed. In practice it is likely conservative. | Medium | One-sentence caveat in the paper. | No.
A4-14 | MEDIUM | Robustness | The h = 1 gain differs by period: weak and season-specific on validation, uniform on test. No per-year robustness table is reported. | §4.4: VAL injection −1.64 (p = .034), withdrawal −1.14 (p = .38), 2020-wd +1.87. TEST every year −2.7 to −3.5; both seasons p ≤ .014. | Without it, readers cannot judge stability. The pooled effect is about 2.15, not 3.15. | High | Add the §4.4 table (E2). Quote the pooled effect alongside the test effect. | No.
A4-15 | LOW | Selection | The tie rule's simplicity order (arima < ols) is a convention, not a measure of complexity. At h = 2 it changed the selection, with no consequence on test (tied, p = 0.91). The ARIMA's h = 2 and h = 4 forecasts are almost the same seasonal mean (corr .9986). | `run_validation.py:17`; a7.py. | Interpretability of "selected arima_fourier". | High | Disclose; describe the h ≥ 2 ARIMA as a smooth seasonal-mean model. | No.
A4-16 | LOW | Inference | "No model reliably beats avg5 at h ≥ 2" rests on non-rejection. The intervals include +4.4 Bcf, so this is not equivalence. | `results/test_bootstrap.csv`: [−1.34, 4.35] and [−0.98, 4.44]. | Absence of evidence is not evidence of parity. | High | Phrase as "not distinguishable", or run TOST with a stated margin (E8). | No.

---

## Summary

- **Counts (16 findings):** 0 CRITICAL; 2 HIGH (A4-01, A4-02); 5 MEDIUM (A4-03, A4-04, A4-06, A4-07, A4-14); 9 LOW (A4-05, A4-08 to A4-13, A4-15, A4-16).
- **The core result holds.** The headline test claim (`tvp_nl` beats `ols_ar1` at h = 1 by 3.15 Bcf, p = 0.0002) reproduces exactly. It is robust to DM bandwidth (p ≤ 0.0004 from lag 0 to 13), to block length (every interval excludes 0), and across years and seasons on test. Case sets are identical, and all metrics are computed correctly.
- **Top issues.**
  1. **A missing baseline.** `ols_nl` + AR(1) would win the frozen validation selection at h = 1 (tie band), h = 2 and h = 4. This undercuts "tvp_nl selected" and "ARIMA best at h ≥ 2".
  2. **Season-blind intervals.** Conformal intervals reach nominal coverage only on average: about 99 % in injection and about 50–60 % in withdrawal at h ≥ 2, with clustered misses. A season-Mondrian conformal fixes this on validation.
  3. **Power.** Validation had about 0.4–0.5 power, so "not supported" is inconclusive. The prospective holdout needs 87 to 417 weeks, so it cannot confirm anything before submission, and its "agrees" rule is undefined.
  4. **Practical value.** It is unbenchmarked against the market consensus.

Report: /Users/ianlent/ml4ts_natgas/docs/audit/multi/agent4_statistics.md
