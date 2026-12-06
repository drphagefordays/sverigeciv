# Executed inside data.py after the Swedish län: Norwegian fylker, Finnish maakunnat, Danish regioner.
# Additive figures are summed from the municipalities; medians and rates are not re-derived (left empty).
_RX = json.load(open('/tmp/nord/region_x.json'))  # nordic_region_extra.py
for li, l in enumerate(lcodes_x):
    ks = [c for c in kcodes_x if lan_of_x[c] == l]
    ee = [x_econ(c) for c in ks]
    jobs = {key: (sum(e['jobs'][key] for e in ee) if all(e['jobs'].get(key) is not None for e in ee) else None) for key, _, _ in IND}
    ys = {y: (sum(e['yields'][y] for e in ee) if all(e['yields'][y] is not None for e in ee) else None) for y in ['food', 'production', 'gold', 'science', 'culture']}
    ps = {y: (sum(e['pop_series'].get(y) or 0 for e in ee) if all(e['pop_series'].get(y) for e in ee) else None) for y in [str(t) for t in range(2020, 2026)]}
    pop = sum(e['population'] for e in ee)
    e = {"population": pop, "employed": sum(e_['employed'] or 0 for e_ in ee), "yields": ys, "jobs": jobs,
         "median_income": None, "median_rent": None, "home_value": None, "home_sales": None, "rent_m2": None, "rent_year": None,
         "unemployment": None, "rent_burden": None, "gdp": ys['gold'], "gdp_year": ee[0]['gdp_year'], "gdp_estimated": l.startswith('NO'),
         "growth": round(ps['2025'] / ps['2021'] - 1, 4) if ps['2021'] and ps['2025'] else None, "growth_years": [2021, 2025], "pop_series": ps}
    cells = [i for i in range(size) if owner_all[i] == NSE_L + li]
    land = {k: round(sum(w['pct'][k][i] for i in cells) / len(cells) / 100, 3) for k in w['pct']} if cells else None
    if cells:
        xs = [center(i)[0] for i in cells]; ys_ = [center(i)[1] for i in cells]
        mx, my = sum(xs) / len(xs), sum(ys_) / len(ys_)
        ci = min(cells, key=lambda i: (center(i)[0] - mx) ** 2 + (center(i)[1] - my) ** 2)
        extent = math.sqrt(len(cells) * HEX_KM2)
        label = {"x": round(center(ci)[0], 1), "y": round(center(ci)[1], 1), "angle": 0, "size": round(max(14, min(60, extent / 6)), 1)}
    else: label = None
    _rx = _RX.get(l, {})
    if _rx.get('unemployment') is not None: e['unemployment'] = _rx['unemployment']
    if _rx.get('eq_income_nat'): e['median_income'] = round(_rx['eq_income_nat'] / EXR['NOK'])
    if _rx.get('eq_income_eur'): e['median_income'] = _rx['eq_income_eur']
    states_out.append({"fips": l, "abbr": ABBR_X[l], "iso": ISO_X[l], "name": _names_x[l], "full": x_region_full(l), **e, "label": label, "land": land,
                       "energy": None, "country": l[:2]})
print('states incl. Nordic', len(states_out))
