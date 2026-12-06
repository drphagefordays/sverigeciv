"""Parse Norwegian (SSB), Finnish (StatFin) and Danish (DST) municipal extracts into per-kommune metrics.

Codes follow nordic_geom: NO + 4-digit kommunenummer, FI + 3-digit kuntanumero, DK + 3-digit kommunekode.
Output: /tmp/nord/xm.pkl with XM[code] = dict of metrics and XE[code] = econ-like dict (jobs etc.).
"""
import re, pickle, statistics, sys
from collections import defaultdict
RAW = '/tmp/nord/raw'

def sections(path, sep='|'):
    out, cur = {}, None
    for line in open(path, encoding='utf-8').read().split('\n'):
        if line.startswith('@@'):
            cur = line[2:].strip(); out[cur] = []; continue
        if cur is None or not line.strip(): continue
        if line.startswith('#'): continue
        f = line.split(sep)
        if f[0] in ('OMRÅDE', 'DECILGR', 'BOPOMR'): continue
        out[cur].append(f)
    return out

def fnum(v):
    try: return float(v)
    except (TypeError, ValueError): return None

def median_from_ages(counts):
    """counts: list of (age_int, n). Median age with linear interpolation inside the single-year band."""
    counts = sorted(counts); tot = sum(n for _, n in counts)
    if not tot: return None
    half, cum = tot / 2, 0
    for a, n in counts:
        if cum + n >= half:
            return round(a + (half - cum) / n, 1) if n else float(a)
        cum += n
    return None

# Mapping of each country's industry codes to the Swedish IND keys used by data.py
IND_KEYS = ['agriculture', 'mining_manufacturing', 'energy', 'construction', 'trade', 'transportation', 'accommodation', 'information',
            'finance', 'real_estate', 'professional', 'public_admin', 'education', 'health', 'arts', 'unknown']
NACE_SECTION = {'A': 'agriculture', 'B': 'mining_manufacturing', 'C': 'mining_manufacturing', 'D': 'energy', 'E': 'energy', 'F': 'construction',
                'G': 'trade', 'H': 'transportation', 'I': 'accommodation', 'J': 'information', 'K': 'finance', 'L': 'real_estate',
                'M': 'professional', 'N': 'professional', 'O': 'public_admin', 'P': 'education', 'Q': 'health', 'R': 'arts', 'S': 'arts',
                'T': 'arts', 'U': 'arts', 'X': 'unknown'}
NO_NACE = {'01-03': 'agriculture', '05-09': 'mining_manufacturing', '10-33': 'mining_manufacturing', '35-39': 'energy', '41-43': 'construction',
           '45-47': 'trade', '49-53': 'transportation', '55-56': 'accommodation', '58-63': 'information', '64-66': 'finance',
           '68-75': 'professional',  # SSB publishes real estate (L) together with M; counted as professional, real_estate left empty
           '77-82': 'professional', '84': 'public_admin', '85': 'education', '86-88': 'health', '90-99': 'arts', '00': 'unknown'}

XM = defaultdict(dict); XE = defaultdict(lambda: {'jobs': {k: 0 for k in IND_KEYS}})
NAT = {}  # national figures per country

# ------------------------------------------------------------------ Norway
no = sections(f'{RAW}/no_ssb.txt')
okc = lambda c: re.fullmatch(r'\d{4}', c) and not c.startswith(('21', '22', '23')) and not c.endswith('99') and c != '9999'
pop = defaultdict(dict)
for c, y, v in no['pop']:
    if fnum(v): pop[c][int(y)] = int(float(v))
# old-code history (2020-2023) matched to the 2024 codes by name, see no_old.txt
old = {}; newn = {}; sec = None
for line in open(f'{RAW}/no_old.txt', encoding='utf-8').read().split('\n'):
    if line.startswith('@@'): sec = line[2:]; continue
    f = line.split('|')
    if sec == 'NOOLD' and len(f) == 6: old.setdefault(f[1], []).append((f[0], [int(x) for x in f[2:]]))
    elif sec == 'NONEW' and len(f) >= 2: newn[f[0]] = f[1]
