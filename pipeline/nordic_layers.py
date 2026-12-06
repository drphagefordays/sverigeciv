# Exec'd at the end of layers.py: map layers for Norway, Finland and Denmark, added to the Swedish files.
#   resources.json   nuclear, hydro, wind, thermal plants (NVE, Energiavirasto, Energistyrelsen, Wikidata), metal mines (GTK, Wikidata)
#   states.json      energy block for the 39 Nordic regions (mapped sites only)
#   infrastructure   Natural Earth roads and rail, Eurostat ports (2024) and airports (2025)
#   wonders.json     national parks and World Heritage sites (Wikidata), universities (SSB, StatFin, DST)
#   military.json    armed-forces bases (Wikidata)
#   world.json       rivers (Natural Earth)
XR = '/tmp/nord/raw/'
XW = json.load(open(f'{OUT}/world.json'))
OA, CA = XW['owner'], XW['county']
XST = XW['states']; XCO = XW['counties']
XCC = ('NO', 'FI', 'DK')
def xcountry(c): return XST[OA[c]]['country'] if c is not None and c >= 0 and OA[c] >= 0 else None
def xinfo(c):
    if c is None or c < 0: return {"county": None, "cbsa": None, "state": None}
    k = XCO[CA[c]]['geoid'] if CA[c] is not None and CA[c] >= 0 else None
    return {"county": k, "cbsa": k, "state": XST[OA[c]]['abbr'] if OA[c] >= 0 else None}
def xplace(x, y, rings=3, cc=None):
    ok = lambda b: b >= 0 and OA[b] >= 0 and XST[OA[b]]['country'] in (cc or XCC)
    c = cell_at(x, y)
    if c >= 0 and ok(c): return c
    seen = {c}; frontier = [c]
    for _ in range(rings):
        nxt = []
        for a in frontier:
            for b in nbs(a):
                if b in seen or b < 0: continue
                seen.add(b); nxt.append(b)
        cand = [b for b in nxt if ok(b)]
        if cand: return min(cand, key=lambda b: (center(b)[0] - x) ** 2 + (center(b)[1] - y) ** 2)
        frontier = nxt
    return None
def xsite(lon=None, lat=None, x=None, y=None, rings=3, cc=None):
    if x is None: x, y = ll2map(lon, lat)
    c = xplace(x, y, rings, cc)
    return {"x": round(x, 1), "y": round(y, 1), "cell": c, **xinfo(c)}
XCITY = {c['id']: c for c in json.load(open(f'{OUT}/cities.json')) if c.get('country') in XCC}
def ksite(code):
    c = XCITY.get(code)
    if not c: return None
    return {"x": c['x'], "y": c['y'], "cell": c['cell'], **xinfo(c['cell'])}
import unicodedata
def norm(s): return unicodedata.normalize('NFC', (s or '').strip().lower())
KNAME = defaultdict(dict)   # country -> normalised municipality name -> code
for co in XCO:
    g = co['geoid']
    if g[:2] in XCC:
        for nm in re.split(r'\s*[-–/]\s*|\s+-\s+', co['name']) + [co['name']]:
            if nm.strip(): KNAME[g[:2]].setdefault(norm(nm), g)
def kfind(cc, *texts):
    """Municipality code for the longest municipality name that appears as a word in any of the texts."""
    best = None
    for t in texts:
        t = norm(t)
        if not t: continue
        for nm, code in KNAME[cc].items():
            if len(nm) >= 2 and re.search(r'(^|[^\wåäöæø])' + re.escape(nm) + r'($|[^\wåäöæø])', t):
                if best is None or len(nm) > len(best[0]): best = (nm, code)
    return best[1] if best else None
WDX = json.load(open(XR + 'wd_layers.json'))
CTRY = {'Q20': 'NO', 'Q33': 'FI', 'Q35': 'DK'}
def wpt(s): a = s.split(); return float(a[0]), float(a[1])
NAMEOF = {co['geoid']: co['name'] for co in XCO}
X_SOURCES = set()

# ------------------------------------------------------------------ resources
res = json.load(open(f'{OUT}/resources.json'))
TYPES_X = {
 'thermal': dict(id='thermal', name='Thermal power plant', category='energy', emoji='🏭', icon='r-gas_plant', color='#e07b39', unit='MW', source='nordic_power',
                 description="Finland and Denmark: fuel-fired power stations (combined heat and power, condensing and reserve plants) of at least 100 MW electrical capacity. Finland: Energiavirasto's power plant register (22 May 2026, maximum electrical capacity). Denmark: Energistyrelsen's plant register for 2025 (electrical capacity), plus Avedøre from Wikidata, which that file lacks. Norway generates almost all its power from water and wind and keeps no comparable thermal register, so none are shown there. Sweden's combined heat and power is shown by generation instead (see Combined heat & power)."),
 'nickel': dict(id='nickel', name='Nickel mine', category='mineral', emoji='⚙️', icon='r-copper', color='#8fa3a6', unit='t ore/yr', source='gtk_mines',
                description="Finland: Terrafame's nickel-zinc-cobalt mine at Sotkamo, mining ore in 2025 (GTK/Tukes, Kaivosten malminlouhinta 2025). Finland publishes the annual ore tonnage of each mine only as a map, so no figure is given."),
 'chromium': dict(id='chromium', name='Chromium mine', category='mineral', emoji='🔩', icon='r-iron', color='#6f7d8c', unit='t ore/yr', source='gtk_mines',
                  description="Finland: Outokumpu's Kemi chrome mine, the EU's only chromite mine, mining ore in 2025 (GTK/Tukes 2025)."),
 'lithium': dict(id='lithium', name='Lithium mine', category='mineral', emoji='🔋', icon='r-lead_zinc', color='#b6c8d9', unit='t ore/yr', source='gtk_mines',
                 description="Finland: Keliber's Syväjärvi spodumene mine (Kaustinen), started 2025 (GTK/Tukes 2025)."),
 'titanium': dict(id='titanium', name='Titanium mine', category='mineral', emoji='⛰️', icon='r-iron', color='#9a8f86', unit='t ore/yr', source='wikidata_x',
                  description="Norway: Titania's Tellnes ilmenite mine in Sokndal, one of the world's largest titanium-ore mines."),
}
for t in res['types']:
    if t['id'] == 'nuclear': t['description'] += " Finland: Olkiluoto (TVO, units 1–3) and Loviisa (Fortum, 2 units), net maximum capacity from Energiavirasto's power plant register (22 May 2026). Norway and Denmark have no nuclear power."
    if t['id'] == 'hydro': t['description'] += " Norway: every hydropower station of at least 200 MW in NVE's register of stations in operation (maximum output), placed in its kommune. Finland's largest station (Imatra, 192 MW) is under the threshold; Denmark has no large hydro."
    if t['id'] == 'wind': t['description'] += " Norway: NVE's wind farms in operation (installed MW), placed in their kommune. Finland: wind farms in Energiavirasto's register, placed in the municipality or village named in their location; farms whose entry names no place we can locate (about 2.3 of Finland's 9.4 GW) are left off. Denmark: every grid-connected turbine in Energistyrelsen's turbine register (October 2026), offshore farms included. Same rule: a hex is shown at 100 MW or more."
    if t['id'] in ('chp', 'solar'): t['description'] += " Sweden only: Norway, Finland and Denmark publish no comparable municipal generation table, so their fuel-fired plants appear as Thermal power plants and solar is not mapped."
    if t['id'] == 'iron': t['description'] += " Norway: Rana Gruber (Mo i Rana). Its ore tonnage is not published by the Norwegian authorities, so no figure is given."
    if t['id'] in ('copper', 'gold', 'lead_zinc'): t['description'] += " Finland: mines with ore extraction in 2025 on GTK's map (data from Tukes); Finland publishes per-mine tonnage only as map symbols, so these sites carry no figure."
