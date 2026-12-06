"""Build web/data/*.json for the Swedish map from SCB tables, SCB geodata and the hex world."""
import sys, json, math, pickle, numpy as np, os
sys.path.insert(0, '/tmp/se/build')
from collections import Counter, defaultdict
import shapely
from shapely.strtree import STRtree
import geom

OUT = '/tmp/se/web/data'; os.makedirs(OUT, exist_ok=True)
m = pickle.load(open('/tmp/se/cache/gridmeta.pkl', 'rb'))
w = pickle.load(open('/tmp/se/cache/world_cls.pkl', 'rb'))
cols, rows, R, E0, N0 = m['cols'], m['rows'], m['R'], m['E0'], m['N0']
size = cols * rows; SQ3 = math.sqrt(3); HEX_KM2 = 1.5 * SQ3 * R * R
kcodes, lcodes = m['kcodes'], m['lcodes']
owner, county, kweights = w['owner'], w['county'], w['kweights']
exec(open('/tmp/se/build/nordic_hook.py').read())
def W(name, obj):
    json.dump(obj, open(f'{OUT}/{name}.json', 'w'), ensure_ascii=False, separators=(',', ':'), allow_nan=False)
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
def to_map(E, N): return (E - E0) / 1000, (N0 - N) / 1000
def nbs(i):
    c, r = i % cols, i // cols
    offs = (((1,0),(0,1),(-1,1),(-1,0),(-1,-1),(0,-1)), ((1,0),(1,1),(0,1),(-1,0),(0,-1),(1,-1)))[r & 1]
    return [(r+dr)*cols + c+dc for dc, dr in offs if 0 <= c+dc < cols and 0 <= r+dr < rows]

# ---------------- SCB tables ----------------
txt = open('/tmp/se/raw/scb.txt').read()
sec = {}
cur = None
for line in txt.split('\n'):
    if line.startswith('#'):
        cur = line[1:].split(' ')[0]; sec[cur] = []; continue
    sec[cur].append(line)
def table(lines):
    hdr = lines[0].split('|'); out = {}
    for l in lines[1:]:
        if not l.strip(): continue
        f = l.split('|'); out[f[0]] = {h: (None if v == '' else v) for h, v in zip(hdr, f)}
    return out
K = table(sec['SCB_KOMMUN']); J = table(sec['SCB_JOBS']); V = table(sec['SCB_VOTES'])
# Housing: SCB TAB1169 (permanent småhus sold: count, mean purchase price tkr) and TAB4590 (median annual rent per m², rental flats)
PRICE, PRICE_N, RENT, RENT_YEAR = {}, {}, {}, {}
for _l in open('/tmp/se/raw/housing.txt', encoding='utf-8').read().split('\n'):
    _f = _l.split('|')
    if len(_f) == 5 and _f[1] == '220' and _f[3] == '2025' and _f[4] not in ('null', ''):
        if _f[2] == 'BO0501C2': PRICE[_f[0]] = float(_f[4]) * 1000
        elif _f[2] == 'BO0501C1': PRICE_N[_f[0]] = int(float(_f[4]))
    elif len(_f) == 5 and _f[1] == 'Ah_kvm' and _f[4] not in ('null', ''):
        if int(_f[3]) >= RENT_YEAR.get(_f[0], 0): RENT[_f[0]] = float(_f[4]); RENT_YEAR[_f[0]] = int(_f[3])

num = lambda v: None if v is None else float(v)
NAMES = {c: K[c]['name'] for c in K}
LAN_ABBR = {'01':'AB','03':'C','04':'D','05':'E','06':'F','07':'G','08':'H','09':'I','10':'K','12':'M','13':'N','14':'O','17':'S','18':'T','19':'U','20':'W','21':'X','22':'Y','23':'Z','24':'AC','25':'BD'}
def lan_short(name): return name.replace(' län', '').replace('s län', '')
LAN_NAME = {l: NAMES[l] for l in lcodes}
LAN_SHORT = {'01':'Stockholm','03':'Uppsala','04':'Södermanland','05':'Östergötland','06':'Jönköping','07':'Kronoberg','08':'Kalmar','09':'Gotland','10':'Blekinge','12':'Skåne','13':'Halland','14':'Västra Götaland','17':'Värmland','18':'Örebro','19':'Västmanland','20':'Dalarna','21':'Gävleborg','22':'Västernorrland','23':'Jämtland','24':'Västerbotten','25':'Norrbotten'}
LAN_FULL = {k: {'Stockholm': 'Stockholms län', 'Uppsala': 'Uppsala län', 'Södermanland': 'Södermanlands län', 'Östergötland': 'Östergötlands län', 'Jönköping': 'Jönköpings län', 'Kronoberg': 'Kronobergs län', 'Kalmar': 'Kalmar län', 'Gotland': 'Gotlands län', 'Blekinge': 'Blekinge län', 'Skåne': 'Skåne län', 'Halland': 'Hallands län', 'Västra Götaland': 'Västra Götalands län', 'Värmland': 'Värmlands län', 'Örebro': 'Örebro län', 'Västmanland': 'Västmanlands län', 'Dalarna': 'Dalarnas län', 'Gävleborg': 'Gävleborgs län', 'Västernorrland': 'Västernorrlands län', 'Jämtland': 'Jämtlands län', 'Västerbotten': 'Västerbottens län', 'Norrbotten': 'Norrbottens län'}[v] for k, v in LAN_SHORT.items()}

# industries (SCB SNI 2007 groups as published in TAB3204)
IND = [('agriculture', 'A', 'Agriculture, forestry & fishing'), ('mining_manufacturing', 'B+C', 'Manufacturing, mining & quarrying'),
       ('energy', 'D+E', 'Energy & environment (utilities, water, waste)'), ('construction', 'F', 'Construction'),
       ('trade', 'G', 'Trade & motor-vehicle repair'), ('transportation', 'H', 'Transport & storage'),
       ('accommodation', 'I', 'Hotels & restaurants'), ('information', 'J', 'Information & communication'),
       ('finance', 'K', 'Finance & insurance'), ('real_estate', 'L', 'Real estate'),
       ('professional', 'M+N', 'Professional, scientific & technical; administrative & support services'),
       ('public_admin', 'O', 'Public administration & defence'), ('education', 'P', 'Education'),
       ('health', 'Q', 'Health care & social work'), ('arts', 'R+S+T+U', 'Culture, entertainment & recreation; other services'),
       ('unknown', 'US', 'Industry not known')]