for c in list(pop):
    if not okc(c) or 2026 not in pop[c]: continue
    if pop[c].get(2021): continue
    n = newn.get(c)
    if n in old and len(old[n]) == 1:
        for y, v in zip(range(2020, 2024), old[n][0][1]): pop[c][y] = v
# Ålesund (1508) and Haram (1580) were one kommune (1507) until 2024: split history by 2024 shares
if '1508' in pop and '1580' in pop and 'Ålesund' in old:
    hist = [v for oc, v in old['Ålesund'] if oc == '1507'][0]
    s8 = pop['1508'][2024] / (pop['1508'][2024] + pop['1580'][2024])
    for y, v in zip(range(2020, 2024), hist):
        pop['1508'][y] = round(v * s8); pop['1580'][y] = v - round(v * s8)
NOMERGE = {'1508', '1580'}
ages = defaultdict(list)
for c, a, v in no['age']:
    if fnum(v) is not None: ages[c].append((int(a.rstrip('+')), int(float(v))))
inn = {c: float(v) for c, v in no['inn'] if fnum(v) is not None}
inc_gross = {c: float(v) for c, v in no['inc'] if fnum(v) is not None}
edu = defaultdict(dict)
for c, lv, v in no['edu']:
    if fnum(v) is not None: edu[c][lv] = float(v)
jobs = defaultdict(lambda: defaultdict(int)); emp_tot = {}
for c, g, v in no['job']:
    if fnum(v) is None: continue
    if g == '00-99': emp_tot[c] = int(float(v))
    elif g in NO_NACE: jobs[c][NO_NACE[g]] += int(float(v))
for c in pop:
    if not okc(c) or 2026 not in pop[c]: continue
    k = 'NO' + c; p = pop[c]
    # year Y in pop_series = 31 Dec Y (SSB counts 1 Jan Y+1)
    ps = {str(y): p.get(y + 1) for y in range(2020, 2026)}
    if c in NOMERGE:
        a = sum(pop[x].get(2022, 0) for x in NOMERGE); b = sum(pop[x][2026] for x in NOMERGE)
        g = round(b / a - 1, 4) if a else None
    else:
        g = round(p[2026] / p[2022] - 1, 4) if p.get(2022) else None
    e = edu.get(c, {})
    known = sum(e.get(x, 0) for x in ('01', '02a', '11', '03a', '04a'))
    XM[k].update(population=p[2026], pop_series=ps, growth=g, median_age=median_from_ages(ages.get(c, [])),
                 elder=round(sum(n for a, n in ages[c] if a >= 65) / sum(n for _, n in ages[c]), 4) if ages.get(c) else None,
                 foreign_born=round(inn[c] / p[2026], 4) if c in inn else None,
                 income_local=inc_gross.get(c),
                 bachelors=round((e.get('03a', 0) + e.get('04a', 0)) / known, 4) if known else None,
                 post_secondary=round((e.get('03a', 0) + e.get('04a', 0) + e.get('11', 0)) / known, 4) if known else None)
    XE[k]['employed'] = emp_tot.get(c)
    for key, n in jobs[c].items(): XE[k]['jobs'][key] = n
    XE[k]['jobs']['real_estate'] = None
NAT['NO'] = dict(population=pop['0'][2026], foreign_born=inn['0'] / pop['0'][2026], income_local=inc_gross['0'],
                 median_age=median_from_ages(ages['0']))

# ------------------------------------------------------------------ Finland
fi = sections(f'{RAW}/fi_statfin.txt')
fkey = defaultdict(lambda: defaultdict(dict))
for c, var, y, v in fi['key']:
    if fnum(v) is not None: fkey[c][var][int(y)] = float(v)