order = [t['id'] for t in res['types']]
for k in ('thermal',): res['types'].insert(order.index('solar') + 1, TYPES_X[k])
res['types'] += [TYPES_X[k] for k in ('nickel', 'chromium', 'lithium', 'titanium')]
xitems = []
def xitem(t, name, s, value, detail):
    if not s or s['cell'] is None: print('  unplaced', t, name); return
    xitems.append({"type": t, "name": name, "x": s['x'], "y": s['y'], "cell": s['cell'], "value": value, "detail": detail, "state": s['state'], "cbsa": s['cbsa']})
WDPOW = defaultdict(list)
for p in WDX['power']:
    WDPOW[norm(p['pLabel'])].append(p)
def wd_coord(*names):
    for n in names:
        for k in (norm(n), norm(n) + ' power station', norm(n) + ' hydroelectric power station', norm(n) + ' kraftverk', norm(n) + ' wind farm', norm(n) + ' vindpark'):
            if WDPOW.get(k): return wpt(WDPOW[k][0]['coord'])
    return None
# Finland register
FIP = json.load(open(XR + 'fi_plants.json'))['rows']
fi_loc = {}
FI_ALIAS = {'vuosaari': 'Helsinki', 'kellosaari': 'Helsinki', 'kuivaniemi': 'Ii', 'viinamäki ii': 'Ii', 'jakobstad': 'Pietarsaari', 'nastola': 'Lahti',
            'uimaharju': 'Joensuu', 'pensala': 'Uusikaarlepyy', 'lakiakangas': 'Kristiinankaupunki', 'polusjärv': 'Pori',
            'haapaniemi': 'Kuopio', 'kaukopää': 'Imatra', 'keljonlahti': 'Jyväskylä', 'kirkniemi': 'Lohja', 'lielahti': 'Tampere', 'suomenoja': 'Espoo'}
# Wind farms whose register entry names only a village or landmark: Wikidata places (Finland) with a single unambiguous coordinate
FI_PLACE = {'möksy': (24.2463, 63.0377), 'tahkoluoto': (21.4083, 61.6333), 'larsmo': (22.75, 63.75), 'posio': (28.1739, 66.1097), 'honkajoki': (22.2639, 61.9931),
            'santavuori': (22.4803, 62.6527), 'jeppo': (22.6167, 63.4), 'vihreäsaari': (25.411, 65.008), 'riutunkari': (25.2007, 65.0073), 'pjelax': (21.3638, 62.3926),
            'nuolivaara': (27.8833, 66.8667), 'kuolavaara': (25.7, 67.6333), 'keulakkopää': (25.8167, 67.6333), 'pajuperänkangas': (25.2722, 63.6303),
            'jäkäläkangas': (30.7333, 63.2747), 'kokkoneva': (24.3492, 63.2302), 'palma': (23.0149, 63.8251), 'kytölä': (25.7131, 61.0077),
            'pyhänkoski': (24.4279, 64.3514), 'varessäikkä': (24.8083, 64.8883), 'ajos': (24.5825, 65.6750), 'kantti': (22.5313, 62.0853),
            'torkkola': (22.0247, 63.0667), 'västervik': (21.5579, 63.1461), 'oulunsalo': (25.4167, 64.9333)}
def fi_site(r):
    nm, comp, town, post, loc, typ, mw, dec, fuel = r
    ll = wd_coord(nm, loc)
    alias = next((v for k, v in FI_ALIAS.items() if k in norm(f"{nm} {loc} {town}")), '')
    code = kfind('FI', alias, loc if isinstance(loc, str) else '', nm)   # the town and postcode columns are the owner's address, not the plant's
    if ll: return xsite(*ll, cc=('FI',)), code
    if code: return ksite(code), code
    t = norm(f"{nm} {loc}")
    for k, v in FI_PLACE.items():
        if k in t: return xsite(*v, cc=('FI',)), None
    return None, None
nuc = defaultdict(float)
for r in FIP:
    if r[5] == 'Nuclear energy': nuc['Olkiluoto' if r[0].startswith('Olkiluoto') else 'Loviisa'] += float(r[6] or 0)
NUC_X = {'Olkiluoto': ((21.4400, 61.2367), 'Teollisuuden Voima (TVO), units 1–3, Eurajoki'), 'Loviisa': ((26.3475, 60.3703), 'Fortum, units 1–2, Hästholmen')}
for nm, mw in nuc.items():
    xitem('nuclear', nm, xsite(*NUC_X[nm][0], cc=('FI',)), round(mw), NUC_X[nm][1])
