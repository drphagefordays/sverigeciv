# Executed inside data.py right after KM is built: adds sector metrics to KM[code] for kommuner, län ('XX') and riket ('00').
import re as _re
RAW = '/tmp/se/raw/'

def _sections(path):
    out, cur = {}, None
    for line in open(path, encoding='utf-8').read().split('\n'):
        if line.startswith('#'):
            cur = line[1:].split(' ')[0]; out[cur] = []; continue
        if cur and line.strip(): out[cur].append(line)
    return out
S2 = _sections(RAW + 'scb2.txt')
def _rows(name):
    hdr = S2[name][0].split('|')
    return hdr, [l.split('|') for l in S2[name][1:]]

ALL = list(KM.keys())   # kommun codes (+ '00' and län codes where metrics() was run)
def _put(code, key, val):
    if code in KM: KM[code][key] = val
def _f(v):
    try: return float(v)
    except (TypeError, ValueError): return None
POP = {c: _f(K[c]['pop25']) for c in K}

# --- taxes: total municipal + regional income-tax rate 2026 (TAB2017) ---
_, rows_ = _rows('tax')
for reg, cc, v in rows_:
    if cc == 'OE0101D1': _put(reg, 'tax_rate', round(_f(v) / 100, 4))
    if cc == 'OE0101D2': _put(reg, 'tax_kommun', round(_f(v) / 100, 4))
# --- fritidshus (holiday homes) per 1000 residents, 2025 (TAB825) ---
_, rows_ = _rows('fritid')
for reg, v in rows_:
    if _f(v) is not None and POP.get(reg):
        _put(reg, 'fritidshus', int(_f(v))); _put(reg, 'fritidshus_pc', round(_f(v) / POP[reg] * 1000, 1))
# --- life expectancy at birth 2021–2025 by sex (TAB4394) ---
_, rows_ = _rows('life')
_le = defaultdict(dict)
for reg, sex, v in rows_: _le[reg][sex] = _f(v)
for reg, d in _le.items():
    if d.get('1') and d.get('2'):
        _put(reg, 'life_m', d['1']); _put(reg, 'life_f', d['2']); _put(reg, 'life', round((d['1'] + d['2']) / 2, 2))
# --- electricity production 2024 by type, MWh (TAB3451) ---
EL_TYPES = {'4.1': 'hydro', '4.2': 'wind', '4.3+4.4': 'nuclear_condensing', '4.5+4.6': 'chp', '4.7': 'solar', 'Totalt': 'total'}
_, rows_ = _rows('el')
_el = defaultdict(dict)
for reg, t, v in rows_:
    if t in EL_TYPES: _el[reg][EL_TYPES[t]] = _f(v)
for reg, d in _el.items():
    _put(reg, 'el', d)
    tot = d.get('total')
    if tot is not None and POP.get(reg):
        _put(reg, 'el_mwh_pc', round(tot / POP[reg], 2))
        _put(reg, 'el_wind_share', round((d.get('wind') or 0) / tot, 4) if tot > 0 else None)
        _put(reg, 'el_hydro_share', round((d.get('hydro') or 0) / tot, 4) if tot > 0 else None)
# --- commuting 2025 (TAB1828): QI in-commuters, QJ out-commuters, QK live and work in kommun ---
_, rows_ = _rows('comm')
_cm = defaultdict(dict)
for reg, cc, v in rows_: _cm[reg][cc] = _f(v)
for reg, d in _cm.items():
    qi, qj, qk = d.get('000000QI'), d.get('000000QJ'), d.get('000000QK')
    if qj is not None and qk:
        _put(reg, 'out_commute', round(qj / (qj + qk), 4))
        _put(reg, 'in_commute', round(qi / (qi + qk), 4) if qi is not None else None)
        _put(reg, 'commute_net', int(qi - qj) if qi is not None else None)
