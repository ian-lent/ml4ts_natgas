# AI-use disclosure (DRAFT for the paper, 2026-12-01)

This draft records what the repository shows. **The student must complete the parts marked STUDENT and remove this banner.**
The student is responsible for every submitted statement, citation, result and line of code.

## 1. Tools

- **Claude (Anthropic)**, model Claude Opus 5.5, used through Claude Code, the agentic coding tool. All 12+ commits in this
  repository carry a `Co-Authored-By: Claude Opus 5.5` trailer.
- **Claude sub-agents** (the same model family) ran every review:
  - the two Card 7.7 audits (`docs/audit/audit_7.7_preliminary.md`, `docs/audit/audit_7.7_final.md`);
  - the eight-agent audit and its synthesis (`docs/audit/multi/`);
  - one web-fetch agent that read EIA's methodology and schedule pages. Its findings are quoted in `natgas/data.py` and the
    contract; the agent run itself is recorded only in the session transcript, not in the repository.
- STUDENT: list any other AI tools used (for example for the paper text or the video).

## 2. Tasks AI was used for

- **Locating and extracting material:** the course materials and the 23 ML4TS prompt cards (`docs/prompt_cards/`, kept locally and not in the public repository).
- **Code:** all of it, covering data loaders, release calendar, climatology, models, backtest, intervals, tests, the
  prospective holdout and the figures.
- **Documents:** the evaluation contract and its amendments; the plan (`docs/PLAN.md`); the scope review; the claim set
  (`docs/CLAIMS.md`); the methods-and-results guide (`docs/guide/`).
- **Analysis:** running every experiment (validation, the one test opening, the post-test diagnostics in `posthoc/`).
- **Review:** every review of the work. **No human review is recorded in the repository.** STUDENT: add any instructor or
  peer feedback received and how it was addressed, or state that none was received. The AI audits must not be presented as
  course review.

## 3. How generated code and claims were verified

**Recorded in the repository** (automated, AI-run):
- **Tests:** 17 automated tests, covering perturbation tests for leakage, the test seal, the release calendar, the five-year
  average, conformal intervals (including season-conditional pools), the missing-weather guard, and the prospective issue
  against the backtest.
- **Independent re-derivations:** three independent AI audits rebuilt the saved forecasts from the raw data with their own
  code and reproduced them (largest difference about 1e-13).
- **Regeneration:** `regenerate_test_tables.py` regenerates every test table byte-identically from the saved forecasts.
- **Controls:** every post-test diagnostic first reproduces a saved control, asserted in code (`posthoc/run_posthoc.py`). The
  re-verification audit found three items without a control; controls were then added to all of them.
- **Timestamps:** commit order shows the contract, its amendments and the test script were committed before the results
  they govern. These are local-clock timestamps only.

**STUDENT, personal checks.** Run the 13-step checklist in `docs/guide/ML4TS_natgas_methods_and_results.pdf` §16 and record
the date and result of each step here. At minimum:
- tests pass;
- recompute one headline MAE from `results/test_forecasts.csv`;
- reproduce the worked-example forecast by hand (−241.687);
- check the commit order;
- open the EIA and NOAA source pages and confirm the definitions used;
- read every cited reference before citing it.

Record (fill the last two columns yourself; commands are in guide §16):