YIELDS = [
  {"key": "food", "icon": "y-food", "emoji": "🌾", "label": "Food", "color": "#7fbf3f", "unit": "workers", "industries": ["agriculture"],
   "description": "Employed residents aged 15–74 working in agriculture, forestry and fishing (SNI 2007 section A), counted where they live (SCB BAS, TAB3204, 2025)."},
  {"key": "production", "icon": "y-production", "emoji": "⚙️", "label": "Production", "color": "#d9823b", "unit": "workers", "industries": ["mining_manufacturing", "construction"],
   "description": "Employed residents aged 15–74 in manufacturing, mining & quarrying (SNI B+C) and construction (F), counted where they live (SCB BAS, TAB3204, 2025)."},
  {"key": "gold", "icon": "y-gold", "emoji": "💰", "label": "Gold", "color": "#f2c94c", "unit": "usd", "industries": [],
   "description": "Gross regional product (BRP) per year in current prices, SEK, counted where the work is done (SCB regional accounts: TAB3143 for kommuner, TAB3138 for län; 2024)."},
  {"key": "science", "icon": "y-science", "emoji": "🔬", "label": "Science", "color": "#4fa3e0", "unit": "workers", "industries": ["information", "professional"],
   "description": "Employed residents aged 15–74 in information & communication (SNI J) and professional, scientific & technical activities (M), counted where they live (SCB BAS, TAB3204, 2025). SCB publishes M together with N (administrative & support services), so N is included and cannot be split out."},
  {"key": "culture", "icon": "y-culture", "emoji": "🎭", "label": "Culture", "color": "#b07ce0", "unit": "workers", "industries": ["arts"],
   "description": "Employed residents aged 15–74 in culture, entertainment & recreation (SNI R), counted where they live (SCB BAS, TAB3204, 2025). SCB publishes R together with S–U (other services, households, extraterritorial bodies), so those are included and cannot be split out."},
]
def econ(code):
    k = K[code]; j = J.get(code, {})
    pop = num(k['pop25'])
    jobs = {key: (int(float(j[f'{sni}@res'])) if j.get(f'{sni}@res') else None) for key, sni, _ in IND}
    employed = num(j.get('A-U+US@res'))
    g = lambda *ks: sum(jobs[x] for x in ks) if all(jobs[x] is not None for x in ks) else None
    brp = num(k['brp_mnkr_2024'])
    gdp = round(brp * 1e6 / SEK) if brp is not None else None
    yields = {'food': g('agriculture'), 'production': g('mining_manufacturing', 'construction'), 'gold': gdp,
              'science': g('information', 'professional'), 'culture': g('arts')}
    inc = num(k['inc_median_tkr'])
    ps = {str(y): (int(float(k[f'pop{y}'])) if k.get(f'pop{y}') else None) for y in range(2020, 2025)}; ps['2025'] = int(pop) if pop else None
    growth = round(ps['2025'] / ps['2021'] - 1, 4) if ps['2021'] and ps['2025'] else None
    un = num(k['unemp_pct_16_65'])
    return {"population": int(pop) if pop is not None else None, "employed": int(employed) if employed else None, "yields": yields, "jobs": jobs,
            "median_income": round(SE_EQ[code]['eq_income'] / SEK) if code in SE_EQ else None, "earned_income": round(inc * 1000 / SEK) if inc is not None else None,
            "median_rent": None, "home_value": round(PRICE[code] / SEK, -2) if PRICE_N.get(code, 0) >= 10 else None,
            "home_sales": PRICE_N.get(code), "rent_m2": round(RENT[code] / SEK, 1) if code in RENT else None, "rent_year": RENT_YEAR.get(code), "country": "SE",
            "unemployment": round(un / 100, 4) if un is not None else None, "rent_burden": None,
            "gdp": gdp, "gdp_year": 2024, "growth": growth, "growth_years": [2021, 2025], "pop_series": ps}

# ---------------- kommun metrics (used by counties.json and lenses) ----------------
PARTIES = [('S', 'Socialdemokraterna', '#e8112d'), ('M', 'Moderaterna', '#52bdec'), ('SD', 'Sverigedemokraterna', '#dddd00'),
           ('C', 'Centerpartiet', '#009933'), ('V', 'Vänsterpartiet', '#a50f15'), ('KD', 'Kristdemokraterna', '#1f3d99'),
           ('FP', 'Liberalerna', '#6ab2e7'), ('MP', 'Miljöpartiet', '#83cf39')]
def sh(a, b): return None if a is None or not b else round(a / b, 4)
def metrics(code):
    k = K[code]; f = lambda c: num(k[c])
    pop, area = f('pop25'), f('land_km2')
    edu_tot = sum(f(c) for c in ['edu_forgymn', 'edu_gymn', 'edu_post_lt3', 'edu_post_3plus', 'edu_unknown'])
    edu_known = edu_tot - f('edu_unknown')
    ten_tot = f('ten_total')
    out = {
        'population': int(pop), 'land_km2': area, 'density': round(pop / area, 2) if area else None,
        'income': f('inc_median_tkr') * 1000, 'median_age': f('medage'),
        'foreign_born': round(1 - f('born_SE') / f('born_tot'), 4),
        'bachelors': round(f('edu_post_3plus') / edu_known, 4), 'post_secondary': round((f('edu_post_3plus') + f('edu_post_lt3')) / edu_known, 4),
        'poverty': round(f('low_es_pct') / 100, 4), 'unemployment': round(f('unemp_pct_16_65') / 100, 4),
        'homeownership': sh(f('ten_agande'), ten_tot), 'condo': sh(f('ten_bostadsratt'), ten_tot), 'rental': sh(f('ten_hyresratt'), ten_tot),
        'gdp_per_capita': round(f('brp_mnkr_2024') * 1e6 / pop) if k['brp_mnkr_2024'] else None,
        'growth': round(f('pop25') / f('pop2021') - 1, 4),
        'turnout': round(f('turnout_riksdag_2026') / 100, 4) if k['turnout_riksdag_2026'] else None,
        'home_value': PRICE.get(code) if PRICE_N.get(code, 0) >= 10 else None, 'home_sales': PRICE_N.get(code), 'rent_m2': RENT.get(code),
    }
    v = V.get(code)
    if v:
        valid = sum(float(v[p]) for p in ['M', 'C', 'FP', 'KD', 'MP', 'S', 'V', 'SD', 'ÖVRIGA'] if v[p])
        for p, _, _ in PARTIES: out['vote_' + p] = round(float(v[p]) / valid, 4) if v[p] else None
        out['vote_other'] = round(float(v['ÖVRIGA']) / valid, 4) if v['ÖVRIGA'] else None
        out['largest_party'] = max([p for p, _, _ in PARTIES], key=lambda p: float(v[p] or 0))
    return out
