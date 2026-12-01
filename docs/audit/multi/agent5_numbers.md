# Agent 5 — Results and numerical verification audit (2026-12-01)

Agent id: agent5. Scope: every important number in docs/PLAN.md (§2, §5c–§5f), docs/SCOPE_REVIEW.md, README.md,
docs/guide/guide.html (rendered text of the PDF; template guide_template.html + audit_section.html), and factual statements in
docs/contract/EVALUATION_CONTRACT.md. Nothing in the project was edited; the test was not reopened. Scratch scripts are in
`/private/tmp/claude-501/-Users-ianlent-tal-rep/bc2ee21c-c048-4c0d-8ed7-9c9fde9df7bd/scratchpad/multi/agent5/`
(`data_facts.py`, `fc.py`, `iv.py`, `iv2.py`, `olsnlar1.py`).

## Method

1. **Raw data.** Re-read the EIA `.xls` files and CPC text files through `natgas.data` and with my own pandas code: counts,
   moments, regional sums, the release rule, the worked-example weather.
2. **Forecast tables.** Recomputed every MAE in `results/validation_scores.csv` and `results/test_scores.csv` from
   `results/validation_forecasts.csv` / `results/test_forecasts.csv` (max |difference| = 0.0 in all 120 cells). Checked
   `error == actual − forecast` on every row of the validation, test, lag-2 and warm-up tables (max difference 0.0). Re-ran HLN-DM
   (`natgas.backtest.dm_test`) on the saved errors, along with loss-differential SDs, per-year gains, top-k concentration, top misses,
   ACFs and seasonal interval coverage.
3. **Intervals.** Derived ranges, caps and γ choices from `validation_intervals.csv`, `validation_aci_gamma.csv`,
   `test_intervals.csv` and `validation_interval_rows.csv`. Test Gaussian coverage by season came from `forecast ± 1.2816·sd`.
4. **One rerun on validation only** (allowed by the brief): `natgas.backtest.run(2020-01-03..2023-12-29)` with an
   `ols_nl + AR(1)` class, to check the final audit's 14.32 / p = 0.67 diagnostic.
5. **Figures.** Viewed figures/fig1–fig6 and the guide figures g_val_vs_test, g_info_ladder, g_forest and g_test_coverage, and
   compared them with the tables and captions.
6. **Tests.** `.venv/bin/python -W ignore -m pytest -q tests` → `14 passed in 84.29s`.

Status key: **V** = Verified (recomputed or exact source cell), **P** = Partially verified (number right, but the wording,
period or rounding is off), **U** = Unverified (cannot be recomputed offline or without a forbidden rerun), **I** = Incorrect.

## Headline verdict

**Every headline number reproduces exactly.** That covers all MAE tables, the selection, every DM/Holm p-value, both bootstrap tables,
the interval tables, the prospective issue, and the hand calculation in the worked example. The recomputed loss-differential
statistics behind "SD ≈ 10", "about 80 weeks", "every test year" and "62 % of weeks" also match. Validation and test
attribution is correct everywhere I checked. The 58 % and 19 % figures are correctly used relative reductions, not
percentage points.

The errors are in **descriptive prose and hard-coded ranges**, not in computed results. Five matter for the paper:

- **"2–6 Bcf" is wrong.** The real range is 2.2–7.3.
- **The Figure 5 claim about where the Gaussian band under-covers is the reverse of the data.** It under-covers in winter,
  and conformal intervals do too.
- **The cold-snap stress table leaves out that `ols_nl` beat `tvp_nl` in both test cold spells.**
- **"Lag-2 ranking unchanged" is false on the test.**
- **The guide says every number is read from the result files, which is false.** Many numbers are typed into the template,
  including the wrong "2–6".

## Claim-to-evidence table

Abbreviations: G = guide (section/table number as rendered); GT = guide_template.html line; P = docs/PLAN.md line.
val = validation 2020–2023 (209/horizon), test = 2024-01-05..2026-11-20 (151/horizon).

