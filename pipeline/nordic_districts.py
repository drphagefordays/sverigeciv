# Exec'd in layers.py before W('districts'): districts for Norwegian, Finnish and Danish municipalities.
# These countries publish employment by NACE section per municipality, not occupations, so districts here come from
# employed residents by industry section (SSB 07984, StatFin 115i, DST RAS301), each against its own country's mix.
_xd = pickle.load(open('/tmp/nord/xm2.pkl', 'rb'))
_XE, _XMd = _xd['XE'], _xd['XM']
XDIST = {'campus': ('information', 'Tech city', "Information and communication (NACE J): software, telecoms, publishing, broadcasting."),
         'commercial_hub': ('finance', 'Finance city', "Finance and insurance (NACE K)."),
         'industrial_zone': ('mining_manufacturing', 'Factory town', "Mining and manufacturing (NACE B–C)."),
         'entertainment_complex': ('accommodation', 'Resort town', "Accommodation and food service (NACE I)."),
         'theater_square': ('arts', 'Arts city', "Arts, entertainment, recreation and other services (NACE R–U)."),
         'government_plaza': ('public_admin', 'Government town', "Public administration and defence (NACE O)."),
         'aqueduct': ('energy', 'Utility town', "Electricity, heating, water and waste (NACE D–E).")}
X_IND_T = {'agriculture': 'Agriculture, forestry & fishing', 'mining_manufacturing': 'Mining & manufacturing', 'energy': 'Energy, water & waste',
           'construction': 'Construction', 'trade': 'Wholesale & retail trade', 'transportation': 'Transport & storage', 'accommodation': 'Hotels & restaurants',
           'information': 'Information & communication', 'finance': 'Finance & insurance', 'real_estate': 'Real estate', 'professional': 'Professional & support services',
           'public_admin': 'Public administration & defence', 'education': 'Education', 'health': 'Health & social work', 'arts': 'Arts, recreation & other services'}
XCAP = {'NO0301': 'Capital city', 'FI091': 'Capital city', 'DK101': 'Capital city'}
_xnat = {cc: Counter() for cc in ('NO', 'FI', 'DK')}
for k, e in _XE.items():
    for ind, v in e['jobs'].items():
        if v and ind in X_IND_T: _xnat[k[:2]][ind] += v
for k, e in _XE.items():
    cc = k[:2]; jobs = {i: v for i, v in e['jobs'].items() if v and i in X_IND_T}; tot = sum(jobs.values()); NT = sum(_xnat[cc].values())
    if not tot: dcities[k] = None; continue
    lq = lambda i: (jobs.get(i, 0) / tot) / (_xnat[cc][i] / NT) if _xnat[cc][i] else None
    ds = []
    for did, (ind, blabel, desc) in XDIST.items():
        emp = jobs.get(ind, 0); q = lq(ind)
        if not q or q < RULE['min_lq'] or not (emp >= RULE['min_jobs'] or emp / tot >= RULE['min_share']): continue
        ds.append({"id": did, "lq": round(q, 2), "emp": emp, "share": round(emp / tot, 3), "avg_pay": None, "sub": None, "sub_lq": None, "sub_emp": None,
                   "sub_lower_bound": False, "via": "broad", "strength": round(emp - emp / q), "suppressed": 0, "lower_bound": False})
    ds.sort(key=lambda d: -d['strength']); ds = ds[:RULE['max_per_city']]
    badge = None
    if ds:
        strong = [d for d in ds if d['lq'] >= 3 and d['share'] >= RULE['badge_share']]
        bd = strong[0] if strong else ds[0]
        ind, blabel, _ = XDIST[bd['id']]
        lbl = XCAP.get(k) if bd['id'] == 'government_plaza' and k in XCAP else blabel
        meta = next(x for x in DIST if x[0] == bd['id'])
        badge = {"id": meta[4]['id'], "label": lbl, "district": bd['id'], "basis": "nace",
                 "text": f"{X_IND_T[ind]}: {bd['lq']:.1f}× the {COUNTRY_NAME_X[cc]} share of employed residents"}
    top = sorted([{"naics": 'x_' + i, "emp": v, "lq": round(lq(i), 2), "avg_pay": None, "oty_pct": None, "suppressed": 0, "lower_bound": False}
                  for i, v in jobs.items() if v >= 100 and lq(i)], key=lambda t: -t['lq'])[:8]
    dcities[k] = {"emp": tot, "avg_pay": None, "counties": [1, 1], "top": top, "districts": ds, "badge": badge, "country": cc, "basis": "nace"}
    dcounties[k] = {"emp": tot, "districts": [[d['id'], d['lq'], d['emp']] for d in ds]}
districts['industries'].update({'x_' + i: {"title": t, "us_emp": None} for i, t in X_IND_T.items()})
districts['national_x'] = {cc: {"emp": sum(n.values()), "avg_pay": None} for cc, n in _xnat.items()}
districts['vintage_x'] = {"NO": "SSB 07984, employed residents by industry, 2025", "FI": "StatFin 115i, employed residents by industry, 2024",
                          "DK": "DST RAS301, employed residents by industry, 2024"}
districts['rule_x'] = ("Norway, Finland and Denmark publish employment by industry section for every municipality, not occupations, so their districts come from "
                       "employed residents by NACE section, each compared with its own country: Campus = information & communication, Commercial hub = finance, "
                       "Industrial zone = mining & manufacturing, Entertainment complex = hotels & restaurants, Theater square = arts & other services, "
                       "Government plaza = public administration, Aqueduct = energy, water & waste. Same thresholds as Sweden (LQ ≥ 1.25 with ≥ 300 jobs or ≥ 1%), "
                       "no speciality route (sections have no sub-industries here); the badge is the strongest district unless one has LQ ≥ 3 and ≥ 3% of jobs. "
                       "Harbor, Aerodrome and Encampment have no section of their own and are not drawn.")
districts['sources'] = districts['sources'] + ['ssb', 'statfin', 'dst']
print('nordic districts', sum(1 for k in dcities if k[:2] in ('NO', 'FI', 'DK') and dcities[k]), Counter((v['badge'] or {}).get('label') for k, v in dcities.items() if k[:2] in ('NO','FI','DK') and v))
districts['xdesc'] = {did: v[2] for did, v in XDIST.items()}
