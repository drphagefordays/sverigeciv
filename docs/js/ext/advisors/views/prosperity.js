// Prosperity & Housing advisor: income vs home values, poverty, rents and unemployment.
import { esc, fin, colorScale, RAMPS } from "../core/util.js";
import { money, dollars, pct, int, count3, fmtShort } from "../core/fmt.js";
import { barList, histogram, rampLegend } from "../core/charts.js";
import { createTable } from "../core/table.js";
import { createScatter } from "../core/scatter.js";
import { section, tiles, segmented, lensButton, sourcesHtml, topBy, frameBtn } from "../core/view.js";
import { rowsHighlight } from "../core/data.js";

const METRO_MIN = 30000;
const BIG_METRO = 100000;

export function mount(ctx) {
  const { app, data, el, link } = ctx;
  const n = data.nat;
  const { states, metros, counties } = data.levels;

  const CC = app.data.nation?.countries || {};
  const ccList = Object.entries(CC);
  const span = (f, fmt) => { const v = ccList.map(([, c]) => c[f]).filter(fin); return v.length ? `${fmt(Math.min(...v))}–${fmt(Math.max(...v))}` : "–"; };
  const seInc = CC.SE?.median_income;
  el.insertAdjacentHTML("beforeend", tiles([
    { label: "Disposable income", value: span("median_income", money), sub: "median per consumption unit, by country" },
    { label: "House price (Sweden)", value: money(n.home_value), sub: "mean småhus sale 2025" },
    { label: "Unemployment", value: span("unemployment", (v) => pct(v)), sub: "by country; national definitions differ" },
  ]));

  // --- income vs home value -------------------------------------------------------------------------------------
  const aBody = section(el, { title: "What a home costs (Sweden)", note: "Sweden only for now: Norway, Finland and Denmark publish dwelling prices per m² rather than mean house sale prices, and those series are not on this map yet. Mean price of a house (småhus) sold in 2025 against residents' median earned income per adult. The dashed lines mark 3, 5 and 8 years of income: above them, houses are harder to afford. Drag a rectangle to select municipalities; hover the map to find one here." });
  const aCtl = document.createElement("div");
  aCtl.className = "adv-row";
  aBody.appendChild(aCtl);
  let level = counties ? "counties" : "metros";
  segmented(aCtl, { label: "Places", value: level, options: [...(counties ? [{ value: "counties", label: "Municipalities" }] : []), { value: "metros", label: "Municipality banners" }], onChange: (v) => { level = v; drawAfford(); } });
  for (const [id, label] of [["income", "Income lens"], ["home", "House price lens"]]) {
    const b = lensButton(app, id, label);
    if (b) aCtl.appendChild(b);
  }
  const ratioDomain = [2, 10];
  const ratioColor = colorScale({ type: "seq", domain: ratioDomain, ramp: RAMPS.heat });
  const lv = () => data.levels[level];
  const inc = (r) => (level === "counties" ? r.v.income : r.v.median_income);
  const ratioOf = (r) => (fin(r.v.home_value) && fin(inc(r)) && inc(r) > 0 ? r.v.home_value / inc(r) : null);
  const scatter = createScatter(aBody, {
    height: 310, points: [],
    x: { label: "Median earned income per adult", fmt: money, log: true },
    y: { label: "Mean house price", fmt: money, log: true },
    size: { label: "Population", fmt: count3, max: 14, min: 1.4 },
    refLines: [{ k: 3, label: "3×" }, { k: 5, label: "5×" }, { k: 8, label: "8×" }],
    color: (c) => ratioColor(c), colorLabel: "Home ÷ income", colorFmt: (v) => `×${(+v).toFixed(1)}`,
    onHover: (p) => { link.hover(p ? rowsHighlight(lv(), [p.row]) : null); affTable.setHot(p ? p.key : null, false); },
    onClick: (p) => lv().focus(p.row),
    onBrush: (set) => {
      const sel = set ? lv().rows.filter((r) => set.has(r.key)) : [];
      link.base(sel.length ? rowsHighlight(lv(), sel, { dim: true }) : null, { frame: sel.length > 1 });
      affTable.setSelected(set);
      selInfo.innerHTML = sel.length ? `<b>${int(sel.length)}</b> ${level} selected · ${count3(sel.reduce((a, r) => a + (r.v.population || 0), 0))} people ${frameBtn()}<button type="button" class="adv-mini" data-clear>Clear</button>` : "";
    },
  });
  aBody.insertAdjacentHTML("beforeend", rampLegend({ ramp: RAMPS.heat, domain: ratioDomain, fmt: (v) => `×${v}`, label: "House price ÷ income" }));
  const selInfo = document.createElement("div");
  selInfo.className = "adv-brushinfo";
  aBody.appendChild(selInfo);
  const clearSel = () => { scatter.setSelected(null); affTable.setSelected(null); link.base(null); selInfo.innerHTML = ""; };
  selInfo.addEventListener("click", (e) => { if (e.target.closest("[data-clear]")) clearSel(); });
  aBody.insertAdjacentHTML("beforeend", `<h4 class="adv-h4">Affordability table</h4>`);
  const affTable = createTable(aBody, {
    caption: "House price to income", rank: true, maxHeight: 260, rows: [], search: "Search places",
    columns: [
      { key: "name", label: "Place", align: "l", value: (r) => r.name, html: (r) => `${esc(r.name)} <span class="sub">${esc(r.sub)}</span>` },
      { key: "inc", label: "Income", value: inc, text: (r) => money(inc(r)) },
      { key: "home", label: "House", value: (r) => r.v.home_value, text: (r) => money(r.v.home_value) },
      { key: "ratio", label: "Ratio", value: (r) => ratioOf(r), html: (r) => fin(ratioOf(r)) ? `<span class="dot" style="background:${ratioColor(ratioOf(r))}"></span>×${ratioOf(r).toFixed(1)}` : "–" },
    ],
    sort: { key: "ratio", dir: "desc" },
    onHover: (r) => { link.hover(r ? rowsHighlight(lv(), [r]) : null); scatter.setHot(r ? r.key : null); },
    onClick: (r) => lv().focus(r),
  });
  function drawAfford() {
    clearSel();
    const rows = lv().rows.filter((r) => fin(ratioOf(r)));
    scatter.update({
      points: rows.map((r) => ({ key: r.key, x: inc(r), y: r.v.home_value, s: r.v.population, c: ratioOf(r), label: r.name, sub: r.sub, row: r })),
      labels: topBy(rows, (r) => r.v.population, { n: 6 }).map((x) => x.r.key),
    });
    affTable.setRows(rows);
  }
  drawAfford();

  // --- poverty --------------------------------------------------------------------------------------------------
  let povHist = null;
  if (counties) {
    const pBody = section(el, { title: "Low income", note: "Municipalities by the share of residents with a low economic standard: household disposable income per consumption unit below 60% of the national median (SCB, SSB, Statistics Finland, Statistics Denmark). Each country is measured against its own median, so a share reads as low income within that country. Hover a bar to outline those municipalities; the table lists them all." });
    const pCtl = document.createElement("div");
    pCtl.className = "adv-row";
    pBody.appendChild(pCtl);
    const lb = lensButton(app, "poverty", "Low-income lens");
    if (lb) pCtl.appendChild(lb);
    const pHost = document.createElement("div");
    pBody.appendChild(pHost);
    const usPov = (() => {
      let a = 0, w = 0;
      for (const r of counties.rows) if (fin(r.v.poverty) && fin(r.v.population)) { a += r.v.poverty * r.v.population; w += r.v.population; }
      return w ? a / w : null;
    })();
    povHist = histogram(pHost, {
      values: counties.rows.map((r) => ({ key: r.key, v: r.v.poverty, w: r.v.population })), bins: 30, domain: [0, 0.45], height: 120,
      fmt: (v) => fmtShort("pct", v), unitLabel: "municipalities", label: "Histogram of municipality low-income shares",
      colorOf: (_, t) => colorScale({ type: "seq", domain: [0, 1], ramp: RAMPS.heat })(t),
      markers: fin(usPov) ? [{ v: usPov, label: `Norden ${pct(usPov)}` }] : [],
      onHover: (bin) => link.hover(bin ? rowsHighlight(counties, bin.keys.map((k) => counties.byKey.get(k)), { dim: true }) : null),
    });
    const povTable = createTable(pBody, {
      caption: "Municipality low-income shares", rank: true, maxHeight: 240, rows: counties.rows.filter((r) => fin(r.v.poverty)), search: "Search municipalities",
      columns: [
        { key: "name", label: "Municipality", align: "l", value: (r) => r.name, html: (r) => `${esc(r.name)} <span class="sub">${esc(r.sub)}</span>` },
        { key: "population", label: "People", value: (r) => r.v.population, text: (r) => count3(r.v.population) },
        { key: "poverty", label: "Low inc.", value: (r) => r.v.poverty, text: (r) => pct(r.v.poverty), bar: { max: 0.5, color: "rgba(232,119,74,.4)" } },
        { key: "eq_income", label: "Disp. income", value: (r) => r.v.eq_income, text: (r) => money(r.v.eq_income), title: "Median disposable income per consumption unit, euros" },
      ],
      sort: { key: "poverty", dir: "desc" },
      onHover: (r) => link.hover(r ? rowsHighlight(counties, [r]) : null),
      onClick: (r) => counties.focus(r),
    });
    ctx.cleanup(() => povTable.destroy());
  }

  // --- rent -----------------------------------------------------------------------------------------------------
  if (counties && counties.rows.some((r) => fin(r.v.rent_m2))) {
    const rBody = section(el, { title: "Rents (Sweden)", note: "Sweden only. Median annual rent per square metre in rental flats (hyresrätter), latest year (SCB). Swedish rents are set by negotiation between landlords and the tenants' union (bruksvärdessystemet), so they vary far less between places than house prices do." });
    const rb = lensButton(app, "rent", "Rent lens");
    if (rb) rBody.appendChild(rb);
    const rRows = counties.rows.filter((r) => fin(r.v.rent_m2));
    const rentRows = (list) => list.map((x) => ({ key: x.r.key, label: x.r.name, sub: x.r.sub, value: x.v, text: `€${int(x.v)}/m²`, row: x.r }));
    const rOpts = { onHover: (r) => link.hover(r ? rowsHighlight(counties, [r.row]) : null), onClick: (r) => counties.focus(r.row) };
    const hi = topBy(rRows, (r) => r.v.rent_m2, { n: 10 });
    const lo = topBy(rRows, (r) => r.v.rent_m2, { n: 5, asc: true });
    const rmax = Math.max(...hi.map((x) => x.v));
    rBody.insertAdjacentHTML("beforeend", `<h4 class="adv-h4">Highest</h4>`);
    barList(rBody, { ...rOpts, rows: rentRows(hi), max: rmax, ariaLabel: "Highest rents" });
    rBody.insertAdjacentHTML("beforeend", `<h4 class="adv-h4">Lowest</h4>`);
    barList(rBody, { ...rOpts, rows: rentRows(lo), max: rmax, ariaLabel: "Lowest rents" });
    rBody.insertAdjacentHTML("beforeend", `<p class="adv-note">Sweden: €${int(n.rent_m2)} per m² a year, about €${int((n.rent_m2 * 70) / 12)} a month for a 70 m² flat at the median rate (an illustration, not a published figure).</p>`);
  }

  // --- unemployment ---------------------------------------------------------------------------------------------
  const uBody = section(el, { title: "Unemployment", note: `Each country counts unemployment its own way, so places are ranked within one country at a time. Sweden: unemployed ÷ labour force 16–65 (SCB). Norway: registered fully unemployed, 15–74 (SSB 13563). Finland: register-based, 18–64, year end 2024 (StatFin 115b), which runs above the survey rate. Denmark: gross unemployment (DST AUP01). Municipalities of ${count3(BIG_METRO)}+ people.` });
  const uHost = document.createElement("div");
  let uLevel = "states", uCC = "SE";
  segmented(uBody, { label: "Country", value: uCC, options: ccList.map(([k, c]) => ({ value: k, label: c.name })), onChange: (v) => { uCC = v; drawU(); } });
  segmented(uBody, { label: "Areas", value: uLevel, options: [{ value: "states", label: "Regions" }, { value: "metros", label: "Large municipalities" }], onChange: (v) => { uLevel = v; drawU(); } });
  uBody.appendChild(uHost);
  function drawU() {
    uHost.innerHTML = "";
    drawUWith(uLevel === "states" ? states : metros, uLevel === "states" ? 0 : BIG_METRO, true);
  }
  function drawUWith(lvU, min, first) {
    let inCC = lvU.rows.filter((r) => (r.v.country || "SE") === uCC);
    if (first && lvU === states && !inCC.some((r) => fin(r.v.unemployment))) {
      uHost.insertAdjacentHTML("beforeend", `<p class="adv-note">No regional rate is on this map for ${esc(CC[uCC]?.name || uCC)}; showing large municipalities instead.</p>`);
      return drawUWith(metros, BIG_METRO);
    }
    const ref = CC[uCC]?.unemployment ?? n.unemployment;
    const high = topBy(inCC, (r) => r.v.unemployment, { n: 8, min });
    const low = topBy(inCC, (r) => r.v.unemployment, { n: 8, min, asc: true });
    const max = Math.max(...high.map((x) => x.v));
    const mk = (list) => list.map((x) => ({ key: x.r.key, label: x.r.name, sub: lvU === metros ? x.r.sub : "", value: x.v, text: pct(x.v), tone: fin(ref) && x.v > ref * 1.03 ? "bad" : fin(ref) && x.v < ref * 0.97 ? "good" : null, row: x.r }));
    const o = { max, onHover: (r) => link.hover(r ? rowsHighlight(lvU, [r.row]) : null), onClick: (r) => lvU.focus(r.row) };
    uHost.insertAdjacentHTML("beforeend", `<h4 class="adv-h4">Highest</h4>`);
    barList(uHost, { ...o, rows: mk(high) });
    uHost.insertAdjacentHTML("beforeend", `<h4 class="adv-h4">Lowest</h4>`);
    barList(uHost, { ...o, rows: mk(low) });
  }
  drawU();

  el.insertAdjacentHTML("beforeend", sourcesHtml(data, ["scb", "nordic"], [
    "Disposable income is the median per consumption unit (EU scale), 2024, converted to euros at the 2024 average rates; it is not adjusted for price levels, which run highest in Denmark and Norway (Eurostat price level indices).",
    "Sweden's affordability chart uses median total earned income (sammanräknad förvärvsinkomst) per resident aged 20+, which includes pensions, so municipalities with many retirees read lower.",
    "House prices are mean purchase prices of permanent småhus actually sold in 2025 (Lantmäteriet's property register via SCB); flats (bostadsrätter) are not published by municipality, so city-centre housing costs are understated.",
    "Low income is each statistics office's relative measure (below 60% of its own national median disposable income per consumption unit); it does not adjust for local living costs.",
    ...(data.countiesOffMap ? [`${int(data.countiesOffMap)} of the smallest municipalities are smaller than one hex, so selecting them outlines nothing on the map.`] : []),
  ]));

  return {
    onMapHover(h) {
      const l = lv();
      const r = h.cell >= 0 ? l.rowAtCell(h.cell) : null;
      scatter.setHot(r ? r.key : null);
      affTable.setHot(r ? r.key : null);
      if (povHist && counties) {
        const c = h.cell >= 0 ? counties.rowAtCell(h.cell) : null;
        povHist.setHot(c ? povHist.binOf(c.v.poverty)?.i ?? null : null);
      }
    },
    onEscape() {
      if (scatter.selected) { clearSel(); return true; }
      return false;
    },
  };
}
