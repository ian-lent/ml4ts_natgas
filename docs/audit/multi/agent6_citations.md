# Agent 6: Literature, citation and claim verification audit

Agent id: agent6. Date: 2026-12-01. Scope: the scholarly and factual claims in `docs/PLAN.md`, `docs/contract/EVALUATION_CONTRACT.md`,
`docs/guide/guide.html` (via its text) and the `natgas/*.py` docstrings, plus building a verified reference base for the paper.

**How things were checked.** Network use was limited to public pages: the Crossref REST API (`api.crossref.org/works/<DOI>`,
generic User-Agent, no personal data), arXiv, NeurIPS/PMLR proceedings pages, OTexts (FPP3), EIA (`ir.eia.gov`, `eia.gov`),
NOAA CPC (`cpc.ncep.noaa.gov`, `ftp.cpc.ncep.noaa.gov`), the R `forecast` package source on GitHub, and web search. Downloaded
PDFs were placed in their own directories under the scratchpad and only text-extracted (`pdftotext`). Local recomputations used
only the saved `results/*.csv` and raw data; no test was reopened and no project file other than this report was written.
Scratch: `/private/tmp/claude-501/-Users-ianlent-tal-rep/bc2ee21c-c048-4c0d-8ed7-9c9fde9df7bd/scratchpad/multi/agent6/`.

**Status vocabulary.** VERIFIED (source read and supports the claim); REASONABLE (interpretation consistent with verified sources
but not stated by them); UNSUPPORTED (no source found or given); CONTRADICTED (a verified source or the data says otherwise).
Where I could confirm only the bibliographic record and abstract, not the full text, the table says so.

---

## 1. Summary

- Every method the write-ups rely on has a real primary source, and the code implements it correctly where I could check the
  formula: the HLN factor in `dm_test`, the Newey–West Bartlett weights, Holm, the ⌈(n+1)(1−α)⌉ conformal rank, the Gibbs–Candès
  ACI update and its α_t ≤ 0 convention, and the Winkler/Gneiting–Raftery interval score. No reference list exists yet; §6 below
  is a verified one.
- **The most important factual problem (HIGH):** the "NOAA posts each day by the next morning" assumption behind the headline
  h = 1 numbers and the "six of seven gas days observed" claim is contradicted by two direct observations of the CPC file
  (it carried data only through day D−2 on the morning and afternoon checked). If that holds, the lag-2 sensitivity (already
  computed) is the realistic deployable result.
- **A target-definition issue nobody has flagged (MEDIUM):** `d_l48` is a level difference, which includes EIA's reportable
  reclassifications. The week ending 2021-06-11 (EIA net change +16 Bcf, implied flow +67 Bcf, a 51 Bcf Pacific reclassification)
  sits in the guide's "eight largest misses" table as a model failure. It is a data artifact.
- **Unsupported claims (MEDIUM):** "analyst consensus misses are roughly single-digit Bcf" and "because analysts use daily
  pipeline flow data" have no source; I found none.
- **Novelty (MEDIUM):** none of the "novel candidates" is novel as a method, and weather regressions for storage are standard
  (EIA STEO; Chen, Hartley & Lan 2023). The defensible contribution is the evaluation design. Wording must change.

Counts: CRITICAL 0, HIGH 1, MEDIUM 4, LOW 8.

---

## 2. Findings

`ID | Severity | Domain | Finding | Evidence | Why it matters | Confidence | Recommended fix | Rerun required?`

