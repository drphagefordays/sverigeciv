# Executed inside data.py twice: GVA by industry (Eurostat). STAGE 'states' adds regional shares, STAGE 'nation' national.
_GV = json.load(open('/tmp/nord/raw/eurostat_gva.json'))
_NACE_IND = {'agriculture': ['A'], 'mining_manufacturing': ['B', 'C'], 'energy': ['D', 'E'], 'construction': ['F'], 'trade': ['G'],
             'transportation': ['H'], 'accommodation': ['I'], 'information': ['J'], 'finance': ['K'], 'real_estate': ['L'],
             'professional': ['M', 'N'], 'public_admin': ['O'], 'education': ['P'], 'health': ['Q'], 'arts': ['R', 'S', 'T', 'U']}
if STAGE == 'states':
    _reg = _GV['regional_2023']
    def _sekey(n): return n.replace(' län', '').rstrip('s').lower()
    def _grp(o):  # regional accounts only publish A*10 groups: grouped industries share one value
        be_c = (o.get('B-E') or 0) - (o.get('C') or 0)
        g = {'agriculture': o.get('A'), 'mining_manufacturing': o.get('C'), 'energy': be_c, 'construction': o.get('F'),
             'information': o.get('J'), 'finance': o.get('K'), 'real_estate': o.get('L'), 'professional': o.get('M_N'), 'arts': o.get('R-U')}
        for k in ('trade', 'transportation', 'accommodation'): g[k] = o.get('G-I')
        for k in ('public_admin', 'education', 'health'): g[k] = o.get('O-Q')
        return {k: round(v * 1e6) for k, v in g.items() if v is not None}, o.get('TOTAL')
    _DKN2 = {'DK84': 'DK01', 'DK85': 'DK02', 'DK83': 'DK03', 'DK82': 'DK04', 'DK81': 'DK05'}
    _FIN = {'Uusimaa': 'Helsinki-Uusimaa', 'Ahvenanmaa': 'Åland'}
    _hit = 0
    for s in states_out:
        o = None
        if s['country'] == 'SE':
            o = next((v for k, v in _reg.items() if k.startswith('SE') and _sekey(v['name']) == s['name'].lower().rstrip('s')), None)
        elif s['country'] == 'FI':
            o = next((v for k, v in _reg.items() if k.startswith('FI') and v['name'] == _FIN.get(s['name'], s['name'])), None)
        elif s['country'] == 'DK':
            parts = [v for k, v in _reg.items() if k.startswith(_DKN2[s['fips']])]
            if parts:
                o = {}
                for p in parts:
                    for k, v in p.items():
                        if k != 'name': o[k] = o.get(k, 0) + v
        if o:
            s['gdp_by_industry'], tot = _grp(o)
            s['gva_total'] = round(tot * 1e6); s['gva_year'] = 2023; _hit += 1
    print('regional GVA by industry for', _hit, 'regions (Norway: not published by Eurostat)')
else:
    _nat = _GV['national_2024']
    def _ind(o): return {k: round(sum(o.get(c) or 0 for c in cs) * 1e6) for k, cs in _NACE_IND.items()}
    for cc, c in nation['countries'].items():
        c['gdp_by_industry'] = _ind(_nat[cc]); c['gva_total'] = round(_nat[cc]['TOTAL'] * 1e6)
    nat_n['gdp_by_industry'] = {k: sum(c['gdp_by_industry'][k] for c in nation['countries'].values()) for k in _NACE_IND}
    nat_n['gva_total'] = sum(c['gva_total'] for c in nation['countries'].values())
    nation['gdp_industries'] = {k: lbl for k, _, lbl in IND if k in _NACE_IND}
    nation['gva_note'] = ("Gross value added at basic prices by NACE section, current prices, million euros: Eurostat nama_10_a64 (national, 2024) and "
                          "nama_10r_3gva (regional, 2023). National accounts include Norway's offshore oil and gas (section B), which the mainland GDP figures elsewhere on this map leave out. "
                          "Regional accounts group some sections (B–E without C, G–I, O–Q); Eurostat publishes no Norwegian regional breakdown.")
    print('GVA Norden €bn', round(nat_n['gva_total'] / 1e9, 1))
