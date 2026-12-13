# Multi-agent research audit: final report (2026-12-01)

**Scope.** The experimental work and every existing write-up for the ML4TS natural-gas storage project. **No paper exists
yet**: no manuscript, NeurIPS template, video, reference list or human review feedback. Every requirement that depends on
the paper is reported as not met, not as passed.

**Process.**
1. Eight independent auditors (`agent1`…`agent8_*.md`).
2. An adversarial synthesis that re-derived disputed evidence and resolved disagreements (`SYNTHESIS.md`).
3. Implementation of the must-fix items, in commits `5aa5df5`, `c53920f`, `3100e01` and `4503f8c`.
4. An independent re-verification (`REVERIFY.md`).
5. Closure of the re-verification gaps (`4503f8c`).

**Rules followed throughout.** No original result was overwritten. The final test was never re-run: test tables regenerate
byte-identically from the saved forecasts.

---

## A. Executive audit summary

**Overall validity.** The experimental work is methodologically sound for its pre-specified question.
- **Leakage.** None found. Corrupting all data after a cutoff moved none of 990 earlier forecasts, across all 11
  forecasters.
- **Independent rebuilds.** Three independent rebuilds reproduced the saved forecasts to about 1e-13.
- **Confirmatory comparison.** The single pre-specified comparison survives every robustness check: `tvp_nl` beats
  `ols_ar1` at h = 1 on the test at both weather lags, at all DM bandwidths, at all bootstrap block lengths, and in every
  test year.
- **What the audit changed.** The deployable size of the gain, what it is attributed to, and how the uncertainty claims are
  worded.

**Findings (synthesis, de-duplicated): CRITICAL 0 · HIGH 6 · MEDIUM 12 · LOW 10.**

**Most important threats to validity:**
1. **Weather availability (S-01).** The h = 1 primary assumed NOAA posts each day by the next morning; the evidence shows
   D+2. The realistic deployable figure is 16.02 Bcf, not 13.26.
2. **Attribution (S-02).** No pre-specified candidate combined a nonlinear weather response with error correction. Post-test,
   such a model reproduces about 72 % of the gain, so drifting coefficients are not identified as the cause.
3. **Interval calibration (S-03).** It holds only on average over the year: at h ≥ 2 winter coverage is 0.44–0.56 at a
   nominal 80 %.
4. **Missing deliverables (S-04–S-06).** The paper, the video, a code link, the human-feedback record and the student's
   personal verification are all absent.

**Submission-ready?** **No.** The paper does not exist. The experimental work is ready to be written up from
`docs/CLAIMS.md`.

**The three most important corrections:**
1. **Done:** Amendment 2 was committed before the first holdout release. It adds lag-2 rows and the post-test comparators,
   defines when the holdout "agrees", and logs posting times.
2. **Done:** every h = 1 headline is reported at lag 1 and lag 2 with the comparator named, and the post-test ablation and
   coverage-by-season tables are committed with asserted controls.
3. **Open, student:** write the six-page paper from `docs/CLAIMS.md`, using the verified references (`agent6_citations.md`
   §6). Add the video link, push to a remote, and complete the AI-use disclosure.

## B. Consolidated findings table

Status column:
- **Fixed:** corrected in a listed commit and re-verified.
- **Disclosed:** reported as a limitation with numbers.
- **Open:** needs the student or new data.