| # | Source | Claim | Evidence / recomputation | Status |
|---|---|---|---|---|
| C1 | P:54 | Target through validation: 730 wks, mean 0.49, SD 97.7, range −359..+132 | Own computation from load_storage: n=730, mean 0.492, SD 97.653, min −359, max 132 | V |
| C2 | P:48 | Storage 2010-01-01→2026-11-20, 882 weeks | Raw R48 xls: 882 rows, 0 NaN; target series 881 (G §1 "881 weeks") | V |
| C3 | P:49 | CPC daily 2009-01-01 → 2026-11-28 | load_weather: 2007-01-01 → 2026-11-28 (60 CPC files from 2007); G Table 2 correctly says 2007 | I (stale) |
| C4 | P:55, G §3.2 | Regions sum to L48 within ±2 Bcf; Pacific implied for 29 weeks | L48 − Σ5 regions before the implied period: min −2.0, max +2.0; implied 2026-05-08..2026-11-20 = 29 weeks | V |
| C5 | P:57, G T1 | RMSE 20.17 Fri–Thu vs 20.64 Sat–Fri vs 22.69 Thu–Wed; BIC; HDD coef | results/window_choice.csv: 20.165/20.641/22.687; BIC 3173.9/3198.2/3296.7; −1.590/−1.574/−1.531 | V |
| C6 | P:93–95, contract §3, G §7.1 | Splits 521 / 209 / 151 | Counted Fridays in d_l48: 521, 209, 151 | V |
| C7 | P:183, G §7.2 | MASE scale 40.58 Bcf | Training 52-week seasonal-naive MAE = 40.582 (469 weeks) | V |
| C8 | G T5 | ARIMA AIC/BIC top 6; ADF p≈0; KPSS p = 0.10 | arima_choice.csv matches; own ADF p = 4.2e−12; KPSS returns 0.10 with "actual p-value is greater" warning | P (KPSS is a lower bound, ≥ 0.10) |
| C9 | G §5.1, G T9 | avg5 fix moved val MAE 31.28 → 29.48 | validation_scores: avg5_52 31.2823, avg5 29.4756 | V |
| C10 | G §5.1, T9 | 52-week steps drift 1.24 d/yr, ~6 days over 5 years | 365.24 − 364 = 1.24; ×5 = 6.2 | V |
| C11 | G §5.3, P:297 | Static-regression training residual lag-1 autocorrelation 0.51 | Own OLS fit 2010–2019: acf₁ = 0.510, φ = 0.510 | V |
| C12 | P:297 | AR(1) correction "worth roughly 3.5 Bcf at h = 1" | val ols − ols_ar1 = 19.08 − 15.52 = 3.56; test 19.31 − 16.41 = 2.90 | P (validation-only figure) |
| C13 | G §6 | EIA reported −326 for 2024-01-19, "one of the largest withdrawals on record" | d_l48[2024-01-19] = −326; 4th largest withdrawal 2010–2026 (−359 ×2, −338) | V |
| C14 | G T6 | Observed HDD 29,33,41,44,44,42,38 | CPC via load_weather, 2024-01-12..18: identical | V |
| C15 | G §6 | HDD inputs 262.1 / 205.1 / 271.0 | test_forecasts hdd_in 262.100 / 205.093 / 271.000; 233 + 29.1 = 262.1 | V |
| C16 | G T7 | β, x, and sum −241.687 = saved value | Own OLS on 730 weeks reproduces β to 4 dp (181.7516, −159.5586, …); products sum to −241.687; saved −241.687 | V |
| C17 | G T8 | All 20 forecasts, SDs, days and HDD for the example | test_forecasts rows 200–219: identical | V |
| C18 | G §2.2, contract §2 | Holiday rule reproduces every regular EIA 2025–26 shift; 2 irregular exceptions | Rule applied to 2024-12-27..2026-11-20 differs from OFFICIAL_RELEASES only at 2025-01-03 (mourning) and 2025-12-19 (Mon 12-29). Checked against the code's dict; the dict against EIA's site is not checkable offline | V (internally) / U (vs EIA) |
| C19 | G checklist #7 | days_observed "6 on regular Thursdays at h = 1, 5 on Wednesday releases, 0 at h ≥ 2" | Thu → 6, Wed → 5 confirmed; but Friday/Monday origins give 7 at h = 1 (val 3 targets, test 6), and test origin Mon 2025-12-29, h = 2 (target 2026-01-02) has 3 observed days | P |
| C20 | P:25 | h = 1 has 6 of 7 days on a Thursday release, 5 on a Wednesday | as C19 | V |
| C21 | P:185–194 (§5c table) | All 24 validation MAE cells | validation_scores.csv and own recomputation from forecasts: all match to 2 dp | V |
| C22 | G T11 | Validation MAE + MASE incl. reference rows (ols oracle 18.50/18.51/18.52; tvp_nl normal 26.29…; oracle 13.49/15.42/15.97) | validation_scores.csv: all match | V |
| C23 | P:200, G T12 | Selected tvp_nl / arima_fourier (tie) / arima_fourier; tie 27.07 ≤ 26.77 + 0.5 | validation_selection.csv; 27.072 ≤ 27.270 | V |
| C24 | P:201, G T12 | tvp_nl vs ols_ar1 val p 0.040 raw, 0.080 Holm; tvp p 0.80; ols_nl significantly worse | Own dm_test on saved errors: −2.068, p = 0.03988; Holm 0.0798; tvp 0.795; ols_nl DM +2.59, Holm 0.031 | V |
| C25 | G §15 row 11–16 | One-sided Holm 0.060 | 0.0199 × 3 = 0.0598 | V |
| C26 | P:203, G §9 | §5.5: tvp_nl 14.09 vs ols_nl 17.69, DM p = 0.0009 | Own dm_test: −3.375, p = 0.00088 | V |
| C27 | P:263, G T25, G §15 | Auditor's ols_nl + AR(1) on validation: 14.32 vs tvp_nl 14.09, p = 0.67 | Own rerun (natgas.backtest.run on val, OLSNL design + AR(1)): 14.321 vs 14.086, DM p = 0.671 (h = 2: 26.43; h = 4: 26.96) | V |
| C28 | P:206, G Fig 6 | q_HDD 75 → 34, "about half" | figures/fig3 panel titles 75.3 and 33.6 | V |
| C29 | P:207 | ~17 Bcf reachable at h ≥ 2 (ols_nl oracle) | val ols_nl oracle 16.95 / 16.96 | V |
| C30 | P:208, G §11, G headline (GT:119) | Gaussian 80 % coverage 0.71–0.81 at h = 1, 0.52–0.65 at h ≥ 2 | validation_intervals gauss, 5 weather models: h1 0.708–0.809; h2/h4 0.517–0.646 (validation) | V |
| C31 | P:209 | Lag-2 val: h = 1 MAE +1.1–1.7 for every weather model; ranking unchanged | validation_scores_lag2: +1.06 (ols) … +1.65 (tvp_nl); order identical | V |
| C32 | P:210 | Holiday-rule weeks harder for most models; tvp_nl 22.1 vs 13.8 | validation_subgroups: h1 rule > regular for 8 of 9 models (persistence the exception); tvp_nl 22.1 / 13.8; n_rule = 8 | V |
| C33 | P:228–230 (Table 3) | 9 coverage ranges (Gaussian / split / ACI × h) | Recomputed with the selected γ (validation_aci_gamma): split 0.794–0.823, 0.794–0.837, 0.785–0.842; ACI 0.799–0.823, 0.789–0.833, 0.789–0.828; Gaussian h4 0.584–0.632 | V |
| C34 | P:233 | ols h = 2 interval score 157.6 → 143.9 (80 %), 334.8 → 243.5 (95 %) | validation_intervals: 157.594 → 143.871; 334.839 → 243.478 | V |
| C35 | P:234, G §11 | Best ACI γ usually the smallest (0.005) | validation_aci_gamma: 0.005 in 29 of 36 cells (0.01: 3; 0.05: 4) | V |
| C36 | P:237, G T20 | h = 1 selects tvp_nl Gaussian, score 67.6 vs 70.9 split vs 70.8 ACI; coverage 0.74 | 67.601 / 70.881 / 70.844; coverage 0.742 | V |
| C37 | P:238 | ARIMA Gaussian cov 0.87 / 0.86, score 144.2 / 143.1; split 140.4 / 141.3 at coverage "0.80 / 0.79" | validation_interval_selection: split coverage h4 = 0.7847 → **0.78** (G T20 correctly shows 0.78) | P (rounding) |
| C38 | P:222, G §7.5 | Cap bound for ACI γ = 0.05 in 27 val cells (600 cases, max 69/209), 2 selected cells (15, 19), 2 test cells (41); never for split | validation_intervals capped > 0: 27 cells, Σ = 600, max 69 (ols_ar1 h4 95 %); aci_gamma 15 + 19; test 11 + 30 = 41; split never capped | V |
| C39 | P:222 | No validation case lacked an interval | `missing` = 0 in every validation and test interval cell | V |
| C40 | G T18, T19 | Coverage by model × h × method (val and test) | validation_intervals + aci_gamma; test_intervals: all 60 cells match to 2 dp | V |
| C41 | G T15, Fig 12 | Bootstrap differences and CIs (val and test) | dryrun_validation_bootstrap.csv and test_bootstrap.csv: all match (CSV only; I did not rerun the bootstrap) | V (vs CSV) |
| C42 | G Fig 12 caption | At h = 1 both intervals exclude 0 in both periods; at h = 2, 4 every test interval vs avg5 includes 0 | val [−20.31, −9.24], [−2.83, −0.23]; test [−26.26, −10.75], [−4.88, −1.30]; test h2/h4 vs avg5 [−1.34, 4.35], [−0.98, 4.44] | V |
| C43 | P:246–255 (Table 4), G T13 | All test MAE cells incl. references and MASE | test_scores.csv and own recomputation: all match | V |
| C44 | G headline, P:259 | tvp_nl test MAE 13.26 on 151 cases | 13.2648, n = 151 | V |
| C45 | G headline, P:261 | "About 58 % below" avg5 (31.37) | 1 − 13.265 / 31.371 = 0.577 (relative reduction; correct use) | V |
| C46 | G headline, P:260 | "19 % below" ols_ar1 (16.41); 3.15 Bcf lower | 3.147 / 16.412 = 19.2 %; diff −3.147 | V |
| C47 | G headline, P:260 | DM p = 0.0002 (Holm 0.0007) | Own dm_test: −3.786, p = 0.000221; Holm 0.00066. The guide headline gives the raw p only | V |
| C48 | P:260–261 | Bootstrap [−4.88, −1.30]; vs avg5 −18.1 [−26.3, −10.8] | test_bootstrap.csv: −4.877, −1.299; −18.106 [−26.262, −10.753] | V |
| C49 | P:262, G §14, G §15 | Paired loss difference SD ≈ 10 Bcf | SD of abs(e_tvp_nl) − abs(e_ols_ar1): test 10.11, val 10.69 | V |
| C50 | P:262, G headline, G §14 | Confirming 3.1 Bcf needs ~80 scored weeks | (2.8 · 10.11 / 3.147)² = 81: 80 % power, two-sided 5 %, i.i.d. weeks. None of these assumptions is stated | P |
| C51 | G §14 | Validation-sized 1.4 Bcf gain needs ~390 weeks | (2.8 · 10.11 / 1.437)² = 388 with the test SD; with the validation SD (10.69) it is 434 | P (mixed periods; assumptions unstated) |
| C52 | G T25, G §15 | Gain present in every test year | Mean loss difference: 2024 −2.74 (52 wks), 2025 −3.51 (52), 2026 −3.20 (47) | V |
| C53 | G T25, G §15 | tvp_nl better in 62 % of test weeks | 94 / 151 = 62.3 % (no ties) | V |
| C54 | P:263, G T14 | Test §5.5: tvp_nl vs ols_nl p = 0.0015 | Own dm_test: −3.242, p = 0.00146 | V |
| C55 | P:263 | ols_nl and tvp alone no better than ols_ar1 (16.8 vs 16.4) | 16.762 / 16.782 vs 16.412; p 0.74 / 0.60 | V |
| C56 | P:265, G T25 | Selected ARIMA worse than avg5 by 1.25 (h2) and 1.46 (h4); CIs include 0 | test_bootstrap: 1.247 [−1.34, 4.35]; 1.458 [−0.98, 4.44] | V |
| C57 | P:266 | tvp_nl vs ols_ar1 at h = 2 test Holm 0.019; worse on validation | test_confirmation 0.0189; val 27.82 vs 26.77 | V |
| C58 | P:267, G headline | Perfect weather ≈ 13–14 Bcf; h = 2 → 12.97 | test tvp_nl oracle 11.64 / 12.97 / 13.91 | V |
| C59 | P:267, G headline | Oracle h = 4: tvp_nl 13.9 vs tvp 23.1, "about 9 Bcf" | 13.912 vs 23.140; difference 9.23 | V |
| C60 | P:268 | "Every model's h ≥ 2 MAE rises from about 27 to about 32 Bcf" | val→test: arima 27.07→32.62/32.83; ols 27.31→33.43, 27.20→33.45; ols_ar1 26.77→32.72, 27.08→33.41; ols_nl 27.34→32.28, 27.23→32.24; **tvp 30.24→37.49 (h4); tvp_nl 27.82→30.42, 29.25→31.42**; persistence 42–58→47–65; snaive 37.6→39.1 | P |
| C61 | P:268 | avg5 degrades by only +1.9 (29.5 → 31.4) | 31.371 − 29.476 = 1.895 | V |
| C62 | G Fig 11 caption (GT:429) | At h ≥ 2 every model worse on test "by 2–6 Bcf for the weather and ARIMA models" | Deltas: arima +5.55/+5.76; ols +6.12/+6.25; ols_ar1 +5.95/**+6.33**; ols_nl +4.94/+5.02; tvp +5.27/**+7.25**; tvp_nl +2.59/+2.17 → range **2.2–7.3** | I |
| C63 | G Fig 11 caption | "At h = 1 the ranking is stable, and tvp_nl is best in both periods" | val order: tvp_nl, tvp, ols_ar1, ols_nl, ols; test: tvp_nl, ols_ar1, ols_nl, tvp, ols (tvp falls 2nd → 4th) | P (only the top rank is stable) |
| C64 | P:270, G checklist #11 | Test conformal coverage 0.76–0.84 at 80 % and 0.94–0.97 at 95 %, every weather model and horizon | test_intervals (split + selected ACI): 0.762–0.841; 0.940–0.967 | V |
| C65 | P:271, G Fig 15 | Test Gaussian h ≥ 2: 0.52–0.61 at 80 % | 0.517–0.609 | V |
| C66 | P:272, G T21 | Selected test intervals: tvp_nl 0.77/0.94; ARIMA 0.85/0.89 (h2), 0.81/0.89 (h4) | test_intervals selected rows: 0.768/0.940; 0.848/0.887; 0.808/0.887 | V |
| C67 | P:273, G T16 | h = 1 stress: tvp_nl 26.9 / 37.8 vs avg5 69.8 / 78.9 | test_subgroups: identical. **Not reported: ols_nl 24.7 / 31.1, better than tvp_nl in both cold spells** | V (numbers), selective |
| C68 | P:273 | At h ≥ 2, the four tabulated models miss by 65–93; "others do worse (tvp h4 99.5; persistence and snaive > 100)" | Four models 65.6–92.7 ✓; tvp h4 Jan 2025 99.5 ✓; persistence 109–163, snaive 107.5–119.3 ✓; **but ols 72.3–91.3, ols_nl 72.2–90.8 and tvp (h2: 77.2/92.5; h4 Jan 2024: 80.9) fall inside 65–93** | I ("others do worse") |
| C69 | P:274 | Lag-2: tvp_nl 13.26 → 16.02 (+2.8, against +1.6 on validation) | test +2.76 ✓; val 15.740 − 14.086 = **1.654 → +1.7** | P (rounding) |
| C70 | G T17 text (GT:441), G T25, G §15 | One day later costs 1–3 Bcf at h = 1 (val + test); 2.2–2.9 on test | val 1.06–1.65; test 2.20 (tvp)–2.91 (ols_nl) | V |
| C71 | G T17 text (GT:441) | Lag 2: "The ranking is unchanged" | Test lag 1: tvp_nl 13.26 < ols_ar1 16.41 < **ols_nl 16.76 < tvp 16.78** < ols 19.31; lag 2: tvp_nl 16.02 < ols_ar1 18.75 < **tvp 18.98 < ols_nl 19.67** < ols 21.73. True for validation and for the top rank only | I (for test) |
| C72 | G T25, G §15 | avg5 has the lowest test MAE at h = 4 | 31.371 vs tvp_nl 31.416 (next lowest), margin 0.05 | V |
| C73 | P:283 | "No bias. At every horizon, \|HAC t\| ≤ 1.5" | diagnostics_out_of_sample max \|t\| = 1.524 (test ols_ar1 h1) | P (rounds to 1.5) |
| C74 | P:284 | MZ at h = 1: slope 0.97–1.03 and joint p ≥ 0.18 "for every model and period" | Slopes: val tvp_nl 0.970, ols_ar1 1.001, arima 0.969, **avg5 0.938**; test 1.006–1.027. Joint p min 0.183 ✓ | I (slope range) |
| C75 | P:284 | Exception: tvp_nl val h2/h4 slope 0.90/0.87, p 0.041/0.006; test p 0.68/0.95 | 0.898/0.869; 0.0410/0.0061; 0.684/0.952 | V |
| C76 | P:285 | Excess kurtosis 1.5–5.6; every JB p < 0.001 | 1.463–5.636; max JB p 4.3e−6 | V |
| C77 | P:287 | tvp_nl h1 Ljung–Box val 0.19/0.08/0.84; test 0.15/0.41/0.03 | val 0.188/**0.0748**/0.838; test 0.154/**0.4047**/0.028 → should read 0.07 and 0.40 (G T22 prints 0.075 and 0.405 correctly) | P (rounding) |
| C78 | P:288–289 | ols_ar1 val lag 13 p = 0.006; test lag 4 p = 0.021; avg5 lag 4 p ≤ 0.006 | 0.0057; 0.0213; avg5 0.0057 (val), 0.0031 (test) | V |
| C79 | P:290 | ACF spikes "of about 0.17 at lags 11–12 for both weather models"; "one or two exceedances expected by chance, so noted, not interpreted" | Own ACF on 360 errors (band 0.103): tvp_nl lag 11 **+0.179**, lag 12 **−0.126**, plus lags 1 (−0.114) and 3 (−0.142) → 4 exceedances; ols_ar1 lag 11 +0.163, lag 12 **−0.163**, plus lags 5, 6, 16 → 5 exceedances. Expected by chance about 1.3 of 26 | I |
| C80 | P:293–296, G T23 | In-sample innovation variance 0.99; tvp_nl LB p < 0.001 at lags 13 and 52; tvp 0.023 and < 0.001; ARIMA 0.94/0.24/0.80 | diagnostics_in_sample.csv: 0.994/0.993; 2.4e−4 and 1.4e−6; 0.0227 and 3.1e−5; 0.937/0.239/0.799 | V |
| C81 | P:299–300, G T24 | Eight largest tvp_nl h1 misses; 3 are Christmas weeks (+66, +57, +60); largest −78 (2025-01-10, origin 2025-01-08, 5 days) | Own sort of val + test errors: identical eight rows, days and sources | V (numbers); interpretation see A5-08 |
| C82 | P:303 (Figure 5 text) | "The conformal band is wider than the Gaussian band in summer, which is where the Gaussian band under-covers" | tvp_nl h1 Gaussian 80 % coverage: **injection 0.780 / withdrawal 0.686** (val), **0.826 / 0.678** (test). Split conformal (val): **0.911 / 0.698** | I (reversed) |
| C83 | G Fig 16 caption (GT:471) | 360 cases per model; "little autocorrelation for tvp_nl"; heavy tails for every model | 209 + 151 = 360 ✓; ACF as C79 (4 exceedances) | P |
| C84 | G T26, G §13 | First prospective issue (12 rows); issued 2026-11-30 17:45; 5 observed days at h = 1 | results/prospective/issued_2026-11-25.csv: all 12 forecasts and 80 % bounds match; issued_at 17:45:28; days 5; 45 rows in total | V |
| C85 | G §15 | Final audit reproduced 12,540 / 9,060 / 4,077 / 45 rows; max difference 2.6 × 10⁻¹³ | Row counts verified (60 cells × 209; 60 × 151; 27 × 151; 45). The 2.6e−13 needs an independent engine; traced to audit_7.7_final.md:41 only | V (counts) / U (2.6e−13) |
| C86 | P:276, G §14, G §15 row 9 | December refit affects ≤ 3 targets per horizon, 4 per period, none at h = 1; MAE moves ≤ 0.023 | refit_week < first-of-year: val 2020-01-03 (h4, h2), 01-10 (h4), 01-17 (h4); test likewise → 4, 0 at h1. The ≤ 0.023 figure needs a rerun under the alternative cadence | V (counts) / U (0.023) |
| C87 | G §4, G checklist #1 | 14 tests pass | `pytest -q tests` → 14 passed in 84.29 s | V |
| C88 | G T10 | Commit history and times | `git log` matches all 10 rows | V |
| C89 | G §10 | The dry run on validation reproduced every validation figure | `cmp results/dryrun_validation_scores.csv results/validation_scores.csv` → identical; dryrun confirmation matches validation_selection | V |
| C90 | G intro (GT:75), build_guide.py:6 | "Every number in it is read directly from the committed result files"; "no number in the guide is typed by hand" | Hard-coded in the template: "80 scored weeks" (GT:117, 535), "about 9 Bcf" (118), "52–65 %" (119, 456), "2–6 Bcf" (429), "1–3 Bcf" (441), "0.52–0.61" (453), "62 %" and "2.2–2.9" (499), "14.32"/"0.67" (501), "SD ≈ 10", "390" (535), "p ≈ 0.0002" (537), "1.24" (248, 367), "6.5×10⁻¹³" (216), and all of audit_section.html | I |
| C91 | G T25 (GT:505), P:234 | ACI: "coverage and scores equal to split conformal" / "adds little" | Selected-γ ACI minus split interval score: worse in 24 of 30 val cells (up to +6.2) and 25 of 30 test cells (up to +20.9) | P (ACI is slightly worse, not equal) |
| C92 | G T25 row 1 (GT:497) | h = 1 weather beats avg5: "every weather model; bootstrap intervals exclude zero" | MAEs: every weather model is below avg5 in both periods (max 19.31 vs 29.48 / 31.37). A bootstrap was run only for tvp_nl (vs avg5 and ols_ar1) | P |
| C93 | Contract §1, §7 | No missing L48 values; stress windows Jan 2024 (3 wks) and Jan 2025 (4 wks) | 0 NaN in R48; test_subgroups n = 3 and 4 | V |
| C94 | SCOPE_REVIEW | 9 candidates; prospective 1 issue, 0 scored; Holm p = 0.080; 14 tests | Contract §4 lists 9 eligible candidates; results/prospective holds one issue, no score file; selection 0.0798 | V |
| C95 | G T3, G T9, P:171 | First audit: filter matched to 6.5e−13; ols + AR(1) 15.9 vs TVP 16.1, p = 0.80 | audit_7.7_preliminary.md:41, :45 (pre-fix code, superseded); not recomputed | U (traced to source) |
| C96 | P:268 | Lag-2 / the "no-weather models lose their small validation edge" | ARIMA val h2 27.07 < avg5 29.48; test 32.62 > 31.37 | V |
| C97 | G §2 Fig 2 caption | At origin Thu 2024-01-18, weather known through Wed 17th; h = 1 has 6 observed days | test_forecasts: weather_cutoff 2024-01-17, days_observed 6 | V |
| C98 | G Fig 9 caption (GT:409) | Figure 2 is "Table 11 as bars"; at h = 1 every weather model beats every no-weather model | Ordering ✓ (max weather 19.08 < min no-weather 25.42). But the hatched "Nonlinear, perfect-weather" bar is ols_nl oracle (16.93/16.95/16.96), which is not in Table 11 (Table 11 shows ols and tvp_nl oracle); persistence, snaive and avg5_52 are not plotted | P |
| C99 | P:65, P:82 (§3 definitions) | snaive = "the change 52 weeks earlier"; ols_nl includes "a CDD × summer indicator" | Code: snaive = nearest same calendar date (same_date_history); design() nonlinear columns are HDD², HDD × winter, **CDD²** (contract §4 and guide §5.4 agree with the code) | I (stale) |
| C100 | P:296 | ARIMA residuals white but heavy-tailed | LB 0.94/0.24/0.80; excess kurtosis 3.68 | V |

