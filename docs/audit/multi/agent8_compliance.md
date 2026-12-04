# Agent 8: assignment compliance and presentation audit

Audit date: 2026-12-01. Agent id: `agent8`. Role: Assignment Compliance and Presentation Auditor.
Scope: the twelve assignment requirements in `docs/audit/multi/BRIEF.md`, judged against the existing material (no paper
exists). No project file was edited except this report. Nothing was committed. No network access was used. The test
was not reopened. The only commands run were read-only: file searches, `pdftotext` on course PDFs (output in the
scratch directory), viewing the figures, reading CSVs, and `pytest` (which rewrites the git-ignored `.pytest_cache/`).
Scratch directory: `/private/tmp/claude-501/-Users-ianlent-tal-rep/bc2ee21c-c048-4c0d-8ed7-9c9fde9df7bd/scratchpad/multi/agent8/`.

---

## 0. What exists and what does not (verified)

| Item | Search / command | Result |
|---|---|---|
| Paper draft, NeurIPS template, bib | `find ~/ml4ts_natgas ~/Downloads ~/Documents ~/Desktop -maxdepth 4 \( -iname '*.tex' -o -iname '*.sty' -o -iname '*neurips*' -o -iname '*.bib' \) -newermt 2026-08-01` | **None for this project.** The only `.tex` hits are unrelated ECON/HW files in `~/Downloads` (`PS3_ECON4510_template.tex`, `HW2_Econ2200_Solutions.tex`, `Econ2200_Midterm2_StudyGuide.tex`, ...). There are no `.sty` or `neurips*` files and no `.bib`. |
| Video recording or link | same `find` with `*video*` | **None.** The string "video" appears in none of the extracted course PDFs or project docs. |
| Course reviewer, peer or instructor feedback | same `find` with `*feedback*`, `*review*` | **None for this project.** Hits: `docs/SCOPE_REVIEW.md` (self-written), ECON midterm reviews, Chapter-7 `*-review-v*.svg` teaching assets, `~/Documents/GSMC_memory/feedback` (unrelated). The only proposal PDF (`Project Proposal financial regulations group.pdf`, 2025-11-17) is a different course. |
| Written final-project instructions | `pdftotext` on `chapter-0{1,2,4,5,7}-reading.pdf`, `ML4TS_HW{1,2,3,4,6,7}*.pdf`, `homework-{7,8,9,10}-2026*.pdf`; `grep -iE 'neurips|final project|six pages|recorded video|disclos'`; `grep -rli` over `ML4TS-Chapter-0*-HTML*`; `unzip -l` of the chapter zips | **No match.** The course's project instructions are not on this machine. The twelve requirements in the brief are the only statement of them, and the "course requirements" that `docs/SCOPE_REVIEW.md` checks (9 items) have no source file either. |
| Code remote | `git -C ~/ml4ts_natgas remote -v` | **Empty.** The repository is local only. |
| Review artifacts | `ls docs/audit` | `audit_7.7_preliminary.md` (committed) and `audit_7.7_final.md` (**untracked**). Both were written by AI sub-agents. |
| Tests | `.venv/bin/python -W ignore -m pytest -q tests` | `14 passed in 52.04s` |

---

## 1. Requirement-by-requirement compliance checklist

Status key: **Met** = existing material can go into the paper largely as is. **Partly** = material exists but has a named
gap. **Not met** = nothing exists. **Cannot verify** = a property of a paper that does not exist yet.