# --- cars in use per 1000 residents, 2025 (TAB3276, Agarkategori 060) ---
_, rows_ = _rows('cars')
for reg, cat, v in rows_:
    if cat == '060': _put(reg, 'cars_pc', _f(v))
    if cat == '000': _put(reg, 'cars', _f(v))
# --- new cars 2025 by fuel (TAB3277): share electric (120) ---
_, rows_ = _rows('newcars')
_nc = defaultdict(dict)
for reg, fuel, v in rows_: _nc[reg][fuel] = _f(v) or 0
for reg, d in _nc.items():
    tot = sum(d.values())
    if tot >= 20: _put(reg, 'ev_new_share', round(d.get('120', 0) / tot, 4))
# --- protected nature, share of land (TAB6828) ---
hdr, rows_ = _rows('prot')
for reg, form, cc, v in rows_:
    if form == 'TOTO' and cc == '000008LR': _put(reg, 'protected', round(_f(v) / 100, 4) if _f(v) is not None else None)
    if form == 'NP' and cc == '000008LR': _put(reg, 'national_park_share', round(_f(v) / 100, 4) if _f(v) is not None else None)
# --- age groups 2025 (TAB5557) ---
hdr = S2['ages'][0].split('|')
for l in S2['ages'][1:]:
    f = l.split('|'); d = dict(zip(hdr, f)); tot = sum(_f(d[k]) for k in hdr[1:])
    _put(f[0], 'ages', {k: int(_f(d[k])) for k in hdr[1:]})
    _put(f[0], 'elder', round(_f(d['elder_65p']) / tot, 4)); _put(f[0], 'children', round(_f(d['child_0_17']) / tot, 4))
# --- birth country groups and top origins 2025 (TAB6646) ---
hdr = S2['nat'][0].split('|')
for l in S2['nat'][1:]:
    d = dict(zip(hdr, l.split('|')))
    tot = _f(d['total'])
    _put(d['code'], 'origins', {'total': int(tot), 'sweden': int(_f(d['sweden'])), 'nordic': int(_f(d['nordic'])), 'eu_other': int(_f(d['eu_other'])),
                                'top': [[d['top1'], int(_f(d['top1n']))], [d['top2'], int(_f(d['top2n']))], [d['top3'], int(_f(d['top3n']))]]})
    _put(d['code'], 'top_origin', d['top1'])
# --- jobs by workplace (TAB3204 XH) ---
hdr, rows_ = _rows('jobswork')
for reg, sni, v in rows_:
    if reg in KM: KM[reg].setdefault('jobs_work', {})[sni] = _f(v)

# --- Kolada KPIs (kommun codes 4 digits; 0000 riket; 00XX län) ---
KOL = json.load(open(RAW + 'kolada.json'))
KOL_META = KOL['meta']
KOLKEY = {'N00957': 'ohalsotal', 'U01405': 'good_health', 'U01411': 'obesity', 'N15428': 'school_eligible', 'N15507': 'merit',
          'N07540': 'crime', 'N07403': 'violent_crime', 'N00401': 'ghg_pc', 'N07918': 'gigabit', 'N09801': 'library_loans',
          'N09022': 'culture_cost', 'N31001': 'welfare_cost', 'N00999': 'new_firms', 'N07415': 'building_fires', 'N07945': 'ev_share',
          'N00403': 'organic', 'N01726': 'elder_alone', 'N85084': 'nature_km', 'N00923': 'k_life_m', 'N00925': 'k_life_f',
          'N00665': 'trust_riksdag', 'N00301': 'safety_index'}
KOL_YEAR = {}
PCT_KPI = {'U01405', 'U01411', 'N15428', 'N07918', 'N07945', 'N00403', 'N01726', 'N00665'}
for l in KOL['data'].split('\n')[1:]:
    f = l.split('|')
    if len(f) < 4 or f[3] == '': continue
    kpi, yr, area, v = f
    code = '00' if area == '0000' else area[2:] if area.startswith('00') else area
    val = float(v) / 100 if kpi in PCT_KPI else float(v)
    _put(code, KOLKEY[kpi], round(val, 4)); KOL_YEAR[kpi] = yr