KM = {c: metrics(c) for c in kcodes}
NM = metrics('00') if '00' in V else None
exec(open('/tmp/se/build/extra_metrics.py').read())
euro_se_km(); add_x_km()
# national vote shares from summed kommun counts
tot = Counter()
for c in kcodes:
    for p in ['M', 'C', 'FP', 'KD', 'MP', 'S', 'V', 'SD', 'ÖVRIGA']: tot[p] += float(V[c][p] or 0)
valid_nat = sum(tot.values())
print('national 2026 shares', {p: round(tot[p] / valid_nat * 100, 2) for p in tot})

# ---------------- 1 km population grid → cells and kommuner ----------------
kom, lan = geom.load()
gE, gN, gP = [], [], []
for line in open('/tmp/se/raw/grid1km.txt').read().strip().split('\n'):
    Nk, rest = line.split(':'); Nk = int(Nk); E = 0
    for tok in rest.split(';'):
        d, p = tok.split(','); E += int(d)
        gE.append(E * 1000 + 500); gN.append(Nk * 1000 + 500); gP.append(int(p))
gE, gN, gP = np.array(gE), np.array(gN), np.array(gP)
print('grid squares', len(gP), 'pop', gP.sum())
ktree = STRtree([kom[k] for k in kcodes])
pts = shapely.points(gE, gN)
pi, gi = ktree.query(pts, predicate='within')
gk = np.full(len(gP), -1); gk[pi] = gi
# squares whose centre falls just outside the (simplified) kommun outlines: nearest kommun
miss = np.where(gk < 0)[0]
if len(miss):
    near = ktree.nearest(pts[miss]); gk[miss] = near
gcell = np.array([cell_at(*to_map(e, n)) for e, n in zip(gE, gN)])
cellpop = np.zeros(size); cellkp = defaultdict(Counter)
for c, k, p in zip(gcell, gk, gP):
    if c < 0: continue
    if owner[c] < 0:   # squares in water/foreign hexes: move to the nearest Swedish land neighbour
        cand = [j for j in nbs(c) if owner[j] >= 0]
        if not cand: continue
        cx_, cy_ = center(c); c = cand[0]
    cellpop[c] += p; cellkp[c][int(k)] += p
landshare = np.array([1.0] * size)
print('pop placed in Swedish land cells', cellpop.sum())

def cell_mix(i):
    """kommun index (into kcodes_all) -> weight for cell i: residents per kommun (SCB 1 km grid / HRSL abroad), else land-sample shares."""
    if is_x(i): return x_mix(i)
    if cellkp.get(i) and sum(cellkp[i].values()) > 0:
        t = sum(cellkp[i].values()); return {k: v / t for k, v in cellkp[i].items()}, True
    return (kweights[i] or {}), False

def lens_values(key, weighted=True, digits=4):
    vals = [None] * size
    for i in range(size):
        if owner_all[i] < 0: continue
        mix, haspop = cell_mix(i)
        num_ = den = 0.0
        for k, wt in mix.items():
            v = KM[kcodes_all[k]].get(key)
            if v is None: continue
            num_ += wt * v; den += wt
        vals[i] = round(num_ / den, digits) if den else None
    return vals

# ---------------- cities = kommuner, placed at their largest tätort ----------------
tat = defaultdict(list)
for line in open('/tmp/se/raw/tatorter.txt').read().strip().split('\n'):
    kod, name, pop, area, x, y = line.split('|')
    tat[kod[:4]].append((int(pop), name, float(x), float(y), kod))
WD = json.load(open('/tmp/se/raw/wikidata.json'))
full_names = {}
for r in WD['seats']:
    if r['code'] in K and not r.get('dis'): full_names.setdefault(r['code'], r['kLabel'])
cities = []
used = set()
kidx = {k: i for i, k in enumerate(kcodes)}
foot_major = defaultdict(list)
for i in range(size):
    if owner[i] < 0: continue
    mix, _ = cell_mix(i)
    if mix:
        k, wt = max(mix.items(), key=lambda kv: kv[1])
        if wt >= 0.5: foot_major[k].append(i)
order = sorted(kcodes, key=lambda c: -int(K[c]['pop25']))
for code in order:
    t = sorted(tat.get(code, []), reverse=True)
    if t:
        tp, tname, E, N, tkod = t[0]
    else:
        p = kom[code].representative_point(); E, N = p.x, p.y; tname, tp, tkod = None, None, None
    x, y = to_map(E, N)
    c0 = cell_at(x, y)
    # banner cell: a Swedish land cell, unique where possible, preferring this kommun's cells
    cand = [c0] if c0 >= 0 else []
    ring = set(cand); frontier = list(cand)
    for _ in range(3):
        nxt = []
        for c in frontier:
            for j in nbs(c):
                if j not in ring: ring.add(j); nxt.append(j)
        frontier = nxt
    def score(j):
        cx_, cy_ = center(j); d = math.hypot(cx_ - x, cy_ - y)
        own = 0 if county[j] == kidx[code] else 1
        return (j in used, owner[j] < 0, own, d)
    cell = min(ring, key=score) if ring else None
    if cell is not None and owner[cell] < 0: cell = None
    if cell is None:   # e.g. an island kommun smaller than a hex: nearest Swedish land cell, even if taken
        cell = min((j for j in range(size) if owner[j] >= 0), key=lambda j: (center(j)[0] - x) ** 2 + (center(j)[1] - y) ** 2)
        print('nudged', NAMES[code], 'to shared cell', cell)
    used.add(cell)
    e = econ(code)
    fp = sorted(set(foot_major.get(kidx[code], [])) | ({cell} if cell is not None else set()))
    cities.append({
        "id": code, "name": NAMES[code], "full": full_names.get(code, NAMES[code] + " municipality") + " · " + LAN_FULL[code[:2]],
        "seat": tname, "seat_population": tp,
        "states": [LAN_ABBR[code[:2]]], "metro": True, "capital": code == '0180',
        "x": round(x, 1), "y": round(y, 1), "cell": cell, **{k: v for k, v in e.items()},
        "counties": [code], "footprint": fp,
        "median_age": KM[code]['median_age'], "foreign_born": KM[code]['foreign_born'], "bachelors": KM[code]['bachelors'],
        "poverty": KM[code]['poverty'], "land_km2": KM[code]['land_km2'],
    })
exec(open('/tmp/se/build/nordic_cities.py').read())
cities.sort(key=lambda c: -c['population'])  # banners and the advisors expect biggest first
# ranks and peers
def rank(key, val):
    lst = [(val(c), c['population'], c['id']) for c in cities if val(c) is not None]
    lst.sort(key=lambda t: (-t[0], -t[1]))
    return {cid: r + 1 for r, (_, _, cid) in enumerate(lst)}