Tally: **V 71, P 18, I 10, U 1 + 3 partial-U** (C18, C85, C86 are verified in their computable part).
Every **I** is in prose, captions or stale definitions. None is in a results table.

## Findings

`ID | Severity | Domain | Finding | Evidence | Why it matters | Confidence | Recommended fix | Rerun required?`

A5-01 | MEDIUM | Results prose (val vs test) | Guide Figure 11 caption: "At h ≥ 2 every model is worse on test, by 2–6 Bcf for the weather and ARIMA models". The true range is 2.2–7.3 Bcf. PLAN §5e.4 "Every model's h ≥ 2 MAE rises from about 27 to about 32" over-generalises: tvp goes 30.2 → 37.5 at h = 4, tvp_nl 27.8 → 30.4 and 29.2 → 31.4, and persistence and snaive are nowhere near 27 → 32. | C60, C62; test_scores vs validation_scores (tvp h4 37.488 − 30.242 = 7.25; ols_ar1 h4 +6.33; ols h4 +6.25); GT:429; P:268 | This is the period-shift statement the paper will quote, and it is hard-coded (see A5-04), so the build never checked it. | High | "by 2–7 Bcf (2.2 for tvp_nl at h = 4 to 7.3 for tvp at h = 4), against 1.9 for avg5". In PLAN: "the regression and ARIMA models rise from about 27 to 32–33 Bcf; tvp_nl rises less (+2.2 to +2.6), tvp more at h = 4 (+7.3)". | No

