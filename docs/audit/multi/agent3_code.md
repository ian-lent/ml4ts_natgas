# Agent 3: code and model implementation audit (2026-12-01)

Agent id: agent3. Scope: every file in `natgas/`, the `choose_*.py` and `run_*.py` scripts and `make_figures.py`, checked against
the contract (`docs/contract/EVALUATION_CONTRACT.md` + Amendment 1), `docs/PLAN.md` and the guide (`docs/guide/guide.html` §5 and §7).

Hard rules kept: `run_test.py --open` was not run, and `natgas.backtest.run(..., unseal=True)` was not called. No project file was
edited apart from this report. The tests were run with `-B -p no:cacheprovider`, so nothing was written to the repo: 14/14 passed in 72 s.
Scratch code and outputs are in
`/private/tmp/claude-501/-Users-ianlent-tal-rep/bc2ee21c-c048-4c0d-8ed7-9c9fde9df7bd/scratchpad/multi/agent3/`:
`own_engine.py` (own xlrd/CPC parse, window, design, Kalman), `check_tvp.py`, `check_diffuse.py`, `check_conv.py`,
`check_nm_test.py`, `check_2026.py`, `check_arima.py`, `check_dm.py`, `check_conf.py`, `check_clim.py`, plus the `*.out` files.
Test-period numbers below come either from the saved `results/test_forecasts.csv` or from my own code run on raw data.
Interpreter: `/Users/ianlent/ml4ts_natgas/.venv/bin/python -W ignore`, with numpy 2.5.5, pandas 3.1.2, scipy 1.18.1,
statsmodels 0.15.0 and xlrd 2.0.2. These match `requirements.txt`.

---

## 1. Independent reproductions (what was re-derived, and the result)

| Item | Own method | Result |
|---|---|---|
| EIA parse (`data.py:49-52`) | Read `Data 1` directly with xlrd: row 2 is the header, data start at row 3 as Excel serial dates | `header=2` is correct. The first stock is 2010-01-01 (3117 Bcf); `d_l48` runs 2010-01-08 → 2026-11-20 (881 weeks), with no NaN. Pacific is implied from 2026-05-08 (29 weeks). Where Pacific is reported, the regional sum differs from L48 by at most 2 Bcf (rounding). |
| CPC parse (`data.py:73-94`) | Own line parser of the `CONUS|` row in 40 files | Identical to `load_weather()`: 7,272 days (2007-01-01 → 2026-11-28), max diff 0.0. HDD ranges 0–48 and CDD 0–17, with no sentinels. |
| Climatology (`info.py:38-53`) | Own circular 15-day mean over 365 calendar keys, with Feb 29 folded into Feb 28 | Matches `Climatology.for_year` for 2020, 2024 and 2025 to 1e-14, including the Dec→Jan wrap. It reproduces guide Table 6 (29.6 … 29.1) and `hdd_in` = 262.1 with 6 observed days for target 2024-01-19. |
| TVP Kalman filter and MLE (`models.py:95-155`) | Own filter and own Nelder–Mead, using the same starts | Reproduces **every** validation `tvp` and `tvp_nl` row under `observed_plus_normal` (h = 1, 2, 4; 627 rows each): max \|Δforecast\| = 0.0000, max \|Δsd\| = 0.0000 (`diffuse.out`, first line per model). A Joseph-form update gives the same forecasts; P is symmetric to 1e-12 with min eigenvalue > 1. |
| ARIMA(1,0,2)+Fourier (`models.py:191-208`) | Own conditional ARMA recursion and ψ-weight variance from the fitted SARIMAX params; also the `statsmodels ARIMA` class | Four saved rows (h = 1, 2, 4; refit 2022-12-30) reproduced to 4 dp in forecast and sd. The ARIMA class gives the same log-likelihood (−3410.725); its constant is the mean form of SARIMAX's intercept (−0.669 × (1 − 0.812) ≈ −0.12). |
| DM + Newey–West + HLN, Holm (`backtest.py:143-164`) | Own implementation | All 9 validation and all 9 test novel-vs-reference statistics and p-values match `validation_selection.csv` and `test_confirmation.csv`. |
| Selection rule (`run_validation.py:26-41`) | Own pivot, tie rule and simplicity order | h = 1 → `tvp_nl`. h = 2 → `arima_fourier` (`ols_ar1` 26.770 is lowest; `arima_fourier` 27.072 is within 0.5 and simpler). h = 4 → `arima_fourier`. Best non-novel per horizon: `ols_ar1`, `ols_ar1`, `arima_fourier`. These equal the frozen `SELECTED` and `BEST_NON_NOVEL` in `run_test.py:47-48`. |
| Block bootstrap (`run_test.py:80-95`) | Own MBB, same seed and draw order | `test_bootstrap.csv` reproduced exactly. |
| Conformal quantile and ACI (`intervals.py`) | Own pool (the last 104 cases with target ≤ `last_week`), own rank and own ACI with delayed feedback | 5 cells reproduced exactly (coverage, width, score and capped count), including `ols_ar1` h = 4 at 95 % with γ = 0.05 (69 capped). The `ceil((n+1)(1−α))` rank has no floating-point error for n = 52..104 at levels 0.8 and 0.95. |
| Optimizer at every refit used | Project starts, plus 3 random starts and a Powell polish | See H1 and M2. |