R_ = {'population': rank('population', lambda c: c['population']), 'gdp': rank('gdp', lambda c: c['gdp']),
      'gdp_per_capita': rank('gpc', lambda c: c['gdp'] / c['population'] if c['gdp'] else None), 'growth': rank('g', lambda c: c['growth'])}
for y in ['food', 'production', 'gold', 'science', 'culture']: R_[y] = rank(y, lambda c, y=y: c['yields'][y])
for c in cities:
    c['ranks'] = {k: v.get(c['id']) for k, v in R_.items()}
    c['peers'] = [d['id'] for d in sorted((d for d in cities if d is not c and d.get('country') == c.get('country')), key=lambda d: abs(math.log(d['population'] / c['population'])))[:5]]
print('cities', len(cities), 'without cell', sum(1 for c in cities if c['cell'] is None), 'dup cells', len(cities) - len(set(c['cell'] for c in cities)))
W('cities', cities)

# ---------------- states = län ----------------
states_out = []
for li, l in enumerate(lcodes):
    e = econ(l)
    b = num(K[l]['brp_mnkr_2024']); e['gdp'] = round(b * 1e6 / SEK) if b else None; e['yields']['gold'] = e['gdp']
    cells = [i for i in range(size) if owner[i] == li]
    land = {k: round(sum(w['pct'][k][i] for i in cells) / len(cells) / 100, 3) for k in w['pct']} if cells else None
    if cells:
        xs = [center(i)[0] for i in cells]; ys = [center(i)[1] for i in cells]
        mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
        # nearest own cell to the centroid as label anchor
        ci = min(cells, key=lambda i: (center(i)[0] - mx) ** 2 + (center(i)[1] - my) ** 2)
        extent = math.sqrt(len(cells) * HEX_KM2)
        label = {"x": round(center(ci)[0], 1), "y": round(center(ci)[1], 1), "angle": 0, "size": round(max(14, min(60, extent / 6)), 1)}
    else: label = None
    states_out.append({"fips": l, "abbr": LAN_ABBR[l], "name": LAN_SHORT[l], "full": LAN_NAME[l] + ", Sweden", **e, "label": label, "land": land, "energy": None, "country": "SE"})
exec(open('/tmp/se/build/nordic_states.py').read())
STAGE = 'states'; exec(open('/tmp/se/build/nordic_gva.py').read())
for y in ['food', 'production', 'gold', 'science', 'culture']:
    order_ = sorted(range(len(states_out)), key=lambda i: -(states_out[i]['yields'][y] or -1))
    for r, i in enumerate(order_): states_out[i].setdefault('ranks', {})[y] = r + 1
W('states', states_out)

nat = econ('00')
exec(open('/tmp/se/build/nordic_nation.py').read())
STAGE = 'nation'; exec(open('/tmp/se/build/nordic_gva.py').read())
W('nation', nation)
print('nation pop', nat['population'], 'gdp', nat['gdp'], 'employed', nat['employed'], 'yields', nat['yields'])
pickle.dump(dict(KM=KM, cellpop=cellpop, cities=cities, kcodes_all=kcodes_all, owner_all=owner_all, county_all=county_all), open('/tmp/se/cache/data_mid.pkl', 'wb'))

# ---------------- lenses ----------------
RAMPS = {
  'seq': ["#1b2a4a", "#2c4f7c", "#3f7fa6", "#62afc4", "#a1d6cf", "#e8f4d9"],
  'good': ["#4a1d2a", "#7c3a3a", "#b0703f", "#d9ad4f", "#c9d86a", "#8fd16a"],
  'bad': ["#1d3b2a", "#3f6b3f", "#8a9a45", "#d4a941", "#d9733b", "#c43c3c"],
  'neutral': ["#2b1f4a", "#4b3a7c", "#6a62a6", "#8f95c4", "#c2c8de", "#f0eedc"],
  'forest': ["#2a2a1e", "#3e4a2a", "#4f6b33", "#5f8a3b", "#6fa845", "#8fca5a"],
}
def pctile(vals, lo=2, hi=98):
    v = [x for x in vals if x is not None]
    return [round(float(np.percentile(v, lo)), 4), round(float(np.percentile(v, hi)), 4)]
lenses = []
def add(id_, group, name, icon, emoji, unit, fmt, scale, higher, values, desc, source, ramp=None, domain=None, note=None):
    d = {"id": id_, "group": group, "name": name, "icon": icon, "emoji": emoji, "unit": unit, "format": fmt, "scale": scale,
         "domain": domain or pctile(values), "ramp": ramp or RAMPS['good' if higher == 'good' else 'bad' if higher == 'bad' else 'neutral'],
         "higher_is": higher, "source": source, "description": desc, "values": values}
    if note: d['note'] = note
    lenses.append(d)
PCTNOTE = " Colours span the 2nd–98th percentile of hexes; values beyond are drawn at the end colours."
MIX = " A hex mixing several kommuner shows the mean of their values weighted by how many residents of each live in the hex (SCB 1 km population grid, 2025)."
# density from the 1 km grid
dens = [None] * size
for i in range(size):
    if owner[i] >= 0:
        dens[i] = round(cellpop[i] / HEX_KM2, 2)
    elif owner_all[i] >= 0:
        dens[i] = round(xcellpop[i] / HEX_KM2, 2)
dv = [x for x in dens if x is not None and x > 0]
add('density', 'people', 'Population', 'l-people', '👥', 'people / km²', 'float', 'log', 'neutral', dens,
    "Residents per km² of hex (about 260 km²), from SCB's 1 km population grid for 31 December 2025: every populated square is counted in the hex that contains its centre. Water inside a hex counts toward its area, so lakeshore and coastal hexes read a little low." + PCTNOTE,
    'scb_grid', ramp=RAMPS['seq'], domain=[max(0.1, round(float(np.percentile(dv, 2)), 2)), round(float(np.percentile(dv, 98)), 1)])
add('age', 'people', 'Mean age', 'l-age', '🎂', 'years', 'years', 'linear', 'neutral', lens_values('median_age', digits=1),
    "Mean age of residents, 2025 (SCB TAB637). SCB publishes the mean, not the median." + MIX + PCTNOTE, 'scb')
add('foreign_born', 'people', 'Born abroad', 'l-foreign-born', '🌍', 'share of residents born outside Sweden', 'pct', 'linear', 'neutral',
    lens_values('foreign_born'), "Share of residents born outside Sweden: 1 − (born in Sweden ÷ all residents), 2025 (SCB TAB6646)." + MIX + PCTNOTE, 'scb')
