# Executed inside data.py after the base lenses and before lenses.json is written.
def _kol(kpi): return f"Kolada {kpi}, {KOL_YEAR.get(kpi, '')}"
def L(id_, group, name, icon, emoji, unit, fmt, higher, key, desc, source, digits=4, scale='linear', ramp=None, domain=None, note=None):
    vals = lens_values(key, digits=digits)
    if sum(1 for v in vals if v is not None) == 0:
        print('lens', id_, 'has no values; skipped'); return
    add(id_, group, name, icon, emoji, unit, fmt, scale, higher, vals, desc + MIX + PCTNOTE, source, ramp=ramp, domain=domain, note=note)

# People
L('elder', 'people', 'Aged 65+', 'l-age', '👵', 'share of residents aged 65 or over', 'pct', 'neutral', 'elder',
  "Share of residents aged 65 or over, 31 Dec 2025 (SCB TAB5557).", 'scb')
# Prosperity
L('tax', 'prosperity', 'Income tax', 'l-income', '🧾', 'kommunalskatt + regionskatt, % of taxable income', 'pct', 'neutral', 'tax_rate',
  "Total local income-tax rate for 2026: the kommun's own rate plus the region's (SCB TAB2017). Swedes pay this flat tax on earned income; state income tax applies only above a high threshold.", 'scb', domain=None)
L('welfare', 'prosperity', 'Social assistance', 'l-poverty', '🤝', 'cost of economic assistance (ekonomiskt bistånd), SEK per resident', 'usd', 'bad', 'welfare_cost',
  "Kommun spending on ekonomiskt bistånd (means-tested social assistance), SEK per resident, " + KOL_YEAR.get('N31001', '') + " (Kolada N31001, from SCB's räkenskapssammandrag).", 'kolada', digits=0)
L('new_firms', 'prosperity', 'New firms', 'l-gdp', '🚀', 'newly started firms per 1,000 residents aged 16–64', 'float', 'good', 'new_firms',
  "Newly started enterprises per 1,000 residents aged 16–64, " + KOL_YEAR.get('N00999', '') + " (Kolada N00999, source Tillväxtanalys).", 'kolada', digits=1)
# Knowledge
L('broadband', 'knowledge', 'Gigabit', 'l-broadband', '📶', 'households with access to ≥1 Gbit/s broadband', 'pct', 'good', 'gigabit',
  "Share of households that have, or can connect to, broadband of at least 1 Gbit/s, " + KOL_YEAR.get('N07918', '') + " (Kolada N07918, source Post- och telestyrelsen).", 'kolada')
L('merit', 'knowledge', 'School grades', 'l-degrees', '📚', 'mean merit rating, year 9 (17 subjects, max 340)', 'float', 'good', 'merit',
  "Mean meritvärde of pupils finishing year 9 (grundskolan), by home kommun, " + KOL_YEAR.get('N15507', '') + " (Kolada N15507, source Skolverket).", 'kolada', digits=1)
L('library', 'knowledge', 'Library loans', 'l-degrees', '📖', 'loans from public libraries per resident', 'float', 'good', 'library_loans',
  "Loans from the kommun's public libraries per resident, " + KOL_YEAR.get('N09801', '') + " (Kolada N09801, source Kungliga biblioteket).", 'kolada', digits=2)
# Daily life
L('commute', 'life', 'Out-commuters', 'l-commute', '🚆', 'employed residents working in another kommun', 'pct', 'neutral', 'out_commute',
  "Share of employed residents whose workplace is in another kommun, 2025 (SCB TAB1828). It measures commuting across kommun lines, not travel time.", 'scb')
L('cars', 'life', 'Cars', 'l-commute', '🚗', 'passenger cars in use per 1,000 residents', 'float', 'neutral', 'cars_pc',
  "Passenger cars in use per 1,000 residents, end of 2025 (SCB/Trafikanalys TAB3276). Company cars are registered where the company is, which inflates a few kommuner.", 'scb', digits=0)
L('ev', 'life', 'Electric cars', 'l-commute', '🔌', 'share of cars in use that are fully electric', 'pct', 'good', 'ev_share',
  "Share of passenger cars in use that are battery-electric, " + KOL_YEAR.get('N07945', '') + " (Kolada N07945, source Trafikanalys).", 'kolada')
L('fritidshus', 'life', 'Summer cottages', 'l-home', '🏡', 'holiday homes (fritidshus) per 1,000 residents', 'float', 'neutral', 'fritidshus_pc',
  "Holiday homes (fritidshus, tax-assessed as leisure houses) per 1,000 residents, 2025 (SCB TAB825). The red stuga is a Swedish institution: archipelago and mountain kommuner have more cottages than residents.", 'scb', digits=0, scale='log')
L('life_exp', 'life', 'Life expectancy', 'l-amenities', '⏳', 'life expectancy at birth, years (mean of men and women)', 'years', 'good', 'life',
  "Life expectancy at birth, 2021–2025, the mean of SCB's figures for men and women (SCB TAB4394).", 'scb', digits=1)
L('health', 'life', 'Good health', 'l-amenities', '💪', 'residents rating their health good or very good', 'pct', 'good', 'good_health',
  "Share of residents who rate their general health as good or very good, " + KOL_YEAR.get('U01405', '') + " (Kolada U01405; Folkhälsomyndigheten's national survey as a multi-year average, Liv & Hälsa in five regions). 53 small kommuner have too few respondents and are blank.", 'kolada')
L('sickness', 'life', 'Sick days', 'l-uninsured', '🤒', 'ohälsotal: paid sickness and disability days per resident 16–64', 'float', 'bad', 'ohalsotal',
  "Ohälsotalet: days of sickness benefit, rehabilitation benefit and sickness/activity compensation paid by Försäkringskassan, per resident aged 16–64, " + KOL_YEAR.get('N00957', '') + " (Kolada N00957).", 'kolada', digits=1)
