# Executed inside data.py after the Swedish cities: one city per Norwegian, Finnish and Danish municipality.
# Banner at the municipal seat from Wikidata (P36 + P625) when it lies in the municipality, else at the densest
# HRSL square (the main town). Seat names come from Wikidata; Finnish kunnat rarely record a seat, so the kunta name is used.
from pyproj import Transformer as _Tr
from shapely.geometry import Point as _Pt
_to3006 = _Tr.from_crs(4326, 3006, always_xy=True)
_seat = {}
for _l in open('/tmp/nord/raw/wd_seats.txt', encoding='utf-8').read().split('\n'):
    _f = _l.split('|')
    if len(_f) < 4 or not _f[3]: continue
    _k = _f[0] + (_f[1].zfill(4) if _f[0] == 'NO' else _f[1].zfill(3))
    if _k not in _kom_x or _k in _seat: continue
    _lon, _lat = map(float, _f[3][6:-1].split())
    _E, _N = _to3006.transform(_lon, _lat)
    if _kom_x[_k].distance(_Pt(_E, _N)) <= 3000: _seat[_k] = (_f[2], _E, _N)
print('nordic seats from Wikidata', len(_seat), 'of', len(kcodes_x))
_foot_x = defaultdict(list)
for i in range(size):
    if not is_x(i): continue
    mix, _ = cell_mix(i)
    if mix:
        k, wt = max(mix.items(), key=lambda kv: kv[1])
        if wt >= 0.5: _foot_x[k].append(i)
CAPITALS_X = {'NO0301', 'FI091', 'DK101'}
for code in sorted(kcodes_x, key=lambda c: -XM[c]['population']):
    kk = kidx_all[code]
    if code in _seat: sname, E, N = _seat[code]
    else: E, N, _v = xpeak[code]; sname = _names_x[code]
    x, y = to_map(E, N)
    c0 = cell_at(x, y)
    ring = {c0} if c0 >= 0 else set(); frontier = list(ring)
    for _ in range(3):
        nxt = []
        for c in frontier:
            for j in nbs(c):
                if j not in ring: ring.add(j); nxt.append(j)
        frontier = nxt
    def score(j):
        cx_, cy_ = center(j)
        return (j in used, not is_x(j), county_all[j] != kk, math.hypot(cx_ - x, cy_ - y))
    cell = min(ring, key=score) if ring else None
    if cell is not None and not is_x(cell): cell = None
    if cell is None:
        cell = min((j for j in range(size) if is_x(j)), key=lambda j: (center(j)[0] - x) ** 2 + (center(j)[1] - y) ** 2)
        print('nudged', _names_x[code], 'to shared cell', cell)
    used.add(cell)
    e = x_econ(code); km = KM[code]; cc = code[:2]
    fp = sorted(set(_foot_x.get(kk, [])) | {cell})
    cities.append({
        "id": code, "name": _names_x[code], "full": f"{_names_x[code]} {KOMMUN_WORD[cc]} · {x_region_full(lan_of_x[code])}",
        "seat": sname, "seat_population": None, "states": [ABBR_X[lan_of_x[code]]], "metro": True, "capital": code in CAPITALS_X,
        "x": round(x, 1), "y": round(y, 1), "cell": cell, **e, "counties": [code], "footprint": fp,
        "median_age": km['median_age'], "foreign_born": km['foreign_born'], "bachelors": km['bachelors'],
        "poverty": km['poverty'], "land_km2": km['land_km2'], "gini": km['gini'], "church": km['church'], "turnout": km['turnout'],
        "employment_rate": km['employment_rate'], "eq_income_est": km['eq_income_est'],
    })
for c in cities:
    if c['id'] in K and c['id'] in SE_EQ: c['gini'] = SE_EQ[c['id']]['gini']
print('cities incl. Nordic', len(cities), 'dup cells', len(cities) - len(set(c['cell'] for c in cities)))
