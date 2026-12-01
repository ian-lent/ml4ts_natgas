# Agent 2: data integrity and temporal leakage audit

Auditor: agent2 (Data Integrity and Temporal Leakage Auditor). Date: 2026-12-01. Independent of the two Card 7.7 audits,
whose conclusions I read only after I had made my own checks. Where we agree, I say so.

**Scope and rules followed.**
- I did not run `run_test.py --open` and did not call `run(..., unseal=True)`. `natgas.backtest.run` was called only on
  validation targets (2020-10-23..2021-01-29 for the perturbations, 2020-01-03..2023-12-29 for the lag-2/lag-3
  sensitivity).
- Test-period numbers below come from the saved `results/test_forecasts.csv` and `results/test_forecasts_lag2.csv`, or
  from my own parsers applied to the raw files to re-derive saved rows. No new test-period forecast was made, and
  none informs any choice.
- I edited no project file. This report is the only file I wrote in the project.
- Scratch scripts and outputs are in
  `/private/tmp/claude-501/-Users-ianlent-tal-rep/bc2ee21c-c048-4c0d-8ed7-9c9fde9df7bd/scratchpad/multi/agent2/`:
  `timeline.py`/`.out`, `perturb.py`/`.out`, `boundary.py`/`.out`, `conformal_check.py`/`conformal.out`,
  `lag3.py`/`.out`, `val_lag2_h1.csv`.

---

## 1. Temporal-integrity assessment (summary)

**The mechanics are origin-safe.** For every model, information set, baseline and interval method, I found no path by which
storage reported after the origin, weather after the coded cutoff, or post-origin scores reach a forecast. Evidence:
- Perturbing everything that became public after an origin changes 0 of 990 earlier rows. This covers all 11 forecasters,
  including ARIMA and the conformal pools (§4).
- Six origins re-derived independently from raw files match the saved rows exactly (§3).
- Corrupting future actuals moves 0 conformal or ACI intervals at earlier origins (§4).

**The weakest link is an availability assumption, not the code.**
- The coded cutoff assumes NOAA CPC has posted day R−1's degree days by EIA's 10:30 ET release on day R
  (`natgas/info.py:4-5`, `WEATHER_LAG_DAYS = 1`).
- Two download timestamps on this machine contradict that assumption (finding A2-01). So the primary h = 1 numbers
  probably use one day of weather that a forecaster would not yet have had.
- Effect on test h = 1 `tvp_nl` MAE: 13.26 under lag 1, 16.02 under the saved lag-2 run.
- The h = 1 ranking survives lag 2 on validation and test, and lag 3 on validation.
- I rate this **HIGH** for the stated magnitudes, not CRITICAL, because no ranking or selection changes.

**Second-order issues.**
- The data are latest vintage. EIA revisions published after an origin flow back into persistence, ARIMA, AR(1) and
  TVP inputs, and into the targets. The size of this effect is unquantified (MEDIUM).
- The release-day rule before 2025 is unverified. Its effect is bounded at ≤ 0.09 Bcf of MAE (LOW).
- Validation information shaped the design of the novel models and two baselines. This is disclosed (MEDIUM, a
  selection-integrity issue rather than leakage).
- Smaller documentation and reproducibility items are listed in §5.

**Verdict for the paper.** Validation and test comparisons are on identical, origin-safe cases. The h = 1 headline
should carry its weather-availability condition, and lag 2 should be at least co-primary. Under the contract it is labelled
as a sensitivity, so no test rerun is needed; the saved lag-2 rows suffice. The h ≥ 2 results are unaffected by the
weather-lag issue, because no target-week day is observed at h ≥ 2 under either lag.

---

## 2. Data sources, provenance and timestamp definitions (what I verified)

