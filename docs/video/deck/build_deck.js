// Builds docs/video/deck/ML4TS_natgas_video.pptx from deck_data.json (numbers) and ../SCRIPT.md (speaker notes).
// Run from the repository root: NODE_PATH=<dir with pptxgenjs> node docs/video/deck/build_deck.js <apply_theme.js path>
const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");
const { applyTheme } = require(process.argv[2]);

const HERE = __dirname;
const OUT = path.join(HERE, "ML4TS_natgas_video.pptx");
const D = JSON.parse(fs.readFileSync(path.join(HERE, "deck_data.json"), "utf8"));
const FIG = (f) => path.join(HERE, "..", "..", "..", "figures", "paper", f);

const HEX = { ink: "1F2A3A", slate: "5B6472", tint: "EEF1F5", rust: "8A3B12", steel: "2F6DB3", gray: "9AA1AC",
  mist: "A9B4C2", rustLight: "E0B49C", ember: "E0956A", white: "FFFFFF", grid: "DDE2E8", gridDark: "334256",
  rustTint: "F7ECE6", steelLight: "8FB0DA", splitInj: "C9CCD3", splitWd: "6B7280" };
const THEME = { name: "ML4TS natgas", headFontFace: "Cambria", bodyFontFace: "Calibri",
  colors: { dk1: HEX.ink, lt1: HEX.white, dk2: HEX.slate, lt2: HEX.tint, accent1: HEX.rust, accent2: HEX.steel,
    accent3: HEX.gray, accent4: HEX.mist, accent5: HEX.rustLight, accent6: HEX.ember, hlink: HEX.steel, folHlink: HEX.slate } };

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";
pres.author = "Ian Lent";
pres.title = "Forecasting the weekly EIA natural gas storage change";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
const C = pres.SchemeColor;
const W = 13.333, M = 0.6, CW = W - 2 * M;
const f1 = (x) => x.toFixed(1), f2 = (x) => x.toFixed(2);
const pfmt = (p) => (p < 0.001 ? p.toFixed(4) : p.toFixed(3));

pres.defineSlideMaster({
  title: "CONTENT", background: { color: HEX.white },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: M, y: 0.42, w: CW, h: 1.05, fontSize: 28, bold: true,
      color: C.text1, valign: "top", align: "left", margin: 0 }, text: "" } },
    { text: { text: "Forecasting the weekly EIA storage change  ·  ML4TS final project, University of Pennsylvania",
      options: { x: M, y: 7.0, w: 9, h: 0.3, fontSize: 10, color: C.text2, margin: 0 } } },
  ],
  slideNumber: { x: W - M - 0.6, y: 7.0, w: 0.6, h: 0.3, fontSize: 10, color: C.text2, align: "right" },
});
pres.defineSlideMaster({
  title: "DARK", background: { color: HEX.ink },
  objects: [{ placeholder: { options: { name: "title", type: "title", x: M, y: 1.0, w: 11.6, h: 2.0, fontSize: 34,
    bold: true, color: C.background1, valign: "top", align: "left", margin: 0 }, text: "" } }],
});