add('growth', 'people', 'Growth', 'l-growth', '📈', 'population change 2021–2025', 'pct', 'linear', 'good', lens_values('growth'),
    "Population change from 31 Dec 2021 to 31 Dec 2025, on 2025 kommun borders (SCB TAB628)." + MIX + PCTNOTE, 'scb')
add('income', 'prosperity', 'Income', 'l-income', '💵', 'median earned income, SEK / year', 'usd', 'linear', 'good', lens_values('income', digits=0),
    "Median sammanräknad förvärvsinkomst (total earned income: wages, business income, pensions and taxable benefits, before tax) of residents aged 20+ who lived in Sweden all year, 2024 (SCB TAB3554). It is per person, not per household, so it is not comparable with U.S. household income." + MIX + PCTNOTE, 'scb')
add('home', 'prosperity', 'House prices', 'l-home', '🏡', 'mean price of a house sold, SEK', 'usd', 'log', 'neutral', lens_values('home_value', digits=-3),
    "Mean purchase price (köpeskilling) of permanent detached and terraced houses (småhus) sold in 2025, by kommun; kommuner with fewer than 10 sales are blank (SCB TAB1169, from Lantmäteriet's property register). Flats (bostadsrätter) are not included: SCB does not publish their prices by kommun." + MIX, 'scb')
add('rent', 'prosperity', 'Rents', 'l-rental', '🔑', 'median annual rent per m², SEK', 'usd', 'linear', 'neutral', lens_values('rent_m2', digits=0),
    "Median annual rent per square metre in rental flats (hyresrätter), latest year, by kommun (SCB TAB4590, Hyror i bostadslägenheter). Swedish rents are negotiated (bruksvärdessystemet), so they vary less than prices." + MIX, 'scb')
add('poverty', 'prosperity', 'Low income', 'l-poverty', '📉', 'share with low economic standard', 'pct', 'linear', 'bad', lens_values('poverty'),
    "Share of people with low economic standard: household disposable income per consumption unit below 60% of the national median, 2024 (SCB TAB6685). This is the EU at-risk-of-poverty measure, a relative line, unlike the U.S. absolute poverty threshold." + MIX + PCTNOTE, 'scb')
add('unemployment', 'prosperity', 'Unemployment', 'l-unemployment', '😐', 'unemployed ÷ labour force, 16–65', 'pct', 'linear', 'bad', lens_values('unemployment'),
    "Unemployed as a share of the labour force aged 16–65, annual average 2025, preliminary register statistics (SCB BAS, TAB5655)." + MIX + PCTNOTE, 'scb')
add('gdp_pc', 'prosperity', 'BRP per resident', 'l-gdp', '💰', 'gross regional product per resident, SEK', 'usd', 'log', 'neutral', lens_values('gdp_per_capita', digits=0),
    "Gross regional product (BRP) 2024 divided by the 2025 population (SCB TAB3143). BRP is counted where the work is done, so commuter suburbs read low and job centres high." + MIX + PCTNOTE, 'scb')
add('bachelors', 'knowledge', 'Degrees', 'l-degrees', '🎓', 'adults 25–65 with 3+ years of post-secondary education', 'pct', 'linear', 'good', lens_values('bachelors'),
    "Share of residents aged 25–65 whose highest education is post-secondary of three years or more (SUN 2020 level 6+), of those with known education, 2025 (SCB TAB6534)." + MIX + PCTNOTE, 'scb')
add('homeownership', 'life', 'Own house', 'l-homeownership', '🔑', 'residents living in an owner-occupied house (äganderätt)', 'pct', 'linear', 'neutral', lens_values('homeownership'),
    "Share of residents living in a dwelling held with äganderätt (mostly owner-occupied detached and terraced houses), 2025 (SCB TAB6253)." + MIX + PCTNOTE, 'scb')
add('condo', 'life', 'Bostadsrätt', 'l-home', '🏢', 'residents living in a bostadsrätt (co-op flat)', 'pct', 'linear', 'neutral', lens_values('condo'),
    "Share of residents living in a bostadsrätt, the Swedish co-operative form of owning a flat, 2025 (SCB TAB6253). Three small kommuner have no published figure." + MIX + PCTNOTE, 'scb')
add('rental', 'life', 'Renters', 'l-rental', '🗝️', 'residents living in a hyresrätt (rental)', 'pct', 'linear', 'neutral', lens_values('rental'),
    "Share of residents living in a rental dwelling (hyresrätt), 2025 (SCB TAB6253)." + MIX + PCTNOTE, 'scb')
# election 2026
add('turnout', 'election', 'Turnout', 'l-turnout', '🗳️', 'turnout, Riksdag election 2026', 'pct', 'linear', 'good', lens_values('turnout'),
    "Voter turnout in the 2026 Riksdag election by kommun (SCB TAB2707)." + MIX + PCTNOTE, 'scb_val')
# largest party: by summing each kommun's votes weighted by its residents in the hex
cats = [{"id": p, "name": n, "color": col} for p, n, col in PARTIES]
lp = [None] * size
for i in range(size):
    if owner[i] < 0: continue
    if is_x(i): continue
    mix, _ = cell_mix(i); acc = Counter()
    for k, wt in mix.items():
        for p, _, _ in PARTIES:
            v = KM[kcodes[k]].get('vote_' + p)
            if v is not None: acc[p] += wt * v
    if acc: lp[i] = [p for p, _, _ in PARTIES].index(max(acc, key=acc.get))
lenses.append({"id": "largest_party", "group": "election", "name": "Largest party", "icon": "l-party", "emoji": "🏛️",
               "unit": "party with the most votes, Riksdag 2026", "format": "category", "scale": "linear", "domain": [0, len(cats) - 1],
               "ramp": [c['color'] for c in cats], "categories": cats, "higher_is": "neutral", "source": "scb_val",
               "description": "The party with the largest share of valid votes in the 2026 Riksdag election (SCB TAB2706). For a hex spanning several kommuner, each party's kommun shares are averaged with the residents-in-hex weights first." ,
               "note": "Largest party only: it says nothing about majorities or which parties govern.", "values": lp})
for p, n, col in PARTIES:
    vals = lens_values('vote_' + p)
    ramp = ["#1d1d24", "#34343c"] + [col] * 0
    # a light-to-party-colour ramp
    def mix_hex(a, b, t):
        a = [int(a[i:i+2], 16) for i in (1, 3, 5)]; b = [int(b[i:i+2], 16) for i in (1, 3, 5)]
        return '#' + ''.join(f'{round(x + (y - x) * t):02x}' for x, y in zip(a, b))
    ramp = [mix_hex('#1a1d26', col, t) for t in (0.05, 0.25, 0.45, 0.65, 0.85, 1.0)]
    add('vote_' + p.lower(), 'election', n, 'l-party', '🗳️', f'share of valid votes, {n}, Riksdag 2026', 'pct', 'linear', 'neutral', vals,
        f"{n}'s share of valid votes in the 2026 Riksdag election, by kommun (SCB TAB2706)." + MIX + PCTNOTE, 'scb_val', ramp=ramp)
