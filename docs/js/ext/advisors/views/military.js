// Military advisor ("General"), Swedish build: Försvarsmakten's peacetime units and schools (SFS 2024:1333 bilaga 1),
// training areas (OpenStreetMap), uniformed personnel by län and kommun (SCB occupational register, SSYK 2012 group 0)
// and garrison towns (military.json).
import { esc, fin, el as mk } from "../core/util.js";
import { int, pct, count3 } from "../core/fmt.js";
import { stackedBars, swatchLegend } from "../core/charts.js";
import { createTable } from "../core/table.js";
import { section, tiles, chips, segmented, mapPicker, sourcesHtml } from "../core/view.js";
import { rowsHighlight, extendData } from "../core/data.js";
import { countyLens, stateLens } from "../core/lenses.js";
import { frameBox, focusPoint } from "../core/frame.js";

const COMP_COLOR = { army: "#7d9a46", navy: "#3f6fc2", air_force: "#6fb3e0", joint: "#d6b04a", other: "#9a9aa8" };
const COMP_SHORT = { army: "Armén", navy: "Marinen", air_force: "Flygvapnet", joint: "Joint", other: "Other" };
const TIER_LABEL = { major: "Unit", base: "School", site: "Staff" };
const TIER_W = { major: 3, base: 1.6, site: 1 };
const STEEL_RAMP = ["#141b26", "#2a3a52", "#46627f", "#6f91ad", "#a9c3d6", "#eef4f8"];