X_SOURCES.add('energiavirasto')
for r in FIP:
    nm, comp, town, post, loc, typ, mw, dec, fuel = r
    mw = float(mw or 0)
    if typ in ('Separate electricity production', 'District heating CHP', 'Industry CHP') and mw >= 100:
        s, code = fi_site(r)
        kind = {'Separate electricity production': 'condensing/reserve', 'District heating CHP': 'district-heating CHP', 'Industry CHP': 'industrial CHP'}[typ]
        xitem('thermal', nm.strip(), s, round(mw), f"{comp.strip()}: {kind}" + (f", {fuel.lower()}" if fuel else ''))
# Norway hydro (NVE)
NVE = json.load(open(XR + 'nve.json'))
for nm, mw, kom, knr, yr, gwh, owner_, typ in NVE['hydro']:
    if mw < 200: continue
    code = 'NO' + knr if ('NO' + knr) in XCITY else kfind('NO', kom)
    ll = wd_coord(nm, nm + ' kraftstasjon')
    s = xsite(*ll, cc=('NO',)) if ll else ksite(code)
    xitem('hydro', nm, s, round(mw), f"{owner_.title() if owner_ else ''}, {round(gwh)} GWh in a normal year" + (f", in service {yr}" if yr else ''))
X_SOURCES.add('nve')
# Wind: NVE farms, Energiavirasto farms, Energistyrelsen turbines, summed per hex
WUN = []
xw = defaultdict(lambda: {'mw': 0.0, 'n': 0, 'farms': 0, 'nk': True, 'names': Counter(), 'years': [], 'xs': [], 'ys': [], 'off': 0.0})
def wadd(s, mw, name, n=None, yr=None, w=None, off=False):
    if not s or s['cell'] is None: print('  wind unplaced', name, round(mw, 1)); WUN.append(mw); return
    d = xw[s['cell']]; d['mw'] += mw; d['n'] += n or 0; d['farms'] += 1; d['nk'] = d['nk'] and n is not None; d['names'][name] += mw
    if yr: d['years'].append(int(yr))
    d['xs'].append(s['x']); d['ys'].append(s['y'])
    if off: d['off'] += mw
for nm, mw, kom, fylke, yr, gwh, nturb, owner_ in NVE['wind']:
    code = kfind('NO', kom.split(',')[0])
    ll = wd_coord(nm, nm + ' vindkraftverk', nm + ' vindpark')
    wadd(xsite(*ll, cc=('NO',)) if ll else ksite(code), mw, nm, nturb or 1, yr)
for r in FIP:
    if r[5] == 'Wind power' and float(r[6] or 0) > 0:
        s, code = fi_site(r)
        wadd(s, float(r[6]), r[0].strip())
X_SOURCES.add('ens')
UTM32 = pyproj.Transformer.from_crs(25832, 4326, always_xy=True)
DKW = json.load(open(XR + 'dk_wind.json'))
for kw, n, ux, uy, y0, y1, kom, gwh, typ in DKW['cells']:
    lon, lat = UTM32.transform(ux, uy)
    x, y = ll2map(lon, lat)
    c = xplace(x, y, 4, ('DK',))
    off = typ == 'HAV'
    if c is None: print('  dk wind cell unplaced', kom, kw); continue
    land = NAMEOF.get(xinfo(c)['county'], 'Denmark')
    nm = f"Offshore wind off {land}" if off else NAMEOF.get('DK' + kom.zfill(3), land) + ' wind turbines'
    wadd({"x": round(x, 1), "y": round(y, 1), "cell": c}, kw / 1000, nm, n, y1 if y1 and y1 < 9999 else None, off=off)
print('wind unplaced MW', round(sum(WUN)), 'of', round(sum(d['mw'] for d in xw.values()) + sum(WUN)))
for c, d in xw.items():
    if d['mw'] < 100: continue
    top = [p for p, _ in d['names'].most_common(3)]
    name = top[0] + (f" and {len(d['names']) - 1} more" if len(d['names']) > 1 else '')
    yrs = f", built {min(d['years'])}–{max(d['years'])}" if d['years'] else ''
    off = f", {round(d['off'])} MW offshore" if d['off'] else ''
    s = {"x": round(sum(d['xs']) / len(d['xs']), 1), "y": round(sum(d['ys']) / len(d['ys']), 1), "cell": c, **xinfo(c)}
    cnt = f"{d['n']} turbines" if d['nk'] else f"{d['farms']} wind farms"
    xitem('wind', name, s, round(d['mw']), f"{cnt}{yrs}{off}")
# Thermal plants in Denmark: Energistyrelsen's plant register 2025 (stamdata, electrical capacity ≥ 100 MW); Avedøre is missing from that file and
# comes from Wikidata. Norway's few fuel-fired plants are left out: NVE keeps no thermal register like its hydro and wind ones.
DK_THERMAL = [('Studstrup Power Station', 357, 'Ørsted: central CHP, wood pellets (ENS stamdata 2025)', (10.3487, 56.2509)),
              ('Skærbæk Power Station', 385, 'Ørsted: central CHP, wood chips (ENS stamdata 2025)', (9.6290, 55.5170)),
              ('Asnæs Power Station', 142, 'Ørsted: central CHP, wood chips (ENS stamdata 2025)', (11.0855, 55.6610))]
for nm, mw, det, ll in DK_THERMAL: xitem('thermal', nm, xsite(*ll, cc=('DK',)), mw, det)
for p in WDX['power']:
    if p['pLabel'] == 'Avedøre Power Station':
        xitem('thermal', 'Avedøre Power Station', xsite(*wpt(p['coord']), cc=('DK',)), 815, 'Ørsted: central CHP, units 1–2 (capacity from Wikidata; not in the ENS 2025 file)'); break
