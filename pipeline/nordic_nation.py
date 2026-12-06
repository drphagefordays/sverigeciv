# Executed inside data.py: the national bar becomes "Norden" (Sweden + Norway + Finland + Denmark), in euros.
_se = nat
_xe = {cc: [x_econ(c) for c in kcodes_x if c.startswith(cc)] for cc in ('NO', 'FI', 'DK')}
def _sum(lst, f):
    vals = [f(e) for e in lst]
    return sum(vals) if all(v is not None for v in vals) else None
COUNTRIES = {'SE': {"name": "Sweden", "population": _se['population'], "employed": _se['employed'], "gdp": _se['gdp'], "gdp_year": 2024,
                    "gdp_note": "SCB regional accounts (BRP), 2024", "median_income": _se['median_income'],
                    "gini": SE_EQ['00']['gini'], "poverty": SE_EQ['00']['poverty'], "unemployment": _se['unemployment'],
                    "growth": _se['growth'], "currency": "SEK", "rate": EXR['SEK'], "election": "Riksdag, September 2026"}}
for cc, lst in _xe.items():
    n = XNAT[cc]
    COUNTRIES[cc] = {"name": COUNTRY[cc], "population": sum(e['population'] for e in lst), "employed": _sum(lst, lambda e: e['employed']),
                     "gdp": round(eur(n['gdp'], cc)), "gdp_year": 2023 if cc == 'NO' else 2024,
                     "gdp_note": {"NO": "SSB 09391, mainland value added at basic prices, 2023 (the continental shelf, about NOK 1.19 trillion, is not assigned to any fylke)",
                                  "FI": "Eurostat nama_10r_3gdp, NUTS 3, 2024", "DK": "Eurostat nama_10r_3gdp, NUTS 3, 2024"}[cc],
                     "median_income": round(eur(n.get('eq_income'), cc)) if n.get('eq_income') else None, "gini": n.get('gini'),
                     "poverty": n.get('poverty'), "unemployment": n.get('unemployment'), "employment_rate": n.get('employment_rate'),
                     "growth": None, "currency": {"NO": "NOK", "FI": "EUR", "DK": "DKK"}[cc], "rate": EXR[{"NO": "NOK", "FI": "EUR", "DK": "DKK"}[cc]],
                     "election": {"NO": "Storting, September 2025", "FI": "Eduskunta, April 2023", "DK": "Folketing, 2026"}[cc]}
    ps = {y: _sum(lst, lambda e, y=y: e['pop_series'].get(y)) for y in [str(t) for t in range(2020, 2026)]}
    COUNTRIES[cc]['growth'] = round(ps['2025'] / ps['2021'] - 1, 4) if ps['2021'] and ps['2025'] else None
_all = [_se] + [e for lst in _xe.values() for e in lst]
_ps = {y: sum((e.get('pop_series') or {}).get(y) or 0 for e in _all) for y in [str(t) for t in range(2020, 2026)]}
nat_n = {"population": sum(c['population'] for c in COUNTRIES.values()), "employed": sum(c['employed'] or 0 for c in COUNTRIES.values()),
         "jobs": {key: sum((e['jobs'].get(key) or 0) for e in _all) for key, _, _ in IND},
         "yields": {y: sum((e['yields'][y] or 0) for e in _all) for y in ['food', 'production', 'gold', 'science', 'culture']},
         "gdp": sum(c['gdp'] for c in COUNTRIES.values()), "gdp_year": 2024, "median_income": None, "median_rent": None,
         "home_value": _se['home_value'], "home_sales": _se['home_sales'], "rent_m2": _se['rent_m2'], "rent_year": _se.get('rent_year'),
         "unemployment": None, "rent_burden": None, "growth": round(_ps['2025'] / _ps['2021'] - 1, 4), "growth_years": [2021, 2025], "pop_series": _ps}
nat_n['yields']['gold'] = nat_n['gdp']
for _y in YIELDS:
    if _y['key'] == 'gold':
        _y['description'] = ("Gross domestic product per year in euros (2024 average rates, Eurostat), counted where the work is done. Sweden: SCB regional accounts "
                             "(TAB3143 kommuner, TAB3138 län), 2024. Finland and Denmark: Eurostat NUTS 3 GDP 2024; Norway: SSB mainland value added by fylke, 2023. "
                             "Outside Sweden the regional total is shared among municipalities by jobs at the workplace, so municipal figures there are estimates.")
    else:
        _y['description'] = _y['description'].replace(', counted where they live (SCB BAS, TAB3204, 2025)',
                                                      ', counted where they live (SCB BAS TAB3204 2025; SSB 07984 2025; StatFin 115i 2024; DST RAS301 2024)')
nation = {"name": "Norden", "vintage": "SCB, SSB, Statistics Finland, Statistics Denmark (2025)", "year": 2025,
          "gdp_vintage": "Regional accounts, 2024 (Norway 2023), euros", "currency": "EUR", "rates": {k: v for k, v in EXR.items() if k != 'EUR'},
          "rates_note": "Eurostat ert_bil_eur_a, annual average 2024", "price_levels": {"DK": 142.8, "NO": 134.1, "FI": 127.2, "SE": 123.0}, "price_levels_note": "Eurostat prc_ppp_ind 2024, actual individual consumption, EU27 = 100", "nation": nat_n, "countries": COUNTRIES,
          "yields": YIELDS, "industries": {k: lbl for k, _, lbl in IND}, "gdp_industries": {}}
print('Norden', nat_n['population'], 'GDP €bn', round(nat_n['gdp'] / 1e9, 1), {c: round(v['gdp'] / 1e9, 1) for c, v in COUNTRIES.items()})
