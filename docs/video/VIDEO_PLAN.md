# Five-minute video: plan, reading list, script, slide ideas

Rubric line for the video (15 pts): *communicates the question, data, methods, main result, and limitation clearly
within five minutes.* The video is also the fastest way a grader forms a view of the other rubric lines, so the script
touches each of them once, in rubric order.

Every number below was checked against `results/` on 2026-12-13. Guide = `docs/guide/ML4TS_natgas_methods_and_results.pdf`
(page numbers are the PDF's). Paper = `paper/Ian_Lent_NeurIPS-draft-paper.pdf`.

## 1. What matters most, by rubric line, and where to read it

| Rubric line (pts) | The one thing the video must land | Read in the guide | Paper |
|---|---|---|---|
| Problem formulation (10) | The question in one sentence, and why it matters: EIA's Thursday number moves gas prices, and the market's yardstick is the five-year average | p. 3, §1 "The question, in one page"; p. 2 "The short version" | §1 |
| Data, target, horizon (10) | Target = weekly change in Lower-48 storage (Bcf); report week = gas days Fri–Thu; origin = the previous Thursday release; h = 1, 2, 4 reports; weather = NOAA gas-home-weighted HDD | p. 4, §2 "Timing is the whole game" (Figure 2); p. 5, §3 (Tables 1–2) | §2, Figure 1 |
| Leakage-resistant evaluation (15) | Rolling origin; frozen contract committed before the test; test opened once; equal cases (209 / 151); weather only up to the cutoff, climatology after; lag 1 vs lag 2 | p. 7, §4 (Table 3, leakage routes and guards); p. 15, §7 (Figure 8); p. 18, Table 10 (commit timeline) | §4 |
| Methods and baselines (15) | Six baselines from naive to ARIMA; static weather regression + error correction (`ols_ar1`); Kalman time-varying coefficients (`tvp`, `tvp_nl`) | p. 9, §5 (Table 4, the candidates; eq. for the Kalman model); p. 13, §6 worked forecast | §3, eqs. 1–2 |
| Results (20) | 13.26 vs 31.37 Bcf at h = 1; beats `ols_ar1` (p ≤ 0.0003 at both lags) **but** the ablation shows drift is not the cause; nothing beats the benchmark at h ≥ 2 | p. 19, §9 (Tables 11–12); p. 21, §10 (Table 13, Figure 10 ladder, Table 14); p. 33, §15b (Table 28 ablation) | §5, Tables 1–2, Figure 2 |
| Limitations and conclusions (10) | Intervals right on average, wrong by season; one test period; validation did not confirm (Holm 0.080); local timestamps; no weather forecast | p. 24, §11; p. 28, §13 (Table 25 claims ledger); p. 30, §14; p. 34, §15c (Table 31) | §6, Figure 3 |
| Clarity, reproducibility, AI disclosure (5) | Public repo; snapshot + manifest; 17 tests; AI did the code, you checked 13 items | p. 36, §16; Appendix A | §7, Appendix A |

If you read only five things: guide p. 2 (short version), p. 4 (timing), p. 21–22 (test results), p. 28 (claims ledger),
p. 34–35 (season-conditional fix).

## 2. Script

The script is in [`SCRIPT.md`](SCRIPT.md) (reading copy: `SCRIPT.pdf`): about 640 words, one block per slide, each block
also the speaker note on its slide.

## 3. Slides

Built: [`deck/ML4TS_natgas_video.pptx`](deck/ML4TS_natgas_video.pptx), 9 slides plus 2 appendix slides, editable in
PowerPoint. Every number comes from `deck/deck_data.json`, which `deck/deck_data.py` reads from `results/` and
`posthoc/out/`; `deck/build_deck.js` builds the deck and `deck/color_bars.py` colours the ranking chart.

| # | Headline | Visual |
|---|---|---|
| 1 | How much better than the five-year average can public data forecast Thursday's gas storage number? | Native line chart of all 881 weekly changes |
| 2 | When we forecast, six of the target week's seven gas days have already happened | Paper Figure 1 (information timeline) + definitions |
| 3 | The test was opened once, after the rules were committed | Proportional split bar + 30 Nov commit timeline + four leakage guards |
| 4 | Static weather response, or one that drifts? | Two model cards with the equations |
| 5 | Public weather cuts the one-week error by 58% | 13.3 callout + native ranked bar chart of test MAE |
| 6 | Most of the gain survives without drifting coefficients | Ablation table + the contract verdict (validation Holm 0.080) |
| 7 | Beyond one week, nothing deployable beats the five-year average | Native line chart of MAE by horizon |
| 8 | Intervals are right on average and wrong by season | Native coverage-by-season chart with the 80% line |
| 9 | Public weather is worth about 18 Bcf a week one report ahead. The rest is still open. | Holds / does not hold / open |
| A1–A2 | Full test MAE table; data, reproducibility and AI use | Table; three text columns |

## 4. Checkpoint requirements (do not skip)

- The paper's page 1 currently says "Video: to follow". The checkpoint requires a working, clickable link instead. After
  recording, replace it with `\href{URL}{URL}` in `paper/paper.tex` line 31 and rebuild (`cd paper && tectonic -X compile paper.tex`).
- Host it where course staff can watch without requesting access (for example, YouTube unlisted, or Penn Box / Google
  Drive with "anyone with the link can view"). Then open the exported PDF, click the link in a private/incognito
  window, and confirm it plays.
- Keep it at or under 5:00; aim for 4:40 so a slow take still fits.