export async function mount(ctx) {
  const { app, data, el, link } = ctx;
  await extendData(data, ["military"]);
  const mil = app.data.military;
  if (!mil) {
    el.innerHTML = `<p class="adv-empty pad">military.json is not built, so the General has nothing to report.</p>`;
    return {};
  }
  const { states: stLevel, metros, counties } = data.levels;
  const comps = (mil.components || []).map((c) => ({ ...c, color: COMP_COLOR[c.id] || "#9a9aa8", short: COMP_SHORT[c.id] || c.name }));
  const compById = new Map(comps.map((c) => [c.id, c]));
  const insts = (mil.installations || []).map((it, i) => ({ ...it, key: it.id || String(i) }));
  const instByKey = new Map(insts.map((it) => [it.key, it]));
  const nat = mil.national || {};
  const vint = mil.vintage || {};
  const stateIdx = (abbr) => stLevel.byKey.get(abbr)?.ref ?? null;
  const stateName = (abbr) => stLevel.byKey.get(abbr)?.name || abbr;
  const instCells = (it) => (it.cells && it.cells.length ? it.cells : it.cell != null ? [it.cell] : []);
  const cellInst = new Map();
  const cellRange = new Map();
  for (const r of mil.ranges || []) for (const c of r.cells || []) if (!cellRange.has(c)) cellRange.set(c, r);
  const komm = mil.kommuner || {};
  if (counties) for (const r of counties.rows) { const k = komm[r.key]; r.v.mil_share = k?.share ?? null; r.v.mil_personnel = k?.personnel ?? null; }

  const st = { comps: new Set(comps.map((c) => c.id)), tier: "all", state: null };

  // --- headline -------------------------------------------------------------------------------------------------
  const P = nat.personnel || {};
  el.insertAdjacentHTML("beforeend", tiles([
    { label: "In uniform (Sweden)", value: count3(P.active?.total), sub: `${count3(P.active?.officers + P.active?.specialist_officers)} officers · ${count3(P.active?.soldiers)} soldiers`, color: "#a9c3d6" },
    { label: "Units & schools", value: int(nat.units), sub: "Sweden's peacetime organisation" },
    { label: "Training areas (Sweden)", value: `${count3(nat.training_area_km2)} km²`, sub: `${int((mil.ranges || []).length)} areas of 30 km²+` },
  ]) + `<p class="adv-callout">Bases are mapped in all four countries: Norway, Finland and Denmark from Wikidata (active bases, air bases, naval bases and installations, ${int(insts.filter((it) => it.country && it.country !== "SE").length)} of them). Units, training areas and headcounts are Sweden only: the Norwegian, Finnish and Danish armed forces publish no comparable unit list or municipal headcount.</p><p class="adv-callout">Försvarsmakten publishes no headcount per garrison, so units are drawn by kind, not size. People in uniform are counted from SCB's occupational register: employees whose job is coded military (officers, specialist officers and soldiers), at their workplace. Conscripts in basic training and the volunteer Home Guard are not employees and are not in these counts.</p>`);

  // --- map colour -----------------------------------------------------------------------------------------------
  const mapRow = mk("div", "adv-sec adv-mapsec");
  el.appendChild(mapRow);
  const shareLens = () => countyLens(data, "mil_share", {
    name: "Military jobs", emoji: "🎖️", ramp: STEEL_RAMP, format: "pct", unit: "of jobs in the kommun", source: "scb_yrke",
    description: `Officers, specialist officers and soldiers as a share of all employees working in the kommun (${vint.personnel || "SCB"}).`,
  });
  const perKLens = () => stateLens(data, "mil-per-1000", (abbr) => { const s = mil.states?.[abbr]; const row = stLevel.byKey.get(abbr); return s && row?.v?.population ? (s.personnel.total / row.v.population) * 1000 : null; }, {
    name: "Military per 1,000 residents", emoji: "🪖", format: "float", unit: "per 1,000 residents", ramp: STEEL_RAMP, source: "scb_yrke",
    description: "Uniformed military employees working in the län per 1,000 residents.",
  });
  mapPicker(ctx, mapRow, {
    value: "terrain",
    options: [
      { value: "terrain", label: "Terrain", lens: () => null },
      ...(counties ? [{ value: "share", label: "Military jobs", lens: shareLens }] : []),
      { value: "perk", label: "Per 1,000 residents", lens: perKLens },
    ],
  });

  // --- installations --------------------------------------------------------------------------------------------
  const iBody = section(el, {
    title: "Units and schools", kicker: esc(vint.installations || ""),
    note: `Every unit (förband), school and staff in Försvarsmakten's peacetime organisation, at its garrison town. ${esc(mil.rules?.tier || "")}`,
  });
  const counts = new Map();
  for (const it of insts) counts.set(it.component, (counts.get(it.component) || 0) + 1);
  const compChips = chips(iBody, {
    label: "Branches",
    items: comps.filter((c) => counts.get(c.id)).map((c) => ({ key: c.id, label: c.short, color: c.color, count: counts.get(c.id) })),
    onChange: (on) => { st.comps = on; apply(); },
  });
  const tRow = mk("div", "adv-row");
  iBody.appendChild(tRow);
  segmented(tRow, {
    label: "Kind", value: st.tier,
    options: [{ value: "major", label: "Units" }, { value: "big", label: "Units & schools" }, { value: "all", label: "All, with staffs" }],
    onChange: (v) => { st.tier = v; apply(); },
  });
  const stateChip = mk("div", "adv-row adv-filterbar");
  iBody.appendChild(stateChip);
  stateChip.addEventListener("click", (e) => { if (e.target.closest("[data-clear-state]")) setState(null); });
  const instTable = createTable(iBody, {
    caption: "Försvarsmakten units", search: "Search units, towns, län", rank: false, maxHeight: 300,
    searchText: (r) => `${r.name} ${r.short} ${r.garrison} ${r.state}`,
    columns: [
      { key: "name", label: "Unit", align: "l", width: "minmax(0,2fr)", value: (r) => r.name, html: (r) => `<i class="dot" style="background:${esc(compById.get(r.component)?.color || "#999")}"></i>${esc(r.name)} <span class="sub">${esc(r.short || "")}</span>`, tip: (r) => `${r.name} (${r.short}) · ${compById.get(r.component)?.name || r.component}` },
      { key: "garrison", label: "Garrison", align: "l", width: "minmax(0,1fr)", value: (r) => r.garrison, text: (r) => r.garrison || "–" },
      { key: "tier", label: "Kind", align: "l", width: "52px", hideBelow: 400, value: (r) => ({ major: 0, base: 1, site: 2 })[r.tier], text: (r) => TIER_LABEL[r.tier] || r.tier },
      { key: "state", label: "Reg.", align: "l", width: "36px", value: (r) => r.state, text: (r) => r.state || "–" },
    ],
    rows: [], sort: { key: "tier", dir: "asc" },
    onHover: (r) => {
      link.hover(r ? { cells: new Set(instCells(r)), label: r.name } : null);
      bubbles.setHot(r ? r.key : null);
    },
    onClick: (r) => flyTo(r),
  });
  iBody.insertAdjacentHTML("beforeend", swatchLegend(comps.filter((c) => counts.get(c.id)).map((c) => ({ label: c.name, color: c.color }))));
  function flyTo(r) {
    if (r.cells && r.cells.length > 2) {
      const b = app.highlightBounds({ cells: new Set(r.cells) });
      if (b) return frameBox(app, b, { pad: 60, maxScale: 3 });
    }
    focusPoint(app, r.x, r.y, Math.min(app.cam.maxScale, Math.max(app.cam.scale, (app.cam.fitScale || 1) * 3)));
  }

  // --- by län ---------------------------------------------------------------------------------------------------
  const sBody = section(el, {
    title: "People in uniform by län",
    note: `Employees in military occupations by workplace län (${esc(vint.personnel || "SCB")}). Click a län to filter the units to it.`,
  });
  const sCtl = mk("div", "adv-row");
  sBody.appendChild(sCtl);
  let metric = "people";
  segmented(sCtl, { label: "Measure", value: metric, options: [{ value: "people", label: "People" }, { value: "perk", label: "Per 1,000 residents" }], onChange: (v) => { metric = v; drawStates(); } });
  const sHost = mk("div");
  sBody.appendChild(sHost);
  const sLegend = mk("div");
  sBody.appendChild(sLegend);
  let stacks = null;
  const KEYS = [{ key: "off", label: "Officers", color: "#a9c3d6" }, { key: "spec", label: "Specialist officers", color: "#6f91ad" }, { key: "sold", label: "Soldiers & sailors", color: "#7d9a46" }];
  function drawStates() {
    const rows = Object.entries(mil.states || {}).map(([abbr, s]) => {
      const a = s.personnel?.active || {}, pop = stLevel.byKey.get(abbr)?.v?.population;
      const f = metric === "perk" && pop ? 1000 / pop : 1;
      return { key: abbr, label: stateName(abbr), parts: { off: (a.officers || 0) * f, spec: (a.specialist_officers || 0) * f, sold: (a.soldiers || 0) * f }, total: (a.total || 0) * f };
    }).map((r) => ({ ...r, text: metric === "perk" ? r.total.toFixed(1) : count3(r.total) })).sort((a, b) => b.total - a.total);
    sHost.innerHTML = "";
    stacks = stackedBars(sHost, {
      rows, keys: KEYS, fmt: (v) => (metric === "perk" ? v.toFixed(1) : count3(v)), ariaLabel: "Military personnel by län",
      onHover: (x) => {
        if (!x) return link.hover(null);
        const i = stateIdx(x.row.key);
        link.hover(i != null ? { states: new Set([i]), dimOthers: true, label: x.row.label } : null);
      },
      onClick: (x) => setState(st.state === x.row.key ? null : x.row.key, true),
    });
    if (st.state) stacks.setSelected(st.state);
    sLegend.innerHTML = swatchLegend(KEYS);
  }

  // --- garrisons ------------------------------------------------------------------------------------------------
  const gBody = section(el, { title: "Garrison towns", note: `${esc(mil.rule || "")}` });
  const garrisons = Object.entries(mil.cities || {}).map(([id, c]) => ({ ...c, key: id, row: metros.byKey.get(id) })).filter((g) => g.row);
  const gTable = createTable(gBody, {
    caption: "Garrison towns", rank: true, maxHeight: 250, search: "Search kommuner",
    searchText: (g) => g.row.name,
    columns: [
      { key: "name", label: "Kommun", align: "l", width: "minmax(0,1.6fr)", value: (g) => g.row.name, html: (g) => `${esc(g.row.name)} <span class="sub">${esc(g.row.sub)}</span>`, tip: (g) => `${g.row.name}: ${(g.installations || []).map((id) => instByKey.get(id)?.name || id).join(", ")}` },
      { key: "tier", label: "Tier", align: "l", width: "minmax(0,.9fr)", value: (g) => (g.tier === "fortress" ? 0 : 1), text: (g) => `${g.tier === "fortress" ? "Fortress" : "Garrison"}${g.naval ? " ⚓" : ""}` },
      { key: "af", label: "In uniform", value: (g) => g.armed_forces, text: (g) => count3(g.armed_forces), title: "Military employees with a workplace in the kommun" },
      { key: "share", label: "Share", value: (g) => g.share, text: (g) => pct(g.share), title: "Share of the kommun's jobs", bar: { max: Math.max(...garrisons.map((g) => g.share || 0), 0.01), color: "rgba(135,150,171,.35)" } },
    ],
    rows: garrisons, sort: { key: "share", dir: "desc" },
    onHover: (g) => link.hover(g ? rowsHighlight(metros, [g.row]) : null),
    onClick: (g) => metros.focus(g.row),
  });
  gBody.insertAdjacentHTML("beforeend", `<p class="adv-note">⚓ naval: the kommun's navy units (flotillas, amphibious regiments, the naval base) outweigh its army and air-force units.</p>`);

  // --- ranges ---------------------------------------------------------------------------------------------------
  const rBody = section(el, { title: "Training and firing areas", note: esc(mil.rules?.ranges || "") });
  const ranges = (mil.ranges || []).map((r) => ({ ...r, key: r.id }));
  const rTable = createTable(rBody, {
    caption: "Largest training areas", rank: true, maxHeight: 240,
    columns: [
      { key: "name", label: "Area", align: "l", width: "minmax(0,2fr)", value: (r) => r.name, html: (r) => `<i class="dot" style="background:${esc(compById.get(r.component)?.color || "#999")}"></i>${esc(r.name)}`, tip: (r) => `${r.name}${r.operator ? ` · ${r.operator}` : ""}` },
      { key: "state", label: "Län", align: "l", width: "40px", value: (r) => r.state, text: (r) => r.state || "–" },
      { key: "area", label: "Area", width: "minmax(0,.9fr)", value: (r) => r.area_km2, text: (r) => `${count3(r.area_km2)} km²`, bar: { max: Math.max(...ranges.map((r) => r.area_km2 || 0), 1), color: "rgba(194,74,62,.3)" } },
    ],
    rows: ranges, sort: { key: "area", dir: "desc" },
    onHover: (r) => link.hover(r ? { cells: new Set(r.cells || []), dimOthers: true, color: "#f09a7f", label: r.name } : null),
    onClick: (r) => { const b = app.highlightBounds({ cells: new Set(r.cells || []) }); if (b) frameBox(app, b, { pad: 60, maxScale: 2.6 }); },
  });

  // --- kommuner -------------------------------------------------------------------------------------------------
  let vTable = null;
  if (counties) {
    const vBody = section(el, { title: "Where the soldiers work", note: `Every kommun with military employees, by share of all jobs in the kommun (${esc(vint.personnel || "SCB")}).` });
    const vRows = counties.rows.filter((r) => (r.v.mil_personnel || 0) > 0);
    vTable = createTable(vBody, {
      caption: "Military employment by kommun", rank: true, maxHeight: 260, search: "Search kommuner", rows: vRows,
      columns: [
        { key: "name", label: "Kommun", align: "l", width: "minmax(0,1.7fr)", value: (r) => r.name, html: (r) => `${esc(r.name)} <span class="sub">${esc(r.sub)}</span>` },
        { key: "mil_personnel", label: "In uniform", value: (r) => r.v.mil_personnel, text: (r) => int(r.v.mil_personnel) },
        { key: "mil_share", label: "Share", value: (r) => r.v.mil_share, text: (r) => pct(r.v.mil_share), bar: { max: Math.max(...vRows.map((r) => r.v.mil_share || 0), 0.01), color: "rgba(135,150,171,.35)" }, title: "Share of the kommun's jobs" },
      ],
      sort: { key: "mil_share", dir: "desc" },
      onHover: (r) => link.hover(r ? rowsHighlight(counties, [r]) : null),
      onClick: (r) => counties.focus(r),
    });
  }

  el.insertAdjacentHTML("beforeend", sourcesHtml(data, mil.sources || ["sfs_2024_1333", "osm_military", "scb_yrke"], [
    esc(mil.caveats || ""),
    "Unit kinds follow the ordinance (förband, school or centre, staff), never headcount: a staff can employ more people than a regiment.",
    "Training-area outlines are OpenStreetMap's, not Försvarsmakten's legal boundaries; firing danger zones at sea are left out.",
    "Sweden publishes the defence budget nationally, not by län, so there is no spending map.",
  ].filter(Boolean)));

  // --- map ------------------------------------------------------------------------------------------------------
  const bubbles = ctx.bubbles("bases", {
    rMax: 10, minR: 3, alpha: 0.65,
    tip: (b) => {
      const it = b.it, c = compById.get(it.component);
      return `<b>${esc(it.name)}</b> <span class="sub">${esc(it.short || "")}</span><br>${esc(c?.name || it.component)} · ${esc(TIER_LABEL[it.tier] || it.tier)} · ${esc(it.garrison || "")}`;
    },
    onHover: (b) => instTable.setHot(b ? b.key : null),
    onClick: (b) => { instTable.setHot(b.key); flyTo(b.it); },
  });

  function visible() {
    return insts.filter((it) => st.comps.has(it.component) && (st.tier === "all" || it.tier === "major" || (st.tier === "big" && it.tier === "base")) && (!st.state || it.state === st.state));
  }
  function setState(abbr, fly = false) {
    st.state = abbr;
    stacks?.setSelected(abbr);
    if (!abbr) stacks?.setSelected(null);
    apply();
    const i = abbr ? stateIdx(abbr) : null;
    if (i != null && fly) {
      const b = app.highlightBounds({ states: new Set([i]) });
      if (b) frameBox(app, b, { pad: 30, maxScale: 2.6 });
    }
  }
  function apply() {
    const vis = visible();
    instTable.setRows(vis);
    bubbles.set(vis.map((it) => ({ key: it.key, x: it.x, y: it.y, value: TIER_W[it.tier] || 1, color: compById.get(it.component)?.color || "#999", it })), { vMax: 3 });
    const i = st.state ? stateIdx(st.state) : null;
    link.base(i != null ? { states: new Set([i]), dimOthers: true } : null);
    stateChip.innerHTML = st.state
      ? `<span class="adv-fchip">Län: <b>${esc(stateName(st.state))}</b> · ${int(vis.length)} sites<button type="button" data-clear-state aria-label="Clear the län filter">✕</button></span>`
      : "";
  }
  drawStates();
  apply();

  return {
    onMapHover(h) {
      const owner = h.cell >= 0 ? app.w.raw.owner[h.cell] : -1;
      const abbr = owner >= 0 ? stLevel.rows[owner]?.key : null;
      stacks?.setHot(abbr || null);
      const r = h.cell >= 0 ? cellRange.get(h.cell) : null;
      rTable.setHot(r ? r.id : null, !!r);
      // A fort or range drawn by the map-art layer names its record; otherwise the boundary under the pointer.
      const inst = h.item?.kind === "fort" ? instByKey.get(h.item.data?.id) : h.cell >= 0 ? cellInst.get(h.cell) : null;
      if (inst) instTable.setHot(inst.key);
      if (h.item?.kind === "range") rTable.setHot(h.item.data?.id ?? null);
      const m = h.cell >= 0 ? metros.rowAtCell(h.cell) : null;
      gTable.setHot(m && mil.cities?.[m.key] ? m.key : null, false);
      const vr = h.cell >= 0 && counties ? counties.rowAtCell(h.cell) : null;
      vTable?.setHot(vr ? vr.key : null, false);
    },
    onMapClick(ev) {
      const fort = ev.item?.kind === "fort" ? instByKey.get(ev.item.data?.id) : null;
      if (fort) { instTable.setHot(fort.key); flyTo(fort); return true; }
      // A click on a state (not a city) filters the General's view to it; a second click clears it.
      if (ev.city || ev.state == null) return false;
      const abbr = stLevel.rows[ev.state]?.key;
      if (!abbr) return false;
      setState(st.state === abbr ? null : abbr);
      return true;
    },
    onEscape() {
      if (st.state) { setState(null); return true; }
      return false;
    },
  };
}


