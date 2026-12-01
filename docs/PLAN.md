# Forecasting the weekly U.S. natural gas storage report: working plan and history

> **HISTORY DOCUMENT (banner added 2026-12-01).** This file records the plan and results as they evolved, including
> preliminary numbers and wording that later audits corrected. **Draft the paper from [docs/CLAIMS.md](CLAIMS.md)**,
> which holds the corrected, audited claim set. Labels such as PRELIMINARY and PLANNED below are historical; §5c–§5f
> and docs/audit/multi/SYNTHESIS.md give the current status. Corrections from the 2026-12-01 multi-agent audit are
> marked **[Corrected 2026-12-01]**.

Progress against the course requirements: [docs/SCOPE_REVIEW.md](SCOPE_REVIEW.md).

Planning document, written 2026-11-30. Status labels used throughout: **DONE** (run, result on disk), **PRELIMINARY**
(run on validation only, may change), **PLANNED** (not run; no result exists).

---

## 1. Problem formulation

**Question.** **[Corrected 2026-12-01: superseded by the single research question in docs/CLAIMS.md; the wording below is the original plan's.]** How much of the week-to-week movement in U.S. working-gas storage can be forecast from information
available before EIA's Thursday report, and does a linear state-space model whose weather sensitivity and baseline
balance drift over time beat (a) the industry's five-year-average benchmark and (b) a static weather regression?

**Target.** The weekly net change in Lower-48 working gas in underground storage, Δ_t = S_t − S_{t−1}, in Bcf, for the
EIA report week ending Friday t. Positive = net injection, negative = net withdrawal.

**Forecast origin.** The release of the Weekly Natural Gas Storage Report (WNGSR) for week t, normally Thursday t + 6 days, moved for holidays (natgas.data.release_date; see §2).
At that origin the forecaster knows:
- storage through week t (all earlier weeks, as currently published; see revisions under limitations);
- daily gas-weighted HDD and population-weighted CDD through Wednesday (origin − 1 day).

**Horizons.** h = 1, 2, 4 weeks (targets t+1, t+2, t+4).
- **[Corrected 2026-12-01]** h = 1 is issued at the previous report's release, a week before the market forms its storage estimate for that target. Six of the target week's seven gas days are observed on a regular Thursday release under the assumed next-morning NOAA posting (five under the realistic two-day posting, docs/CLAIMS.md) (five on a Wednesday release).
- At h ≥ 2 no target-week weather is observed, so the forecast relies on climatology unless a weather forecast is supplied.

**Weather information sets.** Every model–horizon pair is scored under three information sets on identical cases:

| Information set | Target-week weather | Deployable? |
|---|---|---|
| `observed_plus_normal` | Observed days up to origin − 1, climatology for the rest | Yes, the headline forecast |
| `normal` | Climatology for every day | Yes, a forecast with no weather skill |
| `oracle` | Every day as observed | **No.** A scenario giving the upper bound from a perfect weather forecast. It is never ranked against deployable forecasts. |

The climatology is origin-safe: the mean of the same calendar day over the 10 complete years before the origin's year,
smoothed over a centred 15-day window.

**Why this question.** The five-year average is the number every storage report is quoted against, and analysts publish
consensus estimates. Measuring how far a transparent, public-data model gets, horizon by horizon and information set by
information set, answers "what is weather worth to the storage forecast?" **[Corrected 2026-12-01]** It does not say where the remaining error lives: no supply, LNG, power-burn or holiday inputs were tested.

## 2. Data description

| Series | Source (public domain, key-free) | Frequency | Coverage | Units |
|---|---|---|---|---|
| Working gas in storage: L48 + East, Midwest, South Central, Mountain, Pacific | EIA dnav `NW2_EPG0_SWO_{R48,R31..R35}_BCF` (`.xls`) | Weekly, week ending Friday | 2010-01-01 → 2026-11-20 (882 weeks) | Bcf |
| Heating degree days, weighted by homes heated with utility gas, CONUS + 9 census divisions | NOAA CPC `degree_days/weighted/daily_data/{yr}/UtilityGas.Heating.txt` | Daily | 2007-01-01 → 2026-11-28 (2007–08 added for the warm-up climatology) | °F·day, base 65 °F |
| Cooling degree days, population-weighted | NOAA CPC `Population.Cooling.txt` | Daily | same | °F·day |
| Henry Hub spot price (downloaded, not yet used) | EIA dnav `RNGWHHD` | Weekly | 1997 → | $/MMBtu |

Facts established while loading the data (all **DONE**):
- **Target distribution, through validation only** (730 weeks to 2023-12-29; the test weeks are excluded): mean 0.49 Bcf, SD 97.7 Bcf, range −359 to +132 Bcf. The distribution is strongly skewed: the largest withdrawals are cold-snap weeks. An earlier draft quoted statistics that included the 151 test weeks; the Card 7.7 audit found this and it was corrected here.
- **Pacific region discontinuity.** EIA's dnav file stops carrying the Pacific region after 2026-05-01, but the L48 total still includes it. Before that date the five regions sum to L48 within ±2 Bcf of rounding. Pacific is recovered as L48 minus the other four after 2026-05-01 and flagged in `pacific_implied` (29 weeks). This matters only for the regional extension.
- **Release calendar (fixed after the audit).** 2025–2026 use EIA's published dates, including holiday shifts. Earlier years use a holiday rule that reproduces every regular shift EIA published for 2025–26 (tested). Each row records whether its date is `official`, `rule` or `regular`.
- **Weather window (fixed after the audit).** EIA measures stocks "as of 9:00 a.m. Friday", so a report week covers the gas days Friday through Thursday. Training-only fit agrees: RMSE 20.17 for Friday–Thursday against 20.64 for Saturday–Friday and 22.69 for Thursday–Wednesday (`results/window_choice.csv`). At h = 1 there are now 6 observed days, not 5.
- **Vintage.** The dnav files hold the latest published values. Revisions and reclassifications are folded into the history, so the backtest scores against final data rather than the first print. This is listed as a limitation; quantifying it is PLANNED.

## 3. Methods

**Baselines (DONE).**
- `persistence`: Δ_t.
- `snaive`: **[Corrected 2026-12-01]** the change in the reported week ending nearest the same calendar date one year earlier.
- `avg5`: the mean of the reported weeks ending nearest the same calendar date in each of the previous five years. (The preliminary version stepped back 52 weeks at a time and drifted about 6 days over five years; it is kept as `avg5_52` for disclosure only.)

**Static weather regression `ols` (DONE).** Δ_t = β′x_t + ε_t, with x_t = [1, HDD_t/100, CDD_t/100, sin/cos(2πk·doy/365.25), k = 1, 2]. It is fit on realized weekly weather and refit annually.

**Novel candidate 1: time-varying-parameter state-space model `tvp` (PRELIMINARY).** This is a linear state-space model with inputs (Ch. 5–6):
- **Specification.** β_t = β_{t−1} + w_t and Δ_t = x_t′β_t + v_t. The intercept and the HDD and CDD coefficients follow random walks; the Fourier coefficients are constant states.
- **Estimation.** The four variances (r, q_int, q_HDD, q_CDD) are estimated by maximum likelihood from the prediction-error decomposition. Three Nelder–Mead starts are used and a diffuse first k + 1 steps are excluded.
- **Cadence.** Variances are refit annually. States are filtered weekly as each report arrives. Each one-step prediction is scored before the state is corrected (Card 5.1 guardrail).

**Novel candidate 2: information-set ladder (PRELIMINARY).** This decomposes forecast skill into the part available now (`observed_plus_normal`), the part a perfect weather forecast would add (`oracle` − `observed_plus_normal`), and the part no weather can explain (the oracle's residual error). It is reported per horizon.

**Novel candidate 3: adaptive conformal intervals (PLANNED).**
- **Motivation.** The models' Gaussian intervals under-cover once weather is uncertain (§5).
- **Method.** Split-conformal intervals on rolling residuals, plus the adaptive conformal inference update of Gibbs & Candès (2021): α_{t+1} = α_t + γ(α − err_t), with γ chosen on validation.
- **Evaluation.** Coverage, width and interval (Winkler) score per horizon (Card 7.4), against the state-space Gaussian intervals.

**Novel candidate 4: nonlinear or seasonal weather response (PLANNED; motivated by Figure 3).** The filtered HDD coefficient oscillates every winter-to-summer cycle rather than trending, which suggests the TVP is absorbing a misspecified weather response. Two candidates follow:
- **`ols_nl`:** HDD × winter indicator, HDD², and **[Corrected 2026-12-01]** CDD² (the code and contract; an earlier draft said CDD × summer). This tests whether a static nonlinear response explains the oscillation.
- **`tvp_nl`:** the same design with random-walk coefficients, so that any remaining drift is structural (production, LNG exports, power burn) rather than misspecification.

**Stretch work (PLANNED, run only if time allows).**
- **Hierarchical regional forecasts.** Five regions, each with the census-division weather mapped onto it, reconciled to L48 by MinT.
- **ML comparator (Ch. 8).** Gradient boosting, and a small GRU on lagged Δ, HDD, CDD and calendar features, scored on the same cases.

## 4. Experimental setup

| Period | Target weeks | Use |
|---|---|---|
| Train | 2010-01-08 → 2019-12-27 (521) | Initial fit. The window expands: every refit uses all weeks reported by its origin. |
| Validation | 2020-01-03 → 2023-12-29 (209) | Model, design and interval-method selection; all preliminary results. |
| Test (sealed) | 2024-01-05 → 2026-11-20 (151) | Scored once, after the specification is frozen. |

**Protocol (Card 7.2).**
- **Cases.** A case is a (target week, h) pair. The origin for h is the release of week target − h, so every model and information set is scored on identical cases: 209 per horizon in validation.
- **Refitting.** Parameters are refit at the first origin of each calendar year; the TVP state is updated weekly.
- **Audit trail.** Every forecast row stores the origin, the last reported week, the weather cutoff, the refit week, the weather inputs used and the number of observed days. Any score can therefore be recomputed from `results/validation_forecasts.csv`.

**Metrics (Card 7.3).**
- **Primary.** MAE in Bcf. Market misses are read in Bcf, and absolute loss is robust to cold-snap outliers.
- **Secondary.** RMSE, and MAE skill against `avg5` on the same cases.
- **Comparisons.** Diebold–Mariano tests on absolute-error differences with a Newey–West variance at lag max(h − 1, 1).
- **Intervals.** Empirical coverage at 80 % and 95 %, mean width, and interval score.
- **Breakdowns.** Results by season (injection April–October, withdrawal November–March) and by extreme weeks (|Δ| above the 90th percentile).

**Selection rule: superseded by [docs/contract/EVALUATION_CONTRACT.md](contract/EVALUATION_CONTRACT.md) §5, frozen by commit.** The draft that follows is kept for history. The deployable model is the one with the lowest validation MAE at h = 1 under `observed_plus_normal`. It must also beat `avg5` with a DM p-value below 0.05. h = 2 and h = 4 are reported, not used for selection. A simpler model wins ties within 0.5 Bcf.

**Origin-safety tests (DONE; `tests/test_origin_safety.py`, 3 pass).**
- Perturbing weather on or after the origin leaves `observed_plus_normal` inputs unchanged and changes `oracle` inputs.
- Perturbing storage after an origin's last reported week leaves that origin's forecasts unchanged.

## 5. Preliminary results (validation only, 2020–2023; PRELIMINARY)

**Table 1. Validation MAE (Bcf), 209 target weeks per horizon.** Skill = 1 − MAE / MAE(avg5).

| Model | Information | h = 1 | h = 2 | h = 4 |
|---|---|---|---|---|
| avg5 (baseline) | none | 31.3 | 31.3 | 31.3 |
| seasonal naive | none | 37.6 | 37.6 | 37.6 |
| persistence | none | 32.4 | 42.3 | 58.3 |
| ols | normal | 27.3 | 27.3 | 27.2 |
| ols | observed + normal | 19.1 (skill 0.39) | 27.3 | 27.2 |
| **tvp** | **observed + normal** | **16.1 (skill 0.49)** | 27.9 | 31.0 |
| ols | oracle (scenario) | 18.8 | 18.8 | 18.8 |
| tvp | oracle (scenario) | 16.5 | 18.9 | 22.9 |

**Diebold–Mariano tests on absolute errors, `observed_plus_normal`.**

| Comparison | h = 1 | h = 2 | h = 4 |
|---|---|---|---|
| ols vs avg5 | ols better, p < 0.001 | ols better, p < 0.001 | ols better, p < 0.001 |
| tvp vs avg5 | tvp better, p < 0.001 | tvp better, p = 0.06 | no difference, p = 0.87 |
| tvp vs ols | tvp better, p = 0.01 | no difference, p = 0.70 | ols better, p = 0.006 |

**Table 2. Interval coverage of the models' own Gaussian intervals** (nominal 80 % / 95 %, `observed_plus_normal`).

| Model | h = 1 | h = 2 | h = 4 |
|---|---|---|---|
| ols | 0.75 / 0.93 | 0.63 / 0.78 | 0.63 / 0.78 |
| tvp | 0.78 / 0.90 | 0.62 / 0.78 | 0.66 / 0.85 |

With oracle weather, coverage is 0.74–0.78 / 0.92–0.93 at every horizon. The under-coverage at h ≥ 2 therefore comes from weather uncertainty that the regression intervals leave out. This is the Card 6.1 warning about scenario bands made concrete, and it motivates candidate 3.

**What the preliminary evidence supports.**
1. **h = 1.** Five observed days of gas-weighted weather cut the error of the five-year-average benchmark by about 40 % (ols) to about 50 % (tvp). The DM evidence is strong. The TVP's advantage over the static regression at h = 1 is significant (p = 0.01).
2. **The TVP's gain does not extend to longer horizons.** At h = 4 it is significantly worse than the static regression. This is consistent with its random-walk intercept tracking recent residuals, which helps one week ahead and hurts four weeks ahead. Its benefit is therefore short-memory error correction, not a better weather model.
3. **Weather is the dominant source of skill at h ≥ 2.** A perfect weather forecast would lower MAE from about 27 to about 19 Bcf. Even the oracle leaves about 16–19 Bcf of error in this preliminary run. **[Corrected 2026-12-01]** That is not a floor: it is model-specific (the final `tvp_nl` oracle is 11.64 on test). The earlier sentence about analyst-consensus accuracy had no source and is withdrawn. A public-data model should not be expected to match them; that gap is a result, not a failure.
4. **Figure 3: the HDD coefficient's "drift" is mostly a seasonal oscillation.** It sits around −1.5 to −1.8 Bcf/HDD in winter and around −1.0 to −1.3 in shoulder and summer weeks, where HDD is near zero and the coefficient is weakly identified. There is no clear multi-year trend. **The structural-drift interpretation is therefore not supported yet.** Candidate 4 tests whether a nonlinear static response removes the oscillation.

Figures on disk (validation evidence only):
- `figures/fig1_series.png`: the target and the degree days, with the test period withheld.
- `figures/fig2_validation_mae.png`: Table 1 as bars.
- `figures/fig3_tvp_hdd_path.png`: the filtered HDD coefficient with a 95 % state band. The band covers state uncertainty only.

**Selection history (disclosed for the audit).**
- The model specifications (baselines, ols, tvp, the information sets) were coded before any validation score was seen. **The selection rule in §4 and this document were written about three minutes after the first validation scores, with no git history to prove otherwise (audit check 18).** The rule must be re-frozen across all horizons in a timestamped commit (Card 7.1) before validation is rerun.
- During data loading, the last three weeks of 2026 storage and the spring-2026 regional stocks were printed to the console to diagnose the Pacific discontinuity. These are test-period raw values. They informed only the Pacific reconstruction, a data-handling decision. No model, design or metric choice used them.
- Candidate 4 was added after seeing Figure 3, which is validation-period evidence.

## 5b. Card 7.7 audit of the preliminary results (DONE, 2026-11-30)

Full report: [docs/audit/audit_7.7_preliminary.md](audit/audit_7.7_preliminary.md).
- **What was verified.** An independent sub-agent reproduced every actual, every weather input, every baseline, OLS and TVP forecast, and all 27 MAE cells exactly. It found no look-ahead leakage.
- **Overall result.** Five checks failed. Until they are fixed, **the §5 rankings are not accepted.**

| # | Failed check | Consequence | Fix (status 2026-11-30) |
|---|---|---|---|
| 12 | No error-correcting baseline | Static regression plus a one-week residual correction matches TVP at h = 1 (15.9 vs 16.1, DM p = 0.80). TVP's gain is error correction, not drifting sensitivity. | **DONE:** `ols_ar1`; `arima_fourier` ARIMA(1,0,2) with Fourier terms, order by training AIC |
| 11 | The 5-year average drifts about 1.25 days per year | Calendar-aligned avg5 scores MAE 29.5, not 31.3. Skill and DM figures against avg5 are overstated. | **DONE:** `avg5` aligned by calendar date, with a test; `ols`+`normal` named as a second no-skill reference; `avg5_52` kept for disclosure only |
| 7 | Weather window | On training data a Friday–Thursday window fits better; the target Friday's own HDD carries about zero weight, consistent with a stock measured Friday morning. h = 1 would have 6 observed days. | **DONE:** EIA documentation (9:00 a.m. Friday) and the training-only fit agree on Friday–Thursday |
| 5 | CPC availability and holiday calendar | If Wednesday's CPC data are not available by release, h = 1 MAE rises about 1–1.6 Bcf | **DONE:** official 2025–26 dates plus a tested holiday rule; `lag_days=2` sensitivity built in |
| 17–18 | Process | Test-week statistics leaked into §2 (corrected above). The selection rule was written after the results, with no commit history. | **DONE:** `SealedTestError` guard with a test; Card 7.1 contract committed |

**Is new data needed?** The test period (2024-01-05 → 2026-11-20) has had no forecast or error computed. It can be opened once for the re-frozen specification, with this exposure disclosed. Any claim that a novel model beats the corrected baselines should also be checked on reports released after 2026-11-20. Those weeks are untouched and accrue weekly.

## 5c. Post-freeze validation run under the contract (DONE, 2026-11-30, after commit 90531dd)

`run_validation.py`; outputs in `results/validation_*.csv`; figures regenerated. Validation years only; the test is still
sealed. MAE in Bcf, 209 target weeks per horizon, weather models under `observed_plus_normal`. The MASE scale (training
seasonal-naive MAE) is 40.58 Bcf.

| Model | h = 1 | h = 2 | h = 4 |
|---|---|---|---|
| avg5 (calendar-aligned) | 29.48 | 29.48 | 29.48 |
| arima_fourier (no weather) | 25.42 | 27.07 | 27.07 |
| ols with climatology only | 27.25 | 27.31 | 27.20 |
| ols | 19.08 | 27.31 | 27.20 |
| ols_ar1 | 15.52 | **26.77** | 27.08 |
| ols_nl (novel) | 17.69 | 27.34 | 27.23 |
| tvp (novel) | 15.36 | 27.69 | 30.24 |
| tvp_nl (novel) | **14.09** | 27.82 | 29.25 |

**Selection under contract §5.**

| | h = 1 | h = 2 | h = 4 |
|---|---|---|---|
| Selected | `tvp_nl` | `arima_fourier` (within 0.5 Bcf of `ols_ar1`, and simpler) | `arima_fourier` |
| Is any novel candidate supported? | No. Best non-novel is `ols_ar1`. `tvp_nl` vs `ols_ar1`: DM p = 0.040 raw, **0.080 Holm**. `tvp` p = 0.80; `ols_nl` significantly worse. | No | No |

**Drift claim (contract §5.5).** As written, the criterion is met: `tvp_nl` beats `ols_nl` at h = 1 (14.09 vs 17.69, DM p = 0.0009). But this comparison does not isolate drift. `ols_nl` has no error-correction term, and `tvp_nl` is not significantly better than `ols_ar1` after Holm. **The criterion was badly specified.** An amendment adding `ols_nl_ar1` as the comparator would be post-validation, so it would have to be labelled and confirmed only on the prospective holdout. Until then, report: "the nonlinear TVP is the best validation model at h = 1, but its advantage over error correction alone is not significant."

**Other findings.**
- **Figure 3.** With the nonlinear design, the seasonal swing in the HDD state largely disappears, and the estimated drift variance q_HDD falls from 75 to 34. What remains is a slow move from about −0.3 to −0.6 Bcf/HDD over 2011–2020. **[Corrected 2026-12-01]** Post-test ablation (posthoc/out/ablation.csv) finds no forecast value from weather-coefficient drift: intercept-only drift and a nonlinear regression with error correction match `tvp_nl`. Do not describe this as evidence of drift.
- **Weather beyond one week.** **[Corrected 2026-12-01]** At h ≥ 2 the weather models gain little over the no-weather ARIMA without a weather forecast (`ols_ar1` was in fact lowest at h = 2 on validation, 26.77 vs 27.07; the ARIMA was selected through the tie rule). The perfect-weather scenario (about 17 Bcf for `ols_nl`) is model-specific and shows that a weather forecast could help; it does not show that model structure is irrelevant.
- **Intervals (Gaussian, 80 %).** Coverage is 0.71–0.81 at h = 1 but only 0.52–0.65 at h ≥ 2. This is the case for the conformal methods specified in contract §4, which are not yet implemented.
- **Lag-2 sensitivity.** If weather arrives one day later, h = 1 MAE rises by 1.1–1.7 Bcf for every weather model, and the ranking is unchanged.
- **Release-calendar subgroup.** Holiday-rule weeks are harder for most models (for example `tvp_nl` 22.1 against 13.8 on regular weeks). The rule-dated sample is small, so this is not a conclusion.

**Next.**
1. ~~Implement `split_conformal` and `aci`~~: DONE, see §5d.
2. Decide whether to amend §5.5.
3. Start the prospective holdout (forecasts committed before each Thursday release).
4. Open the test once.

## 5d. Conformal intervals (DONE, 2026-11-30, under contract §4 and Amendment 1, committed f666dba before any interval result)

`natgas/intervals.py` (5 tests), `run_intervals.py`, `results/validation_interval*.csv`, `results/validation_aci_gamma.csv`, Figure 4.
- **Calibration pool.** Up to the 104 most recent reported cases of the same model and horizon, seeded by a warm-up rolling backtest on targets in 2018–2019 (`results/warmup_forecasts.csv`). The warm-up needed CPC weather from 2007, which was fetched; it changes no validation input.
- **Data quality.** No validation case lacked an interval. **Correction (final audit):** the earlier statement that the cap never bound was wrong. The cap bound only for ACI with γ = 0.05, in 27 validation cells (600 cases in total; at most 69 of 209 in one cell), including two selected-γ cells (`ols_ar1` h = 2 at 95 %: 15 cases; `tvp` h = 2 at 95 %: 19), and in 2 test cells (41 cases). It never bound for split conformal. The contract is silent on intervals for a non-weather selection (`arima_fourier` at h = 2, 4); using its Gaussian interval is our reading, not the contract's text.

**Table 3. 80 % interval coverage on validation (209 cases per cell), weather models under `observed_plus_normal`.**

| Method | h = 1 | h = 2 | h = 4 |
|---|---|---|---|
| Gaussian (model SD) | 0.71–0.81 | 0.52–0.65 | 0.58–0.63 |
| Split conformal | 0.79–0.82 | 0.79–0.84 | 0.78–0.84 |
| ACI (best γ) | 0.80–0.82 | 0.79–0.83 | 0.79–0.83 |

**What it shows.**
- **Conformal intervals restore calibration at h ≥ 2.** They also lower the interval score there. For example, `ols` at h = 2 goes from 157.6 to 143.9 at 80 % and from 334.8 to 243.5 at 95 %.
- **ACI adds little over split conformal.** The best γ is usually the smallest on the grid (0.005), so validation shows no regime shift that the adaptive update needs to chase. That is a negative result for the adaptive method, and a valid one.

**Selection (§5.6, 80 % interval score).**
- **h = 1.** The selected point model is `tvp_nl`, and the rule picks its **Gaussian** interval (score 67.6 against 70.9 split and 70.8 ACI) even though it covers only 0.74. The interval score accepts the narrower interval's misses. Coverage against nominal is reported alongside, as Card 7.4 requires, so the under-coverage is not hidden.
- **h = 2 and 4.** The selected point model is `arima_fourier`, which is not a weather model. Contract §4 therefore puts only its Gaussian interval in scope: coverage 0.87 / 0.86, so over-wide, with scores 144.2 / 143.1. As an extension outside the contract's scope, split conformal on the ARIMA would score 140.4 / 141.3 at coverage 0.80 / 0.78. It is reported but not selectable.

## 5e. Final test, opened once (DONE, 2026-11-30)

The test was opened with `run_test.py --open`, whose statistics were committed before it ran (68a8bf8). Targets run from 2024-01-05 to 2026-11-20: 151 weeks per horizon. Full output is in `results/test_*.csv` and `results/test_run_log.txt`. The contract is unchanged.

**Table 4. Test MAE (Bcf).** Weather models use `observed_plus_normal`.

| Model | h = 1 | h = 2 | h = 4 |
|---|---|---|---|
| avg5 (calendar-aligned) | 31.37 | 31.37 | 31.37 |
| arima_fourier (no weather) | 29.70 | 32.62 *(selected)* | 32.83 *(selected)* |
| ols | 19.31 | 33.43 | 33.45 |
| ols_ar1 | 16.41 | 32.72 | 33.41 |
| ols_nl | 16.76 | 32.28 | 32.24 |
| tvp | 16.78 | 32.96 | 37.49 |
| **tvp_nl** | **13.26** *(selected)* | **30.42** | 31.42 |
| *tvp_nl, perfect-weather scenario* | *11.64* | *12.97* | *13.91* |

**What the test supports.**

1. **h = 1: the validation-selected `tvp_nl` beats every other model out of sample.**
   - Against the best non-novel model (`ols_ar1`) it is 3.15 Bcf lower, a 19 % reduction. DM p = 0.0002 (Holm 0.0007); the block-bootstrap 95 % interval of the difference is [−4.88, −1.30].
   - Against the five-year average it is 18.1 Bcf lower, about 58 % (bootstrap [−26.3, −10.8]).
   - **How to phrase it under the contract.** §5.3 required significance on validation first, and validation gave Holm p = 0.080. So the contract's "supported" label is **not** met, and these test results do not change that. The defensible statement is: "selected on validation by the frozen rule, then evaluated once on the pre-registered test, where it beats the strongest baseline significantly". **Correction (final audit):** the test is not "untouched" (contract §8 discloses its exposure; that word is reserved for the prospective holdout). Under §5.4 a claim that was never "supported" has no route to "established". The holdout can add independent evidence, but at the observed spread of loss differences (SD ≈ 10 Bcf) confirming a 3.1 Bcf gain needs about 80 scored weeks. Contract §8 does permit deploying `tvp_nl` at h = 1.
2. **Drift versus error correction (§5.5).** `tvp_nl` beats `ols_nl` (p = 0.0015). Neither half does it alone: `ols_nl` and `tvp` on their own are no better than `ols_ar1` (16.8 against 16.4). **Correction (final audit):** the combination cannot be attributed to drifting coefficients. On validation the auditor fitted a nonlinear regression with a one-week error correction (`ols_nl` + AR(1), not a contract candidate) and it scores 14.32 against `tvp_nl` 14.09 (p = 0.67). A nonlinear response plus error correction explains the gain as well as drift does. The §5.5 flaw stands.
3. **h ≥ 2: no model reliably beats the five-year average without a weather forecast.**
   - The selected `arima_fourier` is 1.25 Bcf (h = 2) and 1.46 Bcf (h = 4) *worse* than `avg5`. Both bootstrap intervals include 0.
   - `tvp_nl` is significantly better than `ols_ar1` at h = 2 on test (Holm p = 0.019). It was worse on validation, so the sign does not replicate, and per §5.4 this is **not** a finding.
   - The perfect-weather scenario puts MAE at about 13–14 Bcf. **[Corrected 2026-12-01]** It is a model-specific realized-weather scenario, not a bound; the value of a real weather forecast was not measured. **Correction (final audit):** model structure also matters. In the same perfect-weather scenario, the h = 4 MAE is 13.9 for `tvp_nl` but 23.1 for `tvp`.
4. **The test period is harder at h ≥ 2.** **[Corrected 2026-12-01]** The regression and ARIMA models rise from about 27 to 32–33 Bcf at h ≥ 2; `tvp_nl` rises 2.2–2.6 and `tvp` 5.3–7.3. The five-year average degrades less (+1.9 Bcf: 29.5 on validation, 31.4 on test). The no-weather models lose their small validation edge.
5. **Intervals.**
   - Conformal coverage holds out of sample: 0.76–0.84 at 80 % and 0.94–0.97 at 95 %, for every weather model and horizon.
   - Gaussian intervals under-cover again at h ≥ 2 (0.52–0.61 at 80 %).
   - The selected intervals: `tvp_nl` Gaussian at h = 1 covers 0.77 / 0.94. `arima_fourier` Gaussian covers 0.85 / 0.89 at h = 2 and 0.81 / 0.89 at h = 4, so under-covers at 95 %.
6. **Stress weeks (January 2024 and January 2025 cold).** At h = 1, `tvp_nl` misses by 26.9 and 37.8 Bcf, against 69.8 and 78.9 for the five-year average. At h ≥ 2 the four tabulated models (`avg5`, `arima_fourier`, `ols_ar1`, `tvp_nl`) miss by 65–93 Bcf in those weeks; others do worse (`tvp` at h = 4: 99.5; persistence and seasonal naive above 100).
7. **Lag-2 sensitivity.** If weather arrives a day later, `tvp_nl` at h = 1 goes from 13.26 to 16.02 Bcf (+2.8, against +1.7 on validation). It stays the best h = 1 model. **[Corrected 2026-12-01]** Realistic NOAA posting is D+2, so lag 2 is the deployable figure; see docs/CLAIMS.md.

**Protocol detail (applies equally to validation and test).** For the first h − 1 targets of each period, `run` refits at its first processed origin, in the preceding December, rather than at the first origin of the calendar year. This affects at most 3 targets per horizon. It is disclosed, not changed.

## 5f. Residual and innovation diagnostics; Figures 5 and 6 (DONE, 2026-11-30)

`run_diagnostics.py` produces `results/diagnostics_out_of_sample.csv`, `results/diagnostics_in_sample.csv`, `figures/fig5_stress_forecasts.png` and `figures/fig6_error_diagnostics.png`. It is a descriptive analysis of saved forecasts and training fits: nothing is selected, and the test is not re-run. Cards 4.1 and 5.1.

**Out-of-sample errors** (`tvp_nl`, `ols_ar1`, `arima_fourier`, `avg5`; validation and test separately).
- **No bias.** At every horizon, |HAC t| ≤ 1.52 for the mean error.
- **Efficient at h = 1.** In the Mincer–Zarnowitz regression the slope is 0.94–1.03 (**[Corrected 2026-12-01]** `avg5` on validation 0.94) and the joint test of (a = 0, b = 1) has p ≥ 0.18 for every model and period. The exception is `tvp_nl` on validation at h = 2 and h = 4, with slope 0.90 / 0.87 and p = 0.041 / 0.006: its longer-horizon forecasts are too extreme. This does not recur on test (p = 0.68 / 0.95).
- **Heavy tails everywhere.** Excess kurtosis is 1.5–5.6 and every Jarque–Bera p is below 0.001. This is why Gaussian intervals misstate the tails, and it supports the conformal intervals (§5d). **[Corrected 2026-12-01]** Conformal coverage guarantees assume exchangeable errors, which time-series errors are not; the intervals are calibrated only marginally (posthoc/out/coverage_by_season.csv).
- **Autocorrelation at h = 1.**
  - `tvp_nl` errors are close to white noise: Ljung–Box p = 0.19 / 0.07 / 0.84 at lags 4 / 13 / 52 on validation, and 0.15 / 0.40 / 0.03 on test.
  - `ols_ar1` keeps some structure (validation lag 13, p = 0.006; test lag 4, p = 0.021).
  - `avg5` errors are strongly autocorrelated (lag 4, p ≤ 0.006), as expected from a forecast that ignores current conditions.
  - **[Corrected 2026-12-01]** Figure 6 shows +0.18 (`tvp_nl`) / +0.16 (`ols_ar1`) at lag 11 and −0.13 / −0.16 at lag 12, with 4 and 5 of 26 lags outside ±1.96/√n against about 1.3 expected by chance. Some autocorrelation remains; it is noted, not interpreted.

**In-sample, training 2010–2019.**
- **TVP innovations are well scaled.** Standardized one-step innovations have variance 0.99 for both TVP models: the predictive variance matches the one-step errors.
- **But they are not white.**
  - `tvp_nl` has Ljung–Box p < 0.001 at lags 13 and 52; `tvp` has p = 0.023 at lag 13 and < 0.001 at lag 52. An annual pattern is left unmodelled, beyond the two Fourier pairs.
  - The ARIMA residuals are white (p = 0.94 / 0.24 / 0.80) but heavy-tailed.
  - The static regression's residuals have lag-1 autocorrelation 0.51. This is what makes the AR(1) error correction worth about 3.6 Bcf at h = 1 on validation (2.9 on test).

**The largest misses (Figure 5 and the forecast table).** Three of the eight largest `tvp_nl` h = 1 errors across validation and test are **Christmas weeks**: weeks ending 2021-12-31 (+66 Bcf), 2022-12-30 (+57) and 2023-12-29 (+60). Each time the forecast called for a far larger withdrawal than EIA reported. **[Corrected 2026-12-01]** That is consistent with an omitted holiday effect (the two test Christmas weeks also show +36 and +45 Bcf; 2022-12-30 is confounded by Winter Storm Elliott), which the weather and Fourier terms do not capture.
- The largest error overall is the week ending 2025-01-10 (−78 Bcf), a cold blast whose origin (the 2025-01-08 holiday-shifted release) had only 5 observed days.
- **Limitation.** There is no holiday-demand term. Adding one now would be a post-test change, so it can be judged only on the prospective holdout.

**Figure 5.** One-week-ahead forecasts against EIA's reported change through four stress windows (Winter Storm Uri and summer 2022 in validation; January 2024 and January 2025 in test), each point from a separate origin. `tvp_nl` follows the cold-snap swings that the five-year average misses entirely. **[Corrected 2026-12-01]** The Gaussian band under-covers mainly in *withdrawal* (winter) weeks, not summer; split conformal over-covers summer and still under-covers winter (posthoc/out/coverage_by_season.csv).

## 6. Outline of the remaining paper sections

The paper follows the course's five required parts.

1. **Research question and evaluation setup.** A short restatement of §1–§4 above: question, data, task, methods, splits, information at the origin, metrics and the frozen selection rule.
2. **Completed experiments and model comparisons.**
   - Table 1, completed with candidates 3–4.
   - Seasonal and extreme-week breakdowns.
   - DM tests.
   - Validation results and the single final-test run kept in separate tables.
   - The contract §7 sensitivity checks only: the lag-2 run (done), `avg5_52` disclosure (done), and a block bootstrap on MAE differences (**[Corrected 2026-12-01]** done: results/test_bootstrap.csv). The refit-cadence and climatology-window checks in an earlier draft are dropped: they are not in the contract (see docs/SCOPE_REVIEW.md).
3. **Principal figures and tables.**
   - Figure 1, the data.
   - Figure 2, MAE by horizon and information set.
   - Figure 3, the TVP coefficient path, before and after the nonlinear design.
   - Figure 4 (DONE), interval coverage against nominal for Gaussian, split-conformal and ACI intervals.
   - Figure 5 (DONE), forecasts around stress periods (Uri, summer 2022, January 2024, January 2025). Figure 6 (DONE), error diagnostics.
   - Table 1, the main comparison; Table 2, intervals; Table 3, conformal coverage; Table 4 (DONE), the test-period results.
   - Each with a caption, units and a one-line reading.
4. **Limitations and response to feedback.**
   - Data and benchmark limits: final-vintage data rather than first prints; holiday release dates; the approximate five-year average; no access to the paid analyst consensus.
   - Model limits: no supply, LNG or power-burn inputs; a CONUS weather aggregate rather than regional weather.
   - A table mapping each reviewer recommendation to the action taken. **Unfinished work is labelled with a completion plan.**
5. **Reproducibility and AI disclosure.**
   - The repository, `python -m natgas.fetch`, `run_validation.py`, `make_figures.py` and the test runner.
   - All data are public domain, so raw files are fetched by script rather than committed.
   - A statement of AI use (below) and what was personally checked.

## 7. Sub-agent orchestration with the ML4TS prompt cards

> **[Corrected 2026-12-01]** This stage table was a plan. What actually ran: the Card 7.7 audit twice (docs/audit/), Card 7.1 (the contract), and the 8-agent audit with a synthesis (docs/audit/multi/). Stages 0–5 and 7–10 were not run as separate card-driven agents; their content was done directly in code (choose_window.py, choose_arima.py, run_validation.py, run_intervals.py, run_diagnostics.py).

Each stage runs as a sub-agent given one card, filled with this project's placeholders. Its output must be a file in `results/` or `docs/audit/` that the next stage can check. Auditors are independent: they get the artifacts and the card, not the author's reasoning.

| Stage | Card(s) | Agent role | Input | Output |
|---|---|---|---|---|
| 0. Leakage review of this plan | 1.3 | Skeptical reviewer | `docs/PLAN.md`, `natgas/info.py` | Leakage findings |
| 1. Visual and structural audit | 2.1, 2.4 | Analyst | Training-period series only | Plots and findings, train period only |
| 2. Decomposition and transformations | 2.2, 2.3 | Analyst | Training period | STL summary; transform choice (Δ has no Box–Cox, since it takes negative values) |
| 3. Dependence and stationarity | 3.1, 3.2, 3.3, 3.5 | Diagnostic analyst | Training Δ and OLS residuals | ACF/PACF and stationarity verdict, which informs candidate 4 and the residual AR term |
| 4. ARIMA/SARIMA baseline | 4.1 | Forecasting analyst | Same cases | One more credible univariate baseline for Table 1 |
| 5. State-space identification | 5.1, 6.1 | Time-series analyst | `natgas/models.py` | TVP and `tvp_nl` fits, convergence, innovations, impulse responses |
| 6. Evaluation contract (freeze) | 7.1 | Evaluation designer | This plan | Frozen contract signed before test |
| 7. Backtest construction check | 7.2 | Validation engineer | `natgas/backtest.py`, forecast table | Origin and refit audit |
| 8. Metric audit | 7.3 | Metric evaluator | Score tables | Metric recomputation |
| 9. Interval evaluation | 7.4 | Probabilistic evaluator | Coverage table, conformal runs | Figure 4, Table 2 |
| 10. Baseline-relative report | 7.6 | Independent reviewer | Frozen workflows | Recommendation |
| 11. End-to-end audit | 7.7 | Audit lead | Everything | Pass/fail audit table, revised conclusion |

Card 7.5 (return, volatility and tail-risk evaluation) applies only if the Henry Hub price extension is pursued.
Cards 1.1, 1.2, 1.4 (opening analysis) and 3.4 (a teaching simulation) are covered by stages 1–3, or not needed.

**Run first (this planning round): DONE.** Stage 11 (Card 7.7) ran on the preliminary outputs; see §5b. **Next:** apply the §5b fixes, then stage 6 (Card 7.1) to freeze the contract in a commit, then stages 1–5 and 7–10, and rerun stage 11 before the test is opened.

## 8. AI disclosure (draft)

Claude (Anthropic), working through Claude Code, did the following:
- located the course materials and extracted the prompt cards;
- wrote the data loaders, backtest, models, tests and figures;
- ran the validation backtest;
- drafted this plan;
- ran sub-agent audits using the course prompt cards.

To be checked personally by the author before submission:
- the EIA and CPC series definitions against the source pages;
- the release-timing assumptions;
- a hand recomputation of several forecast rows and metric contributions;
- the audit findings;
- every claim in §5 against `results/*.csv`.
