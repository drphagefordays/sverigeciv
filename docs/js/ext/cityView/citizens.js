// City View "Citizens" rows: the metro's people as rows of small figures (citizens.json, ACS 1-year).
//
//   citizensHtml(m, data) → HTML      the rows (placeholders for the figure canvases)
//   mountCitizens(host, m, data)       paints the figures and wires the hover / focus read-out
//
// Each row: N figures (workforce 20, ages 10, commute 10 from the file; education and origins 10, rounded here with
// the same largest-remainder method), a caption ("each figure ≈ 72K workers"), a read-out line that a hovered or
// focused figure fills ("1 in 7 workers in San Jose is an engineer, coder or scientist (US: 1 in 14)"), and a thin
// U.S. bar for comparison. A row Census left out is said so, never drawn as zeros.
import { esc, int, pct } from "../../format.js";
import { compact } from "./fmt.js";
import { CATEGORY_COLOR, figureCanvas, loadPainter } from "./figures.js";

const ROWS = [
  { id: "workforce", title: "Workforce", sub: "by occupation", noun: ["worker", "workers"], n: null },
  { id: "age", title: "Generations", sub: "by age", noun: ["resident", "residents"], n: null },
  { id: "commute", title: "Commute", sub: "where employed residents work", noun: ["worker", "workers"], n: null },
  { id: "education", title: "Education", sub: "residents 25–64", noun: ["adult", "adults 25–64"], n: 10 },
  { id: "nativity", title: "Origins", sub: "where residents were born", noun: ["resident", "residents"], n: 10 },
];

// [singular verb phrase, plural verb phrase] per category, for "1 in 7 workers in X is …" / "7 in 10 … are …".
const PHRASE = {
  workforce: {
    executive: ["is a manager", "are managers"],
    engineer: ["is an engineer, IT worker or scientist", "are engineers, IT workers or scientists"],
    scholar: ["works in teaching, culture, law or social work", "work in teaching, culture, law or social work"],
    healer: ["works in health or elder care", "work in health or elder care"],
    service: ["works in sales, restaurants, cleaning or protective service", "work in sales, restaurants, cleaning or protective service"],
    clerk: ["works in an office or administration", "work in offices or administration"],
    farmer: ["farms, fishes or works in forestry", "farm, fish or work in forestry"],
    builder: ["builds, installs or repairs", "build, install or repair"],
    maker: ["works in a factory, transport or a warehouse", "work in factories, transport or warehouses"],
  },
  age: {
    child: ["is a child (under 18)", "are children (under 18)"],
    young: ["is a young adult (18–34)", "are young adults (18–34)"],
    midlife: ["is middle-aged (35–64)", "are middle-aged (35–64)"],
    elder: ["is 65 or older", "are 65 or older"],
  },
  commute: {
    local: ["works in the home kommun", "work in the home kommun"],
    out: ["commutes to another kommun", "commute to another kommun"],
  },
  education: {
    less_than_hs: ["has only compulsory school (grundskola)", "have only compulsory school (grundskola)"],
    high_school: ["finished gymnasium but no higher education", "finished gymnasium but no higher education"],
    some_college: ["has under 3 years of higher education", "have under 3 years of higher education"],
    bachelors: ["has 3 or more years of higher education", "have 3 or more years of higher education"],
  },
  nativity: {
    born_in_state: ["was born in Sweden", "were born in Sweden"],
    other_state: ["was born in another Nordic country", "were born in another Nordic country"],
    native_abroad: ["was born elsewhere in the EU", "were born elsewhere in the EU"],
    foreign_born: ["was born outside the EU and the Nordics", "were born outside the EU and the Nordics"],
  },
};

// Short legend labels (the file's labels are long).
const SHORT = {
  workforce: { executive: "Managers", engineer: "Engineers & IT", scholar: "Teachers & culture", healer: "Health & care", service: "Service & sales",
    clerk: "Office", farmer: "Farm & forest", builder: "Builders", maker: "Industry & transport" },
  age: { child: "Under 18", young: "18–34", midlife: "35–64", elder: "65+" },
  commute: { local: "Home kommun", out: "Out-commuters" },
  education: { less_than_hs: "Grundskola", high_school: "Gymnasium", some_college: "Higher <3 yrs", bachelors: "Higher 3+ yrs" },
  nativity: { born_in_state: "Sweden", other_state: "Nordic", native_abroad: "EU", foreign_born: "Rest of world" },
};

