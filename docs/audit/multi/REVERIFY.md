# Re-verification of the must-fix corrections (2026-12-01)

Agent: independent re-verification auditor. Inputs: `BRIEF.md`, `SYNTHESIS.md` §4–§5, commits d71a931, 7dbc948 and 450ba38.

**Rules followed.**
- I did not run `run_test.py --open` and did not call `run(..., unseal=True)`.
- `natgas.backtest.run` was called on validation dates only.
- No network was used. Nothing was committed.
- The only project file I wrote is this report.
- I ran `regenerate_test_tables.py` and `posthoc/run_posthoc.py` in a **copy** of the repository
  (`scratchpad/multi/reverify/repo/`, made with rsync and excluding `.venv` and `.git`), so no project output was touched.
- My scripts and logs are in `/private/tmp/claude-501/-Users-ianlent-tal-rep/bc2ee21c-c048-4c0d-8ed7-9c9fde9df7bd/scratchpad/multi/reverify/`:
  - `val_check.py` and `val_check2.py`: frozen-forecast invariance;
  - `numcheck.py` and `extra.py`: independent recomputation of the numbers;
  - `posthoc_rerun.log`;
  - `guide.txt`: `pdftotext -layout` of the committed PDF.

Working tree at start: clean (`git status --short` empty). HEAD is 450ba38.

## Overall verdict
- **Verified: 5.** Model and forecast invariance; 2.2; tests; the "not done" reporting; 1.1.
- **Partly verified: 11.** 2.1, 1.2, 1.3, 1.4, 1.5, 1.6, 1.7, 1.9, 1.10, 1.11, 1.12.
- **Not verified: 0.**

The experimental corrections hold up well:
- The amendment is in place and the frozen rows are untouched.
- Frozen forecasts are unchanged.
- The post-test package reruns byte-identically.
- The regenerated test tables are byte-identical.

The text corrections are **incomplete**:
- `docs/CLAIMS.md` is largely right.
- The guide still carries two banned or contradicted claims.
- PLAN.md has about half of Agent 5's corrections unapplied, without markers.

The corrections also introduced one **MEDIUM** new problem: the guide's "first prospective issue" table shows the Amendment 2 lag-2 rows under the frozen file's name (N1).

## Verification table

