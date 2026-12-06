# Executed inside data.py after extra_lenses.py: extend lens notes to Norway, Finland and Denmark, switch Income to the
# comparable measure, add Gini, and rebuild Largest party across four elections.
XMIX = (" Outside Sweden, residents are placed with the Meta/CIESIN High Resolution Settlement Layer (HRSL), scaled so each "
        "municipality sums to its official population.")
ABROAD = {
 'density': "Norway, Finland, Denmark: each municipality's official population (SSB 1 Jan 2026, Statistics Finland 31 Dec 2025, Statistics Denmark 1 Jan 2026) spread over its HRSL squares (Meta/CIESIN, 30 m, summed to 0.01°; a few corrupt Copenhagen pixels capped at 20,000/km²).",
 'age': "Norway and Denmark: mean computed from single-year ages (SSB 07459, 1 Jan 2026; DST FOLK1A, 2026Q1) plus half a year for exact age, which reproduces Statistics Finland's published averages; Finland: average age 2025 (StatFin 11ra).",
 'foreign_born': "Norway: immigrants (born abroad to two foreign-born parents) ÷ residents, 2026 (SSB 09817); Norway's count leaves out Norwegians born abroad. Finland: born abroad, 2025 (StatFin 11ra). Denmark: immigrants (HERKOMST 24+25) ÷ residents, 2026Q1 (DST FOLK1E).",
 'growth': "Norway: 1 Jan 2022 → 1 Jan 2026 (SSB 07459; history before the 2024 county split matched by name, Ålesund and Haram split by 2024 shares). Finland: 2021 → 2025 (StatFin 11ra). Denmark: 2022Q1 → 2026Q1 (DST FOLK1A).",
 'poverty': "Norway: persons below 60% of the national median (EU scale), 2024 (SSB 06947). Finland: at-risk-of-poverty rate, 2024 (StatFin 14ww). Denmark: persons in families below 60% of the median, 2024 (DST IFOR12P). Each line is relative to that country's own median.",
 'unemployment': "Not like-for-like across countries. Norway: registered fully unemployed ÷ labour force 15–74, Q4 2025 (SSB 13563). Finland: unemployed ÷ labour force 18–64 at year end 2024, register-based main activity (StatFin 115b), which runs higher than the survey rate. Denmark: gross unemployment, mean of 2025 months (DST AUP01).",
 'gdp_pc': "Norway, Finland, Denmark: regional GDP shared among municipalities by jobs at the workplace, an estimate. Finland and Denmark: Eurostat NUTS 3 GDP 2024 (nama_10r_3gdp). Norway: mainland value added at basic prices by fylke, 2023 (SSB 09391); offshore oil and gas (the continental shelf) is not in any fylke. Jobs at the workplace: SSB 12540 (2025), StatFin 115h (2024), DST PEND100 (2024). Euros at 2024 average rates.",
 'bachelors': "Norway: residents 16+ with university or college education, short or long, 2025 (SSB 09429; 16+ rather than 25–65, so shares read lower). Finland: ages 25–64 with bachelor, master or doctoral degree, 2024 (StatFin 12bq). Denmark: ages 25–64 with medium-cycle, bachelor, long-cycle or PhD education, 2025 (DST HFUDD11).",
 'turnout': "Each country's latest national election: Norway Storting September 2025 (ballots cast ÷ entitled, SSB 11691, 08093), Finland Eduskunta April 2023 (StatFin 13sy), Denmark Folketing 2026 (DST FVSTEM1).",
 'elder': "Norway 2026 (SSB 07459), Finland 2025 (StatFin 11ra), Denmark 2026Q1 (DST FOLK1A).",
 'church': "Norway: members of the Church of Norway ÷ residents, 2025 (SSB 12025). Finland: members of the Evangelical Lutheran Church, 2025 (StatFin 11ra). Denmark: members of the Folkekirke, 1 Jan 2026 (DST KM6). Sweden's figure is from 2021.",
 'life_exp': "Denmark: life expectancy at birth 2021–2025 (DST HISBK). Not published by municipality in Norway or Finland.",
 'forest': "Same ESA WorldCover method in all four countries.", 'farmland': "Same ESA WorldCover method in all four countries.",
 'developed': "Same ESA WorldCover method in all four countries.",
}
_by = {l['id']: l for l in lenses}
for lid, txt in ABROAD.items():
    l = _by.get(lid)
    if not l: continue
    l['description'] = l['description'].replace(PCTNOTE, '') + ' ' + txt + (XMIX if MIX.strip()[:20] in l['description'] else '') + PCTNOTE