# land
pct_ = w['pct']
landv = lambda key: [round(pct_[key][i] / 100, 3) if owner_all[i] >= 0 else None for i in range(size)]
add('forest', 'land', 'Forest', 'l-forest', '🌲', 'share of land', 'pct', 'linear', 'neutral', landv('forest'),
    "Share of the hex's land sample points that ESA WorldCover 2021 classes as tree cover.", 'worldcover', ramp=RAMPS['forest'], domain=[0, 1])
farm = [round((pct_['crop'][i] + pct_['grass'][i]) / 100, 3) if owner_all[i] >= 0 else None for i in range(size)]
add('farmland', 'land', 'Open land', 'l-farmland', '🌾', 'share of land', 'pct', 'linear', 'neutral', farm,
    "Share of land sample points classed as cropland or grassland by ESA WorldCover 2021. In Sweden most 'grassland' is ley and pasture on farms, so the two are shown together.", 'worldcover', domain=[0, round(max(x for x in farm if x is not None), 2)])
dev = landv('developed')
add('developed', 'land', 'Built-up', 'l-developed', '🏙️', 'share of land', 'pct', 'linear', 'neutral', dev,
    "Share of land sample points classed as built-up by ESA WorldCover 2021 (10 m buildings, roads and paved surfaces, sampled at about 320 m).", 'worldcover', domain=[0, round(max(x for x in dev if x is not None), 2)])
exec(open('/tmp/se/build/extra_lenses.py').read())
exec(open('/tmp/se/build/nordic_lenses.py').read())
groups = [{"id": "people", "name": "People"}, {"id": "prosperity", "name": "Prosperity"}, {"id": "knowledge", "name": "Knowledge"},
          {"id": "life", "name": "Daily life"}, {"id": "election", "name": "Elections"}, {"id": "faith", "name": "Faith"},
          {"id": "hazards", "name": "Hazards"}, {"id": "energy", "name": "Energy & climate"}, {"id": "land", "name": "Land"}]
W('lenses', {"vintage": "SCB 2025 (kommuner)", "groups": groups, "lenses": lenses})
print('lenses', [l['id'] for l in lenses])
pickle.dump(dict(KM=KM, cellpop=cellpop, cities=cities, cellmix={i: cell_mix(i)[0] for i in range(size) if owner_all[i] >= 0}, kcodes_all=kcodes_all, owner_all=owner_all, county_all=county_all, xcellpop=xcellpop, NAMES=NAMES, LAN_ABBR=LAN_ABBR, LAN_SHORT=LAN_SHORT, LAN_NAME=LAN_NAME, K=K, J=J, KOL_YEAR=KOL_YEAR, states=states_out), open('/tmp/se/cache/data_mid.pkl', 'wb'))

# ---------------- world.json ----------------
U, Hh, Mm, Pk = w['thresholds']
WATER_TABLE = [
 {"id": 0, "name": "Land", "rule": "At least half of the hex's ~73 sample points (a 2 km lattice) are land in ESA WorldCover 2021 (any class but water); Swedish if most land points fall inside SCB's 2025 kommun outlines, foreign (Norway, Finland, Denmark…) if most fall inside Natural Earth country outlines."},
 {"id": 1, "name": "Ocean", "color": "#1b4266", "rule": "Sea deeper than 50 m and not next to land."},
 {"id": 2, "name": "Coast", "color": "#2d6d97", "rule": "Sea next to a land hex, or shallower than 50 m (mean depth of the hex's sea samples, AWS Terrain Tiles bathymetry from ETOPO1/GEBCO). The Baltic is shallow, so much of it reads as coast."},
 {"id": 3, "name": "Lake", "color": "#3a80b0", "rule": "Water hex whose water samples are mostly inland: inside Natural Earth's land outline or on a water surface above 2 m in the Copernicus DEM (Vänern 44 m, Vättern 88 m)."}]
RELIEF_TABLE = [
 {"id": 0, "name": "Flat", "rule": f"Elevation standard deviation of the hex's land samples under {U} m."},
 {"id": 1, "name": "Hills", "rule": f"Standard deviation ≥ {U} m."},
 {"id": 2, "name": "Mountains", "rule": f"Standard deviation ≥ {Hh} m, or mean elevation ≥ {Mm} m."},
 {"id": 3, "name": "Peaks", "rule": f"Mean elevation ≥ {Pk} m: the high fjäll, above the tree line."}]
COVER = [
 (3, "forest_mixed", "Forest", "#43703f", [10], "Tree cover (WorldCover 10) is the largest group. WorldCover does not tell conifer from broadleaf, so all forest is drawn as one type."),
 (4, "scrub", "Heath & tundra", "#a99a74", [20, 100], "Shrubland (20) plus moss & lichen (100) is the largest group: the fjäll heath of the mountains."),
 (5, "grassland", "Grassland & ley", "#a9b35a", [30], "Grassland (30) is the largest group. In Sweden most of it is ley and pasture on farms."),
 (7, "cropland", "Cropland", "#c2b84e", [40], "Cropland (40) is the largest group."),
 (8, "wetland", "Wetland", "#4f8a6e", [90, 95], "Herbaceous wetland (90) is the largest group: the mires (myrar) of the north."),
 (9, "urban", "Urban", "#8a8378", [50], f"Built-up (50) is ≥ {w['URBAN_MIN_PCT']}% of the hex's land points, whatever else is there. WorldCover's built-up class is buildings and pavement only (10 m), so the threshold is lower than for U.S. NLCD."),
 (10, "barren", "Bare rock", "#bfae95", [60], "Bare / sparse vegetation (60) is the largest group."),
 (11, "ice", "Snow & glaciers", "#e8eef2", [70], "Snow and ice (70) is the largest group.")]
cover_table = [{"id": 0, "key": "none", "name": "None", "rule": "Water or foreign land."}] + [
    {"id": c, "key": k, "name": n, "color": col, "worldcover": codes, "rule": r} for c, k, n, col, codes, r in COVER]