X_SOURCES.add('wikidata_x')
# Metal mines: Finland (GTK map of ore mining in 2025), Norway (Wikidata)
MINES_X = [('Kittilä', 'gold', 'Agnico Eagle: gold (Suurikuusikko)', (25.4095, 67.9020)), ('Kevitsa', 'copper', 'Boliden: nickel, copper, cobalt, PGM', (26.9667, 67.6833)),
           ('Kemi', 'chromium', 'Outokumpu: chromite (Elijärvi)', (24.9436, 65.8456)), ('Terrafame', 'nickel', 'Terrafame: nickel, zinc, cobalt (Sotkamo)', (28.0167, 63.9833)),
           ('Sotkamo silver mine', 'lead_zinc', 'Sotkamo Silver: silver, gold, lead, zinc (Hopeakaivos)', (28.3667, 64.2833)),
           ('Syväjärvi', 'lithium', 'Keliber: spodumene (lithium), Kaustinen', (23.6667, 63.4167)), ('Hosko', 'gold', 'Endomines: gold, Ilomantsi', (31.0500, 62.6500)),
           ('Pampalo', 'gold', 'Endomines: gold, Ilomantsi', (31.1500, 63.0167)), ('Jokisivu', 'gold', 'Dragon Mining: gold, Huittinen', (22.7000, 61.1000)),
           ('Rana Gruber', 'iron', 'Rana Gruber: iron ore (Ørtfjell), Rana', (14.7167, 66.3333)), ('Tellnes', 'titanium', 'Titania (Kronos): ilmenite, Sokndal', (6.4164, 58.3369))]
WDM = {norm(m['pLabel']): m for m in WDX['mines'] if not m.get('endt')}
for nm, typ, det, ll in MINES_X:
    m = WDM.get(norm(nm)) or WDM.get(norm(nm + ' mine'))
    if m: ll = wpt(m['coord'])
    xitem(typ, nm, xsite(*ll, rings=4), None, det)
X_SOURCES.add('gtk_mines')
TYPE_RANK = {t['id']: i for i, t in enumerate(res['types'])}
res['items'] += xitems
res['items'].sort(key=lambda it: (TYPE_RANK[it['type']], -(it['value'] or 0)))
summ_nat = {t['id']: {"count": 0, "value": 0, "unit": t['unit']} for t in res['types']}
summ_st = defaultdict(dict); summ_cc = {cc: {} for cc in ('SE',) + XCC}
abbr_cc = {s['abbr']: s['country'] for s in XST}
for it in res['items']:
    summ_nat[it['type']]['count'] += 1; summ_nat[it['type']]['value'] += it['value'] or 0
    st = summ_st[it['state']].setdefault(it['type'], {"count": 0, "value": 0, "unit": summ_nat[it['type']]['unit']})
    st['count'] += 1; st['value'] += it['value'] or 0
    cs = summ_cc[abbr_cc.get(it['state'], 'SE')].setdefault(it['type'], {"count": 0, "value": 0, "unit": summ_nat[it['type']]['unit']})
    cs['count'] += 1; cs['value'] += it['value'] or 0
res['summary']['national'] = summ_nat; res['summary']['states'] = dict(summ_st); res['summary']['countries'] = summ_cc
res['summary']['note'] = ("Totals of the mapped sites only: each type has a size threshold (see its description), so these are not a region's or a country's full capacity or output. "
                          "Generation below is every plant's 2024 output, from Eurostat.")
res['summary']['capacity_x'] = {"NO": {"hydro_mw": round(NVE['hydro_total_mw']), "hydro_normal_gwh": round(NVE['hydro_total_gwh']), "hydro_stations": NVE['hydro_n'],
                                       "wind_mw": round(sum(w[1] for w in NVE['wind'])), "source": "NVE, stations in operation"},
                                "FI": {k: round(v) for k, v in {"nuclear_mw": sum(float(r[6] or 0) for r in FIP if r[5] == 'Nuclear energy'),
                                       "hydro_mw": sum(float(r[6] or 0) for r in FIP if r[5] == 'Hydro power'), "wind_mw": sum(float(r[6] or 0) for r in FIP if r[5] == 'Wind power'),
                                       "chp_mw": sum(float(r[6] or 0) for r in FIP if 'CHP' in (r[5] or '')), "solar_mw": sum(float(r[6] or 0) for r in FIP if r[5] == 'Solar')}.items()},
                                "DK": {"wind_mw": round(DKW['total_kw'] / 1000), "offshore_wind_mw": round(DKW['offshore_kw'] / 1000), "turbines": DKW['n'], "source": "Energistyrelsen turbine register"}}
res['summary']['capacity_x']['FI']['source'] = "Energiavirasto power plant register (plants ≥ 1 MW)"
_EL = json.load(open('/tmp/nord/raw/eurostat_elec.json'))['data']
res['summary']['generation_x'] = {}
for _cc, _o in _EL.items():
    _g = {"hydro": _o['RA100'], "nuclear": _o['N900H'], "wind": _o['RA300'], "solar": _o['RA420'], "bio": _o['BIOE'], "fossil": _o['FE']}
    _g['other'] = max(0, _o['TOTAL'] - sum(_g.values())); _g['total'] = _o['TOTAL']
    res['summary']['generation_x'][_cc] = {k: round(v) for k, v in _g.items()}
res['summary']['generation_x_note'] = ("Gross electricity production, 2024, GWh (Eurostat nrg_bal_peh). Fossil includes non-renewable waste and peat; "
                                        "bioenergy includes renewable waste; other is mostly pumped-storage output.")
W('resources', res)
print('nordic resources', Counter(it['type'] for it in xitems))
# states.json energy for the Nordic regions
states = json.load(open(f'{OUT}/states.json'))
mwtypes = [t['id'] for t in res['types'] if t['unit'] == 'MW']
for s in states:
    if s.get('country') not in XCC and not str(s.get('fips', '')).startswith(XCC): continue
    mw = {k: 0 for k in mwtypes}; n = {k: 0 for k in mwtypes}
    for it in xitems:
        if it['state'] == s['abbr'] and it['type'] in mw: mw[it['type']] += it['value'] or 0; n[it['type']] += 1
    s['energy'] = {"unit": "MW", "total": sum(mw.values()), "by_type": mw, "sites": n, "generation_gwh": None, "generation_year": None,
                   "note": "MW counts only the mapped sites in resources.json (each type's threshold applies), not the region's total capacity. No regional generation table is used for Norway, Finland or Denmark."}
json.dump(states, open(f'{OUT}/states.json', 'w'), ensure_ascii=False, separators=(',', ':'))