| Item | Finding | Evidence |
|---|---|---|
| EIA L48 stocks | `NW2_EPG0_SWO_R48_BCFw.xls`. My own `xlrd` parse gives the same `d_l48` as `load_storage()` on all re-derived rows. 881 target weeks 2010-01-08..2026-11-20, consecutive Fridays (checked in `natgas/data.py:59-60`). No missing L48 value. | `timeline.out`; `load_storage()` → `d_l48.isna().sum() = 0` |
| Regions / Pacific | Before 2026-05-01 the five regions sum to L48 within 2 Bcf (10 weeks at exactly 2, rounding). Pacific after 2026-05-01 is implied as L48 minus the other four (`data.py:61-62`). It is used by no model. The target is L48 itself, so the recovery cannot leak or bias any reported score. | own check: max \|L48 − Σregions\| = 2.0 |
| Raw-file vintage | All 67 raw files match the SHA-256 manifest `results/prospective/manifest_2026-11-25.csv` (0 mismatches). EIA mtimes 2026-11-30 16:26. CPC 2009–2026 at 16:28; CPC 2007–08 added 17:28, which are needed only by warm-up climatology (origins in 2017–18). So validation (17:22), warm-up (17:28), test (18:11) and prospective (17:45) read identical 2009–2026 files. | `stat` mtimes; my hash comparison |
| `RNGWHHDw.xls` (Henry Hub) | Present in `data/raw` and in the manifest. It is not fetched by `natgas/fetch.py` (`EIA_CODES`, line 17) and not read by any code (`grep RNGWHHD` finds no `.py` hit). Harmless, but `fetch.py` does not "rebuild data/raw exactly" as its docstring says. | `fetch.py:1-3,17` |
| CPC | CONUS row of `UtilityGas.Heating` (HDD) and `Population.Cooling` (CDD). Daily, consecutive, no NaN (`data.py:90-93`). The 2026 file ends **2026-11-28**. | own `csv` parse |
| Storage timestamp | Stocks "as of 9:00 a.m. Friday". Week F covers gas days Fri F−7..Thu F−1 (`info.py:7-9`, `WINDOW_END_OFFSET = 1`). The offset was chosen on training only (`results/window_choice.csv`: Fri..Thu RMSE 20.16 vs Sat..Fri 20.64 vs Thu..Wed 22.69). The time zone of "9:00 a.m." is not stated in the repo. Mapping a 9 a.m.-to-9 a.m. gas week onto calendar days misassigns about 9 h at each end. That is a measurement approximation, not leakage. | `choose_window.py`; `window_choice.csv` |
| Release timestamp | Origin R = release day: EIA's published 2025–26 dates (`data.py:26-31`), otherwise the holiday rule (`data.py:42-46`). The intraday 10:30 / 12:00 ET time is not modelled. All timestamps are naive dates, and only the dates enter the cutoffs. | `data.py` |
| Label | `d_l48(F) = S(F) − S(F−7)` on latest-vintage stocks (`data.py:63-64`). Positive = injection. Horizons h = 1, 2, 4 report weeks; `target = last_week + 7h` on all 12,540 validation and 9,060 test rows. | my check: `target − last_week == 7h` True for both tables |

---

## 3. Information timeline reconstructed for concrete origins

I re-derived every quantity below from the raw files with my own code: own EIA and CPC parsers, own climatology,
own window sums, own baselines, own OLS + AR(1). The saved rows match to the printed precision (≤ 1e-3) in every case.
TVP and ARIMA values are as saved. The prior final audit reports an independent engine reproducing them to 1e-13, and I did
not repeat that. Full output: `timeline.out`.

Notation: F = last reported week (stock as of 9:00 a.m. Fri F), R = origin (release day of week F), cutoff = R − 1.

### 3a. Regular Thursday: origin 2024-01-18 (test; Jan-2024 cold stress)
F = 2024-01-12, R = Thu 2024-01-18, refit_week 2023-12-29 (models fit 2010-01-08..2023-12-29, n = 730), cutoff Wed 2024-01-17.