// Norway, Finland and Denmark: each town compares with its own country; categories follow that country's tables.
const CNAME = { SE: "Sweden", NO: "Norway", FI: "Finland", DK: "Denmark" };
const AGENCY = { SE: "SCB", NO: "SSB", FI: "Statistics Finland", DK: "Statistics Denmark" };
const EDU_X = {
  NO: { less_than_hs: ["Grunnskole", "has only compulsory school (grunnskole)", "have only compulsory school (grunnskole)"],
    high_school: ["Videregående", "finished upper secondary (videregående) but no higher education", "finished upper secondary (videregående) but no higher education"],
    some_college: ["Fagskole", "has tertiary vocational education (fagskole)", "have tertiary vocational education (fagskole)"],
    bachelors: ["University/college", "has a university or college education", "have a university or college education"] },
  FI: { less_than_hs: ["Basic only", "has basic education only (or level unknown)", "have basic education only (or level unknown)"],
    high_school: ["Upper secondary", "finished upper secondary or vocational school but no higher education", "finished upper secondary or vocational school but no higher education"],
    some_college: ["Short tertiary", "has short-cycle tertiary education (opistoaste)", "have short-cycle tertiary education (opistoaste)"],
    bachelors: ["Degree", "has a bachelor's, master's or doctoral degree", "have a bachelor's, master's or doctoral degree"] },
  DK: { less_than_hs: ["Grundskole", "has only compulsory school (grundskole)", "have only compulsory school (grundskole)"],
    high_school: ["Upper secondary", "finished gymnasium or vocational training but no higher education", "finished gymnasium or vocational training but no higher education"],
    some_college: ["Short cycle (KVU)", "has short-cycle higher education (KVU)", "have short-cycle higher education (KVU)"],
    bachelors: ["Medium/long", "has medium-cycle, bachelor, long-cycle or PhD education", "have medium-cycle, bachelor, long-cycle or PhD education"] },
};
let CUR = { cc: "SE", name: "Sweden", agency: "SCB" };
function setCountry(row0, data) {
  const cc = row0?.country || "SE";
  CUR = { cc, name: CNAME[cc] || cc, agency: AGENCY[cc] || "SCB",
    nat: cc === "SE" ? data?.national || {} : data?.national_x?.[cc] || {},
    vintage: cc === "SE" ? data?.vintage || "SCB" : data?.vintage_x?.[cc] || AGENCY[cc] };
  return CUR;
}
/** [short, singular phrase, plural phrase, long label] for a category in the current country. */
function cat(rid, k, groupLabel) {
  const cc = CUR.cc;
  if (cc !== "SE") {
    if (rid === "education" && EDU_X[cc]?.[k]) { const e = EDU_X[cc][k]; return [e[0], e[1], e[2], e[0]]; }
    if (rid === "nativity") {
      const n = CUR.name;
      if (cc === "NO" && k === "born_in_state") return ["Non-immigrants", "is not an immigrant", "are not immigrants", "Not an immigrant (incl. Norwegian-born children of immigrants)"];
      if (k === "born_in_state") return [n, `was born in ${n}`, `were born in ${n}`, `Born in ${n}`];
      if (cc === "DK" && k === "native_abroad") return ["Western", "is an immigrant from a Western country", "are immigrants from Western countries", "Immigrant, Western country"];
      if (cc === "DK" && k === "foreign_born") return ["Non-Western", "is an immigrant from a non-Western country", "are immigrants from non-Western countries", "Immigrant, non-Western country"];
      if (cc === "NO" && k === "foreign_born") return ["Immigrants", "is an immigrant", "are immigrants", "Immigrant (born abroad to foreign-born parents)"];
      if (k === "foreign_born") return ["Born abroad", "was born abroad", "were born abroad", "Born abroad"];
    }
  }
  const ph = PHRASE[rid]?.[k] || ["is in this group", "are in this group"];
  return [SHORT[rid]?.[k] || k, ph[0], ph[1], groupLabel || SHORT[rid]?.[k] || k];
}

/** Largest-remainder rounding of counts into n figures (the pipeline's method, for rows without figures). */
export function largestRemainder(counts, keys, n) {
  const tot = keys.reduce((a, k) => a + (counts[k] || 0), 0);
  if (!(tot > 0)) return null;
  const raw = keys.map((k) => ((counts[k] || 0) / tot) * n);
  const out = raw.map(Math.floor);
  let left = n - out.reduce((a, v) => a + v, 0);
  const order = raw.map((v, j) => [v - Math.floor(v), j]).sort((a, b) => b[0] - a[0] || a[1] - b[1]);
  for (let k = 0; k < left; k++) out[order[k][1]]++;
  return Object.fromEntries(keys.map((k, j) => [k, out[j]]));
}

