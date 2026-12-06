"""Second wave: comparable measures, elections, church, regional GDP for NO/FI/DK (+ SE comparable income).

Reads /tmp/nord/xm.pkl (from nordic_data.py) and the second-wave extracts; writes /tmp/nord/xm2.pkl.
Money is kept in national currency here; conversion to euros happens at merge time (EXR below).
"""
import re, pickle, sys, statistics
from collections import defaultdict
sys.path.insert(0, '/tmp/se/build')
import nordic_geom
RAW = '/tmp/nord/raw'
# Eurostat ert_bil_eur_a, annual average 2024 (national currency per euro)
EXR = {'EUR': 1.0, 'SEK': 11.4325, 'NOK': 11.629, 'DKK': 7.4589}
CUR = {'SE': 'SEK', 'NO': 'NOK', 'FI': 'EUR', 'DK': 'DKK'}

d = pickle.load(open('/tmp/nord/xm.pkl', 'rb')); XM, XE, NAT = d['XM'], d['XE'], d['NAT']
kom, lan, names, lan_of, country_of = nordic_geom.load()

def secs(path, sep):
    out, cur = {}, None
    for line in open(path, encoding='utf-8').read().split('\n'):
        if line.startswith('@@'): cur = line[2:].strip(); out[cur] = []; continue
        if cur is None or not line.strip(): continue
        f = line.split(sep)
        out[cur].append(f)
    return out
fnum = lambda v: (lambda x: x)(float(v)) if re.fullmatch(r'-?\d+(\.\d+)?', str(v).strip()) else None

# ------------------------------------------------------------------ Norway
no = secs(f'{RAW}/no_ssb2.txt', '|')
put = lambda k, **kw: XM[k].update(kw) if k in XM else None
for c, v in no['emp']:
    put('NO' + c, employment_rate=round(float(v) / 100, 4))
for c, v in no['gini']:
    put('NO' + c, gini=float(v))
low = defaultdict(dict)
for c, kind, v in no['lowinc']: low[c][kind] = float(v)
for c, x in low.items():
    if 'EUskala60' in x: put('NO' + c, poverty=round(x['EUskala60'] / 100, 4))
hh = {c: float(v) for c, v in no['hhinc']}
p50 = {c: float(v) for c, v in no['p50']}
lfs = defaultdict(dict)
for c, s, v in no['lfs']: lfs[c][s] = float(v)
for c, x in lfs.items():
    if x.get('A'): put('NO' + c, unemployment=round(x.get('A.09', 0) / x['A'], 4))
for c, kind, v in no['church']:
    if kind == 'KOSmedldnkinnb0000': put('NO' + c, church=round(float(v) / 100, 4))
# Equivalised income: SSB publishes the median after-tax income per consumption unit (EU scale) only for the country and
# fylker (09557). For kommuner we scale each kommune's median household after-tax income (06944) by its fylke's ratio of
# equivalised median to household median. Flagged as an estimate on the page.
for k in XM:
    if not k.startswith('NO'): continue
    c = k[2:]; f = lan_of[k][2:]
    if c in hh and f in hh and f in p50:
        XM[k]['eq_income'] = round(hh[c] * p50[f] / hh[f]); XM[k]['eq_income_est'] = True
NAT['NO'].update(eq_income=p50['0'], gini=float([v for c, v in no['gini'] if c == '0'][0]),
                 poverty=low['0']['EUskala60'] / 100, unemployment=lfs['0']['A.09'] / lfs['0']['A'],
                 employment_rate=float([v for c, v in no['emp'] if c == '0'][0]) / 100)
# Storting election 2025
NO_PARTY = {r[0]: r[1] for r in no['parties']}
nv = defaultdict(dict)
for c, p, v in no['votes']: nv[c][p] = float(v)
ballots = defaultdict(float)
for c, s, v in no['ballots']: ballots[c.rstrip('N')] += float(v)
ent = {c: float(v) for c, v in no['entitled']}
for c, pv in nv.items():
    k = 'NO' + c
    if k not in XM: continue
    tot = sum(pv.values())
    XM[k]['votes'] = {p: round(n / tot, 4) for p, n in pv.items()}
    if c in ent and c in ballots: XM[k]['turnout'] = round(ballots[c] / ent[c], 4)