| Feature | 1. Info became available | 2. Computed | 3. Prediction made | 4. Genuinely available at R 10:30 ET? |
|---|---|---|---|---|
| Last reported change d(2024-01-12) = −154 (persistence; AR(1)/TVP/ARIMA last obs) | EIA release Thu 01-18 10:30 ET | at R | R | **Yes**, but as the latest-vintage value, not the first print (A2-02) |
| h = 1 target 2024-01-19 (gas days Fri 01-12..Thu 01-18), HDD under `observed_plus_normal` = 262.10 | CPC days 01-12..01-17 observed; Thu 01-18 climatology. Day 01-17 assumed posted by the morning of 01-18. | R | R | **Not established.** Days 01-12..01-16 yes; day 01-17 (R − 1) probably not (A2-01) |
| same, `normal` = 205.09 | climatology from 2014–2023, complete before R | R | R | Yes |
| same, `oracle` = 271.0 | includes Thu 01-18, posted after R | R (backtest) | – | **No, by design.** Scenario only; never eligible (`run_validation.py:21-23`) |
| h = 2 / h = 4 target HDD (o+n = normal = 208.13 / 208.55; 0 days observed) | climatology only | R | R | Yes |
| snaive (−86, week 2023-01-20), avg5 (−137.6; weeks 2023-01-20, 2022-01-21, 2021-01-22, 2020-01-17, 2019-01-18) | ≥ 51 weeks before R | R | R | Yes |
| `ols_ar1` last residual −6.17 = d(01-12) − x'β with realized HDD 204 over 01-05..01-11; φ = 0.517 and β from ≤ 2023-12-29 | storage at R; weather days end R − 7 | R | R | Yes |
| TVP / TVP-NL state | filtered through F with variances from the MLE on ≤ 2023-12-29 | R | R | Yes (perturbation §4) |
| ARIMA(1,0,2) history and parameters | parameters from ≤ 2023-12-29, applied to y ≤ F; Fourier terms are deterministic | R | R | Yes |
| Conformal pool | \|errors\| of the 104 most recent cases with target ≤ F (newest = F itself, released at R) | R | R | Yes (§4) |

### 3b. Holiday-shifted Wednesday: origin 2024-11-27 (rule, Thanksgiving) and 2025-11-26 (official)
- 2024-11-27: F = 2024-11-22, cutoff Tue 11-26. The h = 1 target 2024-11-29 has 5 observed days (11-22..11-26) and
  climatology for 11-27 and 11-28. o+n HDD 148.54 (normal 153.83, oracle 152.0). persistence −2. AR(1) residual 1.46.
  All match the saved rows. h = 2 and 4 have 0 observed days.
- 2025-11-26 (an official EIA date): F = 2025-11-21, cutoff 11-25, 5 observed days. o+n HDD 135.43, oracle 133.0.
  Models refit 2024-12-27.
- Availability: as in 3a. Every storage and model input was available at R. The release day itself is verified only for
  2025-11-26 (official). Day R − 1 of weather is subject to A2-01.

### 3c. Friday releases: origin 2025-11-14 (official) and 2024-06-21 (rule, Juneteenth on Wednesday)
- 2025-11-14: F = 2025-11-07, cutoff Thu 11-13. The h = 1 target 2025-11-14 (gas days 11-07..11-13) has **all 7 days
  observed**. Its o+n HDD 124.00 equals the oracle (124.0). On all 7-day h = 1 rows, the o+n forecast equals the oracle
  forecast exactly (my check, validation and test).
  - That is legitimate only if day 11-13 was posted by 10:30 ET on Friday 11-14 (A2-01).
- 2024-06-21: the rule date is unverified (A2-03). If EIA released on Thursday 06-20 instead, the row used one extra day
  of weather (06-20).
- The Monday release 2025-12-29 (official) also gives 7 observed days at h = 1. It is the only h = 2 row with observed days
  (3 days: 12-26..12-28). These are the 5 h ≥ 2 test rows where o+n ≠ normal.

### 3d. Validation, regular Thursday: origin 2021-02-18 (Winter Storm Uri)
F = 2021-02-12, refit 2021-01-01, 6 observed days. o+n HDD 267.83 vs oracle 280.0: the unobserved Thursday 02-18 was
the coldest. persistence −237, avg5 −127.8, `ols_ar1` −263.6 (all as saved), actual −338. The pattern is the same as 3a.

---

## 4. Perturbation checks (my own; validation dates or saved rows only)