---

## 2. Findings

Format: `ID | Severity | Domain | Finding | Evidence | Why it matters | Confidence | Recommended fix | Rerun required?`

### HIGH

**A3-H1 | HIGH | Estimation (TVP MLE) / test results | At the 2026 refit (refit week 2026-01-02), the frozen `tvp_nl` fit sits at a local optimum, not the MLE. Its variances are r = 148.6, q_int = 14.7, q_HDD = 0.648, q_CDD = 1.80, with nll 3408.13. Random starts plus a Powell polish reach nll 3403.75 (4.37 log-likelihood units better), with r = 101.1, q_int = 10.36, **q_HDD = 36.2**, q_CDD = 2.45. That q_HDD agrees with every earlier refit (33–47). The saved 2026 test rows and the prospective issue therefore come from a fit in which HDD drift is almost switched off.**
- Evidence: `check_nm_test.py` / `nm_test.out` (last line) and `check_2026.py`. The 3 project starts give nll [3408.37, 3408.13, 3408.13], all with `success=True` (`conv.out`, last line). `models.py:129-135`: 3 starts, with shifts applied to the q's only and no check on the result.
- Impact, from my own code (saved `hdd_in`/`cdd_in`; 134 `tvp_nl` test rows with refit 2026-01-02; the project optimum reproduces the saved rows to 1e-11):
  - Forecasts move by up to 16.9 Bcf.
  - 2026-only MAE, project optimum against the true MLE: h = 1 9.77 → 10.75; h = 2 27.34 → 27.00; h = 4 26.46 → 28.15.
  - Full test with the 2026 rows replaced:
    - h = 1 `tvp_nl` MAE 13.265 → **13.561**; DM vs `ols_ar1` p 0.00022 → 0.00073 (Holm 0.00066 → 0.0022).
    - h = 2 30.42 → 30.31 (Holm 0.019 → 0.014).
    - h = 4 31.42 → 31.90 (p 0.24 → 0.47).
  - Prospective issue 2026-11-25: forecasts move by 0.9 / 2.4 / 5.7 Bcf at h = 1 / 2 / 4.
- Why it matters:
  - Some of the headline test numbers (Table 4 in PLAN §5e, `test_scores.csv`) are not what the stated method (an MLE) produces.
  - The conclusions survive: `tvp_nl` is still best at h = 1 and still significant.
  - Any statement about drift or q_HDD for 2026 is wrong.
  - The prospective holdout runs on the same local optimum until the 2027 refit.