/** "1 in 7", "3 in 10", "fewer than 1 in 1,000". */
export function oneIn(share) {
  if (share == null || !Number.isFinite(share)) return null;
  if (share <= 0) return { text: "none", plural: true };
  if (share < 0.001) return { text: "fewer than 1 in 1,000", plural: false };
  if (share >= 0.3) {
    const k = Math.round(share * 10);
    return k >= 10 ? { text: "nearly all", plural: true } : { text: `${k} in 10`, plural: k !== 1 };
  }
  const n = Math.round(1 / share);
  return { text: `1 in ${int(n)}`, plural: false };
}

function sentence(rowId, key, share, natShare, cityName, noun) {
  const a = oneIn(share);
  if (!a) return "";
  const c_ = cat(rowId, key); const ph = [c_[1], c_[2]];
  const us = oneIn(natShare);
  const lead = a.text.charAt(0).toUpperCase() + a.text.slice(1);
  return `${lead} ${noun[1]} in ${cityName} ${a.plural ? ph[1] : ph[0]}${us ? ` (${CUR.name}: ${us.text})` : ""}`;
}

function rowModel(rowDef, row, nat, groups, figuresN) {
  let keys = (groups[rowDef.id] || []).map((g) => g.key);
  if (CUR.cc !== "SE" && row.counts) keys = keys.filter((k) => k in row.counts);
  const n = figuresN[rowDef.id] ?? rowDef.n ?? 10;
  const figs = row.figures || largestRemainder(row.counts || {}, keys, n);
  const natFigs = nat?.figures || (nat ? largestRemainder(nat.counts || {}, keys, n) : null);
  return { keys, n, figs, natFigs };
}

// Specialists by row/key from the file (ratios from unrounded shares).
function specMap(city) {
  const m = new Map();
  for (const s of city?.specialists || []) m.set(`${s.row}|${s.key}`, s);
  return m;
}