| Check | Result |
|---|---|
| **Full future corruption.** For cut T* ∈ {Fri 2020-11-13 (rule), Wed 2020-11-25 (rule), Thu 2020-12-10}: add +500 Bcf to `d_l48` of every week released after T*, and +40 HDD / +20 CDD to every day ≥ T*. Rerun `run(2020-10-23..2021-01-29)` with all models, ARIMA and all info sets. | Non-oracle rows with origin ≤ T*: **0/240, 0/330, 0/420 changed**. All persistence, snaive, avg5, ARIMA, OLS family and TVP family rows are covered. Later h = 1 o+n rows move as they should: 55/55, 45/45, 35/35. (`perturb.out`) |
| **Cutoff boundary** (matched baseline). Bump weather on day R − 1 only. Bump weather on day R only. Bump the storage week released on R. | Exact at every cut (Thu 2020-11-13 Fri-rule, Wed 2020-11-25 rule, Thu 2020-12-10) (`boundary.out`). **Weather at R − 1** moves the h = 1 o+n rows at origin R: 5/5 each time. It moves 0/195, 0/285, 0/375 rows at earlier origins. **Weather on day R** moves 0/240, 0/330, 0/420 rows with origin ≤ R. **The storage week released on R** moves 24/24 dynamic rows (persistence, ARIMA, `ols_ar1`, TVP, TVP-NL) at origin R, and 0 at earlier origins. So the coded cutoff is exactly "storage released ≤ R, weather ≤ R − 1". |
| **Conformal / ACI timing** on saved rows (own code calling `natgas.intervals`). Add +10,000 to the actual of every case with target > cut; recompute split conformal and ACI (γ from `validation_aci_gamma.csv`). Validation cuts 2021-02-12 and 2022-06-10; test cuts 2024-06-14 and 2025-11-07; `tvp_nl` and `ols_ar1`, h = 1, 2, 4, level 0.8. | **0** intervals issued at origins with last_week ≤ cut moved (split or ACI) across 24 sequence × cut combinations. Later intervals moved. (`conformal.out`) |
| Own pool reconstruction. At 3 rows per sequence, the pool is the ≤ 104 newest cases with target ≤ last_week. | q80 matches the saved half-width at every row checked. The newest pooled target always equals last_week, i.e. the report released at that origin. ACI misses are applied only once target ≤ last_week (`intervals.py:67-70`), a delay of h report weeks after issue. |
| Climatology | `Climatology.for_year(Y)` uses calendar years Y−10..Y−1 only (`info.py:47`). The earliest origin in any year is on or after Jan 2, so Dec 31 of Y−1 is available under both lags. The circular 15-day smooth wraps only within those years. |
| Training rows (realized weather) | Training rows are weeks ≤ F, with windows ending F − 1 ≤ R − 6. `X_all` is computed for all weeks up front (`backtest.py:40-42`), but only `.loc[train]` rows with train ≤ last_week are read (`backtest.py:52,59,66`). Confirmed by the perturbation above. |
| MASE scale, subgroup threshold | Training only (≤ 2019-12-27; `backtest.py:109-112`, `run_validation.py:45`, `run_test.py:99`). Evaluation-only quantities in any case. |
| TVP | Diffuse start (b = 0, P = 1e6·I), the first k + 1 steps excluded from the likelihood, and each step scored before its update (`models.py:95-113`). MLE (3 Nelder–Mead starts) on weeks ≤ refit_week. Between refits only the state is filtered (`models.py:143-151`). No future term. |

---

## 5. Findings

Format: `ID | Severity | Domain | Finding | Evidence | Why it matters | Confidence | Recommended fix | Rerun required?`

**A2-01 | HIGH | Feature availability (weather cutoff) | The primary information set assumes CPC posts day D's degree days by 10:30 ET on D + 1. Two timestamps on this machine contradict it. So the primary `observed_plus_normal` h = 1 forecasts very probably include one day (R − 1) of weather that was not public at the origin.**
- Evidence:
  - (i) `data/raw/cpc/2026_UtilityGas.Heating.txt` was written 2026-11-30 16:28 ET (Monday), and its last column is
    `20261128`. Day 11-29 was absent about 40 h after it ended.
  - (ii) `~/infra_atlas/vendor/degree_days/2026.Heating.txt` (a separate pipeline fetching the same CPC directory) was
    written **Thu 2026-11-05 06:30 EST**, and its last column is `20261103`. On a regular release Thursday, day R − 1
    (Wed 11-04) was absent at 06:30.
  - (iii) The assumption is stated, not verified: `natgas/info.py:4-5` ("an assumption"); the guide says "posted by NOAA
    the next morning" (`docs/guide/guide.html`).
  - Effect, from saved rows and my validation runs (`lag3.out`):

    | h = 1 MAE (Bcf) | lag 1 (primary) | lag 2 | lag 3 |
    |---|---|---|---|
    | `tvp_nl`, validation | 14.09 | 15.74 | 18.06 |
    | `ols_ar1`, validation | 15.52 | 17.14 | 18.87 |
    | `tvp_nl`, test | 13.26 | 16.02 | – |
    | `ols_ar1`, test | 16.41 | 18.75 | – |

  - On the saved test lag-2 rows, `tvp_nl` vs `ols_ar1` gives HLN-DM −3.92, p = 0.00014; block bootstrap (same seed and
    design as `run_test.py`) gives Δ = −2.72 [−4.16, −1.32]. Against `avg5`: 16.02 vs 31.37.