NAT['NO']['votes'] = {p: n / sum(nv['0'].values()) for p, n in nv['0'].items()}
NAT['NO']['turnout'] = ballots['0'] / ent['0']

# ------------------------------------------------------------------ Finland
fi = secs(f'{RAW}/fi_statfin2.txt', '|')
for c, var, v in fi['inc']:
    k = 'FI' + c[2:] if c.startswith('KU') else None
    if fnum(v) is None: continue
    if var == 'tjt-ekvikturaha_med':
        if k: put(k, eq_income=float(v))
        elif c == 'SSS': NAT['FI']['eq_income'] = float(v)
    elif var == 'gini_kturaha':
        if k: put(k, gini=round(float(v) / 100, 4))
        elif c == 'SSS': NAT['FI']['gini'] = float(v) / 100
    elif var == 'rpt_aste':
        if k: put(k, poverty=round(float(v) / 100, 4))
        elif c == 'SSS': NAT['FI']['poverty'] = float(v) / 100
FI_PARTY = {r[0]: r[1] for r in fi['parties']}
fv = defaultdict(dict)
for p, c, v in fi['votes']:
    if p == 'SSS' or fnum(v) is None: continue
    m = re.fullmatch(r'\d\d(\d{4})', c)
    if c == 'SSS': fv['SSS'][p] = float(v)
    elif m and not c.endswith('0000'): fv[c[-3:]][p] = fv[c[-3:]].get(p, 0) + float(v)
for c, pv in fv.items():
    tot = sum(pv.values())
    if c == 'SSS': NAT['FI']['votes'] = {p: n / tot for p, n in pv.items()}
    elif 'FI' + c in XM: XM['FI' + c]['votes'] = {p: round(n / tot, 4) for p, n in pv.items()}
ft = defaultdict(dict)
for c, kind, v in fi['turnout']:
    m = re.fullmatch(r'\d\d[KTM](\d{3})', c)
    if m and fnum(v) is not None: ft[m.group(1)][kind] = float(v)
    if c == '00S000': ft['SSS'][kind] = float(v)
for c, x in ft.items():
    if x.get('002'):
        if c == 'SSS': NAT['FI']['turnout'] = x['005'] / x['002']
        else: put('FI' + c, turnout=round(x['005'] / x['002'], 4))
for k in XM:
    if k.startswith('FI') and 'luth' in XM[k]: XM[k]['church'] = XM[k]['luth']
# employment rate 18-64: employed (115b) / residents 18-64 (11re single ages)
fi1 = secs(f'{RAW}/fi_statfin.txt', '|')
emp18 = {r[0]: float(r[3]) for r in fi1['act'] if len(r) == 4 and r[1] == '11' and r[2] == '18-64' and fnum(r[3]) is not None}
pop18 = defaultdict(float)
for r in fi1['age']:
    if len(r) == 3 and r[1] != 'SSS' and fnum(r[2]) is not None and 18 <= int(r[1].rstrip('-+')) <= 64: pop18[r[0]] += float(r[2])
for c, e in emp18.items():
    if pop18.get(c):
        if c == 'SSS': NAT['FI']['employment_rate'] = e / pop18[c]
        elif c.startswith('KU'): put('FI' + c[2:], employment_rate=round(e / pop18[c], 4))

# ------------------------------------------------------------------ Denmark
dk = secs(f'{RAW}/dk_dst2.txt', ';')
rows = lambda s: [r for r in dk[s] if r[-1] and fnum(r[-1]) is not None]
ch = defaultdict(dict)
for c, f, t, v in rows('church'): ch[c][f] = float(v)
for c, x in ch.items():
    if 'F' in x: put('DK' + c, church=round(x['F'] / (x['F'] + x['U']), 4))