world = {"version": 2, "grid": {"radius": R, "cols": cols, "rows": rows}, "width": round(m['width'], 1), "height": round(m['height'], 1),
         "margin": m['MARGIN'], "owner": owner_all, "county": county_all, "elev": w['elev'], "elev_max": w['elev_max'], "water": w['water'],
         "relief": w['relief'], "cover": w['cover'], "pct": w['pct'],
         "tables": {"water": WATER_TABLE, "relief": RELIEF_TABLE, "cover": cover_table,
                    "notes": {"water": "Water and land come from ESA WorldCover 2021 sampled on a 2 km lattice (about 73 points per hex).",
                              "relief": "From Copernicus GLO-90 DEM samples on the same 2 km lattice; water samples are left out. A hex whose lower 60% of samples is flat lowland is eased one class (valley floors).",
                              "cover": "From ESA WorldCover 2021 v200, read at about 320 m and sampled on a 2 km lattice. Shares are of land points, rounded to whole percent. WorldCover has no pasture class, so pasture is 0 and farm grassland is under grassland."}},
         "states": [{"fips": l, "abbr": LAN_ABBR[l], "name": LAN_SHORT[l], "country": "SE"} for l in lcodes] + [{"fips": l, "abbr": ABBR_X[l], "name": _names_x[l], "country": l[:2]} for l in lcodes_x],
         "counties": [{"geoid": k, "name": NAMES[k]} for k in kcodes] + [{"geoid": k, "name": _names_x[k]} for k in kcodes_x], "rivers": []}
W('world', world)
print('world written')

# ---------------- counties.json (kommuner) ----------------
CF = [("geoid", "Code", "text", None, "neutral", "scb", "4-digit kommun code."),
      ("name", "Kommun", "text", None, "neutral", "scb", "Kommun (municipality) name."),
      ("state", "Län", "text", None, "neutral", "scb", "County letter code (länsbokstav)."),
      ("population", "Population", "int", "people", "neutral", "scb", "Residents on 31 Dec 2025 (SCB TAB628)."),
      ("land_km2", "Land area", "km2", "km²", "neutral", "scb", "Land area, km² (SCB TAB628)."),
      ("density", "Density", "float", "people / km²", "neutral", "scb", "Population ÷ land area."),
      ("country", "Country", "text", None, "neutral", "scb", "SE Sweden, NO Norway, FI Finland, DK Denmark."),
      ("eq_income", "Income per consumption unit", "usd", "€ / year", "good", "scb", "Median household disposable income per consumption unit, 2024, in euros at the 2024 average rate (SCB TAB1121; StatFin 14ww; DST IFOR22; Norway estimated from SSB 06944 and 09557)."),
      ("gini", "Gini", "float", "0–1", "bad", "scb", "Gini coefficient of disposable income per consumption unit, 2024 (SCB TAB1121; SSB 09114; StatFin 14ww; DST IFOR41)."),
      ("income", "Earned income (SE)", "usd", "€ / year", "good", "scb", "Sweden only: median total earned income, residents 20+, 2024 (SCB TAB3554)."),
      ("poverty", "Low income", "pct", None, "bad", "scb", "Share with low economic standard (<60% of national median), 2024 (SCB TAB6685)."),
      ("home_value", "House price", "usd", "€, mean sale", "neutral", "scb", "Mean purchase price of permanent detached and terraced houses (småhus) sold in 2025, where at least 10 were sold (SCB TAB1169)."),
      ("home_sales", "Houses sold", "int", "2025", "neutral", "scb", "Permanent småhus sold in 2025 (SCB TAB1169)."),
      ("rent_m2", "Rent per m²", "usd", "€ / m² / year", "neutral", "scb", "Median annual rent per square metre in rental flats, latest year (SCB TAB4590)."),
      ("median_age", "Mean age", "years", "years", "neutral", "scb", "Mean age, 2025 (SCB TAB637)."),
      ("foreign_born", "Born abroad", "pct", None, "neutral", "scb", "Share born outside Sweden, 2025 (SCB TAB6646)."),
      ("bachelors", "Degrees", "pct", None, "good", "scb", "Share of 25–65-year-olds with 3+ years of post-secondary education, 2025 (SCB TAB6534)."),
      ("unemployment", "Unemployment", "pct", None, "bad", "scb", "Unemployed ÷ labour force 16–65, 2025 (SCB TAB5655)."),
      ("homeownership", "Own house", "pct", None, "neutral", "scb", "Residents in äganderätt dwellings, 2025 (SCB TAB6253)."),
      ("condo", "Bostadsrätt", "pct", None, "neutral", "scb", "Residents in bostadsrätt dwellings, 2025 (SCB TAB6253)."),
      ("rental", "Renters", "pct", None, "neutral", "scb", "Residents in rental dwellings, 2025 (SCB TAB6253)."),
      ("gdp_per_capita", "BRP / resident", "usd", "€", "neutral", "scb", "Gross regional product ÷ population, euros. Sweden: SCB TAB3143 (2024). Norway, Finland, Denmark: regional GDP (Eurostat NUTS 3; SSB 09391 mainland value added for Norway, 2023) shared out by jobs at the workplace (estimate)."),
      ("growth", "Growth", "pct", None, "good", "scb", "Population change 2021–2025 (SCB TAB628)."),
      ("turnout", "Turnout", "pct", None, "good", "scb_val", "Riksdag election 2026 turnout (SCB TAB2707)."),
      ] + [("vote_" + p, n, "pct", None, "neutral", "scb_val", f"{n}, share of valid votes, Riksdag 2026 (SCB TAB2706).") for p, n, _ in PARTIES] + [
      ("largest_party", "Largest party", "text", None, "neutral", "scb_val", "Party with the most votes, Riksdag 2026."),
      ("forest", "Forest", "pct", None, "neutral", "worldcover", "Mean forest share of the kommun's hexes."),
      ("crop", "Cropland", "pct", None, "neutral", "worldcover", "Mean cropland share of the kommun's hexes."),
      ("developed", "Built-up", "pct", None, "neutral", "worldcover", "Mean built-up share of the kommun's hexes."),
      ("elder", "Aged 65+", "pct", None, "neutral", "scb", "Share aged 65+, 2025 (SCB TAB5557)."),
      ("tax_rate", "Income tax", "pct", None, "neutral", "scb", "Kommunal + regional income-tax rate 2026 (SCB TAB2017)."),
      ("welfare_cost", "Social assistance", "usd", "€ / resident", "bad", "kolada", "Ekonomiskt bistånd, euros per resident (Kolada N31001)."),
      ("new_firms", "New firms", "float", "per 1,000 aged 16–64", "good", "kolada", "Newly started firms (Kolada N00999)."),
      ("gigabit", "Gigabit", "pct", None, "good", "kolada", "Households with ≥1 Gbit/s broadband available (Kolada N07918)."),
      ("merit", "School grades", "float", "merit points", "good", "kolada", "Mean year-9 merit rating (Kolada N15507)."),
      ("school_eligible", "Year 9 eligible", "pct", None, "good", "kolada", "Year-9 pupils eligible for upper-secondary vocational programmes (Kolada N15428)."),
      ("library_loans", "Library loans", "float", "per resident", "good", "kolada", "Public library loans per resident (Kolada N09801)."),
      ("out_commute", "Out-commuters", "pct", None, "neutral", "scb", "Employed residents working in another kommun, 2025 (SCB TAB1828)."),
      ("in_commute", "In-commuters", "pct", None, "neutral", "scb", "Share of the kommun's workers who live elsewhere, 2025 (SCB TAB1828)."),
      ("cars_pc", "Cars", "float", "per 1,000", "neutral", "scb", "Cars in use per 1,000 residents, 2025 (SCB TAB3276)."),
      ("ev_share", "Electric cars", "pct", None, "good", "kolada", "Battery-electric share of cars in use (Kolada N07945)."),
      ("fritidshus_pc", "Summer cottages", "float", "per 1,000", "neutral", "scb", "Holiday homes per 1,000 residents, 2025 (SCB TAB825)."),
      ("life", "Life expectancy", "years", "years", "good", "scb", "Life expectancy at birth 2021–2025, mean of men and women (SCB TAB4394)."),
      ("good_health", "Good health", "pct", None, "good", "kolada", "Self-rated good health (Kolada U01405)."),
      ("obesity", "Obesity", "pct", None, "bad", "kolada", "Residents with obesity (Kolada U01411)."),
      ("ohalsotal", "Sick days", "float", "days", "bad", "kolada", "Ohälsotal (Kolada N00957)."),
      ("elder_alone", "65+ living alone", "pct", None, "bad", "kolada", "Kolada N01726."),
      ("crime", "Reported crime", "float", "per 100,000", "bad", "kolada", "Kolada N07540."),
      ("violent_crime", "Violent crime", "float", "per 100,000", "bad", "kolada", "Kolada N07403."),
      ("safety_index", "Safety index", "float", "index", "good", "kolada", "Kolada N00301, Trygghet och säkerhet – kommunindex."),
      ("trust_riksdag", "Trust in MPs", "pct", None, "good", "kolada", "Medborgarundersökningen: trust in Riksdag politicians (Kolada N00665; 2025 participants only)."),
      ("culture_cost", "Culture budget", "usd", "€ / resident", "neutral", "kolada", "Kolada N09022, euros."),
      ("church", "Church of Sweden", "pct", None, "neutral", "svk", "Svenska kyrkan members ÷ residents, 31 Dec 2021."),
      ("top_origin", "Top birth country abroad", "text", None, "neutral", "scb", "Most common foreign birth country, 2025 (SCB TAB6646)."),
      ("hazard_calls", "Storm/flood/slide call-outs", "int", "2005–2025", "bad", "mcf", "Rescue-service call-outs to storm damage, river floods and landslides, 2005–2025 (MCF B11)."),
      ("burnt_ha", "Wildfire area", "float", "ha, 1998–2025", "bad", "mcf", "Area burnt in forest and land fires, 1998–2025 (MCF B53)."),
      ("building_fires", "House fires", "float", "per 1,000", "bad", "kolada", "Kolada N07415."),
      ("el_mwh_pc", "Power output", "float", "MWh / resident", "neutral", "scb", "Electricity generated 2024 per resident (SCB TAB3451)."),
      ("el_wind_share", "Wind share", "pct", None, "neutral", "scb", "Wind share of generation 2024 (SCB TAB3451)."),
      ("ghg_pc", "Emissions", "float", "t CO2e / resident", "bad", "kolada", "Kolada N00401."),
      ("protected", "Protected nature", "pct", None, "good", "scb", "Protected share of land (SCB TAB6828)."),
      ("organic", "Organic farmland", "pct", None, "good", "kolada", "Kolada N00403."),
      ("cbsa", "City", "text", None, "neutral", "scb", "cities.json id (the kommun itself)."),
      ("cell", "Cell", "int", None, "neutral", "scb", "A representative land hex.")]
