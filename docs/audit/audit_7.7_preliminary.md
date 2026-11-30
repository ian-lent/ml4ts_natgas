# Card 7.7 end-to-end audit: preliminary validation evaluation

Audit date: 2026-11-30. Auditor role: skeptical forecast-audit lead (ML4TS Prompt Card 7.7).
Object of audit: `results/validation_forecasts.csv`, `results/validation_scores.csv`, `results/validation_coverage.csv`,
`figures/fig{1,2,3}*.png`, `natgas/{data,info,models,backtest}.py`, `run_validation.py`, `make_figures.py`,
`tests/test_origin_safety.py`, and `docs/PLAN.md` §1–§5.

**What the auditor did and did not touch.**
- No project file was edited. This report is the only file written.
- No forecast, error, score or model output was computed for any target on or after 2024-01-05. The auditor's own
  storage parser drops every EIA row dated 2024-01-05 or later as it loads, and every script asserts
  `target.max() <= 2023-12-29`. `natgas.backtest.run` was called only over 2021-01-01..2021-03-26, with perturbations
  confined to rows dated 2023 or earlier.
- No network access.
- Independent re-derivations: raw EIA `.xls` read with `xlrd`; CPC files read with the `csv` module (CONUS row); my own
  climatology, weekly sums, baselines, OLS fits, and Kalman filter. The only project code reused is
  `TVP.fit`, to obtain the fitted variances, and `dm_test`, to compare against my own DM.
- The audit's own diagnostics (alternative weather window, 4-day cutoff, calendar-aligned 5-year average, OLS + AR(1)
  residual) are additional looks at validation data. They are listed under selection history (§6) and must be disclosed.
  None of them is proposed as a model to select.
- Scratch scripts: `/private/tmp/claude-501/-Users-ianlent-tal-rep/bc2ee21c-c048-4c0d-8ed7-9c9fde9df7bd/scratchpad/audit/`
  (`indep.py`, `align.py`, `ols_tvp.py`, `tvp_check.py`, `stats.py`, `cutoff.py`, `rows.py`). They are not part of the
  project and may be wiped.

---

## 1. Pass/fail audit table

Severity: **High** = changes a headline claim or the model ranking. **Medium** = changes magnitudes or interpretation, or
breaks a protocol promise, without reversing the main direction. **Low** = documentation or test hygiene.