# ------------------------------------------------------------------ infrastructure
infra = json.load(open(f'{OUT}/infrastructure.json'))
XBOX = (4.0, 54.4, 31.8, 71.3)
def xinbox(l): return any(XBOX[0] <= x <= XBOX[2] and XBOX[1] <= y <= XBOX[3] for x, y in l)
def xland(c): return c >= 0 and OA[c] >= 0 and XST[OA[c]]['country'] in XCC
def xok(a, b): return (xland(a) or xland(b)) and OA[a] != -2 and OA[b] != -2 and (OA[a] >= 0 or OA[b] >= 0)
ROADW = {'NO': 'Riksvei', 'FI': 'Valtatie', 'DK': 'Primærrute'}
have_r = {(a, b) for a, b, *_ in infra['roads']}; have_l = {(a, b) for a, b, *_ in infra['rail']}
xroads, xrail = {}, {}
for f in json.load(open(RAW + 'ne/ne_10m_roads.geojson', encoding='utf-8'))['features']:
    p = f['properties']; g = f['geometry']
    if not g or 'Ferry' in (p.get('type') or ''): continue
    ls = [l for l in ne_lines(g) if xinbox(l)]
    if not ls: continue
    eroad = (p.get('prefix') == 'E')
    if not eroad and (p.get('scalerank') or 99) > 8: continue
    cls = 0 if eroad else 1
    lbl = (p.get('label') or '').strip() or None
    for l in ls:
        run = line_runs(l)
        for a, b in zip(run, run[1:]):
            if a == b or b not in nbs(a) or not xok(a, b): continue
            key = (min(a, b), max(a, b))
            if key in have_r: continue
            cc = xcountry(a) if xland(a) else xcountry(b)
            name = lbl if eroad else (f"{ROADW.get(cc, 'Road')} {lbl}" if lbl and lbl.isdigit() else lbl)
            if key not in xroads or cls < xroads[key][0]: xroads[key] = (cls, name)
for f in json.load(open(RAW + 'ne/ne_10m_railroads.geojson', encoding='utf-8'))['features']:
    p = f['properties']; g = f['geometry']
    if not g: continue
    ls = [l for l in ne_lines(g) if xinbox(l)]
    if not ls: continue
    tier = 0 if (p.get('scalerank') or 99) <= 6 else 1
    for l in ls:
        run = line_runs(l)
        for a, b in zip(run, run[1:]):
            if a == b or b not in nbs(a) or not xok(a, b): continue
            key = (min(a, b), max(a, b))
            if key in have_l: continue
            if key not in xrail or tier < xrail[key]: xrail[key] = tier
infra['roads'] += [[a, b, c, n] for (a, b), (c, n) in sorted(xroads.items())]
infra['rail'] += [[a, b, t] for (a, b), t in sorted(xrail.items())]
print('nordic road links', len(xroads), 'rail links', len(xrail))
EUT = json.load(open(XR + 'eurostat_transport.json'))
WDPORT = {}
for p in WDX['ports']:
    if p.get('loc'): WDPORT.setdefault(p['loc'].replace(' ', ''), p)
PORT_FIX = {'FI_0FISKV': ('Porvoo', (25.55, 60.30)), 'FI_0FI002': (None, None), 'FI_0FIRAA': ('Raahe', (24.40, 64.69)), 'FI_0FIRTR': (None, None),
            'FI_0FITOR': ('Tornio', (24.13, 65.80)), 'FI_0FIKVH': ('Raasepori', (23.23, 59.95)), 'FI_0FIPAR': ('Parainen', (22.30, 60.30)),
            'NO_0NOGVL': ('Porsgrunn', (9.65, 59.10)), 'NO_0NOKAS': ('Karmøy', (5.28, 59.33)), 'NO_0NOBRG': ('Fredrikstad', (10.95, 59.20)),
            'NO_0NOMQN': ('Rana', (14.13, 66.31)), 'NO_0NORNA': ('Rana', (14.13, 66.31)), 'NO_0NOTRD': ('Trondheim', (10.40, 63.44)),
            'NO_0NOKSU': ('Kristiansund', (7.73, 63.11)), 'NO_0NOGUL': ('Gulen', (5.03, 60.80)), 'NO_0NOMOD': ('Modalen', (5.80, 60.84)),
            'DK_0DKSTT': ('Kalundborg', (11.08, 55.68)), 'DK_0DKROR': ('Aalborg', (10.02, 57.06)), 'DK_0DKAIT': ('Kalundborg', (11.03, 55.67)),
            'DK_0DKASV': ('Kalundborg', (11.08, 55.66)), 'DK_0DKEIT': ('Aabenraa', (9.43, 55.02)), 'DK_0DKENS': ('Aabenraa', (9.43, 55.02)),
            'DK_0DKGFH': ('Kalundborg', (11.03, 55.67)), 'DK_0DKSIT': ('Slagelse', (11.25, 55.21)), 'DK_0DKSTG': ('Slagelse', (11.25, 55.21)),
            'DK_0DKROF': ('Lolland', (11.35, 54.66)), 'DK_0DKTHR': ('Lolland', (11.35, 54.66)), 'DK_0DKFRC': ('Fredericia', (9.76, 55.56)),
            'DK_0DKSVV': ('Halsnæs', (12.02, 55.97)), 'DK_0DKVSV': ('Aalborg', (10.15, 57.07)), 'DK_0DKSSV': ('Aarhus', (10.35, 56.25)),
            'DK_0DKAVE': ('Hvidovre', (12.46, 55.60)), 'DK_0DKARH': ('Hvidovre', (12.46, 55.60)),
            'NO_0NOBNN': ('Brønnøy', (12.21, 65.47)), 'NO_0NOFRO': ('Kinn', (5.03, 61.60)), 'NO_0NOMJF': ('Vefsn', (13.19, 65.84)), 'NO_0NOSVE': ('Bremanger', (5.30, 61.77)),
            'DK_0DKGRE': ('Norddjurs', (10.93, 56.41)), 'DK_0DKTYB': ('Lemvig', (8.22, 56.70))}