| # | Requirement | Status | Evidence | Is the existing material sufficient? What is missing? |
|---|---|---|---|---|
| 1 | NeurIPS-style template | **Not met / Cannot verify** | §0: no `.sty`, `.tex` or `neurips*` file | Missing entirely. Get the style file for the year the course names. NeurIPS styles default to anonymous submission mode, but a course paper needs the author's name and live links, so use the `final` or `preprint` option. Ask the instructor whether the NeurIPS paper checklist is required (it falls outside the page limit). |
| 2 | ≤ 6 pages excluding references and appendices | **Cannot verify** (high risk) | The guide PDF runs 34 pages and 12,452 words (`pdftotext … | wc -w`). `docs/PLAN.md` has 5,973 words. The guide has more than 25 numbered tables. | The material is about four times the length of the paper. Six NeurIPS pages hold roughly 2,800–3,200 words with 3 figures and 3 tables. See the page budget (§4) and the must-stay list (§3). |
| 3 | Sections: Abstract; Introduction and research question; Data and temporal prediction setup; Methods and baselines; Evaluation design; Results; Limitations and conclusions; AI-use disclosure; References | **Partly (material) / Not met (structure)** | `PLAN.md:305-331` plans "the course's five required parts", which is a different list: no Abstract, no References, and Data, Methods and Evaluation merged into one part. No references exist. | Content exists for 7 of the 9 sections (sources mapped in §5). **References: nothing.** AI disclosure: a draft only (#12). The outline in §5 follows the required nine sections. |
| 4 | Clearly labelled clickable video link on page 1 | **Not met** | §0 | No recording and no link. Record the video, host it where a logged-out grader can open it, and add `\href{…}{Video: …}` under the abstract. Check the link in the compiled PDF. |
| 5 | Essentials in the main six pages | **Cannot verify** (high risk) | Volume (#2). The essentials are spread across the contract, PLAN §5c–5f, guide §§1–14 and two audits. | See §3 for what must stay in the main text. The items most likely to slip to an appendix are the selection history, the definition of "supported", the oracle caveat, lag-2 and holdout power. |
| 6 | Completed experiments and relevant baselines on comparable cases | **Met (material), with one named gap** | Equal case sets: n = 209 / 151 per (h, model, info) cell (`results/validation_scores.csv`, `results/test_scores.csv` column `n`; final audit check 8). Baselines: persistence, snaive, calendar-aligned avg5, ARIMA(1,0,2) + Fourier (`results/arima_choice.csv`), ols, ols + climatology, `ols_ar1`. | **Gap:** there is no nonlinear-plus-error-correction comparator (`ols_nl` + AR(1)), which is the baseline that matters for the drift claim (final audit check 10, PARTIAL). Its only evidence is the auditor's validation-only scratch run (14.32 vs 14.09, p = 0.67), outside the repo (A8-07). The paper must call it an unresolved experiment. The paid analyst consensus cannot be used as a baseline; the guide ledger already says "Not tested". |
| 7 | Validation and final test distinguished | **Met (material); Partly (figures)** | Separate CSVs (`validation_*` vs `test_*`), separate PLAN sections (§5c vs §5e), contract §6 test-once policy, commit order `75f2c6b` → `d28bdc8` | The tables keep the periods apart. Risks: (i) a third, superseded set of *preliminary* validation numbers is still in PLAN §5 (`PLAN.md:115-161`: avg5 31.3, tvp 16.1, "Five observed days"); (ii) `fig6` pools validation and test into 360 cases; (iii) `fig1` still labels the test "sealed/withheld"; (iv) the guide's bootstrap forest plot puts the validation interval for tvp_nl − ols_ar1 ([−2.83, −0.23], `results/dryrun_validation_bootstrap.csv`), which excludes zero, next to the "not supported" verdict (Holm p = 0.080, `results/validation_selection.csv`). Without a caption saying the bootstrap is not multiplicity-adjusted and is not the contract's gate, readers will see a contradiction (A8-20). |
| 8 | Readable, labelled figures and tables with captions, units and interpretations | **Partly** | Figures inspected visually (§2 below). Captions with a "Reading it:" interpretation exist in the guide (`guide.html`), not with the PNGs. | **No figure is print-ready at 5.5 in.** Every repository figure is drawn 9–12 in wide, so its 7–10 pt text shrinks to about 3–6 pt. Each figure also has a baked-in "Figure N." title, and there are stale labels and missing axis labels. Tables exist only as full-precision CSVs or guide HTML; the guide's Tables 11 and 13 are good templates. |
| 9 | Limitations, negative or inconclusive findings, unresolved experiments | **Met (material)** | Guide §13 claims ledger and §14 limitations; PLAN §5e.2–5e.4; contract §8; final audit §5–6 | Strong. The negative results are explicit: h ≥ 2 does not beat avg5 (`results/test_bootstrap.csv` rows h = 2, 4 contain 0); the drift claim is not supported; ACI adds nothing (`results/validation_aci_gamma.csv`); the §5.5 criterion was badly specified. Unresolved: the prospective holdout has **0 scored weeks** (`results/prospective/`, first h = 1 target released 2026-12-03), and `ols_nl_ar1` is untested. These must go in the main text with a completion plan. |
| 10 | Address feedback received during review | **Not met / Cannot verify** | §0: no human feedback on disk. `PLAN.md:327` plans "a table mapping each reviewer recommendation to the action taken". | The only review artifacts are the two AI-run Card 7.7 audits. If the course had a review stage (proposal, checkpoint, peer or TA review), **the student must supply that feedback**; nothing on this machine records it. The AI audits are evidence of process and belong in the evaluation-integrity text and the AI disclosure. They should not be presented as the course's review feedback. If no human feedback was received, say so explicitly. |
| 11 | Reproducibility (code, data sources, settings, steps) | **Partly** | README "Reproduce" (`README.md:9-20`); `requirements.txt` (8 pinned packages); `natgas/fetch.py`; 14 tests pass; contract and results committed; raw-file SHA-256 in `results/prospective/manifest_2026-11-25.csv` | Gaps: no accessible code link (A8-03). The final audit, the guide and the corrected PLAN/SCOPE text are uncommitted (A8-04). No documented command regenerates the test tables from the saved forecasts (A8-05). Latest-vintage data cannot be refetched exactly (A8-06). Several written numbers come only from auditor scratch code (A8-07). Transitive dependencies are not pinned (A8-18). |
| 12 | AI-use disclosure (tools, tasks, verification of code and claims, important corrections after auditing AI output) | **Partly** | Draft at `PLAN.md:357-371`. 10/10 commits carry `Co-Authored-By: Claude Opus 5.5` (`git log --format=%B | grep -c 'Co-Authored-By: Claude'` → 10 of `git rev-list --count HEAD` → 10). Audits: `docs/audit/audit_7.7_{preliminary,final}.md`. | Tools and tasks: partly listed (no model version; omits that the contract, scope review, guide and audits were AI-written). **Verification: not written.** The draft says "To be checked personally by the author", so the checks are not done or not recorded. **Corrections: material exists but is not in the disclosure.** It includes the five preliminary-audit failures (PLAN §5b), the final audit's false "cap never bound" statement, its overstatements (check 21), the vacuous dry-run assertion (check 17), the selection rule written about 3 minutes after the first scores (PLAN:159), and test-period statistics leaking into PLAN §2. |

**Summary of the checklist.** Requirements 6, 7 and 9 have sound material. Requirements 8, 11 and 12 have partial
material with named gaps. Requirements 1, 2, 3, 4, 5 and 10 are unmet or cannot be verified because no paper, template,
video or human feedback exists. The research is in better shape than the deliverable.

---

## 2. Figures and tables: paper-readiness at NeurIPS width (5.5 in text block)

Effective font size = authored size × 5.5 in ÷ figure width. NeurIPS body text is 10 pt; figure text below about 6–7 pt
is hard to read in print.

| File | Size (in) / dpi | Smallest text authored → at 5.5 in | Labels, units, content | Verdict |
|---|---|---|---|---|
| `figures/fig1_series.png` (`make_figures.py:23-38`) | 11 × 6 / 150 | legend 8 pt → **4.0 pt**; ticks 10 → 5.0 | Title "Figure 1 … (test period withheld)" and legend "test (sealed)" are stale now that the test is open. Units "F-days/week" should be "°F·day/week". | Not ready. Use the guide's `g_series_overview.png` (panels A–C, with the test period shown) instead, redrawn at 5.5 in. |
| `figures/fig2_validation_mae.png` (`:42-59`) | 10 × 4.6 / 150 | legend 7 pt → **3.9 pt** | Nine bars per group, default palette, no values or error bars. The non-deployable perfect-weather bar (`ols_nl` oracle) sits among the ranked models, and the tables use other oracle rows (`ols`, `tvp_nl`). Validation only. | Not ready. In the paper, use a table (Table 2), not this chart. |
| `figures/fig3_tvp_hdd_path.png` (`:65-87`) | 9 × 5.6 / 150 | subtitles 9 pt → **5.5 pt** | Debug text "converged = True". q_HDD = 75.3 / 33.6 has no units (degree days are scaled by 1/100, `models.py:46`). The two panels' HDD states mean different things (the nonlinear one is only the linear component), which a caption must explain. | Appendix only, after redrawing. |
| `figures/fig4_interval_coverage.png` (`:94-113`) | 12 × 3.8 / 150 | ticks and legend 8 pt → **3.7 pt** | Good content (dashed nominal line, three methods). Validation only. | Content is paper-worthy, but merge it with the test coverage (`docs/guide/fig/g_test_coverage.png`) into one 5.5 × 2.4 in figure. |
| `figures/fig5_stress_forecasts.png` (`run_diagnostics.py:112-134`) | 12 × 7 / 150 | legend 8 pt → **3.7 pt**; rotated date ticks about 3.5 pt | Panel titles label validation vs test, which is good. Time axes have no label. | Appendix, or one panel (January 2024, test) in the main text if space allows. |
| `figures/fig6_error_diagnostics.png` (`run_diagnostics.py:139-161`) | 12 × 8.5 / 150 | legend 7 pt → **3.2 pt** | ACF panels have no x-axis label (lag, weeks). Q–Q y-axis is "Ordered Values" with no Bcf. Pools validation and test (360 cases) in the ACF and Q–Q panels. | Appendix only. |
| `docs/guide/fig/g_information_timeline.png` | 10 × 2.8 / 160 | day letters about 6 pt → **3.3 pt** | Best single explanation of what is known at the origin (6 of 7 gas days observed at h = 1). No units needed. | **Main text (Figure 1)**, redrawn at 5.5 × 1.6 in. |
| `docs/guide/fig/g_info_ladder.png` | 8.4 × 3.6 / 160 | legend about 7.5 pt → **4.9 pt** | Validation and test panels, information sets per horizon, avg5 line. Answers the research question directly. | **Main text (Figure 2)**, redrawn with a shared y-axis and a larger legend. |
| `docs/guide/fig/g_forest.png` | 10.2 × 3.4 / 160 | labels 7.5 pt → **4.0 pt** | Clear. Needs the caption caveat from A8-20. | Main text if space allows; otherwise give the numbers in Table 3. |
| `docs/guide/fig/g_test_coverage.png` | 8.4 × 3.3 / 160 | ticks 7 pt → **4.6 pt** | Test only. | Merge with fig4 (see above). |
| `docs/guide/fig/g_val_vs_test.png` | 8.9 × 3.3 / 160 | about 9 pt → 5.6 pt | The x-axes are not shared across panels (h = 1 runs from 12 to 32, h = 2 from 26 to 34), which visually inflates the small h ≥ 2 differences. | Appendix, or drop. |

**Tables.** Every number exists in CSVs (`results/validation_scores.csv`, `results/test_scores.csv`,
`results/test_confirmation.csv`, `results/test_bootstrap.csv`, `results/validation_selection.csv`,
`results/test_intervals.csv`, `results/*_lag2.csv`) at full float precision. The guide's Table 11 (validation) and
Table 13 (test) are well designed: MAE by h, MASE, a "Kind" column, deployable vs scenario rows, and shaded selections. Merge them into one side-by-side table for the paper.

---

## 3. Essential definitions and results that must stay in the main text

These carry the paper's honesty. Each is short, and each is at risk of being moved to an appendix to save space.

1. **Target and origin timing.** The target is Δ_t in Bcf; the origin is the WNGSR release (normally Thursday,
   shifted for holidays); weather runs Friday–Thursday; at h = 1 six of seven gas days are observed on a regular
   release (five on a Wednesday release). Sources: contract §1–2, `results/window_choice.csv`.
2. **The three information sets, with the oracle labelled non-deployable and never ranked.** Without this, the
   13–14 Bcf perfect-weather numbers will be read as achievable.
3. **Split dates and counts, and the test-once policy.** Train 521, validation 209, test 151 per horizon; contract §6.
4. **The selection rule, and the supported → confirmed → established ladder** (contract §5.2–5.4). The headline
   h = 1 result ("selected; test-significant; not 'supported'") cannot be stated correctly without it.
5. **Selection history, in one paragraph.** The contract was frozen after the preliminary validation scores; `ols_nl`
   and `tvp_nl` were designed after seeing validation-period Figure 3; `ols_ar1` and the aligned avg5 were adopted
   because of the AI audit; a few raw test storage values were printed (contract §8). This is the main threat to
   validity and must not be hidden in an appendix.
6. **Equations for `ols`, `ols_ar1` and the TVP state-space model, plus the `ols_nl` columns.** The headline is
   `tvp_nl` vs `ols_ar1`, so both must be defined. Source: guide §5, equations (1)–(3).
7. **The avg5 definition (calendar-aligned).** The correction moved validation MAE from 31.28 to 29.48 Bcf
   (`results/validation_scores.csv`, rows `avg5_52` / `avg5`).
8. **Main results, validation and test side by side, with the lag-2 h = 1 numbers beside them** (final audit
   correction 3): `tvp_nl` 13.26 → 16.02 on test (`results/test_scores_lag2.csv`), 14.09 → 15.74 on validation
   (`results/validation_scores_lag2.csv`).
9. **Confirmation statistics.** Test DM p = 0.00022, Holm 0.00066 (`results/test_confirmation.csv`); bootstrap
   [−4.88, −1.30] (`results/test_bootstrap.csv`); validation Holm 0.080 (`results/validation_selection.csv`).
10. **Negative results.** At h ≥ 2 the selected `arima_fourier` is worse than avg5 and both CIs include 0
    (`test_bootstrap.csv`). The drift claim is not supported. ACI adds nothing. The §5.5 criterion was badly specified.
11. **Interval calibration.** Gaussian under-covers at h ≥ 2; split conformal stays near nominal on validation and
    test; the *selected* intervals under-cover (`tvp_nl` 0.77 / 0.94; `arima_fourier` 95 % at 0.89)
    (`results/test_intervals.csv`, rows with `selected=True`).
12. **Unresolved work.** The holdout has 0 scored weeks as of the brief, and about 80 weeks are needed for the
    test-sized gain (auditor computation, A8-07). `ols_nl_ar1` is untested.
13. **Code link, data sources and the vintage caveat** (one or two sentences, plus the links).

These can go to an appendix: the full score tables (RMSE, MASE, persistence, snaive, `avg5_52`), subgroup and stress
tables (`results/*_subgroups.csv`), the residual and innovation diagnostics (`results/diagnostics_*.csv`, fig6), the
TVP state path (fig3), ACI γ and the conformal cap counts (`results/validation_aci_gamma.csv`, column `capped` in
`results/*_intervals.csv`), the 95 % interval tables, the prospective issue table, the ARIMA order search, the
weather-window choice, and the full contract.

---

## 4. Page budget (6 pages, NeurIPS single column, 10 pt)

| Section | Pages | Text (words, approx.) | Floats |
|---|---|---|---|
| Title, author, **Video link + Code link**, Abstract (≤ 180 words) | 0.45 | 180 | – |
| 1 Introduction and research question | 0.50 | 330 | – |
| 2 Data and temporal prediction setup | 0.85 | 330 | Table 1 (data and splits, 6 rows), Figure 1 (information timeline, 5.5 × 1.6 in) |
| 3 Methods and baselines | 0.80 | 420 + 3 equations | – |
| 4 Evaluation design | 0.65 | 430 | – |
| 5 Results | 1.80 | 480 | Table 2 (validation vs test MAE), Table 3 (selection and confirmation), Figure 2 (information ladder), Figure 3 (coverage, validation + test) |
| 6 Limitations and conclusions (incl. response to feedback) | 0.65 | 380 | Table 4 (feedback → action, 3–5 rows; omit if there was no human feedback) |
| 7 AI-use disclosure | 0.30 | 200 | – |
| **Total** | **6.00** | **≈ 2,750** | 3 figures, 3–4 tables |
| References (outside the limit) | – | – | about 15–20 entries |
| Appendices (outside the limit) | – | – | A selection history and contract; B full scores; C subgroups and stress (fig5); D diagnostics (fig6); E TVP state path (fig3); F interval details; G prospective issue; H reproduction commands and hashes |

If the course counts the AI disclosure outside the page limit, move it after References and give the 0.3 pp to Results.
The brief does not say which applies, so ask the instructor.

---

## 5. Section-by-section outline mapped to existing evidence (no new numbers)

**Title.** One line, for example "How much of the weekly U.S. gas-storage change can public weather data forecast?
A pre-registered rolling-origin evaluation". **Page 1:** "Video: <link>" and "Code: <link @ commit>". Neither link exists yet.

**Abstract.** The question; the data (EIA + NOAA CPC); horizons 1/2/4; frozen contract and test opened once. h = 1:
`tvp_nl` test MAE 13.26 vs avg5 31.37 and `ols_ar1` 16.41, DM p = 0.0002, but not "supported" under the contract
(validation Holm 0.080). h ≥ 2: nothing beats avg5. Conformal coverage near nominal. Sources: `results/test_scores.csv`,
`results/test_confirmation.csv`, `results/validation_selection.csv`, `results/test_intervals.csv`.

**1 Introduction and research question.** One RQ, as SCOPE_REVIEW:7 recommends (it differs from PLAN §1 and the
guide; choose one). Why avg5 is the market's benchmark (needs a citation; PLAN:150 marks "citation needed").
Contributions: (i) a leakage-audited, pre-registered evaluation; (ii) a decomposition of the value of weather by information set; (iii) an
honest null on drift and at h ≥ 2. Sources: PLAN §1, guide §1.

**2 Data and temporal prediction setup.**
- Table 1: series, source code, frequency, coverage, units, vintage. Source: PLAN §2 table (drop the unused Henry Hub
  row, per SCOPE_REVIEW:22) and guide Table 2. Training-period target statistics: mean 0.49, SD 97.7, range −359..+132
  (PLAN:54; the final audit confirmed they now exclude test weeks).
- Origin and release calendar (official 2025–26 dates plus the holiday rule); Friday–Thursday window, with the
  training-only choice `results/window_choice.csv` (RMSE 20.16 vs 20.64).
- Information sets (contract §2). Figure 1 = `g_information_timeline.png`, redrawn.
- Splits and rolling origin: 521 / 209 / 151; annual refit, weekly state update (contract §3). Disclose the
  "December refit" detail in one clause (PLAN:276; effect ≤ 0.023 Bcf, final audit check 9).

**3 Methods and baselines.** Baselines: persistence, snaive, avg5 calendar-aligned (one sentence on the 52-week drift
correction, 31.28 → 29.48, `results/validation_scores.csv`), `arima_fourier` ARIMA(1,0,2) by training AIC
(`results/arima_choice.csv`), `ols`, `ols_ar1`. Novel: `ols_nl` (HDD², HDD × winter, CDD²: contract §4 line 58 and
`models.py:44-50`, **not** PLAN §3's "CDD × summer"), `tvp`, `tvp_nl` (equation 3, MLE of the variances, Nelder–Mead
with three starts, annual refit). Intervals: Gaussian, split conformal, ACI (Amendment 1). Write this from contract §4
and guide §5, not from PLAN §3 (A8-12).

**4 Evaluation design.** MAE primary, RMSE, MASE (scale = training snaive MAE, 40.58), skill vs avg5; HLN-DM with
Newey–West lag max(h−1,1), Holm over the three novel candidates; 8-week block bootstrap, 2,000 draws; interval coverage, width and
Winkler score at 80 / 95 %. Selection rule and the supported/confirmed/established ladder (contract §5). Test-use policy
and prospective holdout (contract §6). Selection history (contract §8, one paragraph). Pre-registered `run_test.py`
committed before the opening (`75f2c6b` → `d28bdc8`). Sources: contract §5–§8, guide §7.

**5 Results.**
- Table 2: MAE for avg5, `arima_fourier`, `ols`, `ols_ar1`, `ols_nl`, `tvp`, `tvp_nl` × h ∈ {1, 2, 4} × {validation,
  test}, selection shaded; reference rows `ols` + climatology and `tvp_nl` perfect-weather (italic, "scenario, not
  ranked"); an h = 1 lag-2 row. Sources: `results/validation_scores.csv`, `results/test_scores.csv`,
  `results/*_scores_lag2.csv`. Persistence and snaive in Appendix B.
- Table 3, per h: selected model; best non-novel; validation DM p and Holm p, "supported?"; test difference, DM p, Holm,
  bootstrap CI vs best non-novel and vs avg5; deployment verdict (contract §8). Sources:
  `results/validation_selection.csv`, `results/test_confirmation.csv`, `results/test_bootstrap.csv`,
  `results/dryrun_validation_bootstrap.csv`.
- Text: the h = 1 result with the correct label (PLAN:262 wording); the §5.5 drift result plus the auditor's post-hoc
  `ols_nl`+AR(1) check, labelled "post-hoc, validation only, not a contract candidate" (needs A8-07 fixed); h ≥ 2
  negative; test harder at h ≥ 2 (avg5 degrades +1.9 Bcf, others about +5; PLAN §5e.4).
- Figure 2 (`g_info_ladder.png`): value of weather by information set and horizon, validation and test.
- Figure 3: coverage of 80 % intervals, Gaussian vs split conformal, validation and test (fig4 + `g_test_coverage.png`).
  One sentence on the selected intervals (`results/test_intervals.csv`, `selected=True`) and the ACI null
  (`results/validation_aci_gamma.csv`).
- One sentence on diagnostics (unbiased, MZ slope ≈ 1 at h = 1, heavy tails; `results/diagnostics_out_of_sample.csv`)
  and on the Christmas-week misses (PLAN §5f), pointing to Appendices C and D.

**6 Limitations and conclusions.** Taken from guide §14: final vintage; rule-based pre-2025 dates; next-morning CPC
assumption (lag-2 cost); CONUS weather; no supply/LNG/power-burn/holiday inputs; TVP innovations correlated at annual
lags; validation is not untouched for the novel candidates; §5.5 misspecified; holdout power (about 80 / 390 weeks);
single test window. Unresolved experiments with a completion plan: the holdout (state the number of weeks scored by the
deadline) and `ols_nl_ar1` (only by a labelled post-test amendment). **Response to review:** Table 4 maps each item of
human feedback to its action. Feedback must come from the student; none exists on disk. Conclusion: three sentences
matching the claims ledger (guide Table 25, after the A8-13 fix).

**7 AI-use disclosure.** (a) Tools: Claude (Anthropic), model Claude Opus 5.5 via Claude Code (per the commit
trailers), including sub-agents run with the course prompt cards. (b) Tasks: data loaders, models, backtest, tests,
figures; the contract text, plan, scope review, the 34-page guide; both Card 7.7 audits (same AI family, so these are
not independent human review). (c) Verification: what the student personally re-ran and hand-checked, using the guide
§16 checklist (to be done and recorded; nothing is recorded yet); the 14 tests; independent re-derivation by the AI
auditor. (d) Important corrections found by auditing AI output: the preliminary audit's five failures (missing
error-correcting baseline; drifting avg5; wrong weather window; calendar; test-statistic leak and post-hoc rule,
`PLAN.md:169-175`); the final audit's corrections (false "cap never bound"; "untouched" and "established" overclaims; drift
attribution; vacuous dry-run assertion; stale docstrings; `audit_7.7_final.md` §1 checks 17, 18, 21, 22).

**References.** None exist. Minimum set: EIA WNGSR methodology; NOAA CPC degree-day documentation; Diebold & Mariano
(1995); Harvey, Leybourne & Newbold (1997); Holm (1979); Newey & West (1987); Künsch (1989) block bootstrap; Hyndman &
Koehler (2006) MASE; Gneiting & Raftery (2007) or Winkler (1972) interval score; split conformal (Lei et al. 2018, or
Vovk et al. 2005); Gibbs & Candès (2021) ACI; Durbin & Koopman or Harvey for state space and Kalman filtering; Mincer &
Zarnowitz (1969); Ljung & Box (1978); the course text. Either cite the analyst-consensus claim or drop it.

---

## 6. Findings

`ID | Severity | Domain | Finding | Evidence | Why it matters | Confidence | Recommended fix | Rerun required?`

A8-01 | HIGH | Compliance (req 1–5) | No manuscript, NeurIPS template, `.bib` or page-limited draft exists. Requirements 1, 2, 3, 4 and 5 are entirely open. | §0 `find` results: no `.tex`/`.sty`/`neurips*`/`.bib` for this project since 2026-08-01 in the project, `~/Downloads`, `~/Documents` or `~/Desktop`. | The deliverable is the paper. The research artifacts alone satisfy none of the format requirements. | High | Start from the NeurIPS style (`final`/`preprint` option) and use the §4 budget and §5 outline. | No

A8-02 | HIGH | Compliance (req 4) | No video recording and no link. | §0 search; "video" absent from the course PDFs and project docs. | A hard requirement with no partial credit route: a clickable, labelled link must be on page 1. | High | Record the video, host it with public or course-visible access, add `\href` labelled "Video" under the abstract, and test the link logged out. | No

A8-03 | HIGH | Reproducibility (req 11) | No accessible code link: the repository has no remote. | `git remote -v` → empty; `SCOPE_REVIEW.md:15` ("No accessible code link: the repository is local only"). | Readers cannot obtain the code. External timestamps for the "test opened once" sequence (`ebc1180` … `d28bdc8`) also cannot exist, because all commit times come from the local clock (`results/prospective/README.md`). | High | Push to a repository the student controls, or attach an archive, and cite the URL with the exact commit. State in the paper that commit times are local-clock. | No

A8-04 | MEDIUM | Reproducibility / review record | The corrected text and both newest review artifacts are uncommitted: `docs/audit/audit_7.7_final.md` and `docs/guide/` are untracked; the corrections in `docs/PLAN.md`, `docs/SCOPE_REVIEW.md` and the `natgas/models.py` docstring are uncommitted. | `git status --short` (` M docs/PLAN.md`, ` M docs/SCOPE_REVIEW.md`, ` M natgas/models.py`, `?? docs/audit/audit_7.7_final.md`, `?? docs/guide/`); `git ls-files` lists only the preliminary audit. `README.md:7` says "the Card 7.7 audit" (singular). | The paper's review response and corrected claims would rest on files absent from the cited history. | High | Commit them (the student decides) before the paper cites a commit. Update the README pointer to both audits. | No

A8-05 | MEDIUM | Reproducibility | No documented, runnable command regenerates the test tables from the saved forecasts. `--open` refuses when `results/test_forecasts.csv` exists, and its error message says to "rerun phase 2 only from the saved forecasts", but no such mode exists. The README omits `run_test.py` and `run_diagnostics.py`. | `run_test.py:165-188` (only `--dry-run` / `--open`; `raise FileExistsError(...)` before `analyse("test", ...)`); `README.md:13-20` (stops at `make_figures.py # figures/fig1-fig4`; fig5–6 come from `run_diagnostics.py`). | Requirement 11 asks for steps. A reader cannot reproduce Tables 3–4 from the repo without editing code, and the obvious workaround (deleting the forecasts) would re-open the test. | High | Add an analysis-only flag that reads the saved test forecasts and calls `analyse` (no forecasting), labelled as a post-test tooling change. Alternatively, document a one-line Python call. List `run_diagnostics.py` and `docs/guide/build_guide.py` in the README. | No (verify the outputs diff to zero)

A8-06 | MEDIUM | Reproducibility / data | Raw data cannot be refetched to the bytes used: EIA dnav holds the latest vintage and the raw files are not committed. `natgas/fetch.py` still claims it "rebuilds data/raw/ exactly". | `natgas/fetch.py:3` vs `README.md:22-24` ("a later fetch can differ slightly"); `.gitignore` excludes `data/raw/`; 67 SHA-256 hashes are recorded only in `results/prospective/manifest_2026-11-25.csv`. | Exact replication of the validation and test numbers depends on files only this machine has. | High | Archive the 67 public-domain raw files with the code release (or a data deposit), point to the manifest hashes in the paper, and fix the docstring. | No

A8-07 | MEDIUM | Reproducibility / claims | Several numbers used in the write-ups exist only in the AI auditor's scratch code outside the repo: `ols_nl`+AR(1) 14.32 vs 14.09 (p = 0.67); "62 % of weeks"; "about 80 / 390 weeks" of holdout power. They are hand-typed into the guide, contradicting `build_guide.py`'s "no number in the guide is typed by hand". | `docs/guide/guide_template.html:501,535`, `docs/guide/audit_section.html:12,35,38` (literal values); `docs/guide/build_guide.py:4-5`; scripts in `…/scratchpad/final/{extra.py,analysis.py}` (session scratch, "may be wiped" per `audit_7.7_final.md:17-19`). | These numbers carry the drift-claim rebuttal and the holdout plan. Unreproducible from the repo, they cannot be cited as evidence. | High | Copy the auditor's post-hoc scripts into a labelled `posthoc/` folder, commit their outputs as CSVs, and cite those. Otherwise drop the numbers from the paper. Correct the build_guide docstring. | Yes (post-hoc scripts only; validation-only or saved-forecast inputs; no test reopening)

A8-08 | MEDIUM | Compliance (req 3) | The existing paper outline and scope review track different requirement lists. PLAN §6 follows "the course's five required parts" (no Abstract, References or video; Data, Methods and Evaluation merged). SCOPE_REVIEW checks 9 items and omits the template, page limit, video, review feedback and the structure of the AI disclosure. | `PLAN.md:305-331`; `SCOPE_REVIEW.md:5-15`; neither list's source exists on disk (§0). | Writing from PLAN §6 would produce a non-compliant section structure, and SCOPE_REVIEW's "MET" labels overstate readiness. | High | Use the nine-section outline in §5. Revise SCOPE_REVIEW against the twelve requirements. | No

A8-09 | MEDIUM | Compliance (req 3) | There are no references, and the write-ups contain uncited claims. | No `.bib` (§0). `PLAN.md:150` "citation needed before the paper" (analyst consensus misses); the only named citation is Gibbs & Candès (`PLAN.md:78`). | References is a required section, and the methods (DM/HLN/Holm/NW/bootstrap/conformal/ACI/MASE/Kalman) all need attribution. | High | Build the reference list in §5. Cite or drop the consensus-accuracy claim. | No

A8-10 | MEDIUM | Presentation (req 8) | No figure is legible at NeurIPS width. Repository figures are 9–12 in wide with 7–10 pt text, which becomes about 3.2–6 pt at 5.5 in. The guide figures are about 8–10 in with 7–9 pt text, becoming about 4–5.6 pt. | `make_figures.py:23,42,65,94` and `run_diagnostics.py:112,139` (figsize); `docs/guide/charts.py:27` (font 9) and its per-figure sizes; pixel/dpi check: fig1 1650×900 @150, fig4 1800×570 @150, fig6 1800×1275 @150, `g_forest` 1638×545 @160. | Requirement 8 asks for "readable". Downscaled figures will not be. | High | Re-render at the target width (5.5 in full, 2.7 in half) with fonts ≥ 8 pt, as vector PDF or ≥ 300 dpi. | Figures only (no model rerun)

A8-11 | MEDIUM | Presentation (req 7, 8) | Figure content problems: titles baked into the images ("Figure N."); fig1 labels the open test "sealed/withheld"; fig3 shows debug "converged = True" and q values without units; fig6 has an unlabelled ACF lag axis and an unlabelled Q–Q y-axis, and pools validation and test; fig5 and fig6 time axes are unlabelled; fig2 ranks a non-deployable oracle bar among the candidates and uses a different oracle model (`ols_nl`) from the tables (`ols`, `tvp_nl`). | `make_figures.py:9,31,50,52,85,86,108`; `run_diagnostics.py:132,146-159`; images viewed. | Numbering conflicts, stale labels and missing units violate requirement 8. Pooling blurs requirement 7. | High | Remove embedded titles and put captions in LaTeX. Relabel the test as "test (opened once)". Add axis labels and units. Split or label pooled panels. Keep the oracle out of ranked displays. | Figures only

A8-12 | MEDIUM | Accuracy of source text | PLAN §3–§6 hold stale or contradictory method text that would carry into the paper if copied: `ols_nl` defined with "CDD × summer indicator" (code and contract use CDD²); candidates labelled PRELIMINARY/PLANNED although they were run; ACI and the information ladder called "novel candidates" (the contract's novel set is `ols_nl`/`tvp`/`tvp_nl`); DM described without HLN; extreme weeks without "training" threshold; pre-audit validation numbers (avg5 31.3, tvp 16.1, "Five observed days"); the block bootstrap "not yet run". | `PLAN.md:69-84, 105-107, 115-151, 148, 315`; vs `EVALUATION_CONTRACT.md:58,100,116`, `natgas/models.py:44-50`, `results/test_bootstrap.csv`. | The Methods section would misdescribe the frozen models and mix superseded numbers with final ones (requirement 7). | High | Write Methods and Evaluation from contract §4–§5 and guide §5/§7. Mark PLAN §3–§5 as superseded history. | No

A8-13 | MEDIUM | Claims (req 7, 9) | The guide's claims ledger, which the guide designates as the paper's claims map, overstates row 1: "Validation and test, every weather model; bootstrap intervals exclude zero". Saved bootstrap intervals exist only for the selected model per horizon, and no test DM or bootstrap of the other weather models against avg5 is saved. | `docs/guide/guide.html` §13 Table 25 row 1 (and "Every statement in a paper built from this project should map to a row here"); `results/test_bootstrap.csv` (5 rows: `tvp_nl` h = 1; `arima_fourier` h = 2, 4); `results/test_confirmation.csv` (references only `ols_ar1`/`arima_fourier`/`ols_nl`). | An unsupported inferential claim would enter the paper's lead finding. The MAE gap is large, so the claim is probably true, but it is not computed. | High (that it is uncomputed) | Reword to "every weather model has lower test MAE than avg5 at h = 1 (`test_scores.csv`); the selected model's bootstrap interval excludes zero". Alternatively, compute the others as a labelled post-test descriptive. | Optional (descriptive, from saved forecasts)

A8-14 | HIGH | Compliance (req 10) | There is no record of feedback received during review. The only "review" artifacts are two AI sub-agent audits, and PLAN plans a reviewer-recommendation table with nothing to fill it. | §0 searches; `PLAN.md:324-327`; `docs/audit/` holds only the AI audits. | Requirement 10 cannot be met from the machine's contents. Presenting AI audits as course review would misrepresent both the review and the AI use. | High that nothing is on disk; whether human feedback was ever received is unknown | The student must supply the instructor, TA or peer feedback (proposal, checkpoint, draft review) and map each point to an action in Table 4. List the AI audits separately, under AI use and integrity. If no human feedback was given, state that. | No

A8-15 | HIGH | Compliance (req 12) | The AI-use disclosure is an unfinished draft: no model or version; the verification section is a to-do list ("To be checked personally by the author"); no list of corrections; it omits that the contract, plan, scope review, guide and both audits were AI-generated, and that the auditor was the same AI family. | `PLAN.md:357-371`; `git log --format=%B | grep -c 'Co-Authored-By: Claude'` = 10 = all commits; `docs/guide/guide.html` §14 "Finish the AI disclosure". | Requirement 12 explicitly requires how code and claims were verified and the important corrections. Today nothing documents a human check of any number. | High | Write the four-part disclosure in §5 (section 7). The student must actually run and record the guide §16 checks (re-derive a few forecast rows, a few MAE cells, the release dates, the series definitions) and report what they found. | No (the human checks are new work, not model reruns)

A8-16 | LOW | AI disclosure accuracy | PLAN §7 describes an 11-stage card-by-card sub-agent pipeline (Cards 1.3–7.6). Only the Card 7.7 stage produced outputs; the cards appear as checklist references in the code. | `PLAN.md:333-355`; `docs/audit/` holds only the two 7.7 audits; card references at `natgas/models.py:11,131`, `natgas/backtest.py:1,110`, `choose_arima.py:1`. | A disclosure or paper that borrowed PLAN §7 would claim audit stages that never ran. | High | Describe only what was run: two Card 7.7 audits, with the cards used as design checklists. | No

A8-17 | MEDIUM | Compliance (req 2, 5) | The material is about four times the six-page budget, with no prioritization yet, so essentials risk moving to appendices. | Guide 34 pp / 12,452 words; PLAN 5,973 words; guide Tables 1–27. | The honest framing depends on short but essential items (§3 list). | High | Adopt the §4 budget and the §3 must-stay list. | No

A8-18 | LOW | Reproducibility | Only the 8 direct dependencies are pinned; transitive ones (e.g. `patsy`, `python-dateutil`, `formulaic`) and the Python patch version are not. | `requirements.txt`; `.venv/bin/pip freeze` (Python 3.12.2; `patsy==1.0.3`, `python-dateutil==4.0.0`, …). | Minor drift risk in statsmodels/ARIMA numerics. | Medium | Commit a `pip freeze` lock file and state Python 3.12.2. | No

A8-19 | LOW | Reproducibility | Runtime and seeds are only partly documented. The bootstrap seed is fixed (20261130, `run_test.py` docstring), Nelder–Mead is deterministic, and run times appear only in the audit (validation ≈ 83–98 s). | `run_test.py:14`; `audit_7.7_final.md` check 3. | Reproducibility statements in the paper need settings and costs. | Medium | Add a "Settings" line to Appendix H: seed, refit cadence, γ grid, cap of 104, hardware and runtimes. | No

A8-20 | MEDIUM | Presentation (req 7) | The guide's bootstrap forest plot shows the validation tvp_nl − ols_ar1 interval [−2.83, −0.23] excluding zero next to the contract's "not supported" (Holm 0.080). `g_val_vs_test.png` uses unshared x-axes that inflate h ≥ 2 gaps. | `results/dryrun_validation_bootstrap.csv` row 2; `results/validation_selection.csv` row h = 1 `tvp_nl` (`p_holm` 0.0798); `docs/guide/fig/g_forest.png`, `g_val_vs_test.png` viewed. | Readers will see a contradiction in the central claim. | High | In the caption: the bootstrap is a contract §7 sensitivity, unadjusted for the three novel comparisons, and it is not the §5.3 gate. Share axes or drop `g_val_vs_test`. | No

A8-21 | LOW | Template | NeurIPS styles default to anonymous submission mode (no author name, line numbers), and recent years append a mandatory paper checklist. Whether the course wants either cannot be verified. | No course instructions on disk (§0). | Wrong mode could hide the author or the links, or add unneeded pages. | Medium | Use the `final`/`preprint` option, and ask the instructor about the checklist. | No

---

## 7. Recommended changes, in order

1. Ask the student for: the course's written final-project instructions and template year; any human review feedback
   (for requirement 10); the deadline (it sets how many holdout weeks can be scored).
2. Commit the uncommitted corrections, the final audit and the guide (A8-04). Make the code accessible and cite the
   commit (A8-03). Archive the raw files with their hashes (A8-06).
3. Commit the auditor's post-hoc scripts and outputs under a labelled folder, or drop those numbers (A8-07). Fix the
   ledger's row 1 (A8-13). Add a phase-2-only analysis command and complete the README steps (A8-05).
4. Re-render Figures 1–3 at 5.5 in from the guide versions: information timeline, information ladder, and a combined
   validation + test coverage figure. Strip embedded titles and fix labels and units (A8-10, A8-11, A8-20).
5. Write the paper to the §5 outline and §4 budget, using the contract and guide (not PLAN §3–§5) as the methods source
   (A8-08, A8-12, A8-17). Build the references (A8-09).
6. Do the personal verification checks (guide §16), then write the four-part AI disclosure (A8-15, A8-16).
7. Record and link the video on page 1 (A8-02). Compile, check that the main text is ≤ 6 pages, and click every link.

---

## Summary

Counts by severity: **CRITICAL 0 · HIGH 5 · MEDIUM 12 · LOW 4** (21 findings).

Top findings:
- **No paper, template, references or video exist (A8-01, A8-02, A8-09).** Requirements 1–5 are open. The research
  material is sound for requirements 6, 7 and 9, but it is about four times too long and is spread across the contract,
  PLAN, guide and audits.
- **Review feedback (A8-14):** the only review artifacts are two AI audits. The student must supply any instructor or
  peer feedback, or state that none was received.
- **AI disclosure (A8-15):** a draft with the verification section unwritten. The commit record (10/10 commits
  co-authored by Claude) and the two audits provide the "corrections" content.
- **Reproducibility (A8-03 to A8-07):** there is no code remote; the final audit, guide and corrected PLAN are
  uncommitted; no command regenerates the test tables; the data vintage cannot be refetched exactly; and the key
  post-hoc numbers (14.32 vs 14.09, about 80 weeks) live only in auditor scratch code.
- **Figures (A8-10, A8-11, A8-20):** none is legible at 5.5 in (about 3–6 pt text). They have baked-in titles and stale
  "test sealed" labels, and the validation bootstrap plot appears to contradict "not supported" unless the caption explains it.
- **Source text hazards (A8-12, A8-13):** PLAN §3 misdefines `ols_nl` (CDD × summer vs CDD²) and still holds
  pre-audit numbers. The guide's claims ledger asserts bootstrap evidence for "every weather model" that was never computed.

Report path: `/Users/ianlent/ml4ts_natgas/docs/audit/multi/agent8_compliance.md`
