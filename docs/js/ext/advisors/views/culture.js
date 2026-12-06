// Culture advisor ("Keeper of Wonders"): wonders by published rule (wonders.json), the Faith and Amenities lenses with
// Nordic build: folk-church membership (four countries), wellbeing (SCB, Kolada) and rescue-service call-outs to natural hazards (MCF).
import { esc, fin, el as mk, colorScale } from "../core/util.js";
import { int, pct, money, count3 } from "../core/fmt.js";
import { barList, shareBar, histogram } from "../core/charts.js";
import { createTable } from "../core/table.js";
import { section, tiles, segmented, mapPicker, sourcesHtml } from "../core/view.js";
import { rowsHighlight } from "../core/data.js";
import { frameBox, focusPoint } from "../core/frame.js";

const KIND = {
  natural: { label: "Nature", color: "#6aa84f" },
  university: { label: "Universities", color: "#4a86d6" },
  landmark: { label: "World Heritage", color: "#e0b54c" },
  monument: { label: "World Heritage", color: "#e0b54c" },
};
const RULE_TITLE = { national_park: "National parks", world_heritage: "UNESCO World Heritage", research_university: "Universities" };
const DIS_COLOR = { storm: "#9a7bc9", flood: "#2fa4b8", landslide: "#b08a5a", wildfire: "#e8774a" };