city_by = {c['id']: c for c in cities}
rows_ = []
_cells_of = defaultdict(list)
for i in range(size):
    if owner_all[i] >= 0:
        for kk in (cell_mix(i)[0] or {}): _cells_of[kk].append(i)
for ki, k in enumerate(kcodes_all):
    mm = KM[k]
    cells = _cells_of.get(kidx_all[k], [])
    def landmean(key):
        tot = wsum = 0
        for i in cells:
            wt = cell_mix(i)[0][kidx_all[k]]; tot += wt * w['pct'][key][i] / 100; wsum += wt
        return round(tot / wsum, 3) if wsum else None
    row = []
    for key, *_ in CF:
        if key == 'geoid': v = k
        elif key == 'name': v = NAMES[k] if k in NAMES else _names_x[k]
        elif key == 'state': v = LAN_ABBR[k[:2]] if k in NAMES else ABBR_X[lan_of_x[k]]
        elif key == 'country': v = mm.get('country', 'SE')
        elif key in ('forest', 'crop', 'developed'): v = landmean(key)
        elif key == 'cbsa': v = k
        elif key == 'cell': v = city_by[k]['cell']
        else: v = mm.get(key)
        row.append(v)
    rows_.append(row)
_FMAP = {'median_age': 'age', 'gdp_per_capita': 'gdp_pc', 'life': 'life_exp', 'crop': 'farmland'}
_cfields = []
for _j, f in enumerate(CF):
    d = dict(zip(["key", "label", "format", "unit", "higher_is", "source", "description"], f))
    _abroad = sum(1 for r in rows_ if r[_j] is not None and str(r[0])[:2] in ('NO', 'FI', 'DK'))
    _ak = _FMAP.get(d['key'], d['key'])
    if _ak in ABROAD and d['key'] not in ('eq_income', 'gini'): d['description'] = (d['description'] or '') + ' ' + ABROAD[_ak]
    elif _abroad == 0 and d['key'] not in ('geoid', 'name', 'state', 'cell', 'cbsa') and not (d['description'] or '').startswith('Sweden only'):
        d['description'] = 'Sweden only (no comparable municipal series found for Norway, Finland or Denmark): ' + (d['description'] or '')
        d['only'] = 'SE'
    if d['key'] == 'church': d['label'] = 'Folk church'
    _cfields.append(d)
W('counties', {"vintage": "SCB, SSB, Statistics Finland, Statistics Denmark (2025)", "fields": _cfields,
               "columns": [f[0] for f in CF], "rows": rows_})
print('counties written')