/** The Citizens rows. data = citizens.json (or null / undefined while loading). */
export function citizensHtml(m, data) {
  const c = m.city;
  if (data === undefined) return `<p class="muted cv-note">Loading the citizen mix…</p>`;
  if (!data || !data.cities) return `<p class="muted cv-note">The citizen mix is not available.</p>`;
  const row0 = data.cities[c.id];
  setCountry(row0 || { country: c.country }, data);
  if (!row0) {
    return `<p class="muted cv-note">${esc(CUR.agency)} published none of the citizen tables for ${esc(c.name)} in the ${esc(CUR.vintage)} release, so there are no citizen figures here.</p>`;
  }
  const nat = CUR.nat;
  const groups = data.groups || {};
  const specs = specMap(row0);
  const label = Object.fromEntries(Object.entries(groups).map(([r, gs]) => [r, Object.fromEntries(gs.map((g) => [g.key, cat(r, g.key, g.label)[3]]))]));
  const SH = (r, k) => cat(r, k)[0];

  // Headline: median age, degrees, foreign-born, and the "great person" call-out (the strongest specialist).
  const med = row0.age?.median, usMed = nat.age?.median;
  const ba = row0.education?.bachelors_plus, usBa = nat.education?.bachelors_plus;
  const fb = row0.nativity?.foreign_born ?? row0.nativity?.shares?.foreign_born;
  const usFb = nat.nativity?.foreign_born ?? nat.nativity?.shares?.foreign_born;
  const chip = (v, us, fmt, lbl, tip) => (v == null ? "" : `<div class="cv-cz-chip" title="${esc(tip)}"><b>${fmt(v)}</b><span>${esc(lbl)}</span>${us != null ? `<small>${CUR.cc} ${fmt(us)}</small>` : ""}</div>`);
  const top = (row0.specialists || []).find((s) => s.ratio >= (data.rule?.specialist_high ?? 1.5));
  const topRow = ROWS.find((r) => r.id === top?.row);
  const great = top && topRow ? `<div class="cv-great" style="--fc:${esc(CATEGORY_COLOR[top.row]?.[top.key] || "#c9a45c")}">
      <span class="cv-great-fig" data-great="${esc(top.row)}|${esc(top.key)}" aria-hidden="true"></span>
      <div><small>Standout citizens</small><b>${esc(label[top.row]?.[top.key] || top.key)}</b>
      <span>${pct(top.share, 1)} of ${esc(topRow.noun[1])} here, ${pct(top.national, 1)} nationally: ${top.ratio.toFixed(1)}× the national share.</span></div></div>` : "";

  const rows = ROWS.map((rd) => {
    const row = row0[rd.id];
    const no16 = CUR.cc === "NO" && rd.id === "education";
    if (no16) rd = { ...rd, sub: "residents 16+", noun: ["resident", "residents 16+"] };
    const head = `<div class="cv-cz-h"><b>${esc(rd.title)}</b><span>${esc(rd.sub)}</span></div>`;
    if (!row) {
      return `<div class="cv-cz-row missing" data-row="${rd.id}">${head}
        <p class="muted cv-note">${CUR.cc === "SE" ? `SCB did not publish this table for ${esc(c.name)} in the ${esc(CUR.vintage)} release` : rd.id === "workforce" ? `Occupations by workplace are not in this build for ${esc(CUR.name)} (jobs by industry are under Workforce)` : `Commuting is not in this build for ${esc(CUR.name)}`}, so this row is left out.</p></div>`;
    }
    const { keys, n, figs, natFigs } = rowModel(rd, row, nat[rd.id], groups, data.figures || {});
    if (!figs) return `<div class="cv-cz-row missing" data-row="${rd.id}">${head}<p class="muted cv-note">No counts for this row.</p></div>`;
    const per = row.total / n;
    const cells = [];
    for (const k of keys) {
      for (let j = 0; j < (figs[k] || 0); j++) {
        const sp = specs.get(`${rd.id}|${k}`);
        const mark = sp ? (sp.ratio >= 1 ? "up" : "down") : "";
        // One tab stop per category (its first figure), not one per figure.
        cells.push(`<span class="cv-fig${mark ? ` ${mark}` : ""}" tabindex="${j ? -1 : 0}" role="img" data-k="${esc(k)}" aria-label="${esc(label[rd.id]?.[k] || k)}"></span>`);
      }
    }
    // Legend: every category, with its share, the U.S. share and a chevron for specialists. Categories that
    // round to no figure are still listed (greyed), so nothing silently disappears.
    const legend = keys.map((k) => {
      const sh = row.shares?.[k], us = nat[rd.id]?.shares?.[k];
      const sp = specs.get(`${rd.id}|${k}`);
      const chev = sp ? `<em class="${sp.ratio >= 1 ? "up" : "down"}" title="${sp.ratio.toFixed(1)}× the national share">${sp.ratio >= 1 ? "▲" : "▼"}</em>` : "";
      return `<span class="cv-cz-k${figs[k] ? "" : " zero"}" data-k="${esc(k)}" title="${esc(label[rd.id]?.[k] || k)}: ${sh != null ? pct(sh, 1) : "–"}${us != null ? ` (${CUR.cc} ${pct(us, 1)})` : ""}${figs[k] ? "" : ". Rounds to no figure."}"><i style="background:${esc(CATEGORY_COLOR[rd.id]?.[k] || "#888")}"></i>${esc(SH(rd.id, k))} <small>${sh != null ? pct(sh, 0) : "–"}</small>${chev}</span>`;
    }).join("");
    // U.S. comparison bar (shares), aligned with the figures' order.
    const usBar = nat[rd.id]?.shares ? `<div class="cv-cz-us" title="${esc(CUR.name)} mix, same order"><span>${CUR.cc}</span><div>${keys.map((k) => {
      const s = nat[rd.id].shares[k] || 0;
      return s > 0 ? `<i style="flex:${s};background:${esc(CATEGORY_COLOR[rd.id]?.[k] || "#888")}" title="${esc(SH(rd.id, k))}: ${pct(s, 1)} in ${esc(CUR.name)}"></i>` : "";
    }).join("")}</div></div>` : "";
    const cap = `Each figure ≈ ${compact(per)} ${rd.noun[1]} · ${compact(row.total)} in all${rd.n && !row.figures ? " · rounded here" : ""}`;
    const extra = rd.id === "age" && med != null ? ` · median age ${med.toFixed(1)}${usMed != null ? ` (${CUR.cc} ${usMed.toFixed(1)})` : ""}` : "";
    return `<div class="cv-cz-row" data-row="${rd.id}" style="--n:${n}">${head}
      <div class="cv-figs" role="group" aria-label="${esc(rd.title)}: ${keys.filter((k) => figs[k]).map((k) => `${figs[k]} of ${n} ${SH(rd.id, k)}`).join(", ")}">${cells.join("")}</div>
      ${usBar}
      <div class="cv-cz-out" aria-live="polite" data-default="${esc(cap + extra)}">${esc(cap + extra)}</div>
      <div class="cv-cz-legend">${legend}</div>
    </div>`;
  }).join("");

  const unreliable = row0.reliable === false
    ? `<p class="cv-warn">Small municipality: some cells are tiny, so read these figures as rough.</p>` : "";
  return `
    <div class="cv-cz-top">
      ${chip(med, usMed, (v) => v.toFixed(1), "median age", `Median age (${CUR.agency})`)}
      ${chip(ba, usBa, (v) => pct(v, 0), "have a degree", CUR.cc === "SE" ? "Residents 25–64 with at least 3 years of post-secondary education (SCB)" : `${data.rows_x?.[CUR.cc]?.education || ""}: ${EDU_X[CUR.cc].bachelors[0]}`)}
      ${chip(fb, usFb, (v) => pct(v, 0), "born abroad", CUR.cc === "SE" ? "Residents born outside Sweden (SCB)" : data.rows_x?.[CUR.cc]?.nativity || "Born abroad")}
    </div>
    ${great}
    ${unreliable}
    <div class="cv-cz${row0.reliable === false ? " unreliable" : ""}">${rows}</div>
    <p class="cv-note">${CUR.cc === "SE" ? `${esc(CUR.vintage)}: occupational register, population by age, commuting and education registers.` : `${esc(CUR.vintage)}: ${esc(Object.values(data.rows_x?.[CUR.cc] || {}).join("; "))}. Categories follow ${esc(CUR.name)}'s own education levels, so they line up only roughly with Sweden's.`} Figures are rounded (largest remainder) so each row adds up; hover or tap a figure for its share. ▲▼ = at least 1.5× or at most 0.67× the national share. Commute counts workers, not all residents.</p>`;
}

/** Paint the figure canvases and wire the read-outs. */
export function mountCitizens(host, m, data) {
  if (!host || !data?.cities?.[m.city.id]) return;
  const row0 = data.cities[m.city.id];
  const nat = setCountry(row0, data).nat;
  const dpr = Math.min(3, Math.max(1, Math.round((devicePixelRatio || 1) * 2) / 2));
  const paintAll = () => {
    host.querySelectorAll(".cv-cz-row[data-row]").forEach((rowEl) => {
      const rid = rowEl.dataset.row;
      rowEl.querySelectorAll(".cv-fig").forEach((el) => {
        const src = figureCanvas(rid, el.dataset.k, 36, dpr);
        const cv = document.createElement("canvas");
        cv.width = src.width;
        cv.height = src.height;
        cv.getContext("2d").drawImage(src, 0, 0);
        el.replaceChildren(cv);
      });
    });
    const g = host.querySelector("[data-great]");
    if (g) {
      const [rid, k] = g.dataset.great.split("|");
      const src = figureCanvas(rid, k, 36, dpr);
      const cv = document.createElement("canvas");
      cv.width = src.width;
      cv.height = src.height;
      cv.getContext("2d").drawImage(src, 0, 0);
      g.replaceChildren(cv);
    }
  };
  paintAll();
  // Once the citizen painter (render/art/people.js) loads, repaint the figures.
  loadPainter().then(() => { if (host.isConnected) paintAll(); });

  host.querySelectorAll(".cv-cz-row[data-row]").forEach((rowEl) => {
    const rid = rowEl.dataset.row;
    const rd = ROWS.find((r) => r.id === rid);
    const row = row0[rid];
    const out = rowEl.querySelector(".cv-cz-out");
    if (!row || !out) return;
    const show = (k) => {
      rowEl.querySelectorAll("[data-k]").forEach((el) => el.classList.toggle("lit", el.dataset.k === k));
      rowEl.classList.toggle("focus", !!k);
      if (!k) {
        out.textContent = out.dataset.default;
        out.classList.remove("on");
        return;
      }
      const sh = row.shares?.[k], us = nat[rid]?.shares?.[k];
      out.innerHTML = `${esc(sentence(rid, k, sh, us, m.city.name, rd.noun))}<small>${sh != null ? pct(sh, 1) : "–"} here${us != null ? ` · ${pct(us, 1)} in ${esc(CUR.name)}` : ""}${row.counts?.[k] != null ? ` · ≈${compact(row.counts[k])} people` : ""}</small>`;
      out.classList.add("on");
    };
    let pinned = null;
    rowEl.addEventListener("pointerover", (e) => {
      const el = e.target.closest("[data-k]");
      if (el && rowEl.contains(el)) show(el.dataset.k);
    });
    rowEl.addEventListener("pointerleave", () => show(pinned));
    rowEl.addEventListener("focusin", (e) => {
      const el = e.target.closest("[data-k]");
      if (el) show(el.dataset.k);
    });
    rowEl.addEventListener("focusout", () => show(pinned));
    // A tap pins the category (phones have no hover); another tap on it lets go.
    rowEl.addEventListener("click", (e) => {
      const el = e.target.closest("[data-k]");
      if (!el) return;
      pinned = pinned === el.dataset.k ? null : el.dataset.k;
      show(pinned);
    });
  });
}