export async function mount(ctx) {
  const { app, data, el, link } = ctx;
  const disastersP = app.loadData("disasters").catch(() => null); // lazy: only this advisor needs it
  const won = await app.loadData("wonders");
  const { states: stLevel, counties } = data.levels;

  // --- headline -------------------------------------------------------------------------------------------------
  const wonders = (won?.wonders || []).map((w) => ({ ...w, key: w.id }));
  const byKind = (k) => wonders.filter((w) => w.kind === k).length;
  let members = null;
  if (counties) {
    let a = 0, p = 0;
    for (const r of counties.rows) if (fin(r.v.church) && fin(r.v.population)) { a += r.v.church * r.v.population; p += r.v.population; }
    members = p ? a / p : null;
  }
  const tileEl = mk("div");
  el.appendChild(tileEl);
  const drawTiles = (dis) => {
    const byRule = (id) => wonders.filter((w) => w.rule === id).length;
    tileEl.innerHTML = tiles([
      { label: "Wonders", value: int(wonders.length), sub: `${byRule("national_park")} national parks · ${byRule("world_heritage")} World Heritage · ${byRule("research_university")} universities` },
      { label: "World Heritage", value: int(byRule("world_heritage")), sub: "UNESCO sites on the map, four countries" },
      { label: "Folk church ≈", value: fin(members) ? pct(members, 0) : "–", sub: "of residents are members (Sweden 2021, others 2025–26)" },
    ]);
  };
  drawTiles(null);

  // --- map colour -----------------------------------------------------------------------------------------------
  const mapRow = mk("div", "adv-sec adv-mapsec");
  el.appendChild(mapRow);
  const picker = mapPicker(ctx, mapRow, {
    value: "terrain",
    options: [
      { value: "terrain", label: "Terrain", lens: () => null },
      ...(app.lensById?.get("church") ? [{ value: "church", label: "Church", lens: () => "church" }] : []),
      ...(app.lensById?.get("life_exp") ? [{ value: "life", label: "Life expectancy", lens: () => "life_exp" }] : []),
      ...(app.lensById?.get("nat_hazards") ? [{ value: "dis", label: "Storms & floods", lens: () => "nat_hazards" }] : []),
      ...(app.lensById?.get("wildfire") ? [{ value: "fire", label: "Wildfire", lens: () => "wildfire" }] : []),
    ],
  });

  // --- wonders --------------------------------------------------------------------------------------------------
  let wonderBars = [];
  const bubbles = ctx.bubbles("wonders", {
    rMax: 9, minR: 9, alpha: 0.28,
    tip: (b) => `<b>${esc(b.it.name)}</b><br>${esc(RULE_TITLE[b.it.rule] || b.it.kind)} #${b.it.rank} · ${esc(metricText(b.it))}${b.it.curated ? `<br><span class="sub">hand-picked, not ranked by data</span>` : ""}`,
    onHover: (b) => { for (const w of wonderBars) w.setHot(b ? b.key : null); },
    onClick: (b) => flyTo(b.it),
  });
  if (won && wonders.length) {
    const wBody = section(el, { title: "Wonders", kicker: "Each chosen by a published rule", note: "Hover a wonder to find it on the map; click to fly there. National parks are ranked by area within each country, universities by size (Sweden by total costs, the others by students); World Heritage sites are UNESCO's list, in alphabetical order." });
    let kind = "all";
    segmented(wBody, {
      label: "Kind", value: kind,
      options: [{ value: "all", label: "All" }, ...Object.entries(KIND).filter(([k]) => byKind(k)).map(([k, v]) => ({ value: k, label: v.label }))],
      onChange: (v) => { kind = v; drawWonders(); },
    });
    const wHost = mk("div");
    wBody.appendChild(wHost);
    function drawWonders() {
      wHost.innerHTML = "";
      wonderBars = [];
      const vis = wonders.filter((w) => kind === "all" || w.kind === kind);
      for (const rule of won.rules || []) {
        const list = vis.filter((w) => w.rule === rule.id);
        if (!list.length) continue;
        wHost.insertAdjacentHTML("beforeend", `<h4 class="adv-h4">${esc(RULE_TITLE[rule.id] || rule.id)}</h4><p class="adv-note adv-rule">${esc(rule.text)}</p>`);
        const host = mk("div");
        wHost.appendChild(host);
        const val = (w) => (w.rule === "research_university" ? (w.metrics?.students_fte ?? w.metrics?.students) : w.rule === "national_park" ? w.metrics?.area_km2 : null);
        wonderBars.push(barList(host, {
          rank: !rule.curated, compact: true, ariaLabel: RULE_TITLE[rule.id] || rule.id,
          rows: list.map((w) => ({ key: w.key, label: w.short || w.name, full: w.name, sub: w.state, value: val(w), text: metricText(w), color: KIND[w.kind]?.color })),
          onHover: (r) => {
            const w = r ? wonders.find((x) => x.key === r.key) : null;
            link.hover(w ? { cells: new Set(w.cells && w.cells.length ? w.cells : w.cell != null ? [w.cell] : []), label: w.short || w.name } : null);
            bubbles.setHot(w ? w.key : null);
          },
          onClick: (r) => flyTo(wonders.find((x) => x.key === r.key)),
        }));
      }
      bubbles.set(vis.filter((w) => fin(w.x) && fin(w.y)).map((w) => ({ key: w.key, x: w.x, y: w.y, value: 1, color: KIND[w.kind]?.color || "#ccc", it: w })), { vMax: 1 });
    }
    drawWonders();
    wBody.insertAdjacentHTML("beforeend", `<p class="adv-note">Map markers: <i class="dot" style="background:${KIND.natural.color}"></i>natural · <i class="dot" style="background:${KIND.university.color}"></i>university · <i class="dot" style="background:${KIND.landmark.color}"></i>World Heritage.</p>`);
  } else el.insertAdjacentHTML("beforeend", `<p class="adv-empty pad">wonders.json is not built.</p>`);
  function flyTo(w) {
    if (!w) return;
    if (w.cells && w.cells.length > 2) {
      const b = app.highlightBounds({ cells: new Set(w.cells) });
      if (b) return frameBox(app, b, { pad: 60, maxScale: 3 });
    }
    focusPoint(app, w.x, w.y, Math.min(app.cam.maxScale, Math.max(app.cam.scale, (app.cam.fitScale || 1) * 3.2)));
  }

  // --- faith: folk-church membership ------------------------------------------------------------------------
  let faithStates = null, faithTable = null;
  if (counties && counties.rows.some((r) => fin(r.v.church))) {
    const fBody = section(el, { title: "Faith", kicker: "Folk-church membership" });
    fBody.insertAdjacentHTML("beforeend", `<p class="adv-callout adv-caveat">Members of each country's Lutheran folk church as a share of residents: Svenska kyrkan (31 December 2021), Den norske kirke (2025, SSB 12025), the Evangelical Lutheran Church of Finland (2025, StatFin 11ra) and Folkekirken (1 January 2026, DST KM6). Membership is a registration, not a measure of belief or attendance: Sweden's and Norway's were state churches until 2000 and 2017, Denmark's Folkekirke is still established by the constitution and Finland's has a special status in law, and most residents still belong without worshipping weekly. Other faiths publish no comparable municipal figures.</p>`);
    const natAll = counties.rows.filter((r) => fin(r.v.church) && fin(r.v.population));
    const natPop = natAll.reduce((a, r) => a + r.v.population, 0);
    const natMembers = natAll.reduce((a, r) => a + r.v.church * r.v.population, 0);
    fBody.insertAdjacentHTML("beforeend", `<p class="adv-note">About <b>${pct(natMembers / natPop, 0)}</b> of residents on the map belonged (${count3(natMembers)} people).</p>`);
    let order = "most";
    const sRow = mk("div", "adv-row");
    fBody.appendChild(sRow);
    sRow.insertAdjacentHTML("beforeend", `<span class="adv-note" style="margin:0">Regions by share of residents in the church ≈</span>`);
    segmented(sRow, { label: "Order", value: order, options: [{ value: "most", label: "Most" }, { value: "fewest", label: "Fewest" }], onChange: (v) => { order = v; drawFaith(); } });
    const sHost = mk("div");
    fBody.appendChild(sHost);
    const lensChurch = app.lensById?.get("church");
    const fColor = colorScale({ type: "seq", domain: lensChurch?.domain || [0.3, 0.8], ramp: lensChurch?.ramp });
    function drawFaith() {
      sHost.innerHTML = "";
      const list = stLevel.rows.filter((r) => fin(r.v.church)).sort((a, b) => (order === "most" ? b.v.church - a.v.church : a.v.church - b.v.church)).slice(0, 10);
      faithStates = barList(sHost, {
        rank: true, compact: true, max: 1, ariaLabel: "Regions by folk-church membership",
        rows: list.map((r) => ({ key: r.key, label: r.name, value: r.v.church, text: pct(r.v.church, 0), color: fColor(r.v.church) })),
        onHover: (x) => link.hover(x ? rowsHighlight(stLevel, [stLevel.byKey.get(x.key)], { dim: true }) : null),
        onClick: (x) => { picker.set("church"); stLevel.focus(stLevel.byKey.get(x.key)); },
      });
    }
    drawFaith();
    faithTable = createTable(fBody, {
      caption: "Municipalities by church membership", rank: true, maxHeight: 220, search: "Search municipalities", rows: natAll,
      columns: [
        { key: "name", label: "Municipality", align: "l", width: "minmax(0,1.6fr)", value: (r) => r.name, html: (r) => `${esc(r.name)} <span class="sub">${esc(r.sub)}</span>` },
        { key: "church", label: "Members", value: (r) => r.v.church, text: (r) => pct(r.v.church, 0), bar: { max: 1, color: "rgba(201,164,58,.3)" } },
        { key: "foreign_born", label: "Born abroad", value: (r) => r.v.foreign_born, text: (r) => pct(r.v.foreign_born, 0), hideBelow: 380 },
      ],
      sort: { key: "church", dir: "desc" },
      onHover: (r) => link.hover(r ? rowsHighlight(counties, [r]) : null),
      onClick: (r) => counties.focus(r),
    });
    fBody.insertAdjacentHTML("beforeend", `<p class="adv-note">Region figures are population-weighted means of municipality shares (≈). In every country membership runs highest in rural municipalities and lowest in the capitals and their suburbs, where more residents were born abroad.</p>`);
  }

  // --- wellbeing --------------------------------------------------------------------------------------------------
  let amenHist = null, amenTable = null;
  if (counties && counties.rows.some((r) => fin(r.v.life))) {
    const aBody = section(el, { title: "Wellbeing", kicker: "Life expectancy: Sweden and Denmark" });
    aBody.insertAdjacentHTML("beforeend", `<p class="adv-note">Life expectancy at birth, 2021–2025, the mean of men's and women's figures (SCB; DST HISBK). Norway and Finland do not publish it by municipality. The other columns are Sweden only. Good health is the share of adults rating their own health good (Folkhälsomyndigheten's national survey via Kolada). The safety index is Kolada's composite of crime, injuries and fire. Trust is the share of Medborgarundersökningen respondents who trust Riksdag politicians (only municipalities that took part).</p>`);
    const rows = counties.rows.filter((r) => fin(r.v.life));
    const lensLife = app.lensById?.get("life_exp");
    const dom = [Math.min(...rows.map((r) => r.v.life)), Math.max(...rows.map((r) => r.v.life))];
    const aColor = colorScale({ type: "seq", domain: lensLife?.domain || dom, ramp: lensLife?.ramp });
    const natLife = rows.reduce((a, r) => a + r.v.life * (r.v.population || 0), 0) / rows.reduce((a, r) => a + (r.v.population || 0), 0);
    amenHist = histogram(aBody, {
      values: rows.map((r) => ({ key: r.key, v: r.v.life })), bins: 28, domain: [Math.floor(dom[0]), Math.ceil(dom[1])],
      fmt: (v) => v.toFixed(1), unitLabel: "kommuner", label: "Histogram of municipality life expectancy",
      colorOf: (v) => aColor(v), markers: [{ v: natLife, label: `${natLife.toFixed(1)} yrs, residents' average` }],
      onHover: (bin) => link.hover(bin ? rowsHighlight(counties, bin.keys.map((k) => counties.byKey.get(k)), { dim: true }) : null),
    });
    amenTable = createTable(aBody, {
      caption: "Municipalities by life expectancy", rank: true, maxHeight: 240, search: "Search municipalities", rows,
      columns: [
        { key: "name", label: "Municipality", align: "l", width: "minmax(0,1.5fr)", value: (r) => r.name, html: (r) => `${esc(r.name)} <span class="sub">${esc(r.sub)}</span>` },
        { key: "life", label: "Life exp.", value: (r) => r.v.life, text: (r) => `${r.v.life.toFixed(1)}`, bar: { min: dom[0] - 0.5, max: dom[1], color: "rgba(126,207,142,.3)" } },
        { key: "good_health", label: "Good health", short: "Good self-rated health", value: (r) => r.v.good_health, text: (r) => pct(r.v.good_health, 0), title: "Adults rating their health good or very good" },
        { key: "safety_index", label: "Safety", value: (r) => r.v.safety_index, text: (r) => (fin(r.v.safety_index) ? r.v.safety_index.toFixed(0) : "–"), title: "Kolada safety index (N00301)", hideBelow: 380 },
        { key: "trust_riksdag", label: "Trust", value: (r) => r.v.trust_riksdag, text: (r) => pct(r.v.trust_riksdag, 0), title: "Trust in Riksdag politicians (Medborgarundersökningen; blank where the municipality did not take part)", hideBelow: 420 },
      ],
      sort: { key: "life", dir: "desc" },
      onHover: (r) => link.hover(r ? rowsHighlight(counties, [r]) : null),
      onClick: (r) => counties.focus(r),
    });
  }

  // --- disasters (lazy) -----------------------------------------------------------------------------------------
  const dSec = section(el, { title: "Disasters (Sweden)", kicker: "Rescue-service call-outs · MCF" });
  dSec.innerHTML = `<p class="adv-loading">Reading the rescue-service records…</p>`;
  const srcEl = mk("div");
  el.appendChild(srcEl);
  const drawSources = (dis) => {
    srcEl.innerHTML = sourcesHtml(data, [...(won?.sources || []), "svk", "nordic", "scb", "kolada", ...(dis?.sources || ["mcf"])], [
      "Church membership is a registration in the Lutheran folk church (Svenska kyrkan, Den norske kirke, the Evangelical Lutheran Church of Finland, Folkekirken), not a measure of belief. Sweden's newest municipal release is for 2021; the others are 2025–2026.",
      "Disasters are Sweden only: Norway, Finland and Denmark publish no comparable municipal series of rescue-service call-outs. Sweden has no disaster-declaration system: the disaster records are rescue-service call-outs logged by the 21 rescue services and compiled by MCF. A call-out is a response, not a measure of damage, and one storm produces hundreds.",
      "National parks are ranked by area because none of the four countries counts visitors in every park. World Heritage sites are listed alphabetically, as UNESCO does not rank them.",
      "Swedish university costs are the institutions' total operating costs in their 2025 annual reports (UKÄ), shown in euros. Norway, Finland and Denmark rank their universities by students (SSB 08585, Statistics Finland, DST INST20).",
    ]);
  };
  drawSources(null);
  let dState = null, dCounty = null;
  disastersP.then((dis) => {
    if (!active()) return;
    if (!dis) dSec.innerHTML = `<p class="adv-empty">disasters.json is not built.</p>`;
    else drawDisasters(dis);
    drawTiles(dis);
    drawSources(dis);
  });

  function drawDisasters(D) {
    dSec.innerHTML = "";
    const fema = D.fema || {}, natl = D.national || {};
    dSec.insertAdjacentHTML("beforeend", `<p class="adv-callout adv-caveat">A call-out is the rescue service responding, not a measure of damage: a single storm such as Gudrun (January 2005) produces thousands.</p><p class="adv-note">${esc(fema.rule || "")}</p>`);
    const cols = fema.counties?.columns || [];
    const ci = Object.fromEntries(cols.map((k, j) => [k, j]));
    const cRows = new Map((fema.counties?.rows || []).map((r) => [r[ci.geoid], r]));
    const types = fema.types || [];
    const nat = {};
    for (const s of Object.values(fema.states || {})) for (const [k, v] of Object.entries(s.by_type || {})) nat[k] = (nat[k] || 0) + (v || 0);
    const natTotal = Object.values(fema.states || {}).reduce((a, s) => a + (s.total || 0), 0);
    dSec.insertAdjacentHTML("beforeend", `<h4 class="adv-h4">${int(natTotal)} call-outs to storms, floods and landslides, ${esc((fema.window || [])[0]?.slice(0, 4) || "")}–${esc((fema.window || [])[1]?.slice(0, 4) || "")}, by type</h4>`);
    const typeCounties = (id) => counties ? counties.rows.filter((r) => { const x = cRows.get(r.key); return x && x[ci[id]] > 0; }) : [];
    shareBar(dSec, {
      parts: types.map((t) => ({ key: t.id, label: t.name, value: nat[t.id] || 0, color: DIS_COLOR[t.id] || "#999", text: int(nat[t.id] || 0) })),
      onHover: (p) => link.hover(p ? rowsHighlight(counties, typeCounties(p.key), { dim: true, label: `Municipalities with ${p.label.toLowerCase()} call-outs` }) : null),
      onClick: () => picker.set("dis"),
    });
    const sRows = Object.entries(fema.states || {}).map(([a, f]) => {
      const row = stLevel.byKey.get(a);
      return { key: a, name: row?.name || a, row, total: f.total, ...f.by_type, perK: row?.v?.population ? (f.total / row.v.population) * 1e5 : null };
    });
    dSec.insertAdjacentHTML("beforeend", `<h4 class="adv-h4">By region</h4>`);
    dState = createTable(dSec, {
      caption: "Call-outs by region", rank: true, maxHeight: 240, search: "Search region", rows: sRows,
      columns: [
        { key: "name", label: "Regions", align: "l", width: "minmax(0,1.4fr)", value: (r) => r.name },
        { key: "total", label: "Call-outs", value: (r) => r.total, text: (r) => int(r.total), bar: { max: Math.max(...sRows.map((r) => r.total || 0), 1), color: "rgba(207,106,74,.3)" } },
        { key: "storm", label: "Storm", value: (r) => r.storm, text: (r) => int(r.storm) },
        { key: "flood", label: "Flood", value: (r) => r.flood, text: (r) => int(r.flood), hideBelow: 380 },
        { key: "landslide", label: "Slide", value: (r) => r.landslide, text: (r) => int(r.landslide), hideBelow: 420 },
        { key: "perK", label: "/100k", short: "per 100,000 residents", value: (r) => r.perK, text: (r) => (fin(r.perK) ? r.perK.toFixed(0) : "–"), title: "Call-outs per 100,000 residents (2025 population)" },
      ],
      sort: { key: "total", dir: "desc" },
      onHover: (r) => link.hover(r?.row ? rowsHighlight(stLevel, [r.row], { dim: true }) : null),
      onClick: (r) => { if (r.row) stLevel.focus(r.row); },
    });
    if (counties) {
      dSec.insertAdjacentHTML("beforeend", `<h4 class="adv-h4">Municipalities with the most call-outs</h4>`);
      const rows = counties.rows.filter((r) => cRows.has(r.key)).map((r) => ({ ...r, dx: cRows.get(r.key) }));
      dCounty = createTable(dSec, {
        caption: "Municipalities by call-outs", rank: true, maxHeight: 240, search: "Search municipalities", rows,
        columns: [
          { key: "name", label: "Municipality", align: "l", width: "minmax(0,1.6fr)", value: (r) => r.name, html: (r) => `${esc(r.name)} <span class="sub">${esc(r.sub)}</span>` },
          { key: "total", label: "Call-outs", value: (r) => r.dx[ci.total], text: (r) => int(r.dx[ci.total]), bar: { max: Math.max(...rows.map((r) => r.dx[ci.total] || 0), 1), color: "rgba(207,106,74,.3)" } },
          { key: "top", label: "Mostly", align: "l", width: "minmax(0,1fr)", hideBelow: 380, value: (r) => topType(r.dx), text: (r) => types.find((t) => t.id === topType(r.dx))?.name.split(/[ ,&]/)[0] || "–" },
          { key: "last", label: "Last year", align: "l", width: "64px", value: (r) => r.dx[ci.last_date], text: (r) => (r.dx[ci.last_date] || "–").slice(0, 4) },
        ],
        sort: { key: "total", dir: "desc" },
        onHover: (r) => link.hover(r ? rowsHighlight(counties, [counties.byKey.get(r.key)]) : null),
        onClick: (r) => counties.focus(counties.byKey.get(r.key)),
      });
      function topType(x) {
        let best = null, bv = 0;
        for (const t of types) if ((x[ci[t.id]] || 0) > bv) { bv = x[ci[t.id]]; best = t.id; }
        return best;
      }
    }
    const years = (natl.by_year || []).filter((y) => y.year >= 2005);
    if (years.length) {
      dSec.insertAdjacentHTML("beforeend", `<h4 class="adv-h4">Storm call-outs per year</h4>`);
      dSec.appendChild(columnChart(years, (y) => y.storm || 0, (y) => `${y.year}: ${int(y.storm)} storm, ${int(y.flood)} flood, ${int(y.landslide)} landslide call-outs`, "#9a7bc9"));
      const fy = (natl.by_year || []).filter((y) => fin(y.wildfire_ha));
      dSec.insertAdjacentHTML("beforeend", `<h4 class="adv-h4">Wildfire area per year (hectares)</h4>`);
      dSec.appendChild(columnChart(fy, (y) => y.wildfire_ha || 0, (y) => `${y.year}: ${int(y.wildfire_ha)} ha burnt`, "#e8774a"));
      const worst = natl.worst_years || [];
      if (worst.length) {
        const nm = { storm: "Storm", flood: "Flood", landslide: "Landslide", wildfire: "Wildfire" };
        dSec.insertAdjacentHTML("beforeend", `<h4 class="adv-h4">The worst years</h4><ol class="adv-olist">${worst.map((e) => `<li><b>${esc(nm[e.type] || e.type)} ${e.year}</b> <span class="sub">${e.calls != null ? `${int(e.calls)} call-outs` : `${int(e.hectares)} ha burnt`} · most in ${e.top_kommuner.map((k) => esc(k[1] || k[0])).join(", ")}</span></li>`).join("")}</ol>`);
      }
      if (natl.note) dSec.insertAdjacentHTML("beforeend", `<p class="adv-note">${esc(natl.note)}</p>`);
    }
  }

  const api = {
    onMapHover(h) {
      const owner = h.cell >= 0 ? app.w.raw.owner[h.cell] : -1;
      const sr = owner >= 0 ? stLevel.rows[owner] : null;
      faithStates?.setHot(sr ? sr.key : null);
      dState?.setHot(sr ? sr.key : null, false);
      const c = h.cell >= 0 && counties ? counties.rowAtCell(h.cell) : null;
      amenHist?.setHot(c && amenHist.binOf ? amenHist.binOf(c.v.life)?.i ?? null : null);
      faithTable?.setHot(c ? c.key : null, false);
      amenTable?.setHot(c ? c.key : null, false);
      dCounty?.setHot(c ? c.key : null, false);
      if (h.item?.kind === "wonder") for (const w of wonderBars) w.setHot(h.item.data?.id ?? null);
    },
    onMapClick(ev) {
      if (ev.item?.kind !== "wonder") return false;
      flyTo(wonders.find((w) => w.id === ev.item.data?.id));
      return true;
    },
  };
  return api;

  function active() { return el.isConnected; }
}