NAT['DK']['church'] = sum(x['F'] for x in ch.values()) / sum(x['F'] + x['U'] for x in ch.values())
for _, c, t, v in rows('gini'):
    if c == '000': NAT['DK']['gini'] = float(v) / 100
    else: put('DK' + c, gini=round(float(v) / 100, 4))
for c, _, t, v in rows('pov'):
    if c == '000': NAT['DK']['poverty'] = float(v) / 100
    else: put('DK' + c, poverty=round(float(v) / 100, 4))
for c, _, t, v in rows('life'):
    if c == '000': NAT['DK']['life_exp'] = float(v)
    else: put('DK' + c, life_exp=float(v))
DK_PARTY = {r[0]: r[1] for r in dk['parties'] if len(r) == 2}
dv = defaultdict(dict)
for p, c, t, v in rows('votes'):
    if re.fullmatch(r'\d+', p) and int(p) > 1000: dv[c][p] = float(v)
for c, pv in dv.items():
    tot = sum(pv.values())
    if not tot: continue
    put('DK' + c, votes={p: round(n / tot, 4) for p, n in pv.items()})
allv = defaultdict(float)
for pv in dv.values():
    for p, n in pv.items(): allv[p] += n
NAT['DK']['votes'] = {p: n / sum(allv.values()) for p, n in allv.items()}
vt = defaultdict(dict)
for s, c, a, t, v in rows('voters'): vt[c][s] = float(v)
for c, x in vt.items():
    if x.get('TOT'):
        if c == '000': NAT['DK']['turnout'] = x['STEMT'] / x['TOT']
        else: put('DK' + c, turnout=round(x['STEMT'] / x['TOT'], 4))
for k in XM:
    if k.startswith('DK') and XE[k].get('employed') in (None, 0):
        XE[k]['employed'] = sum(v for v in XE[k]['jobs'].values() if v)

# ------------------------------------------------------------------ regional GDP allocated by workplace jobs
work = {}
w = secs(f'{RAW}/no_ssb3.txt', '|')
for c, kind, v in w['work']:
    if kind == 'LonnstakerArbSted' and 'NO' + c in XM: work['NO' + c] = float(v)
gva = {c: float(v) for c, kind, v in w['gva'] if kind == 'BNPB'}
for c, v in [r for r in secs(f'{RAW}/fi_work.txt', '|')['fiwork']]:
    if c.startswith('KU') and 'FI' + c[2:] in XM: work['FI' + c[2:]] = float(v)
dw = secs(f'{RAW}/dk_dst3.txt', ';')
prov, cur = {}, None
for item in dw['hier'][0][0].split(';') if len(dw['hier'][0]) == 1 else ';'.join(dw['hier'][0]).split(';'):
    code, _, label = item.partition('=')
    if label.startswith('Province'): cur = code
    elif re.fullmatch(r'\d{3}', code) and not code.startswith('08') and code != '950': prov['DK' + code] = cur
wsum = defaultdict(float)
for r in dw['work']:
    if len(r) == 4 and re.fullmatch(r'\d{3}', r[1]) and fnum(r[3]) is not None: wsum['DK' + r[1]] += float(r[3])
for k, v in wsum.items():
    if k in XM: work[k] = v
eu = {}
for line in open(f'{RAW}/eurostat_gdp.txt', encoding='utf-8'):
    f = line.rstrip('\n').split('|')
    if len(f) == 4 and f[3].split('/')[-1]: eu[f[0]] = (f[1], float(f[3].split('/')[-1]))  # 2024, national currency, million
DK_NUTS = {'01': 'DK011', '02': 'DK012', '03': 'DK013', '04': 'DK014', '05': 'DK021', '06': 'DK022', '07': 'DK031', '08': 'DK032',
           '09': 'DK042', '10': 'DK041', '11': 'DK050'}
FI_NUTS_NAME = {'Uusimaa': 'Helsinki-Uusimaa', 'Ahvenanmaa': 'Åland'}
fi_nuts = {}
for code, (nm, val) in eu.items():
    if code.startswith('FI'): fi_nuts[nm] = code
