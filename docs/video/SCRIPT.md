# Video script (≈ 640 words, about 4:45)

Read aloud from this page. Times are targets; each block matches one slide of `deck/ML4TS_natgas_video.pptx` and is also that slide's speaker note. Every number was checked against `results/` on 2026-12-13.

**[0:00–0:25] The question.** *Slide 1: the weekly change, 2010–2026*
Every Thursday at 10:30 Eastern, the Energy Information Administration prints one number: how much natural gas went
into or out of storage in the Lower 48 over the previous week. Gas prices move on the gap between that print and what
traders expected, and the yardstick everyone quotes is the five-year average for the same week. My question: using only
public data available at each release, how much better than that yardstick can we forecast it, one, two and four
reports ahead?

**[0:25–1:00] Timing.** *Slide 2: what is known at a release*
The target is the weekly change in Lower-48 working gas, in billion cubic feet: 881 weeks since 2010, from about plus
130 in early summer to minus 359 in the worst cold snap. EIA measures stocks on Friday morning, so a report week is the
gas days Friday through Thursday. I forecast at the previous Thursday's release. By then six of the target week's seven
days have already happened, so I use NOAA's observed heating degree days for those and climatology for the rest. Two
and four weeks ahead, the weather is all climatology.

**[1:00–1:40] Evaluation design.** *Slide 3: splits and the commit timeline*
The data are split by time: training 2010 to 2019, validation 2020 to 2023, and a final test from January 2024. Every
forecast uses only what was published at its origin, and every model is scored on the same weeks. Before the test, I
committed an evaluation contract to git that fixed the models, the metric and the selection rule; the test script was
committed next, and the test was opened exactly once. I also re-ran everything with weather arriving two days late,
which is what NOAA's files actually show.

**[1:40–2:15] Methods.** *Slide 4: two ways to use the same weather*
The baselines run from persistence and the five-year average to an ARIMA with seasonal Fourier terms. The real contest
is between two ways of using the same weather. The strongest pre-specified baseline is a static regression on degree
days and seasonal terms, plus a one-week error correction. The challenger lets the intercept and weather coefficients
drift week to week as random walks, estimated with a Kalman filter, with a nonlinear response to cold. That model was
selected on validation.

**[2:15–2:50] Main result.** *Slide 5: test error one week ahead*
One week ahead, on the test, the selected model's mean absolute error is 13.3 Bcf. The five-year average's is 31.4, so
public weather cuts the error by 58 percent. With the realistic two-day weather delay it is 16.0. Every weather model
beats every model without weather, and the Kalman model also beats the static regression with error correction, at
16.4, with a Diebold–Mariano p-value of 0.0002.

**[2:50–3:30] Is it the drift?** *Slide 6: the ablation*
Then I tested where that gain comes from, after the test, and labelled it as post-test. A static nonlinear regression
with error correction scores 14.1, and its difference from the Kalman model is not significant. Letting only the
intercept drift scores 13.5. So the nonlinear cold response and the error correction carry most of the gain; I cannot
attribute it to drifting coefficients. And on validation the gain over the baseline was not significant after Holm
correction, so under my own contract the claim stays "selected and test-significant", not "supported".

**[3:30–3:55] Beyond one week.** *Slide 7: error by horizon*
Two and four weeks ahead, nothing deployable beats the five-year average. If you give the model the weather that
actually happened, the two-week error drops to 13.0, so the missing input is a weather forecast. I did not measure how
much a real forecast would recover.

**[3:55–4:30] Limitation.** *Slide 8: interval coverage by season*
The main limitation is uncertainty. Split-conformal 80 percent intervals cover about 80 percent overall, but not by
season: two and four weeks ahead they cover only about half of winter weeks and nearly all summer weeks. Calibrating
within each season, done after the test, brings both seasons back to about 80 percent, with winter intervals roughly
twice as wide. Other limits: one test window, timestamps from my own computer until the repository went public, and no
weather forecast as an input.

**[4:30–4:50] Conclusion.** *Slide 9: what holds and what is open*
So: public weather is worth about 18 Bcf a week one report ahead, the drifting structure matters less than it first
appeared, and intervals have to respect the season. A prospective holdout is running; one week is scored so far, and
the contract fixes its test at 87 weeks. The code, data snapshot, tests and AI-use disclosure are in the public
repository linked on the paper's first page.
