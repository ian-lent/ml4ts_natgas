# Card 7.7 end-to-end audit: final evaluation (validation, single test opening, prospective start)

Audit date: 2026-11-30. Auditor role: skeptical forecast-audit lead (ML4TS Prompt Card 7.7), fresh sub-agent.
Object of audit: commits `90531dd` (contract freeze) through `d5e5256` (HEAD); `results/{validation,test,warmup,dryrun}_*`,
`results/prospective/*`, `results/diagnostics_*`, `figures/fig1..fig6`, `natgas/*.py`, `run_*.py`, `choose_*.py`, `tests/`,
the contract with Amendment 1, and the claims in `docs/PLAN.md` §5c–§5f.

**What the auditor did and did not touch.**
- `run_test.py --open` was **not** run, and `natgas.backtest.run(..., unseal=True)` was **not** called.
  `natgas.backtest.run` was called only over validation targets (2020-01-03..2023-12-29) and the 2018–19 warm-up.
- Every test-period number below was recomputed from the saved `results/test_forecasts*.csv` or re-derived by the auditor's
  own code from `data/raw/` (own `xlrd` parse of the EIA R48 file; own `csv` parse of the CPC CONUS rows; own release
  calendar, climatology, Fri..Thu sums, design, OLS, OLS+AR(1), Kalman filter, origin stepping, DM/HLN, Holm, block
  bootstrap and conformal/ACI code). Project code reused: `natgas.models.TVP.fit`, only to obtain the MLE variances
  (q, r) at each refit; `statsmodels` SARIMAX for the ARIMA.
- No project file was edited; this report is the only file written. `pytest` rewrote the pre-existing, git-ignored
  `.pytest_cache/`. Nothing was committed. No network access.
- Scratch scripts (not part of the project; may be wiped):
  `/private/tmp/claude-501/-Users-ianlent-tal-rep/bc2ee21c-c048-4c0d-8ed7-9c9fde9df7bd/scratchpad/final/`
  (`indep.py`, `analysis.py`, `compare.py`, `rows.py`, `extra.py`, `rerun_val.py`).

---

## 1. Pass/fail audit table

Severity: **High** = changes a headline claim or the model ranking. **Medium** = changes interpretation or breaks a
protocol promise without reversing the main direction. **Low** = documentation, reporting or test hygiene.