| # | Check | Expected | Date | Result |
|---|---|---|---|---|
| 1 | Tests pass | 17 passed | 2026-12-04 | passed (run by the author) |
| 2 | Commit order | freeze `ebc1180` → validation `46df471` → Amendment 1 `d9dc770` → intervals `0a52aa8` → test script `75f2c6b` → test results `d28bdc8` (local clock) | 2026-12-04 | passed (run by the author) |
| 3 | Test script unchanged since its run | `git diff 75f2c6b HEAD -- run_test.py` prints nothing | 2026-12-04 | passed (run by the author) |
| 4 | Headline MAE from saved forecasts | 151 rows, 13.26 | 2026-12-04 | passed (run by the author) |
| 5 | Equal cases | 209 (validation), 151 (test) for every (model, info, h) | 2026-12-04 | passed (run by the author) |
| 6 | One forecast by hand (guide §6) | 6 days observed, HDD 262.1, −241.687 | 2026-12-04 | passed (run by the author) |
| 7 | Weather cutoff | origin − 1 day; h = 1 days observed: 6 Thursday, 5 Wednesday, 7 on holiday-delayed Friday/Monday releases | 2026-12-04 | passed (run by the author) |
| 8 | Five-year average by hand | target 2023-01-13: −153.2 | 2026-12-04 | passed (run by the author) |
| 9 | Window chosen on training only | Fri..Thu best (RMSE 20.165); `git status` clean after rerun | 2026-12-04 | passed (run by the author) |
| 10 | DM test, h = 1, `ols_ar1` vs `tvp_nl` | statistic 3.79, p = 0.00022 | 2026-12-04 | passed (run by the author) |
| 11 | Split-conformal 80% coverage (test) | 0.76–0.83 | 2026-12-04 | passed (run by the author) |
| 12 | Prospective issue untouched | `0506ee1` before 2026-12-03 10:30 ET; `tests/test_prospective.py` 3 passed | 2026-12-04 | passed (run by the author) |
| 13 | Rebuild the guide | same numbers as checks 4, 10, 11 | 2026-12-04 | passed (run by the author) |
| 14 | EIA and NOAA source definitions | Friday 9:00 a.m. Central stocks; gas-home-weighted HDD | | |
| 15 | Read every cited reference (30 in `paper/refs.bib`) | each read | | |

## 4. Important corrections made after auditing AI output

Each of these was an error or overclaim in AI-generated work, found by review and then fixed:

**First Card 7.7 audit** (preliminary run):
- The weather window was off by one day. It is now Friday–Thursday, per EIA's 9:00 a.m. Friday measurement.
- The five-year average drifted 1.24 days a year. It is now calendar-aligned (31.28 → 29.48 on validation).
- An error-correcting baseline was missing: `ols_ar1` was added, and the TVP's apparent advantage disappeared.
- Test-period statistics had leaked into the plan.
- The selection rule had been written after the results. The contract was then frozen by commit before any rerun.

**Final Card 7.7 audit:**
- "Untouched test" and a route to "established" were overstated.
- Drift attribution was unsupported.
- The claim that the conformal cap never bound was false: it bound in 29 cells.
- Stale documentation.

**Eight-agent audit** (`docs/audit/multi/SYNTHESIS.md`):
- NOAA posts at D+2, not D+1, so every h = 1 headline is now reported at both weather lags.
- A post-test ablation shows the selected model's gain is mostly reproduced by a nonlinear regression with error
  correction.
- Conformal intervals are calibrated only marginally, not by season.
- The 2026 refit of the selected model stopped at a local optimum (disclosed, not replaced).
- The target includes EIA reclassifications.
- An unsourced claim about analyst-consensus accuracy was removed.
- Overclaiming wording ("floor", "systematic", "suggestive of drift", an unsourced consensus figure) was removed or
  marked as corrected. "Novel candidate" is kept only as the contract's label, with an explanation.
- Agent 5's list of 19 prose-number corrections was applied to the guide, the plan and the claim set. The re-verification
  audit (`docs/audit/multi/REVERIFY.md`) checked them, and its remaining items were then fixed.
- The synthesis also corrected the sub-agents. For example, one auditor claimed the selection would change at every
  horizon; it changes only at h = 1.

**Follow-up after the final audit report** (2026-12-01): missing-data guards added (S-25); season-conditional conformal
intervals added as a post-test remedy for winter under-coverage; paper-width figures; exact DM and likelihood wording
(S-19, S-20). The bandwidth wording first drafted for the claim set understated the §5.5 test p-value range (written
"about 0.01"; the committed file gives 0.0003–0.016) and was corrected before commit.

**This draft itself** was written by AI from the repository record. STUDENT: verify each item above against the cited
audit files before submitting.
