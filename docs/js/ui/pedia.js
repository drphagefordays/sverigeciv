// The Almanac: what every number means and exactly where it comes from.
import { resolveTables } from "../terrain.js";
import { esc } from "../format.js";
import { parseHex, luminance } from "../color.js";
import { icon, glyph } from "./icon.js";

const COVER_ICON = { forest_deciduous: "l-forest", forest_evergreen: "l-forest", forest_mixed: "l-forest", cropland: "l-farmland", pasture: "l-farmland", urban: "l-developed" };
// Glyph colour that reads on a resource medallion (dark on light faces such as nuclear yellow or silver).
const inkOn = (hex) => {
  try { return /^#[0-9a-f]{6}$/i.test(hex || "") && luminance(parseHex(hex)) > 0.4 ? "#1c1710" : "#f8f0d8"; } catch { return "#f8f0d8"; }
};
const CATEGORY = { energy: "Energy", mineral: "Minerals", agri: "Agriculture" };

export function initPedia(data) {
  const modal = document.getElementById("pedia");
  const card = modal.querySelector(".modal-card");
  const nav = document.getElementById("pedia-nav");
  const body = document.getElementById("pedia-body");
  const srcName = (id) => data.sources?.find((s) => s.id === id)?.title || id || "";
  let restoreFocus = null;

  const h2 = (ic, fb, text) => `<h2>${icon(ic, fb, { size: 24 })}<span>${esc(text)}</span></h2>`;

  const pages = {
    "About this map": () => `
      ${h2("pedia", "📖", "About this map")}
      <p>This is the real Norden (Sweden, Norway, Finland and Denmark), drawn like a strategy game. Nothing is invented: every tile,
      city and number comes from public data, listed under <i>Sources</i>. Where a measure exists for Sweden but not for the others,
      the panel or lens says so.</p>
      <h4>How it's built</h4>
      <p>The four countries are projected in SWEREF 99 TM (Sweden's national grid, EPSG:3006, which keeps Norden's shapes close
      to true) and cut into ${data.world.grid.cols}×${data.world.grid.rows} pointy-top hexes, each ${data.world.grid.radius * 2} km corner to corner.
      Each hex belongs to the region and municipality under its centre. Terrain comes from Copernicus 30 m elevation samples inside each hex
      and ESA WorldCover land cover. Svalbard, Jan Mayen, the Faroe Islands and Greenland are not drawn.</p>
      <p><b>Cities</b> are the ${(data.cities?.length || 1053).toLocaleString("en")} municipalities (290 kommuner in Sweden, 357 kommuner in Norway, 308 kunnat in Finland
      and 98 kommuner in Denmark), each drawn at its largest built-up area. A municipality's numbers cover the whole municipality, countryside
      included: none of the four countries has an official layer between municipality and region like American metro areas, so the municipality is the city.</p>
      <h4>Nordic words on the map</h4>
      <p><b>Län</b> (Sweden, 21), <b>fylke</b> (Norway, 15), <b>maakunta / landskap</b> (Finland, 19) and <b>region</b> (Denmark, 5): the regions.
      <b>Kommun / kommune / kunta</b>: the municipalities, which run schools, elder care and planning and, in Sweden, Finland and Denmark, set
      their own income tax. <b>Tätort / tettsted / taajama / byområde</b>: a built-up area of 200+ people. <b>Folkekirke, Svenska kyrkan,
      Den norske kirke, evankelis-luterilainen kirkko</b>: the Lutheran folk churches. <b>Riksdag, Storting, Eduskunta, Folketing</b>: the parliaments;
      the election lenses show each country's latest vote.</p>
      <p>This map adapts <a href="https://karpathy.ai/usaciv/" target="_blank" rel="noopener">usaciv</a> by Andrej Karpathy (MIT licence) to the Nordic countries:
      the code is the original's, the data and its processing are new. Money is in euros at Eurostat's 2024 average exchange rates
      (not adjusted for price levels, which run highest in Denmark and Norway).</p>
      <h4>Controls</h4>
      <p>Drag or arrow keys / WASD to pan · scroll, +/– or double-click to zoom · click a city or a region to open it ·
      / or ⌘K to search · L to cycle lenses · R to show or hide resources · ? for all shortcuts · Esc to close.</p>
      <p>The address bar always holds a link to what you're looking at (lens, selection and view); use <i>Share</i> to copy it
      or to download a picture.</p>`,
    Yields: () => `
      ${h2("y-production", "⚙️", "Yields")}
      <p>Civilization's yields mapped onto real measures. Job-based yields count <i>residents</i> employed in an industry, where workers live
      (SCB BAS, SSB 07984, StatFin 115i, DST RAS301). <b>Gold is GDP</b> in euros from regional accounts, counted where the work is done:
      SCB by kommun, Eurostat NUTS 3 for Finland and Denmark, SSB mainland value added for Norway (outside Sweden shared among municipalities by jobs).</p>
      <table>${data.nation.yields.map((y) => `<tr><td class="ic" style="color:${esc(y.color)}">${glyph(y, 26)}</td><td><b style="color:${esc(y.color)}">${esc(y.label)}${y.key === "gold" ? " (GDP)" : ""}</b><br>${esc(y.description)}</td></tr>`).join("")}</table>
      <h4>Housing &amp; work</h4>
      <p>Income is median disposable income per consumption unit (EU scale) from each statistics office. Unemployment follows each
      country's own definition, so compare places within a country: Sweden 16–65 (SCB), Norway registered (SSB), Finland register-based
      (Statistics Finland), Denmark gross unemployment (Statistics Denmark). House prices (småhus sold in 2025) and rents per m² are Sweden only.</p>`,
    Regions: () => `
      ${h2("terrain", "🗺️", "Regions")}
      <p>Click any land hex without a city to open its region: a Swedish län, Norwegian fylke, Finnish maakunta or Danish region.
      A region's numbers are its own totals from the same statistics offices (${esc(data.nation.vintage)}${data.nation.gdp_vintage ? `; GDP from ${esc(data.nation.gdp_vintage)}` : ""}),
      covering every municipality in it, so rural areas count too. Swedish län figures are SCB's own län tables; elsewhere population,
      jobs and GDP are summed over the region's municipalities, and unemployment and income are the offices' regional figures where they
      publish one (Norway: SSB; Finland: Statistics Finland; Denmark publishes unemployment by region but no regional income median).</p>
      <p><b>Ranks</b> compare the regions of all four countries; 1 is the largest.</p>
      <p>Gotland and Åland are each a region with one main town; Bornholm is a single municipality inside Region Hovedstaden.</p>
      ${data.states ? "" : `<p class="muted">This data build has no states.json, so region panels show names and cities only.</p>`}`,
    Terrain: () => {
      const t = data.w?.tables || resolveTables(data.world.tables);
      const hasCover = Array.isArray(data.world.cover);
      const row = (x) => `<tr><td class="nm">${x.color ? `<span class="swatch" style="background:${esc(x.color)}"></span>` : ""}${
        COVER_ICON[x.key] ? icon(COVER_ICON[x.key], "", { size: 15 }) + " " : ""}<b>${esc(x.name)}</b></td><td>${esc(x.rule || "")}</td></tr>`;
      return `
      ${h2("terrain", "🗺️", "Terrain")}
      <p>Each hex averages the Copernicus GLO-30 elevation samples inside it. Relief comes from the mean elevation and roughness
      (standard deviation) of those samples; shading comes from elevation differences with neighbouring hexes, lit from the
      north-west.</p>
      <h4>${icon("l-forest", "🌲", { size: 16 })} Land cover</h4>
      ${hasCover
        ? `<p>The base colour of each hex is its dominant land-cover group: the largest group among the land samples inside it.
           Small symbols show the mix: trees scale with the forest share, and fields, reeds, shrubs and grass tufts mark farmland,
           wetland, scrub and grassland.</p>
           <table>${t.cover.filter((x) => x.id > 0).map(row).join("")}</table>`
        : `<p class="muted">This data build has no land-cover layer yet; land is coloured by elevation.</p>`}
      <h4>Relief</h4>
      <table>${t.relief.map(row).join("")}</table>
      <h4>${icon("r-hydro", "💧", { size: 16 })} Water</h4>
      <table>${t.water.filter((x) => x.id > 0).map(row).join("")}</table>
      <h4>Beyond the borders</h4>
      <p class="muted">Land beyond the four countries (Russia, the Baltic coast, Germany) is drawn under a light fog:
      it is shown for context and not mapped in detail.</p>`;
    },
    Lenses: () => `
      ${h2("layers", "▤", "Lenses")}
      <p>Lenses recolour the map by one measure, built from municipal data (${esc(data.lenses.vintage)}). Each hex is sampled
      at 7 points. A municipality covering some of them is assumed to cover that share of the hex. Small dense municipalities that no
      sample hits (Sundbyberg, Frederiksberg) are added to the hex containing their centre. Values are averaged over the municipalities in a hex,
      weighted by population: SCB's 1 km grid in Sweden, Meta/CIESIN's High Resolution Settlement Layer scaled to official totals elsewhere.
      A lens with Sweden-only data leaves the other countries blank; its description says so.</p>
      <p>The legend shows how many hexes fall at each value. Hover or drag on it to show only that range on the map.</p>
      ${(data.lenses.groups || [{ id: null, name: "" }]).map((g) => {
        const ls = data.lenses.lenses.filter((l) => !g.id || l.group === g.id);
        if (!ls.length) return "";
        return `${g.name ? `<h3 class="grp">${icon(`g-${g.id}`, "", { size: 16 })} ${esc(g.name)}</h3>` : ""}${ls.map((l) => `
          <div class="lens-entry"><div class="le-ic">${glyph(l, 26)}</div><div>
          <h4>${esc(l.name)}</h4><p>${esc(l.description)}<br>
          <i class="le-ramp" style="background:linear-gradient(90deg, ${(l.ramp || []).map(esc).join(",")})"></i>
          <span class="muted">Scale: ${esc(l.scale)}, ${l.domain[0].toLocaleString()}–${l.domain[1].toLocaleString()} ${esc(l.unit)}${
            l.higher_is === "good" ? " · higher is better" : l.higher_is === "bad" ? " · higher is worse" : ""}${l.source ? " · " + esc(srcName(l.source)) : ""}</span></p></div></div>`).join("")}`;
      }).join("")}`,
    Resources: () => {
      const r = data.resources;
      if (!r?.types?.length) return `${h2("resources", "⛏️", "Resources")}<p class="muted">This data build has no resources layer.</p>`;
      const count = new Map();
      for (const it of r.items || []) count.set(it.type, (count.get(it.type) || 0) + 1);
      const cats = [...new Set(r.types.map((t) => t.category || "other"))];
      return `
      ${h2("resources", "⛏️", "Resources")}
      <p>Resources mark Norden's biggest power plants, wind farms and mines on the tiles where they are.
      Only meaningful sites are shown: each type's threshold is in its description. When zoomed out, a hex shows its
      highest-ranked resource; zoom in to see more. Press <b>R</b> to show or hide them.</p>
      ${cats.map((c) => `<h4>${esc(CATEGORY[c] || c)}</h4><table class="res-table">
        <tr><th></th><th>Type</th><th>What counts</th><th>Sites</th></tr>
        ${r.types.filter((t) => (t.category || "other") === c).map((t) => `<tr>
          <td class="ic"><span class="res-ic" style="background:${esc(t.color || "#24384f")};color:${inkOn(t.color)}">${glyph(t, 20)}</span></td>
          <td class="nm"><b>${esc(t.name)}</b>${t.unit ? `<br><span class="muted">value in ${esc(t.unit)}</span>` : ""}</td>
          <td>${esc(t.description || "")}<br><span class="muted">Source: ${esc(srcName(t.source))}</span></td>
          <td class="num">${count.get(t.id) || 0}</td></tr>`).join("")}</table>`).join("")}`;
    },
    Sources: () => `
      ${h2("pedia", "📖", "Sources")}
      ${data.sources.map((s) => `
        <h4>${esc(s.title)}</h4>
        <p>${esc(s.description)}<br>
        <span class="muted">${esc(s.publisher)} · ${esc(s.license)}${s.vintage ? " · " + esc(s.vintage) : ""} ·
        <a href="${esc(s.homepage)}" target="_blank" rel="noopener">homepage</a></span></p>
        <table>${(s.files || []).map((f) => `<tr><td><code>${esc(f.url)}</code></td><td class="muted" style="white-space:nowrap">${esc((f.retrieved || "").slice(0, 10))}<br>${((f.bytes || 0) / 1e6).toFixed(1)} MB</td></tr>`).join("")}</table>`).join("")}`,
  };

  const show = (name) => {
    if (!pages[name]) name = "About this map";
    body.innerHTML = pages[name]();
    body.scrollTop = 0;
    nav.querySelectorAll("button").forEach((b) => {
      const on = b.dataset.page === name;
      b.classList.toggle("active", on);
      b.setAttribute("aria-current", on ? "page" : "false");
    });
  };
  nav.innerHTML = `<div class="hd">Almanac</div>` + Object.keys(pages).map((p) => `<button data-page="${esc(p)}">${esc(p)}</button>`).join("");
  nav.onclick = (e) => {
    const b = e.target.closest("button[data-page]");
    if (b) show(b.dataset.page);
  };
  const close = () => {
    if (modal.hidden) return;
    modal.hidden = true;
    if (restoreFocus && document.contains(restoreFocus)) restoreFocus.focus();
    restoreFocus = null;
  };
  modal.onclick = (e) => {
    if (e.target === modal || e.target.closest("[data-close]")) close();
  };
  // Keep Tab inside the dialog.
  modal.addEventListener("keydown", (e) => {
    if (e.key !== "Tab") return;
    const f = [...card.querySelectorAll("button, a[href], [tabindex]:not([tabindex='-1'])")].filter((x) => x.offsetParent);
    if (!f.length) return;
    const first = f[0], last = f[f.length - 1];
    if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
    else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
  });

  return {
    open(page = "About this map") {
      if (modal.hidden) restoreFocus = document.activeElement;
      show(page);
      modal.hidden = false;
      (nav.querySelector("button.active") || card.querySelector("[data-close]"))?.focus();
    },
    close,
    get isOpen() {
      return !modal.hidden;
    },
  };
}
