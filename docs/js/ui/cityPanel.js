import { css } from "../color.js";
import { esc } from "../format.js";
import { isCapital } from "../world.js";
import { yieldGrid, amenities, industries, gdpRow, popLine, growthSpan, showPanel, hidePanel, countryRef, KIND, COUNTRY_NAME } from "./infoPanel.js";

/**
 * ctx: {w, nation, onClose, onPedia, onState(stateIndex)}
 */
export function openCityPanel(city, ctx) {
  const { w, nation } = ctx;
  const cc = city.country || "SE";
  const n = countryRef(nation, cc);
  const owner = city.cell != null ? w.raw.owner[city.cell] : -1;
  const col = css(w.stateColor[owner] || [190, 190, 190]);

  // The city's states as links to their state panels.
  const states = (city.states || [])
    .map((abbr) => ({ abbr, i: w.raw.states.findIndex((s) => s.abbr === abbr) }))
    .map(({ abbr, i }) => (i >= 0 && ctx.onState
      ? `<button class="chip" data-state="${i}" title="Open ${esc(w.raw.states[i].name)}">${esc(abbr)}</button>`
      : `<span class="chip">${esc(abbr)}</span>`))
    .join("");

  const growth = growthSpan(city, n);

  showPanel({
    kind: "city",
    kindLabel: `${KIND[cc]?.city || "Municipality"} · ${COUNTRY_NAME[cc] || cc}`,
    stripe: col,
    title: city.name,
    titleHtml: `${isCapital(city) ? `<span class="cap" title="National capital">★</span> ` : ""}${esc(city.name)}`,
    sub: `${esc(city.full || "")}${states ? `<div class="chips">${states}</div>` : ""}`,
    headExtra: popLine(city, growth),
    sections: [
      { title: "Yields", html: `<div class="yield-grid">${yieldGrid(nation, city.yields)}</div>` },
      { title: cc === "SE" ? "Income &amp; Housing" : "Income", html: amenities(city, n, cc) + gdpRow(city) },
      { title: "Districts · where people work", html: industries(city, nation) },
    ],
    foot: `${CITY_SOURCES[cc] || ""} Money in euros at 2024 average rates.${city.gdp_estimated ? " GDP here is the region's GDP shared out by jobs at the workplace (estimate)." : ""}
      Green ×N = this industry's share of jobs is N× the Nordic share.`,
    onClose: ctx.onClose,
    onPedia: ctx.onPedia,
    wire(panel) {
      panel.querySelectorAll("[data-state]").forEach((b) => (b.onclick = () => ctx.onState(+b.dataset.state)));
    },
  });
}

export const closeCityPanel = hidePanel;

const CITY_SOURCES = {
  SE: "Source: SCB (employment TAB3204, income per consumption unit TAB1121, unemployment TAB5655, house prices TAB1169, rents TAB4590); GDP: SCB TAB3143, 2024.",
  NO: "Source: SSB (population 07459, jobs 07984, income 06944/09557, Gini 09114, low income 06947, unemployment 13563); GDP: SSB 09391 mainland value added by fylke, 2023.",
  FI: "Source: Statistics Finland (population 11ra, jobs 115i, income and Gini 14ww, unemployment 115b); GDP: Eurostat NUTS 3, 2024.",
  DK: "Source: Statistics Denmark (population FOLK1A, jobs RAS301, income IFOR22, Gini IFOR41, poverty IFOR12P, unemployment AUP01); GDP: Eurostat NUTS 3, 2024.",
};