| # | Check | Result | Severity | Evidence (recomputed) | Affected results | Required correction |
|---|---|---|---|---|---|---|
| 1 | Data lineage (raw → target) and vintage | **PASS** | Low | Own parse of `NW2_EPG0_SWO_R48_BCFw.xls`: all dates Fridays; `actual` matches own `d_l48` on 12,540/12,540 validation and 9,060/9,060 test rows. SHA-256 of all 67 raw files today equals `results/prospective/manifest_2026-11-25.csv` exactly. File mtimes: EIA and CPC 2009–2026 at 16:26–16:28, CPC 2007–08 added 17:28 (warm-up climatology only), so validation, test and prospective all read the same 2009–2026 files. Latest-vintage limitation is stated (contract §1); first-print check still not done. | Vintage caveat on all scores | State the vintage limitation next to Tables 1 and 4 (done in contract); first-print check remains PLANNED. |
| 2 | Split nesting and counts | **PASS** | – | Train 521, validation 209, test 151 weeks; last EIA week 2026-11-20; every `refit_week ≤ last_week < origin`. PLAN §2 statistics now use the 730 pre-test weeks: mean 0.49, SD 97.7, range −359..+132, reproduced exactly. | – | – |
| 3 | Commit order: freeze → validation → amendment → intervals → prospective → test script → test results | **PASS** (local clock) | Low | `90531dd` 17:20:34 (contract + all model code; `models.py` mtime 17:15:56) → `validation_forecasts.csv` mtime 17:22:04, committed `d5aae7f` 17:26:29 → Amendment 1 `f666dba` 17:26:42 → `intervals.py` 17:27:16, interval results 17:29:16, `39c391a` 17:42:44 → prospective issue 17:45:56, `02e382e` 17:46:08 → `run_test.py` 18:09:57, dry run 18:10:00, `68a8bf8` 18:10:06 → `test_forecasts.csv` 18:11:44, lag-2 18:13:14, `a111847` 18:13:54. Run times (98 s, 90 s) match the auditor's own validation rerun (83 s). `run_test.py` is unchanged since `68a8bf8`; §5e of PLAN unchanged since `a111847`. All timestamps are this machine's clock (README says so). | "Opened once" | Push commits to a remote to get outside timestamps (README already notes this). |
| 4 | Post-freeze code change (`02e382e` refactors `backtest.run` into `Forecaster`) | **PASS** | – | The refactored `run` reproduces the committed `validation_forecasts.csv` (12,540 rows) and `warmup_forecasts.csv` (3,120 rows) with max |Δforecast| = 0.0 and max |Δsd| = 0.0. So the test ran on code equivalent to the code that produced the validation selection. | – | – |
| 5 | Release calendar (origins) | **PASS** (mechanics) / **CONDITIONAL** (source) | Low–Med | Own calendar from the contract's rule + the 9 published shifts reproduces every `origin` (validation 212 and test 154 distinct report weeks). Test origins: 142 Thu, 6 Wed, 5 Fri, 1 Mon (2025-12-29). The 2025–26 "official" dates and the pre-2025 holiday rule cannot be checked offline. | `release_source` subgroup; h = 1 days observed in 13 holiday weeks | None beyond keeping the assumption labelled. |
| 6 | Fri..Thu weather window in training rows, target weather, oracle and prospective | **PASS** | – | Own Fri(T−7)..Thu(T−1) sums reproduce every `hdd_in`/`cdd_in` (max diff 8.5e-14) under all three information sets in validation and test, and the oracle sums. Training rows use the same window (`realized_weekly`, offset 1); own OLS fits on own Fri..Thu sums reproduce every OLS/OLS-NL/OLS-AR(1) forecast. `choose_window.py` uses training weeks only. | – | – |
| 7 | Origin safety of the test forecasts | **PASS** | – | `weather_cutoff = origin − 1` on all rows (− 2 in lag-2); `target − last_week = 7h`; h = 1 observed days {6: 139, 7: 6, 5: 6} cases in test; one h = 2 case has 3 observed days (the Monday 2025-12-29 release), which is legitimate. The auditor's engine uses only storage ≤ `last_week`, weather ≤ cutoff and climatology from years before the origin's year, and it reproduces every test forecast (#11), so the saved test forecasts used nothing after their cutoffs. 14/14 tests pass, including TVP and OLS-AR(1) storage perturbation. | – | – |
| 8 | Target alignment and equal comparison cases | **PASS** | – | Every (h, model, info) cell has n = 209 (validation) / 151 (test) with the identical target set per horizon; `error = actual − forecast` exactly. | – | – |
| 9 | Retraining cadence and the disclosed "December refit" | **PASS** (deviation immaterial) | Low | `run` refits at its first processed origin: 2019-12-06 (validation) and 2023-12-08 (test), instead of at the first origin of 2019/2023 followed by weekly updates. Affected cases: h = 2 target 2020-01-03 / 2024-01-05 and h = 4 targets 2020-01-03..01-17 / 2024-01-05..01-19 (4 per period, 0 at h = 1). The auditor recomputed these under the contract cadence: MAE shifts ≤ 0.023 Bcf (largest `arima_fourier` h = 4: −0.017 val, +0.023 test); validation selection, best non-novel (h = 4 `arima_fourier` 27.056 vs `ols_ar1` 27.087 under the contract cadence, 27.072 vs 27.083 as run) and every DM/Holm conclusion unchanged. The prospective module uses the contract cadence. | none materially | Keep the disclosure; optionally fix by stepping from the first origin of the year in `run`. |
| 10 | Credible baselines | **PARTIAL** | **Medium** | The preliminary gap is closed for the linear design: `ols_ar1` (φ from training residuals at each refit) and `arima_fourier` (order by training AIC) are in the frozen set, `avg5` is calendar-aligned. But the same gap recurs for the nonlinear design: there is no `ols_nl` + error-correction comparator. Auditor diagnostic on **validation only** (same cadence, φ from training residuals): `ols_nl`+AR(1) h = 1 MAE **14.32** vs `tvp_nl` **14.09**, DM p = **0.67**; h = 2 26.43 vs 27.82; h = 4 26.96 vs 29.25. | Any attribution of `tvp_nl`'s gain to drifting coefficients (contract §5.5; PLAN §5c, §5e.2) | Do not attribute the gain to drift. If wanted, add `ols_nl_ar1` by a labelled post-test amendment and judge it on the prospective holdout only. |
| 11 | Independent re-derivation of forecasts | **PASS** | – | Own engine reproduces all 12,540 validation rows, all 9,060 test rows, all 4,077 test lag-2 rows (and the validation lag-2 MAEs) and all 45 prospective rows: max |Δforecast| 2.6e-13, |Δsd| 1.4e-14, identical `origin`, `last_week`, `refit_week`, `days_observed`. | – | – |
| 12 | Metric calculations | **PASS** | – | From own actuals: MAE, RMSE, MASE (scale 40.582, training seasonal-naive), skill vs `avg5` match `validation_scores.csv` and `test_scores.csv` in all 60 cells (max diff 7e-15). | – | – |
| 13 | Selection rule §5 applied as written; frozen constants in `run_test.py` | **PASS** | – | Recomputed from `validation_forecasts.csv`: h = 1 lowest `tvp_nl` 14.086, nothing within 0.5 → `tvp_nl`. h = 2 lowest `ols_ar1` 26.770; `arima_fourier` 27.072 ≤ 27.270 → the simplicity order picks `arima_fourier` (tie rule applied correctly). h = 4 lowest `arima_fourier` 27.072 (`ols` 27.198, `ols_ar1` 27.083, `ols_nl` 27.225 within 0.5; `arima_fourier` simplest). Best non-novel: `ols_ar1`, `ols_ar1`, `arima_fourier`. `SELECTED`, `BEST_NON_NOVEL` and `SELECTED_INTERVAL` (gauss ×3) equal `validation_selection.csv` and `validation_interval_selection.csv`. `ols`+`normal` was not in the eligible set; it equals `ols` o+n at h ≥ 2 and is 27.25 at h = 1, so the omission changes nothing. | – | – |
| 14 | Diebold–Mariano (HLN, NW lag max(h−1,1), t(n−1)) and Holm | **PASS** | – | Own DM matches every reported statistic and p-value to 1e-9 (validation and test). Validation h = 1: `tvp_nl` vs `ols_ar1` p = 0.0399, Holm 0.0798 → not supported; one-sided Holm would be 0.060, so the verdict does not hinge on sidedness. Test h = 1: −3.786, p = 0.00022, Holm 0.00066. | – | – |
| 15 | Block bootstrap (§7) | **PASS** | – | Own moving-block bootstrap (8-week blocks, 2,000 draws, seed 20261130, same draw order) reproduces `test_bootstrap.csv` and `dryrun_validation_bootstrap.csv` exactly. A circular-block variant with another seed gives the same conclusions (h = 1 `tvp_nl`−`ols_ar1` [−4.96, −1.50]; h = 2/4 `arima_fourier`−`avg5` intervals include 0). | – | – |
| 16 | Test intervals: calibration = validation + earlier reported test cases; ACI restarts at nominal α | **PASS** | – | Own conformal/ACI code with the pool = 104 most recent cases with target ≤ `last_week`, drawn from validation + test, and α reset to nominal at the first test origin, reproduces all 96 cells of `test_intervals.csv` (max |Δcoverage| = 0, |Δinterval score| = 0). Validation γ choices recomputed from warm-up + validation: 0/36 mismatches. | – | – |
| 17 | Dry run on validation reproduces the validation results | **PASS** (numerically) / **FAIL** (as a safeguard) | Low | `dryrun_validation_scores.csv` = `validation_scores.csv` (60 cells, diff 0); the confirmation p-values and Holm values equal `validation_selection.csv`; the 96 interval cells equal `validation_intervals.csv`. But the only assertion, `set(SELECTED.values()) <= set(conf["model"])`, is true by construction (`confirmation` always adds `SELECTED[h]`), and the dry run never re-applies the §5 rule. The docstring's "must reproduce the validation selection" was never enforced by code. | Process claim in the `run_test.py` docstring | State that the reproduction was checked by hand (or by this audit), not by the script. |
| 18 | Interval reporting | **FAIL** | Low | PLAN §5d: "the cap never bound". False for ACI: the cap bound in 27 validation cells (e.g. `ols_ar1` h = 4 95 % γ = 0.05: 69/209), including two **selected-γ** cells (`ols_ar1` h = 2 95 %: 15; `tvp` h = 2 95 %: 19), and in two test cells (11 and 30 cases). Amendment 1 requires these counts to be reported. Separately, the contract applies interval methods to "every weather model" and is silent on `arima_fourier`, which was selected at h = 2, 4; PLAN's "only its Gaussian interval is in scope" is one reading, not the contract's text. | PLAN §5d; Table 3 notes; selected intervals at h = 2, 4 | Report the capped counts. Say that the contract does not define an interval method for a non-weather selection, and that Gaussian was chosen by interpretation. |
| 19 | Prospective issue (origin 2026-11-25) and `natgas/prospective.py` | **PASS** | Low | Own engine, run on the contract cadence (refit at the first 2026 origin = week 2026-01-02, released 2026-01-08; filter weekly to 2026-11-20), reproduces all 45 issued rows (max diff 1.1e-13). Weather cutoff Tue 2026-11-24; h = 1 target 2026-11-27 has 5 observed days (Fri 11-20..Tue 11-24: 14, 15, 16, 19, 25 HDD) + climatology for Wed–Thu (21.99, 22.28) → 133.27; h = 2, 4 have 0. Raw-file hashes match the manifest. Committed 17:46 on 11-30, before the first target's release (12-03). Issued 5 days after its origin with weather to 11-28 on file (disclosed); the code ignores it, but CPC values for 11-20..11-24 are the 11-30 vintage, not the 11-25 one. `tests/test_prospective.py` checks only one mid-year validation origin, where `run` and `issue` coincide by construction; it checks forecasts but not `sd`, not the `normal` set, not a holiday or January origin. | – | Add a January origin and a holiday-shifted origin to `test_prospective.py`; issue on the release day in future. |
| 20 | Test and prospective contamination; selection history | **PASS** (no contamination found) | Low | No committed file before `a111847` contains a test-period forecast or error. The prospective issue (`02e382e`) stepped models through 2026 data before the test was opened, but it computes no test error. The novel models were designed on validation evidence and the contract was written after the preliminary validation scores (both disclosed in contract §8). Post-test work (`4d7c87a`, diagnostics) is descriptive and labelled; no code changed after `02e382e`. The holdout has 0 scored weeks. | – | – |
| 21 | Accuracy of the written claims (PLAN §5c–5f, SCOPE_REVIEW) | **FAIL** | **Medium** | See §4. Overstatements: "untouched test" (contract §8 lists test exposure; §6 reserves "untouched" for the prospective holdout); "'established' only if the prospective holdout agrees" (under §5.4 a claim that was never "supported" has no path to "established"); "only the combination of a nonlinear weather response with drifting coefficients is better" (check 10); "model structure is not [the missing input]" (the same oracle table shows structure moves h = 4 oracle MAE from 13.9 to 23.1); "the five-year average does not degrade" (+1.9 Bcf); "every model misses by 65–93 Bcf" (only the four tabulated models; `tvp` h = 4 is 99.5, persistence and snaive exceed 100); "the cap never bound" (check 18). SCOPE_REVIEW calls the result "validation-supported only at h = 1", which contradicts the §5.3 outcome. | PLAN §5d, §5e.1–5e.6; SCOPE_REVIEW | Reword as in §4 below. |
| 22 | Stale documentation | **FAIL** | Low | `natgas/models.py` header says `avg5` is "approximated by stepping back 52 weeks"; the code uses calendar-aligned weeks. PLAN §3 says the same. PLAN §1 still says "taken as Thursday t+6 days" and "five of the target week's seven days" (now 6 on regular weeks). | Reader confusion only | Update the docstring and PLAN §1/§3. |
| 23 | CPC next-morning availability (lag-2 sensitivity) | **CONDITIONAL** | Medium | Unverifiable offline. The lag-2 run reproduces: h = 1 MAE rises by 1.1–1.7 Bcf on validation and by **2.2–2.9 Bcf on test** (`tvp_nl` 13.26 → 16.02). `tvp_nl` stays best (`ols_ar1` 18.75). | h = 1 magnitudes in Table 4 | Report the lag-2 row next to every h = 1 headline number. |
| 24 | Test suite | **PASS** (coverage gaps) | Low | 14/14 pass in 49 s. Perturbation tests cover OLS-AR(1) and TVP, not `tvp_nl`/`ols_nl`/ARIMA; the auditor's full re-derivation (#11) covers those. | – | Optional: extend the storage-perturbation test to all models. |

**Summary.** 17 pass (several with caveats), 1 partial (#10, Medium), 2 conditional (#5, #23), and 4 fail: #17
(Low, process), #18 (Low), #21 (**Medium**, wording of the claims), #22 (Low). No look-ahead, no unequal cases, no
metric error and no test contamination were found. Every test-period number in `results/` was reproduced exactly from the
raw files. No failed check invalidates a computed number; the failures invalidate wording and interpretation.

---

## 2. Representative rows (recomputed)

Forecasts in Bcf; weather models under `observed_plus_normal` (o+n). `obs` = target-week days observed at the origin.
`hdd_in` = HDD fed to the o+n forecast; `hdd_real` = the auditor's own Fri..Thu sum from the CPC CONUS row. Every value
equals the saved table.

| target | h | origin | src | cutoff | refit | obs | hdd_in | hdd_real | actual | avg5 | persist | arima | ols_ar1 | **tvp_nl** | tvp_nl oracle |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2023-12-29 (Christmas, val) | 1 | 12-28 Thu | reg | 12-27 | 2022-12-30 | 6 | 154.9 | 149.0 | −14 | −92.0 | −87 | −130.7 | −73.7 | **−73.8** | −62.7 |
| **2024-01-12** (cold, test) | 1 | 01-11 Thu | reg | 01-10 | 2023-12-29 | 6 | 205.7 | 204.0 | −154 | −133.0 | −140 | −160.8 | −158.1 | **−164.7** | −161.0 |
| 2024-01-12 | 4 | 2023-12-21 Thu | reg | 12-20 | **2023-12-08** | 0 | 211.3 | 204.0 | −154 | −133.0 | −87 | −165.7 | −161.9 | **−186.7** | −169.4 |
| **2024-01-19** (record, test) | 1 | 01-18 Thu | reg | 01-17 | 2023-12-29 | 6 | 262.1 | 271.0 | **−326** | −137.6 | −154 | −160.0 | −244.9 | **−294.0** | −317.0 |
| 2024-01-19 | 2 | 01-11 Thu | reg | 01-10 | 2023-12-29 | 0 | 205.1 | 271.0 | −326 | −137.6 | −140 | −162.1 | −155.3 | **−165.7** | −323.9 |
| 2024-01-19 | 4 | 2023-12-28 Thu | reg | 12-27 | **2023-12-08** | 0 | 206.7 | 271.0 | −326 | −137.6 | −87 | −169.4 | −155.3 | **−184.6** | −341.4 |
| 2024-01-26 (cold, test) | 1 | 01-25 Thu | reg | 01-24 | 2023-12-29 | 6 | 235.0 | 225.0 | −197 | −197.0 | −326 | −216.2 | −235.2 | **−234.9** | −211.2 |
| **2024-07-26** (summer, test) | 1 | 07-25 Thu | reg | 07-24 | 2023-12-29 | 6 | 0.0 (CDD 72.8) | 0.0 (CDD 72.0) | 18 | 36.4 | 22 | 38.0 | 50.8 | **46.8** | 48.1 |
| 2024-07-26 | 4 | 07-03 **Wed** | rule | 07-02 | 2023-12-29 | 0 | 0.1 (CDD 83.0) | 0.0 (72.0) | 18 | 36.4 | 32 | 43.6 | 35.5 | **24.6** | 42.9 |
| **2024-12-27** (Christmas, test) | 1 | 12-27 **Fri** | rule | 12-26 | 2023-12-29 | **7** | 201.0 | 201.0 | −116 | −108.6 | −93 | −132.8 | −135.6 | **−152.3** | −152.3 |
| 2024-12-27 | 2 | 12-19 Thu | reg | 12-18 | 2023-12-29 | 0 | 185.9 | 201.0 | −116 | −108.6 | −125 | −142.2 | −124.8 | **−144.3** | −173.8 |
| 2025-01-10 (largest miss) | 1 | 01-08 **Wed** | off | 01-07 | 2024-12-27 | **5** | 227.5 | 242.0 | −258 | −131.6 | −40 | −128.1 | −172.3 | **−179.8** | −211.0 |
| **2025-07-25** (summer, test) | 1 | 07-24 Thu | off | 07-23 | 2024-12-27 | 6 | 0.0 (CDD 78.0) | 0.0 (CDD 78.0) | 48 | 21.8 | 23 | 38.9 | 37.5 | **46.5** | 46.5 |
| 2025-07-25 | 4 | 07-03 Thu | off | 07-02 | 2024-12-27 | 0 | 0.0 (CDD 84.3) | 0.0 (78.0) | 48 | 21.8 | 55 | 47.7 | 34.0 | **44.6** | 54.9 |
| **2025-12-26** (Christmas, test) | 1 | 12-29 **Mon** | off | 12-28 | 2024-12-27 | **7** | 161.0 | 161.0 | −37 | −118.6 | −168 | −152.7 | −90.4 | **−81.9** | −81.9 |
| 2025-12-26 | 4 | 12-04 Thu | off | 12-03 | 2024-12-27 | 0 | 185.1 | 161.0 | −37 | −118.6 | −11 | −129.8 | −115.0 | **−113.0** | −68.5 |
| **2026-11-27** (prospective) | 1 | 2026-11-25 **Wed** | off | 11-24 | 2026-01-02 | 5 | 133.3 | not scored | – | −34.2 | −24 | −39.5 | −22.5 | **−26.5** | – |

Raw daily HDD behind the rows (Fri..Thu): 2024-01-19 window 29, 33, 41, 44, 44, 42, 38; 2025-01-10 window 30, 33, 33,
35, 37, 37, 37; 2024-12-27 window 27, 31, 33, 30, 28, 27, 25; 2025-12-26 window 25, 26, 26, 25, 21, 19, 19.

`avg5` components (calendar-aligned, own lookup): 2024-01-19 → weeks ending 2023-01-20 (−86), 2022-01-21 (−219),
2021-01-22 (−128), 2020-01-17 (−92), 2019-01-18 (−163) = −137.6. 2024-12-27 → 2023-12-29 (−14), 2022-12-30 (−221),
2021-12-24 (−136), 2020-12-25 (−114), 2019-12-27 (−58) = −108.6. 2025-07-25 → 18, 14, 15, 36, 26 = 21.8.

**Reading the rows.**
- **January 2024 record withdrawal (−326).** At h = 1, six observed days give HDD 262 against a realized 271; the
  shortfall is the Thursday 01-18 climatology fill (~29 against an observed 38). `tvp_nl` misses by 32 Bcf; `ols_ar1` by
  81; `avg5` by 188. At h ≥ 2 the climatology sum (205) is 66 HDD short and every model misses by 140–170 Bcf; the oracle
  (−324 / −341) shows the miss is weather, not structure. The h = 4 rows of 2024-01-12/19 are the "December refit" cases
  (refit 2023-12-08); under the contract cadence `tvp_nl` would have been −187.1 / −185.0 instead of −186.7 / −184.6.
- **Christmas weeks.** Both test Christmas weeks repeat the validation pattern in PLAN §5f: with all 7 days observed
  (the holiday releases on Fri 2024-12-27 and Mon 2025-12-29 come after the whole window), `tvp_nl` still over-predicts
  the withdrawal by 36 and 45 Bcf, and equals its oracle. Weather is not the cause. Of the validation examples, 2022-12-30
  is also Winter Storm Elliott, so the holiday explanation is confounded there.
- **Summer.** HDD is 0 and CDD carries the signal. In 2025-07-25 the observed CDD matched; `tvp_nl` misses by 1.5 Bcf,
  `avg5` by 26.
- **Calendar.** Release-day effects are visible: a Wednesday origin (2025-01-08) gives 5 observed days; Friday and
  Monday holiday origins give 7.

**Metric contributions, h = 1, `tvp_nl` − `ols_ar1` (absolute errors).**
- **Test:** −475 Bcf over 151 weeks (−3.15 per week). By year: 2024 −2.74, 2025 −3.51, 2026 −3.20. `tvp_nl` is better in
  62 % of weeks. The 10 largest gains supply 55 % (2026-01-30 −52, 2024-01-19 −49, 2025-01-24 −32, ...). Excluding the
  test stress weeks, −2.71; excluding the top 5 gains, −2.03. Withdrawal season −4.66, injection −2.18. This is a broad
  gain, not a few-week artefact.
- **Validation:** −300 Bcf over 209 weeks (−1.44). The top 10 supply 77 % (2023-01-06 −37, Uri 2021-02-19 −33, ...);
  excluding the top 5, −0.81. The validation gain was concentrated; the test gain is not.
- **Stress weeks, h = 1 (test).** `ols_nl` (static nonlinear) does better than `tvp_nl` in both cold spells (24.7 vs
  26.9; 31.1 vs 37.8; 3–4 weeks each). The cold-snap gain comes from the nonlinear response, not from drift.

---

## 3. Status of the preliminary audit's failed and partial checks

| Prelim # | Finding | Status now | Evidence |
|---|---|---|---|
| 7 | Weather window Sat..Fri | **FIXED** | `info.WINDOW_END_OFFSET = 1`; Fri(T−7)..Thu(T−1) applied identically to training rows, target weather, oracle and the prospective issue (check 6, every `hdd_in` reproduced). Window chosen on training data (`results/window_choice.csv`: RMSE 20.17 Fri..Thu vs 20.64 Sat..Fri). Docstrings in `data.py`/`info.py` corrected; PLAN §1 still has stale text (#22). |
| 11 | `avg5` 52-week drift | **FIXED** | `same_date_history` (nearest reported week to the same calendar date, ±3 days), tested in `tests/test_origin_safety.py`; components verified by hand above; validation `avg5` MAE 29.48 = the prelim auditor's aligned value. `avg5_52` kept for disclosure and excluded from eligibility. Stale docstring in `models.py` (#22). |
| 12 | No error-correcting baseline (High) | **FIXED for the linear design; RECURS for the nonlinear design** | `ols_ar1` and `arima_fourier` are frozen candidates; linear `tvp` no longer beats `ols_ar1` (validation p = 0.80; test +0.37 Bcf, p = 0.60). But `tvp_nl` has no `ols_nl` + AR(1) comparator: on validation that diagnostic matches it (14.32 vs 14.09, p = 0.67). PLAN §5c/§5e acknowledge the §5.5 flaw (check 10). |
| 17 | Test seal process | **FIXED** (with caveats) | `SealedTestError` guard plus test; PLAN §2 statistics recomputed on 730 pre-test weeks (verified); exposure disclosed in contract §8. Caveats: the `Forecaster` class (used by `prospective.issue`) bypasses the seal by design, and PLAN §5e calls the test "untouched" despite the disclosed exposure (#21). |
| 18 | Selection-rule timing | **FIXED** (verifiable only by local clock) | Rule frozen in `90531dd` for all horizons before the validation run (check 3); Amendment 1 committed before any conformal result; `run_test.py` with every test statistic committed before opening. The novel models' validation-based design history remains disclosed. |
| 5 | CPC availability / holiday calendar (conditional) | **Calendar FIXED; CPC assumption still CONDITIONAL** | Official 2025–26 dates plus rule, recorded per row; lag-2 sensitivity built in and reported (validation +1.1–1.7, test +2.2–2.9 Bcf at h = 1). CPC next-morning posting still unverifiable offline (#23). |
| 1 | Provenance (partial) | **Mostly FIXED** | Repository committed; SHA-256 manifest written by the prospective issue and still matching every raw file; vintage limitation stated. First-print check still PLANNED. |
| 16 | Tests did not cover TVP (partial) | **FIXED** | Storage-perturbation test now runs `OLSAR1` and `TVP`; seal, calendar, `avg5`, interval and prospective tests added (14 pass). `tvp_nl`/`ols_nl`/ARIMA are covered by this audit's re-derivation, not by the suite. |
| 14 | DM caveats (HLN, multiplicity) | **FIXED** | HLN correction, t(n−1) and Holm over the three novel candidates are in the contract and code; recomputed exactly. |
| 15 | Interval score, seasonal coverage (reporting gaps) | **Partly FIXED** | Interval (Winkler) score computed for every method; conformal methods added. Coverage by season is still not reported; the capped counts are mis-reported (#18). |
| 2 | Train count | **FIXED** | 521 in contract and PLAN. |
| 19 | Figures inherit #7, #11 | **FIXED** | Figures regenerated after the fixes; Fig. 5 values match the forecast table (e.g. 2024-01-19 `tvp_nl` −294 vs −326). |

---

## 4. Claims in PLAN §5c–§5f

| Claim | Verdict | Why |
|---|---|---|
| §5c Table (validation MAEs) and selection: `tvp_nl` / `arima_fourier` / `arima_fourier`; no novel candidate supported (Holm 0.080) | **Survives** | Reproduced exactly (checks 12–14). |
| §5c "§5.5 criterion met as written but badly specified" | **Survives, and the auditor's diagnostic shows why** | `ols_nl`+AR(1) matches `tvp_nl` on validation (14.32 vs 14.09, p = 0.67). |
| §5c "At h ≥ 2 no model beats a no-weather ARIMA" | **Imprecise** | `ols_ar1` has lower validation MAE at h = 2 (26.77 vs 27.07), though not significantly. Say "none beats it significantly". |
| §5c Figure 3 "suggestive of real drift" | **Survives as worded** (validation-only, hedged) | No test or prospective evidence speaks to drift (see check 10). |
| §5d conformal coverage restores calibration at h ≥ 2; ACI adds little; h = 1 selected Gaussian | **Survives** | Recomputed (γ choices 0/36 mismatches). |
| §5d "No validation case lacked an interval, and the cap never bound" | **First half survives; second half false** | Cap bound in 27 validation ACI cells, including two selected-γ cells (check 18). |
| §5e Table 4 (all MAEs) | **Survives** | Every cell reproduced from raw data. |
| §5e.1 `tvp_nl` beats `ols_ar1` by 3.15 Bcf (19 %), DM p = 0.0002, Holm 0.0007, bootstrap [−4.88, −1.30]; vs `avg5` −18.1 (58 %) | **Survives** | Reproduced; it was pre-registered in `68a8bf8`; it is broad across years and weeks (§2). Caveat: it is conditional on next-morning CPC data (lag-2: 16.02 vs 18.75, still best). |
| §5e.1 "the contract's 'supported' label is not met, and these test results do not change that" | **Survives: an accurate reading of §5.3–§5.4** | §5.3 is a validation-only gate; §5.4 confirms only claims that were "supported". |
| §5e.1 "selected on validation, then evaluated once on an **untouched** test" | **Overstated** | The test was opened once and is clean of forecast/error exposure, but contract §8 lists test exposure (printed 2026 storage values; earlier descriptive statistics over the test weeks), and §6 reserves "untouched by any selection" for the prospective holdout. Write: "selected on validation, then evaluated once, as pre-registered, on a test period opened only after the freeze". |
| §5e.1 "It is 'established' only if the prospective holdout agrees (§5.4)" | **Misleading** | True only as a necessary condition. Under §5.4, "established" is reserved for a supported-then-confirmed claim. A claim that failed §5.3 has no route to "established" without an amendment, which would make it post-test. Correct phrasing: "deployable under §8 (selected, and its sign held on test); a novelty claim is not available under the frozen contract; the prospective holdout is the only evidence that can strengthen it". |
| §5e.2 `tvp_nl` beats `ols_nl` (p = 0.0015); `ols_nl` and `tvp` alone no better than `ols_ar1` | **Survives numerically** | Reproduced. |
| §5e.2 "Only the combination of a nonlinear weather response with **drifting coefficients** is better" | **Unsupported as an attribution** | `tvp_nl` = nonlinear response + random-walk intercept (error correction) + drifting HDD/CDD. On validation, nonlinear + one-week error correction alone matches it (14.32 vs 14.09, p = 0.67). The sentence that follows in PLAN concedes this; the first sentence should go. |
| §5e.3 selected `arima_fourier` worse than `avg5` at h = 2, 4 (+1.25/+1.46, CIs include 0); `tvp_nl` h = 2 significance is not a finding | **Survives** | Reproduced; correct application of §5.4. |
| §5e.3 "Weather forecasts are the missing input; **model structure is not**" | **Overstated** | Under the same oracle, structure matters: h = 4 oracle MAE ranges from 13.9 (`tvp_nl`) to 23.1 (`tvp`). Say "a weather forecast is the largest missing input". |
| §5e.4 "The five-year average does not degrade (31.4 vs 29.5)" | **Overstated** | It degrades by 1.9 Bcf (+6 %), less than the other models (~+5 Bcf). |
| §5e.5 interval coverage figures | **Survive** | Conformal 0.762–0.841 / 0.940–0.967; Gaussian h ≥ 2 0.52–0.61; selected `tvp_nl` 0.77/0.94; `arima_fourier` 0.85/0.89 and 0.81/0.89. All recomputed. |
| §5e.6 stress weeks: `tvp_nl` 26.9 / 37.8 vs `avg5` 69.8 / 78.9 | **Survives** | Recomputed. Note that `ols_nl` is lower still (24.7 / 31.1), on 3–4 weeks. |
| §5e.6 "At h ≥ 2 **every model** misses by 65–93 Bcf" | **Overstated** | True for the four tabulated models only; `tvp` h = 4 is 99.5, persistence 109–163, snaive 107–119. |
| §5e.7 lag-2: `tvp_nl` 13.26 → 16.02 (+2.8 vs +1.6 on validation), still best | **Survives** | Reproduced (+2.76 / +1.65). |
| §5e protocol detail (December refit, ≤ 3 targets per horizon) | **Survives; immaterial** | 4 cases per period (1 at h = 2, 3 at h = 4); MAE effect ≤ 0.023 Bcf; no ranking, selection or DM change (check 9). |
| §5f bias, Mincer–Zarnowitz, Ljung–Box, kurtosis | **Survives** (spot-checked `tvp_nl`) | LB p (4, 13, 52): val 0.188 / 0.075 / 0.838, test 0.154 / 0.405 / 0.028; MZ slope 0.97 / 1.01; HAC bias t 0.50 / −0.73, all matching the CSV. |
| §5f three of the eight largest `tvp_nl` h = 1 errors are Christmas weeks; largest is 2025-01-10 (−78, 5 observed days) | **Survives** | Ranks 3, 4, 6 of the top 8; the two test Christmas weeks show the same sign (+36, +45). The 2022-12-30 case is confounded with Elliott. |
| SCOPE_REVIEW "validation-supported only at h = 1" | **Wrong** | Under §5.3 nothing was supported at any horizon. |

---

## 5. Results invalidated or qualified

| Result | Failed check | Status |
|---|---|---|
| Any statement that drifting coefficients explain `tvp_nl`'s gain (PLAN §5e.2 first sentence; §5.5 reading) | #10 | **Unsupported.** Nonlinear response + error correction matches it on validation. |
| "Untouched test", and the implied route to "established" | #21 | **Reword.** The numbers stand; the evidential label changes. |
| PLAN §5d "cap never bound" | #18 | **Incorrect**; counts must be reported. |
| PLAN §5e.3 "model structure is not", §5e.4 "does not degrade", §5e.6 "every model" | #21 | **Reword.** |
| Validation and test MAE/RMSE/MASE/skill, DM/Holm, bootstrap, all interval metrics, lag-2, subgroups | – | **Survive** (reproduced exactly from raw data). |
| Selection and the frozen constants in `run_test.py` | – | **Survive.** |
| Prospective issue 2026-11-25 | – | **Survives** (reproduced; protocol-faithful; committed before release). |

---

## 6. Revised conclusion

1. **Mechanics are sound and the test was used as pre-registered.** Every forecast in the validation, test, lag-2 and
   prospective tables was reproduced from the raw files by independent code, with no look-ahead, equal case sets, correct
   metrics, and DM/Holm/bootstrap/conformal statistics exactly as specified in `run_test.py` before the test was opened.
   The post-freeze backtest refactor is output-identical. The "December refit" deviation is real but immaterial.
2. **h = 1.**
   - `tvp_nl` was selected by the frozen rule and holds its sign on test against the strongest non-novel model and
     against the industry reference: −3.15 Bcf vs `ols_ar1` (HLN-DM p = 0.0002, bootstrap [−4.9, −1.3], better in
     every test year and in 62 % of weeks) and −18.1 Bcf vs `avg5`. Under contract §8 that **permits deployment at
     h = 1**, conditional on CPC posting each day's degree days by the next release morning. With a two-day lag it is
     still best: 16.0 vs 18.8.
   - It is **not** a supported, confirmed or established novelty claim under §5.3–§5.4, and nothing in the frozen contract
     can make it one.
   - What produces the gain is unresolved. A static nonlinear regression with one-week error correction matches it on
     validation. "Drifting weather sensitivity" should not be claimed.
3. **h = 2 and h = 4.** The selected no-weather ARIMA does **not** hold its sign against the five-year average on test
   (+1.25 and +1.46 Bcf, CIs include 0), so the §8 deployment condition is not met there.
   - **The baseline remains competitive.** `avg5` is the lowest-MAE eligible forecast at h = 4 on test (31.37, against
     `tvp_nl` 31.42) and is within 1 Bcf of the best at h = 2. No model reliably beats it without a weather forecast.
   - At h = 1, every weather model beats `avg5` decisively, so the baseline is not competitive there.
4. **Intervals.** At h = 1 the selected interval is `tvp_nl`'s Gaussian. It has the lowest interval score but
   under-covers (0.77 at 80 %). At h ≥ 2 the selected ARIMA Gaussian under-covers at 95 % (0.89). Conformal intervals keep
   nominal coverage out of sample for every weather model. The interval scope for a non-weather selection is undefined in
   the contract.
5. **Are new untouched data required?** The test is spent: it was opened once and must not be reopened. Its pre-registered
   h = 1 result stands as one out-of-sample check.
   - **Yes**, new data are required for:
     - any novelty or mechanism claim (drift versus error correction);
     - any post-test change (a holiday-demand term, an `ols_nl_ar1` comparator added by a labelled amendment);
     - upgrading the h = 1 evidence beyond "selected and held on test".
   - Only the prospective holdout qualifies, and it has **0 scored weeks**.
   - Power: the test's paired loss differential has SD ≈ 10 Bcf. Detecting the test-sized gain (3.1 Bcf) at 5 % with 80 %
     power needs about 80 prospective weeks; the validation-sized gain (1.4 Bcf) needs about 390. A single winter will
     not decide it, and the paper should say so.

### Required corrections, in order
1. Reword PLAN §5e.1 ("untouched", "established"), §5e.2 (drop the drift attribution), §5e.3, §5e.4 and §5e.6, and
   SCOPE_REVIEW's "validation-supported", as in §4.
2. Report the conformal cap counts (validation and test), and state that the contract leaves the interval method for a
   non-weather selection undefined.
3. Put the lag-2 number beside every h = 1 headline figure.
4. Fix the stale `avg5` docstring in `models.py`, and PLAN §1/§3.
5. Record in the selection history that the `run_test.py` dry-run check is vacuous; the reproduction was verified by
   this audit.
6. Optional: add January and holiday origins to `tests/test_prospective.py`; issue prospective forecasts on release day.

---

## 7. Selection-history addendum (looks taken by this audit)

These are additional looks at data and must be disclosed. None is proposed as a candidate.
- **Validation only:** `ols_nl` + AR(1) residual correction at h = 1, 2, 4, with DM tests against `tvp_nl` and `ols_ar1`.
- **Test period (post-test, already-opened data):**
  - full independent re-derivation of every saved test forecast (identical values);
  - counterfactual forecasts under the contract refit cadence for the 4 "December refit" cases (h = 2 2024-01-05;
    h = 4 2024-01-05, 01-12, 01-19);
  - a circular-block bootstrap with a second seed;
  - per-week metric contributions and stress-week MAEs for all eligible models;
  - spot checks of the §5f diagnostics.
- **Prospective:** the 2026-11-25 issue was reproduced. Only weather on or before its cutoff (2026-11-24) was inspected.
  No storage value after 2026-11-20 exists on disk, and none was viewed.