A5-02 | MEDIUM | Intervals / interpretation | PLAN §5f (Figure 5 text) says the conformal band is wider than the Gaussian band "in summer, which is where the Gaussian band under-covers". The data show the reverse. The tvp_nl h = 1 Gaussian 80 % band covers 0.78 (val) / 0.83 (test) in injection weeks but only **0.69 / 0.68 in withdrawal weeks**. Split conformal fixes the marginal rate by over-covering summer (0.91) while still under-covering winter (0.70, val). Conditional coverage by season is never reported (the final audit lists "Coverage by season: still not reported"). The headline "calibrated uncertainty is achievable" is therefore true only marginally. | C82; own computation from validation_interval_rows.csv and test_forecasts (±1.2816·sd); P:303 | Card 7.4 asks where coverage fails. The failure is in exactly the weeks that matter (cold snaps), and the only written statement about where it fails is backwards. | High | Replace the sentence. Add a small table of coverage by season (val and test, Gaussian and split conformal), and qualify the conformal claim as marginal coverage that under-covers in winter. | No (descriptive, from saved files)

A5-03 | MEDIUM | Selective reporting (stress) | The stress tables (PLAN §5e.6, guide Table 16, test_run_log) show only avg5, arima, ols_ar1 and tvp_nl. In `results/test_subgroups.csv`, the static **ols_nl beats tvp_nl in both test cold spells at h = 1 (24.7 vs 26.9; 31.1 vs 37.8)**. Plain ols (29.8 / 42.2) does not. The final audit found this (audit_7.7_final.md:118–119), but it was not carried into PLAN or the guide. In addition, "others do worse" at h ≥ 2 is false: ols, ols_nl and tvp sit inside the 65–93 range at h = 2. | C67, C68; test_subgroups.csv h = 1 jan_2024_cold ols_nl 24.66, jan_2025_cold 31.12 | The text implies tvp_nl's cold-snap skill is its own. The evidence says the cold-snap gain comes from the nonlinear response. That bears directly on the (already rejected) drift story and on what the paper should credit. | High | Report the full 9-model stress table, or state "the static nonlinear model ols_nl does better than tvp_nl in both cold spells". Change "others do worse" to "tvp at h = 4 (99.5), persistence and seasonal naive (> 100) do worse; ols, ols_nl and tvp are in the same 65–93 range". | No