const NOTES = {};
const script = fs.readFileSync(path.join(HERE, "..", "SCRIPT.md"), "utf8");
for (const m of script.matchAll(/\*\*\[(.+?)\] (.+?)\*\* \*Slide (\d+):[^*]*\*\n([\s\S]+?)(?=\n\n\*\*\[|\s*$)/g)) {
  NOTES[Number(m[3])] = `[${m[1]}] ${m[2]}\n\n${m[4].replace(/\n/g, " ")}`;
}
if (Object.keys(NOTES).length !== 9) throw new Error(`expected 9 script blocks, got ${Object.keys(NOTES).length}`);

const text = (s, t, o) => s.addText(t, { isTextBox: true, margin: 0, color: C.text1, fontSize: 15, valign: "top", ...o });
const kicker = (s, t, o) => text(s, t, { fontSize: 11, bold: true, charSpacing: 1.5, color: C.text2, ...o });
const axisFont = () => ({ catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", dataLabelFontFace: "+mn-lt",
  titleFontFace: "+mn-lt", legendFontFace: "+mn-lt", valAxisTitleFontFace: "+mn-lt" });

// 1 · Opening: the question over the target series itself
pres.addSection({ title: "Question" });
let s = pres.addSlide({ masterName: "DARK", sectionTitle: "Question" });
kicker(s, "ML4TS FINAL PROJECT  ·  IAN LENT  ·  UNIVERSITY OF PENNSYLVANIA", { x: M, y: 0.5, w: 11, h: 0.3, color: C.accent4 });
s.addText("How much better than the five-year average can public data forecast Thursday's gas storage number?", { placeholder: "title" });
text(s, "Target: the weekly net change in Lower-48 working gas reported by EIA every Thursday at 10:30 ET, forecast 1, 2 and 4 reports ahead.",
  { x: M, y: 2.85, w: 11.2, h: 0.7, fontSize: 16, color: C.accent4 });
text(s, `Weekly net change, Bcf  ·  ${D.n_weeks} weeks, Jan 2010 – Nov 2026  ·  range −${Math.abs(D.series_min).toFixed(0)} to +${D.series_max.toFixed(0)}`,
  { x: M, y: 3.75, w: 11, h: 0.3, fontSize: 11, color: C.accent4 });
s.addChart(pres.charts.LINE, [{ name: "Weekly net change (Bcf)", labels: D.series.dates.map((d) => d.slice(0, 4)), values: D.series.values }], {
  x: 0.35, y: 4.0, w: 12.6, h: 3.2, objectName: "Target series chart", chartColors: [HEX.ember], lineSize: 1.25,
  lineDataSymbol: "none", showLegend: false, valAxisMinVal: -400, valAxisMaxVal: 200, valAxisMajorUnit: 100,
  valAxisLabelColor: HEX.mist, catAxisLabelColor: HEX.mist, valAxisLabelFontSize: 10, catAxisLabelFontSize: 10,
  catAxisLabelFrequency: 104, catAxisLabelPos: "low", catAxisLineShow: false, valAxisLineShow: false,
  valGridLine: { color: HEX.gridDark, size: 0.5 }, catGridLine: { style: "none" }, ...axisFont() });
s.addNotes(NOTES[1]);

// 2 · Timing
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Question" });
s.addText("When we forecast, six of the target week's seven gas days have already happened", { placeholder: "title" });
s.addImage({ path: FIG("p1_information_timeline.png"), x: M, y: 1.7, w: 8.1, h: 8.1 / (1501 / 585), objectName: "Information timeline",
  altText: "Gas days observed and filled with climatology at a Thursday release for h = 1, 2, 4" });
text(s, "Origin Thursday 18 January 2024, 10:30 ET. Dark green: observed at both weather lags; light green: observed only if NOAA posts by the next morning; gold: climatology.",
  { x: M, y: 4.95, w: 8.1, h: 0.55, fontSize: 11, color: C.text2 });
text(s, "NOAA's files actually post two days late, which leaves five observed days. Every one-week result is reported both ways.",
  { x: M, y: 5.75, w: 8.1, h: 0.7, fontSize: 16 });
const defs = [["TARGET", `Weekly net change in Lower-48 working gas, Bcf. ${D.n_weeks} weeks, 2010-01-08 to 2026-11-20.`],
  ["REPORT WEEK", "Gas days Friday to Thursday: EIA measures stocks at 9:00 a.m. Central on Friday."],
  ["HORIZONS", "h = 1, 2, 4 reports ahead, issued at the previous report's Thursday release."],
  ["WEATHER", "NOAA CPC daily heating degree days weighted by gas-heated homes; cooling degree days by population."]];
defs.forEach(([k, v], i) => {
  kicker(s, k, { x: 9.15, y: 1.75 + i * 1.22, w: 3.58, h: 0.28, color: C.accent1 });
  text(s, v, { x: 9.15, y: 2.05 + i * 1.22, w: 3.58, h: 0.85, fontSize: 14 });
});
s.addNotes(NOTES[2]);

// 3 · Evaluation design: proportional splits + the commit timeline + guards
pres.addSection({ title: "Design" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Design" });
s.addText("The test was opened once, after the rules were committed", { placeholder: "title" });
const span = 16.9, splits = [["Training  2010–2019", "521 weeks", 10, C.background2, C.text1],
  ["Validation  2020–2023", "209 targets per horizon", 4, "D5DCE5", C.text1], ["Test  2024–2026", "151 targets", 2.9, C.accent1, C.background1]];
let x0 = M;
splits.forEach(([a, b, yrs, fill, col], i) => {
  const w = CW * yrs / span;
  s.addShape(pres.shapes.RECTANGLE, { x: x0, y: 1.65, w, h: 0.9, fill: { color: fill }, line: { color: HEX.white, width: 1.5 }, objectName: `Split ${i + 1}` });
  text(s, [{ text: a, options: { bold: true, breakLine: true } }, { text: b }], { x: x0 + 0.15, y: 1.75, w: w - 0.25, h: 0.75, fontSize: 13, color: col });
  x0 += w;
});
kicker(s, "30 NOVEMBER 2026  ·  LOCAL COMMIT TIMES", { x: M, y: 2.95, w: 6, h: 0.3 });
const events = [["17:20", "Contract frozen", "ebc1180"], ["17:26", "Validation results", "46df471"], ["17:42", "Intervals, validation only", "0a52aa8"],
  ["18:10", "Test script committed", "75f2c6b"], ["18:13", "Test opened, once", "d28bdc8"]];
const tx = (i) => M + 0.9 + i * ((CW - 1.8) / 4);
s.addShape(pres.shapes.LINE, { x: tx(0), y: 3.9, w: tx(4) - tx(0), h: 0, line: { color: HEX.gray, width: 1.25 }, objectName: "Timeline" });
events.forEach(([t, lab, hash], i) => {
  const last = i === events.length - 1;
  s.addShape(pres.shapes.OVAL, { x: tx(i) - 0.11, y: 3.79, w: 0.22, h: 0.22, fill: { color: last ? C.accent1 : C.text1 }, line: { color: HEX.white, width: 1 } });
  text(s, t, { x: tx(i) - 1, y: 3.35, w: 2, h: 0.35, fontSize: 15, bold: true, align: "center", color: last ? C.accent1 : C.text1 });
  text(s, [{ text: lab, options: { breakLine: true } }, { text: hash, options: { fontFace: "Courier New", fontSize: 12, color: C.text2 } }],
    { x: tx(i) - 1.1, y: 4.12, w: 2.2, h: 0.7, fontSize: 13, align: "center" });
});
const guards = [["Rolling origin.", "Refit at each year's first origin on what was reported by then; the Kalman state updates weekly."],
  ["Weather cutoff.", "Observed degree days only up to the day before the release, origin-safe climatology after."],
  ["Equal cases.", "Every model and information set is scored on the same 209 validation and 151 test weeks."],
  ["Realistic lag.", "Everything re-run with NOAA posting two days late, as three file snapshots show."]];
guards.forEach(([a, b], i) => {
  text(s, [{ text: a + " ", options: { bold: true } }, { text: b }],
    { x: M + (i % 2) * (CW / 2 + 0.15), y: 5.2 + Math.floor(i / 2) * 0.82, w: CW / 2 - 0.15, h: 0.75, fontSize: 14 });
});
s.addNotes(NOTES[3]);

// 4 · Methods: two cards, one question
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Design" });
s.addText("Static weather response, or one that drifts?", { placeholder: "title" });
const sub = (t) => ({ text: t, options: { subscript: true } }), sup = (t) => ({ text: t, options: { superscript: true } });
const run = (t, o = {}) => ({ text: t, options: o });
const cards = [
  { x: M, fill: C.background2, tag: "STRONGEST PRE-SPECIFIED BASELINE", tagCol: C.accent2, name: "ols_ar1",
    eq: [run("Δ̂"), sub("t+h"), run(" = x"), sub("t+h"), sup("⊤"), run("β̂ + φ̂"), sup("h"), run("ε̂"), sub("t")],
    body: "One weather response, refit each January on every report published by then, plus a correction carrying forward last week's residual (φ̂ = its lag-one autocorrelation)." },
  { x: M + CW / 2 + 0.15, fill: HEX.rustTint, tag: "SELECTED ON VALIDATION", tagCol: C.accent1, name: "tvp_nl",
    eq: [run("Δ"), sub("t"), run(" = x"), sub("t"), sup("⊤"), run("β"), sub("t"), run(" + v"), sub("t"), run(",    β"), sub("t"), run(" = β"), sub("t−1"), run(" + w"), sub("t")],
    body: "Intercept, HDD and CDD coefficients follow random walks tracked by a Kalman filter; HDD², HDD × winter and CDD² bend the response at the cold end." },
];
cards.forEach((c) => {
  const w = CW / 2 - 0.15;
  s.addShape(pres.shapes.RECTANGLE, { x: c.x, y: 1.65, w, h: 3.15, fill: { color: c.fill }, line: { type: "none" }, objectName: `Card ${c.name}` });
  kicker(s, c.tag, { x: c.x + 0.35, y: 1.9, w: w - 0.7, h: 0.3, color: c.tagCol });
  text(s, c.name, { x: c.x + 0.35, y: 2.25, w: w - 0.7, h: 0.5, fontFace: "Courier New", fontSize: 22, bold: true });
  text(s, c.eq, { x: c.x + 0.35, y: 2.95, w: w - 0.7, h: 0.6, fontFace: "Cambria Math", fontSize: 22 });
  text(s, c.body, { x: c.x + 0.35, y: 3.8, w: w - 0.7, h: 1.4, fontSize: 15 });
});
text(s, [run("Both use  x", { italic: true }), sub("t"), run(" = (1, HDD", { italic: true }), sub("t"), run(", CDD", { italic: true }), sub("t"),
  run(", two annual Fourier pairs), with degree days summed over the report week under the information set in use.", { italic: true })],
  { x: M, y: 5.1, w: CW, h: 0.4, fontSize: 14, color: C.text2 });
text(s, [run("Also scored on the same weeks: ", { bold: true }), run("persistence · seasonal naive · five-year average (the market's yardstick) · ARIMA(1,0,2) + Fourier · ols · ols_nl · tvp")],
  { x: M, y: 5.65, w: CW, h: 0.4, fontSize: 14 });
s.addNotes(NOTES[4]);

// 5 · Main result: big number + ranked bar chart
pres.addSection({ title: "Results" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Results" });
const t1 = D.test_h1, cut = Math.round(100 * (1 - t1.tvp_nl / t1.avg5));
s.addText(`Public weather cuts the one-week error by ${cut}%`, { placeholder: "title" });
text(s, f1(t1.tvp_nl), { x: M, y: 1.7, w: 4.2, h: 1.25, fontFace: "Cambria", fontSize: 80, bold: true, color: C.accent1 });
text(s, "Bcf mean absolute error, selected model, test", { x: M, y: 2.95, w: 4.2, h: 0.35, fontSize: 14, color: C.text2 });
text(s, [run(`${f1(t1.avg5)}`, { bold: true }), run(" Bcf for the five-year average on the same 151 weeks")], { x: M, y: 3.55, w: 4.1, h: 0.7, fontSize: 18 });
text(s, [run(`${f1(D.lag2_h1.tvp_nl)} Bcf`, { bold: true }), run(` with NOAA's realistic two-day delay (five-year average unchanged).`)],
  { x: M, y: 4.45, w: 4.1, h: 0.75, fontSize: 15 });
text(s, [run("Against the best pre-specified baseline, ", {}), run("ols_ar1", { fontFace: "Courier New" }),
  run(` (${f1(t1.ols_ar1)}): Diebold–Mariano p = ${pfmt(D.confirm_h1.p_raw)}, Holm ${pfmt(D.confirm_h1.p_holm)}.`)],
  { x: M, y: 5.4, w: 4.1, h: 0.75, fontSize: 15 });
const BAR = [["tvp_nl  (Kalman, selected)", "tvp_nl", HEX.rust], ["ols_ar1  (+ error correction)", "ols_ar1", HEX.steel],
  ["ols  (weather regression)", "ols", HEX.steelLight], ["ARIMA + Fourier", "arima_fourier", HEX.gray],
  ["Five-year average", "avg5", HEX.ink], ["Persistence", "persistence", HEX.gray], ["Seasonal naive", "snaive", HEX.gray]];
s.addChart(pres.charts.BAR, [{ name: "Test MAE h = 1 (Bcf)", labels: BAR.map((b) => b[0]), values: BAR.map((b) => t1[b[1]]) }], {
  x: 5.1, y: 1.6, w: 7.65, h: 4.85, objectName: "Test MAE bar chart", barDir: "bar", chartColors: [HEX.gray], barGapWidthPct: 45,
  showTitle: true, title: "Test MAE one report ahead, Bcf (151 weeks)", titleFontSize: 13, titleColor: HEX.ink,
  showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0", dataLabelFontSize: 12, dataLabelColor: HEX.ink,
  showLegend: false, valAxisMinVal: 0, valAxisMaxVal: 45, valAxisMajorUnit: 10, valAxisHidden: true,
  catAxisLabelColor: HEX.ink, catAxisLabelFontSize: 12, valGridLine: { style: "none" }, catGridLine: { style: "none" }, ...axisFont() });
text(s, "Grey: no weather input  ·  ink: the market's yardstick  ·  blue: static weather regressions  ·  rust: selected model",
  { x: 5.1, y: 6.5, w: 7.65, h: 0.3, fontSize: 10, color: C.text2 });
s.addNotes(NOTES[5]);
fs.writeFileSync(path.join(HERE, ".bar_colors.json"), JSON.stringify(BAR.map((b) => b[2])));

// 6 · Ablation: dense table + the contract verdict
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Results" });
s.addText("Most of the gain survives without drifting coefficients", { placeholder: "title" });
const A = D.ablation, hd = (t) => ({ text: t, options: { bold: true, color: HEX.white, fill: { color: HEX.ink } } });
const code = (t) => ({ text: t, options: { fontFace: "Courier New", bold: true } });
const rows = [
  [hd("Model"), hd("What changes"), hd("Test MAE"), hd("p vs tvp_nl"), hd("Status")],
  [code("tvp_nl"), "Drifting intercept and weather; curved cold response", f2(t1.tvp_nl), "—", "selected"],
  [code("tvp_nl_int"), "Only the intercept drifts", f2(A.tvp_nl_int.mae), pfmt(A.tvp_nl_int.p_vs_tvp_nl), "post-test"],
  [code("ols_nl_ar1"), "No drift; curved cold response + error correction", f2(A.ols_nl_ar1.mae), pfmt(A.ols_nl_ar1.p_vs_tvp_nl), "post-test"],
  [code("ols_ar1"), "No drift; linear response + error correction", f2(t1.ols_ar1), pfmt(D.confirm_h1.p_raw), "pre-specified"],
];
s.addTable(rows, { x: M, y: 1.7, w: 8.3, colW: [1.55, 3.3, 1.0, 1.1, 1.35], fontSize: 14, color: HEX.ink, valign: "middle",
  border: { type: "solid", pt: 0.5, color: HEX.grid }, rowH: 0.62, margin: 0.08, objectName: "Ablation table" });
text(s, `h = 1, weather lag 1, 151 test weeks, Diebold–Mariano tests. Post-test rows were run after the test was opened and are exploratory (posthoc/out/ablation.csv).`,
  { x: M, y: 4.95, w: 8.3, h: 0.55, fontSize: 11, color: C.text2 });
text(s, [run("Removing the drift costs ", {}), run(`${f1(A.ols_nl_ar1.mae - t1.tvp_nl)} Bcf`, { bold: true }),
  run(` and is not significant (p = ${pfmt(A.ols_nl_ar1.p_vs_tvp_nl)}). Removing the curved cold response as well costs another `),
  run(`${f1(t1.ols_ar1 - A.ols_nl_ar1.mae)}`, { bold: true }), run(` (p = ${pfmt(A.ols_nl_ar1.p_vs_ols_ar1)}).`)],
  { x: 9.3, y: 1.75, w: 3.43, h: 2.3, fontSize: 16 });
s.addShape(pres.shapes.RECTANGLE, { x: 9.3, y: 3.3, w: 3.43, h: 1.85, fill: { color: C.background2 }, line: { type: "none" }, objectName: "Contract verdict" });
text(s, [run(`Validation Holm p = ${D.val_holm_selected.toFixed(3)}`, { bold: true, breakLine: true }),
  run("The contract required significance on validation first. The claim stays ", { breakLine: false }),
  run("selected and test-significant", { italic: true }), run(", not "), run("supported", { italic: true }), run(".")],
  { x: 9.5, y: 3.45, w: 3.05, h: 1.6, fontSize: 15 });
s.addNotes(NOTES[6]);

// 7 · Horizons: chart dominates
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Results" });
s.addText("Beyond one week, nothing deployable beats the five-year average", { placeholder: "title" });
const H = D.horizons, HL = ["h = 1", "h = 2", "h = 4"];
const LINES = [["Five-year average", "avg5", HEX.ink], ["ARIMA + Fourier", "arima_fourier", HEX.gray], ["ols_ar1", "ols_ar1", HEX.steel],
  ["tvp_nl", "tvp_nl", HEX.rust], ["tvp_nl, realized weather (not deployable)", "tvp_nl_oracle", HEX.rustLight]];
s.addChart(pres.charts.LINE, LINES.map(([n, k]) => ({ name: n, labels: HL, values: H[k] })), {
  x: M, y: 1.6, w: 8.5, h: 5.15, objectName: "MAE by horizon chart", chartColors: LINES.map((l) => l[2]), lineSize: 2.5,
  lineDataSymbol: "circle", lineDataSymbolSize: 8, showLegend: true, legendPos: "b", legendFontSize: 11, legendColor: HEX.ink,
  showTitle: true, title: "Test MAE by horizon, Bcf (151 weeks each)", titleFontSize: 13, titleColor: HEX.ink,
  valAxisMinVal: 0, valAxisMaxVal: 40, valAxisMajorUnit: 10, valAxisLabelColor: HEX.slate, catAxisLabelColor: HEX.ink,
  valAxisLabelFontSize: 11, catAxisLabelFontSize: 12, valGridLine: { color: HEX.grid, size: 0.5 }, catGridLine: { style: "none" }, ...axisFont() });
text(s, [run(`${f1(H.tvp_nl[1])} vs ${f1(H.avg5[1])}`, { bold: true, fontSize: 26, color: HEX.rust, breakLine: true }),
  run("Bcf at h = 2: the selected model against the five-year average. Not distinguishable.", { fontSize: 15 })],
  { x: 9.5, y: 1.85, w: 3.23, h: 1.6 });
text(s, [run(`${f1(H.tvp_nl_oracle[1])}`, { bold: true, fontSize: 26, color: HEX.rust, breakLine: true }),
  run("Bcf at h = 2 if the model is given the weather that actually happened. The missing input is a weather forecast; how much a real one would recover was not measured.", { fontSize: 15 })],
  { x: 9.5, y: 3.75, w: 3.23, h: 2.6 });
s.addNotes(NOTES[7]);

// 8 · Limitation: coverage by season
pres.addSection({ title: "Limits" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Limits" });
s.addText("Intervals are right on average and wrong by season", { placeholder: "title" });
const cov = (m, se) => [1, 2, 4].map((h) => D.coverage[`${m}|${se}|${h}`].coverage);
const wid = (m, se, h) => D.coverage[`${m}|${se}|${h}`].width;
const BARS = [["Split conformal, injection (Apr–Oct)", "split_conformal", "injection", HEX.splitInj],
  ["Split conformal, withdrawal (Nov–Mar)", "split_conformal", "withdrawal", HEX.splitWd],
  ["Season-conditional, injection (post-test)", "mondrian_season", "injection", HEX.rustLight],
  ["Season-conditional, withdrawal (post-test)", "mondrian_season", "withdrawal", HEX.rust]];
s.addChart([
  { type: pres.charts.BAR, data: BARS.map(([n, m, se]) => ({ name: n, labels: HL, values: cov(m, se) })),
    options: { barGrouping: "clustered", chartColors: BARS.map((b) => b[3]), barGapWidthPct: 60 } },
  { type: pres.charts.LINE, data: [{ name: "80% target", labels: HL, values: [0.8, 0.8, 0.8] }],
    options: { chartColors: [HEX.ink], lineSize: 1.5, lineDataSymbol: "none", lineDash: "dash" } },
], { x: M, y: 1.6, w: 8.5, h: 5.15, objectName: "Coverage by season chart", showLegend: true, legendPos: "b", legendFontSize: 11,
  legendColor: HEX.ink, showTitle: true, title: "tvp_nl 80% interval coverage on the test, by season", titleFontSize: 13, titleColor: HEX.ink,
  valAxisMinVal: 0.4, valAxisMaxVal: 1.0, valAxisMajorUnit: 0.1, valAxisLabelFormatCode: "0%", valAxisLabelColor: HEX.slate,
  catAxisLabelColor: HEX.ink, valAxisLabelFontSize: 11, catAxisLabelFontSize: 12, valGridLine: { color: HEX.grid, size: 0.5 },
  catGridLine: { style: "none" }, ...axisFont() });
const wd = cov("split_conformal", "withdrawal"), wdM = cov("mondrian_season", "withdrawal");
text(s, [run(`${Math.round(100 * Math.min(wd[1], wd[2]))}–${Math.round(100 * Math.max(wd[1], wd[2]))}%`, { bold: true, fontSize: 26, color: HEX.rust, breakLine: true }),
  run("of winter weeks covered at h ≥ 2 by the contract's split-conformal intervals, which cover about 80% overall.", { fontSize: 15 })],
  { x: 9.5, y: 1.85, w: 3.23, h: 1.75 });
text(s, [run("Calibrating within season ", { fontSize: 15 }), run("(post-test)", { fontSize: 15, italic: true }),
  run(` restores ${Math.round(100 * Math.min(...wdM))}–${Math.round(100 * Math.max(...wdM))}% in winter; the h = 2 winter interval widens from ${wid("split_conformal", "withdrawal", 2).toFixed(0)} Bcf to ${wid("mondrian_season", "withdrawal", 2).toFixed(0)} Bcf.`, { fontSize: 15 })],
  { x: 9.5, y: 3.75, w: 3.23, h: 1.5 });
text(s, [run("Also: ", { bold: true }), run("one 151-week test window; local commit timestamps before 4 Dec 2026; no weather-forecast input.")],
  { x: 9.5, y: 5.45, w: 3.23, h: 1.1, fontSize: 13, color: C.text2 });
s.addNotes(NOTES[8]);

// 9 · Close
pres.addSection({ title: "Close" });
s = pres.addSlide({ masterName: "DARK", sectionTitle: "Close" });
s.addText(`Public weather is worth about ${f1(t1.avg5 - t1.tvp_nl).replace(/\.\d$/, "")} Bcf a week one report ahead. The rest is still open.`, { placeholder: "title" });
const cols = [["HOLDS", `Observed weather more than halves the one-week error (${f1(t1.avg5)} → ${f1(t1.tvp_nl)} Bcf, ${f1(D.lag2_h1.tvp_nl)} at the realistic lag), and the selected model is the most accurate on both validation and test.`],
  ["DOES NOT HOLD", "Drift as the reason for the gain. Any deployable gain beyond one week. Season-blind interval calibration."],
  ["OPEN", "The prospective holdout: 1 of the 87 weeks its test needs is scored. A real weather forecast as the input for h ≥ 2."]];
cols.forEach(([k, v], i) => {
  const x = M + i * (CW / 3);
  kicker(s, k, { x, y: 3.45, w: CW / 3 - 0.4, h: 0.3, color: C.accent6 });
  text(s, v, { x, y: 3.85, w: CW / 3 - 0.4, h: 2.0, fontSize: 17, color: C.background1 });
});
text(s, "github.com/ian-lent/ml4ts_natgas  ·  code, data snapshot with SHA-256 manifest, 17 tests, AI-use disclosure",
  { x: M, y: 6.6, w: CW, h: 0.35, fontSize: 12, color: C.accent4 });
s.addNotes(NOTES[9]);

// Appendix A1 · full test table
pres.addSection({ title: "Appendix" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Appendix" });
s.addText("Appendix · Test MAE by model and horizon", { placeholder: "title" });
const NAMES = { persistence: "Persistence", snaive: "Seasonal naive", avg5: "Five-year average", arima_fourier: "ARIMA(1,0,2) + Fourier",
  ols: "ols", ols_ar1: "ols_ar1", ols_nl: "ols_nl", tvp: "tvp", tvp_nl: "tvp_nl (selected)" };
const WEATHER = new Set(["ols", "ols_ar1", "ols_nl", "tvp", "tvp_nl"]);
const trows = [[hd("Model"), hd("Weather input"), hd("h = 1"), hd("h = 2"), hd("h = 4")]].concat(
  Object.entries(D.test_table).map(([m, v]) => {
    const o = m === "tvp_nl" ? { bold: true, color: HEX.rust } : {};
    return [{ text: NAMES[m], options: o }, { text: WEATHER.has(m) ? "observed + climatology" : "none", options: o },
      ...v.map((x) => ({ text: f2(x), options: { ...o, align: "right" } }))];
  }));
s.addTable(trows, { x: M, y: 1.65, w: 9.2, colW: [3.0, 2.6, 1.2, 1.2, 1.2], fontSize: 14, color: HEX.ink, rowH: 0.45, margin: 0.08,
  border: { type: "solid", pt: 0.5, color: HEX.grid }, objectName: "Full test table" });
text(s, "Bcf, 151 targets per horizon, weather lag 1 (results/test_scores.csv). Lag 2 at h = 1: tvp_nl " +
  `${f2(D.lag2_h1.tvp_nl)}, ols_ar1 ${f2(D.lag2_h1.ols_ar1)} (p = ${pfmt(D.lag2_h1.p)}).`, { x: M, y: 6.3, w: 9.2, h: 0.5, fontSize: 11, color: C.text2 });
text(s, "Validation (2020–2023), h = 1: tvp_nl " +
  `${f2(D.val_h1.tvp_nl)}, ols_ar1 ${f2(D.val_h1.ols_ar1)}, five-year average ${f2(D.val_h1.avg5)}: the same order as on the test.`, { x: 10.1, y: 1.7, w: 2.63, h: 2.4, fontSize: 14 });

// Appendix A2 · data, reproducibility, AI use
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Appendix" });
s.addText("Appendix · Data, reproducibility and AI use", { placeholder: "title" });
const blocks = [["DATA", "EIA Weekly Natural Gas Storage Report: Lower-48 and regional working gas (dnav series NW2_EPG0_SWO_R48_BCF and regions), official 2025–26 release dates. NOAA Climate Prediction Center daily weighted degree days. All U.S. government works, fetched by script."],
  ["REPRODUCIBILITY", "Committed raw-data snapshot with a SHA‑256 manifest of all 67 files; pinned lock file; 17 automated tests including leakage perturbation tests; every test table regenerated byte for byte from the saved forecasts."],
  ["AI USE", "Claude Opus 5.5 (Anthropic) wrote the code, the contract drafts, the audits and the paper draft. The author ran the 13 checks in the methods guide on 4 December 2026. Full disclosure: paper §7 and docs/AI_DISCLOSURE.md."]];
blocks.forEach(([k, v], i) => {
  const x = M + i * (CW / 3);
  kicker(s, k, { x, y: 1.75, w: CW / 3 - 0.35, h: 0.3, color: C.accent1 });
  text(s, v, { x, y: 2.15, w: CW / 3 - 0.35, h: 3.5, fontSize: 15 });
});
text(s, "github.com/ian-lent/ml4ts_natgas", { x: M, y: 4.75, w: CW, h: 0.4, fontSize: 15, bold: true, color: C.accent2 });

(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log(OUT);
})();
