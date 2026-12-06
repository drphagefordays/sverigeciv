"""One-off patch: data_se.py (Sweden only) → data.py (Sweden + Norway, Finland, Denmark, euros)."""
src = open('/tmp/se/build/data_se.py').read()
def rep(old, new, count=1):
    global src
    n = src.count(old)
    assert n == count, (n, old[:80])
    src = src.replace(old, new)

rep("owner, county, kweights = w['owner'], w['county'], w['kweights']\n",
    "owner, county, kweights = w['owner'], w['county'], w['kweights']\nexec(open('/tmp/se/build/nordic_hook.py').read())\n")
# econ(): euros, comparable income
rep("""    brp = num(k['brp_mnkr_2024'])
    gdp = brp * 1e6 if brp is not None else None""",
    """    brp = num(k['brp_mnkr_2024'])
    gdp = round(brp * 1e6 / SEK) if brp is not None else None""")
rep(""""median_income": inc * 1000 if inc is not None else None, "median_rent": None, "home_value": PRICE.get(code) if PRICE_N.get(code, 0) >= 10 else None,
            "home_sales": PRICE_N.get(code), "rent_m2": RENT.get(code), "rent_year": RENT_YEAR.get(code),""",
    """"median_income": round(SE_EQ[code]['eq_income'] / SEK) if code in SE_EQ else None, "earned_income": round(inc * 1000 / SEK) if inc is not None else None,
            "median_rent": None, "home_value": round(PRICE[code] / SEK, -2) if PRICE_N.get(code, 0) >= 10 else None,
            "home_sales": PRICE_N.get(code), "rent_m2": round(RENT[code] / SEK, 1) if code in RENT else None, "rent_year": RENT_YEAR.get(code), "country": "SE",""")
rep("exec(open('/tmp/se/build/extra_metrics.py').read())\n",
    "exec(open('/tmp/se/build/extra_metrics.py').read())\neuro_se_km(); add_x_km()\n")
# cell mixes and lens values over all four countries
rep('''def cell_mix(i):
    """kommun index -> weight for cell i: residents per kommun from the 1 km grid, else land-sample shares."""
''', '''def cell_mix(i):
    """kommun index (into kcodes_all) -> weight for cell i: residents per kommun (SCB 1 km grid / HRSL abroad), else land-sample shares."""
    if is_x(i): return x_mix(i)
''')
rep('''    for i in range(size):
        if owner[i] < 0: continue
        mix, haspop = cell_mix(i)
        num_ = den = 0.0
        for k, wt in mix.items():
            v = KM[kcodes[k]].get(key)''', '''    for i in range(size):
        if owner_all[i] < 0: continue
        mix, haspop = cell_mix(i)
        num_ = den = 0.0
        for k, wt in mix.items():
            v = KM[kcodes_all[k]].get(key)''')
# x cities appended before ranks
rep("# ranks and peers\n", "exec(open('/tmp/se/build/nordic_cities.py').read())\n# ranks and peers\n")
rep("""    c['peers'] = [d['id'] for d in sorted((d for d in cities if d is not c), key=lambda d: abs(math.log(d['population'] / c['population'])))[:5]]""",
    """    c['peers'] = [d['id'] for d in sorted((d for d in cities if d is not c and d.get('country') == c.get('country')), key=lambda d: abs(math.log(d['population'] / c['population'])))[:5]]""")
# states (län) in euros, then the 39 foreign regions
rep("""    b = num(K[l]['brp_mnkr_2024']); e['gdp'] = b * 1e6 if b else None; e['yields']['gold'] = e['gdp']""",
    """    b = num(K[l]['brp_mnkr_2024']); e['gdp'] = round(b * 1e6 / SEK) if b else None; e['yields']['gold'] = e['gdp']""")
rep("""    states_out.append({"fips": l, "abbr": LAN_ABBR[l], "name": LAN_SHORT[l], "full": LAN_NAME[l], **e, "label": label, "land": land, "energy": None})
""", """    states_out.append({"fips": l, "abbr": LAN_ABBR[l], "name": LAN_SHORT[l], "full": LAN_NAME[l] + ", Sweden", **e, "label": label, "land": land, "energy": None, "country": "SE"})
exec(open('/tmp/se/build/nordic_states.py').read())
""")
rep("""nat = econ('00')
nation = {"vintage": "SCB 2025", "year": 2025, "gdp_vintage": "SCB regional accounts (BRP), 2024", "currency": "SEK",
          "nation": nat, "yields": YIELDS, "industries": {k: lbl for k, _, lbl in IND}, "gdp_industries": {}}""",
    """nat = econ('00')
exec(open('/tmp/se/build/nordic_nation.py').read())""")
rep("pickle.dump(dict(KM=KM, cellpop=cellpop, cities=cities), open('/tmp/se/cache/data_mid.pkl', 'wb'))",
    "pickle.dump(dict(KM=KM, cellpop=cellpop, cities=cities, kcodes_all=kcodes_all, owner_all=owner_all, county_all=county_all), open('/tmp/se/cache/data_mid.pkl', 'wb'))")
# density: SCB grid in Sweden, HRSL-scaled municipal counts abroad
rep("""for i in range(size):
    if owner[i] >= 0:
        dens[i] = round(cellpop[i] / HEX_KM2, 2)""", """for i in range(size):
    if owner[i] >= 0:
        dens[i] = round(cellpop[i] / HEX_KM2, 2)
    elif owner_all[i] >= 0:
        dens[i] = round(xcellpop[i] / HEX_KM2, 2)""")
rep("""    if owner[i] < 0: continue
    mix, _ = cell_mix(i); acc = Counter()""", """    if owner[i] < 0: continue
    if is_x(i): continue
    mix, _ = cell_mix(i); acc = Counter()""")