A5-04 | MEDIUM | Reproducibility of reported numbers | The guide says "every number in it is read directly from the committed result files when the document is built", and build_guide.py:6 says "no number in the guide is typed by hand". Both are false. Many numbers are literal text in guide_template.html and audit_section.html (list in C90), including the wrong "2–6 Bcf" (A5-01) and other ranges. | `grep` of guide_template.html lines 117–119, 216, 248, 367, 429, 441, 453, 456, 499, 501, 535, 537; audit_section.html | An auditor told that the build guarantees the numbers will not check them, and the one error found sits in exactly that unchecked class. | High | Either compute these ranges as tokens, or reword to "tables and most figures are filled from result files; ranges and summary statements in prose are hand-written and were checked on <date>". | No

A5-05 | MEDIUM | Diagnostics prose | PLAN §5f says ACF spikes of "about 0.17 at lags 11–12 for both weather models … one or two exceedances are expected by chance, so this is noted, not interpreted". The lag-12 spikes are **negative** (tvp_nl −0.126; ols_ar1 −0.163). tvp_nl has **4** exceedances of ±0.103 (lags 1, 3, 11, 12) and ols_ar1 **5** (5, 6, 11, 12, 16), against about 1.3 expected among 26. The guide's Figure 16 caption says "little autocorrelation for tvp_nl". | C79, C83; statsmodels acf on the 360 sorted h = 1 errors per model; figures/fig6 centre panels | The "expected by chance" argument is used to dismiss the evidence. With 4–5 exceedances that argument does not hold, although the Ljung–Box p-values are mostly non-significant. | High | Describe it accurately: "+0.18 at lag 11 and −0.13 to −0.16 at lag 12, plus a few smaller exceedances (4 for tvp_nl, 5 for ols_ar1, against about 1.3 expected); Ljung–Box at 13 is not significant for tvp_nl (val 0.07, test 0.40)". | No