if 'church' in _by:
    _by['church'].update(name='Folk church', unit='residents who are members of the Lutheran national church')
for l in lenses:
    if l['id'] in ABROAD and l['id'] not in ('forest', 'farmland', 'developed'): l['source'] = 'nordic'
    l['unit'] = l['unit'].replace('SEK', '€')
    if l['format'] == 'usd':
        l['description'] = l['description'].replace('SEK per resident', 'euros per resident') + ' Euros at the 2024 average rate (SEK 11.4325 per euro, Eurostat).'
    if l['id'] in ABROAD and l['id'] not in ('density', 'forest', 'farmland', 'developed'):
        l['domain'] = pctile(l['values'])
# Income: comparable measure in all four countries
_inc = _by['income']
_inc.update(source='nordic', name='Income', unit='median disposable income per consumption unit, € / year', values=lens_values('eq_income', digits=0),
            description=("Median household disposable income per consumption unit (equivalised, EU scale), 2024, in euros at 2024 average rates "
                         "(Eurostat: SEK 11.4325, NOK 11.629, DKK 7.4589). Sweden: SCB TAB1121, excluding capital gains. Finland: disposable cash "
                         "income per consumption unit (StatFin 14ww). Denmark: 5th decile limit of equivalised disposable income (DST IFOR22). "
                         "Norway: SSB publishes this median only for fylker (09557), so each kommune's median household after-tax income (06944) "
                         "is scaled by its fylke's ratio of the two, an estimate. Not adjusted for price levels: Eurostat's 2024 price level index for "
                         "actual individual consumption (EU = 100) is Denmark 142.8, Norway 134.1, Finland 127.2, Sweden 123.0 (prc_ppp_ind)." + MIX + XMIX + PCTNOTE))
_inc['domain'] = pctile(_inc['values'])
add('gini', 'prosperity', 'Inequality', 'l-poverty', '⚖️', 'Gini coefficient of disposable income per consumption unit', 'float', 'linear', 'bad',
    lens_values('gini', digits=3),
    ("Gini coefficient (0 = everyone has the same income, 1 = one person has all), 2024. Sweden: SCB TAB1121, excluding capital gains. "
     "Norway: SSB 09114. Finland: disposable cash income (StatFin 14ww). Denmark: DST IFOR41. Small municipalities swing with a few high incomes." + MIX + XMIX + PCTNOTE),
    'nordic')
