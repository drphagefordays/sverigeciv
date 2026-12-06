"""Region-level unemployment and income for NO/FI/DK where the offices publish (or counts allow) them.
Writes /tmp/nord/region_x.json. Norway: unemployment summed from kommune counts (SSB 13563), equivalised median by fylke (SSB 09557).
Finland: unemployment summed from municipal counts (StatFin 115b). Denmark: regional gross unemployment (DST AUP01, mean of 2025 months).
"""
import sys, json, statistics
from collections import defaultdict
sys.argv = ['x']
ns = {}
exec(open('/tmp/se/build/nordic_data.py').read().split("if __name__ == '__main__':")[0], ns)
sys.path.insert(0, '/tmp/se/build'); import nordic_geom
kom, lan, names, lan_of, country_of = nordic_geom.load()
src = open('/tmp/se/build/nordic_extra.py').read()
ns2 = {}
exec(src.split('# Equivalised income')[0], ns2)   # defines lfs, p50 etc. on top of xm.pkl
lfs, p50 = ns2['lfs'], ns2['p50']
out = defaultdict(dict)
# Norway
agg = defaultdict(lambda: [0.0, 0.0])
for c, x in lfs.items():
    k = 'NO' + c
    if k in lan_of and x.get('A'): agg[lan_of[k]][0] += x.get('A.09', 0); agg[lan_of[k]][1] += x['A']
for l, (u, a) in agg.items(): out[l]['unemployment'] = round(u / a, 4)
for l in {v for k, v in lan_of.items() if k.startswith('NO')}:
    if l[2:] in p50: out[l]['eq_income_nat'] = p50[l[2:]]
# Finland
fact = ns['fact']; agg = defaultdict(lambda: [0.0, 0.0])
for c, a in fact.items():
    if not c.startswith('KU'): continue
    k = 'FI' + c[2:]
    if k in lan_of and a.get(('11+12', '18-64')): agg[lan_of[k]][0] += a.get(('12', '18-64'), 0); agg[lan_of[k]][1] += a[('11+12', '18-64')]
for l, (u, a) in agg.items(): out[l]['unemployment'] = round(u / a, 4)
for mk, v in json.load(open('/tmp/nord/raw/fi_region_income.json'))['data'].items():
    out['FI' + mk[2:]]['eq_income_eur'] = v
# Denmark
dune = ns['dune']
for l in {v for k, v in lan_of.items() if k.startswith('DK')}:
    code = '0' + l[2:]
    if dune.get(code): out[l]['unemployment'] = round(statistics.mean(dune[code]) / 100, 4)
json.dump(out, open('/tmp/nord/region_x.json', 'w'), indent=0)
print({k: v for k, v in list(out.items())[:6]}, len(out))