A5-06 | LOW | Diagnostics prose | PLAN §5f says Mincer–Zarnowitz slopes at h = 1 are "0.97–1.03 … for every model and period". avg5 on validation has slope **0.938**. | C74; diagnostics_out_of_sample.csv validation avg5 h1 mz_b 0.9379 | A universal claim that is false. The joint-p part (≥ 0.18) is true. | High | "0.94–1.03 (0.97–1.03 for the three model forecasts)". | No

A5-07 | LOW | Sensitivity prose | Guide Table 17 text says "every weather model loses 1–3 Bcf … The ranking is unchanged". On the test, ols_nl (3rd → 4th) and tvp (4th → 3rd) swap. Only tvp_nl staying first, and the validation ranking, are unchanged. PLAN §5e.7 "+1.6 on validation" should be +1.7 (1.654). | C69, C71; test_scores vs test_scores_lag2 | Another universal statement written from memory, the kind of error the final audit warned about. | High | "tvp_nl stays best in both periods; on test, tvp and ols_nl swap places". Fix +1.6 → +1.7. | No

A5-08 | LOW | Interpretation | The Christmas-week explanation is stated as fact: guide §12 calls it "a systematic holiday drop in industrial and commercial demand". One of the three examples, 2022-12-30, coincides with Winter Storm Elliott (flagged in audit_7.7_final.md:105–107), so it is confounded. Meanwhile the two test Christmas weeks that *support* the explanation, with all 7 days observed (2024-12-27 error +36.3; 2025-12-26 +44.9), are not cited. | C81; own extraction from test_forecasts (tvp_nl, observed_plus_normal, h = 1) | The interpretation outruns the cited evidence, and the strongest evidence is left out. | Medium | "Five of five Christmas weeks in 2021–2025 over-predict the withdrawal (+36 to +66 Bcf), including both test weeks with all seven days observed; 2022-12-30 is confounded by Winter Storm Elliott. Consistent with, not proof of, a holiday demand drop." | No