| # | Check | Result | Severity | Evidence (recomputed) | Affected results | Required correction |
|---|---|---|---|---|---|---|
| 1 | Data lineage: raw files → target | **PASS** (mechanics) / **PARTIAL** (provenance) | Low–Med | I parsed the R48 `.xls` independently; all EIA dates are Fridays; `actual` matches my `d_l48` on 5,643/5,643 rows. Provenance gaps: no checksums or vintage log for `data/raw/` (gitignored, re-fetched 2026-11-30 16:26); the repository has no commits; the target is a final-vintage stock difference, so reclassifications and revisions are folded in (not EIA's first-print net change / implied flow); CPC values are latest vintage too. | All scores (vintage caveat only) | Record a SHA-256 and download time for every raw file. Commit code and results. Add a first-print check, or state the vintage limitation next to Table 1. |
| 2 | Split nesting and counts | **PASS** (one count error) | Low | Train ≤ 2019-12-27 < validation 2020-01-03..2023-12-29 < test 2024-01-05. Every refit trains on weeks ≤ its origin's last week. Train has **521** weeks, not 520 (2016 has 53 Fridays); validation has 209 and test 151. | PLAN §4 table | Fix the train count to 521. |
| 3 | Origin-safe climatology (`info.Climatology`) | **PASS** | – | Uses years `[Y−10, Y−1]` for an origin in year Y, with a circular centred 15-day smooth. My implementation reproduces `hdd_in`/`cdd_in` for all 1,254 `normal` and 1,254 `observed_plus_normal` rows (max abs diff 8.5e-14). | – | – |
| 4 | Information-set mechanics | **PASS** | – | `oracle` sums match my Sat..Fri CPC sums exactly (1,254 rows). A weather bump of +30 HDD on every day from 2021-02-11 leaves 50/50 `observed_plus_normal` rows and 50/50 `normal` rows with cutoff < 2021-02-11 unchanged; 14/50 `oracle` rows change, as they should. | – | – |
| 5 | (a) h = 1 uses only 5 observed days; CPC next-morning availability | **PASS** (mechanics) / **CONDITIONAL** (assumption) | Medium | All 418 h = 1 `observed_plus_normal` rows have `days_observed = 5` (Sat..Wed, cutoff = origin − 1 = Wednesday). All h ≥ 2 rows have 0. The CPC timing assumption cannot be verified offline, and the backtest uses final-vintage CPC values rather than what was posted the next morning. **Sensitivity (4 observed days, cutoff = origin − 2):** h = 1 MAE OLS 19.12 → 20.21, TVP 16.10 → 17.71. **Holiday releases:** the 4 Thanksgiving-week h = 1 cases (targets 2020-11-27, 2021-11-26, 2022-11-25, 2023-11-24) are given one day too much weather, since EIA released on Wednesday those weeks. Per-case error rises 1–4 Bcf at 4 days, worth about +0.06 Bcf on MAE. | h = 1 magnitudes in Table 1 and claim 1 | Keep "CPC posts day D by 10:30 ET on D+1" labelled as an assumption. Report the 4-day sensitivity row next to Table 1. Use EIA's actual release calendar for origins (cheap, and removes the holiday optimism). |
| 6 | Target alignment: forecast for week T compared with `d_l48` at T | **PASS** | – | `target − last_week = 7h` on every row; `origin − last_week = 6 d`; `weather_cutoff = origin − 1 d`; every origin is a Thursday and every target a Friday; `actual` = my `d_l48[target]`. | – | – |
| 7 | Weather window for week T = Saturday..Friday ending T | **FAIL** | Medium | My understanding is that EIA measures stocks as of about 9 a.m. Friday. If so, the net change for week T covers gas days **Fri(T−7)..Thu(T−1)**, not Sat..Fri; confirm this against the EIA-912 instructions, since there was no network in this audit. The training data agree (2010–2019, OLS in-sample): Fri..Thu RMSE 20.16 vs Sat..Fri 20.64, with Wed..Tue 22.7 and Sun..Sat 23.3. In an unrestricted daily-HDD regression, the **target Friday's coefficient is +0.09 (se 0.91) Bcf/HDD**, while the **previous Friday's is −1.75 (se 0.92)**. So the current window drops a relevant day and adds an irrelevant one. Under Fri..Thu alignment, h = 1 has **6** observed days, not 5. Validation effect (OLS, h = 1, diagnostic): o+n 19.12 → 19.04, oracle 18.75 → 18.50. Example: Winter Storm Elliott (target 2022-12-30) has HDD Sat..Fri 229 vs Fri..Thu 251, because the coldest day, Fri 12-23, is excluded. | `oracle` definition and every oracle number; the "floor" in claim 3; the "five of seven days" statement in PLAN §1; the TVP h = 1 `o+n` (16.10) vs `oracle` (16.46) inversion (DM p = 0.58), which this partly explains | Re-align weather to Fri..Thu, or estimate the window on training data and freeze it. Rerun validation. Correct the docstrings in `data.py` and `info.py`. |
| 8 | (b) Could TVP's likelihood, fit or weekly `update` see the target week? | **PASS** | – | (i) Bumping `d_l48` by +1,000 only at the Uri target 2021-02-19 changes **0/27** forecasts and 0/27 `sd` for that target. (ii) Bumping all weeks after 2021-02-05 changes 0/75 TVP rows with `last_week ≤ cut` and 42/42 later rows, as it should. (iii) `kalman` scores each one-step error before the correction step. (iv) My own filter, run with the fitted (q, r), reproduces every TVP forecast and sd (max diff 6.5e-13). | – | Add the TVP case to `tests/` (see #16). |
| 9 | Retraining cadence | **PASS** | – | Refit weeks are 2019-12-06 (2019 origins), 2019-12-27 (first 2020 origin, released 2020-01-02), 2021-01-01, 2021-12-31 and 2022-12-30. OLS forecasts are constant between refits and reproduce to 1.7e-13. TVP variances are frozen within a year while the state is filtered weekly. | – | – |
| 10 | Equal comparison cases | **PASS** | – | Every (h, model, info) cell has n = 209 with identical target sets. The DM inputs are index-aligned (asserted). | – | – |
| 11 | (c) `avg5` alignment and fairness | **FAIL** | Medium | Components match the table (e.g. 2021-02-19: 2020-02-21, 2019-02-22, 2018-02-23, 2017-02-24, 2016-02-26 → −85.6). But the k-th 52-week step lands about 1.25·k days after the calendar date (mean offsets 1.25, 2.5, 3.75, 5.0, 6.25 days for k = 1..5). A calendar-aligned version (nearest reported week to T minus k years) on the same 209 cases has **MAE 29.48, against 31.28**, so the benchmark as implemented is handicapped by 1.8 Bcf. Against the aligned version: TVP h = 1 skill 0.485 → 0.454; OLS 0.389 → 0.351. **TVP h = 2:** −1.60 Bcf, DM p = 0.33 (was p = 0.06). **TVP h = 4:** worse than the baseline by +1.54 Bcf (p = 0.33). **OLS h = 2 / h = 4:** p = 0.027 / 0.017 (were < 0.001). Timing fairness holds: `avg5` uses only weeks ≤ `last_week` and is identical across h. Also, `avg5` is not the strongest no-weather baseline: `ols`/`normal` (27.3) beats it at every h. | `skill_vs_avg5` column; Table 1 skill figures; all DM-vs-`avg5` rows; claim 1 magnitudes; Fig 2 | Implement the 5-year average the way EIA does (confirm the rule from EIA's methodology notes) or align by calendar date, then recompute skill and DM. Keep the 52-week version only as a labelled sensitivity. |
| 12 | Credible baseline set | **FAIL** | **High** (for the TVP claims) | The TVP's h = 1 advantage behaves like short-memory error correction (r ≈ 97–114 Bcf², q_int ≈ 6–7 Bcf² per week). A trivial diagnostic shows this: OLS plus AR(1) on the last in-sample OLS residual, with φ ≈ 0.49–0.51 estimated on the training residuals of each refit, gives **h = 1 MAE 15.93** (TVP 16.10, DM p = 0.80), **h = 2 26.66** (TVP 27.87, p = 0.29) and **h = 4 27.12** (TVP 31.01, TVP worse, p = 0.004). The project's stage-4 SARIMA baseline is also not built. | "TVP is the deployable model"; claim 1 (TVP vs static); the selection-rule outcome | Add an error-correcting baseline (OLS + AR residual, or a regression with ARMA errors) and the planned SARIMA to the comparison before any selection. Pre-register φ estimation on training data only. |
| 13 | Metric calculations (MAE, RMSE, skill) | **PASS** | – | Recomputed from my own actuals: max \|MAE diff\| = 0.0 across all 27 cells. Independent OLS forecasts: `ols` h = 1 o+n 19.119, `ols` h = 2 oracle 18.761, `ols` h = 4 normal 27.235, all equal to the table. Independent TVP filter: `tvp` h = 1 o+n 16.10. The skill formula is correct; it inherits #11. | – | – |
| 14 | (d) Diebold–Mariano implementation | **PASS** (with caveats) | Low | `d = \|e1\| − \|e2\|`; positive statistic means model 1 is worse; Bartlett Newey–West on the demeaned d, divided by n. My implementation matches all 9 reported statistics to 4 decimals (e.g. TVP vs OLS h = 1 −2.577, p = 0.0100; h = 4 +2.727, p = 0.0064). Lag max(h−1, 1) is conservative at h = 1, and results are stable at lag h−1, at lag 8, and with the Harvey–Leybourne–Newbold correction (h = 1 TVP vs OLS p = 0.008 / 0.009 / 0.011). The 9 tests survive Holm at 5% as reported. Caveats: OLS is nested in TVP (q = 0), so DM's N(0,1) reference is approximate under expanding-window estimation (Clark–McCracken). The p-values vs `avg5` inherit #11. | DM table (interpretation only) | Report HLN p-values and a multiplicity note. Describe the TVP-vs-OLS test as conditional on the estimation scheme. |
| 15 | (e) Coverage computed on the same rows as the point scores | **PASS** (reporting gaps) | Low | `coverage()` uses `fc.dropna(subset=["sd"])`, so the same 209 targets per cell as the scores (asserted). My recomputed hit rates equal the table in all 36 cells, and PLAN Table 2 matches. Gaps: (i) the interval (Winkler) score promised in §4 is never computed; my values for the 80% interval at h = 1 o+n are OLS 88.7 and TVP 80.6, and at h = 4 OLS 155.6 and TVP 149.5. (ii) "Under-coverage at h ≥ 2 **therefore** comes from weather uncertainty" is only partly supported: oracle coverage is still below nominal (0.74–0.78 / 0.92–0.93), and TVP h = 1 80% coverage is 0.72 in withdrawal months against 0.81 in injection months (heteroskedasticity). | Table 2 narrative | Add the interval score. Soften "therefore". Report coverage by season. |
| 16 | Origin-safety test suite | **PARTIAL** | Low | 3/3 pass. The storage test runs `models=(OLS,)` only, and OLS forecasts cannot change between refits. Its "later rows change" assertion passes only because of the persistence/snaive/avg5 rows, so TVP's `update` path is untested. | Confidence in TVP safety (restored by #8) | Add TVP to the perturbation test, plus a single-target bump test. |
| 17 | (f) Final-test policy ("test never loaded into scoring") | **FAIL** (process) | Medium | No test-period row exists in any result file (max target 2023-12-29). However: (i) **undisclosed:** PLAN §2's target statistics ("881 weekly changes; mean 0.8 Bcf, SD 98, range −359 to +132") cover all 881 weeks, which is 521 + 209 + **151 test weeks**. Over the 730 pre-test weeks the mean is 0.49, so test weeks moved a published number. (ii) Disclosed: test-period storage values were printed while diagnosing the Pacific series. (iii) There is no code guard: `load_storage()` loads through 2026-11-20, `run()` accepts any `last_target`, and `realized_weekly` is computed over the test weeks. | Integrity of "sealed" | Recompute PLAN §2 statistics on train only (or train + validation), and add the exposure to the selection history. Add a hard guard: refuse to load storage after 2023-12-29 unless an explicit `--open-test` flag is set, and log the date it is first used. |
| 18 | (f) Selection history: timing of the specification and the selection rule | **FAIL** (unverifiable) | Medium–High | File times: code 16:29–16:31; results 16:33:58; **`docs/PLAN.md` 16:36:43**, after the results. `tests/` (16:34) and `make_figures.py` (16:35) are also later. There is no git history to show that §3 or the §4 selection rule existed before the scores. The rule ("lowest MAE at h = 1 under o+n; h = 2, 4 reported, not used") singles out the one cell where TVP wins and excludes the two where it ties or loses. Candidate 4 was designed from Figure 3, which is validation evidence (disclosed). Stage 6 (Card 7.1 freeze) has not run, so nothing is frozen yet. | The selection rule; "specifications were written before any validation score was seen"; any validation-based ranking of candidate 4 | Treat the current rule as post hoc. Freeze a rule (Card 7.1) that covers all horizons, or justify h = 1 on decision grounds written independently of these results, and commit it with a timestamp **before** any further validation runs. Label candidate 4's validation scores as optimistic. |
| 19 | Figures | **PASS** (one caveat) | Low | Fig 1 plots only ≤ 2023-12-29. Fig 2 reads `validation_scores.csv` and its bars match the table. Fig 3 filters 2020–2023 with variances fit on 2010–2019 rather than the backtest's annual refits (stated in its title), and it inherits the Sat..Fri window (#7). | Fig 2 inherits #11; Fig 3 inherits #7 | Regenerate after the #7 and #11 fixes. |

Summary: **12 pass** (some with caveats), **1 partial** (#16), and **5 fail**: #7 weather window (Medium), #11 `avg5`
alignment (Medium), #12 baseline set (**High**), #17 test-seal process (Medium), and #18 selection-rule timing
(Medium–High). Check #5 is conditional. No look-ahead leakage was found in storage, weather, climatology or TVP updating.

---

## 2. Representative rows around several origins (recomputed; validation only)

All forecasts are in Bcf. `o+n` = `observed_plus_normal`, `orc` = `oracle`. `hdd_in` is the target-week HDD fed to the
`o+n` forecast, and `days_obs` counts the target-week days observed at the origin. Rows include Winter Storm Uri
(Feb 2021), two summer weeks, the April 2020 shoulder week, and Winter Storm Elliott (Dec 2022).

| target | h | origin | cutoff | refit | days_obs | hdd_in | actual | avg5 | persistence | ols:o+n | tvp:o+n | ols:orc | tvp:orc |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2020-04-17 | 1 | 2020-04-16 | 2020-04-15 | 2019-12-27 | 5 | 109.3 | 43.0 | 60.8 | 73.0 | 5.0 | 42.8 | -20.7 | 19.2 |
| 2020-04-17 | 2 | 2020-04-09 | 2020-04-08 | 2019-12-27 | 0 | 82.1 | 43.0 | 60.8 | 38.0 | 48.1 | 68.5 | -20.7 | 0.2 |
| 2020-04-17 | 4 | 2020-03-26 | 2020-03-25 | 2019-12-27 | 0 | 82.1 | 43.0 | 60.8 | -29.0 | 48.1 | 54.0 | -20.7 | -20.6 |
| 2021-02-12 | 1 | 2021-02-11 | 2021-02-10 | 2021-01-01 | 5 | 234.2 | -237.0 | -131.6 | -171.0 | -196.2 | -217.4 | -223.4 | -247.3 |
| 2021-02-12 | 2 | 2021-02-04 | 2021-02-03 | 2021-01-01 | 0 | 203.2 | -237.0 | -131.6 | -192.0 | -149.2 | -160.6 | -223.4 | -241.0 |
| 2021-02-12 | 4 | 2021-01-21 | 2021-01-20 | 2021-01-01 | 0 | 203.2 | -237.0 | -131.6 | -187.0 | -149.2 | -204.0 | -223.4 | -294.7 |
| **2021-02-19 (Uri)** | 1 | 2021-02-18 | 2021-02-17 | 2021-01-01 | 5 | 255.5 | **-338.0** | -85.6 | -237.0 | -231.3 | -249.9 | -266.7 | -287.6 |
| 2021-02-19 | 2 | 2021-02-11 | 2021-02-10 | 2021-01-01 | 0 | 192.3 | -338.0 | -85.6 | -171.0 | -131.9 | -150.4 | -266.7 | -297.8 |
| 2021-02-19 | 4 | 2021-01-28 | 2021-01-27 | 2021-01-01 | 0 | 192.3 | -338.0 | -85.6 | -128.0 | -131.9 | -156.0 | -266.7 | -306.4 |
| 2021-02-26 | 1 | 2021-02-25 | 2021-02-24 | 2021-01-01 | 5 | 185.9 | -98.0 | -88.0 | -338.0 | -118.7 | -163.6 | -113.2 | -157.4 |
| 2021-02-26 | 2 | 2021-02-18 | 2021-02-17 | 2021-01-01 | 0 | 182.6 | -98.0 | -88.0 | -237.0 | -115.6 | -130.1 | -113.2 | -127.9 |
| 2021-02-26 | 4 | 2021-02-04 | 2021-02-03 | 2021-01-01 | 0 | 182.6 | -98.0 | -88.0 | -192.0 | -115.6 | -132.0 | -113.2 | -129.8 |
| **2022-07-22 (summer)** | 1 | 2022-07-21 | 2022-07-20 | 2021-12-31 | 5 | 0.1 | 15.0 | 35.8 | 32.0 | 32.3 | 26.9 | 24.6 | 19.3 |
| 2022-07-22 | 2 | 2022-07-14 | 2022-07-13 | 2021-12-31 | 0 | 0.2 | 15.0 | 35.8 | 58.0 | 40.8 | 41.5 | 24.6 | 25.7 |
| 2022-07-22 | 4 | 2022-06-30 | 2022-06-29 | 2021-12-31 | 0 | 0.2 | 15.0 | 35.8 | 82.0 | 40.8 | 44.2 | 24.6 | 28.5 |
| 2022-12-30 (Elliott) | 1 | 2022-12-29 | 2022-12-28 | 2021-12-31 | 5 | 242.9 | -221.0 | -131.0 | -213.0 | -204.8 | -211.0 | -182.2 | -185.6 |
| 2022-12-30 | 2 | 2022-12-22 | 2022-12-21 | 2021-12-31 | 0 | 193.8 | -221.0 | -131.0 | -87.0 | -130.1 | -97.9 | -182.2 | -151.1 |
| 2022-12-30 | 4 | 2022-12-08 | 2022-12-07 | 2021-12-31 | 0 | 193.8 | -221.0 | -131.0 | -21.0 | -130.1 | -76.7 | -182.2 | -126.1 |
| 2023-08-25 (summer) | 1 | 2023-08-24 | 2023-08-23 | 2022-12-30 | 5 | 0.3 | 32.0 | 52.6 | 18.0 | 58.0 | 35.0 | 52.7 | 29.3 |
| 2023-08-25 | 2 | 2023-08-17 | 2023-08-16 | 2022-12-30 | 0 | 0.8 | 32.0 | 52.6 | 35.0 | 57.5 | 38.3 | 52.7 | 32.9 |
| 2023-08-25 | 4 | 2023-08-03 | 2023-08-02 | 2022-12-30 | 0 | 0.8 | 32.0 | 52.6 | 14.0 | 57.5 | 40.6 | 52.7 | 35.2 |

Reading the rows:
- **Uri timing.** At h = 1 for 2021-02-19 the origin is Thu 02-18 and weather is known through Wed 02-17, so 5 of the
  storm's days are observed. `hdd_in` (255.5) is below the realized Sat..Fri total (277) only through the climatology
  fill for Thu–Fri. All models still miss by about 90–100 Bcf: the response to extreme cold (freeze-offs, demand) is
  nonlinear, and a linear HDD term cannot capture it. The oracle misses by about 50–70 Bcf.
- **The week after Uri (2021-02-26).** The TVP's state over-adjusts: its forecast is −164 against an actual of −98,
  while OLS gives −119. This is the "short-memory error correction" behaviour, and it cuts both ways.
- **Elliott (2022-12-30).** This shows the window problem in check #7. The coldest day, Fri 12-23, falls outside the
  Sat..Fri window: Fri..Thu HDD is 251 against Sat..Fri 229. Under Fri..Thu alignment it would be an *observed* day
  at h = 1.
- **Summer weeks.** HDD is about 0 and CDD carries the signal. In both summer weeks, TVP is closer than OLS at h = 1.

**Independent weekly degree-day sums from the CPC CONUS rows** (Sat..Fri | Fri..Thu):

| target | HDD | CDD |
|---|---|---|
| 2020-04-17 | 127 \| 126 | 7 \| 7 |
| 2021-02-12 | 252 \| 243 | 0 \| 0 |
| 2021-02-19 | 277 \| 280 | 4 \| 3 |
| 2021-02-26 | 183 \| 194 | 0 \| 1 |
| 2022-07-22 | 0 \| 0 | 94 \| 90 |
| 2022-12-30 | 229 \| 251 | 0 \| 0 |
| 2023-08-25 | 0 \| 0 | 75 \| 72 |

Uri daily HDD from the raw file: Fri 02-12 39, Sat 40, Sun 42, Mon 41, Tue 38, Wed 41, Thu 39, Fri 02-19 36. The 2021
climatology for those days is 28.5 → 26.7. The Sat..Fri sums equal the `oracle` `hdd_in` for these targets; all 1,254
oracle rows match exactly.

**Independent 5-year averages** (52-week steps, as implemented):
- 2021-02-19: −143, −166, −78, +7, −48 → **−85.6**, equal to the table.
- 2022-07-22: 36, 26, 65, 33, 19 → **35.8**, equal to the table.
- 2023-12-29: the components are weeks ending 2022-12-30, 2021-12-31, **2021-01-01**, 2020-01-03 and 2019-01-04.
  The k = 5 step lands six days after the calendar date (2018-12-28 would be nearest), and 2020's year-end week is
  skipped. This drift matters most around holiday and year-end weeks.

**Metric contributions (h = 1, `o+n`).**
- **TVP vs `avg5`.** TVP's gain over `avg5` totals 3,174 Bcf over 209 weeks. The top 10 weeks supply 30% of it, and
  Uri (2021-02-19) alone supplies 164 Bcf.
- **TVP vs OLS.** TVP's gain over OLS totals 632 Bcf, and the top 10 weeks supply 55% (2022-01-21 +42, 2022-02-04 +39,
  2023-01-13 +38, …). The gain is negative in every year: 2020 −4.3, 2021 −0.9, 2022 −2.2, 2023 −4.7 Bcf. It survives
  excluding the Uri weeks (−3.1).
- **TVP − `avg5` at h = 4, by year.** +7.3 (2020), −0.9, −1.6, −5.9 (2023). The sign is unstable.

---

## 3. Results invalidated or qualified by the failed checks

| Result | Failed check(s) | Status |
|---|---|---|
| `skill_vs_avg5` column; every skill figure in PLAN Table 1; Fig 2's baseline bar | #11 | **Invalidated as stated.** Recompute against an aligned 5-year average. The direction survives at h = 1. |
| DM rows "vs avg5" (h = 2 TVP p = 0.06; h = 4 TVP p = 0.87; OLS p < 0.001 at h = 2, 4) | #11 | **Invalidated as stated.** Against the aligned baseline: TVP h = 2 p = 0.33; TVP h = 4 is *worse* (p = 0.33); OLS h = 2 / 4 p = 0.027 / 0.017. |
| All `oracle` numbers and the information-set ladder (the "≈19 Bcf floor", "16–19 Bcf of error no weather can explain") | #7 | **Invalidated as a floor.** The oracle window drops a relevant day and includes an irrelevant one, and an error-correcting model with deployable weather (15.9) already beats the OLS oracle (18.8). |
| "h = 1 has five of seven days observed" | #7 | **Incorrect.** Under the measurement-aligned window it is 6 of 7. |
| Selection rule and "TVP is the deployable model" | #12, #18 | **Unsupported.** The rule is post hoc, and TVP does not beat a trivial error-correcting baseline (p = 0.80 at h = 1; worse at h = 4). |
| PLAN §2 target statistics | #17 | **Invalidated.** They include the test period. |
| Table 2 coverage numbers | – | **Survive** (recomputed exactly). The "therefore" interpretation is partly supported (#15). |
| TVP vs OLS DM (h = 1 p = 0.010; h = 4 p = 0.006) | – | **Survive numerically** (recomputed, robust to lag and HLN, Holm-surviving). Their *meaning* is limited by #12. |
| Origin safety (storage, weather, climatology, TVP update) | – | **Survives** (#3, #4, #8). |

---

## 4. Which claims in PLAN §5 survive

| PLAN §5 claim | Verdict | Why |
|---|---|---|
| 1a. At h = 1, five observed days cut `avg5`'s error by ~40% (OLS) to ~50% (TVP); DM evidence strong | **Survives in direction; magnitude overstated** | Against the calendar-aligned 5-year average, the cut is ≈35% (OLS) to ≈45% (TVP), p < 0.001. It falls to ≈31% / 40% if CPC Wednesday data are not available by 10:30 ET (4-day sensitivity). |
| 1b. TVP's advantage over the static regression at h = 1 is significant (p = 0.01) | **Survives numerically, unsupported as a model claim** | Reproduced exactly. But OLS + AR(1) residual (φ from training) gives 15.93 against TVP 16.10 (p = 0.80): the gain is error correction, which any dynamic baseline gets. |
| 2. TVP's gain does not extend to longer horizons; significantly worse than static at h = 4 (p = 0.006); benefit is short-memory error correction | **Survives, and is strengthened** | Reproduced. The AR-residual diagnostic directly confirms the error-correction interpretation. |
| 3a. Weather is the dominant source of skill at h ≥ 2 (≈27 → ≈19 with perfect weather) | **Survives qualitatively** | OLS `o+n` 27.3 vs `oracle` 18.8 is reproduced. The size will change after the #7 re-alignment. |
| 3b. The oracle's 16–19 Bcf is "the floor for any weather-only model" | **Unsupported** | See #7 and #12: the oracle is misaligned and specification-dependent, and a deployable model already beats the OLS oracle. |
| 3c. Analyst consensus misses are single-digit Bcf | **Unsupported** (the author flagged it as needing a citation) | No evidence in the repository. |
| 4. Fig 3: the HDD coefficient oscillates seasonally; structural drift is not supported | **Survives** (visual reading confirmed) | Caveat: the coefficient is estimated on the misaligned window, and the oscillation may partly absorb the extreme-cold nonlinearity visible at Uri. |
| Table 2: Gaussian intervals under-cover at h ≥ 2 because of weather uncertainty | **Partly supported** | Coverage is reproduced. Oracle coverage still under-covers (0.74–0.78 / 0.92–0.93), and winter coverage is lower, so homoskedastic residuals are a second cause. |
| Selection history: "specifications written before any validation score was seen"; the rule is frozen | **Unverifiable / not true yet** | See #18. Stage 6 (Card 7.1) has not run. |

---

## 5. Revised conclusion

1. **The harness is mechanically sound and leak-free.** The auditor reproduced from raw files every actual, every
   weather input, every baseline, every OLS forecast and every TVP forecast, and every MAE cell exactly. Perturbation
   tests show no look-ahead through storage, weather, climatology or the TVP's weekly update.
2. **The evaluation is not yet fit to rank models.**
   - The **baseline set is missing the obvious competitor**: a static weather regression with error correction. That
     diagnostic matches the TVP at h = 1 (15.9 vs 16.1, p = 0.80) and beats it at h = 2 and h = 4. TVP's headline
     advantage over the static regression is therefore a dynamics effect, not evidence for time-varying weather
     sensitivity.
   - The **5-year-average benchmark is handicapped** by its 52-week drift (MAE 31.3, against 29.5 aligned), so the
     skill figures are overstated by 3–4 points. TVP does not beat a properly aligned benchmark at h = 2 or h = 4.
   - The **weather window is shifted by one day** relative to the measurement week. This weakens the oracle and
     "floor" interpretation and slightly understates h = 1 skill.
3. **Does the baseline remain competitive?**
   - At h = 1: no. Every weather model beats any version of the 5-year average decisively.
   - At h = 2 and h = 4: the aligned 5-year average is within about 2 Bcf of OLS (p ≈ 0.02) and is not
     distinguishable from TVP. At h = 4, TVP is numerically worse than it.
   - A no-weather seasonal regression (`ols`/`normal`, 27.3) is a stronger "no skill" reference than `avg5`. It should
     be reported as such.
4. **Selection.** Under the current (post hoc) rule, TVP would be selected. After the corrections, the evidence does
   not separate TVP from an error-corrected static regression at h = 1, and the "simpler model wins ties" clause would
   then favour the static one. No ranking or recommendation should be accepted until:
   - corrections 1–5 below are applied;
   - the rule is re-frozen (Card 7.1) with a timestamped commit;
   - validation is rerun once.
5. **Is new untouched test data required?** No forecast or error has been computed on 2024-01-05..2026-11-20, so the
   sealed test can still serve **once**, as an out-of-sample check of a frozen specification. Its exposure must be
   disclosed: descriptive target statistics over all 881 weeks, and the raw storage values printed during the Pacific
   diagnosis. That exposure is unlikely to bias a model comparison, but it means the period is not strictly
   "untouched".
   - Because the selection rule was written after the validation scores were seen, and candidate 4 was designed on
     validation evidence, the auditor **recommends a prospective hold-out as well**: weeks released after 2026-11-20
     (the 2026–27 withdrawal season). Use it for any confirmatory claim that a novel model beats the corrected
     baselines.
   - If the test period is opened before the rule is re-frozen, it can no longer be called untouched, and new data
     become required.

### Required corrections, in order

1. Add error-correcting baselines (OLS + AR(1) residual, regression with ARMA errors) and the planned SARIMA. Freeze
   their estimation on training-only data.
2. Re-align the 5-year average to calendar dates, or to EIA's documented rule. Recompute skill and DM.
3. Re-align target-week weather to the EIA measurement week (Fri..Thu), or estimate the window on training data and
   freeze it. Fix the docstrings.
4. Use EIA's actual release calendar for origins. Report the 4-observed-day CPC sensitivity alongside h = 1.
5. Recompute PLAN §2 statistics without test weeks. Add the exposure to the selection history. Add a code guard
   against loading test storage.
6. Freeze the selection rule (Card 7.1) covering all horizons, commit it with a timestamp before rerunning
   validation, and treat candidate 4's validation scores as optimistic.
7. Smaller items:
   - fix the train count (521);
   - add the interval score and seasonal coverage;
   - report HLN p-values and a multiplicity note;
   - extend `tests/` to TVP;
   - record raw-file checksums and vintage, and commit the repository.

---

## 6. Selection-history addendum (to be copied into PLAN §5)

This audit looked at validation-period outputs beyond those in the results files. These looks are diagnostics, not
candidates, but they are now part of the selection history:
- an alternative weather window (Fri..Thu), OLS at h = 1;
- a 4-observed-day cutoff, for OLS and TVP;
- a calendar-aligned 5-year average;
- OLS + AR(1) residual at h = 1, 2 and 4;
- DM tests against these, and coverage by season.

The weather-window choice was made on **training** data (2010–2019) before its validation effect was computed. No
test-period target, forecast, error or score was computed or viewed by the auditor.