| Item | Claimed fix | Verified? | Evidence | Remaining issue |
|---|---|---|---|---|
| **1.1 Amendment 2** | Amendment committed before 2026-12-03 10:30 ET: lag-2 rows, two post-test comparators, an "agrees" rule with n, posting-time and optimizer logging; `issue_amend2` implements it; frozen rows unchanged. | **Yes** (minor gaps) | **Commit timing.** d71a931 committed 2026-12-01 09:26:42 −0500 (local clock).<br>**Contract text.** EVALUATION_CONTRACT.md "Amendment 2" §1–5 has: lag-2 rows (role `frozen_model_lag2`); `ols_nl_ar1` and `tvp_nl_int` (role `post_test_comparator`, lag 2, plus lag 1 when on file); "agrees" = same sign and DM p < 0.05 at n = 87 h = 1 targets, lag 2, Holm-adjusted secondaries; `data/fetch_log.csv`; a per-start optimizer log.<br>**Code.** `prospective.py` `issue_amend2` matches the text: `WEATHER_MODELS` at lag 2; `COMPARATORS` at lags 1 and 2; lag 1 skipped when `origin − 1 > weather.index.max()`; separate file; `OPTIMIZER_LOG` holds start shift, nll, θ and success.<br>**Frozen file hash.** `git show 02e382e:…issued_2026-11-25.csv \| shasum -a 256` = `f8ef5ca3…bbfa`, which equals the working file. `git log` shows only 02e382e touching it.<br>**Amended issue.** `issued_amend2_2026-11-25.csv` has 27 rows: 15 frozen lag-2 rows (cutoff 11-23, 4 observed days at h = 1), 6 comparator rows at lag 1 (cutoff 11-24, 5 days) and 6 at lag 2.<br>**Optimizer log.** 12 rows. The best `tvp_nl` nll is 3408.1286, exactly the local optimum in SYNTHESIS §1c. The linear `tvp` start spread (3518.07 / 3519.01 / 3565.48) is now visible.<br>**Scoring.** `_read_issue` and `score` read both files and separate them by role and lag (45 / 15 / 6 / 6 rows).<br>**New test.** It truncates weather at origin − 2, asserts only lag-2 rows, checks that `ols_ar1` lag-2 rows equal `run(..., lag_days=2)` to 1e-9, and checks that lag-1 comparators appear when the day is on file. A lag bug would raise in `info.py` or fail the equality, so the test is not vacuous. | (a) `data/fetch_log.csv` does not exist: there has been no fetch since the amendment. For the first amended issue no fetch time or Last-Modified was logged, and the per-issue manifest holds only SHA-256 (SYNTHESIS 2.3 asked for both in the manifest).<br>(b) n = 87 is not reproducible from the stated inputs. SD ≈ 10 and Δ = 3.15 give n ≈ 79–81. My test-period SDs are 10.11 at lag 1 and 8.80 at lag 2, with the lag-2 own effect −2.72 giving n ≈ 82. n = 87 corresponds to SD 10.49. 87 is slightly conservative, so this is harmless, but the derivation should be stated.<br>(c) The test checks `ols_ar1` only, not the TVP or comparator rows. LOW. |
| **Frozen-forecast invariance** (models.py: `drift_states`, `OLSNLAR1`, `TVPNLInt`, start logging) | No frozen forecast changed. | **Yes** | **Code reading.** `start = np.r_[log(var/4), zeros(drift_states)]` equals the old `[…, log 1, log 1, log 1]` with `TVP_STATES = 3`. `self.starts` is append-only.<br>**Rerun.** `run(s, w, "2020-01-03", "2021-03-26")` (all models and info sets, two annual refits) gives 3,900 of 3,900 rows matched to `results/validation_forecasts.csv`; max\|Δforecast\| = **0.0**, max\|Δsd\| = **0.0**, 0 `refit_week` mismatches.<br>**Further evidence.** The post-hoc controls reproduce the saved `ols_ar1`/`tvp_nl` test rows at lags 1 and 2 and the saved 2026 `tvp_nl` rows (asserted, atol 1e-8). | Sub-windows that start mid-period (2021-01-08 and 2023-09-01) do **not** reproduce: up to 3.8 Bcf, every model including `ols`. The cause is the start-date-dependent December refit (S-25, disclosed in guide §14), not the code change. Anyone re-checking must start at a period start. |
| **2.1 `posthoc/`** | Fixed, complete list of post-test diagnostics; each reproduces a saved control first; outputs match the README, CLAIMS and guide. | **Partly** | **Rerun.** In the copy, all 10 output CSVs and `run_log.txt` are **byte-identical** to the committed ones (exit 0).<br>**Controls.** Genuine and asserted for 3 items:<br>- `ablation`: every saved `ols_ar1`/`tvp_nl` row, with a row-count check;<br>- `coverage_by_season`: the overall split-conformal coverage equals `test_intervals.csv`/`validation_intervals.csv`;<br>- `refit_2026`: the frozen 2026 `tvp_nl` rows.<br>**Independent spot recomputes** (own DM, own block bootstrap with a different seed, own split conformal):<br>- lag-2 test 16.024 / 18.746, Δ −2.722, DM p 0.000135 (CSV 0.000136); my bootstrap [−4.07, −1.40] vs CSV [−4.16, −1.32], within Monte Carlo noise;<br>- per-year test gain −2.74 / −3.51 / −3.20; pooled −2.154;<br>- drop 2021-06-11: p 0.0398 → 0.0441;<br>- split conformal h ≥ 2 test: injection 0.957–0.989, withdrawal 0.441–0.559 (my implementation reproduces every saved overall cell);<br>- Gaussian withdrawal h ≥ 2 test: deployable 0.288–0.441, perfect weather 0.644–0.864;<br>- the ablation numbers (14.128 / 14.321 / 13.469 / 14.472) equal SYNTHESIS §1b, which was derived with independent code. | (a) **The claim that "each item first reproduces a saved control" is false for 7 of 10 items** (`lag2_inference`, `by_period`, `stress_full`, `boot_vs_avg5`, `skill_vs_climreg`, `dm_bandwidth`, `drop_2021_06_11` have no assert). The claim is repeated in posthoc/README, guide §15b and AI_DISCLOSURE §3. Those items only read saved CSVs, so the risk is low, but the statement is untrue.<br>(b) `lag2_inference` says "test and validation", but the validation branch is a `continue`, so there is no validation row.<br>(c) Missing from the SYNTHESIS 2.1 list without mention: block-length sensitivity, and lag-2 h = 1 split-conformal coverage (only `tvp_nl` Gaussian 0.68). Implied-flow and EIA-style `avg5` are listed as "not done" (honest).<br>(d) "The list … was fixed before any of them was run" overstates the position: most of the numbers were already known from the audit's scratch runs. Say "fixed by the synthesis, after the audit's exploratory runs".<br>(e) Note: `test_forecasts()` steps the frozen `Forecaster` over test origins, which bypasses `run`'s seal guard. This is within the synthesis plan, the docstring says so, and it reproduces the saved rows. |
| **2.2 `regenerate_test_tables.py`** | Regenerates every test table from the saved forecasts, never forecasts, and the output is byte-identical. | **Yes** | **Run in the copy.** It printed "identical" × 6 and exited 0.<br>**Mutation check.** +5 Bcf on one saved `tvp_nl` h = 1 row gives "DIFFERS" for 5 tables and exit 1, so the comparison is not vacuous.<br>**No forecasting.** `run_test.analyse` (run_test.py:136-146) calls only `scores`, `confirmation`, `block_bootstrap`, `groups` and `intervals` on the passed frames. `run` is imported, never called. | In the project tree it creates and then deletes `results/regenerated/`. Harmless. |
| **1.9 Reproducibility package** | MANIFEST hashes; `requirements.lock`; README complete. | **Partly** | The README's `shasum -a 256 -c <(…)` command gives **67/67 OK**. MANIFEST equals `results/prospective/manifest_2026-11-25.csv` (`diff` empty). `requirements.lock` equals `.venv/bin/pip freeze` exactly. Python 3.12.2. The README lists every script in order. | (a) The README runs `natgas.fetch` **before** the manifest check. The CPC 2026 files and the EIA files grow on every later fetch, so after a fresh fetch the check always fails. It therefore cannot answer "same vintage?", and the comment misleads. Put the check before any fetch, or say that a refetch cannot reproduce the vintage.<br>(b) Only hashes are stored, with no raw archive, so the vintage cannot be recovered after EIA revisions. This is allowed by S-05(iii) but is a limitation.<br>(c) The README describes `data/fetch_log.csv` as recording fetches; it does not exist yet.<br>(d) There is no code remote (honestly reported). |
| **1.2 Lag 1 and lag 2 in every h = 1 headline** | CLAIMS, the guide, PLAN and the `info.py` docstring. | **Partly** (mostly yes) | **Done:**<br>- CLAIMS table (13.26 / 16.02; 16.41 / 18.75; p 0.00022 / 0.0001; [−4.88, −1.30] / [−4.16, −1.32], all recomputed);<br>- guide "short version" (PDF lines 53-61);<br>- Table 17;<br>- ledger deployment row;<br>- §15b;<br>- `info.py` docstring;<br>- the PLAN §1 horizon bullet. | **Not done:**<br>- guide §14 Limitations (PDF line 1217) still says "NOAA availability is assumed to be next morning", with no D+2 evidence;<br>- PLAN §1 (line 27) "through Wednesday (origin − 1 day)" is unqualified. |
| **1.3 Comparator named; post-test ablation; drop the state-space framing** | | **Partly** (mostly yes) | **Done:**<br>- `ols_ar1` is defined wherever it appears in CLAIMS and the guide headline;<br>- the ablation is labelled post-test (CLAIMS "What drives the gain (Post-test)"; guide Table 28 and "post-test ablation");<br>- PLAN title changed;<br>- 72 % recomputed: (16.412 − 14.128) / (16.412 − 13.265) = 0.726. | **Not done:**<br>- PLAN §1's research question (line 19) still reads "a linear state-space model whose weather sensitivity and baseline balance drift", unmarked;<br>- PLAN §5e.2 still says "explains the gain as well as drift does" (the synthesis said "largely reproduced"). |
| **1.4 Interval claims** | Marginal-only wording, season table, Gaussian "conditional on weather", PLAN:303 fixed, selected h = 1 calibration test. | **Partly** (mostly yes) | **Done:**<br>- CLAIMS "Intervals";<br>- guide short version, ledger "MARGINAL ONLY" and Table 29;<br>- SCOPE_REVIEW update;<br>- PLAN Figure 5 paragraph marked [Corrected].<br>Selected h = 1: 155/209 = 0.742, exact two-sided binomial p = **0.038** (CLAIMS is right; SYNTHESIS's 0.048 was wrong). Test 0.768, lag 2 0.675. | (a) CLAIMS says "Split conformal … test 0.76–0.84". Split conformal is **0.762–0.828**; 0.84 is an ACI cell.<br>(b) Guide §15's historical "auditor's revised conclusion" still says "conformal intervals hold nominal coverage on the test", unqualified, and §15 "Coverage by season: still not reported" now contradicts §15b.<br>(c) Lag-2 interval coverage only for `tvp_nl` Gaussian. |
| **1.5 One research question; h = 1 timing; day windows; nowcast row; "without a weather forecast"** | | **Partly** | **Done:**<br>- one research question in CLAIMS and guide §1;<br>- h = 1 timing stated (CLAIMS, guide §1, PLAN §1);<br>- "without a weather forecast" in CLAIMS and the guide;<br>- the nowcast row (11.64 / 13.49, recomputed) is in CLAIMS. | (a) PLAN §1's research question is unchanged (see 1.3).<br>(b) CLAIMS: "4–6 under the realistic lag 2" is **wrong**. `test_forecasts_lag2.csv` h = 1 days observed are 5 (Thu), 4 (Wed), 6 (Fri) and **7 (Mon, 1 case)**, so the range is 4–7.<br>(c) Guide checklist #7 (PDF line 1475) still omits the 7-day Friday/Monday releases and the single h = 2 case with 3 days (Agent 5 item 15).<br>(d) The guide does not present the h = 1 oracle as a nowcast. |
| **1.6 Banned or overreaching phrases** | grep for: novel, untouched test, established, single-digit, systematic holiday, floor, suggestive of real drift, market trades on, weather explains most. | **Partly** | **Clean in CLAIMS and the guide:** single-digit, systematic holiday, market trades on, weather explains most, state-space approach, largest missing input.<br>**Acceptable uses:**<br>- "novel" in the guide only as the explained contract label (Table 4 note) or in quotes;<br>- "established" only in contract-definition context;<br>- "untouched" only for the holdout or in audit history;<br>- "floor" in the guide only for the persistence baseline. | **Still present:**<br>- **guide Fig 6 caption (PDF line 482): "suggestive of real drift but only validation evidence"**, a phrase CLAIMS bans and §15b says was corrected;<br>- **guide ledger: "SUPPORTED, AS A BOUND … It is a scenario, an upper bound"** (PDF lines 1174-1176), which contradicts CLAIMS ("floor or bound … must not appear"; "value of a weather forecast was not measured");<br>- PLAN:41 oracle "upper bound from a perfect weather forecast";<br>- PLAN:48 "where the remaining error lives: supply, LNG exports, power burn";<br>- PLAN:273 "A weather forecast is the largest missing input";<br>- PLAN:305 Christmas "points to a holiday drop in industrial and commercial demand" (causal; no Elliott confound; 2021-06-11 not annotated);<br>- PLAN:291 "distribution-free conformal intervals";<br>- PLAN:156 "should not be expected to match them" now refers to a deleted sentence.<br>None of the PLAN lines is marked [Corrected]. |
| **1.7 Agent 5's 19 corrections; stress table; local-optimum disclosure; 2021-06-11; target definition** | | **Partly** | **Applied in the guide:**<br>- #1 (2.2–7.3; my rises range from 2.17 to 7.25);<br>- #5 (swap 3rd/4th, recomputed);<br>- #8 (Fig 16 caption);<br>- #11 (docstring and intro);<br>- #12 (ACI);<br>- #13 (Christmas and Elliott);<br>- #18 (headline p, ledger, 52–65 % / 52–61 %, recomputed 0.517–0.646 / 0.517–0.609).<br>**Applied in PLAN:** #3 (direction only) and #16.<br>**Other items:** local optimum disclosed (CLAIMS; guide §15b Table 30: 3408.1286 vs 3403.7547, 13.56, p 0.0007); 2021-06-11 annotated (guide §12, CLAIMS); target defined with reclassifications (CLAIMS). | **Not applied:**<br>- #2 (PLAN:274 "Every model … 27 to 32");<br>- #4 (guide Table 16 still 4 models; **the fact that `ols_nl` beats `tvp_nl` in both test cold spells, 24.7 vs 26.9 and 31.1 vs 37.8, recomputed, appears nowhere in the guide or CLAIMS**; S-13 not done in text, data only in `posthoc/out/stress_full.csv`);<br>- #6 (PLAN:280 "+1.6"; actual 1.65 → +1.7);<br>- #7 (PLAN:290 "0.97–1.03");<br>- #8 in PLAN (296);<br>- #9 (PLAN:289, 293);<br>- #10 (PLAN:244 "0.80 / 0.79");<br>- #13 in PLAN;<br>- #14 (power formula absent anywhere);<br>- #15 (guide checklist, PLAN §1);<br>- #17 (Fig 9 caption);<br>- #18 in PLAN (303 "3.5 Bcf");<br>- #19 (no subgroup appendix; the top-10 concentration sentence, which I recompute as 77.1 % validation / 55.5 % test, is absent).<br>#11 is only partly applied: guide checklist #13 still says "every one is read from results/".<br>The local-optimum disclosure is not next to the test table in guide §10. |
| **1.10 `docs/AI_DISCLOSURE.md`** | Four-part draft, student parts marked, accurate against the record. | **Partly** | **Accurate:**<br>- 13/13 commits carry the `Co-Authored-By: Claude Opus 5.5` trailer ("12+" is true);<br>- 15 tests;<br>- 23 prompt cards plus INDEX;<br>- "No human review is recorded";<br>- STUDENT blocks clearly marked (tools, feedback, personal checks, final verification);<br>- the cap bound in 27 + 2 = 29 cells;<br>- `avg5` 31.28 → 29.48 (`validation_scores.csv`);<br>- the A4-01 correction is described correctly. | **Statements that are not true or not supported by the record:**<br>(a) "every post-test diagnostic first reproduces a saved control": false (3/10).<br>(b) "Overclaiming words ('novel', 'floor', 'systematic') were removed": overstated ("suggestive of real drift", "bound" and PLAN causal lines remain).<br>(c) "About 19 prose numbers were corrected": roughly half of Agent 5's list was applied, and most PLAN items were not.<br>(d) "one web-fetch agent that read EIA's methodology and schedule pages": no record of this in the repository, which the draft says it describes. It may be true from the session history; mark it as such or drop it.<br>(e) The checklist it points to (§16) says "14 passed", but there are now 15 tests. |
| **1.11 Figures** | Titles, labels, the "sealed" label, the forest caveat. | **Partly** | `make_figures.py`/`run_diagnostics.py` diff:<br>- baked-in "Figure N." titles removed;<br>- "test (sealed)" → "test (opened once)";<br>- fig3 "converged = True" replaced by q_HDD with units (image checked);<br>- fig6 axis labels added;<br>- `figures/*.png` equal `docs/guide/fig/*.png` (cmp).<br>Forest-plot caption: "not multiplicity-adjusted and not the contract's §5.3 gate" (PDF lines 911-914). | Not re-rendered at paper size (5.5 in, ≥ 8 pt): a paper task. fig6 still pools validation and test. Fig 9 caption and oracle bar (#17) unchanged. |
| **1.12 PLAN cleanup** | Banner and [Corrected 2026-12-01] markers. | **Partly** | Banner present and points to CLAIMS. Corrected markers on h = 1 timing, snaive, `ols_nl` CDD², CPC 2007, oracle floor, consensus removed, Figure 3 drift, h ≥ 2 weather, Figure 5, bootstrap done, and §7 orchestration. | The commit says "flagged false/stale passages marked", but many remain unmarked (see 1.3, 1.6, 1.7). The banner mitigates this, because PLAN is declared a history document. Any reuse of PLAN text would carry the errors. |
| **Tests** | 15 tests pass. | **Yes** | `.venv/bin/python -W ignore -m pytest -q -p no:cacheprovider tests` gives **15 passed in 78.29 s**. | — |
| **Items not done** (1.8 paper, remote/push, video, human feedback, personal checks, 2.4–2.5) | Honestly reported as not done. | **Yes** | **Reported as not done:**<br>- SCOPE_REVIEW update: "Paper deliverables. Not started: paper, NeurIPS template, page 1 video link, references, AI-use disclosure, and the record of human review feedback"; "still missing: an accessible code link (no git remote)";<br>- AI_DISCLOSURE: STUDENT blocks for feedback and personal checks;<br>- guide §14 Open items;<br>- posthoc/README "Not done": first-print and EIA-exact `avg5`;<br>- CLAIMS limits: first print.<br>Nothing presents these as done. | 2.4 (Mondrian, optional) is not mentioned anywhere as not done. Small staleness: SCOPE_REVIEW's top-table "Gap" column still holds the old research question, and "Rerun the Card 7.7 audit" is not struck through. |

## Numbers checked (CLAIMS.md and guide §15b): 38 values, recomputed from `results/*_forecasts.csv` with my own code unless noted

I recomputed 38 values. 36 are correct, 2 are wrong (both LOW), and the 13.56 figure was checked by rerun only.

**Confirmatory comparison (h = 1).**
- `tvp_nl` test h = 1: 13.2648. `ols_ar1`: 16.4118. Δ −3.1470. DM p 0.000221. Holm 0.000662: 3 × the smallest raw p, which is `tvp_nl`'s on test.
- Lag 2: 16.0237, 18.7461, Δ −2.7224, p 0.000135.
- `avg5` test 31.3709; validation 29.4756.
- Validation: 14.0859 vs 15.5227, Δ −1.4368, raw p 0.0398, Holm 0.0796.
- Per-year gain: −2.74 / −3.51 / −3.20. Pooled −2.154. 62.3 % of weeks favour `tvp_nl`.

**Beyond one week.**
- Test h = 2: `arima_fourier` 32.6182, Δ +1.2474, my bootstrap [−1.23, 4.49] vs CSV [−1.34, 4.35].
- Test h = 4: 32.8284, Δ +1.4576, my bootstrap [−0.83, 4.42] vs CSV [−0.98, 4.44].
- Validation `arima_fourier` 27.07 (h = 2 and 4).

**Oracle and variance explained.**
- Oracle `tvp_nl` test 11.640 / 12.974 / 13.912; validation h = 1 13.493.
- 1 − MSE/Var at test h = 1: `avg5` 0.785, `tvp_nl` 0.967.

**Contract §5.5 and §5.3.**
- `tvp_nl` vs `ols_nl`: validation p 0.00088, test 0.00146 (CSV).
- 58 % and 19 % reductions: 0.577 and 0.192.

**Intervals.**
- Gaussian h ≥ 2, 80 %: test 0.517–0.609; validation 0.517–0.646.
- Seasonal conformal and Gaussian ranges, as in the table above.
- Selected h = 1 interval: 155/209, p 0.038; test 0.768; lag 2 0.675.

**Ablation (rerun).** 14.128 / 14.321 / 13.469 / 14.472, p 0.087 / 0.671 / 0.679 / 0.499 (equal to SYNTHESIS §1b, which used independent code).

**Other.**
- 2021-06-11 sensitivity: 0.0398 → 0.0441.
- Top-10 concentration: 77.1 % / 55.5 %.
- Lag-2 ranking swap: tvp 18.98 < ols_nl 19.67.

**Wrong (both LOW):**
- CLAIMS "split conformal test 0.76–0.84": actual 0.762–0.828;
- CLAIMS lag-2 h = 1 days observed "4–6": actual 4–7.

**Not independently recomputed:** the 13.56 better-optimum figure, which I checked by rerun only (it equals SYNTHESIS §1c, derived with independent code).

## New problems introduced by the corrections

| ID | Severity | Problem | Evidence | Fix |
|---|---|---|---|---|
| N1 | **MEDIUM** | **The guide's "First prospective issue" (Table 26) shows the Amendment 2 lag-2 rows but cites the frozen file.**<br>- `build_guide.py:243-244` takes `sorted(issued_*)[-1]`, which is now `issued_amend2_2026-11-25.csv`.<br>- The table cites `results/prospective/issued_2026-11-25.csv` but prints `tvp_nl` −21.2 and `ols_ar1` −17.3 with 4 observed days, and "issued 2026-12-01 09:24".<br>- The frozen file has −26.49 and −22.49, 5 observed days, and was issued 2026-11-30 17:45.<br>- The paragraph above the table says "five observed days". | PDF lines 1186-1205; `issued_2026-11-25.csv` vs `issued_amend2_2026-11-25.csv`. | Select the frozen file explicitly, and add the Amendment 2 rows as a separately labelled table. |
| N2 | LOW–MED | **False control claim.** "Each item reproduces a saved control first" appears in posthoc/README, guide §15b (PDF line 1370) and AI_DISCLOSURE §3, but holds for only 3 of 10 items. | `posthoc/run_posthoc.py`: `assert_control` and asserts appear only in `ablation`, `refit_2026` and `coverage_by_season`. | Add controls (for example the `lag2_inference` MAE against `test_scores_lag2.csv`, and `dm_bandwidth` against the saved DM), or reword. |
| N3 | LOW | **Guide ledger contradicts CLAIMS** on the weather-forecast value ("SUPPORTED, AS A BOUND", "an upper bound"), and the Fig 6 caption keeps "suggestive of real drift", although §15b says these words were corrected. | PDF lines 482 and 1174-1176. | Reword to "realized-weather reference scenario; value of a forecast not measured" and drop the drift phrase. |
| N4 | LOW | **Holdout size is stated inconsistently**: 87 (Amendment 2, CLAIMS, §15b) vs "about 80 scored weeks" (guide headline, §14 and §15; PLAN §5e.1). | PDF lines 68, 1234, 1332 vs 1375. | Use 87 everywhere, with the formula. |
| N5 | LOW | **Hard-coded test count is stale.** Guide checklist step 1 expects "14 passed", while the README says 15 and 15 pass. | `build_guide.py:240` sets `t["n_tests"] = "14"`. | Count the tests at build time. |
| N6 | LOW | **README manifest check is ordered after `natgas.fetch`**, so it always fails on a fresh fetch. | README Reproduce block. | Move the check before the fetch, or explain. |
| N7 | LOW | **Unsourced numbers.** CLAIMS says "Every number below is copied from the committed file named beside it", but "power ≈ 0.5" and "0.785" have no committed source file in `results/` or `posthoc/out/`. The same holds for the guide's "0.967" and "62 % of weeks". My recomputation gives 0.785, 0.967 and 62.3 %; power was not recomputed. | CLAIMS:58 and :132; guide PDF lines 1159 and 1221; `ls posthoc/out`. | Add them to `posthoc/` or name the source. |
| N8 | LOW | **Two different bootstrap intervals for the same quantity.** `tvp_nl` vs `avg5` on test h = 1 is [−26.26, −10.75] in `test_bootstrap.csv` and [−25.69, −10.21] in `posthoc/out/boot_vs_avg5.csv`, because the random-number streams differ. | Both CSVs. | Cite one, or note the difference. |

I found no post-test number presented as a contract result:
- CLAIMS labels every post-test item.
- The guide's §15b and the headline label the ablation "post-test".
- Lag 2 is consistently called the "pre-registered sensitivity" or "realistic", not the confirmatory test.

The guide tables built from tokens (Tables 28–30) render correctly and match `posthoc/out/*.csv`. Table 30 is split across a page break, with its header repeated.

## Summary
- **Verified: 5.** 1.1, frozen-forecast invariance, 2.2, tests, and the honest "not done" reporting.
- **Partly verified: 11.** 2.1, 1.2, 1.3, 1.4, 1.5, 1.6, 1.7, 1.9, 1.10, 1.11, 1.12.
- **Not verified: 0.**
- **The core is sound:**
  - Amendment 2 was committed before the release.
  - The frozen issue is byte-identical (SHA-256 f8ef5ca3…).
  - Frozen forecasts are unchanged (3,900 validation rows, max \|Δ\| 0.0).
  - The post-test package reruns byte-identically.
  - The test tables regenerate byte-identically, and that check is not vacuous.
  - 15 tests pass.
  - 36 of the 38 numbers I recomputed are right.
- **Remaining text debt:**
  - guide "suggestive of real drift" and "AS A BOUND";
  - about 12 of Agent 5's 19 corrections unapplied, mostly in PLAN, unmarked;
  - the `ols_nl` cold-spell fact (S-13) missing from the guide and CLAIMS;
  - two small CLAIMS errors (0.76–0.84; lag-2 days 4–6);
  - the AI_DISCLOSURE overstatements (controls, "removed", "19 corrected", the web-fetch agent).
- **New problems:**
  - N1 MEDIUM: the guide's prospective table mislabels the lag-2 Amendment 2 rows as the frozen issue.
  - N2 LOW–MED: false "every item reproduces a control" claim.
  - N3–N8 LOW.
