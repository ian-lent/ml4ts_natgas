# Post-test diagnostics (exploratory; not contract results)

Requested by the 2026-12-01 multi-agent audit (`docs/audit/multi/SYNTHESIS.md`, plan item 2.1). The final test was opened
once (`run_test.py`, commit 68a8bf8). Nothing here changes a contract result.

The list of diagnostics was fixed before any of them was run and is complete: every item is written to `out/` whatever it
shows, so none can be reported selectively. Each item first reproduces a saved control, asserted in code, before computing
anything new. Every output row carries `status = POST-TEST exploratory, not a contract result`.

```bash
.venv/bin/python -W ignore posthoc/run_posthoc.py > posthoc/run_log.txt   # ~5 min
```

| Output | What it shows (headline) |
|---|---|
| `out/ablation.csv` | **Nonlinear weather + one-week error correction (`ols_nl_ar1`).** h = 1, weather lag 1: validation 14.32 vs `tvp_nl` 14.09 (p = 0.67); test 14.13 vs 13.26 (p = 0.087). It beats `ols_ar1` on test (p < 0.001), which reproduces about 72 % of `tvp_nl`'s gain.<br>**Intercept-only drift (`tvp_nl_int`).** Validation 14.47 (p = 0.50 vs `tvp_nl`); test 13.47 (p = 0.68).<br>**At weather lag 2 on test:** `ols_nl_ar1` 16.89, `tvp_nl_int` 16.77, `tvp_nl` 16.02. |
| `out/refit_2026.csv` | The 2026 `tvp_nl` refit stopped at a local optimum (nll 3408.13, q_HDD 0.65). The better optimum (nll 3403.75, q_HDD 36.2) gives test h = 1 MAE 13.56 instead of 13.26; DM p vs `ols_ar1` 0.0007 instead of 0.0002. 134 test rows are affected. |
| `out/lag2_inference.csv` | Weather lag 2 (realistic NOAA posting), h = 1. Test: `tvp_nl` 16.02 vs `ols_ar1` 18.75, DM p = 0.0001, bootstrap [−4.16, −1.32]; `tvp_nl` Gaussian 80 % coverage 0.68, split conformal 0.81. Validation (re-run at lag 2): 15.74 vs 17.14, p = 0.054. |
| `out/block_length.csv` | Bootstrap block lengths 1–26 for `tvp_nl` vs `ols_ar1`, test h = 1: every interval excludes 0 (L = 8 reproduces the contract's [−4.88, −1.30]). |
| `out/summary_stats.csv` | Test h = 1 variance explained (`avg5` 0.785, `tvp_nl` 0.967, `ols_ar1` 0.949); validation power at the observed effect 0.49; test loss-difference SD 10.1; 81 weeks for 80 % power at the test effect (independent weeks). |
| `out/coverage_by_season.csv` | 80 % coverage by season, test, h ≥ 2. Split conformal: 0.96–0.99 in injection weeks, 0.44–0.56 in withdrawal weeks. Gaussian with perfect weather: 0.64–0.86 in withdrawal weeks. Gaussian deployable: 0.29–0.44 in withdrawal weeks. |
| `out/by_period.csv` | `tvp_nl` − `ols_ar1`, h = 1, by year and season. On validation the gain is weak (significant only in injection weeks and in 2023). On test it is uniform (−2.7 to −3.5 per year). Pooled over both periods: −2.15. |
| `out/stress_full.csv` | Every model in every contract stress window, h = 1, 2, 4 (validation Uri and Freeport; test January 2024 and January 2025). |
| `out/boot_vs_avg5.csv` | Every weather model vs `avg5`, test h = 1: all bootstrap intervals exclude 0. |
| `out/skill_vs_climreg.csv` | Skill vs `ols` fed climatology, the contract metric that was never computed. |
| `out/dm_bandwidth.csv` | DM p for Newey–West lags 0–13: `tvp_nl` vs `ols_ar1` and vs `ols_nl`. |
| `out/drop_2021_06_11.csv` | Validation h = 1 with the 51 Bcf Pacific reclassification week removed: p 0.040 → 0.044. |
| `out/mondrian_by_season.csv` | **Added 2026-12-01, after the final audit report** (its optional remedy for S-03; not part of the original fixed list). Split conformal calibrated within season (52 most recent same-season scores, at least 26). 80 % coverage in each season: test 0.75–0.85, validation 0.78–0.84 (split conformal: test withdrawal 0.44–0.73). Test withdrawal width at h ≥ 2 rises from 85–113 to 165–209 Bcf; injection falls from 94–126 to 45–64. |

**Not done (needs network or new data):** a first-print or implied-flow target, and EIA's exact interpolated five-year
average. Both are listed as limitations.