NO_OLD = {'31': '30', '32': '30', '33': '30', '39': '38', '40': '38', '55': '54', '56': '54'}
def region_of(k):
    cc = k[:2]
    if cc == 'NO': f = lan_of[k][2:]; return 'NO' + NO_OLD.get(f, f)
    if cc == 'FI': nm = nordic_geom.MAAKUNTA[lan_of[k][2:]]; return fi_nuts[FI_NUTS_NAME.get(nm, nm)]
    if cc == 'DK': return DK_NUTS[prov[k]]
REGVAL = {}
for code, (nm, val) in eu.items():
    if code.startswith(('FI', 'DK')) and not code.endswith('ZZZ'): REGVAL[code] = val * 1e6
for c, v in gva.items():
    if re.fullmatch(r'\d\d', c) and c not in ('21', '22', '23', '25', '26'): REGVAL['NO' + c] = v * 1e6
groups = defaultdict(list)
for k in XM: groups[region_of(k)].append(k)
for reg, ks in groups.items():
    tot = sum(work.get(k, 0) for k in ks)
    for k in ks:
        XE[k]['gdp'] = REGVAL[reg] * work.get(k, 0) / tot if tot and reg in REGVAL else None
        XE[k]['gdp_region'] = reg; XE[k]['workplace_jobs'] = work.get(k)
        XE[k]['gdp_year'] = 2023 if k.startswith('NO') else 2024
        p = XM[k]['population']
        XM[k]['gdp_per_capita'] = round(XE[k]['gdp'] / p) if XE[k]['gdp'] and p else None
NAT['NO']['gdp'] = sum(REGVAL[r] for r in REGVAL if r.startswith('NO')); NAT['NO']['shelf_gva'] = gva['23'] * 1e6
NAT['FI']['gdp'] = sum(v for r, v in REGVAL.items() if r.startswith('FI'))
NAT['DK']['gdp'] = sum(v for r, v in REGVAL.items() if r.startswith('DK'))

# ------------------------------------------------------------------ Sweden comparable income (SCB TAB1121, 2024, excl. capital gains)
SE = {}
for line in open(f'{RAW}/se_eqinc.txt', encoding='utf-8').read().split('\n')[1:]:
    f = [x.strip('"') for x in line.split(',')]
    if len(f) == 5 and fnum(f[2]) is not None:
        SE[f[0]] = dict(eq_income=float(f[2]) * 1000, gini=float(f[3]), poverty=float(f[4]) / 100)

out = dict(XM=XM, XE=XE, NAT=NAT, SE=SE, EXR=EXR, CUR=CUR, PARTIES=dict(NO=NO_PARTY, FI=FI_PARTY, DK=DK_PARTY), REGVAL=REGVAL)
pickle.dump(out, open('/tmp/nord/xm2.pkl', 'wb'))
if __name__ == '__main__':
    for cc in ('NO', 'FI', 'DK'):
        ks = [k for k in XM if k.startswith(cc)]
        for f in ('employment_rate', 'unemployment', 'gini', 'poverty', 'eq_income', 'church', 'turnout', 'gdp_per_capita', 'life_exp'):
            vals = [XM[k][f] for k in ks if XM[k].get(f) is not None]
            print(cc, f, len(vals), *(round(x, 4) for x in (min(vals), statistics.median(vals), max(vals))) if vals else '')
        print(cc, 'votes', sum(1 for k in ks if XM[k].get('votes')), 'gdp alloc', round(sum(XE[k]['gdp'] or 0 for k in ks) / 1e9, 1), 'bn', CUR[cc])
    print({c: {k: (round(v, 4) if isinstance(v, float) else '') for k, v in n.items() if not isinstance(v, dict)} for c, n in NAT.items()})
    print('SE', len(SE), SE['00'], SE.get('0180'))
    for k in ('NO0301', 'NO5501', 'FI091', 'DK101', 'DK751'):
        x = XM[k]; print(k, names[k], {f: x.get(f) for f in ('eq_income', 'gini', 'poverty', 'church', 'turnout', 'gdp_per_capita', 'unemployment', 'employment_rate')})
        print('   top votes', sorted(x.get('votes', {}).items(), key=lambda t: -t[1])[:4])