fages = defaultdict(list)
for c, a, v in fi['age']:
    if a != 'SSS' and fnum(v) is not None: fages[c].append((int(a.rstrip('-+')), int(float(v))))
fedu = defaultdict(lambda: defaultdict(float))
for c, ag, lv, v in fi['edu']:
    if fnum(v) is not None: fedu[c][lv] += float(v)
fact = defaultdict(dict)
for c, st, ag, v in fi['act']:
    if fnum(v) is not None: fact[c][(st, ag)] = float(v)
fjobs = defaultdict(lambda: defaultdict(int)); femp = {}
for c, s, v in fi['job']:
    if fnum(v) is None: continue
    if s == 'SSS': femp[c] = int(float(v))
    elif s in NACE_SECTION: fjobs[c][NACE_SECTION[s]] += int(float(v))
for c in fkey:
    if not c.startswith('KU'): continue
    k = 'FI' + c[2:]; d = fkey[c]
    ps = {str(y): int(d['pop'][y]) if y in d['pop'] else None for y in range(2020, 2026)}
    e = fedu[c]; tot = sum(e[x] for x in '3456789')
    a = fact[c]
    lf = a.get(('11+12', '18-64')); un = a.get(('12', '18-64')); em = a.get(('11', '18-64'))
    XM[k].update(population=ps['2025'], pop_series=ps, growth=round(d['pop'][2025] / d['pop'][2021] - 1, 4),
                 median_age=median_from_ages(fages[c]), elder=round(d['p65'][2025] / 100, 4) if 2025 in d['p65'] else None,
                 foreign_born=round(d['fb'][2025] / 100, 4), luth=round(d['luth'][2025] / 100, 4), swedish=round(d['swe'][2025] / 100, 4),
                 bachelors=round((e['6'] + e['7'] + e['8']) / tot, 4) if tot else None,
                 post_secondary=round((e['5'] + e['6'] + e['7'] + e['8']) / tot, 4) if tot else None,
                 unemployment=round(un / lf, 4) if lf else None)
    XE[k]['employed'] = femp.get(c)
    for key, n in fjobs[c].items(): XE[k]['jobs'][key] = n
    XE[k]['jobs']['unknown'] = fjobs[c].get('unknown', 0)
ss = fkey['SSS']
NAT['FI'] = dict(population=int(ss['pop'][2025]), foreign_born=ss['fb'][2025] / 100, median_age=median_from_ages(fages['SSS']),
                 unemployment=fact['SSS'][('12', '18-64')] / fact['SSS'][('11+12', '18-64')])
fin_inc = {c: float(v) for c, v in fi['inc'] if fnum(v) is not None}
for c, v in fin_inc.items():
    if c.startswith('KU'): XM['FI' + c[2:]]['income_local'] = v

# ------------------------------------------------------------------ Denmark
dk = sections(f'{RAW}/dk_dst.txt', sep=';')
dpop = defaultdict(dict)
for c, t, v in dk['pop']:
    if fnum(v) is not None: dpop[c][int(t[:4])] = int(float(v))
dages = defaultdict(list)
for c, a, t, v in dk['age']:
    if a != 'IALT' and fnum(v) is not None: dages[c].append((int(a), int(float(v))))
dher = defaultdict(dict)
for c, h, t, v in dk['her']:
    if fnum(v) is not None: dher[c][h] = float(v)
dinc = {}
for d_, c, t, v in dk['inc']:
    if t == '2024' and fnum(v) is not None: dinc[c] = float(v)
dedu = defaultdict(lambda: defaultdict(float))
for c, h, ag, t, v in dk['edu']:
    if fnum(v) is not None: dedu[c][h] += float(v)
djobs = defaultdict(lambda: defaultdict(int)); demp = {}
for c, b, t, v in dk['job']:
    if fnum(v) is None: continue
    if b == 'TOT': demp[c] = int(float(v)); continue
    sec_ = b[0]
    if b in ('A', 'B', 'D', 'E', 'F', 'G', 'H', 'I', 'K', 'L', 'N', 'O', 'P', 'R', 'S', 'X') or len(b) == 2:
        djobs[c][NACE_SECTION[sec_]] += int(float(v))