- Why it matters: every h = 1 headline magnitude is overstated by about 1.6 (validation) to 2.8 (test) Bcf, roughly
  12–21 %. The h = 1 Gaussian and conformal coverage are also computed on lag-1 errors. The ranking and the selection do
  not change: `tvp_nl` stays best at lag 2 (validation and test) and at lag 3 (validation; ARIMA 25.42). h ≥ 2 is
  unaffected, since o+n = normal there under every lag (0/2,090 validation rows differ).
- Confidence: medium.
  - Two observations, both consistent with "day D is present by D + 2" and inconsistent with "by D + 1 morning". One
    falls on a holiday weekend.
  - The posting time between 06:30 and 10:30 ET on D + 1 is not observed. I had no network, so I could not read CPC
    `Last-Modified` headers.
- Recommended fix:
  - (a) Report lag 2 as co-primary (or primary) for every h = 1 number, labelled per contract §6 as a pre-registered
    sensitivity, not a post-test change.
  - (b) Verify posting times by logging, at each prospective issue, the download time and the last CPC day on file
    (and the HTTP `Last-Modified`). Add both to the manifest.
  - (c) Reword `info.py:4-5` and the guide from "posts … the next morning" to "assumed; local evidence suggests a lag of about 2 days".
- Rerun required? No test rerun: the lag-2 test rows already exist. Recompute the h = 1 interval coverage on
  `test_forecasts_lag2.csv` if interval claims are made at h = 1. If the prospective holdout is to be deployable, issue it
  with lag 2 or with the real file state.

**A2-02 | MEDIUM | Data revisions / vintage | Every EIA input and target is latest vintage.**
- The persistence value, the last observation of ARIMA, the `ols_ar1` residual and the TVP state update all use
  `d_l48(F)` as currently published, not as printed at R. If EIA later revised S(F) or S(F − 7) (revisions and
  reclassifications are acknowledged in contract §1 and PLAN line 58), that later information flows back to origin R.
- The actuals and the conformal scores are latest vintage too. Seasonal baselines (avg5, snaive) use weeks ≥ 1 year old
  and are barely exposed. So any revision benefit falls on the dynamic models.
- Evidence: `natgas/data.py:49-52,63-64` read one dnav file per series, with no vintage dimension. `fetch.py:14` fetches
  latest `hist_xls`. No first-print archive exists on this machine (searched `~/energy_feeds`, `~/market_intel`).
- Why it matters: this is a genuine look-ahead path, small but of unknown size, and it advantages exactly the models the
  paper ranks first at h = 1. The score is against final rather than first-print data, which is not what a storage-report
  user is scored on.
- Confidence: high that the path exists; magnitude unverified (no vintage data).
- Recommended fix: build a first-print series from EIA's archived weekly reports (WNGSR, `ir.eia.gov/ngs/`). Rerun the
  validation with (a) first-print targets and (b) as-of-R storage inputs, and report the difference. On test, do it only
  as a labelled post-test vintage sensitivity. Until then, state the limitation next to Tables 1 and 4 (already planned
  in PLAN §6).
- Rerun required? Yes for a vintage sensitivity: validation, plus a labelled post-test test sensitivity. Not required to
  keep the current claims, provided the limitation is stated.

**A2-03 | LOW | Origin timestamps (release calendar) | Release days before 2025 come from a rule fitted to EIA's 2025–26 schedule. They are unverified historically.**
- Evidence:
  - The rule produces 39 "rule" origins, e.g. Fridays 2017-07-07, 2023-07-07 and 2024-06-21 for Tuesday or Wednesday
    holidays (`data.py:42-46`).
  - `tests/test_origin_safety.py:62-74` checks only 2025–26 dates.
  - A wrong Friday gives one extra weather day at h = 1; a wrong Wednesday gives one fewer, which is conservative.
- Bound: replacing every rule-Friday h = 1 row with its lag-2 forecast, which equals the Thursday information set:
  - validation `tvp_nl` MAE 14.086 → 14.171 (3 rows; 2020-01-03 moves 15.6 Bcf);
  - test 13.265 → 13.272 (2 rows).