| ID | Sev | Domain | Finding | Evidence | Recommended fix | Rerun? | Status |
|---|---|---|---|---|---|---|---|
| S-01 | HIGH | Feature availability | The h = 1 primary assumes D+1 NOAA posting; the evidence says D+2 | 3 file snapshots (SYNTHESIS §2.2); `posthoc/out/lag2_inference.csv` | Report lag 1 and lag 2; Amendment 2 lag-2 holdout rows; log posting | Saved lag-2 rows only | **Fixed** (CLAIMS, guide, Amendment 2); posting logging begins now |
| S-02 | HIGH | Baselines / attribution | No nonlinear + error-correction comparator; drift not identified | `posthoc/out/ablation.csv`: 14.13 vs 13.26 (p = 0.087); intercept-only 13.47 | Name the comparator; post-test ablation table; drop the "state-space approach" framing; holdout comparators | Post-test + prospective | **Fixed** (reported); holdout will test |
| S-03 | HIGH | Intervals | Calibration only marginal; winter under-coverage | `posthoc/out/coverage_by_season.csv` | Seasonal table; "marginal" wording | Saved only | **Fixed** (wording, tables); remedy added post-test (addendum) |
| S-04 | HIGH | Compliance | No paper, template, references or video | Agent 8 search | Write the paper | — | **Open (student)** |
| S-05 | HIGH | Reproducibility | No remote; no regeneration command; scratch-only evidence | git; README | `regenerate_test_tables.py`, `posthoc/`, data snapshot + manifest, lock file, README | — | **Fixed**, except the remote (**open, student**) |
| S-06 | HIGH | Compliance | AI disclosure is a draft; no feedback record | `docs/AI_DISCLOSURE.md` | Four-part disclosure; student checks and feedback | — | **Partly**: draft done, student parts open |
| S-07 | MED | Question framing | Four research questions; h = 1 mis-described as "the market's estimate" | PLAN §1; guide | One question; timing stated | — | **Fixed** (CLAIMS, guide; PLAN marked) |
| S-08 | MED | Estimation | 2026 refit stopped at a local optimum | `posthoc/out/refit_2026.csv`: 13.56, p = 0.0007 | Disclose; log the optimizer | Post-test sensitivity | **Disclosed**; optimizer logging added |
| S-09 | MED | Target / vintage | Reclassifications in the target; first print not used | 2021-06-11 (−51 Pacific); `drop_2021_06_11.csv` | Define the target; annotate; limitation | Optional (network) | **Disclosed**; first-print sensitivity **open** |
| S-10 | MED | Inference / holdout | Validation inconclusive (power 0.49); holdout "agrees" undefined | `summary_stats.csv`; Amendment 2 | "Inconclusive"; define "agrees" at a fixed n | — | **Fixed** (n = 87, with the justification corrected) |
| S-11 | MED | Forking paths | Post-hoc designs; local timestamps; many post-test analyses | contract §8; `posthoc/` | One confirmatory test; fixed post-test list; push for an outside timestamp | — | **Fixed**, except the remote (open) |
| S-12 | MED | Prose numbers | About 19 hand-typed errors | `agent5_numbers.md` | Apply corrections | — | **Fixed** (re-verified) |
| S-13 | MED | Selective reporting | `ols_nl` beats `tvp_nl` in the test cold spells; subgroups missing | `stress_full.csv` | Full stress table; sentence | — | **Fixed** |
| S-14 | MED | Causal language | Holiday, LNG, "floor", "suggestive of drift", "weather explains most" | CLAIMS banned list | Reword | — | **Fixed** |
| S-15 | MED | Unsupported claim | Consensus accuracy figure without a source | `agent6_citations.md` | Remove | — | **Fixed** |
| S-16 | MED | Novelty | "Novel" labels on textbook methods | `agent6`, `agent7` | Label explained; contribution = evaluation design | — | **Fixed** (guide, CLAIMS) |
| S-17 | MED | Stale source text | PLAN definitions and labels | PLAN | Banner + corrections | — | **Fixed** |
| S-18 | MED | Figures | Not legible at 5.5 in; baked-in titles; stale labels | `agent8` §2 | Re-render for the paper | Figures only | **Fixed** (addendum: `paper_figures.py`) |
| S-19 | LOW | DM spec | Hybrid kernel; short lag; Holm family | `dm_bandwidth.csv` | Describe exactly; sensitivity column | — | **Fixed** (wording in CLAIMS and guide §7.3, addendum) |
| S-20 | LOW | TVP likelihood | Approximate diffuse burn-in | `agent3` | Wording | — | **Fixed** (addendum) |
| S-21 | LOW | ACI | Grid-bound γ; "equal" mis-stated | `agent5` | Wording | — | **Fixed** |
| S-22 | LOW | Benchmark | `avg5` approximates EIA's interpolated average | `agent6` (0.4–0.6 Bcf) | "Approximation" | — | **Fixed** (CLAIMS) |
| S-23 | LOW | Timing facts | 9:00 a.m. Central; Friday 10:30; pre-2025 rule | `agent6`, `agent2` | Wording | — | **Fixed** (CLAIMS) |
| S-24 | LOW | Contract metric | Skill vs `ols`+`normal` never computed | — | Compute | Saved | **Fixed** (`skill_vs_climreg.csv`) |
| S-25 | LOW | Guards | No NaN guard on `l48`; missing weather days silently zero | `agent3` L1 | Asserts | Tooling | **Fixed** (addendum) |
| S-26 | LOW | h ≥ 2 wording | Non-rejection stated as parity | `test_bootstrap.csv` | "Not distinguishable" | — | **Fixed** |
| S-27 | LOW | Weather vintage | CPC revision concern | Synthesis check: 0 revisions | One-line statement | — | Resolved |
| S-28 | LOW | Contract adherence | §5.5 condition met but claim withdrawn | contract | State the deviation | — | **Fixed** (CLAIMS, guide) |