- Confidence: high. The likelihood gap is deterministic and reproducible.
- Recommended fix: do not change the frozen test numbers. Disclose this as a known estimation defect, and report the true-MLE sensitivity next to Table 4 (h = 1 13.56, p = 0.0007). For the prospective holdout, any optimizer fix is a labelled post-test change. Future refits should use more starts (including random starts on r), check the result and record the nll and parameters per refit.
- Rerun required: sensitivity only (already computed here). The frozen results stay as the record.

### MEDIUM

**A3-M1 | MEDIUM | TVP likelihood (paper-to-code) | The burn-in of k + 1 steps does not remove the diffuse prior's influence, because the first k + 1 design rows are exactly rank-deficient. The sample starts in January 2010: CDD ≈ 0, CDD² ≈ 0, HDD × winter ≡ HDD, and the Fourier columns span a short arc. As a result, X[:8] for `tvp` (smin/smax = 1e-17) and X[:11] for `tvp_nl` (0.0) are not full rank. The design becomes well conditioned only at t = 15 (2010-04-16) and t = 21 (2010-05-28). The scored likelihood therefore contains κ-dependent terms from the 1e6·I prior.**
- Evidence: `models.py:100,122` (`P = 1e6 I`, `burn = k + 1`); `diffuse.out` lines 1–2. The nll at fixed θ changes by about ±5–11 per factor of 100 in κ (`check_tvp.py`: e.g. 2144.2 / 2150.5 / 2155.6 at κ = 1e4 / 1e6 / 1e8).
- The guide §5.5 and PLAN §3 say the k + 1 excluded steps are the ones a diffuse prior cannot score. That holds only if the first k + 1 rows have full rank.
- Why it matters: it is a paper-to-code discrepancy, and the estimated variances are approximate. The empirical impact is small:
  - With burn = 52 (κ = 1e6 and 1e8 agree there, so this is effectively exact diffuse), validation forecasts move by ≤ 0.25 Bcf (`tvp`) and ≤ 0.50 Bcf (`tvp_nl`).
  - Validation MAE changes by ≤ 0.03 Bcf (`tvp_nl` h = 1 14.086 → 14.085; h = 4 29.246 → 29.216). Selection is unchanged.
- Confidence: high.
- Fix: say in the paper that the likelihood is an approximate-diffuse likelihood after k + 1 steps, or use an exact diffuse initialisation or a longer burn-in in future work (post-test).
- Rerun: no. This is a sensitivity already reported here.

**A3-M2 | MEDIUM | Optimizer robustness / reproducibility | The three Nelder–Mead starts routinely end at different points. Their nll spread is 0.2–47 units across the 12 refits actually used (warm-up, validation and test), all with `success=True`. The best point almost always comes from the "+4" start alone. No optimizer outcome (nll, θ, success) is saved anywhere. `ARIMAFourier.converged` is computed (`models.py:199`) but never written out. ARIMA converged at all 12 refits.**
- Evidence: `conv.out` (e.g. `tvp` at 2019-12-27: [2165.23, 2154.97, 2150.45]; `tvp` at 2026-01-02: [3519.0, 3565.5, 3518.1]). At the 8 validation refits, the best of 3 equals the best of 9 starts plus a Powell polish (`check_tvp.py`). At 5 of the 6 test refits it also equals the polished optimum; the exception is H1.
- Why it matters: the results depend on one start point. H1 is a case where that failed. Readers cannot audit convergence from the outputs.
- Confidence: high.
- Fix: log θ, nll and the per-start nll per refit to a CSV. Disclose the multi-start dependence.
- Rerun: no (logging can be added post-test without changing forecasts).