xports = []
for cc in ('fi', 'no', 'dk'):
    g = EUT['go_' + cc]; lab = g['lab']
    tot = defaultdict(dict)
    for code, d, t, v in g['rows']: tot[code][d] = v
    pax = defaultdict(float)
    for code, d, t, v in EUT['pa_' + cc]['rows']:
        if d == 'TOTAL': pax[code] += v
    for code, d in tot.items():
        if '_' not in code or code.endswith(('888', '001')) or code in ('FI_0FI002', 'FI_0FIRTR'): continue
        tons = (d.get('TOTAL') or 0) * 1000
        if tons < 1e6: continue
        lc = code.split('_')[1][1:]
        name = lab[code]
        fix = PORT_FIX.get(code)
        if lc in WDPORT: s = xsite(*wpt(WDPORT[lc]['coord']), rings=3, cc=(cc.upper(),))
        elif fix and fix[1]: s = xsite(*fix[1], rings=3, cc=(cc.upper(),))
        else:
            k = kfind(cc.upper(), name.split('(')[0].split(',')[0])
            s = ksite(k) if k else None
        if not s or s['cell'] is None: print('  port unplaced', code, name); continue
        xports.append({"id": lc.lower(), "name": name, "type": "coastal", "tons": round(tons), "domestic": None, "foreign": None, "imports": None, "exports": None,
                       "unloaded": round(d['IN'] * 1000) if d.get('IN') is not None else None, "loaded": round(d['OUT'] * 1000) if d.get('OUT') is not None else None,
                       "passengers": round(pax[code] * 1000) if code in pax else None, "year": 2024, "country": cc.upper(), **s})
X_SOURCES.add('eurostat_transport')
infra['ports'] = sorted(infra['ports'] + xports, key=lambda p: -p['tons'])
for i, p in enumerate(infra['ports']): p['rank'] = i + 1
ICAO_LL = {}
for a in WDX['air']: ICAO_LL.setdefault(a['icao'], (wpt(a['coord']), a['pLabel']))
air = EUT['air']; alab = air['lab']
ap = defaultdict(dict)
for r in air['rows']: ap[r[3]][r[6]] = r[7]
xair = []
for code, yrs in ap.items():
    cc, icao = code.split('_')
    if cc not in XCC or '2025' not in yrs: continue
    if icao not in ICAO_LL: print('  airport without coordinates', code); continue
    (lon, lat), label = ICAO_LL[icao]
    tot = int(yrs['2025'])
    hub = 'L' if tot >= 5e6 else 'M' if tot >= 1e6 else 'S' if tot >= 1e5 else 'N'
    s = xsite(lon, lat, rings=3, cc=(cc,))
    if s['cell'] is None: print('  airport unplaced', code); continue
    city = alab[code].replace(' airport', '').title()
    xair.append({"id": icao, "name": label, "city": city, "hub": hub, "enplanements": tot, "enplanements_prev": int(yrs['2024']) if '2024' in yrs else None,
                 "passengers": tot, "international": None, "domestic": None, "landings": None, "cargo_lbs": None, "year": 2025, "country": cc, **s})
infra['airports'] = sorted(infra['airports'] + xair, key=lambda a: -a['enplanements'])
infra['vintage']['ports_x'] = "Eurostat mar_go_am_no/fi/dk (gross weight of goods handled, 2024) and mar_pa_qm_* (passengers, 2024)"
infra['vintage']['airports_x'] = "Eurostat avia_paoa (passengers carried, 2025)"
infra['sources'] = infra['sources'] + ['eurostat_transport', 'wikidata_x']
infra['rules']['roads'] += (" Norway, Finland and Denmark use the same Natural Earth layer and classes (E-roads first; riksvei, valtatie and primærrute among the second class).")
infra['rules']['rail'] += (" The same Natural Earth rule applies in Norway, Finland and Denmark.")
infra['rules']['ports'] += (" Norway, Finland and Denmark: every port with at least 1 million tonnes handled in 2024 in Eurostat's port statistics (goods loaded + unloaded), "
                            "placed by its UN/LOCODE on Wikidata or at the named town; passengers are the 2024 quarterly totals. Bergen includes the Mongstad and Sture oil terminals.")
infra['rules']['airports'] += (" Norway, Finland and Denmark: every airport with 2025 data in Eurostat's airport table (passengers carried, arriving + departing, the same convention), "
                               "placed by its ICAO code on Wikidata. Eurostat leaves out the smallest airports, so Norway's short-runway network is incomplete.")
W('infrastructure', infra)
print('nordic ports', len(xports), 'airports', len(xair))

# ------------------------------------------------------------------ wonders
wd = json.load(open(f'{OUT}/wonders.json'))
parks = {}
for p in WDX['parks'] + json.load(open(XR + 'wd_fi_parks.json')):
    cc = CTRY.get(p['ctry'])
    if cc not in XCC: continue
    a = float(p['area']) / 1e6 if p.get('area') else None
    if p['p'] not in parks: parks[p['p']] = {'name': p['pLabel'], 'cc': cc, 'coord': p['coord'], 'areas': [], 'inc': p.get('inc')}
    if a: parks[p['p']]['areas'].append(a)
    if p.get('inc') and (not parks[p['p']]['inc'] or p['inc'] < parks[p['p']]['inc']): parks[p['p']]['inc'] = p['inc']
PARK_AREA_FIX = {'Wadden Sea National Park': 1459.0}   # Wikidata carries 1.466 km² (m² entered as km²); Nationalpark Vadehavet: 1,459 km²
xw_ = []
for cc in XCC:
    lst = []
    for q, p in parks.items():
        if p['cc'] != cc: continue
        lon, lat = wpt(p['coord'])
        if lat > 71.5: continue   # Svalbard parks lie off the map
        area = PARK_AREA_FIX.get(p['name']) or (max(p['areas']) if p['areas'] else None)
        lst.append((area or 0, q, p, lon, lat))
    lst.sort(key=lambda t: -t[0])
    for rank_, (area, q, p, lon, lat) in enumerate(lst, 1):
        s = xsite(lon, lat, rings=3, cc=(cc,))
        if s['cell'] is None: print('  park unplaced', p['name']); continue
        short_ = re.sub(r'\s*[Nn]ational [Pp]ark$', '', p['name']).replace('National Park ', '')
        yr = int(p['inc'][:4]) if p.get('inc') else None
        xw_.append({"id": f"np-{q.lower()}", "name": p['name'], "short": short_, "kind": "natural", "rule": "national_park", "rank": rank_, "country": cc,
                    "metrics": {"visits": None, "year": yr, "area_km2": round(area, 1) if area else None, "land_km2": None, "forest_km2": None,
                                "unit_type": {'NO': 'Nasjonalpark', 'FI': 'Kansallispuisto', 'DK': 'Nationalpark'}[cc], "established": yr, "manager": None, "iucn": None},
                    **s, "cells": None, "curated": False})
