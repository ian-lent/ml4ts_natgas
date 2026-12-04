# Shared brief for the multi-agent audit (2026-12-01)

## The project
ML4TS course project, standalone repo `/Users/ianlent/ml4ts_natgas` (git; HEAD d28bdc8+later commits; the working tree also has
UNCOMMITTED edits to docs/PLAN.md, docs/SCOPE_REVIEW.md, natgas/models.py (docstring only), plus untracked docs/audit/audit_7.7_final.md
and docs/guide/). Task: forecast the weekly EIA Lower-48 net change in working gas storage (`d_l48`, Bcf) at h = 1, 2, 4 report weeks,
from EIA storage history and NOAA CPC daily degree days. Python: `/Users/ianlent/ml4ts_natgas/.venv/bin/python -W ignore`.
Tests: `.venv/bin/python -W ignore -m pytest -q tests` (~1 min, 14 tests).

## What exists (audit THESE; trust none of them)
- Code: natgas/{data,info,models,backtest,intervals,prospective,fetch}.py; choose_window.py, choose_arima.py, run_validation.py,
  run_intervals.py, run_test.py, run_diagnostics.py, make_figures.py; tests/.
- Raw data: data/raw/ (EIA NW2_EPG0_SWO_*_BCFw.xls; CPC data/raw/cpc/{year}_{UtilityGas.Heating|Population.Cooling|Population.Heating}.txt).
- Outputs: results/*.csv (validation_*, test_*, warmup_*, dryrun_validation_*, diagnostics_*, prospective/), results/test_run_log.txt,
  figures/fig1..fig6.png, results/preliminary/ (pre-audit run, superseded).
- Contract (pre-registration): docs/contract/EVALUATION_CONTRACT.md (+ Amendment 1).
- Prior audits: docs/audit/audit_7.7_preliminary.md, docs/audit/audit_7.7_final.md.
- Write-ups (the ONLY manuscript-like material): docs/PLAN.md (plan + results §5c–5f), docs/SCOPE_REVIEW.md, README.md,
  docs/guide/ML4TS_natgas_methods_and_results.pdf (34-page teaching/audit guide; HTML source docs/guide/guide.html; built by
  docs/guide/build_guide.py from guide_template.html + audit_section.html).
- Course materials: ~/Downloads/ML4TS-Chapter-0*-HTML/, chapter-0*-reading.pdf; prompt cards copied to docs/prompt_cards/.

## What does NOT exist (do not invent it)
- **No paper/manuscript has been drafted.** No NeurIPS template file, no video recording/link, no references list, no course
  reviewer feedback document was found on this machine. Treat paper-only requirements as "cannot be verified / not yet done",
  and assess whether the existing work and write-ups give a sound basis for writing the paper.

## Assignment requirements (hard constraints for the eventual paper)
1 NeurIPS-style template; 2 ≤ 6 pages excluding references and appendices; 3 sections: Abstract, Introduction and research
question, Data and temporal prediction setup, Methods and baselines, Evaluation design, Results, Limitations and conclusions,
AI-use disclosure, References; 4 clearly labeled clickable link to the recorded video on page 1; 5 essentials in the main six
pages; 6 completed experiments and relevant baselines on comparable evaluation cases; 7 validation vs final test distinguished;
8 readable labeled figures/tables with captions, units, interpretations; 9 limitations, negative/inconclusive findings, unresolved
experiments; 10 address feedback received during review; 11 reproducibility (code, data sources, settings, steps); 12 AI-use
disclosure (tools, tasks, how code and claims were verified, important corrections after auditing AI output).

## Hard rules for every agent
- Do NOT run `run_test.py --open` and do NOT call `natgas.backtest.run(..., unseal=True)`: the final test was opened once.
  You MAY recompute anything from the saved results/test_*.csv and from raw data with your own code.
- You MAY run `natgas.backtest.run` over validation dates (2020-01-03..2023-12-29) or sub-windows.
- Do NOT edit, create or delete any project file except your own report at the path given in your task. Do not commit.
  Do not overwrite results. Scratch work goes in /private/tmp/claude-501/-Users-ianlent-tal-rep/bc2ee21c-c048-4c0d-8ed7-9c9fde9df7bd/scratchpad/multi/<your-agent-id>/.
- No network access unless your task says otherwise.
- Evidence over confidence: every finding cites a file:line, a CSV cell, a command and its output, or a recomputation.
  Distinguish confirmed errors, suspected problems, and unverified assumptions. Never fabricate.

## Finding format (use for every finding in your report)
`ID | Severity (CRITICAL/HIGH/MEDIUM/LOW) | Domain | Finding | Evidence (file:line / command+output) | Why it matters | Confidence | Recommended fix | Rerun required?`
Severity: CRITICAL invalidates a major result; HIGH materially undermines credibility; MEDIUM reduces rigor/reproducibility/
interpretability; LOW presentation/documentation.
End your final message with a concise summary: counts by severity, the top findings, and your report path.