**A3-M3 | MEDIUM | Intervals (interpretation, paper-to-code) | The Gaussian predictive SD of every weather model treats the target-week weather as known. `OLS.predict` returns the in-sample σ (`models.py:91-92`), `OLSAR1` returns the AR(1) innovation variance (`models.py:186-188`), and `TVP` returns x′(P + hQ)x + r (`models.py:153-155`). None includes the uncertainty of climatological or unobserved weather days, and `backtest.py:79-83` uses the same SD formula under every information set.**
- Evidence: in `validation_coverage.csv`, Gaussian 80 % coverage at h = 2 is 0.75 / 0.78 / 0.75 (`ols` / `ols_ar1` / `tvp_nl`) under `oracle`, but 0.63 / 0.65 / 0.52 under `observed_plus_normal`. For OLS-type models the SD is identical across information sets (max 1 distinct value per model, h and target).
- Why it matters: the guide §7.5 explains the under-coverage as models being "wrong about their own uncertainty". In fact it comes by construction from the omitted weather-input variance. That weakens "conformal restores calibration at h ≥ 2" (PLAN §5d, §5e.5) as evidence about conformal methods: the Gaussian comparator is handicapped. It also bears on the h = 1 interval selection (Gaussian, coverage 0.74).
- Confidence: high.
- Fix: describe the Gaussian intervals as "conditional on target-week weather". Optionally add a labelled post-test variant whose variance includes β′Var(weather | info)β.
- Rerun: no (wording). The optional variant would be post-test.

**A3-M4 | MEDIUM | Reproducibility | Saved results cannot be reproduced and regenerated reliably.**
- (a) Raw data are git-ignored (`.gitignore:2`), and `fetch.py:28-36` overwrites them with the latest EIA and CPC vintage. Nothing checks hashes at load. The only hash record is `results/prospective/manifest_2026-11-25.csv`, written after the validation run.
- (b) `fetch.py` docstring says it "rebuilds data/raw/ exactly", but `data/raw/RNGWHHDw.xls` (in the manifest) is not fetched by it (`EIA_CODES`, `fetch.py:17`).
- (c) No committed command regenerates `results/test_{scores,confirmation,bootstrap,subgroups,intervals}.csv` from the saved test forecasts: `--open` raises `FileExistsError` when `test_forecasts.csv` exists (`run_test.py:180-181`), and `--dry-run` analyses validation only.
- (d) The README reproduce list omits `run_test.py` and `run_diagnostics.py`.
- (e) `run_intervals.py:38-40` reuses `warmup_forecasts.csv` if present, so a rerun after a re-fetch can mix data vintages.
- Why it matters: course requirement 11 (reproducibility), and an outside reader cannot regenerate Table 4's statistics.
- Confidence: high.
- Fix: add an analysis-only mode (phase 2 on the saved CSVs). Commit a manifest for the raw files behind the validation and test runs, and verify it in `load_*`, or archive the raw files (public domain, small). Fix the `fetch.py` docstring. Add the missing README steps.
- Rerun: phase 2 only, to show it regenerates identically.

### LOW

**A3-L1 | LOW | Data guards (contract-to-code) | Contract §1 says a missing L48 value makes the run "fail loudly"; `load_storage` has no NaN check on `l48`/`d_l48` (`data.py:55-70`).**
- `realized_weekly` (`info.py:82-85`) sums with pandas' skip-NaN default, so missing weather days in a training week silently become 0. Demonstrated: with weather truncated at 2026-11-16, the week ending 2026-11-20 gets HDD 83 instead of 135, with no error.
- `scores()` uses NaN-skipping means (`backtest.py:118`) while `n` counts rows, so a NaN actual would silently shrink a cell.
- No current impact: 0 NaN, and weather is on file through 2026-11-28. The risk is to the prospective issue if CPC posting lags by more than 6 days.
- Fix: add asserts. Rerun: no.

**A3-L2 | LOW | Subgroups | `release_source` labels every 2025–26 week "official", including the 8 holiday-shifted test origins (Wed, Fri and Mon), alongside 91 regular Thursdays.**
- The contract §7 "holiday-rule weeks" subgroup on test therefore has n = 4 (2024 only). Evidence: crosstab of test h = 1 origins (official: 91 Thu, 4 Wed, 3 Fri, 1 Mon; rule: 2 Wed, 2 Fri) and `test_subgroups.csv:110-112`.
- Fix: add a `shifted = release ≠ week_end + 6 days` subgroup (descriptive, post-test). Rerun: phase-2 subgroup only.