- Why it matters: negligible for the aggregates, but some rows may be mislabelled.
- Confidence: high for the bound; whether the rule matches history is unknown (no network).
- Recommended fix: check the pre-2025 holiday weeks against archived WNGSR release dates, and add them to
  `OFFICIAL_RELEASES`.
- Rerun required? No.

**A2-04 | MEDIUM | Model selection integrity (validation → design) | The selected h = 1 model (`tvp_nl`), `ols_nl`, the `ols_ar1` baseline and the aligned `avg5` were all specified after validation results had been seen.**
- The repository has no pre-freeze history, so that exposure cannot be audited from git.
- Evidence:
  - Contract §8 (`EVALUATION_CONTRACT.md:135-142`) discloses that `ols_nl` and `tvp_nl` were designed after Fig 3
    (validation), and that `ols_ar1` and `avg5` were adopted after an auditor reported their validation MAEs.
  - The Fri..Thu window change was prompted by an audit that reported validation effects (`audit_7.7_preliminary.md` #7),
    although the choice itself rests on training data and EIA methodology.
  - `git log` shows 10 commits; the root commit `90531dd` is the freeze itself, so the preliminary run is not in history.
  - Commit order after the freeze is clean: freeze 17:20 → validation 17:22 → Amendment 1 17:26 → intervals 17:29 →
    test script `68a8bf8` 18:10:06 → test 18:11:44 → `a111847` 18:13:54. That is local clock only.
- Why it matters: validation MAEs and the validation DM for the novel models are optimistic. Validation "selection" of
  `tvp_nl` is partly a selection the designer already knew the answer to. The test, opened once after the freeze, carries
  the confirmatory weight, as the contract says. Test exposure was limited to summary statistics and a few 2026 storage
  values (contract §8; prior audit #17). No test forecast existed before `a111847`.
- Confidence: high (disclosed).
- Recommended fix: in the paper, state that validation is not clean evidence for the novel models. Present the test
  (and the prospective holdout) as the evidence. Push commits to a remote for outside timestamps.
- Rerun required? No.

**A2-05 | LOW | Chronology / protocol | Forecasts depend on where a `run` starts.**
- The first processed origin triggers a refit, so the first h − 1 targets of each period, and any sub-window run, use a
  December (or mid-year) refit rather than the contract's first-origin-of-year refit.
- Evidence: `backtest.py:51` (`origin.year != self.refit_year` with `refit_year=None` at start). Test `refit_week` values
  include 2023-12-08 for origins 2023-12-14..12-28; validation includes 2019-12-06.
- My first boundary run used `horizons=(1,)` against a `horizons=(1,2,4)` baseline. It moved every row, because the first
  processed origin differed. I discarded that run and redid it with matched arguments.
- Why it matters: this is not leakage (the refit uses only data ≤ that origin's last week), but the backtest is not
  invariant to its window. It is disclosed in `run_test.py:24-25` and PLAN §5e.
- Confidence: high.
- Recommended fix: start every `run` at least one full year earlier and discard the burn-in rows, or seed `refit_year`
  from the contract cadence.
- Rerun required? No (≤ 3 targets per horizon). Optional validation rerun.

**A2-06 | LOW | Calibration pool / preprocessing overlap | Warm-up calibration cases (targets 2018-01-05..2019-12-27) lie inside the 2010–2019 window used to choose the weather-window offset, the ARIMA order and the MASE scale.**
- So the earliest validation intervals are calibrated on mildly in-sample scores.
- Evidence: `run_intervals.py:17`; `choose_window.py:15`; `choose_arima.py:15`; contract Amendment 1.
- Why it matters: it can only make early-validation intervals slightly narrow. Test intervals are calibrated on validation
  cases (`run_test.py:188`), which are clean in this respect.
- Confidence: high.
- Recommended fix: disclose it.
- Rerun required? No.

**A2-07 | LOW | Horizon definition / interpretation | h = 1 is mostly a nowcast.**
- At the origin, 6 of the target week's 7 gas days are already observed (5 on Wednesday releases; 7 on Friday and Monday
  releases, where the "deployable" forecast equals the oracle exactly).
- At h ≥ 2 the deployable set is exactly climatology (o+n = normal on 2,090/2,090 validation and 1,505/1,510 test rows).
- Evidence: my `days_observed` tabulation. Validation h = 1: 25 / 1,005 / 15 rows with 5 / 6 / 7 days. Test: 30 / 695 /
  30. Exact o+n = oracle on every 7-day h = 1 row.
- Why it matters: the paper must not describe h = 1 as forecasting a future week's weather response. "Weather skill"
  at h ≥ 2 is zero by construction, and the oracle gap there is the value of a weather *forecast*, which no candidate has.
- Confidence: high.
- Recommended fix: state the observed-day counts in the data and setup section, with the timeline figure for 3a.
- Rerun required? No.

**A2-08 | LOW | Weather vintage and calendar alignment | CPC values are the 2026-11-30 vintage.**
- Whether CPC revises preliminary daily values is unverified. The prospective issue read days 11-20..11-24 five days
  after its origin (`results/prospective/README.md`).
- Gas week (9 a.m. Friday, time zone unstated) vs calendar day: about 9 h is misassigned at each end. The window was
  chosen on training data.
- Evidence: `results/prospective/issued_2026-11-25.csv` (`issued_at` 2026-11-30T17:45, `weather_last_day_on_file`
  2026-11-28); `info.py:7-9`.
- Why it matters: second-order noise in the observed days.
- Confidence: medium.
- Recommended fix: issue prospective forecasts on the release day, archiving the CPC files as fetched.
- Rerun required? No.

**A2-09 | LOW | Reproducibility of raw data | `data/raw/` is gitignored and latest-vintage.**
- A re-fetch will differ wherever EIA or CPC revise. `fetch.py` does not fetch `RNGWHHDw.xls`, although it is in the
  manifest (unused). The only guarantee is the SHA-256 manifest, which matches today.
- Evidence: `.gitignore:2`; `fetch.py:17`; my hash check (67/67 match).
- Why it matters: the paper's reproducibility statement must cite the manifest and the fetch date, 2026-11-30.
- Confidence: high.
- Recommended fix: archive the raw files (or their hashes plus fetch timestamps) with the code release. Drop or fetch
  `RNGWHHDw.xls` consistently.
- Rerun required? No.

**Checked and found clean (no finding):**
- target alignment (`target − last_week = 7h`, `weather_cutoff = origin − 1`, `refit_week ≤ last_week` on all rows);
- equal case sets across models;
- `oracle` excluded from selection (`run_validation.py:21-23`, `run_test.py:56`);
- origin-safe climatology;
- TVP diffuse initialization and MLE windows;
- ARIMA `apply` with frozen parameters;
- `ols_ar1` φ and residual timing;
- HDD/100 scaling (a fixed constant, not fitted);
- Fourier terms (deterministic calendar);
- conformal pools and ACI delayed feedback;
- no tz-aware arithmetic in any cutoff;
- Pacific recovery (regional only).

---

## 6. Feature-level leakage audit table

| Feature / quantity | Source time | Used at | Available at R? | Status |
|---|---|---|---|---|
| Target-week HDD/CDD, o+n, observed days ≤ R − 2 | CPC, about D + 1–2 | R | Yes (on the local evidence) | OK |
| Target-week HDD/CDD, o+n, day R − 1 | CPC, D + 1 morning (assumed) | R | **Probably not** by 10:30 ET | **A2-01** |
| Target-week HDD/CDD, `normal` | climatology, years Y−10..Y−1 | R | Yes | OK |
| Target-week HDD/CDD, `oracle` | includes days ≥ R | – | No (scenario) | OK: never selected |
| Last change d(F) | EIA, R 10:30 ET | R | Yes as first print; the backtest uses latest vintage | **A2-02** |
| persistence | d(F) | R | as above | A2-02 |
| snaive / avg5 inputs | weeks ≥ 48 weeks old | R | Yes | OK |
| `ols_ar1` β, φ | weeks ≤ refit_week | R | Yes | OK |
| `ols_ar1` last residual | d(F), realized weather F−7..F−1 | R | Yes (weather ≥ 6 days old); d(F) vintage A2-02 | OK / A2-02 |
| TVP q, r (MLE) | weeks ≤ refit_week | R | Yes | OK |
| TVP state b, P | filtered through F | R | Yes; d vintage A2-02 | OK / A2-02 |
| ARIMA order | AIC on 2010–2019 | all | Yes (training) | OK (A2-06 for warm-up) |
| ARIMA parameters / history | ≤ refit_week / ≤ F | R | Yes | OK / A2-02 |
| Weather-window offset | training RMSE 2010–2019 + EIA method | all | Yes | OK |
| Release day R | official 2025–26; rule before | – | rule unverified | **A2-03** |
| Conformal pool | \|e\| of targets ≤ F | R | Yes (perturbation: 0 moved) | OK |
| ACI α_t | misses of targets ≤ F | R | Yes | OK |
| ACI γ, interval method | validation interval score | test | Yes (validation only) | OK |
| MASE scale, extreme threshold | training only | evaluation | n/a | OK |
| Model specs (`ols_nl`, `tvp_nl`, `ols_ar1`, aligned `avg5`) | chosen after validation exposure | – | – | **A2-04** |

---

## 7. Corrections and reruns

| Priority | Action | Rerun? |
|---|---|---|
| 1 | Report the lag-2 h = 1 numbers (validation 15.74 / test 16.02 for `tvp_nl`; DM and bootstrap above) beside or instead of the lag-1 headline. Reword "posted the next morning" to "assumed; local evidence suggests a lag of about 2 days". | No; use the saved `test_forecasts_lag2.csv`. Optionally recompute h = 1 interval coverage on it. |
| 2 | Log the CPC posting time (`Last-Modified`, last day on file) at each prospective issue. Decide the deployable lag from evidence. | Prospective only |
| 3 | Run a first-print vintage sensitivity (targets and as-of-R inputs) from archived WNGSR reports. | Validation, plus a labelled post-test test sensitivity |
| 4 | Verify the pre-2025 holiday release dates and move them into `OFFICIAL_RELEASES`. | No (bounded ≤ 0.09 Bcf) |
| 5 | Paper text: say that validation is not clean for the novel models; that h = 1 is a 5–7-observed-day nowcast and h ≥ 2 is climatology-only; and that the data are latest vintage, with the manifest and fetch date. | No |
| 6 | Make `run` independent of its start (burn-in year), and add matched-argument boundary tests (weather at R − 1 enters, at R does not; storage released at R enters). | Optional validation rerun |

---

## 8. Summary

**Counts by severity:** 0 CRITICAL, 1 HIGH (A2-01), 2 MEDIUM (A2-02, A2-04), 6 LOW (A2-03, A2-05, A2-06, A2-07, A2-08, A2-09).

**Top findings**
1. **A2-01 (HIGH): weather-availability assumption.** The h = 1 forecasts assume CPC posts each day's degree days by
   10:30 ET the next morning. Two local download timestamps contradict this: on 11-30 at 16:28 the file ended 11-28, and
   on Thu 11-05 at 06:30 it ended 11-03.
   - Effect: under a two-day lag, test `tvp_nl` h = 1 MAE is 16.02 rather than 13.26; on validation it is 15.74 rather
     than 14.09.
   - The ranking holds. Test DM p = 0.00014 vs `ols_ar1`; bootstrap [−4.16, −1.32]. On validation the ranking also holds
     at a three-day lag.
   - Report lag 2 as co-primary. This needs no test rerun.
2. **A2-02 (MEDIUM): latest-vintage EIA data.** Revisions published after the origin flow into the inputs of the dynamic
   models and into the targets. The size is unquantified; a first-print sensitivity is needed.
3. **A2-04 (MEDIUM): validation shaped the designs.** `tvp_nl`, `ols_nl`, `ols_ar1` and the aligned `avg5` were specified
   after validation results were seen. This is disclosed. Validation is not clean evidence for them; the test (opened once
   after the freeze) carries the weight.
4. **Mechanics are clean.**
   - Full-future corruption moves 0 of 990 earlier rows.
   - Boundary tests confirm the cutoff is exactly "storage released ≤ R, weather ≤ R − 1".
   - Conformal and ACI perturbation moves 0 earlier intervals.
   - Six origins re-derived independently from raw files reproduce the saved rows: Thursday, Wednesday rule/official,
     Friday official/rule, and Uri.
   - The pre-2025 holiday-rule risk is bounded at ≤ 0.09 Bcf of MAE.

**Report path:** `/Users/ianlent/ml4ts_natgas/docs/audit/multi/agent2_data_leakage.md`