L('alone', 'life', '65+ living alone', 'l-age', '🫖', 'residents 65+ living alone', 'pct', 'bad', 'elder_alone',
  "Share of residents aged 65 or over who live alone, " + KOL_YEAR.get('N01726', '') + " (Kolada N01726, source SCB).", 'kolada')
L('crime', 'life', 'Reported crime', 'l-disasters', '🚨', 'reported crimes per 100,000 residents', 'float', 'bad', 'crime',
  "Crimes reported to the police per 100,000 residents, " + KOL_YEAR.get('N07540', '') + " (Kolada N07540, source Brottsförebyggande rådet). Reported crime follows where crime is reported and detected (shops, transport hubs, nightlife), not only where residents live.", 'kolada', digits=0, scale='log')
L('violence', 'life', 'Violent crime', 'l-disasters', '⚠️', 'reported violent crimes per 100,000 residents', 'float', 'bad', 'violent_crime',
  "Violent crimes reported to the police per 100,000 residents, " + KOL_YEAR.get('N07403', '') + " (Kolada N07403, source Brå).", 'kolada', digits=0)
L('culture_spend', 'life', 'Culture budget', 'l-amenities', '🎻', 'kommun net spending on culture, SEK per resident', 'usd', 'neutral', 'culture_cost',
  "Net cost of the kommun's cultural activities (libraries, culture schools, arts grants…), SEK per resident, " + KOL_YEAR.get('N09022', '') + " (Kolada N09022).", 'kolada', digits=0)
# Faith
L('church', 'faith', 'Church of Sweden', 'l-faith', '⛪', 'residents who are members of Svenska kyrkan', 'pct', 'neutral', 'church',
  "Members of Svenska kyrkan (the Church of Sweden, the Lutheran former state church) as a share of residents, 31 Dec 2021, the newest kommun-level table the church publishes. Membership is mostly inherited and cultural: regular worship is far lower.", 'svk', ramp=RAMPS['neutral'])
# Hazards
L('nat_hazards', 'hazards', 'Storms, floods & slides', 'l-disasters', '🌊', 'rescue-service call-outs to storm damage, river floods and landslides, 2005–2025', 'float', 'bad', 'hazard_calls',
  "Number of times the kommunal räddningstjänst was called out to storm damage, flooding of watercourses or landslides/collapses, summed over 2005–2025 (MCF statistics tool, table B11: övergripande händelsetyp 8, 9 and 11). Sweden has no federal disaster declarations, so call-outs are the nearest consistent measure. A hex shows the population-weighted mean of its kommuner's counts.", 'mcf', digits=0, scale='log')
L('wildfire', 'hazards', 'Wildfire', 'l-disasters', '🔥', 'land burnt in forest and field fires 1998–2025, share of land area', 'pct', 'bad', 'burnt_share',
  "Area burnt in fires in forest and open land attended by the rescue service, summed over 1998–2025, as a share of the kommun's land area (MCF table B53). 2018's fires in Ljusdal, Sveg and Älvdalen dominate the map.", 'mcf', digits=5, scale='linear')
L('building_fires', 'hazards', 'House fires', 'l-disasters', '🏚️', 'building fires that spread beyond the first object, per 1,000 residents', 'float', 'bad', 'building_fires',
  "Building fires that spread beyond the object where they started, per 1,000 residents, " + KOL_YEAR.get('N07415', '') + " (Kolada N07415, source MCF).", 'kolada', digits=2)
# Energy & environment
L('electricity', 'energy', 'Power output', 'l-gdp', '⚡', 'electricity generated in the kommun per resident, MWh, 2024', 'float', 'neutral', 'el_mwh_pc',
  "Electricity generated in the kommun in 2024 (hydro, wind, nuclear, condensing, CHP and solar) divided by residents, MWh per person (SCB TAB3451). Nuclear Östhammar, Varberg and Oskarshamn and the hydro kommuner of Norrland dwarf the rest. SCB suppresses some kommun figures for confidentiality; those hexes are blank.", 'scb', digits=2, scale='log')
L('wind_share', 'energy', 'Wind share', 'l-gdp', '🌬️', 'wind power as a share of electricity generated in the kommun, 2024', 'pct', 'neutral', 'el_wind_share',
  "Wind power's share of the electricity generated within the kommun in 2024 (SCB TAB3451).", 'scb')
L('ghg', 'energy', 'Emissions', 'l-developed', '🏭', 'greenhouse-gas emissions within the kommun, t CO2e per resident', 'float', 'bad', 'ghg_pc',
  "Territorial greenhouse-gas emissions in the kommun, tonnes CO2-equivalent per resident, " + KOL_YEAR.get('N00401', '') + " (Kolada N00401, source Nationella emissionsdatabasen / SMHI). Steelworks, refineries and cement plants (Luleå, Oxelösund, Lysekil, Gotland's Slite) put a few kommuner far above the rest.", 'kolada', digits=1, scale='log')
L('protected', 'land', 'Protected nature', 'l-forest', '🦌', 'share of land in national parks, nature reserves and other protected areas', 'pct', 'good', 'protected',
  "Share of the kommun's land area that is formally protected (national parks, nature reserves, habitat protection areas, nature conservation areas), end of 2025 (SCB TAB6828).", 'scb', ramp=RAMPS['forest'])
L('organic', 'land', 'Organic farmland', 'l-farmland', '🌱', 'share of arable land farmed organically', 'pct', 'good', 'organic',
  "Share of arable land that is certified organic or in conversion, " + KOL_YEAR.get('N00403', '') + " (Kolada N00403, source Jordbruksverket). Kommuner with little farmland are blank.", 'kolada')
