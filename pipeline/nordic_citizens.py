# Exec'd in layers.py before W('citizens'): City View citizen rows for Norwegian, Finnish and Danish municipalities.
# Age (single years), education (highest level) and birthplace from SSB, Statistics Finland and Statistics Denmark,
# the same raw extracts that nordic_data.py parses. Occupation-by-workplace and commuting are not in this build.
_ns = {'__name__': 'nordic_citizens_sub'}
exec(open('/tmp/se/build/nordic_data.py', encoding='utf-8').read(), _ns)
_XM, _NAT = _ns['XM'], _ns['NAT']
def _agerow(pairs, med):
    if not pairs: return None
    b = {'child': 0, 'young': 0, 'midlife': 0, 'elder': 0}
    for a, n in pairs:
        b['child' if a < 18 else 'young' if a < 35 else 'midlife' if a < 65 else 'elder'] += n
    tot = sum(n for _, n in pairs)
    mean = sum((a + 0.5) * n for a, n in pairs) / tot
    return mkrow(b, FIG['age'], {"median": med, "mean": round(mean, 1)})
def _edurow(lt, hs, sc, ba):
    r = mkrow({'less_than_hs': lt, 'high_school': hs, 'some_college': sc, 'bachelors': ba})
    if r: r['bachelors_plus'] = r['shares']['bachelors']
    return r
def _natrow(total, abroad, split=None):
    if not total or abroad is None: return None
    counts = {'born_in_state': round(total - abroad), 'foreign_born': round(abroad)}
    if split: counts = {'born_in_state': round(total - abroad), **{k: round(v) for k, v in split.items()}}
    r = mkrow(counts, extra={"foreign_born": round(abroad / total, 3), "born_in_state": round(1 - abroad / total, 3), "top_countries": []})
    return r
X_CIT = {}; X_NATROW = {}
# Norway: ages 07459 (1 Jan 2026), education 09429 (residents 16+, 2025), immigrants 09817 (1 Jan 2026)
ages, edu, inn, pop = _ns['ages'], _ns['edu'], _ns['inn'], _ns['pop']
def _no(c):
    e = edu.get(c, {})
    return {"age": _agerow(ages.get(c), _ns['median_from_ages'](ages.get(c, []))),
            "education": _edurow(e.get('01', 0), e.get('02a', 0), e.get('11', 0), e.get('03a', 0) + e.get('04a', 0)) if e else None,
            "nativity": _natrow(pop[c].get(2026), inn.get(c))}
for k in _XM:
    if k.startswith('NO'): X_CIT[k] = _no(k[2:])
X_NATROW['NO'] = _no('0')
# Finland: ages 11re (31 Dec 2025), education 12bq ages 25–64 (2024), foreign-born share 11ra key figures
fages, fedu, fkey = _ns['fages'], _ns['fedu'], _ns['fkey']
def _fi(c):
    e = fedu[c]; d = fkey[c]; p = d['pop'].get(2025); fb = d['fb'].get(2025)
    return {"age": _agerow(fages.get(c), _ns['median_from_ages'](fages.get(c, []))),
            "education": _edurow(e['9'], e['3'] + e['4'], e['5'], e['6'] + e['7'] + e['8']) if e else None,
            "nativity": _natrow(p, p * fb / 100 if p and fb is not None else None)}
for k in _XM:
    if k.startswith('FI'): X_CIT[k] = _fi('KU' + k[2:])
X_NATROW['FI'] = _fi('SSS')
# Denmark: ages FOLK1A (1 Jan 2026), education HFUDD11 ages 25–64 (2025), origin FOLK1E (24/25 = immigrants, Western / non-Western)
dages, dedu, dher = _ns['dages'], _ns['dedu'], _ns['dher']
def _dk(c):
    e = dedu[c]; h = dher.get(c, {})
    w_, nw = h.get('24'), h.get('25')
    return {"age": _agerow(dages.get(c), _ns['median_from_ages'](dages.get(c, []))),
            "education": _edurow(e['H10'], e['H20'] + e['H30'] + e['H35'], e['H40'], e['H50'] + e['H60'] + e['H70'] + e['H80']) if e else None,
            "nativity": _natrow(h.get('TOT'), (w_ or 0) + (nw or 0), {'native_abroad': w_ or 0, 'foreign_born': nw or 0}) if h.get('TOT') else None}
for k in _XM:
    if k.startswith('DK'): X_CIT[k] = _dk(k[2:])
X_NATROW['DK'] = _dk('000')
for k, r in X_CIT.items():
    r.update(workforce=None, commute=None, country=k[:2])
    r['specialists'] = specialists(r, X_NATROW[k[:2]]); r['reliable'] = (_XM[k].get('population') or 0) >= 2000
for cc, r in X_NATROW.items(): r.update(workforce=None, commute=None, specialists=[])
cit_cities.update(X_CIT)
citizens['national_x'] = X_NATROW
citizens['vintage_x'] = {"NO": "SSB 2024–2026", "FI": "Statistics Finland 2024–2025", "DK": "Statistics Denmark 2025–2026"}
citizens['rows_x'] = {
    "NO": {"age": "Residents by age, 1 Jan 2026 (SSB 07459)", "education": "Residents 16+ by highest education, 2025 (SSB 09429)",
           "nativity": "Immigrants (born abroad to foreign-born parents), 1 Jan 2026 (SSB 09817)"},
    "FI": {"age": "Residents by age, 31 Dec 2025 (StatFin 11re)", "education": "Residents 25–64 by highest qualification, 2024 (StatFin 12bq)",
           "nativity": "Foreign-born share, 31 Dec 2025 (StatFin 11ra)"},
    "DK": {"age": "Residents by age, 1 Jan 2026 (DST FOLK1A)", "education": "Residents 25–64 by highest education, 2025 (DST HFUDD11)",
           "nativity": "Immigrants by Western / non-Western origin, 1 Jan 2026 (DST FOLK1E)"}}
citizens['sources'] = citizens['sources'] + ['ssb', 'statfin', 'dst']
print('nordic citizens', len(X_CIT), {cc: X_NATROW[cc]['education']['shares'] for cc in X_NATROW})