**A3-L3 | LOW | ACI | A capped case (rank > n) still feeds back a miss against the finite stand-in (`intervals.py:74-76`). In Gibbs–Candès an infinite interval never misses.**
- Re-run under the G&C rule, the selected-γ and γ = 0.05 cells are identical (`check_conf.py`): no capped case was a miss.
- Fix: document. Rerun: no.

**A3-L4 | LOW | Contract text vs code | Contract §4 says γ is "chosen by the validation interval score at 80 %". Amendment 1 and `run_intervals.py:63-65` choose γ per (model, h, level).**
- So at 95 % the γ differs: e.g. `ols_ar1` h = 2 at 95 % uses γ = 0.05 (15 capped).
- The code follows the amendment; the contract text is internally inconsistent.
- Fix: state that the amendment governs. Rerun: no.

**A3-L5 | LOW | Metrics (contract-to-code) | "Skill vs `ols` + `normal`" is a contract §5 metric (guide §7.2), but `scores()` computes only `skill_vs_avg5` (`backtest.py:115-122`).**
- Fix: compute it from the saved MAEs. Rerun: no.

**A3-L6 | LOW | DM specification | The Bartlett Newey–West variance at lag max(h − 1, 1) combined with the HLN factor is a hybrid. The HLN factor is derived for the rectangular lag h − 1 estimator.**
- At h = 1, classic DM/HLN with lag 0 gives `tvp_nl` vs `ols_ar1` on validation p = 0.053 (Holm ≈ 0.107) instead of 0.040 (0.080). The verdict ("not supported") is the same.
- The code matches the contract.
- Fix: one sentence in the paper. Rerun: no.

**A3-L7 | LOW | ARIMA order check | `kpss` returns p = 0.10 because the statistic (0.018) is outside the look-up table, so the true p is > 0.10. The warning is suppressed (`choose_arima.py:13,25`).**
- Guide Table 5 says "KPSS p = 0.10". ADF and KPSS results are only printed, never saved.
- Fix: write "p ≥ 0.10". Rerun: no.

**A3-L8 | LOW | Guide wording | Guide §7.5 says the cap binds "whenever αt has been pushed to zero or below". It binds whenever αt < 1/(n + 1), about 0.0095 at n = 104 (`intervals.py:24-28`).**
- Guide Fig. 8 caption: "between refits, only the TVP state and the AR(1) residual are updated" omits ARIMA's re-application to the longer history (contract §3; `backtest.py:5-6`; `models.py:202-203`).

**A3-L9 | LOW | Stale docs | Three stale descriptions remain.**
- PLAN §3 says `snaive` is "the change 52 weeks earlier"; the code uses the nearest same-calendar-date week via `same_date_history` (`backtest.py:72`).
- PLAN §3 describes `ols_nl` as "CDD × summer indicator"; the code and contract use CDD² (`models.py:50`).
- The corrected `models.py` docstring is still uncommitted (`git diff natgas/models.py`).

**A3-L10 | LOW | Calendar (unverified assumption) | Ad-hoc federal closures by executive order are not in `USFederalHolidayCalendar`.**
- Example: Thursday 2020-12-24. The code dates the release for week ending 2020-12-18 as Thursday 2020-12-24, "regular" (`data.py:39-46`). If EIA actually released a day early, the validation h = 1 case for target 2020-12-25 had one more observed weather day than was really available.
- Cannot be checked offline.
- Fix: check EIA's archive for 2010–2024 Christmas and closure weeks. Rerun: only if a date is wrong.

### Checked and found correct (no finding)

