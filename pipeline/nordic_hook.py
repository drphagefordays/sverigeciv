# Executed inside data.py right after the hex world is loaded. Adds Norway, Finland and Denmark.
# Conventions: Swedish structures keep their names (owner/county/kcodes/lcodes) for SCB-only code paths;
# *_all versions cover the four countries. All money is in euros (Eurostat 2024 average rates).
import pickle as _pk
_X = _pk.load(open('/tmp/nord/xm2.pkl', 'rb')); _XP = _pk.load(open('/tmp/nord/xpop.pkl', 'rb'))
_XD = _pk.load(open('/tmp/nord/xm.pkl', 'rb'))
XM, XE, XNAT, SE_EQ, EXR, PARTIES_X = _X['XM'], _X['XE'], _X['NAT'], _X['SE'], _X['EXR'], _X['PARTIES']
SEK = EXR['SEK']
COUNTRY = {'SE': 'Sweden', 'NO': 'Norway', 'FI': 'Finland', 'DK': 'Denmark'}
kcodes_x, lcodes_x, names_x, lan_of_x = m['kcodes_x'], m['lcodes_x'], m['names_x'], m['lan_of_x']
NSE_L, NSE_K = len(lcodes), len(kcodes)
owner_all = [o if o >= 0 else (NSE_L + ox if ox >= 0 else -1) for o, ox in zip(owner, w['owner_x'])]
county_all = [c if o >= 0 else (NSE_K + cx if cx >= 0 else -1) for o, c, cx in zip(owner, county, w['county_x'])]
kcodes_all, lcodes_all = list(kcodes) + list(kcodes_x), list(lcodes) + list(lcodes_x)
kidx_all = {k: i for i, k in enumerate(kcodes_all)}
is_x = lambda i: owner[i] < 0 and owner_all[i] >= 0
xcellpop = _XP['cellpop']; xcellkp = _XP['cellkp']; xpeak = _XP['peak']
import nordic_geom as _ng
_kom_x, _lan_x, _names_x, _lanof_x, _ = _ng.load()
ISO_X = {**{'NO' + f: 'NO-' + f for f in _ng.FYLKE}, **{'DK' + r: 'DK-' + r for r in _ng.REGION_DK}}
_FI_ISO = {'Ahvenanmaa': '01', 'Etelä-Karjala': '02', 'Etelä-Pohjanmaa': '03', 'Etelä-Savo': '04', 'Kainuu': '05', 'Kanta-Häme': '06',
           'Keski-Pohjanmaa': '07', 'Keski-Suomi': '08', 'Kymenlaakso': '09', 'Lappi': '10', 'Pirkanmaa': '11', 'Pohjanmaa': '12',
           'Pohjois-Karjala': '13', 'Pohjois-Pohjanmaa': '14', 'Pohjois-Savo': '15', 'Päijät-Häme': '16', 'Satakunta': '17',
           'Uusimaa': '18', 'Varsinais-Suomi': '19'}
for _c, _n in _ng.MAAKUNTA.items(): ISO_X['FI' + _c] = 'FI-' + _FI_ISO[_n]
ABBR_X = {'NO03': 'OSL', 'NO11': 'ROG', 'NO15': 'MR', 'NO18': 'NL', 'NO31': 'ØF', 'NO32': 'AK', 'NO33': 'BU', 'NO34': 'INN', 'NO39': 'VF',
          'NO40': 'TM', 'NO42': 'AGD', 'NO46': 'VL', 'NO50': 'TRØ', 'NO55': 'TRO', 'NO56': 'FIN',
          'FI01': 'UUS', 'FI02': 'VS', 'FI04': 'SAT', 'FI05': 'KH', 'FI06': 'PIR', 'FI07': 'PH', 'FI08': 'KYM', 'FI09': 'EK', 'FI10': 'ES',
          'FI11': 'PS', 'FI12': 'PK', 'FI13': 'KS', 'FI14': 'EP', 'FI15': 'POH', 'FI16': 'KP', 'FI17': 'PP', 'FI18': 'KAI', 'FI19': 'LAP', 'FI21': 'ÅL',
          'DK81': 'NJ', 'DK82': 'MJ', 'DK83': 'SYD', 'DK84': 'HS', 'DK85': 'SJ'}
REGION_WORD = {'NO': 'fylke', 'FI': 'maakunta', 'DK': 'region'}
KOMMUN_WORD = {'NO': 'kommune', 'FI': 'kunta', 'DK': 'kommune'}
def x_region_full(l):
    cc = l[:2]; n = _names_x[l]
    return {'NO': n, 'FI': n, 'DK': 'Region ' + n}[cc] + ', ' + COUNTRY[cc]