# --- Svenska kyrkan membership, 31 Dec 2021 (Svenska kyrkan statistics) ---
def _norm(s): return s.lower().replace('-', ' ').strip()
_byname = {_norm(K[c]['name']): c for c in kcodes}
_byname.update({_norm(LAN_NAME[l]): l for l in lcodes})
SVK_MISS = []
for line in open(RAW + 'svk2021_lines.txt', encoding='utf-8').read().split('\n')[1:]:
    m_ = _re.match(r'^(.*?) (kommun|län|Riket)\s+([\d ]+?)\s+(\d+,\d)%\s+(\d+,\d)%', line)
    if not m_: continue
    nm, kind, nums, pct = m_.group(1), m_.group(2), m_.group(3).split(' '), float(m_.group(5).replace(',', '.'))
    best = None
    for i in range(1, len(nums)):
        a, b = int(''.join(nums[:i])), int(''.join(nums[i:]))
        if a and abs(b / a * 100 - pct) < 0.06 and all(len(x) == 3 for x in nums[1:i]) and all(len(x) == 3 for x in nums[i + 1:]): best = (a, b)
    if not best: SVK_MISS.append(line); continue
    if kind == 'län': key = _norm(nm + ' län')
    else:
        key = _norm(nm)
        if key not in _byname and key.endswith('s'): key = key[:-1]
    code = _byname.get(key)
    if code is None and kind == 'kommun':
        SVK_MISS.append(line); continue
    if code: _put(code, 'church', round(best[1] / best[0], 4)); _put(code, 'church_members', best[1])
_n = sum(1 for c in kcodes if KM[c].get('church') is not None)
print('svenska kyrkan matched', _n, 'kommuner; unparsed', len(SVK_MISS), SVK_MISS[:5])

# --- MCF rescue-service statistics: natural-hazard call-outs and wildfire area per kommun ---
MCF = json.load(open(RAW + 'mcf.json'))
def _cube(t):
    x = MCF[t]; arr = np.array([np.nan if v is None else v for v in x['value']], dtype=float).reshape(x['size'])
    return x, arr[0]
_b11, B11 = _cube('B11'); _b53, B53 = _cube('B53')
B11_TYPES = _b11['dims']['konvHandelsetypId']; B11_K = _b11['dims']['kommun']; B11_Y = [int(y) for y in _b11['dims']['ar']]
B53_K = _b53['dims']['kommun']; B53_Y = [int(y) for y in _b53['dims']['ar']]
HAZ_TYPES = {'8': 'storm', '9': 'landslide', '11': 'flood'}
for ki, k in enumerate(B11_K):
    if k not in KM: continue
    hz = {}
    for t, nm in HAZ_TYPES.items():
        ti = B11_TYPES.index(t)
        ys = [yi for yi, y in enumerate(B11_Y) if y >= 2005]
        hz[nm] = int(np.nansum(B11[ti, ki, ys]))
    KM[k]['hazards'] = hz; KM[k]['hazard_calls'] = sum(hz.values())
    KM[k]['building_fire_calls_2025'] = int(np.nan_to_num(B11[B11_TYPES.index('1'), ki, B11_Y.index(2025)]))
for ki, k in enumerate(B53_K):
    if k not in KM: continue
    ha = float(np.nansum(B53[:, ki, :])) / 1e4
    KM[k]['burnt_ha'] = round(ha, 1)
    KM[k]['burnt_share'] = round(ha / 100 / KM[k]['land_km2'], 5) if KM[k].get('land_km2') else None
print('extra metrics added: e.g. Stockholm', {k: KM['0180'].get(k) for k in ['tax_rate', 'fritidshus_pc', 'life', 'out_commute', 'cars_pc', 'church', 'hazard_calls', 'burnt_ha', 'merit']})