- Release rule mechanics and the `official` table.
- Weather window: Fri F−7 .. Thu F−1, identical for training rows, target weather, oracle and the prospective issue.
- `days <= origin − lag` cutoff.
- Origin-year climatology.
- Feb 29 handling in climatology and `same_date_history`: the ±3-day window always holds exactly one Friday.
- Fourier terms: leap years cause only a ≤ 1-day phase jitter, which is immaterial.
- Nonlinear and winter columns.
- OLS σ, with n − k degrees of freedom.
- OLSAR1: φ = Σe_t e_{t−1} / Σe_{t−1}², σ_u, and the h-step variance σ_u² Σ φ^{2j}. These match guide Eq. (2).
- Kalman order: predict, then score, then correct. h-step variance x′(P + hQ)x + r. The drifting states are the intercept, HDD and CDD only. These match guide Eq. (3).
- ARIMA apply/forecast path and its target check.
- Equal case sets.
- The `refit_year` keyed on origin year. A refit for 2021 occurs at last week 2021-01-01, because the 2020-12-25 week is released 2020-12-31; this is correct.
- MASE scale on 2010-01-08..2019-12-27.
- Holm monotonicity.
- Tie rule (≤ 0.5 Bcf, inclusive).
- `run_test.py` frozen constants.
- Prospective cadence: refits at the first origin of 2026 and filters weekly. It is faithful, but inherits H1.
- Seeded bootstrap.
- No unseeded randomness anywhere.

Already reported by the earlier final audit and confirmed here, not repeated:
- the December first-origin refit (≤ 0.023 Bcf);
- the dry-run assertion being true by construction;
- the missing `ols_nl` + AR(1) comparator.

---

## 3. Required fixes and reruns (priority order)

1. **H1:** report the 2026 `tvp_nl` local-optimum defect and the true-MLE sensitivity next to the test table (h = 1 MAE 13.56, DM p = 0.0007, Holm 0.002; conclusions unchanged). Flag that the prospective issue uses the same fit. Any optimizer change is post-test and must be labelled.
2. **M2:** log per-refit θ, nll and convergence for TVP and ARIMA.
3. **M4:** add an analysis-only mode for `run_test.py` phase 2, pin the raw-data manifest for the validation and test runs, and complete the README steps.
4. **M3:** reword the Gaussian-interval explanation in the guide and paper ("conditional on known weather").
5. **M1:** reword "diffuse burn-in" in the guide and PLAN, and cite the burn = 52 sensitivity (≤ 0.03 Bcf MAE).
6. **LOW items:** wording and asserts.

No rerun of the sealed test is required or permitted. Every sensitivity above was computed from raw data and the saved CSVs with my own code.

---

## Summary

- **Counts:** CRITICAL 0 · HIGH 1 · MEDIUM 4 · LOW 10.
- **Top findings:**
  1. **H1:** the 2026 `tvp_nl` refit used for the test and the prospective issue is a local optimum (nll 3408.13 against the 3403.75 MLE; q_HDD 0.65 against 36.2). With the true MLE, the test h = 1 `tvp_nl` MAE is 13.56 instead of 13.26 (p 0.0007), so the conclusions stand but the reported numbers are not the stated method's output.
  2. **M2:** the Nelder–Mead starts disagree by up to 47 nll units at every refit, all "successful", and nothing is logged.
  3. **M3:** the Gaussian SDs omit weather-input uncertainty, which explains most of the h ≥ 2 under-coverage (oracle 0.75–0.78 against 0.52–0.65).
  4. **M1:** the k + 1 diffuse burn-in leaves unidentified directions (the first 8–11 rows are rank-deficient). The impact is ≤ 0.03 Bcf MAE.
  5. **M4:** test phase 2 cannot be regenerated by any committed command, and the raw data vintage is not pinned.
- **Verified exactly:** the full validation TVP sequences, the ARIMA forecasts, climatology, DM/HLN/Holm, selection, bootstrap and the conformal/ACI cells.
- **Report:** `/Users/ianlent/ml4ts_natgas/docs/audit/multi/agent3_code.md`