**A6-01 | HIGH | Factual claim / data timing | The write-ups assert that CPC posts a day's degree days "the next morning" (natgas/info.py:5-6 "CPC posts a day's degree days the next morning; an assumption"; guide.html:155 "Weather is observed daily and posted by NOAA the next morning"; PLAN.md:22, 25; contract §2 "Daily values through origin − 1 day (primary)"). Two direct observations show a two-day lag instead.**
- Evidence 1 (project's own data): `stat` of `data/raw/cpc/2026_UtilityGas.Heating.txt` = 2026-11-30 16:28:55 EST, and its last date column is `20261128`. So at 4:28 p.m. on Monday 30 Nov, Sunday 29 Nov was not yet posted.
- Evidence 2 (live server): `curl -sI https://ftp.cpc.ncep.noaa.gov/htdocs/degree_days/weighted/daily_data/2026/UtilityGas.Heating.txt` → `Last-Modified: Tue, 01 Dec 2026 08:07:26 GMT`, fetched at 13:52 GMT (08:52 ET). The file's last date column is `20261129`. So on Tuesday morning, Monday 30 Nov was not posted.
- Why it matters: at a Thursday 10:30 ET release, a D+2 posting gives weather through Tuesday, i.e. 5 observed gas days at h = 1, not 6 (4 on a Wednesday release). The contract's lag-2 sensitivity is then the deployable case: `tvp_nl` test h = 1 MAE 16.02, not 13.26 (guide Table 17; PLAN §5e item 7). It stays the best model, so the ranking holds, but the headline number, "six of seven days", and "deployment permitted, conditional on next-morning posting" (guide.html:586) rest on an availability that was not observed. The prospective issue of 2026-11-25 used weather fetched on 2026-11-30, so its "cutoff Tuesday 24 Nov" inputs may not have existed at the Wednesday release either.
- Confidence: medium. Two snapshots, both in one week; posting could differ on other weekdays.
- Fix: log `Last-Modified` and the last date column of the CPC file at least daily for 4+ weeks, including Wednesday and Thursday mornings before 10:30 ET. If D+2 is confirmed, report the lag-2 results as the deployable headline in the paper and describe lag-1 as "assumes next-morning posting, not observed". For the prospective holdout, fetch CPC at issue time before the release and record the last available date in the manifest.
- Rerun required: no new backtest (lag-2 runs exist). Change to the prospective procedure: yes.

**A6-02 | MEDIUM | Target definition / factual | `d_l48` = S_t − S_{t−1} from dnav levels (natgas/data.py `load_storage`; contract §1). This is EIA's "net change", which includes reportable reclassifications between base and working gas. The market-relevant "implied flow" excludes them. The write-ups mention reclassifications only as a vintage issue (PLAN.md:58; guide.html:199). They never say the target itself contains non-flow jumps.**
- Evidence: EIA Notes and Definitions (https://ir.eia.gov/ngs/notes.html): net change "reflects all events affecting working gas in storage, including injections, withdrawals" and reclassifications; implied flow excludes reclassifications of "4 billion cubic feet (Bcf) or more". EIA Natural Gas Weekly Update, 17 June 2021 (https://www.eia.gov/naturalgas/weekly/archivenew_ngwu/2021/06_17): week ending 2021-06-11, net injection 16 Bcf, "The implied flow for the week is an increase of 67 Bcf", with a 51 Bcf working-to-base reclassification in the Pacific region. Project data: `d_l48` 2021-06-11 = 16.0 and `d_pacific` = −40.0.
- `results/validation_forecasts.csv`, h = 1, target 2021-06-11: every model misses by −53 to −82 Bcf (`tvp_nl` −53.6, `ols_ar1` −59.8, `avg5` −72.6). Guide Table 24 (guide.html:486) lists this week among the "eight largest tvp_nl misses", and the Figure 13 caption (guide.html:438) explains the worst misses only by late weather breaks and holidays.
- Search results also reported a +4 Bcf South Central reclassification in August 2021 (secondary source; not checked against EIA).
- Recomputed: treating that one week as implied flow (+51) lowers every validation MAE by about 0.25 Bcf. The h = 1 DM p for `tvp_nl` vs `ols_ar1` is unchanged (0.0399), because both errors shift equally. The artifact also enters the next week's AR(1) correction and TVP state update.
- Why it matters: it mislabels a data artifact as a forecast failure, and the paper's description of the target is incomplete.
- Confidence: high for the 2021-06-11 week. The full set of affected weeks is unknown.
- Fix: use EIA's revisions-and-reclassifications file, maintained since Nov 2015 (https://ir.eia.gov/ngs/revisions.html), to list every reclassification week in 2010–2026. State in the Data section that the target is EIA's net change including reclassifications. Annotate Table 24. Optionally report an implied-flow sensitivity recomputed from the saved forecasts, labelled post-test.
- Rerun required: no (disclosure, plus an optional recomputation from saved CSVs).

**A6-03 | MEDIUM | Unsupported claim | PLAN.md:150: "Published analyst consensus misses are reported to be roughly single-digit Bcf (citation needed before the paper), because those analysts use daily pipeline flow data." Guide.html:506 also says "analysts use daily pipeline flows".**
- Evidence: an extended web search found no published statistic of mean absolute consensus error, only per-week news items. The abstracts of the two academic studies of analyst storage forecasts, Gay, Simkins & Turac (2009, doi:10.1002/fut.20368) and Ederington, Lin, Linn & Yang (2019, doi:10.5547/01956574.40.5.lede), give no Bcf magnitude. Nothing verified says that consensus contributors rely on pipeline flow data.
- Why it matters: it would be a fabricated comparison point in the paper, and it is used to frame the model's error floor.
- Confidence: high that the claim is unsupported as written.
- Fix: delete both the magnitude and the causal "because". Replace with something like: "We do not compare against the analyst consensus, which is not publicly archived. Gay et al. (2009) and Ederington et al. (2019) show that analyst storage forecasts carry information beyond seasonal patterns and past storage flows." Quote a magnitude only after computing it from an archived consensus series.
- Rerun required: no.

**A6-04 | MEDIUM | Novelty claims | The "Novel candidate 1–4" labels (PLAN.md:69, 74, 76, 81), the ★ "novel" column (guide §5) and "Novel" in contract §4 describe established methods.**
- The TVP regression is the random-walk-coefficient state-space model (Harvey 1989; Durbin & Koopman 2012; Kalman 1960).
- The nonlinear degree-day response is standard in gas-demand modelling (Timmer & Lamb 2007; Soldo 2012 review).
- Split conformal and ACI are Lei et al. (2018) and Gibbs & Candès (2021).
- Weather regressions for storage are used by EIA itself: STEO (2015) says "Temperature is the most significant independent variable in inventory models" and its inventory equations use HDD/CDD and NOAA forecasts. Chen, Hartley & Lan (2023) use HDD/CDD to explain "weekly changes in NG in storage" and use econometric expectations "instead of historical averages".
- A public, unreviewed repository (https://github.com/HughFOD/gas-storage-forecast) reports a walk-forward ridge regression on weather at 13.1 Bcf against 31.3 Bcf for the five-year average, "58% smaller". That is almost identical to this project's headline (13.26 vs 31.37, 58%).
- Why it matters: a paper that calls these methods novel invites an easy reviewer rejection. The h = 1 "weather beats the five-year average" result is expected, not new.
- Confidence: high.
- Fix: in the paper, call them "proposed candidates" (and explain that "novel" is a label in the pre-registered contract). Claim novelty, if at all, only for the evaluation design:
  - a pre-registered rolling-origin protocol with a sealed test and a live prospective holdout;
  - the observed / climatology / oracle information-set decomposition by horizon;
  - conformal interval calibration for this target.
  Phrase it as "We are not aware of a peer-reviewed evaluation of …", and state that the search was limited.
- Rerun required: no.

**A6-05 | MEDIUM | Missing literature base | There is no references list. The write-ups cite only Gibbs & Candès by name (PLAN.md:78), plus course cards and EIA/CPC pages. There is no related work on storage forecasting, on the market relevance of the storage report, or on measurement noise in storage surprises.**
- Evidence: grep of PLAN, contract, guide and README for citations (see §3).
- Why it matters: requirement 3 (References) and the Introduction need a verifiable base.
- Confidence: high.
- Fix: adopt the verified list in §6. Use only the entries marked "full text or abstract checked" for content claims.
- Rerun required: no.

**A6-06 | LOW | Method description (DM/HLN) | `dm_test` (natgas/backtest.py:143-154) multiplies the DM statistic by √[(n+1−2h+h(h−1)/n)/n] and refers it to t(n−1). That is exactly the HLN (1997) factor. But the variance is a Bartlett (Newey–West) estimator at lag max(h−1, 1), not DM/HLN's rectangular truncation at lag h−1 (lag 0 at h = 1).**
- Evidence: the reference implementation, `forecast::dm.test` (https://raw.githubusercontent.com/robjhyndman/forecast/master/R/DM2.R), uses `lag.max = h - 1` and `k <- sqrt((n + 1 - 2 * h + (h / n) * (h - 1)) / n)` with `pt(..., df = n - 1)`. (The HLN paper itself is paywalled; its bibliographic record was verified via Crossref.)
- Recomputation (my code, saved CSVs) with the original truncated-uniform estimator: validation h = 1 `tvp_nl` vs `ols_ar1` p 0.0399 → 0.0534, Holm 0.080 → 0.107; test h = 1 p 0.0002 → 0.0002, Holm 0.0007 → 0.0006. Every supported/not-supported verdict is unchanged at every horizon. The project's p-values reproduce exactly.
- Two further caveats:
  - DM tests compare forecasts, not models (Diebold 2015).
  - Under expanding-window estimation and nested comparisons, the asymptotics are non-standard: Giacomini & White (2006); Clark & McCracken (2001). The §5.5 comparison of `tvp_nl` vs `ols_nl` is nested at q = 0.
- Confidence: high.
- Fix: describe the test as "DM with the HLN small-sample factor and a Newey–West (Bartlett) long-run variance at lag max(h−1, 1)", cite HLN for the factor and Newey–West for the kernel, and add one sentence citing Diebold (2015) and Giacomini & White (2006).
- Rerun required: no.

**A6-07 | LOW | Method description (ACI) | The update α_{t+1} = α_t + γ(α − err_t) (PLAN.md:78; contract Amendment 1; natgas/intervals.py:69) matches Gibbs & Candès eq. (2), with err_t = 1{Y_t ∉ Ĉ_t(α_t)}. The α_t ≤ 0 → unbounded-set convention also matches: their Lemma 4.1 proof reads "αt < 0 =⇒ Q̂t(1 − αt) = ∞". But two project choices fall outside the paper's theory.**
- Delayed feedback at h > 1: the paper's §7 says "The methods we develop are specific to cases where Yt is revealed at each time point", and lists delayed feedback as open.
- The cap that replaces ∞ by the largest score: once intervals are finite, err_t can equal 1 while α_t < 0, so the long-run bound of Prop. 4.1 no longer applies as stated.
- Minor: for α_t ≥ 1 G&C use the empty set, while the code gives a zero-width interval at the point forecast.
- Evidence: arXiv:2106.00170v3, text extracted from the PDF (lines ~140-160, 340-360, 686-690 of the extraction).
- Confidence: high.
- Fix: describe the method as "ACI (Gibbs & Candès 2021) extended to delayed h-step feedback, with a finite cap; the paper's long-run coverage guarantee does not directly apply". Cite Zaffran et al. (2022) for ACI on time series.
- Rerun required: no.

**A6-08 | LOW | Wording (conformal guarantees) | Guide glossary (guide.html:654): a conformal interval "makes no distributional assumption". Guide.html:349 and PLAN.md:285 say "distribution-free".**
- Evidence: Lei et al. (2018, Thm 2.2, via ar5iv) prove split-conformal coverage for i.i.d. or exchangeable data. Rolling-window errors of an autocorrelated forecast are not exchangeable. Barber et al. (2023) treat exactly this setting. The contract already avoids guarantee language (§5.6), so this is only a wording issue.
- Confidence: high.
- Fix: write "no parametric assumption; coverage is empirical, because exchangeability fails for time-series errors (Barber et al. 2023)".
- Rerun required: no.

**A6-09 | LOW | EIA timing facts | Four small corrections.**
- (a) "as of 9:00 a.m. Friday" (contract §1; data.py; guide) is VERIFIED, but EIA's methodology page says the form asks for stocks "as of 9:00 a.m. Central Standard Time (CST) Friday". Add "Central". The Friday–Thursday mapping is supported by the FERC gas day (9:00 a.m. to 9:00 a.m. Central Clock Time; FERC Order 809, 80 FR 23198, 2015, text read); cite it.
- (b) Contract §1: "10:30 a.m. ET (12:00 p.m. on shifted days)" is CONTRADICTED for Friday shifts. https://ir.eia.gov/ngs/schedule.html lists 3 Jan 2025, 14 Nov 2025 and 13 Nov 2026 (Fridays) at 10:30 a.m.; only the Wednesday and Monday shifts are at 12:00 p.m.
- (c) Guide.html:163: "EIA publishes its holiday schedule only for 2025 onward". The current schedule page covers 2025–2027; whether earlier schedules were published is unverified. Write "EIA's current schedule page lists 2025–2027".
- (d) The schedule also lists 2027 dates (Wed 10 Nov and Wed 24 Nov 2027). These are consistent with the holiday rule and could serve as an extra out-of-sample check of it.
- Confidence: high.
- Rerun required: no.

**A6-10 | LOW | Benchmark fidelity (five-year average) | The project's `avg5` is the mean net change of the reported weeks ending nearest the same calendar date (±3 days) in the previous five years (natgas/models.py `same_date_history`). EIA computes averages "for each day of the year" from "daily linear interpolations of the working gas inventory values between each week", over the preceding five years (https://ir.eia.gov/ngs/methodology.html).**
- Evidence: I recomputed an EIA-style five-year-average net change (daily linear interpolation of L48 levels, mean over the five prior years on the same calendar day, difference over 7 days) on final-vintage data.

  | Period | Project `avg5` MAE | EIA-style MAE | Mean \|project − EIA\| | Max \|project − EIA\| |
  |---|---|---|---|---|
  | Validation | 29.48 | 28.85 | 4.77 Bcf | 25.1 Bcf |
  | Test | 31.37 | 30.99 | 4.56 Bcf | 25.6 Bcf |

  Skill against the five-year average is therefore slightly overstated: test h = 1 `tvp_nl` is about 57.2 % below, not 57.7 %.
- Why it matters: the conclusion does not change, but the guide calls this "the industry's five-year average", and the "match is exact to the week" sentence (guide.html §5.1) is true only to the week, not to EIA's day-interpolated value. The guide already says (§14) that the five-year average is approximated.
- Confidence: medium-high. The EIA method was implemented from its text, on final vintage, with my own leap-day handling.
- Fix: in the paper, call it "a calendar-aligned approximation to EIA's five-year average" and report the 0.4–0.6 Bcf MAE difference. Alternatively, add the EIA-style version as a disclosed post-test sensitivity.
- Rerun required: no (computed from raw data and saved CSVs).

**A6-11 | LOW | Diagnostic test details | Two reporting details.**
- (a) The Ljung–Box test on ARIMA(1,0,2) residuals (run_diagnostics.py:44) uses `acorr_ljungbox` with the default `model_df=0`. Ljung & Box (1978) use m − p − q degrees of freedom for ARMA residuals. I recomputed on the training residuals: p = 0.969 / 0.266 / 0.829 unadjusted vs 0.46 / 0.11 / 0.74 with `model_df=3`. The conclusion ("white") is unchanged. My unadjusted values differ slightly from the guide's 0.937/0.239/0.799, probably from residual alignment; not investigated.
- (b) Guide Table 5: "KPSS p = 0.10". statsmodels' KPSS p-value is truncated at 0.10 by its lookup table, so report "p ≥ 0.10". Cite Dickey & Fuller (1979) and Kwiatkowski et al. (1992).
- Confidence: high.
- Rerun required: no.

**A6-12 | LOW | Contextual energy facts | The guide (guide.html:263) says "Production grew, LNG exports went from zero to a large share, and power plants switched from coal to gas". The direction is VERIFIED; "zero" and "large share" are vague.**
- Verified figures:
  - The first shale-era LNG export cargo left Sabine Pass on 24 Feb 2016 (EIA Today in Energy, 24 Feb 2026, page read; https://www.eia.gov/todayinenergy/detail.php?id=67224).
  - LNG exports were 11.9 Bcf/d in 2024, flat on 2023 (EIA Today in Energy, 27 Mar 2025, https://www.eia.gov/todayinenergy/detail.php?id=64844).
  - Dry production averaged 103.07 Bcf/d in 2024. This figure is from a search summary of the EIA Natural Gas Annual; I did not open the page, so verify it before citing. On that figure, LNG was about 11.5 % of production.
  - EIA (24 Feb 2026, page read) gives 0.5 Bcf/d in 2016 and 15.0 Bcf/d in 2025 (Jan–Nov average).
  - Gas first exceeded coal in annual US generation in 2016: "natural gas provided 34% of total electricity generation, surpassing coal" (EIA Today in Energy 31672, page read). The 30 % coal share is from a search summary.
- Write: "LNG exports grew from near zero before 2016 to about 12 Bcf/d (≈11–12 % of dry production) in 2024", with citations.
- Stress windows:
  - Winter Storm Uri: EIA reports a 338 Bcf withdrawal in the week ending 2021-02-19, the "second-largest", with the record at −359 Bcf (week ending 2018-01-05) (https://www.eia.gov/todayinenergy/detail.php?id=46916). The contract window of weeks ending 2021-02-05 → 2021-03-05 is REASONABLE.
  - Freeport LNG: the fire was on 8 June 2022 (EIA, https://www.eia.gov/todayinenergy/detail.php?id=52859). LNG production and loading resumed on 11–12 Feb 2023, with phased FERC approvals into March 2023 (trade press via search; no EIA primary page found). The window of weeks ending 2022-06-10 → 2023-02-24 is REASONABLE.
- "−326 Bcf, one of the largest withdrawals on record" (guide.html:286) is VERIFIED from the project's data: 4th largest in 2010–2026. Note that 2026-01-30 (−359, test period) ties the 2018 record.
- Confidence: high.
- Rerun required: no.

**A6-13 | LOW | Interpretive claims without a source | Two statements need hedging.**
- The Christmas-week misses are attributed to "a systematic holiday drop in industrial and commercial demand" (guide.html:487; PLAN.md:299). This is plausible but no source is given, and the audit only shows the pattern. Hedge it ("consistent with …") or cite an EIA consumption source.
- "the standard yardstick it is quoted against is the five-year average" (guide.html:126; PLAN.md:39). EIA's own report compares stocks with the five-year average and the year-ago value, but market surprises are measured against the analyst consensus (Gay et al. 2009; Linn & Zhu 2004). Rephrase.
- Confidence: medium.
- Rerun required: no.

---

## 3. Citation verification table (methods)

"Code check" = the project's formula compared with the source.

| # | Write-up usage | Verified primary source | Checked via | Supports claim? | Status |
|---|---|---|---|---|---|
| 1 | DM test on absolute-error differences (contract §5.3; backtest.py:143) | Diebold, F. X. & Mariano, R. S. (1995). Comparing predictive accuracy. *JBES* 13(3), 253–263. doi:10.1080/07350015.1995.10524599 | Crossref record | Yes: general loss differentials | VERIFIED (bibliographic); content is standard |
| 2 | HLN small-sample correction | Harvey, D., Leybourne, S. & Newbold, P. (1997). Testing the equality of prediction mean squared errors. *IJF* 13(2), 281–291. doi:10.1016/S0169-2070(96)00719-4 | Crossref; formula checked against `forecast::dm.test` source (cites HLN) | Factor √[(n+1−2h+h(h−1)/n)/n] and t(n−1) match exactly; variance kernel differs (A6-06) | VERIFIED with caveat |
| 3 | Newey–West variance | Newey, W. K. & West, K. D. (1987). A simple, positive semi-definite, heteroskedasticity and autocorrelation consistent covariance matrix. *Econometrica* 55(3), 703–708. doi:10.2307/1913610 | Crossref | Bartlett weights 1 − k/(L+1) match backtest.py:151 | VERIFIED |
| 4 | Holm adjustment | Holm, S. (1979). A simple sequentially rejective multiple test procedure. *Scand. J. Statist.* 6(2), 65–70. JSTOR 4615733 | Search (JSTOR id, pages) | Step-down FWER control; backtest.py:157-164 implements (m−i)·p with monotonicity | VERIFIED |
| 5 | Moving-block bootstrap, 8-week blocks | Künsch, H. R. (1989). The jackknife and the bootstrap for general stationary observations. *Ann. Statist.* 17(3), 1217–1241. doi:10.1214/aos/1176347265 | Crossref | run_test.py:80-94 is a standard overlapping-block bootstrap with percentile intervals | VERIFIED. Liu & Singh (1992) not verified: do not cite |
| 6 | ACI update and α_t ≤ 0 | Gibbs, I. & Candès, E. (2021). Adaptive conformal inference under distribution shift. *NeurIPS* 34. arXiv:2106.00170 | arXiv PDF text (eq. 2, Lemma 4.1, §7); NeurIPS 2021 proceedings page | Update rule and sign convention exact; delayed feedback and the cap are outside the theory (A6-07) | VERIFIED with caveat. Page numbers not verified: cite volume only |
| 7 | Split conformal, ⌈(n+1)(1−α)⌉ rank | Lei, J., G'Sell, M., Rinaldo, A., Tibshirani, R. J. & Wasserman, L. (2018). Distribution-free predictive inference for regression. *JASA* 113(523), 1094–1111. doi:10.1080/01621459.2017.1307116 | Crossref; ar5iv text (Alg. 2: k = ⌈(n/2+1)(1−α)⌉ with n/2 calibration points; Thm 2.2 i.i.d.) | Rank matches intervals.py:24 with n = calibration size; guarantee needs exchangeability (A6-08) | VERIFIED |
| 7b | Origin of inductive/split conformal | Papadopoulos, H., Proedrou, K., Vovk, V. & Gammerman, A. (2002). Inductive confidence machines for regression. *ECML 2002*, LNCS 2430, 345–356. doi:10.1007/3-540-36755-1_29; Vovk, V., Gammerman, A. & Shafer, G. (2005). *Algorithmic Learning in a Random World*. Springer. doi:10.1007/b106715 | Crossref; Springer record via search | Background | VERIFIED (bibliographic) |
| 8 | Interval (Winkler) score | Winkler, R. L. (1972). A decision-theoretic approach to interval estimation. *JASA* 67(337), 187–191. doi:10.1080/01621459.1972.10481224; Gneiting, T. & Raftery, A. E. (2007). Strictly proper scoring rules, prediction, and estimation. *JASA* 102(477), 359–378. doi:10.1198/016214506000001437 | Crossref for both; formula via FPP3 §5.9 (https://otexts.com/fpp3/distaccuracy.html), which gives W = (Q_{α/2}+Q_{1−α/2})/α citing Winkler (1972). I checked algebraically that this equals (u−l) + (2/α)(l−y)1{y<l} + (2/α)(y−u)1{y>u} | Code (backtest.py:136; intervals.py:89) matches. Could not open the G&R full text (DTIC 403); its "proper" claim is from secondary sources | VERIFIED (formula); propriety REASONABLE |
| 9 | Mincer–Zarnowitz regression | Mincer, J. A. & Zarnowitz, V. (1969). The evaluation of economic forecasts. In J. Mincer (ed.), *Economic Forecasts and Expectations*, NBER, pp. 3–46. https://www.nber.org/chapters/c1214 | NBER/RePEc listing | The regression of actual on forecast with joint (0, 1) test is the standard MZ efficiency test; HAC at lag h is used (run_diagnostics.py:52) | VERIFIED (bibliographic) |
| 10 | Dynamic harmonic regression for weekly data | Hyndman, R. J. & Athanasopoulos, G. (2021). *Forecasting: Principles and Practice*, 3rd ed. OTexts. https://otexts.com/fpp3/ (§13.1 "Weekly data"; §10.5 dynamic harmonic regression) | OTexts pages fetched | §13.1: "The average number of weeks in a year is 52.18"; integer-period methods struggle; DHR with Fourier terms + ARMA errors. Supports guide §5.1 | VERIFIED. Note: the section is 13.1, not 12.1 |
| 11 | Kalman filter | Kalman, R. E. (1960). A new approach to linear filtering and prediction problems. *J. Basic Eng.* 82(1), 35–45. doi:10.1115/1.3662552 | Crossref | Background | VERIFIED |
| 12 | TVP regression, prediction-error decomposition, diffuse start | Durbin, J. & Koopman, S. J. (2012). *Time Series Analysis by State Space Methods*, 2nd ed. Oxford Univ. Press. ISBN 9780199641178; Harvey, A. C. (1989). *Forecasting, Structural Time Series Models and the Kalman Filter*. Cambridge Univ. Press | Publisher/library records via search; Harvey via a Crossref-indexed review (doi:10.1017/S0266466600012822) | models.py `kalman`: predict P+Q → score e, f → update; h-step variance x′(P+hQ)x + r. Correct for random-walk states. Large-κ (1e6) diffuse start with k+1 burn-in is an accepted approximation (D&K discuss diffuse initialisation) | VERIFIED (bibliographic); code consistent. I did not check chapter numbers |
| 13 | MASE with training seasonal-naive scale | Hyndman, R. J. & Koehler, A. B. (2006). Another look at measures of forecast accuracy. *IJF* 22(4), 679–688. doi:10.1016/j.ijforecast.2006.03.001 | Crossref | H&K scale by in-sample naive MAE; the seasonal variant is FPP3 §5.8. backtest.py:109 matches | VERIFIED |
| 14 | Ljung–Box | Ljung, G. M. & Box, G. E. P. (1978). On a measure of lack of fit in time series models. *Biometrika* 65(2), 297–303. doi:10.1093/biomet/65.2.297 | Crossref | df correction for ARMA residuals not applied (A6-11) | VERIFIED |
| 15 | Jarque–Bera | Jarque, C. M. & Bera, A. K. (1980). *Economics Letters* 6(3), 255–259. doi:10.1016/0165-1765(80)90024-5; (1987). *Int. Statist. Rev.* 55(2), 163–172. doi:10.2307/1403192 | Crossref | Standard | VERIFIED |
| 16 | Rolling-origin evaluation | Tashman, L. J. (2000). Out-of-sample tests of forecasting accuracy: an analysis and review. *IJF* 16(4), 437–450. doi:10.1016/S0169-2070(00)00065-0 | Crossref | Supports the rolling-origin, expanding-window design | VERIFIED |
| 17 | ADF / KPSS (guide Table 5) | Dickey & Fuller (1979) *JASA* 74(366a), 427–431. doi:10.1080/01621459.1979.10482531; Kwiatkowski, Phillips, Schmidt & Shin (1992) *J. Econometrics* 54, 159–178. doi:10.1016/0304-4076(92)90104-Y | Crossref | KPSS p reported as 0.10 should be "≥ 0.10" (A6-11) | VERIFIED |
| 18 | AIC order choice; Nelder–Mead | Akaike (1974) *IEEE TAC* 19(6), 716–723. doi:10.1109/TAC.1974.1100705; Nelder & Mead (1965) *Comput. J.* 7(4), 308–313. doi:10.1093/comjnl/7.4.308 | Crossref | Background | VERIFIED |
| 19 | MAE targets the median, RMSE the mean (contract §5) | Gneiting, T. (2011). Making and evaluating point forecasts. *JASA* 106(494), 746–762. doi:10.1198/jasa.2011.r10138 | Crossref | Standard result on consistent scoring functions | VERIFIED (bibliographic) |
| 20 | DM caveats (forecast vs model; estimation) | Diebold (2015) *JBES* 33(1), 1–9 (Crossref lists page 1). doi:10.1080/07350015.2014.983236; Giacomini & White (2006) *Econometrica* 74(6), 1545–1578. doi:10.1111/j.1468-0262.2006.00718.x; Clark & McCracken (2001) *J. Econometrics* 105(1), 85–110. doi:10.1016/S0304-4076(01)00071-9 | Crossref | Context for A6-06 | VERIFIED (bibliographic) |
| 21 | Non-exchangeable / time-series conformal | Barber, R. F., Candès, E. J., Ramdas, A. & Tibshirani, R. J. (2023). Conformal prediction beyond exchangeability. *Ann. Statist.* 51(2), 816–845. doi:10.1214/23-AOS2276; Zaffran, M. et al. (2022). Adaptive conformal predictions for time series. *ICML 2022*, PMLR 162, 25834–25866 | Crossref; PMLR page via search | Context for A6-07 and A6-08 | VERIFIED (bibliographic) |
| 22 | MinT reconciliation (PLAN stretch, not run) | Wickramasuriya, Athanasopoulos & Hyndman (2019) *JASA* 114(526), 804–819. doi:10.1080/01621459.2018.1448825 | Crossref | Cite only if regional work is done | VERIFIED |
| 23 | Course prompt-card quotes (guide.html:170, 456) | docs/prompt_cards/card_7.1.md:15; card_6.1.md:15 | Local files | Card 7.1 quote is verbatim. Card 6.1 is a faithful shortening of "Do not … present scenario bands as accounting for all input uncertainty" | VERIFIED |

## 4. Factual-claim verification table

| Claim (location) | Source checked | Finding | Status |
|---|---|---|---|
| Stocks measured "as of 9:00 a.m. Friday" (contract §1; data.py:9; guide) | https://ir.eia.gov/ngs/methodology.html | "as of 9:00 a.m. Friday each week"; the form says "9:00 a.m. Central Standard Time (CST) Friday" | VERIFIED; add "Central" (A6-09a) |
| Week ending F covers gas days Fri F−7 … Thu F−1 (info.py; guide) | EIA as above + FERC Order 809, 80 FR 23198 (text read: Gas Day "begins at 9:00 a.m. CCT and ends at 9:00 a.m. CCT the following day") | Consistent: a 9 a.m. CT Friday stock closes gas day Thursday | REASONABLE (well supported) |
| Release Thursday 10:30 a.m. ET, holiday shifts (data.py; contract §1 "12:00 p.m. on shifted days") | https://ir.eia.gov/ngs/schedule.html (2025–2027) | 10:30 Thursday verified. Friday shifts are 10:30, not 12:00. All 9 project OFFICIAL_RELEASES dates appear on the schedule | VERIFIED, with one CONTRADICTED detail (A6-09b) |
| "EIA publishes its holiday schedule only for 2025 onward" (guide.html:163) | schedule.html | The page covers 2025–2027; earlier publication unverified | Imprecise (A6-09c) |
| EIA five-year average | methodology.html | Daily linear interpolation of levels, five prior years, same day. The project uses nearest-week matching | Approximation, quantified (A6-10) |
| Target = "the number EIA publishes" (guide.html:120-126) | ir.eia.gov/ngs/notes.html; NGWU 2021-06-17 | The published net change includes reclassifications; implied flow excludes ≥ 4 Bcf ones; 2021-06-11 example | Incomplete (A6-02) |
| Revisions folded into history (PLAN.md:58) | https://ir.eia.gov/ngs/revisions.html | Revisions ≥ 4 Bcf published next report; ≥ 10 Bcf out of cycle; a revisions/reclassifications file has existed since Nov 2015 | VERIFIED. That file makes "quantifying vintage" feasible |
| CPC HDD weighted by homes heated with utility gas; CDD population-weighted; base 65 °F; mean = (max+min)/2 (PLAN §2; data.py; guide) | https://cpc.ncep.noaa.gov/products/analysis_monitoring/cdus/degree_days/ddayexp.shtml; raw file headers ("Weights: Utility Gas", "Weights: Population") | Base 65 °F and daily mean verified. Weights use residential gas-heating customers (2000 Census on that 2005 page; a newer CPC page reportedly says 2010 Census/ACS, which I did not open) | VERIFIED |
| CPC posts "the next morning" (info.py:5; guide.html:155) | CPC server timestamps + the project file's mtime and last date | Observed D+2 twice | CONTRADICTED, provisionally (A6-01) |
| Analyst consensus misses "roughly single-digit Bcf"; analysts use pipeline flows (PLAN.md:150; guide.html:506) | Search; Gay et al. 2009 and Ederington et al. 2019 abstracts | No magnitude or method found | UNSUPPORTED (A6-03) |
| LNG growth; coal-to-gas switching (guide.html:263; models.py docstring) | EIA TIE 64844, 31672, 67224 (pages read); NGA 2024 production (search summary only) | Direction right; quantify | VERIFIED direction; vague wording (A6-12) |
| Winter Storm Uri (contract §7: weeks ending 2021-02-05 → 03-05) | EIA TIE 46916 | 338 Bcf week ending 2021-02-19, mid-February cold, 14 Feb demand record | REASONABLE window |
| Freeport LNG outage (contract §7: weeks ending 2022-06-10 → 2023-02-24) | EIA TIE 52859 (fire 8 Jun 2022); trade press via search (restart 11–12 Feb 2023, phased approvals to Mar 2023) | Consistent | REASONABLE window |
| −326 Bcf (week ending 2024-01-19) "one of the largest on record" (guide.html:286) | Project data | 4th largest in 2010–2026 (−359 in 2018 and 2026, −338 in 2021) | VERIFIED |
| Holiday drop in industrial/commercial demand at Christmas (guide.html:487) | none | Plausible | UNSUPPORTED; hedge (A6-13) |
| Gaussian intervals miss "input uncertainty", per Card 6.1 (guide.html:456) | card_6.1.md:15 | Accurate | VERIFIED |

## 5. Related work and the novelty question

**Genuinely relevant prior work.** Each entry exists: its bibliographic record was checked via Crossref or an official page. Content
is stated only to the extent of the abstract or page I read.

1. **Chen, Y., Hartley, P. & Lan, Y. (2023).** Temperature, storage, and natural gas futures prices. *J. Futures Markets* 43(4),
   549–575. doi:10.1002/fut.22402. Abstract: HDD/CDD measures built from hourly temperatures with "economically relevant weights"
   are "important for explaining weekly changes in NG in storage"; expected values come from "econometric models instead of
   historical averages". This is the closest peer-reviewed precedent: weather-based models of the weekly storage change, compared
   with a historical-average expectation.
2. **U.S. EIA (2015).** *Short-Term Energy Outlook: Changes to the Natural Gas Storage Regions* (December 2015).
   https://www.eia.gov/outlooks/steo/special/pdf/2015_sp_02.pdf. Text read: STEO inventory equations are econometric, use HDD/CDD
   and NOAA degree-day forecasts by Census division, and include typical monthly builds or withdrawals (monthly, not weekly).
3. **Gay, G. D., Simkins, B. & Turac, M. (2009).** Analyst forecasts and price discovery in futures markets: the case of natural
   gas storage. *J. Futures Markets* 29(5), 451–477. doi:10.1002/fut.20368. Abstract: the market conditions on analysts' weekly
   storage forecasts "beyond that of various statistical-based models".
4. **Ederington, L., Lin, F., Linn, S. & Yang, L. (2019).** EIA storage announcements, analyst storage forecasts, and energy prices.
   *The Energy Journal* 40(5), 121–142. doi:10.5547/01956574.40.5.lede. Abstract: analyst forecasts add information "beyond
   seasonal patterns and past storage flows", and surprises are "partially reversed the following week". That second point bears
   on reporting noise and on this project's error-correction finding.
5. **Timmer, R. P. & Lamb, P. J. (2007).** Relations between temperature and residential natural gas consumption in the central
   and eastern United States. *J. Appl. Meteor. Climatol.* 46(11), 1993–2013. doi:10.1175/2007JAMC1552.1. The temperature–gas
   demand relation; motivates the nonlinear degree-day response (title and venue checked; not read).
6. **Soldo, B. (2012).** Forecasting natural gas consumption. *Applied Energy* 92, 26–37. doi:10.1016/j.apenergy.2011.11.003. A
   review of gas-demand forecasting with weather inputs (title and venue checked; not read).

Context, if the Introduction discusses why the report matters:
- Linn & Zhu (2004), *JFM* 24(3), 283–313, doi:10.1002/fut.10115: volatility around the storage report.
- Halova, Kurov & Kucher (2014), *JFM* 34(10), 911–933, doi:10.1002/fut.21633. Abstract: measurement error in inventory
  surprises biases price-impact estimates.
- Mu (2007), *Energy Economics* 29(1), 46–63, doi:10.1016/j.eneco.2006.04.003: weather, storage and gas price dynamics.
- Chiou-Wei, Linn & Zhu (2014), *J. Int. Money Finance* 42, 156–173, doi:10.1016/j.jimonfin.2013.08.009: storage surprises.

Non-peer-reviewed, existence checked: https://github.com/HughFOD/gas-storage-forecast (walk-forward ridge regression with weather;
reports 13.1 vs 31.3 Bcf for the five-year average). Do not cite it as evidence. Acknowledge it only if a practitioner comparison
is wanted.

**Novelty verdict.**
- "Novel candidate" is not defensible for TVP, `ols_nl`, `tvp_nl`, split conformal or ACI as methods.
- "Weather data beats the five-year average one week ahead" is expected (refs 1–2) and has been reproduced publicly.
- Defensible contribution statement, for example: *"We contribute a pre-registered, leakage-tested evaluation of public-data
  forecasts of the weekly EIA storage change: (i) an information-set decomposition separating observed weather, climatology and
  perfect-weather scenarios by horizon; (ii) a frozen contract, sealed test and live prospective holdout; (iii) calibrated
  conformal intervals. Our proposed state-space and nonlinear candidates are standard methods (Harvey 1989; Durbin & Koopman 2012)
  applied to this target."*
- If "novel" must remain (it is a contract label), define it once as "candidates beyond the pre-registered baselines".

## 6. Proposed verified reference list (for the paper)

All entries below were verified as stated in §3–§5. Entries marked † were checked for existence and bibliographic data only.
Cite them for what their title or abstract establishes, nothing more.

Methods
- Akaike, H. (1974). A new look at the statistical model identification. *IEEE Trans. Automatic Control* 19(6), 716–723. doi:10.1109/TAC.1974.1100705 †
- Barber, R. F., Candès, E. J., Ramdas, A. & Tibshirani, R. J. (2023). Conformal prediction beyond exchangeability. *Annals of Statistics* 51(2), 816–845. doi:10.1214/23-AOS2276 †
- Clark, T. E. & McCracken, M. W. (2001). Tests of equal forecast accuracy and encompassing for nested models. *J. Econometrics* 105(1), 85–110. doi:10.1016/S0304-4076(01)00071-9 †
- Dickey, D. A. & Fuller, W. A. (1979). Distribution of the estimators for autoregressive time series with a unit root. *JASA* 74(366a), 427–431. doi:10.1080/01621459.1979.10482531 †
- Diebold, F. X. (2015). Comparing predictive accuracy, twenty years later: a personal perspective on the use and abuse of Diebold–Mariano tests. *JBES* 33(1). doi:10.1080/07350015.2014.983236 †
- Diebold, F. X. & Mariano, R. S. (1995). Comparing predictive accuracy. *JBES* 13(3), 253–263. doi:10.1080/07350015.1995.10524599 †
- Durbin, J. & Koopman, S. J. (2012). *Time Series Analysis by State Space Methods* (2nd ed.). Oxford University Press. ISBN 978-0-19-964117-8 †
- Giacomini, R. & White, H. (2006). Tests of conditional predictive ability. *Econometrica* 74(6), 1545–1578. doi:10.1111/j.1468-0262.2006.00718.x †
- Gibbs, I. & Candès, E. (2021). Adaptive conformal inference under distribution shift. *Advances in NeurIPS* 34. arXiv:2106.00170 (full text read)
- Gneiting, T. (2011). Making and evaluating point forecasts. *JASA* 106(494), 746–762. doi:10.1198/jasa.2011.r10138 †
- Gneiting, T. & Raftery, A. E. (2007). Strictly proper scoring rules, prediction, and estimation. *JASA* 102(477), 359–378. doi:10.1198/016214506000001437 †
- Harvey, A. C. (1989). *Forecasting, Structural Time Series Models and the Kalman Filter*. Cambridge University Press. †
- Harvey, D., Leybourne, S. & Newbold, P. (1997). Testing the equality of prediction mean squared errors. *IJF* 13(2), 281–291. doi:10.1016/S0169-2070(96)00719-4 † (factor checked via the reference implementation)
- Holm, S. (1979). A simple sequentially rejective multiple test procedure. *Scandinavian J. Statistics* 6(2), 65–70. JSTOR 4615733 †
- Hyndman, R. J. & Athanasopoulos, G. (2021). *Forecasting: Principles and Practice* (3rd ed.). OTexts. https://otexts.com/fpp3/ (§5.9, §10.5, §13.1 read)
- Hyndman, R. J. & Koehler, A. B. (2006). Another look at measures of forecast accuracy. *IJF* 22(4), 679–688. doi:10.1016/j.ijforecast.2006.03.001 †
- Jarque, C. M. & Bera, A. K. (1987). A test for normality of observations and regression residuals. *International Statistical Review* 55(2), 163–172. doi:10.2307/1403192 †
- Kalman, R. E. (1960). A new approach to linear filtering and prediction problems. *J. Basic Engineering* 82(1), 35–45. doi:10.1115/1.3662552 †
- Künsch, H. R. (1989). The jackknife and the bootstrap for general stationary observations. *Annals of Statistics* 17(3), 1217–1241. doi:10.1214/aos/1176347265 †
- Kwiatkowski, D., Phillips, P. C. B., Schmidt, P. & Shin, Y. (1992). Testing the null hypothesis of stationarity against the alternative of a unit root. *J. Econometrics* 54(1–3), 159–178. doi:10.1016/0304-4076(92)90104-Y †
- Lei, J., G'Sell, M., Rinaldo, A., Tibshirani, R. J. & Wasserman, L. (2018). Distribution-free predictive inference for regression. *JASA* 113(523), 1094–1111. doi:10.1080/01621459.2017.1307116 (Alg. 2 and Thm 2.2 read)
- Ljung, G. M. & Box, G. E. P. (1978). On a measure of lack of fit in time series models. *Biometrika* 65(2), 297–303. doi:10.1093/biomet/65.2.297 †
- Mincer, J. A. & Zarnowitz, V. (1969). The evaluation of economic forecasts. In J. Mincer (ed.), *Economic Forecasts and Expectations*, pp. 3–46. NBER. https://www.nber.org/chapters/c1214 †
- Nelder, J. A. & Mead, R. (1965). A simplex method for function minimization. *Computer Journal* 7(4), 308–313. doi:10.1093/comjnl/7.4.308 †
- Newey, W. K. & West, K. D. (1987). A simple, positive semi-definite, heteroskedasticity and autocorrelation consistent covariance matrix. *Econometrica* 55(3), 703–708. doi:10.2307/1913610 †
- Papadopoulos, H., Proedrou, K., Vovk, V. & Gammerman, A. (2002). Inductive confidence machines for regression. *ECML 2002*, LNCS 2430, 345–356. doi:10.1007/3-540-36755-1_29 †
- Tashman, L. J. (2000). Out-of-sample tests of forecasting accuracy: an analysis and review. *IJF* 16(4), 437–450. doi:10.1016/S0169-2070(00)00065-0 †
- Vovk, V., Gammerman, A. & Shafer, G. (2005). *Algorithmic Learning in a Random World*. Springer. doi:10.1007/b106715 †
- Winkler, R. L. (1972). A decision-theoretic approach to interval estimation. *JASA* 67(337), 187–191. doi:10.1080/01621459.1972.10481224 †
- Zaffran, M., Féron, O., Goude, Y., Josse, J. & Dieuleveut, A. (2022). Adaptive conformal predictions for time series. *ICML 2022*, PMLR 162, 25834–25866. †

Domain
- Chen, Y., Hartley, P. & Lan, Y. (2023). Temperature, storage, and natural gas futures prices. *J. Futures Markets* 43(4), 549–575. doi:10.1002/fut.22402 (abstract read)
- Ederington, L., Lin, F., Linn, S. & Yang, L. (2019). EIA storage announcements, analyst storage forecasts, and energy prices. *The Energy Journal* 40(5), 121–142. doi:10.5547/01956574.40.5.lede (abstract read)
- Gay, G. D., Simkins, B. & Turac, M. (2009). Analyst forecasts and price discovery in futures markets: the case of natural gas storage. *J. Futures Markets* 29(5), 451–477. doi:10.1002/fut.20368 (abstract read)
- Halova, M. W., Kurov, A. & Kucher, O. (2014). Noisy inventory announcements and energy prices. *J. Futures Markets* 34(10), 911–933. doi:10.1002/fut.21633 (abstract read)
- Linn, S. C. & Zhu, Z. (2004). Natural gas prices and the gas storage report: public news and volatility in energy futures markets. *J. Futures Markets* 24(3), 283–313. doi:10.1002/fut.10115 †
- Mu, X. (2007). Weather, storage, and natural gas price dynamics: fundamentals and volatility. *Energy Economics* 29(1), 46–63. doi:10.1016/j.eneco.2006.04.003 †
- Soldo, B. (2012). Forecasting natural gas consumption. *Applied Energy* 92, 26–37. doi:10.1016/j.apenergy.2011.11.003 †
- Timmer, R. P. & Lamb, P. J. (2007). Relations between temperature and residential natural gas consumption in the central and eastern United States. *J. Applied Meteorology and Climatology* 46(11), 1993–2013. doi:10.1175/2007JAMC1552.1 †

Data and documentation (accessed 2026-12-01)
- U.S. EIA. Weekly Natural Gas Storage Report: Methodology. https://ir.eia.gov/ngs/methodology.html
- U.S. EIA. WNGSR Notes and Definitions. https://ir.eia.gov/ngs/notes.html
- U.S. EIA. WNGSR Revision Policy. https://ir.eia.gov/ngs/revisions.html
- U.S. EIA. WNGSR Release Schedule. https://ir.eia.gov/ngs/schedule.html
- U.S. EIA. Weekly working gas in underground storage (dnav series NW2_EPG0_SWO_R48_BCF and regions). https://www.eia.gov/dnav/ng/
- U.S. EIA (2015). Short-Term Energy Outlook: Changes to the Natural Gas Storage Regions. https://www.eia.gov/outlooks/steo/special/pdf/2015_sp_02.pdf
- U.S. EIA, Natural Gas Weekly Update, 17 June 2021 (reclassification example). https://www.eia.gov/naturalgas/weekly/archivenew_ngwu/2021/06_17
- U.S. EIA, Today in Energy: 26 Feb 2021 (id 46916, Uri withdrawal); 23 Jun 2022 (id 52859, Freeport fire); 27 Mar 2025 (id 64844, LNG 2024); id 31672 (gas vs coal generation)
- NOAA CPC. Degree day explanation. https://cpc.ncep.noaa.gov/products/analysis_monitoring/cdus/degree_days/ddayexp.shtml; weighted daily data https://ftp.cpc.ncep.noaa.gov/htdocs/degree_days/weighted/daily_data/
- FERC (2015). Order No. 809, Coordination of the Scheduling Processes of Interstate Natural Gas Pipelines and Public Utilities. Final rule, Docket No. RM14-2-000, 80 Fed. Reg. 23198 (24 Apr 2015). https://www.govinfo.gov/content/pkg/FR-2015-04-24/pdf/2015-09275.pdf. Text read: "The existing 24-hour operating day, or Gas Day, for interstate natural gas pipelines begins at 9:00 a.m. CCT and ends at 9:00 a.m. CCT the following day"; the Commission declined the proposed earlier start.
- U.S. EIA, Today in Energy, 16 Jun 2017 (id 31672): "In 2016, natural gas provided 34% of total electricity generation, surpassing coal". https://www.eia.gov/todayinenergy/detail.php?id=31672
- U.S. EIA, Today in Energy, 24 Feb 2026 (id 67224): first Sabine Pass export cargo on 24 Feb 2016; LNG exports 0.5 Bcf/d in 2016 and 15.0 Bcf/d in 2025 (Jan–Nov average). https://www.eia.gov/todayinenergy/detail.php?id=67224

Do NOT cite without first verifying: Liu & Singh (1992), the Vitullo et al. GasDay paper, and any "consensus miss" statistic.
None of these could be confirmed.

## 7. Claims requiring revision (checklist for the paper)

1. "NOAA posts each day the next morning" / "six of seven gas days observed" / headline h = 1 MAE 13.26: confirm CPC timing. If D+2, use lag-2 numbers (A6-01).
2. Target description: say the target is EIA's net change including reclassifications. Annotate 2021-06-11 in the largest-misses table (A6-02).
3. Remove the "single-digit Bcf consensus miss" and the "pipeline flows" explanation (A6-03).
4. Replace "novel candidate(s)" with "proposed candidates" and add the contribution statement and related work (A6-04, A6-05).
5. Describe the DM test as HLN-factor plus Newey–West Bartlett at lag max(h−1, 1), with the Diebold (2015) / Giacomini–White caveat (A6-06).
6. Describe ACI as an extension (delayed feedback, finite cap) without G&C's guarantee (A6-07).
7. Replace "distribution-free / no distributional assumption" with "no parametric assumption; exchangeability not assumed to hold" (A6-08).
8. "9:00 a.m. Central Friday". Friday holiday releases are at 10:30 a.m. "EIA's current schedule page lists 2025–2027" (A6-09).
9. Five-year average: "calendar-aligned approximation", with the 0.4–0.6 Bcf MAE difference from an EIA-style version (A6-10).
10. KPSS "p ≥ 0.10". Ljung–Box df for ARIMA residuals (A6-11).
11. Quantify LNG and coal-to-gas with EIA citations (A6-12).
12. Hedge the Christmas-week demand explanation. Distinguish the five-year-average yardstick from the consensus surprise (A6-13).

## 8. What this audit could not verify

- Full texts of HLN (1997), Gneiting & Raftery (2007), Winkler (1972), Mincer & Zarnowitz (1969), Durbin & Koopman (2012) and
  Harvey (1989). Their formulas were checked against reference implementations or FPP3, not the original pages.
- The complete list of EIA reclassification weeks 2010–2026, which needs EIA's revisions file.
- CPC posting behaviour beyond two snapshots.
- Whether earlier EIA release schedules (pre-2025) were published.
- Page numbers for Gibbs & Candès (NeurIPS 2021).

## 9. Counts

CRITICAL 0 · HIGH 1 (A6-01) · MEDIUM 4 (A6-02, A6-03, A6-04, A6-05) · LOW 8 (A6-06 … A6-13).