WHS_X = [('NO', 'Bryggen', 'Bryggen, Bergen', 1979, 'landmark', (5.3233, 60.3975)), ('NO', 'Urnes', 'Urnes Stave Church', 1979, 'landmark', (7.3225, 61.2981)),
         ('NO', 'Røros', 'Røros Mining Town and the Circumference', 1980, 'landmark', (11.3856, 62.5739)), ('NO', 'Alta', 'Rock Art of Alta', 1985, 'landmark', (23.1878, 69.9469)),
         ('NO', 'Vegaøyan', 'Vegaøyan – The Vega Archipelago', 2004, 'natural', (11.9000, 65.6333)), ('NO', 'Struve (Hammerfest)', 'Struve Geodetic Arc', 2005, 'landmark', (23.6812, 70.6707)),
         ('NO', 'Vestnorsk fjordlandskap', 'West Norwegian Fjords – Geirangerfjord and Nærøyfjord', 2005, 'natural', (6.9777, 60.9658)),
         ('NO', 'Rjukan–Notodden', 'Rjukan–Notodden Industrial Heritage Site', 2015, 'landmark', (8.5936, 59.8786)),
         ('FI', 'Suomenlinna', 'Fortress of Suomenlinna', 1991, 'landmark', (24.9844, 60.1436)), ('FI', 'Vanha Rauma', 'Old Rauma', 1991, 'landmark', (21.5132, 61.1283)),
         ('FI', 'Petäjävesi', 'Petäjävesi Old Church', 1994, 'landmark', (25.1839, 62.2501)), ('FI', 'Verla', 'Verla Groundwood and Board Mill', 1996, 'landmark', (26.6400, 61.0620)),
         ('FI', 'Sammallahdenmäki', 'Bronze Age Burial Site of Sammallahdenmäki', 1999, 'landmark', (21.7752, 61.1177)),
         ('FI', 'Merenkurkku', 'Kvarken Archipelago (with Sweden\'s High Coast)', 2006, 'natural', (21.3000, 63.2500)), ('FI', 'Struve (Aavasaksa)', 'Struve Geodetic Arc', 2005, 'landmark', (23.7114, 66.3936)),
         ('DK', 'Jelling', 'Jelling Mounds, Runic Stones and Church', 1994, 'landmark', (9.4197, 55.7565)), ('DK', 'Roskilde Domkirke', 'Roskilde Cathedral', 1995, 'landmark', (12.0803, 55.6427)),
         ('DK', 'Kronborg', 'Kronborg Castle', 2000, 'landmark', (12.6219, 56.0386)), ('DK', 'Vadehavet', 'Wadden Sea', 2014, 'natural', (8.5500, 55.1500)),
         ('DK', 'Stevns Klint', 'Stevns Klint', 2014, 'natural', (12.4500, 55.2822)), ('DK', 'Christiansfeld', 'Christiansfeld, a Moravian Church Settlement', 2015, 'landmark', (9.4831, 55.3567)),
         ('DK', 'Parforcejagtlandskabet', 'The par force hunting landscape in North Zealand', 2015, 'landmark', (12.3578, 55.9136)),
         ('DK', 'Trelleborg', 'Viking-Age Ring Fortresses', 2023, 'landmark', (11.2653, 55.3942)), ('DK', 'Møns Klint', 'Møns Klint', 2025, 'natural', (12.5522, 54.9642)),
         ('DK', 'Limfjorden', 'The Bony Fish Fossils of the Western Limfjord', 2026, 'natural', (8.7520, 56.8956))]
# Inscription years: the Wikidata heritage-designation start dates (P1435/P580), except Wadden Sea (Danish part 2014, Wikidata gives 2009 for the German–Dutch inscription)
# and Kvarken (2006 extension of the High Coast, 2000). Greenland's sites (Ilulissat, Kujataa, Aasivissuit–Nipisat) lie off the map.
for rank_, (cc, short_, en, yr, kind, ll) in enumerate(sorted(WHS_X, key=lambda t: t[2]), 1):
    s = xsite(*ll, rings=4, cc=(cc,))
    if s['cell'] is None: print('  whs unplaced', en); continue
    xw_.append({"id": "whs-" + cc.lower() + "-" + re.sub(r'\W+', '-', short_.lower()).strip('-'), "name": en, "short": short_, "kind": kind, "rule": "world_heritage", "rank": rank_,
                "country": cc, "metrics": {"inscribed": yr, "listed_as": en}, **s, "cells": None, "curated": True})
for line in open(XR + 'x_universities.txt', encoding='utf-8'):
    if line.startswith('#') or not line.strip(): continue
    cc, nm, short_, stu, yr, src, lon, lat = line.strip().split('|')
    s = xsite(float(lon), float(lat), rings=3, cc=(cc,))
    xw_.append({"id": "uni-" + re.sub(r'\W+', '-', nm.lower()).strip('-'), "name": nm, "short": short_, "kind": "university", "rule": "research_university",
                "rank": None, "country": cc, "metrics": {"rd_usd": None, "total_cost_sek": None, "students": int(stu), "year": int(yr), "note": f"Students: {src}"},
                **s, "cells": None, "curated": False})
for cc in XCC:
    us = sorted([w_ for w_ in xw_ if w_['rule'] == 'research_university' and w_['country'] == cc], key=lambda w_: -w_['metrics']['students'])
    for i, w_ in enumerate(us, 1): w_['rank'] = i
wd['wonders'] += xw_
for r_ in wd['rules']:
    if r_['id'] == 'national_park': r_['text'] += " Norway, Finland and Denmark: every national park on Wikidata (Svalbard's lie off the map), ranked by area within each country; Wikidata areas, inception years."
    if r_['id'] == 'world_heritage': r_['text'] += " Norway (8), Finland (7) and Denmark (11 on the mainland) are listed with their inscription years; Struve Arc stations are placed at Hammerfest and Aavasaksa, the Wadden Sea at Rømø, the ring fortresses at Trelleborg."
    if r_['id'] == 'research_university': r_['text'] += " Norway, Finland and Denmark publish no comparable cost table here, so their six largest universities are shown by enrolled students (SSB 08585, StatFin 136d, DST INST20; 2025)."
