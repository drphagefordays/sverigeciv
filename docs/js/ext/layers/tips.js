// Hover tooltips for the map-art layers (HTML strings; every data value is escaped). Each says where the number comes
// from and the caveat that matters for it (lorry freight is tonnes, not value; bases have no published headcount; the
// trade arc is a drawing aid; curated landmarks are an editorial pick).
import { esc, compact, int, pct } from "../../format.js";
import { FORT_KINDS, fortKind, WONDER_KINDS } from "../../render/art/sites.js";
import { MODE_STYLE } from "../../render/art/improvements.js";

const muted = (s) => `<span class="muted">${s}</span>`;
const num = (n, d = 1) => (n == null || !Number.isFinite(n) ? "–" : compact(n));
const sign = (x) => (x > 0 ? "+" : x < 0 ? "−" : "±");

function usd(n) {
  if (n == null || !Number.isFinite(n)) return "–";
  const a = Math.abs(n);
  if (a >= 1e12) return `€${(n / 1e12).toFixed(2)} trillion`;
  if (a >= 1e9) return `€${(n / 1e9).toFixed(a >= 1e10 ? 1 : 2)} billion`;
  if (a >= 1e6) return `€${(n / 1e6).toFixed(1)} million`;
  return `€${int(n)}`;
}

const CNAME = { SE: "Sweden", NO: "Norway", FI: "Finland", DK: "Denmark" };
const SEK_PER_EUR = 11.4325; // Eurostat 2024 average
const HUB_NAME = { L: "Major airport (5 M+ passengers)", M: "Large airport (1 M+)", S: "Regional airport (100,000+)", N: "Small airport" };

export const tips = {
  port(p, m) {
    const yr = p.year ?? "";
    const lines = [
      `<b>${esc(p.name)}</b> ${muted(`Port, ${esc(p.state || "")}`)}`,
      `#${esc(p.rank)} by tonnage · <b>${num(p.tons)}</b> tonnes of goods (${esc(yr)})`,
    ];
    if (p.unloaded != null || p.loaded != null) lines.push(`Unloaded ${num(p.unloaded)} · loaded ${num(p.loaded)}`);
    if (p.passengers != null) lines.push(`${num(p.passengers)} ferry and cruise passengers`);
    lines.push(muted(p.country ? `Eurostat port statistics (${esc(CNAME[p.country] || p.country)}): goods loaded + unloaded, passengers embarked + disembarked.` : "Trafikanalys, Sjötrafik: goods handled in Swedish ports. Placed at the main harbour."));
    return lines.join("<br>");
  },
  airport(a) {
    const lines = [`<b>${esc(a.name)}</b> ${muted(esc([a.id, a.state].filter(Boolean).join(", ")))}`];
    lines.push(esc(HUB_NAME[a.hub] || ""));
    if (a.enplanements != null) {
      let ch = "";
      if (a.enplanements_prev > 0) {
        const r = a.enplanements / a.enplanements_prev - 1;
        ch = ` (${sign(r)}${Math.abs(r * 100).toFixed(1)}% on ${a.year - 1})`;
      }
      lines.push(`<b>${num(a.enplanements)}</b> passengers in ${esc(a.year)}${ch}`);
      if (a.international != null && a.domestic != null) lines.push(`${num(a.international)} international · ${num(a.domestic)} domestic`);
    }
    lines.push(muted(a.country ? "Eurostat (avia_paoa): passengers carried, arriving plus departing." : "Trafikanalys/Transportstyrelsen: arriving plus departing passengers."));
    return lines.join("<br>");
  },
  fort(f, m) {
    const comp = m.data.military?.components?.find((c) => c.id === f.component);
    const name = comp?.name || FORT_KINDS[fortKind(f.component)]?.name || "Defence site";
    const tier = f.country ? "Base" : { major: "Unit (förband)", base: "School or centre", site: "Staff" }[f.tier] || "";
    const lines = [
      `<b>${esc(f.name)}</b>${f.short ? ` ${muted(esc(f.short))}` : ""}`,
      `${esc(name)} · ${esc(tier)}${f.garrison ? ` · ${esc(f.garrison)}` : ""}`,
    ];
    lines.push(muted(f.country ? `${esc(CNAME[f.country] || "")} armed forces base, from Wikidata. No headcount is published.` : "Försvarsmakten's peacetime organisation (SFS 2024:1333, bilaga 1). No per-garrison headcount is published."));
    return lines.join("<br>");
  },
  range(r, m) {
    return [
      `<b>${esc(r.name)}</b> ${muted(esc(r.state || ""))}`,
      `Military training area · ${int(r.area_km2)} km²${r.operator ? ` · ${esc(r.operator)}` : ""}`,
      muted("Outline from OpenStreetMap (volunteer-mapped), drawn on the hexes it covers."),
    ].join("<br>");
  },
  wonder(x, m) {
    const k = WONDER_KINDS[x.kind]?.name || "Wonder";
    const rule = m.data.wonders?.rules?.find((r) => r.id === x.rule);
    const mt = x.metrics || {};
    const lines = [`<b>${esc(x.name)}</b> ${muted(esc([x.state].filter(Boolean).join("")))}`];
    if (x.rule === "research_university") {
      lines.push(mt.students != null ? `${esc(k)} · #${esc(x.rank)} in ${esc(CNAME[x.country] || "")} by students` : `${esc(k)} · #${esc(x.rank)} by total costs`);
      if (mt.total_cost_sek != null) lines.push(`${usd(mt.total_cost_sek / SEK_PER_EUR)} total costs (${esc(mt.year)})`);
      if (mt.students != null) lines.push(`<b>${int(mt.students)}</b> students (${esc(mt.year)})${mt.note ? ` ${muted(esc(mt.note.replace("Students: ", "")))}` : ""}`);
      if (mt.students_fte != null) lines.push(`${int(mt.students_fte)} full-time-equivalent students`);
    } else if (x.rule === "world_heritage") {
      lines.push(`UNESCO World Heritage · inscribed ${esc(mt.inscribed)}`);
      if (mt.listed_as) lines.push(muted(esc(mt.listed_as)));
    } else {
      lines.push(`National park · #${esc(x.rank)}${x.country ? ` in ${esc(CNAME[x.country] || "")}` : ""} by area`);
      if (mt.area_km2 != null) lines.push(`<b>${int(mt.area_km2)} km²</b>${mt.land_km2 != null ? ` (${int(mt.land_km2)} km² land)` : ""}`);
      if (mt.established) lines.push(`Established ${esc(mt.established)}${mt.manager ? ` · managed by ${esc(mt.manager)}` : ""}`);
    }
    if (rule?.text) lines.push(muted(esc(rule.text)));
    return lines.join("<br>");
  },
  route(rt, m) {
    const r = rt.route;
    const t = m.data.trade || {};
    const a = rt.a?.short || rt.a?.name || r.a, b = rt.b?.short || rt.b?.name || r.b;
    const lines = [
      `<b>${esc(a)} ⇄ ${esc(b)}</b> ${muted(`freight route #${esc(r.rank)}`)}`,
      r.value_musd != null ? `<b>${usd(r.value_musd * 1e6)}</b> of freight a year` : `<b>${num(r.tons_k * 1e3)}</b> tonnes by lorry in ${esc(t.year ?? "")}`,
    ];
    if (r.tkm_m != null) lines.push(`${num(r.tkm_m * 1e6)} tonne-km`);
    lines.push(muted("Both directions summed (Trafikanalys, Lastbilstrafik). Drawn between each län's largest town along main roads: the road actually driven is not recorded."));
    return lines.join("<br>");
  },
};