**New problems introduced by the corrections, found by re-verification:**
- **N1 (MEDIUM).** The guide's prospective table showed the amendment rows. **Fixed** in `4503f8c`.
- **N2–N8 (LOW).** Unbacked "every item has a control" claim, the n justification, a hard-coded test count, the README
  order, numbers without a source, and two bootstrap intervals. **All fixed** in `4503f8c`.

## C. Agent-by-agent review (summary; full reports in this folder)

| Agent | Counts (C/H/M/L) | Main independent findings | Disagreements and how they were resolved |
|---|---|---|---|
| 1 Question & logic | 0/3/7/3 | Four inconsistent questions; h = 1 timing misframed; drift not identifiable; causal Christmas wording | Agrees with 4 and 7 on S-02 |
| 2 Data & leakage | 0/1/2/6 | No leakage (990-forecast corruption test); D+2 posting; latest-vintage revisions | Raised the final audit's "conditional" to HIGH with new evidence; the synthesis confirmed it with three snapshots |
| 3 Code | 0/1/4/10 | 2026 local optimum; optimizer starts; Gaussian SD ignores weather uncertainty; reproducibility gaps | The synthesis downgraded H1 to MEDIUM: the saved numbers are valid frozen output, not wrong |
| 4 Statistics | 0/2/5/9 | Missing baseline; marginal-only coverage; holdout power; validation inconclusive | Wrong that adding the baseline changes selection at every horizon: only h = 1 changes (synthesis) |
| 5 Numbers | 0/0/5/11 | 100 claims checked: 71 verified, 10 incorrect, all in prose; every headline reproduced | Its binomial p of 0.048 was approximate: exact is 0.038 (checked by the author) |
| 6 Citations | 0/1/4/8 | Every method source verified; consensus claim unsourced; reclassification week; novelty | Agreed with Agent 2 on D+2 posting through independent evidence |
| 7 Adversarial | 0/2/8/3 | 72 % of the gain from standard components; seasonal coverage; NeurIPS 3/10 vs course weak-accept | "Explained by" too strong: the remaining 0.86 Bcf is not significant, but not zero (synthesis) |
| 8 Compliance | 0/5/12/4 | Paper items absent; disclosure draft; figure legibility; page budget | None |
| Synthesis | 0/6/12/10 | De-duplicated to 28; found 3 issues every agent missed (holdout could not run on release morning; audit's own forking paths; unstated conservative deviation) | — |
| Re-verify | 5 verified / 11 partly | Experimental fixes hold; text fixes partial; N1 new | All closed in `4503f8c` |

## D. Numerical and claim verification

| Claim (as now written in `docs/CLAIMS.md`) | Evidence | Status |
|---|---|---|
| Test h = 1 `tvp_nl` 13.26 (lag 1) / 16.02 (lag 2) vs `ols_ar1` 16.41 / 18.75 | `test_scores*.csv`, `lag2_inference.csv` | Verified (Agents 2, 4, 5 and re-verify) |
| DM p 0.00022 (Holm 0.00066) / 0.0001; bootstrap [−4.88, −1.30] / [−4.16, −1.32] | `test_confirmation.csv`, `test_bootstrap.csv`, `lag2_inference.csv`; `block_length.csv` reproduces L = 8 | Verified |
| Validation inconclusive: 14.09 vs 15.52, Holm 0.080, power 0.49 | `validation_selection.csv`, `summary_stats.csv` | Verified |
| `ols_nl_ar1` 14.13 test (p = 0.087), 14.32 validation (p = 0.67); `tvp_nl_int` 13.47 / 14.47 | `ablation.csv` (control-asserted) | Verified, post-test |
| 2026 better optimum 13.56, p = 0.0007 | `refit_2026.csv` | Verified (Agent 3, synthesis, re-run) |
| h ≥ 2: ARIMA vs `avg5` +1.25 [−1.34, 4.35], +1.46 [−0.98, 4.44] | `test_bootstrap.csv` | Verified |
| Conformal 0.76–0.83 overall; 0.96–0.99 injection / 0.44–0.56 withdrawal at h ≥ 2 (test) | `test_intervals.csv`, `coverage_by_season.csv` | Verified (range corrected from 0.84) |
| Variance explained 0.785 / 0.967; 62 % of test weeks | `summary_stats.csv`, `by_period.csv` | Verified (author recomputed) |
| `ols_nl` beats `tvp_nl` in both test cold spells (24.7 vs 26.9; 31.1 vs 37.8) | `stress_full.csv` | Verified |
| Holdout: 81–85 weeks give 80 % power; evaluated once at n = 87 | `summary_stats.csv`; Amendment 2 note | Verified (justification corrected) |
| Analyst consensus accuracy | none | **Removed** (unsourced) |
| Novelty of methods | `agent6` | **Removed**; the contribution is the evaluation design |

## E. Methodological correction plan (status)

**Must fix before submission:**
1. Holdout amendment. Done, `5aa5df5`.
2. Lag-1 and lag-2 headlines. Done.
3. Comparator naming and ablation. Done.
4. Interval wording and seasonal table. Done.
5. One research question. Done.
6. Overclaims removed. Done.
7. Prose numbers, stress table, disclosures. Done.
8. **Paper. OPEN (student).**
9. Reproducibility package. Done, except the **remote (student)**.
10. **AI disclosure: student parts open.**
11. Figures: titles and labels done; 5.5 in paper renders done (addendum).
12. PLAN cleaned. Done.

**Rerun experiments (without touching the test):**
- 2.1 `posthoc/` with controls. Done.
- 2.2 regeneration. Done, byte-identical.
- 2.3 prospective under Amendment 2. Started: first amended issue committed. **Weekly issuing is open.** Run
  `issue-amend2` each release day and commit before the next release. The next release is 2026-12-03.

**Should fix:**
- DM description in the paper. Done (addendum).
- "Approximate-diffuse likelihood" wording. Done (addendum).
- NaN asserts (S-25). Done (addendum).

**Optional:**
- First-print or implied-flow target (needs EIA's revisions file).
- EIA-exact five-year average.
- Mondrian conformal. Done as a post-test item (addendum).
- TOST or a model confidence set.
- A cited consensus sample.

## F. Assignment compliance checklist

| # | Requirement | Status | Evidence / gap |
|---|---|---|---|
| 1 | NeurIPS template | **Not met** | No template file; student must obtain the course's version |
| 2 | ≤ 6 pages excluding references and appendices | **Cannot verify** | No paper. Material is about 4× the budget; Agent 8 gives a page budget (~2,750 words, 3 figures, 3–4 tables) |
| 3 | Required sections | **Not met** | Outline mapped to evidence in `agent8_compliance.md` §4 |
| 4 | Clickable video link on page 1 | **Not met** | No video exists |
| 5 | Essentials in the main text | **Cannot verify** | Agent 8 lists 13 items that must stay in the main text |
| 6 | Completed experiments and baselines on comparable cases | **Met** | 209/151 equal cases; six baselines + post-test comparators |
| 7 | Validation vs test distinguished | **Met** | Separate tables; CLAIMS labels every number |
| 8 | Readable figures and tables | **Partly** | Guide figures OK; paper-width renders needed |
| 9 | Limitations and negative findings | **Met** | CLAIMS scope and limits; negative h ≥ 2, ACI and drift results |
| 10 | Response to feedback | **Partly** | AI audits documented; **human feedback must be supplied or stated as none** |
| 11 | Reproducibility | **Mostly met** | Snapshot, manifest, lock, README, regeneration; **no public code link** |
| 12 | AI-use disclosure | **Partly** | Draft in `docs/AI_DISCLOSURE.md`; student verification record open |

## G. Final research credibility assessment

- **Are the central findings trustworthy?** Yes, as now stated.
  - Observed public weather more than halves one-week-ahead error against the five-year average (realistic lag 2: 16.02 vs
    31.37).
  - The validation-selected Kalman model beats the best pre-specified baseline on the single test at both lags.
  - Nothing beats the five-year average beyond one week without a weather forecast.
- **Are the results supported by the actual experiments?** Yes. Every headline is reproduced from saved forecasts by
  independent code, and the test tables regenerate byte-identically.
- **Unresolved threats to validity:**
  - one test window of about three winters;
  - latest-vintage data, including reclassifications;
  - NOAA posting time inferred from three snapshots;
  - local-clock-only pre-specification;
  - the attribution of the h = 1 gain, which needs the holdout and cannot be settled within the course timeline;
  - no consensus benchmark.
- **Are the conclusions realistic?** After the corrections, yes. Before them they overclaimed: drift as a mechanism, "calibrated"
  intervals, the 13.26 headline as deployable, and an unsourced consensus comparison.
- **What a skeptical reviewer would most likely criticize:**
  - limited methodological novelty, since the methods are standard;
  - a single short test window;
  - most of the gain comes from a nonlinear response plus error correction;
  - no comparison with professional forecasts;
  - winter interval under-coverage.

  The defensible contribution is the leakage-audited, release-calendar-aware evaluation with honest negative results.

## H. Submission readiness decision

**NOT READY.**

**Justification:** The material blockers are compliance items.
- No manuscript, template, page-1 video link or reference list exists (S-04; requirements 1–5).
- There is no accessible code link (S-05; requirement 11).
- The AI-use disclosure and feedback response need the student's own verification record and any human feedback (S-06;
  requirements 10 and 12).

The experimental work has no unresolved CRITICAL or HIGH methodological issue after the corrections. Once the paper is
written from `docs/CLAIMS.md` and these items are supplied, the expected status is **READY WITH MINOR REVISIONS**, pending a
compliance re-check of the actual PDF: page count, link, figure legibility and section completeness.

---

## Addendum (2026-12-01, after this report): the remaining non-student items

| Item | Fix | Evidence |
|---|---|---|
| S-25 | `load_storage` raises on a missing reported stock; `realized_weekly` raises on a missing weather day; `scores` raises on a missing error. New test `test_training_week_with_a_missing_weather_day_raises`. | 17 tests pass |
| S-03 remedy (optional item) | Season-conditional (Mondrian) split conformal, `natgas/intervals.py: mondrian_conformal`, post-test item `posthoc/out/mondrian_by_season.csv` with the split-conformal control asserted. 80 % coverage per season: test 0.75–0.85, validation 0.78–0.84. | Unit test `test_mondrian_calibrates_each_group_on_its_own_scores` |
| S-18 | `paper_figures.py`: information timeline (both lags), information ladder (with the lag-2 point), coverage by season; 5.5 in, text ≥ 7 pt, PDF + 300 dpi PNG in `figures/paper/`. | Guide Figures 17–19 |
| S-19, S-20 | Exact DM description (hybrid kernel, bandwidth range, Holm family, Giacomini–White reading) and "approximate-diffuse likelihood" in `docs/CLAIMS.md` and guide §5.5 / §7.3. | `posthoc/out/dm_bandwidth.csv` |

**Re-verification of the addendum.** `regenerate_test_tables.py` prints "identical" for all six test tables; every
earlier `posthoc/out/` file regenerated byte-identically (the guards change nothing on complete data); the frozen
prospective issue keeps its SHA-256. **Still open:** every student item in §H, plus the optional first-print target,
EIA-exact five-year average and TOST / model confidence set. The readiness decision is unchanged: **NOT READY** until the
paper exists.

## Addendum 2 (2026-12-13): status of the student items

- S-04 paper: **done** (`paper/`, main text 6 pages). Video: still to record and link.
- S-05 / S-11 remote: **done**, public at github.com/ian-lent/ml4ts_natgas since 2026-12-04 (outside timestamps from then
  on). History was rewritten before publishing; `docs/COMMIT_MAP.md` maps old hashes to new.
- S-06 AI disclosure: 13 personal checks recorded 2026-12-04; reference reading and human feedback still the student's.
- Prospective holdout: 2026-12-03 origin missed (not issued late); one target scored (h = 1, week ending 2026-11-27).
- A guide bug found 2026-12-13: the summary page showed the validation lag-2 inference as the test; fixed. Details in
  the guide's §15d.