# mean age: NO and DK from single-year ages (+0.5 for exact age, which reproduces Statistics Finland's published averages);
# Finland's published average age (11ra)
def _mean_age(c):
    t = sum(n for a, n in c); return round(sum(a * n for a, n in c) / t + 0.5, 1) if t else None
_ns = {}
exec(open('/tmp/se/build/nordic_data.py').read().split("if __name__")[0], _ns)
ages, dages, fkey = _ns['ages'], _ns['dages'], _ns['fkey']
MEANAGE = {}
for _c in ages:
    if 'NO' + _c in XM: MEANAGE['NO' + _c] = _mean_age(ages[_c])
for _c in dages:
    if 'DK' + _c in XM: MEANAGE['DK' + _c] = _mean_age(dages[_c])
for _c in fkey:
    if _c.startswith('KU') and 'FI' + _c[2:] in XM: MEANAGE['FI' + _c[2:]] = fkey[_c]['avgage'][2025]
XNAT['NO']['mean_age'] = _mean_age(ages['0']); XNAT['DK']['mean_age'] = _mean_age(dages['000']); XNAT['FI']['mean_age'] = fkey['SSS']['avgage'][2025]

def eur(v, cc):
    cur = {'SE': 'SEK', 'NO': 'NOK', 'FI': 'EUR', 'DK': 'DKK'}[cc]
    return None if v is None else v / EXR[cur]

MONEY_KM = ['income', 'home_value', 'rent_m2', 'gdp_per_capita', 'welfare_cost', 'culture_cost']
def euro_se_km():
    """Swedish kommun metrics → euros; adds comparable income (SCB TAB1121)."""
    for c, d in KM.items():
        if c[:2] in COUNTRY: continue
        for k in MONEY_KM:
            if d.get(k) is not None: d[k] = round(d[k] / SEK, 0 if k != 'rent_m2' else 1)
        s = SE_EQ.get(c)
        if s: d['eq_income'] = round(s['eq_income'] / SEK); d['gini'] = s['gini']; d['country'] = 'SE'

def add_x_km():
    for c in kcodes_x:
        x = XM[c]; cc = c[:2]; area = _kom_x[c].area / 1e6
        votes = x.get('votes') or {}
        d = {'population': x['population'], 'land_km2': round(area, 1), 'density': round(x['population'] / area, 2),
             'income': None, 'eq_income': round(eur(x.get('eq_income'), cc)) if x.get('eq_income') else None,
             'eq_income_est': bool(x.get('eq_income_est')), 'gini': x.get('gini'),
             'median_age': MEANAGE.get(c), 'foreign_born': x.get('foreign_born'), 'bachelors': x.get('bachelors'),
             'post_secondary': x.get('post_secondary'), 'poverty': x.get('poverty'), 'unemployment': x.get('unemployment'),
             'employment_rate': x.get('employment_rate'), 'homeownership': None, 'condo': None, 'rental': None,
             'gdp_per_capita': round(eur(x['gdp_per_capita'], cc)) if x.get('gdp_per_capita') else None,
             'growth': x.get('growth'), 'turnout': x.get('turnout'), 'elder': x.get('elder'), 'church': x.get('church'),
             'life': x.get('life_exp'), 'country': cc,
             'xvotes': {f'{cc}:{p}': v for p, v in votes.items()}}
        KM[c] = d

def x_mix(i):
    kp = xcellkp.get(i)
    if kp:
        t = sum(kp.values()); return {NSE_K + k: v / t for k, v in kp.items()}, True
    kw = w['kweights_x'][i] or {}
    return {NSE_K + k: v for k, v in kw.items()}, False

def x_econ(c):
    """econ()-style record for a NO/FI/DK kommune, money in euros."""
    x, e = XM[c], XE[c]; cc = c[:2]
    jobs = dict(e['jobs'])
    g = lambda *ks: sum(jobs[k] for k in ks) if all(jobs.get(k) is not None for k in ks) else None
    gdp = eur(e.get('gdp'), cc)
    ps = x.get('pop_series') or {}
    return {"population": x['population'], "employed": e.get('employed') or sum(v for v in jobs.values() if v),
            "yields": {'food': g('agriculture'), 'production': g('mining_manufacturing', 'construction'), 'gold': round(gdp) if gdp else None,
                       'science': g('information', 'professional'), 'culture': g('arts')},
            "jobs": jobs, "median_income": KM[c]['eq_income'], "median_rent": None, "home_value": None, "home_sales": None,
            "rent_m2": None, "rent_year": None, "unemployment": x.get('unemployment'), "rent_burden": None,
            "gdp": round(gdp) if gdp else None, "gdp_year": e.get('gdp_year'), "gdp_estimated": True, "gdp_region": e.get('gdp_region'),
            "growth": x.get('growth'), "growth_years": [2021, 2025], "pop_series": ps, "country": cc}