rep("landv = lambda key: [round(pct_[key][i] / 100, 3) if owner[i] >= 0 else None for i in range(size)]",
    "landv = lambda key: [round(pct_[key][i] / 100, 3) if owner_all[i] >= 0 else None for i in range(size)]")
rep("farm = [round((pct_['crop'][i] + pct_['grass'][i]) / 100, 3) if owner[i] >= 0 else None for i in range(size)]",
    "farm = [round((pct_['crop'][i] + pct_['grass'][i]) / 100, 3) if owner_all[i] >= 0 else None for i in range(size)]")
rep("""exec(open('/tmp/se/build/extra_lenses.py').read())
groups = [""", """exec(open('/tmp/se/build/extra_lenses.py').read())
exec(open('/tmp/se/build/nordic_lenses.py').read())
groups = [""")
rep('''{"id": "election", "name": "Election 2026"}''', '''{"id": "election", "name": "Elections"}''')
rep("cellmix={i: cell_mix(i)[0] for i in range(size) if owner[i] >= 0}", "cellmix={i: cell_mix(i)[0] for i in range(size) if owner_all[i] >= 0}, kcodes_all=kcodes_all, owner_all=owner_all, county_all=county_all, xcellpop=xcellpop")
# world.json
rep('''"margin": m['MARGIN'], "owner": owner, "county": county,''', '''"margin": m['MARGIN'], "owner": owner_all, "county": county_all,''')
rep('''         "states": [{"fips": l, "abbr": LAN_ABBR[l], "name": LAN_SHORT[l]} for l in lcodes],
         "counties": [{"geoid": k, "name": NAMES[k]} for k in kcodes], "rivers": []}''',
    '''         "states": [{"fips": l, "abbr": LAN_ABBR[l], "name": LAN_SHORT[l], "country": "SE"} for l in lcodes] + [{"fips": l, "abbr": ABBR_X[l], "name": _names_x[l], "country": l[:2]} for l in lcodes_x],
         "counties": [{"geoid": k, "name": NAMES[k]} for k in kcodes] + [{"geoid": k, "name": _names_x[k]} for k in kcodes_x], "rivers": []}''')
# counties.json: four countries
rep('''      ("income", "Median income", "usd", "SEK / year", "good", "scb", "Median total earned income, residents 20+, 2024 (SCB TAB3554)."),''',
    '''      ("country", "Country", "text", None, "neutral", "scb", "SE Sweden, NO Norway, FI Finland, DK Denmark."),
      ("eq_income", "Income per consumption unit", "usd", "€ / year", "good", "scb", "Median household disposable income per consumption unit, 2024, in euros at the 2024 average rate (SCB TAB1121; StatFin 14ww; DST IFOR22; Norway estimated from SSB 06944 and 09557)."),
      ("gini", "Gini", "float", "0–1", "bad", "scb", "Gini coefficient of disposable income per consumption unit, 2024 (SCB TAB1121; SSB 09114; StatFin 14ww; DST IFOR41)."),
      ("income", "Earned income (SE)", "usd", "€ / year", "good", "scb", "Sweden only: median total earned income, residents 20+, 2024 (SCB TAB3554)."),''')
rep('''for ki, k in enumerate(kcodes):
    mm = KM[k]
    cells = [i for i in range(size) if owner[i] >= 0 and kidx.get(k) in (cell_mix(i)[0] or {})]''',
    '''_cells_of = defaultdict(list)
for i in range(size):
    if owner_all[i] >= 0:
        for kk in (cell_mix(i)[0] or {}): _cells_of[kk].append(i)
for ki, k in enumerate(kcodes_all):
    mm = KM[k]
    cells = _cells_of.get(kidx_all[k], [])''')
rep('''            wt = cell_mix(i)[0][kidx[k]]; tot += wt * w['pct'][key][i] / 100; wsum += wt''',
    '''            wt = cell_mix(i)[0][kidx_all[k]]; tot += wt * w['pct'][key][i] / 100; wsum += wt''')
rep('''        elif key == 'name': v = NAMES[k]
        elif key == 'state': v = LAN_ABBR[k[:2]]''', '''        elif key == 'name': v = NAMES[k] if k in NAMES else _names_x[k]
        elif key == 'state': v = LAN_ABBR[k[:2]] if k in NAMES else ABBR_X[lan_of_x[k]]
        elif key == 'country': v = mm.get('country', 'SE')''')
rep('''W('counties', {"vintage": "SCB 2025",''', '''W('counties', {"vintage": "SCB, SSB, Statistics Finland, Statistics Denmark (2025)",''')
for a, b in [('"usd", "SEK / m² / year"', '"usd", "€ / m² / year"'), ('"usd", "SEK, mean sale"', '"usd", "€, mean sale"'),
             ('"usd", "SEK", "neutral", "scb", "Gross regional product 2024 ÷ population 2025 (SCB TAB3143)."',
              '"usd", "€", "neutral", "scb", "Gross regional product ÷ population, euros. Sweden: SCB TAB3143 (2024). Norway, Finland, Denmark: regional GDP (Eurostat NUTS 3; SSB 09391 mainland value added for Norway, 2023) shared out by jobs at the workplace (estimate)."'),
             ('"usd", "SEK / resident", "bad", "kolada", "Ekonomiskt bistånd, SEK per resident (Kolada N31001)."', '"usd", "€ / resident", "bad", "kolada", "Ekonomiskt bistånd, euros per resident (Kolada N31001)."'),
             ('"usd", "SEK / resident", "neutral", "kolada", "Kolada N09022."', '"usd", "€ / resident", "neutral", "kolada", "Kolada N09022, euros."')]:
    rep(a, b)
open('/tmp/se/build/data.py', 'w').write(src)
print('patched')