_order = [l['id'] for l in lenses]; lenses.insert(_order.index('poverty') + 1, lenses.pop(_order.index('gini')))
# Largest party across four national elections
PARTY_X = {
 'NO': [('01', 'Ap', 'Labour (Arbeiderpartiet)', '#e4202c'), ('02', 'FrP', 'Progress (Fremskrittspartiet)', '#024c93'),
        ('03', 'H', 'Conservative (Høyre)', '#87add7'), ('05', 'Sp', 'Centre (Senterpartiet)', '#00843d'),
        ('06', 'SV', 'Socialist Left (SV)', '#b5317c'), ('55', 'R', 'Red (Rødt)', '#8b1a1a'), ('04', 'KrF', 'Christian Democrats (KrF)', '#f9b234'),
        ('07', 'V', 'Liberal (Venstre)', '#00807b'), ('08', 'MDG', 'Greens (MDG)', '#6a9325')],
 'FI': [('03', 'KOK', 'National Coalition (Kokoomus)', '#006288'), ('02', 'PS', 'Finns Party (Perussuomalaiset)', '#d4b100'),
        ('01', 'SDP', 'Social Democrats (SDP)', '#f54b4b'), ('04', 'KESK', 'Centre (Keskusta)', '#349a2b'), ('05', 'VIHR', 'Greens (Vihreät)', '#61bf1a'),
        ('06', 'VAS', 'Left Alliance (Vasemmistoliitto)', '#a8174e'), ('07', 'RKP', 'Swedish People\'s Party (RKP/SFP)', '#e8c547'),
        ('08', 'KD', 'Christian Democrats (KD)', '#18359b'), ('09', 'LIIKE', 'Movement Now (Liike Nyt)', '#b41f79')],
 'DK': [('5891', 'A', 'Social Democrats (A)', '#a82721'), ('5903', 'V', 'Venstre (V)', '#01438e'), ('5897', 'F', 'Socialist People\'s Party (F)', '#e07ea8'),
        ('5907', 'I', 'Liberal Alliance (I)', '#3fb2be'), ('1968075', 'Æ', 'Denmark Democrats (Æ)', '#5a9fd6'), ('5895', 'C', 'Conservatives (C)', '#00583c'),
        ('5905', 'Ø', 'Red–Green Alliance (Ø)', '#d0004d'), ('5893', 'B', 'Social Liberals (B)', '#733280'), ('1962293', 'M', 'Moderates (M)', '#b48cd2'),
        ('5899', 'O', 'Danish People\'s Party (O)', '#eac73e'), ('2559203', 'H', 'Citizens\' Party (H)', '#6b7b8c'), ('1487618', 'Å', 'The Alternative (Å)', '#2b8738')],
}
_lp = _by['largest_party']
_cats = list(_lp['categories'])
for c in _cats: c['name'] = c['name'] + ' (SE)' if not c['name'].endswith(')') else c['name']
_xcat = {}
for cc, lst in PARTY_X.items():
    for code, short, nm, col in lst:
        _xcat[f'{cc}:{code}'] = len(_cats); _cats.append({"id": f"{cc}-{short}", "name": f"{nm} ({cc})", "color": col})
for i in range(size):
    if not is_x(i): continue
    mix, _ = cell_mix(i); acc = Counter()
    for k, wt in mix.items():
        for p, v in (KM[kcodes_all[k]].get('xvotes') or {}).items():
            if p in _xcat: acc[p] += wt * v
    if acc: _lp['values'][i] = _xcat[max(acc, key=acc.get)]
_used = sorted(set(v for v in _lp['values'] if v is not None))
_remap = {old: new for new, old in enumerate(_used)}
_lp['values'] = [None if v is None else _remap[v] for v in _lp['values']]
_lp['categories'] = [_cats[o] for o in _used]; _lp['ramp'] = [c['color'] for c in _lp['categories']]; _lp['domain'] = [0, len(_used) - 1]
_lp['unit'] = 'party with the most votes, latest national election'; _lp['source'] = 'nordic'
_lp['description'] = ("The party with the largest share of valid votes in each country's latest national election: Sweden Riksdag 2026 (SCB TAB2706), "
                      "Norway Storting 2025 (SSB 08092), Finland Eduskunta 2023 (StatFin 13sw), Denmark Folketing 2026 (DST FVKOM). For a hex spanning "
                      "several municipalities, party shares are averaged with residents-in-hex weights first. Parties that are largest nowhere are not listed.")
for p, n, col in PARTIES:
    l = _by.get('vote_' + p.lower())
    if l: l['name'] = n + ' (SE)'
print('lenses with Nordic values:', sum(1 for l in lenses if any(l['values'][i] is not None for i in range(size) if is_x(i))), 'of', len(lenses))