dune = defaultdict(list)
for c, t, v in dk['une']:
    if fnum(v) is not None: dune[c].append(float(v))
dras = defaultdict(dict)
for c, ag, bf, t, v in dk['ras']:
    if fnum(v) is not None: dras[c][bf] = float(v)
for c in dpop:
    if c == '000' or len(c) != 3 or int(c) < 100 or c == '411': continue
    if 2026 not in dpop[c]: continue
    k = 'DK' + c; p = dpop[c]
    ps = {str(y): p.get(y + 1) for y in range(2020, 2026)}
    e = dedu[c]; tot = e.get('TOT') or sum(v for h, v in e.items() if h != 'TOT')
    known = tot - e.get('H90', 0)
    XM[k].update(population=p[2026], pop_series=ps, growth=round(p[2026] / p[2022] - 1, 4) if p.get(2022) else None,
                 median_age=median_from_ages(dages[c]),
                 elder=round(sum(n for a, n in dages[c] if a >= 65) / sum(n for _, n in dages[c]), 4),
                 foreign_born=round((dher[c].get('24', 0) + dher[c].get('25', 0)) / dher[c]['TOT'], 4) if dher[c].get('TOT') else None,
                 bachelors=round((e['H50'] + e['H60'] + e['H70'] + e['H80']) / known, 4) if known else None,
                 post_secondary=round((e['H40'] + e['H50'] + e['H60'] + e['H70'] + e['H80']) / known, 4) if known else None,
                 unemployment=round(statistics.mean(dune[c]) / 100, 4) if dune.get(c) else None,
                 employment_rate=round(dras[c]['BFK'] / 100, 4) if 'BFK' in dras.get(c, {}) else None,
                 eq_income=dinc.get(c))
    XE[k]['employed'] = demp.get(c)
    for key, n in djobs[c].items(): XE[k]['jobs'][key] = n
NAT['DK'] = dict(population=dpop['000'][2026], median_age=median_from_ages(dages['000']), eq_income=dinc.get('000'),
                 foreign_born=(dher['000']['24'] + dher['000']['25']) / dher['000']['TOT'],
                 unemployment=statistics.mean(dune['000']) / 100, employment_rate=dras['000']['BFK'] / 100)

if __name__ == '__main__':
    XM = {k: dict(v) for k, v in XM.items()}; XE = {k: dict(v) for k, v in XE.items()}
    pickle.dump(dict(XM=XM, XE=XE, NAT=NAT), open('/tmp/nord/xm.pkl', 'wb'))
    sys.path.insert(0, '/tmp/se/build'); import nordic_geom
    kom, lan, names, lan_of, country_of = nordic_geom.load()
    miss = [c for c in kom if c not in XM]; extra = [c for c in XM if c not in kom]
    print('kommuner', len(kom), 'parsed', len(XM), 'missing', miss[:10], 'extra', extra[:10])
    for cc in ('NO', 'FI', 'DK'):
        ks = [k for k in XM if k.startswith(cc)]
        for f in ('population', 'growth', 'median_age', 'elder', 'foreign_born', 'bachelors', 'unemployment', 'income_local', 'eq_income'):
            vals = [XM[k].get(f) for k in ks if XM[k].get(f) is not None]
            if vals: print(cc, f, len(vals), round(min(vals), 4), round(statistics.median(vals), 4), round(max(vals), 4))
        print(cc, 'jobs sum', sum(sum(v for v in XE[k]['jobs'].values() if v) for k in ks), 'employed', sum(XE[k].get('employed') or 0 for k in ks))
    print(NAT)
    for k in ('NO0301', 'NO4601', 'NO1508', 'NO1580', 'FI091', 'FI564', 'DK101', 'DK751'):
        print(k, names.get(k), XM.get(k))