A5-09 | LOW | Rounding | (a) PLAN §5d: ARIMA split-conformal coverage "0.80 / 0.79" → 0.80 / **0.78** (0.7847; the guide has 0.78). (b) PLAN §5e.7: "+1.6" → +1.7. (c) PLAN §5f Ljung–Box tvp_nl val lag 13 "0.08" → 0.07 (0.0748); test lag 13 "0.41" → 0.40 (0.4047). (d) "\|HAC t\| ≤ 1.5": the maximum is 1.524. (e) "KPSS p = 0.10" is the table bound (p ≥ 0.10). | C37, C69, C77, C73, C8 | PLAN and guide disagree on (a) and (c). | High | Correct as listed. | No

A5-10 | LOW | Negative-result wording | Guide claims ledger: ACI "coverage and scores equal to split conformal". With the selected γ, ACI has a **higher** (worse) 80/95 % interval score than split conformal in 24 of 30 validation cells (up to +6.2) and 25 of 30 test cells (up to +20.9). | C91; validation_aci_gamma vs validation_intervals; test_intervals | The negative result is stronger than written. | High | "ACI is no better, and usually slightly worse, than split conformal." | No

A5-11 | LOW | Setup facts | "0 observed days at h ≥ 2" (guide checklist #7) and "At h ≥ 2 no target-week weather is observed" (PLAN §1) are not strictly true. Test origin Monday 2025-12-29 → h = 2 target 2026-01-02 has 3 observed days. Friday and Monday origins give 7 observed days at h = 1 (val 3 targets, test 6), where the deployable forecast equals the oracle. | C19; test_forecasts days_observed by origin weekday | A minor protocol description gap. An auditor running checklist #7 will see "failures". | High | State: "6 on Thursday releases, 5 on Wednesday, 7 on Friday/Monday releases; 0 at h ≥ 2 except one Monday-release case (3)". | No

A5-12 | LOW | Stale documentation | PLAN §2 gives CPC coverage from 2009-01-01; the data start 2007-01-01. PLAN §3 says snaive is "the change 52 weeks earlier" (the code uses the nearest calendar date) and ols_nl uses "a CDD × summer indicator" (the code, contract and guide use CDD²). PLAN §3 still labels done items PRELIMINARY/PLANNED. | C3, C99; natgas/models.py:43–51; data/raw/cpc | The paper's method section will be drafted from PLAN. | High | Update PLAN §2 and §3 to match the code and contract §4. | No

A5-13 | LOW | Figure–table consistency | Guide Figure 9 is captioned "Table 11 as bars", but figures/fig2 plots the `ols_nl` perfect-weather bar (≈ 17.0), which is not in Table 11 (Table 11 lists `ols` and `tvp_nl` oracle). Persistence, snaive and avg5_52 are omitted. | C98; figures/fig2_validation_mae.png legend | A reader cannot match the hatched bar to any table cell. | High | Say "selected rows of Table 11 plus the ols_nl oracle", or add ols_nl oracle to Table 11. | No (figure relabel only)

A5-14 | LOW | Statistical-power claim | "About 80 scored weeks" and "about 390" reproduce only under unstated assumptions: 80 % power, two-sided 5 %, i.i.d. weekly loss differences, no multiplicity. The 390 mixes the test SD (10.11) with the validation effect (1.437); with the validation SD it is about 434. | C50, C51 | Readers may take these as precise. | High | State the formula and assumptions, e.g. n ≈ (2.8 · SD / Δ)², SD = 10.1 (test); note it ignores autocorrelation. | No

A5-15 | LOW | Omitted results | The write-ups leave out several computed results. (a) Validation stress periods required by contract §7 (Uri, Freeport) exist in `dryrun_validation_subgroups.csv`; for example h = 1 Uri: tvp_nl 24.0, ols_nl 30.8, ols_ar1 39.4, avg5 81.6. (b) Season and extreme-week MAE subgroups are not tabulated anywhere in PLAN or the guide, though SCOPE_REVIEW calls them done. (c) Concentration of the gain: on validation the 10 best weeks supply 77 % of tvp_nl's gain over ols_ar1 (excluding the top 5, −0.80 per week); on test 55 % (−2.03 per week). | dryrun_validation_subgroups.csv; validation_subgroups.csv; own loss-differential sort | Contract §7 says subgroups are "reported". (c) bears on the validation p = 0.080 story. | High | Add a subgroup appendix table, plus one sentence on concentration. | No

A5-16 | LOW | Period and attribution precision | (a) The headline "DM p = 0.0002" is the raw p; the Holm value is 0.0007 (PLAN gives both, the guide headline only the raw). (b) "AR(1) correction worth roughly 3.5 Bcf at h = 1" holds on validation; on test it is 2.9. (c) Claims ledger: "bootstrap intervals exclude zero … every weather model". A bootstrap exists only for tvp_nl. (d) Guide Figure 11 "at h = 1 the ranking is stable": only first place is stable. (e) The "52–65 %" Gaussian headline is validation; test is 52–61 %. | C47, C12, C92, C63, C30/C65 | Each is small, but the paper must distinguish validation from test (requirement 7). | High | Add "(raw; Holm 0.0007)", "(validation; 2.9 on test)", "bootstrap for tvp_nl", "tvp_nl is best in both periods", "(validation)". | No

## Corrections list (ready to apply)

1. Guide Fig 11 caption (GT:429): "by 2–6 Bcf" → "by 2–7 Bcf (2.2 for tvp_nl to 7.3 for tvp at h = 4)".
2. PLAN §5e.4: "Every model's h ≥ 2 MAE rises from about 27 to about 32 Bcf" → "The regression and ARIMA models rise
   from about 27 to 32–33 Bcf; tvp_nl rises 2.2–2.6, tvp 5.3–7.3".
3. PLAN §5f Figure 5 paragraph: delete "which is where the Gaussian band under-covers". Add: "The Gaussian 80 % band covers
   0.78/0.83 (val/test) in injection weeks but 0.69/0.68 in withdrawal weeks. Split conformal over-covers summer (0.91, val)
   and still under-covers winter (0.70)."
4. PLAN §5e.6 / guide Table 16: add ols_nl (24.7, 31.1) and ols (29.8, 42.2) at h = 1, or state that ols_nl beats tvp_nl in
   both cold spells. Change "others do worse" to "tvp at h = 4 (99.5), persistence and seasonal naive (> 100) do worse".
5. Guide Table 17 text (GT:441): "The ranking is unchanged" → "tvp_nl stays best; on test, tvp and ols_nl swap 3rd and 4th".
6. PLAN §5e.7: "+1.6 on validation" → "+1.7".
7. PLAN §5f: "slope is 0.97–1.03" → "0.94–1.03 (avg5 on validation 0.94)".
8. PLAN §5f ACF sentence: "lag 11 +0.18 (tvp_nl) / +0.16 (ols_ar1), lag 12 −0.13 / −0.16; 4 and 5 exceedances of ±1.96/√n
   among 26 lags against about 1.3 expected". Guide Fig 16 caption: drop "little autocorrelation for tvp_nl" or qualify it.
9. PLAN §5f Ljung–Box: "0.19 / 0.08 / 0.84" → "0.19 / 0.07 / 0.84"; "0.15 / 0.41 / 0.03" → "0.15 / 0.40 / 0.03".
   "|HAC t| ≤ 1.5" → "≤ 1.52".
10. PLAN §5d: ARIMA split conformal "0.80 / 0.79" → "0.80 / 0.78".
11. Guide intro (GT:75) and build_guide.py:6: drop "every number … read directly from result files" / "no number typed by hand",
    or tokenise the hard-coded ranges listed in C90.
12. Guide claims ledger, ACI row: "coverage and scores equal to split conformal" → "no better and usually slightly worse
    (interval score higher in 24/30 validation cells)".
13. Guide §12 / PLAN §5f Christmas paragraph: add the two test Christmas weeks (+36, +45; 7 days observed) and the Elliott
    confound for 2022-12-30; soften "systematic" to "consistent with".
14. Guide §14 / PLAN §5e.1 sample size: state n ≈ (2.8·SD/Δ)², SD = 10.1 (test), 80 % power, two-sided 5 %, i.i.d.
15. Guide checklist #7 and PLAN §1: add 7 observed days on Friday/Monday releases and the single h = 2 case with 3.
16. PLAN §2: CPC coverage "2009-01-01" → "2007-01-01". PLAN §3: snaive is "nearest same calendar date one year earlier";
    ols_nl uses "CDD²", not "CDD × summer".
17. Guide Fig 9 caption: name the ols_nl perfect-weather bar, or add that row to Table 11.
18. Guide headline: "Diebold–Mariano p = 0.0002 (Holm 0.0007)". PLAN §5f "3.5 Bcf" → "3.6 on validation, 2.9 on test".
    Claims-ledger row 1: "bootstrap (tvp_nl) excludes zero". Guide "52–65 %" → "52–65 % (validation; 52–61 % on test)".
19. Add the missing subgroup tables (validation stress Uri/Freeport, season, extreme weeks) and the gain-concentration
    sentence (top 10 weeks = 77 % of the validation gain, 55 % of the test gain).

## What could not be verified

- EIA's published 2025–26 release dates against ir.eia.gov (no network). The code's dict is internally consistent with the rule.
- The final audit's max |Δforecast| = 2.6e−13 and the first audit's 6.5e−13 (they need an independent engine; I reproduced the
  MAEs, DM tests, OLS coefficients and the ols_nl + AR(1) diagnostic instead).
- The December-refit MAE shift ≤ 0.023 (it needs a rerun under the alternative cadence; the 4-case count is verified).
- The bootstrap CIs were checked against their CSVs, not re-bootstrapped.
- Paper-only items (NeurIPS page budget, video link, references, reviewer feedback): no manuscript exists.

## Summary

- **Counts by severity:** CRITICAL 0 · HIGH 0 · MEDIUM 5 (A5-01 to A5-05) · LOW 11 (A5-06 to A5-16).
  Claim table: 100 claims, of which 71 Verified, 18 Partially verified, 10 Incorrect and 1 Unverified (plus 3 partly unverifiable).
- **Headline numbers all reproduce exactly**: test tvp_nl 13.26 (58 % below avg5, 19 % below ols_ar1, DM p = 0.00022,
  Holm 0.00066, bootstrap [−4.88, −1.30]); validation selection and Holm 0.080; all MAE tables; interval tables; and the
  "62 % of weeks", "every test year", "SD ≈ 10", "~80 weeks" and 14.32 / p = 0.67 checks.
- **Top findings:**
  - "2–6 Bcf" is wrong (2.2–7.3), and "every model 27 → 32" overgeneralises.
  - The Figure 5 claim on where Gaussian intervals under-cover is reversed, and the winter conditional under-coverage
    (including conformal at 0.70) is omitted.
  - The stress tables omit that ols_nl beats tvp_nl in both test cold spells, and "others do worse" is false.
  - The guide's "every number is read from result files" claim is false.
  - The ACF prose understates the error autocorrelation.
  - Lag-2 "ranking unchanged" is false on the test.
- **Report:** /Users/ianlent/ml4ts_natgas/docs/audit/multi/agent5_numbers.md