const SEK_PER_EUR = 11.4325; // Eurostat ert_bil_eur_a, 2024 annual average
function metricText(w) {
  const m = w.metrics || {};
  if (w.rule === "research_university") return fin(m.total_cost_sek) ? `${money(m.total_cost_sek / SEK_PER_EUR)} costs · ${count3(m.students_fte)} students` : fin(m.students) ? `${count3(m.students)} students` : "–";
  if (w.rule === "national_park") return fin(m.area_km2) ? `${int(m.area_km2)} km²${m.established ? ` · since ${m.established}` : ""}` : "–";
  if (w.rule === "world_heritage") return m.inscribed ? `inscribed ${m.inscribed}` : "World Heritage";
  return "";
}

const titleCase = (s) => String(s || "").toLowerCase().replace(/\b([a-z])/g, (c) => c.toUpperCase()).replace(/\b(And|Of|The|In)\b/g, (w) => w.toLowerCase());

/** A small SVG column chart (one column per item). */
function columnChart(items, val, label, color = "#cf6a4a") {
  const W = 400, H = 110, m = { l: 4, r: 4, t: 6, b: 18 };
  const max = Math.max(1, ...items.map(val));
  const bw = (W - m.l - m.r) / items.length;
  const div = document.createElement("div");
  div.className = "adv-hist adv-cols-chart";
  const first = items[0]?.year, last = items[items.length - 1]?.year;
  div.innerHTML = `<svg viewBox="0 0 ${W} ${H}" width="100%" preserveAspectRatio="none" role="img" aria-label="Events per year">
    ${items.map((it, i) => { const h = (val(it) / max) * (H - m.t - m.b); return `<g class="bin"><rect class="hit" x="${(m.l + i * bw).toFixed(2)}" y="${m.t}" width="${bw.toFixed(2)}" height="${H - m.t - m.b}"/><rect class="bar" x="${(m.l + i * bw + 0.4).toFixed(2)}" y="${(H - m.b - h).toFixed(2)}" width="${Math.max(0.5, bw - 0.8).toFixed(2)}" height="${h.toFixed(2)}" fill="${color}"/><title>${esc(label(it))}</title></g>`; }).join("")}
    <line x1="${m.l}" x2="${W - m.r}" y1="${H - m.b + 0.5}" y2="${H - m.b + 0.5}" class="axis"/>
    <text x="${m.l}" y="${H - 5}" class="tick">${first ?? ""}</text><text x="${W - m.r}" y="${H - 5}" text-anchor="end" class="tick">${last ?? ""}</text>
    <text x="${m.l + 2}" y="${m.t + 9}" class="tick">${int(max)} max</text>
  </svg>`;
  return div;
}