wd['vintage']['parks_x'] = "Wikidata national parks (P31 Q46169), retrieved 2026-12-06"
wd['vintage']['universities_x'] = "SSB 08585, Statistics Finland 136d, DST INST20 (students, 2025)"
wd['national']['countries'] = {cc: {"national_parks": sum(1 for w_ in xw_ if w_['country'] == cc and w_['rule'] == 'national_park'),
                                    "world_heritage_sites": sum(1 for w_ in xw_ if w_['country'] == cc and w_['rule'] == 'world_heritage')} for cc in XCC}
wd['sources'] = wd['sources'] + ['wikidata_x', 'ssb', 'statfin', 'dst']
W('wonders', wd)
print('nordic wonders', Counter((w_['country'], w_['rule']) for w_ in xw_))

# ------------------------------------------------------------------ military
mil = json.load(open(f'{OUT}/military.json'))
COMP = {'airbase': 'air_force', 'naval base': 'navy', 'military base': 'army', 'military installation': 'joint'}
seen = set(); xinst = []
for m in WDX['mil']:
    cc = CTRY.get(m['ctry'])
    if cc not in XCC or m['typeLabel'] not in COMP or m.get('endt') or m['p'] in seen: continue
    if re.match(r'^Q\d+$', m['pLabel']) or re.search(r'[Ff]ortress|festning|Airport$|Airfield$', m['pLabel']): continue
    seen.add(m['p'])
    s = xsite(*wpt(m['coord']), rings=3, cc=(cc,))
    if s['cell'] is None: print('  base unplaced', m['pLabel']); continue
    xinst.append({"id": "x-" + m['p'].lower(), "name": m['pLabel'], "short": m['pLabel'], "component": COMP[m['typeLabel']], "joint": m['typeLabel'] == 'military installation',
                  "kind": "unit", "status": "act", "tier": "base", "curated": False, "area_km2": None, "cells": None, "garrison": None, "country": cc,
                  **s, "state_filed": s['state']})
mil['installations'] += xinst
mil['vintage']['installations_x'] = "Wikidata military bases, air bases, naval bases and installations with no dissolution date, retrieved 2026-12-06"
mil['rules']['installations'] += (" Norway, Finland and Denmark: bases on Wikidata (military base, air base, naval base, military installation) without a dissolution date, "
                                  "all shown as bases; none of the three publishes a per-base list or headcount in a form used here, and no Encampment tier is given to their towns.")
mil['sources'] = mil['sources'] + ['wikidata_x']
W('military', mil)
print('nordic bases', Counter(i['country'] for i in xinst))

# ------------------------------------------------------------------ disasters: Sweden only
dis = json.load(open(f'{OUT}/disasters.json'))
dis['coverage'] = "Sweden only. Norway, Finland and Denmark publish no rescue-service call-out statistics by municipality and event type comparable to MCF's, so this layer is blank there."
W('disasters', dis)

# ------------------------------------------------------------------ rivers (world.json)
XW = json.load(open(f'{OUT}/world.json'))
RN_X = {'Glomma': 'Glomma', 'Kemijoki': 'Kemijoki', 'Oulujoki': 'Oulujoki', 'Tana': 'Tana (Deatnu)', 'Teno': 'Tana (Deatnu)', 'Kokemäenjoki': 'Kokemäenjoki',
        'Kymijoki': 'Kymijoki', 'Iijoki': 'Iijoki', 'Ounasjoki': 'Ounasjoki', 'Lågen': 'Gudbrandsdalslågen', 'Numedalslågen': 'Numedalslågen', 'Gudenå': 'Gudenå',
        'Pasvikelva': 'Pasvikelva (Paatsjoki)', 'Paatsjoki': 'Pasvikelva (Paatsjoki)', 'Alta': 'Altaelva', 'Namsen': 'Namsen', 'Vuoksi': 'Vuoksi', 'Kitinen': 'Kitinen',
        'Lieksanjoki': 'Lieksanjoki', 'Kemijoki River': 'Kemijoki', 'Drammenselva': 'Drammenselva', 'Otra': 'Otra', 'Skienselva': 'Skienselva', 'Orkla': 'Orkla',
        'Gaula': 'Gaula', 'Lule': None, 'Kokemenjoki': 'Kokemäenjoki', 'Kokemaen': 'Kokemäenjoki', 'Klarlven': 'Trysilelva', 'Patsoyoki': 'Pasvikelva (Paatsjoki)',
        'Oulu': 'Oulujoki', 'Yanisyoki': None, 'Tana River': 'Tana (Deatnu)', 'Mane': 'Måna', 'Siika': 'Siikajoki', 'Torne': None, 'Hossanj': None, 'Lotta': 'Lutto',
        'Verkselv': None, 'Lapuan': 'Lapuanjoki', 'Göta': None, 'Kala': 'Kalajoki'}
have = {r['name'] for r in XW['rivers']}
xr = defaultdict(list); names_seen = Counter()
for fn in ('ne_10m_rivers_lake_centerlines', 'ne_10m_rivers_europe'):
    for f in json.load(open(RAW + f'ne/{fn}.geojson', encoding='utf-8'))['features']:
        p = f['properties']; g = f['geometry']
        if not g or p.get('featurecla') != 'River' or not p.get('name'): continue
        for l in ne_lines(g):
            if not xinbox(l): continue
            xy = [ll2map(lon, lat) for lon, lat in l]
            inside = sum(1 for x, y in xy if (lambda c: c >= 0 and xland(c))(cell_at(x, y)))
            if inside < max(2, len(xy) // 3): continue
            nm = RN_X.get(p['name'], p['name'])
            if not nm or nm in have: continue
            names_seen[nm] += 1
            xr[nm].append((p.get('scalerank') or 10, xy))
maxrank = max(r['rank'] for r in XW['rivers']) if XW['rivers'] else 0
ranked = sorted(((nm, min(s for s, _ in parts)) for nm, parts in xr.items()), key=lambda t: t[1])
for i, (nm, rk) in enumerate(ranked, 1):
    for _, xy in xr[nm]:
        pts_ = []
        for x, y in xy: pts_ += [round(x, 1), round(y, 1)]
        XW['rivers'].append({"name": nm, "rank": maxrank + i, "pts": pts_})
json.dump(XW, open(f'{OUT}/world.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print('nordic rivers', len(ranked), [n for n, _ in ranked][:30])
