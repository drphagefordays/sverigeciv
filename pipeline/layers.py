"""Optional map-layer files for the Swedish map: resources, infrastructure, trade, wonders, military, disasters,
citizens, districts (+ world.json rivers and states.json energy). Run after data.py."""
import sys, json, math, pickle, re, os, numpy as np
from collections import Counter, defaultdict
sys.path.insert(0, '/tmp/se/build')
import shapely, pyproj, shapefile
from shapely.geometry import Polygon, MultiPolygon, Point, shape
from shapely.ops import unary_union

OUT = '/tmp/se/web/data'; RAW = '/tmp/se/raw/'
m = pickle.load(open('/tmp/se/cache/gridmeta.pkl', 'rb'))
w = pickle.load(open('/tmp/se/cache/world_cls.pkl', 'rb'))
dm = pickle.load(open('/tmp/se/cache/data_mid.pkl', 'rb'))
cols, rows, R, E0, N0 = m['cols'], m['rows'], m['R'], m['E0'], m['N0']
size = cols * rows; SQ3 = math.sqrt(3)
kcodes, lcodes = m['kcodes'], m['lcodes']
owner, county, water = w['owner'], w['county'], w['water']
KM, cities, NAMES, LAN_ABBR, LAN_SHORT, K, J = dm['KM'], dm['cities'], dm['NAMES'], dm['LAN_ABBR'], dm['LAN_SHORT'], dm['K'], dm['J']
city_by = {c['id']: c for c in cities}
ABBR_OF = {l: LAN_ABBR[l] for l in lcodes}
def W(name, obj):
    json.dump(obj, open(f'{OUT}/{name}.json', 'w'), ensure_ascii=False, separators=(',', ':'), allow_nan=False)
    print(f'{name}.json', os.path.getsize(f'{OUT}/{name}.json') // 1024, 'kB')
def center(i):
    c, r = i % cols, i // cols
    return SQ3 * R * (c + 0.5 * (r & 1)), 1.5 * R * r
def cell_at(x, y):
    q = (SQ3 / 3 * x - y / 3) / R; r = (2 / 3 * y) / R
    cx, cz = q, r; cy = -cx - cz
    rx, ry, rz = math.floor(cx + .5), math.floor(cy + .5), math.floor(cz + .5)
    dx, dy, dz = abs(rx - cx), abs(ry - cy), abs(rz - cz)
    if dx > dy and dx > dz: rx = -ry - rz
    elif dy <= dz: rz = -rx - ry
    row = rz; col = rx + (row - (row & 1)) // 2
    return row * cols + col if 0 <= col < cols and 0 <= row < rows else -1
def nbs(i):
    c, r = i % cols, i // cols
    offs = (((1,0),(0,1),(-1,1),(-1,0),(-1,-1),(0,-1)), ((1,0),(1,1),(0,1),(-1,0),(0,-1),(1,-1)))[r & 1]
    return [(r+dr)*cols + c+dc for dc, dr in offs if 0 <= c+dc < cols and 0 <= r+dr < rows]
TR = pyproj.Transformer.from_crs(4326, 3006, always_xy=True)
def to_map(E, N): return (E - E0) / 1000, (N0 - N) / 1000
def ll2map(lon, lat): return to_map(*TR.transform(lon, lat))
def place(x, y, rings=2):
    """Swedish land cell at the point, else the nearest one within `rings` hexes."""
    c = cell_at(x, y)
    if c >= 0 and owner[c] >= 0: return c
    seen = {c}; frontier = [c]; best = None
    for _ in range(rings):
        nxt = []
        for a in frontier:
            for b in nbs(a):
                if b in seen: continue
                seen.add(b); nxt.append(b)
        cand = [b for b in nxt if owner[b] >= 0]
        if cand:
            return min(cand, key=lambda b: (center(b)[0] - x) ** 2 + (center(b)[1] - y) ** 2)
        frontier = nxt
    return None
def kommun_of(cell):
    if cell is None or cell < 0: return None
    k = county[cell]
    return kcodes[k] if k is not None and k >= 0 else None
def lan_of(cell):
    k = kommun_of(cell)
    return ABBR_OF[k[:2]] if k else (LAN_ABBR[lcodes[owner[cell]]] if cell is not None and owner[cell] >= 0 else None)
def site(lon=None, lat=None, x=None, y=None, rings=2):
    if x is None: x, y = ll2map(lon, lat)
    c = place(x, y, rings)
    return {"x": round(x, 1), "y": round(y, 1), "cell": c, "county": kommun_of(c), "cbsa": kommun_of(c), "state": lan_of(c)}
def num(v):
    try: return float(v)
    except (TypeError, ValueError): return None
def pt(s):
    a = re.findall(r'[-\d.]+', s); return float(a[0]), float(a[1])
def poly_cells(geom_sweref):
    """Swedish land cells whose centre lies inside a SWEREF polygon; never empty (falls back to the centroid's cell)."""
    minx, miny, maxx, maxy = geom_sweref.bounds
    x0, y1 = to_map(minx, miny); x1, y0 = to_map(maxx, maxy)
    out = []
    r0, r1 = max(0, int(y0 / (1.5 * R)) - 1), min(rows - 1, int(y1 / (1.5 * R)) + 1)
    c0, c1 = max(0, int(x0 / (SQ3 * R)) - 1), min(cols - 1, int(x1 / (SQ3 * R)) + 1)
    pts, ids = [], []
    for r in range(r0, r1 + 1):
        for c in range(c0, c1 + 1):
            i = r * cols + c
            if owner[i] < 0: continue
            cx, cy = center(i); pts.append((E0 + cx * 1000, N0 - cy * 1000)); ids.append(i)
    if pts:
        inside = shapely.contains_xy(geom_sweref, np.array([p[0] for p in pts]), np.array([p[1] for p in pts]))
        out = [i for i, ok in zip(ids, inside) if ok]
    if not out:
        p = geom_sweref.representative_point(); c = place(*to_map(p.x, p.y), 5)
        if c is None: c = cell_at(*to_map(p.x, p.y))
        out = [c] if c is not None and c >= 0 else []
    return sorted(out)
def tatort_index():
    t = {}
    for line in open(RAW + 'tatorter.txt', encoding='utf-8').read().strip().split('\n'):
        kod, name, pop, area, E, N = line.split('|')
        if name not in t or int(pop) > t[name][0]: t[name] = (int(pop), float(E), float(N), kod[:4])
    return t
TAT = tatort_index()
WD = json.load(open(RAW + 'wikidata.json')); WD2 = json.load(open(RAW + 'wikidata2.json'))
SOURCES_USED = set()

# =====================================================================================================
# resources.json
# =====================================================================================================
TYPES = [
 dict(id='nuclear', name='Nuclear plant', category='energy', emoji='☢️', icon='r-nuclear', color='#e8d44d', unit='MW', source='wikidata_power',
      description="Sweden's three nuclear plants with reactors in service: Forsmark (3 reactors), Ringhals (units 3 and 4; 1 and 2 closed 2019–2020) and Oskarshamn (unit 3; 1 and 2 closed 2017). Value is the plant's net capacity as recorded on Wikidata from the operators' figures."),
 dict(id='hydro', name='Hydropower station', category='energy', emoji='💧', icon='r-hydro', color='#3fa7d6', unit='MW', source='wikidata_power',
      description="Hydropower stations of at least 200 MW installed capacity, from Wikidata (capacity as recorded there; a station listed twice is shown once with its larger figure). Sweden's big hydro is on the Lule, Skellefte, Ume, Ångerman, Indals, Ljusnan and Dal rivers."),
 dict(id='wind', name='Wind farms', category='energy', emoji='🌬️', icon='r-wind', color='#9fd8cb', unit='MW', source='vindbrukskollen',
      description="Wind turbines with status 'Uppförd' (built) in Länsstyrelsernas Vindbrukskollen, summed per hex (installed capacity, or the permitted capacity where installed is blank), shown where a hex totals at least 100 MW. Offshore turbines are placed on the nearest Swedish land hex within 3 hexes."),
 dict(id='chp', name='Combined heat & power', category='energy', emoji='🏭', icon='r-gas_plant', color='#f08a24', unit='GWh/yr',
      source='scb_el', description="Kommuner whose combined heat-and-power (kraftvärme, industrial back-pressure included) plants generated at least 500 GWh of electricity in 2024 (SCB TAB3451, production types 4.5 + 4.6). Plotted at the kommun's main town: SCB publishes generation per kommun, not per plant. Most Swedish CHP burns biomass and waste for district heating."),
 dict(id='solar', name='Solar power', category='energy', emoji='☀️', icon='r-solar', color='#ffc93c', unit='GWh/yr', source='scb_el',
      description="Kommuner whose solar power generated at least 30 GWh of electricity in 2024 (SCB TAB3451, production type 4.7, rooftop and parks together). Plotted at the kommun's main town."),
 dict(id='iron', name='Iron mine', category='mineral', emoji='⛓️', icon='r-iron', color='#8a4b2a', unit='t ore/yr', source='sgu_mines',
      description="Active iron-ore mines, value = ore sent to processing (anrikningsmalm) in 2025, tonnes (SGU Bergverksstatistik 2025, table 5). LKAB's Kiruna and Malmberget are among the world's largest underground mines."),
 dict(id='copper', name='Copper mine', category='mineral', emoji='🥉', icon='r-copper', color='#b87333', unit='t ore/yr', source='sgu_mines',
      description="Active copper(-zinc) mines, value = ore sent to processing in 2025, tonnes (SGU Bergverksstatistik 2025, table 11). Aitik near Gällivare is Europe's largest open-pit copper mine."),
 dict(id='gold', name='Gold mine', category='mineral', emoji='🥇', icon='r-gold', color='#d4af37', unit='t ore/yr', source='sgu_mines',
      description="Active gold mines, value = ore sent to processing in 2025, tonnes (SGU Bergverksstatistik 2025, table 11)."),
 dict(id='lead_zinc', name='Zinc-lead mine', category='mineral', emoji='🪨', icon='r-lead_zinc', color='#7d8a99', unit='t ore/yr', source='sgu_mines',
      description="Active zinc-lead(-silver) mines, value = ore sent to processing in 2025, tonnes (SGU Bergverksstatistik 2025, table 11). Sweden mines over a third of the EU's zinc and two-fifths of its lead."),
]
TYPE_RANK = {t['id']: i for i, t in enumerate(TYPES)}
items = []
def item(t, name, s, value, detail):
    if s['cell'] is None: print('  unplaced', t, name); return
    items.append({"type": t, "name": name, "x": s['x'], "y": s['y'], "cell": s['cell'], "value": value, "detail": detail,
                  "state": s['state'], "cbsa": s['cbsa']})
# nuclear + hydro from Wikidata
pw = defaultdict(lambda: None)
for p in WD['power']:
    if not p.get('cap') or not p.get('coord'): continue
    nm = p['pLabel']; cap = float(p['cap']) / 1e6
    key = (nm, p.get('typeLabel'))
    if pw[key] is None or cap > pw[key][0]: pw[key] = (cap, p)
NUC = {'Forsmarks kärnkraftverk': ('Forsmark', 'Vattenfall, 3 reactors'), 'Ringhals kärnkraftverk': ('Ringhals', 'Vattenfall, units 3–4'),
       'Oskarshamns kärnkraftverk': ('Oskarshamn', 'OKG (Uniper), unit 3')}
done = set()
for (nm, typ), v in sorted(pw.items(), key=lambda kv: -kv[1][0]):
    cap, p = v; lon, lat = pt(p['coord'])
    if typ == 'kärnkraftverk' and nm in NUC and nm not in done:
        # Oskarshamn: Wikidata carries the old 2,500 MW three-unit figure and a 1,400 MW figure; only O3 (1,400 MW) runs
        if nm.startswith('Oskarshamn'): cap = 1400.0
        done.add(nm); item('nuclear', NUC[nm][0], site(lon, lat), round(cap), NUC[nm][1])
    elif typ in ('vattenkraftverk', 'strömkraftverk') and cap >= 200 and nm not in done and not nm.startswith('Q'):
        done.add(nm); short = re.sub(r' (kraftverk|kraftstation|dämningsområde)$', '', nm)
        start = (p.get('start') or '')[:4]
        item('hydro', short, site(lon, lat), round(cap), f"{nm}" + (f", in service {start}" if start else ''))
# wind: Vindbrukskollen turbines per hex
wcell = defaultdict(lambda: {'mw': 0.0, 'n': 0, 'proj': Counter(), 'years': [], 'xs': [], 'ys': []})
for line in open(RAW + 'wind.txt', encoding='utf-8').read().strip().split('\n'):
    E, N, mw, yr, kom, proj = line.split('|')
    x, y = to_map(float(E), float(N)); c = place(x, y, 3)
    if c is None: continue
    d = wcell[c]; d['mw'] += float(mw or 0); d['n'] += 1; d['proj'][proj] += 1
    if yr: d['years'].append(int(yr))
    d['xs'].append(x); d['ys'].append(y)
wind_total = sum(d['mw'] for d in wcell.values()); wind_n = sum(d['n'] for d in wcell.values())
for c, d in wcell.items():
    if d['mw'] < 100: continue
    top = [p for p, _ in d['proj'].most_common(3)]
    name = top[0] + (f" and {len(d['proj']) - 1} more" if len(d['proj']) > 1 else '')
    yrs = f", built {min(d['years'])}–{max(d['years'])}" if d['years'] else ''
    s = {"x": round(sum(d['xs']) / d['n'], 1), "y": round(sum(d['ys']) / d['n'], 1), "cell": c, "state": lan_of(c), "cbsa": kommun_of(c)}
    item('wind', name, s, round(d['mw']), f"{d['n']} turbines{yrs}")
print('wind turbines placed', wind_n, 'MW', round(wind_total))
# chp + solar from SCB generation per kommun, at the kommun banner cell
for code in kcodes:
    el = KM[code].get('el') or {}
    c = city_by[code]
    s = {"x": c['x'], "y": c['y'], "cell": c['cell'], "state": LAN_ABBR[code[:2]], "cbsa": code}
    if (el.get('chp') or 0) >= 500_000:
        item('chp', NAMES[code], s, round(el['chp'] / 1000), f"CHP electricity in {NAMES[code]} kommun, 2024")
    if (el.get('solar') or 0) >= 30_000:
        item('solar', NAMES[code], s, round(el['solar'] / 1000), f"solar electricity in {NAMES[code]} kommun, 2024")
# mines (SGU 2025) with coordinates from Wikidata, else a named place
MINE_LL = {}
for x in WD2['mines']:
    MINE_LL.setdefault(x['sLabel'], pt(x['coord']))
MINE_PLACE = {'Malmberget': 'Malmberget', 'Kiirunavaara': 'Kirunagruvan', 'Leveäniemi': 'Svappavaara', 'Kaunisvaara': 'Kaunisvaaragruvan',
              'Zinkgruvan': 'Zinkgruvan', 'Garpenberg': 'Garpenbergs gruva', 'Fäbodtjärn': None, 'Kristineberg': None, 'Renström': 'Renström',
              'Kankberg': 'Kankbergsgruvan', 'Björkdal': 'Björkdalsgruvan', 'Aitik': 'Aitik koppargruva', 'Lovisagruvan': None}
MINE_FIX = {'Fäbodtjärn': (18.254722, 65.095278), 'Kristineberg': (18.583333, 65.066667)}   # Wikidata items for the Västerbotten sites
for line in open(RAW + 'sgu_mines_2025.txt', encoding='utf-8').read().strip().split('\n'):
    if line.startswith('#'): continue
    nm, comp, metals, rock, ore, typ = line.split('|')
    ll = MINE_FIX.get(nm) or (MINE_LL.get(MINE_PLACE[nm]) if MINE_PLACE.get(nm) else None)
    if ll: s = site(*ll); note = ''
    else:   # Lovisagruvan: no published coordinate found; placed at Lindesberg, its kommun's main town
        t = TAT['Lindesberg']; s = site(x=to_map(t[1], t[2])[0], y=to_map(t[1], t[2])[1]); note = ' (placed at Lindesberg)'
    item(typ, nm, s, int(ore), f"{comp}: {metals}{note}")
items.sort(key=lambda it: (TYPE_RANK[it['type']], -(it['value'] or 0)))
summ_nat = {t['id']: {"count": 0, "value": 0, "unit": t['unit']} for t in TYPES}
summ_st = defaultdict(dict)
for it in items:
    summ_nat[it['type']]['count'] += 1; summ_nat[it['type']]['value'] += it['value'] or 0
    st = summ_st[it['state']].setdefault(it['type'], {"count": 0, "value": 0, "unit": summ_nat[it['type']]['unit']})
    st['count'] += 1; st['value'] += it['value'] or 0
resources = {"types": TYPES, "items": items, "summary": {
    "note": "Totals of the mapped sites only: each type has a size threshold (see its description), so these are not a län's or the nation's full capacity or output.",
    "national": summ_nat, "states": dict(summ_st)}}
W('resources', resources)
# states.json energy (mapped MW sites) + SCB generation by type
states = json.load(open(f'{OUT}/states.json'))
EL_LAN = {}
for line in open(RAW + 'scb2.txt', encoding='utf-8').read().split('#el ')[1].split('\n#')[0].split('\n')[2:]:
    f = line.split('|')
    if len(f) == 3 and len(f[0]) == 2: EL_LAN.setdefault(f[0], {})[f[1]] = float(f[2]) if f[2] not in ('', 'None') else None
for s in states:
    mw = {t['id']: 0 for t in TYPES if t['unit'] == 'MW'}; n = {k: 0 for k in mw}
    for it in items:
        if it['state'] == s['abbr'] and it['type'] in mw: mw[it['type']] += it['value']; n[it['type']] += 1
    el = EL_LAN.get(s['fips'], {})
    gen = {k: (round(el[c] / 1000) if el.get(c) is not None else None) for k, c in
           [('hydro', '4.1'), ('wind', '4.2'), ('nuclear_condensing', '4.3+4.4'), ('chp', '4.5+4.6'), ('solar', '4.7'), ('total', 'Totalt')]}
    s['energy'] = {"unit": "MW", "total": sum(mw.values()), "by_type": mw, "sites": n,
                   "generation_gwh": gen, "generation_year": 2024,
                   "note": "MW counts only the mapped sites in resources.json (each type's threshold applies), not the län's total capacity. generation_gwh is SCB's electricity generation for the whole län in 2024 (TAB3451); SCB withholds a type where one plant would be identifiable, so blanks are not zeros."}
json.dump(states, open(f'{OUT}/states.json', 'w'), ensure_ascii=False, separators=(',', ':'))
_n = EL_LAN.get('00', {})
resources['summary']['generation_gwh'] = {k: (round(_n[c] / 1000) if _n.get(c) is not None else None) for k, c in
    [('hydro', '4.1'), ('wind', '4.2'), ('nuclear_condensing', '4.3+4.4'), ('chp', '4.5+4.6'), ('solar', '4.7'), ('total', 'Totalt')]}
resources['summary']['generation_year'] = 2024
W('resources', resources)

# =====================================================================================================
# infrastructure.json (Natural Earth roads/rail on hex links; Trafikanalys ports and airports)
# =====================================================================================================
def axial(i):
    c, r = i % cols, i // cols
    return c - (r - (r & 1)) // 2, r
def from_axial(q, r):
    c = q + (r - (r & 1)) // 2
    return r * cols + c if 0 <= c < cols and 0 <= r < rows else -1
def hex_dist(a, b):
    (q1, r1), (q2, r2) = axial(a), axial(b)
    return (abs(q1 - q2) + abs(r1 - r2) + abs(q1 + r1 - q2 - r2)) // 2
def hex_walk(a, b):
    n = hex_dist(a, b)
    if n <= 1: return [a, b] if a != b else [a]
    (q1, r1), (q2, r2) = axial(a), axial(b)
    out = []
    for k in range(n + 1):
        t = k / n; q = q1 + (q2 - q1) * t + 1e-6; r = r1 + (r2 - r1) * t + 1e-6; s = -q - r
        rq, rr, rs = round(q), round(r), round(s)
        dq, dr, ds = abs(rq - q), abs(rr - r), abs(rs - s)
        if dq > dr and dq > ds: rq = -rr - rs
        elif dr > ds: rr = -rq - rs
        c = from_axial(rq, rr)
        if c >= 0 and (not out or out[-1] != c): out.append(c)
    return out
def line_runs(coords):
    """Sample a lon/lat line every 4 km, map to cells; drop corner clips; fill gaps with a hex walk."""
    xy = [ll2map(lon, lat) for lon, lat in coords]
    pts = []
    for (x0, y0), (x1, y1) in zip(xy, xy[1:]):
        d = math.hypot(x1 - x0, y1 - y0); n = max(1, int(d / 4))
        for k in range(n): pts.append((x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n))
    pts.append(xy[-1])
    cells = []
    for x, y in pts:
        c = cell_at(x, y)
        if c < 0: continue
        if not cells or cells[-1] != c: cells.append(c)
    # drop cells visited by only one sample between two others that are neighbours (corner clips)
    cl = [c for k, c in enumerate(cells) if not (0 < k < len(cells) - 1 and cells[k - 1] in nbs(cells[k + 1]) and cells[k - 1] != cells[k + 1])]
    out = []
    for c in cl:
        if out and c not in nbs(out[-1]) and c != out[-1]: out.extend(hex_walk(out[-1], c)[1:])
        elif not out or out[-1] != c: out.append(c)
    return out
def ok_link(a, b): return (owner[a] >= 0 or owner[b] >= 0) and owner[a] != -2 and owner[b] != -2
def ne_lines(g):
    return [g['coordinates']] if g['type'] == 'LineString' else g['coordinates']
BBOX = (9.5, 54.8, 25.0, 69.5)
def inbox(l): return any(BBOX[0] <= x <= BBOX[2] and BBOX[1] <= y <= BBOX[3] for x, y in l)
roads = {}
for f in json.load(open(RAW + 'ne/ne_10m_roads.geojson', encoding='utf-8'))['features']:
    p = f['properties']; g = f['geometry']
    if not g or 'Ferry' in (p.get('type') or ''): continue
    ls = [l for l in ne_lines(g) if inbox(l)]
    if not ls: continue
    eroad = (p.get('prefix') == 'E')
    if not eroad and (p.get('scalerank') or 99) > 8: continue
    cls = 0 if eroad else 1
    lbl = (p.get('label') or '').strip() or None
    name = lbl if eroad else (f"Riksväg {lbl}" if lbl and lbl.isdigit() else lbl)
    for l in ls:
        run = line_runs(l)
        for a, b in zip(run, run[1:]):
            if a == b or b not in nbs(a) or not ok_link(a, b): continue
            key = (min(a, b), max(a, b))
            if key not in roads or cls < roads[key][0]: roads[key] = (cls, name)
rail = {}
for f in json.load(open(RAW + 'ne/ne_10m_railroads.geojson', encoding='utf-8'))['features']:
    p = f['properties']; g = f['geometry']
    if not g: continue
    ls = [l for l in ne_lines(g) if inbox(l)]
    if not ls: continue
    tier = 0 if (p.get('scalerank') or 99) <= 6 else 1
    for l in ls:
        run = line_runs(l)
        for a, b in zip(run, run[1:]):
            if a == b or b not in nbs(a) or not ok_link(a, b): continue
            key = (min(a, b), max(a, b))
            if key not in rail or tier < rail[key]: rail[key] = tier
print('road links', len(roads), 'rail links', len(rail))
TRA = json.load(open(RAW + 'trafa.json'))
PORT_LL = {'Göteborg': (11.86, 57.69), 'Trelleborg': (13.15, 55.37), 'Luleå': (22.23, 65.58), 'Helsingborg': (12.69, 56.04), 'Stockholm': (18.11, 59.35),
           'Karlshamn': (14.86, 56.16), 'Gävle': (17.25, 60.69), 'Oxelösund': (17.12, 58.66), 'Hallands hamnar': (12.84, 56.66), 'Norrköping': (16.23, 58.61),
           'Ystad': (13.83, 55.43), 'Umeå': (20.35, 63.69), 'Skellefteå': (21.24, 64.68), 'Piteå': (21.62, 65.25), 'Södertälje': (17.63, 59.19),
           'Husum': (19.16, 63.33), 'Sundsvall': (17.33, 62.39), 'Mönsterås': (16.48, 57.03), 'Uddevalla': (11.92, 58.35), 'Oskarshamn': (16.46, 57.26),
           'Kalmar': (16.37, 56.66), 'Storugns': (18.80, 57.83), 'Hargshamn': (18.46, 60.17), 'Lysekil': (11.43, 58.27)}
pt_rows = TRA['t0802|ar:2024|svenskhamn|godsvikt|godsrikt']['rows']
pdat = defaultdict(dict)
for yr, hamn, rikt, v in pt_rows:
    if hamn != 'Totalt' and num(v) is not None: pdat[hamn][rikt] = num(v) * 1000
for h, d in pdat.items():
    if 'Totalt' not in d and 'Lossat gods' in d and 'Lastat gods' in d: d['Totalt'] = d['Lossat gods'] + d['Lastat gods']
pax = {r[1]: num(r[2]) * 1000 for r in TRA['t0802|ar:2024|svenskhamn|pax']['rows'] if r[1] != 'Totalt' and num(r[2]) is not None}
ports = []
for h, d in sorted(pdat.items(), key=lambda kv: -kv[1].get('Totalt', 0)):
    s = site(*PORT_LL[h], rings=3)
    ports.append({"id": re.sub(r'\W+', '-', h.lower()), "name": h + (' (Halmstad and Varberg)' if h == 'Hallands hamnar' else ''), "type": "coastal",
                  "tons": round(d.get('Totalt', 0)), "domestic": None, "foreign": None, "imports": None, "exports": None,
                  "unloaded": round(d['Lossat gods']) if 'Lossat gods' in d else None, "loaded": round(d['Lastat gods']) if 'Lastat gods' in d else None,
                  "passengers": round(pax[h]) if h in pax else None, "year": 2024, **s})
for i, p in enumerate(ports): p['rank'] = i + 1
ICAO = {'Arvidsjaur': 'ESNX', 'Borlänge': 'ESSD', 'Gällivare': 'ESNG', 'Göteborg/Landvetter': 'ESGG', 'Göteborg/Säve': 'ESGP', 'Hagfors': 'ESOH',
        'Halmstad': 'ESMT', 'Hemavan Tärnaby': 'ESUT', 'Jönköping': 'ESGJ', 'Kalmar': 'ESMQ', 'Karlstad': 'ESOK', 'Kiruna': 'ESNQ',
        'Kramfors-Sollefteå': 'ESNK', 'Kristianstad': 'ESMK', 'Linköping/Saab': 'ESSL', 'Luleå/Kallax': 'ESPA', 'Lycksele': 'ESNL', 'Malmö': 'ESMS',
        'Mora/Siljan': 'ESKM', 'Norrköping/Kungsängen': 'ESSP', 'Oskarshamn': 'ESMO', 'Pajala': 'ESUP', 'Ronneby': 'ESDF', 'Skellefteå': 'ESNS',
        'Stockholm/Arlanda': 'ESSA', 'Stockholm/Bromma': 'ESSB', 'Stockholm/Skavsta': 'ESKN', 'Stockholm/Västerås': 'ESOW', 'Sundsvall-Timrå': 'ESNN',
        'Sveg': 'ESND', 'Sälen': 'ESKS', 'Torsby': 'ESST', 'Trollhättan-Vänersborg': 'ESGT', 'Umeå': 'ESNU', 'Vilhelmina': 'ESNV', 'Visby': 'ESSV',
        'Växjö/Kronoberg': 'ESMX', 'Ängelholm': 'ESTA', 'Åre Östersund': 'ESNZ', 'Örebro': 'ESOE', 'Örnsköldsvik': 'ESNO'}
AIR_LL = {}
for a in WD2['air']: AIR_LL.setdefault(a['icao'], (pt(a['coord']), a['sLabel']))
ap = defaultdict(dict)
for yr, fp, typ, v in TRA['t0501|ar:2025|flygplats|antalp|flygtrafik']['rows']: ap[fp][typ] = int(num(v) or 0)
prev = {r[1]: int(num(r[2])) for r in TRA['t0501|ar:2024|flygplats|antalp']['rows'] if num(r[2]) is not None}
landings = {r[1]: int(num(r[2])) for r in TRA['t0501|ar:2025|flygplats|antallfp']['rows'] if num(r[2]) is not None}
airports = []
for fp, d in ap.items():
    if fp == 'Totalt': continue
    tot = d.get('Totalt') or (d.get('Utrikes', 0) + d.get('Inrikes', 0))
    icao = ICAO.get(fp)
    if icao not in AIR_LL: print('  airport without coordinates', fp, icao); continue
    (lon, lat), label = AIR_LL[icao]
    hub = 'L' if tot >= 5e6 else 'M' if tot >= 1e6 else 'S' if tot >= 1e5 else 'N'
    airports.append({"id": icao, "name": label, "city": fp.replace("/", " "), "hub": hub, "enplanements": tot, "enplanements_prev": prev.get(fp),
                     "passengers": tot, "international": d.get('Utrikes'), "domestic": d.get('Inrikes'), "landings": landings.get(fp),
                     "cargo_lbs": None, "year": 2025, **site(lon, lat)})
airports.sort(key=lambda a: -a['enplanements'])
infra = {"version": 1,
         "vintage": {"roads": "Natural Earth v5.1.2 (1:10m)", "rail": "Natural Earth v5.1.2 (1:10m)", "ports": "Trafikanalys Sjötrafik 2024, goods handled",
                     "airports": "Trafikanalys/Transportstyrelsen Luftfart 2025, passengers"},
         "sources": ["natural_earth_roads", "trafa_sjo", "trafa_luft"],
         "rules": {"roads": "Natural Earth 1:10m roads rasterised onto hex links: Europavägar (E-roads, the trunk network) as the first class, other roads Natural Earth ranks at scale 8 or finer (main riksvägar) as the second. Ferries are left out. Natural Earth is map art, not the Trafikverket road database.",
                   "rail": "Natural Earth 1:10m railways on hex links: scale rank ≤ 6 as main lines, the rest as secondary lines. Natural Earth draws the main network only, about half of Trafikverket's 11,000 km.",
                   "ports": "Every port in Trafikanalys' 2024 table of goods handled (lossat + lastat gods, metric tonnes). 'Hallands hamnar' is Halmstad and Varberg combined; ports are placed at their main harbour.",
                   "airports": "Every airport in Trafikanalys' 2025 passenger table (arriving + departing passengers, the Swedish convention: about twice U.S. enplanements). Classes: major ≥ 5 million passengers, large ≥ 1 million, regional ≥ 100,000, small below."},
         "road_classes": [{"id": "eroad", "name": "Europaväg"}, {"id": "major", "name": "Riksväg / main road"}],
         "rail_tiers": [{"id": "main", "name": "Main line"}, {"id": "secondary", "name": "Secondary line"}],
         "hubs": {"L": "Major airport (≥5 M passengers)", "M": "Large airport (≥1 M)", "S": "Regional airport (≥100,000)", "N": "Small airport"},
         "roads": [[a, b, c, n] for (a, b), (c, n) in sorted(roads.items())],
         "rail": [[a, b, t] for (a, b), t in sorted(rail.items())],
         "ports": ports, "airports": airports}
W('infrastructure', infra)

# =====================================================================================================
# trade.json — truck freight between län (Trafikanalys Lastbilstrafik 2025, domestic, laden trips)
# =====================================================================================================
LAN_BY_NAME = {dm['LAN_NAME'][l]: l for l in lcodes}
LAN_BY_NAME['Stockholm län'] = '01'  # Trafikanalys spells it without the genitive s
flows = defaultdict(float); tkm = defaultdict(float)
for r in TRA['t10061|ar:2025|plan|alan|godsm|riktningh:10|kortyp:1']['rows']:
    a, b, v = LAN_BY_NAME.get(r[1]), LAN_BY_NAME.get(r[2]), r[-1]
    if a and b and num(v) is not None: flows[(a, b)] += num(v)
for r in TRA['t10061|ar:2025|plan|alan|trparbete|riktningh:10|kortyp:1']['rows']:
    a, b, v = LAN_BY_NAME.get(r[1]), LAN_BY_NAME.get(r[2]), r[-1]
    if a and b and num(v) is not None: tkm[(a, b)] += num(v)
commod = defaultdict(dict)
for r in TRA['t10061|ar:2025|plan|varugrupp|godsm|riktningh:10|kortyp:1']['rows']:
    pass
# zones = län; anchor = the biggest kommun's banner cell
zones = []; zone_anchor = {}
for l in lcodes:
    ks = sorted([c for c in cities if c['id'][:2] == l], key=lambda c: -c['population'])
    big = ks[0]; zone_anchor[l] = big['cell']
    within = flows.get((l, l), 0); out_ = sum(v for (a, b), v in flows.items() if a == l and b != l); in_ = sum(v for (a, b), v in flows.items() if b == l and a != l)
    partners = sorted(((b if a == l else a, v) for (a, b), v in flows.items() if (a == l) != (b == l)), key=lambda t: -t[1])
    pagg = defaultdict(float)
    for z, v in partners: pagg[z] += v
    zones.append({"id": l, "faf": [l], "name": dm['LAN_NAME'][l], "short": LAN_SHORT[l], "kind": "lan", "states": [LAN_ABBR[l]],
                  "cities": [c['id'] for c in ks], "counties": len(ks),
                  "anchor": {"cell": big['cell'], "x": big['x'], "y": big['y'], "city": big['id']},
                  "partners": [[z, round(v, 1), "truck"] for z, v in sorted(pagg.items(), key=lambda t: -t[1])[:5]],
                  "totals_musd": None,
                  "totals_tons_k": {"within": round(within, 1), "outbound": round(out_, 1), "inbound": round(in_, 1)}})
# road graph for drawing paths
adj = defaultdict(list)
COST = {0: 1.0, 1: 1.6}
for (a, b), (c, _) in roads.items(): adj[a].append((b, COST[c])); adj[b].append((a, COST[c]))
for (a, b), t in rail.items(): adj[a].append((b, 2.2)); adj[b].append((a, 2.2))
import heapq
def path(src, dst):
    dist = {src: 0}; prev_ = {}; pq = [(0, src)]
    while pq:
        d, u = heapq.heappop(pq)
        if u == dst: break
        if d > dist.get(u, 1e18): continue
        steps = list(adj.get(u, [])) + [(v, 3.5 if owner[v] >= 0 else 6.0) for v in nbs(u) if owner[v] != -2]
        for v, c in steps:
            nd = d + c
            if nd < dist.get(v, 1e18): dist[v] = nd; prev_[v] = u; heapq.heappush(pq, (nd, v))
    if dst not in dist: return [src, dst]
    out = [dst]
    while out[-1] != src: out.append(prev_[out[-1]])
    return out[::-1]
pairs = defaultdict(lambda: [0.0, 0.0])
for (a, b), v in flows.items():
    if a == b: continue
    k = tuple(sorted((a, b))); pairs[k][0] += v; pairs[k][1] += tkm.get((a, b), 0)
routes = []
for (a, b), (tons, tk) in sorted(pairs.items(), key=lambda kv: -kv[1][0]):
    ca, cb = zone_anchor[a], zone_anchor[b]
    (xa, ya), (xb, yb) = center(ca), center(cb)
    dkm = math.hypot(xa - xb, ya - yb)
    if dkm < 120: continue
    routes.append({"a": a, "b": b, "value_musd": None, "tons_k": round(tons, 1), "tkm_m": round(tk, 1), "tmiles_m": None,
                   "modes": {"truck": 1.0}, "top_mode": "truck", "top_commodity": None, "dist_km": round(dkm), "path": path(ca, cb)})
    if len(routes) == 30: break
for i, r in enumerate(routes): r['rank'] = i + 1
nat_tons = sum(flows.values())
trade = {"version": 1, "vintage": "Trafikanalys Lastbilstrafik 2025", "year": 2025, "sources": ["trafa_lastbil"],
         "rule": "The 30 largest truck-freight flows between län in 2025 (Swedish-registered lorries, laden domestic trips, loading län to unloading län, both directions summed, metric tonnes), counting only pairs whose main towns are at least 120 km apart. Trafikanalys publishes tonnes and tonne-km per län pair, not value; rail and sea freight are not broken down by län.",
         "path_note": "Trafikanalys records where goods were loaded and unloaded, not the road taken: the line follows the cheapest chain of mapped E-roads and main roads between the two län's largest towns and is a drawing aid only.",
         "units": {"tons_k": "thousand metric tonnes", "tkm_m": "million tonne-km"},
         "modes": [{"id": "truck", "name": "Truck"}], "commodities": {},
         "national_musd": None, "national_tons_k": {"domestic": round(nat_tons, 1)},
         "zones": zones, "routes": routes}
W('trade', trade)

# =====================================================================================================
# wonders.json — national parks, World Heritage sites, universities
# =====================================================================================================
NPR = shapefile.Reader(RAW + 'nv/NP/NP/NP_polygon', encoding='utf-8')
parks = []
for sr in NPR.iterShapeRecords():
    rec = sr.record.as_dict()
    if rec['BESLSTATUS'] != 'Gällande': continue
    g = shape(sr.shape.__geo_interface__).buffer(0)
    parks.append((rec, g))
parks.sort(key=lambda t: -t[0]['AREA_HA'])
wonders = []
for rank_, (rec, g) in enumerate(parks, 1):
    p = g.representative_point(); x, y = to_map(p.x, p.y)
    cells = poly_cells(g); c = place(x, y, 3)
    if c is None: c = cells[0]
    year = rec['URSBESLDAT'].year if rec['URSBESLDAT'] else None
    short_ = rec['NAMN'].replace('s nationalpark', '').replace(' nationalpark', '')
    wonders.append({"id": f"np-{rec['NVRID']}", "name": short_ + " nationalpark", "short": short_, "kind": "natural", "rule": "national_park", "rank": rank_,
                    "metrics": {"visits": None, "year": year, "area_km2": round(rec['AREA_HA'] / 100, 1), "land_km2": round(rec['LAND_HA'] / 100, 1),
                                "forest_km2": round(rec['SKOG_HA'] / 100, 1) if rec['SKOG_HA'] else None, "unit_type": "Nationalpark", "established": year,
                                "manager": rec['FORVALTARE'], "iucn": rec['IUCNKAT']},
                    "x": round(x, 1), "y": round(y, 1), "cell": c if c is not None else cells[0], "cells": cells if len(cells) > 1 else None,
                    "county": kommun_of(c), "cbsa": kommun_of(c), "state": lan_of(c), "curated": False})
# UNESCO World Heritage in Sweden (15). Coordinates from Wikidata; Struve Arc placed at its Swedish station Pajala-area point
WHS = [('Birka och Hovgården', 'Birka and Hovgården', 1993, 'landmark'), ('Drottningholms slottsområde', 'Royal Domain of Drottningholm', 1991, 'landmark'),
       ('Engelsbergs bruk', 'Engelsberg Ironworks', 1993, 'landmark'), ('Hällristningsområdet i Tanum', 'Rock Carvings in Tanum', 1994, 'landmark'),
       ('Skogskyrkogården', 'Skogskyrkogården', 1994, 'landmark'), ('Hansestaden Visby', 'Hanseatic Town of Visby', 1995, 'landmark'),
       ('Laponia', 'Laponian Area', 1996, 'natural'), ('Gammelstads kyrkstad', 'Church Town of Gammelstad, Luleå', 1996, 'landmark'),
       ('Örlogsstaden Karlskrona', 'Naval Port of Karlskrona', 1998, 'landmark'), ('Södra Ölands odlingslandskap', 'Agricultural Landscape of Southern Öland', 2000, 'natural'),
       ('Höga kusten/Kvarkens skärgård', 'High Coast / Kvarken Archipelago', 2000, 'natural'), ('Falun och Kopparbergslagen', 'Mining Area of the Great Copper Mountain in Falun', 2001, 'landmark'),
       ('Radiostationen i Grimeton', 'Grimeton Radio Station, Varberg', 2004, 'landmark'), ('Struves meridianbåge', 'Struve Geodetic Arc', 2005, 'landmark'),
       ('Hälsingegårdar', 'Decorated Farmhouses of Hälsingland', 2012, 'landmark')]
UN = {x['sLabel']: pt(x['coord']) for x in WD2['unesco'] if x.get('coord')}
VA = shapefile.Reader(RAW + 'nv/VA/VARLDSARV', encoding='utf-8')
VA_G = {sr.record['NAMN']: shape(sr.shape.__geo_interface__).buffer(0) for sr in VA.iterShapeRecords()}
for rank_, (sv, en, yr, kind) in enumerate(sorted(WHS, key=lambda t: t[1]), 1):
    if sv == 'Struves meridianbåge': lon, lat = 23.676, 67.183   # Swedish stations of the arc lie in the Torne valley (Pajala and Övertorneå)
    else: lon, lat = UN[sv]
    s = site(lon, lat, rings=3)
    cells = None
    for vn, g in VA_G.items():
        if vn.split()[0] in sv: cells = poly_cells(g)
    wonders.append({"id": "whs-" + re.sub(r'\W+', '-', en.lower()).strip('-'), "name": en, "short": sv.split('/')[0], "kind": kind, "rule": "world_heritage", "rank": rank_,
                    "metrics": {"inscribed": yr, "listed_as": sv}, **s, "cells": cells if cells and len(cells) > 1 else None, "curated": True})
UNI_LL = {x['sLabel']: pt(x['coord']) for x in WD2['uni']}
unis = []
for line in open(RAW + 'uka_2025.txt', encoding='utf-8').read().strip().split('\n'):
    if line.startswith('#'): continue
    nm, wl, hst1, hst2, cost, note = line.split('|')
    unis.append((nm, wl, int(hst1) + int(hst2), int(cost), note))
unis.sort(key=lambda t: -t[3])
UNI_SHORT = {'Lunds universitet': 'Lund', 'Uppsala universitet': 'Uppsala', 'Göteborgs universitet': 'Gothenburg', 'Stockholms universitet': 'Stockholm University', 'Kungliga Tekniska högskolan': 'KTH', 'Umeå universitet': 'Umeå', 'Linköpings universitet': 'Linköping', 'Chalmers tekniska högskola': 'Chalmers', 'Sveriges lantbruksuniversitet': 'SLU', 'Malmö universitet': 'Malmö', 'Karolinska Institutet': 'Karolinska'}
for rank_, (nm, wl, hst, cost, note) in enumerate(unis[:12], 1):
    lon, lat = UNI_LL[wl]
    met = {"rd_usd": None, "total_cost_sek": cost * 1e6, "students_fte": hst, "year": 2025}
    if note: met['note'] = note
    wonders.append({"id": "uni-" + re.sub(r'\W+', '-', wl.lower()).strip('-'), "name": wl, "short": UNI_SHORT.get(wl, wl),
                    "kind": "university", "rule": "research_university", "rank": rank_, "metrics": met, **site(lon, lat), "cells": None, "curated": False})
wonder_doc = {"version": 1,
    "vintage": {"parks": "Naturvårdsverket, Naturvårdsregistret (national parks), retrieved 2026-12-05", "heritage": "UNESCO World Heritage List (Swedish sites); Naturvårdsverket world-heritage outlines",
                "universities": "UKÄ, Lärosätenas årsredovisningar 2025 (total costs, full-time students)"},
    "sources": ["nv_np", "unesco_whs", "uka"],
    "rules": [{"id": "national_park", "kind": "natural", "kinds": ["natural"], "year": 2026, "text": f"All {len(parks)} Swedish national parks in force in Naturvårdsverket's register, ranked by area (land and water). Sweden publishes no consistent visitor counts for all parks, so area is the measure."},
              {"id": "world_heritage", "kind": "landmark", "kinds": ["landmark", "monument", "natural"], "curated": True, "text": "Sweden's 15 UNESCO World Heritage sites, in alphabetical order (UNESCO lists, it does not rank). Laponia overlaps four national parks."},
              {"id": "research_university", "kind": "university", "year": 2025, "text": "The 12 largest universities by total costs in 2025 (UKÄ, from the institutions' annual reports): most of a Swedish university's budget is research, so this is the closest public measure of research weight."}],
    "national": {"national_parks": len(parks), "national_park_km2": round(sum(r['AREA_HA'] for r, _ in parks) / 100), "world_heritage_sites": 15, "universities": len(unis)},
    "wonders": wonders}
W('wonders', wonder_doc)

# =====================================================================================================
# military.json — Försvarsmakten grundorganisation (SFS 2024:1333 bilaga 1), training areas (OSM), personnel (SSYK 0)
# =====================================================================================================
UNITS = [  # (name, short, component, kind, garrison place, tätort for coordinates)
 ('Högkvarteret', 'HKV', 'joint', 'staff', 'Stockholm', 'Stockholm'), ('Arméstaben', 'AST', 'army', 'staff', 'Enköping', 'Enköping'),
 ('Marinstaben', 'MS', 'navy', 'staff', 'Haninge/Muskö', 'Muskö'), ('Flygstaben', 'FS', 'air_force', 'staff', 'Uppsala', 'Uppsala'),
 ('Norra militärregionstaben', 'MR Norr', 'joint', 'staff', 'Boden', 'Boden'), ('Mellersta militärregionstaben', 'MR Mitt', 'joint', 'staff', 'Upplands-Bro/Kungsängen', 'Kungsängen'),
 ('Västra militärregionstaben', 'MR Väst', 'joint', 'staff', 'Skövde', 'Skövde'), ('Södra militärregionstaben', 'MR Syd', 'joint', 'staff', 'Lund/Revinge', 'Revinge'),
 ('Livgardet', 'LG', 'army', 'unit', 'Upplands-Bro/Kungsängen', 'Kungsängen'), ('Dalregementet', 'I 13', 'army', 'unit', 'Falun', 'Falun'),
 ('Norrbottens regemente', 'I 19', 'army', 'unit', 'Boden', 'Boden'), ('Västernorrlands regemente', 'I 21', 'army', 'unit', 'Sollefteå', 'Sollefteå'),
 ('Livregementets husarer', 'K 3', 'army', 'unit', 'Karlsborg', 'Karlsborg'), ('Norrlands dragonregemente', 'K 4', 'army', 'unit', 'Arvidsjaur', 'Arvidsjaur'),
 ('Skaraborgs regemente', 'P 4', 'army', 'unit', 'Skövde', 'Skövde'), ('Södra skånska regementet', 'P 7', 'army', 'unit', 'Lund/Revinge', 'Revinge'),
 ('Gotlands regemente', 'P 18', 'army', 'unit', 'Visby', 'Visby'), ('Bodens artilleriregemente', 'A 8', 'army', 'unit', 'Boden', 'Boden'),
 ('Bergslagens artilleriregemente', 'A 9', 'army', 'unit', 'Kristinehamn', 'Kristinehamn'), ('Luftvärnsregementet', 'Lv 6', 'army', 'unit', 'Halmstad', 'Halmstad'),
 ('Göta ingenjörregemente', 'Ing 2', 'army', 'unit', 'Eksjö', 'Eksjö'), ('Ledningsregementet', 'LedR', 'joint', 'unit', 'Enköping', 'Enköping'),
 ('Göta trängregemente', 'T 2', 'army', 'unit', 'Skövde', 'Skövde'), ('Första ubåtsflottiljen', '1. ubflj', 'navy', 'unit', 'Karlskrona', 'Karlskrona'),
 ('Tredje sjöstridsflottiljen', '3. sjöstrflj', 'navy', 'unit', 'Karlskrona', 'Karlskrona'), ('Fjärde sjöstridsflottiljen', '4. sjöstrflj', 'navy', 'unit', 'Haninge', 'Berga'),
 ('Stockholms amfibieregemente', 'Amf 1', 'navy', 'unit', 'Haninge/Berga', 'Berga'), ('Älvsborgs amfibieregemente', 'Amf 4', 'navy', 'unit', 'Göteborg', 'Göteborg'),
 ('Marinbasen', 'MarinB', 'navy', 'unit', 'Karlskrona', 'Karlskrona'), ('Skaraborgs flygflottilj', 'F 7', 'air_force', 'unit', 'Lidköping/Såtenäs', 'Såtenäs'),
 ('Upplands flygflottilj', 'F 16', 'air_force', 'unit', 'Uppsala', 'Uppsala'), ('Blekinge flygflottilj', 'F 17', 'air_force', 'unit', 'Ronneby/Kallinge', 'Kallinge'),
 ('Norrbottens flygflottilj', 'F 21', 'air_force', 'unit', 'Luleå', 'Luleå'), ('Försvarsmaktens helikopterflottilj', 'Hkpflj', 'air_force', 'unit', 'Linköping/Malmen', 'Malmslätt'),
 ('Försvarsmaktens logistik', 'FMLOG', 'joint', 'unit', 'Stockholms län', 'Stockholm'), ('Försvarsmaktens telekommunikations- och informationssystemförband', 'FMTIS', 'joint', 'unit', 'Örebro', 'Örebro'),
 ('Särskilda operationsgruppen', 'SOG', 'joint', 'unit', 'Karlsborg', 'Karlsborg'),
 ('Militärhögskolan Karlberg', 'MHS K', 'joint', 'school', 'Solna', 'Stockholm'), ('Militärhögskolan Halmstad', 'MHS H', 'joint', 'school', 'Halmstad', 'Halmstad'),
 ('Markstridsskolan', 'MSS', 'army', 'school', 'Skövde', 'Skövde'), ('Sjöstridsskolan', 'SSS', 'navy', 'school', 'Karlskrona', 'Karlskrona'),
 ('Luftstridsskolan', 'LSS', 'air_force', 'school', 'Uppsala', 'Uppsala'), ('Hemvärnets stridsskola', 'HvSS', 'army', 'school', 'Salem/Vällinge', 'Vällinge'),
 ('Försvarsmaktens tekniska skola', 'FMTS', 'joint', 'school', 'Halmstad', 'Halmstad'), ('Totalförsvarets ammunitions- och minröjningscentrum', 'SWEDEC', 'joint', 'school', 'Eksjö', 'Eksjö'),
 ('Totalförsvarets skyddscentrum', 'SkyddC', 'joint', 'school', 'Umeå', 'Umeå'), ('Försvarsmaktens underrättelse- och säkerhetscentrum', 'FMUndSäkC', 'joint', 'school', 'Uppsala', 'Uppsala'),
 ('Försvarsmaktens HR-centrum', 'FM HRC', 'joint', 'school', 'Stockholms län', 'Stockholm'), ('Försvarsmedicincentrum', 'FömedC', 'joint', 'school', 'Göteborg', 'Göteborg')]
FLAGSHIPS = ['Livgardet', 'Norrbottens regemente', 'Skaraborgs regemente', 'Gotlands regemente', 'Marinbasen', 'Skaraborgs flygflottilj', 'Norrbottens flygflottilj', 'Blekinge flygflottilj']
TIER = {'unit': 'major', 'school': 'base', 'staff': 'site'}
inst = []
for nm, short, comp, kind, garr, tname in UNITS:
    FIXLL = {'Kungsängen': (17.749, 59.478), 'Såtenäs': (12.708, 58.427), 'Vällinge': (17.690, 59.210)}   # garrison sites outside a same-named SCB tätort
    t = TAT.get(tname)
    if tname in FIXLL: x, y = ll2map(*FIXLL[tname])
    elif t: x, y = to_map(t[1], t[2])
    else: print('  no tätort for', tname); continue
    c = place(x, y, 3)
    inst.append({"id": re.sub(r'\W+', '-', (short).lower()).strip('-'), "name": nm, "short": short, "component": comp, "joint": comp == 'joint',
                 "kind": kind, "status": "act", "tier": TIER[kind], "curated": nm in FLAGSHIPS, "area_km2": None, "cells": None,
                 "garrison": garr, "x": round(x, 1), "y": round(y, 1), "cell": c, "county": kommun_of(c), "cbsa": kommun_of(c), "state": lan_of(c), "state_filed": lan_of(c)})
inst.sort(key=lambda d: ({'major': 0, 'base': 1, 'site': 2}[d['tier']], d['name']))
# training areas from OpenStreetMap
rng = []
for line in open(RAW + 'osm_ranges_geom.txt', encoding='utf-8').read().strip().split('\n'):
    oid, nm, mil, op, rings = line.split('|', 4)
    if nm in ('Terningmoen', 'Militärt övningsfält', 'Militärområdet i Skinnarvik', 'SAAB Bofors Test Center'): continue
    polys = []
    for r_ in rings.split('/'):
        pts_ = [tuple(map(float, p.split(','))) for p in r_.split(' ') if ',' in p]
        if len(pts_) >= 4:
            xy = [TR.transform(lon, lat) for lon, lat in pts_]
            pg = Polygon(xy).buffer(0)
            if pg.area > 0: polys.append(pg)
    if not polys: continue
    g = unary_union(polys); area = g.area / 1e6
    if area < 30: continue
    cells = poly_cells(g)
    hs = Counter(lan_of(c) for c in cells).most_common(1)[0][0] if cells else None
    comp = 'army'
    if any(s in (op or '') for s in ('Amfibie', 'Marin')): comp = 'navy'
    if 'FMV' in nm or 'Försvarets materielverk' in (op or ''): comp = 'other'
    if 'Luftvärn' in (op or ''): comp = 'army'
    rng.append({"id": oid, "name": nm, "component": comp, "area_km2": round(area, 1), "cells": cells, "state": hs, "hex_state": hs,
                "installation": None, "operator": op or None})
rng.sort(key=lambda d: -d['area_km2'])
# personnel: SSYK 0 (officers, specialist officers, soldiers) employed by workplace kommun, 2024
OCC_LINES = open(RAW + 'occ.txt', encoding='utf-8').read().strip().split('\n')
OCC_CODES = [t.split('=')[0] for t in OCC_LINES[0][5:].split(';')]
OCC_LABEL = {t.split('=')[0]: t.split('=', 1)[1] for t in OCC_LINES[0][5:].split(';')}
OCC = {}
for l in OCC_LINES[1:]:
    reg, vals = l.split(':'); OCC[reg] = {c: (int(v) if v else 0) for c, v in zip(OCC_CODES, vals.split(','))}
MIL = ['011', '021', '031']
def milsum(reg): return sum(OCC[reg].get(c, 0) for c in MIL) if reg in OCC else None
def empsum(reg): return sum(OCC[reg].values()) if reg in OCC else None
st_block = {}
for l in lcodes:
    n = milsum(l); st_block[LAN_ABBR[l]] = {"personnel": {"active": {"officers": OCC[l]['011'], "specialist_officers": OCC[l]['021'], "soldiers": OCC[l]['031'], "total": n},
                                                          "guard_reserve": None, "civilian": None, "total": n}, "spending": None}
nat_mil = milsum('00')
city_block = {}
inst_by_k = defaultdict(list)
for d in inst:
    if d['county']: inst_by_k[d['county']].append(d)
rng_k = defaultdict(list)
for r_ in rng:
    for c in r_['cells']:
        k = kommun_of(c)
        if k and r_['id'] not in rng_k[k]: rng_k[k].append(r_['id'])
for k in kcodes:
    q = [d for d in inst_by_k.get(k, []) if d['tier'] in ('major', 'base')]
    if not q and not rng_k.get(k): continue
    n, e = milsum(k), empsum(k)
    if not e: continue
    share = n / e
    if share >= 0.01 or (n >= 500 and share >= 0.003):
        nav = sum((4 if d['tier'] == 'major' else 1) * (1 if d['component'] == 'navy' else -1 if d['component'] in ('army', 'air_force') else 0) for d in q)
        city_block[k] = {"tier": "fortress" if share >= 0.03 else "garrison", "armed_forces": n, "share": round(share, 4), "naval": nav > 0,
                         "installations": [d['id'] for d in q][:8], "installation_count": len(q)}
military = {"version": 1,
    "vintage": {"installations": "Förordning (2024:1333) med instruktion för Försvarsmakten, bilaga 1, as amended by SFS 2026:1507", "ranges": "OpenStreetMap, retrieved 2026-12-05",
                "personnel": "SCB occupational register (SSYK 2012 major group 0), employees by workplace, 2024"},
    "sources": ["sfs_2024_1333", "osm_military", "scb_yrke"],
    "rule": "A kommun gets an Encampment when (a) it hosts a Försvarsmakten unit or school named in the government's instruction to the Armed Forces, or a mapped training area covers one of its hexes, and (b) officers, specialist officers and soldiers (SSYK 2012 group 0) are at least 1% of the people employed in the kommun, or at least 500 and 0.3%: Fortress at 3% or more, else Garrison. Naval when its navy units outweigh its army and air-force units (a unit counts 4, a school 1).",
    "rules": {"tier": "Tier follows the unit's kind, not its size (Sweden publishes no per-garrison headcount): regiments, flotillas, wings and other förband are major; schools and centres are bases; staffs are sites.",
              "ranges": "Named Swedish military training and firing areas (OpenStreetMap landuse=military or military=range/training_area/danger_area) of at least 30 km² on land; cells are hexes whose centre the outline covers. OpenStreetMap outlines are volunteer-mapped and may differ from Försvarsmakten's legal boundaries; danger zones at sea are left out.",
              "installations": "Every organisational unit in bilaga 1 of SFS 2024:1333 (grundorganisation) at its lokalisering, placed at the named town (Revinge for Lund/Revinge, Berga for Haninge, Såtenäs for Lidköping/Såtenäs, Kallinge for Ronneby/Kallinge, Malmslätt for Linköping/Malmen).",
              "encampment": "See rule.", "names": "Unit names and designations as in the ordinance."},
    "flagships": FLAGSHIPS,
    "caveats": "Personnel are employees whose occupation is coded military (SSYK 0) at a workplace in the kommun, from SCB's occupational register for 2024; conscripts in training, Home Guard volunteers and civilian staff are not included. No headcount per garrison is published.",
    "components": [{"id": "army", "name": "Armén"}, {"id": "navy", "name": "Marinen"}, {"id": "air_force", "name": "Flygvapnet"}, {"id": "joint", "name": "Joint (Försvarsmakten-wide)"}, {"id": "other", "name": "FMV and other"}],
    "installations": inst, "ranges": rng, "states": st_block,
    "national": {"personnel": {"active": {"officers": OCC['00']['011'], "specialist_officers": OCC['00']['021'], "soldiers": OCC['00']['031'], "total": nat_mil}, "total": nat_mil},
                 "personnel_scope": "Employees in military occupations (SSYK 0), 2024", "spending": None, "veterans": None, "armed_forces_resident": None},
    "cities": city_block,
    "kommuner": {k: {"personnel": milsum(k), "officers": OCC[k]['011'], "specialist_officers": OCC[k]['021'], "soldiers": OCC[k]['031'], "employees": empsum(k),
                     "share": round(milsum(k) / empsum(k), 4) if empsum(k) else None} for k in kcodes if k in OCC}}
military['national']['training_area_km2'] = round(sum(r_['area_km2'] for r_ in rng))
military['national']['units'] = len(inst)
W('military', military)
print('encampments', {k: (NAMES[k], v['tier']) for k, v in city_block.items()})

# =====================================================================================================
# disasters.json — MCF rescue-service call-outs (storm, flood, landslide) + wildfire area
# =====================================================================================================
MCF = json.load(open(RAW + 'mcf.json'))
b11 = MCF['B11']; arr = np.array([np.nan if v is None else v for v in b11['value']], dtype=float).reshape(b11['size'])[0]
TY = b11['dims']['konvHandelsetypId']; KK = b11['dims']['kommun']; YY = [int(y) for y in b11['dims']['ar']]
b53 = MCF['B53']; arr53 = np.array([np.nan if v is None else v for v in b53['value']], dtype=float).reshape(b53['size'])[0]
K53 = b53['dims']['kommun']; Y53 = [int(y) for y in b53['dims']['ar']]
HT = [('storm', 'Storm damage', '8'), ('flood', 'River floods', '11'), ('landslide', 'Landslides & collapses', '9')]
y0 = YY.index(2005)
crow = []
st_tot = defaultdict(lambda: {"total": 0, "statewide": 0, "by_type": {t: 0 for t, _, _ in HT}})
for k in kcodes:
    ki = KK.index(k) if k in KK else None
    vals = {}
    last = None
    for t, _, code in HT:
        series = arr[TY.index(code), ki, y0:] if ki is not None else np.zeros(len(YY) - y0)
        vals[t] = int(np.nansum(series))
        nz = [YY[y0 + j] for j, v in enumerate(series) if v and v > 0]
        if nz: last = max(last or 0, max(nz))
    ab = LAN_ABBR[k[:2]]
    for t in vals: st_tot[ab]['by_type'][t] += vals[t]
    st_tot[ab]['total'] += sum(vals.values())
    crow.append([k, sum(vals.values()), vals['storm'], vals['flood'], vals['landslide'], f"{last}-12-31" if last else None])
# national yearly series and the worst years
by_year = []
for j, yv in enumerate(YY):
    row = {"year": yv}
    for t, _, code in HT: row[t] = int(np.nansum(arr[TY.index(code), :, j])) if yv >= 2005 or code != '11' else None
    row['wildfire_ha'] = round(float(np.nansum(arr53[:, :, Y53.index(yv)])) / 1e4) if yv in Y53 else None
    by_year.append(row)
worst = []
for t, nm, code in HT:
    j = int(np.nanargmax(np.nansum(arr[TY.index(code), :, y0:], axis=0))) + y0
    top = np.argsort(-np.nan_to_num(arr[TY.index(code), :, j]))[:3]
    worst.append({"type": t, "year": YY[j], "calls": int(np.nansum(arr[TY.index(code), :, j])),
                  "top_kommuner": [[KK[i], NAMES.get(KK[i]), int(arr[TY.index(code), i, j])] for i in top]})
jw = int(np.nanargmax(np.nansum(arr53, axis=(0, 1))))
topw = np.argsort(-np.nan_to_num(np.nansum(arr53[:, :, jw], axis=0)))[:3]
worst.append({"type": "wildfire", "year": Y53[jw], "hectares": round(float(np.nansum(arr53[:, :, jw])) / 1e4),
              "top_kommuner": [[K53[i], NAMES.get(K53[i]), round(float(np.nansum(arr53[:, i, jw])) / 1e4)] for i in topw]})
dis = {"version": 1, "sources": ["mcf"],
       "vintage": {"fema": "MCF (Myndigheten för civilt försvar) statistics tool, tables B11 and B53, updated 2026-03-10"},
       "fema": {"window": ["2005-01-01", "2025-12-31"], "as_of": "2026-03-10",
                "rule": "Number of times the municipal rescue service (räddningstjänst) was called out to storm damage, flooding of watercourses or landslides/collapses in the kommun, 2005–2025 (MCF table B11, övergripande händelsetyp 8, 11 and 9). Sweden has no disaster-declaration system like FEMA's; these call-outs are the nearest nationwide, kommun-level record. A large storm shows up as hundreds of call-outs across many kommuner.",
                "types": [{"id": t, "name": nm, "incident_types": [code]} for t, nm, code in HT],
                "counties": {"columns": ["geoid", "total", "storm", "flood", "landslide", "last_date"], "rows": crow},
                "states": {k: v for k, v in st_tot.items()}, "recent_days": 365, "recent": []},
       "noaa": None,
       "national": {"by_year": by_year, "worst_years": worst,
                    "note": "Wildfire hectares: area burnt in forest and land fires attended by the rescue service (MCF table B53). 2018 was the worst fire year in modern Swedish records."}}
W('disasters', dis)

# =====================================================================================================
# citizens.json — per kommun: workforce by occupation (workplace), age, commuting, education, birth region
# =====================================================================================================
def occ_cat(code):
    if code.startswith('0'): return None
    d1, d2, d3 = code[0], code[:2], code
    if d1 == '1': return 'executive'
    if d2 in ('21', '25') or d3 in ('311', '312', '315', '351', '352', '321'): return 'engineer'
    if d2 in ('23', '26') or d3 in ('341', '342', '343'): return 'scholar'
    if d2 == '22' or d3 in ('323', '324', '325', '532', '533', '534', '535'): return 'healer'
    if d2 in ('24', '33', '41', '42', '43', '44') or d3 in ('334', '335'): return 'clerk'
    if d1 == '6' or d3 == '921': return 'farmer'
    if d2 == '71' or d3 in ('741', '931', '834'): return 'builder'
    if d1 in ('7', '8') or d3 in ('932', '961'): return 'maker'
    return 'service'
WF = ['executive', 'engineer', 'scholar', 'healer', 'service', 'clerk', 'farmer', 'builder', 'maker']
WF_L = {'executive': 'Managers', 'engineer': 'Engineers, scientists & IT', 'scholar': 'Teachers, culture & social work', 'healer': 'Health & care',
        'service': 'Service & sales', 'clerk': 'Office & administration', 'farmer': 'Farming, forestry & fishing', 'builder': 'Construction', 'maker': 'Industry, transport & machines'}
def largest_remainder(vals, n):
    tot = sum(vals.values())
    if not tot: return {k: 0 for k in vals}
    raw = {k: v / tot * n for k, v in vals.items()}; fl = {k: int(math.floor(x)) for k, x in raw.items()}
    rest = n - sum(fl.values())
    for k in sorted(raw, key=lambda k: -(raw[k] - fl[k]))[:rest]: fl[k] += 1
    return fl
FIG = {"workforce": 20, "age": 10, "commute": 10}
def mkrow(counts, nfig=None, extra=None):
    tot = sum(counts.values())
    if not tot: return None
    r = {"total": int(tot), "counts": {k: int(v) for k, v in counts.items()}, "shares": {k: round(v / tot, 3) for k, v in counts.items()}}
    if nfig: r['figures'] = largest_remainder(counts, nfig)
    if extra: r.update(extra)
    return r
def citizen_row(code):
    km = KM.get(code) if code != '00' else None
    o = OCC.get(code)
    wf = Counter()
    if o:
        for c, v in o.items():
            k = occ_cat(c)
            if k: wf[k] += v
    wfr = mkrow({k: wf.get(k, 0) for k in WF}, FIG['workforce']) if o else None
    ages = (km or {}).get('ages') if code != '00' else None
    if code == '00':
        hdr = None
        for l in open(RAW + 'scb2.txt', encoding='utf-8').read().split('#ages')[1].split('\n#')[0].split('\n')[1:]:
            f = l.split('|')
            if f[0] == 'code': hdr = f
            elif f[0] == '00': ages = {h: int(v) for h, v in zip(hdr[1:], f[1:])}
    ager = mkrow({'child': ages['child_0_17'], 'young': ages['young_18_34'], 'midlife': ages['midlife_35_64'], 'elder': ages['elder_65p']}, FIG['age'],
                 {"median": None, "mean": float(K[code]['medage']) if K.get(code, {}).get('medage') else None}) if ages else None
    # commuting: residents employed in the kommun vs elsewhere
    cm = None
    if code != '00' and km.get('out_commute') is not None:
        out = km['out_commute']; emp = J.get(code, {}).get('A-U+US@res')
        if emp:
            emp = float(emp); cm = mkrow({'local': round(emp * (1 - out)), 'out': round(emp * out)}, FIG['commute'])
    k = K[code]; f = lambda c: float(k[c]) if k.get(c) not in (None, '') else 0
    edu = mkrow({'less_than_hs': f('edu_forgymn'), 'high_school': f('edu_gymn'), 'some_college': f('edu_post_lt3'), 'bachelors': f('edu_post_3plus')})
    if edu: edu['bachelors_plus'] = edu['shares']['bachelors']
    org = (km or {}).get('origins') if code != '00' else None
    if code == '00':
        for l in open(RAW + 'scb2.txt', encoding='utf-8').read().split('#nat')[1].split('\n#')[0].split('\n')[1:]:
            fl_ = l.split('|')
            if fl_[0] == '00': org = {'total': int(fl_[1]), 'sweden': int(fl_[2]), 'nordic': int(fl_[3]), 'eu_other': int(fl_[4]), 'top': [[fl_[6], int(fl_[7])], [fl_[8], int(fl_[9])], [fl_[10], int(fl_[11])]]}
    nat = None
    if org:
        rest = org['total'] - org['sweden'] - org['nordic'] - org['eu_other']
        nat = mkrow({'born_in_state': org['sweden'], 'other_state': org['nordic'], 'native_abroad': org['eu_other'], 'foreign_born': rest},
                    extra={"foreign_born": round(1 - org['sweden'] / org['total'], 3), "born_in_state": round(org['sweden'] / org['total'], 3), "top_countries": org['top']})
    return {"workforce": wfr, "age": ager, "commute": cm, "education": edu, "nativity": nat}
NATROW = citizen_row('00')
def specialists(r, natr):
    out = []
    for row in ('workforce', 'age', 'education', 'nativity'):
        a, b = r.get(row), natr.get(row)
        if not a or not b: continue
        for key, s in a['shares'].items():
            ns = b['shares'].get(key)
            if not ns or (s < 0.01 and ns < 0.01): continue
            ratio = (a['counts'][key] / a['total']) / (b['counts'][key] / b['total'])
            out.append({"row": row, "key": key, "share": round(s, 3), "national": round(ns, 3), "ratio": round(ratio, 2)})
    hi = sorted([x for x in out if x['ratio'] >= 1.5], key=lambda x: -x['ratio'])[:4]
    lo = sorted([x for x in out if x['ratio'] <= 0.67], key=lambda x: x['ratio'])[:2]
    return hi + lo
cit_cities = {}
for code in kcodes:
    r = citizen_row(code); r['specialists'] = specialists(r, NATROW); r['reliable'] = True
    cit_cities[code] = r
cit_groups = {
    "workforce": [{"key": k, "label": WF_L[k], "icon": f"c-{k}", "lines": "SSYK 2012 groups, see rule"} for k in WF],
    "age": [{"key": "child", "label": "Children (0–17)", "icon": "c-child", "lines": "TAB5557 ages 0–17"}, {"key": "young", "label": "Young adults (18–34)", "icon": "c-young", "lines": "18–34"},
            {"key": "midlife", "label": "Midlife (35–64)", "icon": "c-midlife", "lines": "35–64"}, {"key": "elder", "label": "65 and over", "icon": "c-elder", "lines": "65+"}],
    "commute": [{"key": "local", "label": "Works in home kommun", "icon": "c-walk", "lines": "TAB1828 QK"}, {"key": "out", "label": "Commutes to another kommun", "icon": "c-transit", "lines": "TAB1828 QJ"}],
    "education": [{"key": "less_than_hs", "label": "Compulsory school only", "icon": "c-edu1", "lines": "TAB6534 förgymnasial"}, {"key": "high_school", "label": "Upper secondary (gymnasium)", "icon": "c-edu2", "lines": "gymnasial"},
                  {"key": "some_college", "label": "Post-secondary < 3 years", "icon": "c-edu3", "lines": "eftergymnasial < 3 år"}, {"key": "bachelors", "label": "Post-secondary 3+ years", "icon": "c-edu4", "lines": "eftergymnasial ≥ 3 år"}],
    "nativity": [{"key": "born_in_state", "label": "Born in Sweden", "icon": "c-home", "lines": "TAB6646"}, {"key": "other_state", "label": "Born in another Nordic country", "icon": "c-state", "lines": "Norden utom Sverige"},
                 {"key": "native_abroad", "label": "Born elsewhere in the EU", "icon": "c-abroad", "lines": "EU utom Norden"}, {"key": "foreign_born", "label": "Born outside the EU and Nordics", "icon": "c-foreign", "lines": "övriga världen"}]}
citizens = {"version": 1, "vintage": "SCB 2024–2025", "year": 2025, "sources": ["scb_yrke", "scb"], "figures": FIG,
            "rows": {"workforce": "Employees by occupation (SSYK 2012), by workplace kommun, 2024", "age": "Residents by age, 31 Dec 2025",
                     "commute": "Employed residents: working in the home kommun or commuting out, 2025", "education": "Residents 25–65 by highest education, 2025",
                     "nativity": "Residents by country of birth, 2025"},
            "groups": cit_groups,
            "rule": {"specialist_high": 1.5, "specialist_low": 0.67, "min_share": 0.01, "max_high": 4, "max_low": 2,
                     "text": "A specialist is a category whose share is at least 1.5× (up to 4 shown) or at most 0.67× (up to 2) the national share. Occupations are grouped from SSYK 2012 three-digit codes: managers = group 1; engineers = 21, 25, 311, 312, 315, 321, 351, 352; teachers & culture = 23, 26, 341–343; health & care = 22, 323–325, 532–535; office = 24, 33, 4; farming = 6, 921; construction = 71, 741, 834, 931; industry & transport = other 7 and 8, 932, 961; service = the rest. Military occupations (SSYK 0) are left out here and shown in the Encampment layer."},
            "national": {**NATROW, "specialists": []}, "cities": cit_cities}
exec(open('/tmp/se/build/nordic_citizens.py', encoding='utf-8').read())
W('citizens', citizens)

# =====================================================================================================
# districts.json — occupational specialisation (SSYK 2012, workplace kommun, 2024) as districts
# =====================================================================================================
DIST = [
 ("campus", "Campus", "#4a7bd0", {"231": "Universities", "251": "Software", "214": "Engineering", "211": "Physics & chemistry", "213": "Life sciences", "133": "R&D management"},
  {"id": "scientific", "label": "Knowledge city", "labels": {"231": "College town", "251": "Tech city", "213": "Life-science city", "214": "Engineering town"}},
  "Research, higher education and tech: university teachers, software developers, engineers and scientists."),
 ("commercial_hub", "Commercial hub", "#d9a441", {"241": "Finance & audit", "331": "Banking & accounting", "161": "Bank managers", "332": "Insurance & B2B sales"},
  {"id": "commercial", "label": "Finance city", "labels": {"241": "Finance city"}}, "Finance, banking and insurance occupations."),
 ("industrial_zone", "Industrial zone", "#a0522d", {"721": "Metalwork & welding", "812": "Steel & metal works", "817": "Wood & paper mills", "821": "Assembly", "811": "Ore processing & mining", "813": "Chemicals & pharma", "137": "Production management"},
  {"id": "industrial", "label": "Factory town", "labels": {"812": "Steel town", "817": "Mill town", "811": "Mining town", "821": "Factory town", "813": "Chemicals town"}},
  "Industrial occupations: process and machine operators, assemblers, metal workers and production managers."),
 ("harbor", "Harbor", "#2f7fb8", {"835": "Deck crew", "933": "Dock & ramp workers", "315": "Ship & aircraft officers"},
  {"id": "maritime", "label": "Port city", "labels": {"835": "Port city", "933": "Port city"}}, "Seafarers and dock workers."),
 ("theater_square", "Theater square", "#b07ce0", {"265": "Artists, musicians & actors", "264": "Writers & journalists", "262": "Museums & libraries", "352": "Stage & sound technicians"},
  {"id": "cultural", "label": "Arts city", "labels": {"265": "Arts city", "264": "Media city"}}, "Artists, writers, journalists, museum and library staff."),
 ("entertainment_complex", "Entertainment complex", "#e05a8a", {"171": "Hotels", "512": "Cooks", "513": "Waiters & bartenders", "342": "Sports & leisure", "941": "Fast food & kitchen"},
  {"id": "entertainment", "label": "Resort town", "labels": {"171": "Resort town", "342": "Ski & sports town"}}, "Hospitality and leisure: hotels, restaurants, sports and recreation."),
 ("aerodrome", "Aerodrome", "#7f8fa6", {"511": "Cabin & train crew", "315": "Pilots & ship officers"},
  {"id": "aviation", "label": "Air hub", "labels": {"511": "Air hub"}}, "Cabin crew, pilots and travel staff (SSYK pools pilots with ship officers and cabin with train crew)."),
 ("government_plaza", "Government plaza", "#6a8caf", {"111": "Senior officials", "242": "Analysts & HR specialists", "335": "Tax & social-insurance officers", "336": "Police"},
  {"id": "governmental", "label": "Government town", "labels": {"111": "Government town", "335": "Agency town"}}, "Public administration: senior officials, analysts, agency case officers and police."),
 ("encampment", "Encampment", "#5a6b3a", {"011": "Officers", "021": "Specialist officers", "031": "Soldiers"},
  {"id": "militaristic", "label": "Military town", "labels": {"031": "Military town"}}, "Military occupations (SSYK 0)."),
 ("aqueduct", "Aqueduct & dam", "#3fa7d6", {"819": "Plant & power operators", "741": "Electricians"},
  {"id": "utility", "label": "Utility town", "labels": {"819": "Power town"}}, "Plant operators and process supervisors (power, water, heating) and industrial electricians."),
]
RULE = {"min_lq": 1.25, "min_jobs": 300, "min_share": 0.01, "specialty_lq": 3.0, "specialty_jobs": 200, "specialty_share": 0.005, "max_per_city": 5,
        "harbor_needs_water": True, "badge_lq": 6.0, "badge_share": 0.03}
RULE['text'] = ("Districts come from where people work, by occupation (SCB's occupational register, SSYK 2012, employees by workplace kommun, 2024). "
                "A district appears when its occupations' location quotient (kommun share ÷ national share) is at least 1.25 and it has at least 300 jobs or 1% of the kommun's jobs, "
                "or when one of its specialities has an LQ of at least 3 with at least 200 jobs. Districts are ranked by jobs above the national norm; up to 5. "
                "Harbor needs a hex on the water. The badge is the strongest district, unless one has LQ ≥ 6 and ≥ 3% of jobs. Sweden publishes occupations rather than detailed industries for every kommun, so these districts describe what people do, not which firms employ them.")
NAT = OCC['00']; NAT_T = sum(NAT.values())
def lqv(emp, tot, ne): return (emp / tot) / (ne / NAT_T) if tot and ne else None
wet = set()
for c in cities:
    for cell in c['footprint'] + [c['cell']]:
        if any(water[j] > 0 for j in nbs(cell)) or water[cell] > 0: wet.add(c['id']); break
dcities, dcounties = {}, {}
for code in kcodes:
    o = OCC.get(code)
    if not o: dcities[code] = None; continue
    tot = sum(o.values())
    ds = []
    for did, name, col, sub, badge, desc in DIST:
        codes = list(sub.keys())
        emp = sum(o.get(c, 0) for c in codes); ne = sum(NAT.get(c, 0) for c in codes)
        q = lqv(emp, tot, ne)
        best = None
        for sc in codes:
            se, sn = o.get(sc, 0), NAT.get(sc, 0); sq = lqv(se, tot, sn)
            if sq and sq > 1 and se >= RULE['specialty_jobs'] and (best is None or sq > best[1]): best = (sc, sq, se)
        broad = q and q >= RULE['min_lq'] and (emp >= RULE['min_jobs'] or emp / tot >= RULE['min_share'])
        spec = best and best[1] >= RULE['specialty_lq']
        if did == 'harbor' and code not in wet: continue
        if not (broad or spec): continue
        strength = max(emp - emp / q if q else 0, (best[2] - best[2] / best[1]) if best else 0)
        ds.append({"id": did, "lq": round(q, 2), "emp": emp, "share": round(emp / tot, 3), "avg_pay": None,
                   "sub": best[0] if best else None, "sub_lq": round(best[1], 2) if best else None, "sub_emp": best[2] if best else None,
                   "sub_lower_bound": False, "via": "broad" if broad else "specialty", "strength": round(strength), "suppressed": 0, "lower_bound": False})
    ds.sort(key=lambda d: -d['strength']); ds = ds[:RULE['max_per_city']]
    badge = None
    if ds:
        strong = [d for d in ds if d['lq'] >= RULE['badge_lq'] and d['share'] >= RULE['badge_share']]
        bd = strong[0] if strong else ds[0]
        meta = next(x for x in DIST if x[0] == bd['id'])
        lbl = meta[4]['labels'].get(bd['sub']) if bd['sub'] and bd['sub_lq'] and bd['sub_lq'] >= 3 else None
        lbl = lbl or meta[4]['label']
        if bd['id'] == 'government_plaza' and code == '0180': lbl = 'Capital city'
        subname = meta[3].get(bd['sub'], meta[1]) if bd['sub'] else meta[1]
        q_ = bd['sub_lq'] if bd['sub'] and bd['sub_lq'] and bd['sub_lq'] >= 3 else bd['lq']
        badge = {"id": meta[4]['id'], "label": lbl, "district": bd['id'], "basis": "ssyk", "text": f"{subname}: {q_:.1f}× the national share of jobs"}
    top = []
    for c, v in o.items():
        if c.startswith('000') or v < 200: continue
        q = lqv(v, tot, NAT.get(c, 0))
        if q: top.append({"naics": c, "emp": v, "lq": round(q, 2), "avg_pay": None, "oty_pct": None, "suppressed": 0, "lower_bound": False})
    top.sort(key=lambda t: -t['lq'])
    dcities[code] = {"emp": tot, "avg_pay": None, "counties": [1, 1], "top": top[:8], "districts": ds, "badge": badge}
    dcounties[code] = {"emp": tot, "districts": [[d['id'], d['lq'], d['emp']] for d in ds]}
catalog = [{"id": did, "name": name, "icon": f"d-{did.split('_')[0]}", "color": col, "naics": list(sub.keys()), "own": [], "sub": sub, "badge": badge,
            "description": desc, "caveat": ("Uniformed staff only (officers, specialist officers, soldiers employed by Försvarsmakten); conscripts in training are not employees." if did == 'encampment' else None)}
           for did, name, col, sub, badge, desc in DIST]
districts = {"version": 1, "vintage": "SCB occupational register (SSYK 2012), 2024", "year": 2024, "sources": ["scb_yrke"], "rule": RULE, "catalog": catalog,
             "industries": {c: {"title": OCC_LABEL[c], "us_emp": NAT.get(c, 0)} for c in OCC_CODES if not c.startswith('000')},
             "national": {"emp": NAT_T, "avg_pay": None}, "cities": dcities, "counties": dcounties}
COUNTRY_NAME_X = {'NO': 'Norwegian', 'FI': 'Finnish', 'DK': 'Danish'}
exec(open('/tmp/se/build/nordic_districts.py', encoding='utf-8').read())
W('districts', districts)
from collections import Counter as _C
print('badges', _C((d['badge'] or {}).get('label') for d in dcities.values() if d).most_common(15))

# =====================================================================================================
# world.json rivers (Natural Earth 1:10m + Europe supplement, Swedish names)
# =====================================================================================================
RIVER_NAMES = {'Dalälven': 'Dalälven', 'Gta lv': 'Göta älv', 'Göta': 'Göta älv', 'Indalsälven': 'Indalsälven', 'Kalix': 'Kalixälven',
               'Klarlven': 'Klarälven', 'Lule lv': 'Luleälven', 'Stora Lule lv': 'Stora Luleälven', 'Stora Lule': 'Stora Luleälven', 'Lilla Lule': 'Lilla Luleälven',
               'Motala strm': 'Motala ström', 'Muonio': 'Muonioälven', 'Skelleftelven': 'Skellefteälven', 'Tornelven': 'Torneälven', 'Torne': 'Torneälven',
               'ngermanlven': 'Ångermanälven', 'Emån': 'Emån', 'Faxälven': 'Faxälven', 'Ljungan': 'Ljungan', 'Ljusnan': 'Ljusnan', 'Pite': 'Piteälven',
               'Umea': 'Umeälven', 'Vindel': 'Vindelälven', 'Vojmån': 'Vojmån', 'Västerdal': 'Västerdalälven', 'Arbogaan': 'Arbogaån', 'Svartån': 'Svartån',
               'Lainio': 'Lainioälven', 'Könkämäeno': 'Könkämäälven', 'Glomma': 'Glomma', 'Klarälven': 'Klarälven'}
riv = defaultdict(list)
for fn in ('ne_10m_rivers_lake_centerlines', 'ne_10m_rivers_europe'):
    for f in json.load(open(RAW + f'ne/{fn}.geojson', encoding='utf-8'))['features']:
        p = f['properties']; g = f['geometry']
        if not g or p.get('featurecla') != 'River': continue
        nm = RIVER_NAMES.get(p.get('name'))
        if not nm or nm == 'Glomma': continue
        for l in ne_lines(g):
            if not inbox(l): continue
            xy = [ll2map(lon, lat) for lon, lat in l]
            riv[nm].append((p.get('scalerank') or 10, xy))
world = json.load(open(f'{OUT}/world.json'))
rivers = []
for nm, parts in riv.items():
    rk = min(s for s, _ in parts)
    for _, xy in parts:
        pts_ = []
        for x, y in xy: pts_ += [round(x, 1), round(y, 1)]
        rivers.append({"name": nm, "rank": int(rk), "pts": pts_})
ranked = sorted({r['name']: r['rank'] for r in rivers}.items(), key=lambda kv: kv[1])
rmap = {n: i + 1 for i, (n, _) in enumerate(ranked)}
for r in rivers: r['rank'] = rmap[r['name']]
world['rivers'] = rivers
json.dump(world, open(f'{OUT}/world.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print('rivers', len(rmap), 'polylines', len(rivers))
exec(open('/tmp/se/build/nordic_layers.py', encoding='utf-8').read())
