import json, os, re, datetime, glob
RAW = "/tmp/se/raw/"
def f(url, path=None):
    d = {"url": url}
    if path and os.path.exists(RAW + path):
        st = os.stat(RAW + path)
        d["bytes"] = st.st_size
        d["retrieved"] = datetime.datetime.utcfromtimestamp(st.st_mtime).strftime("%Y-%m-%d")
    return d

scb_tabs = sorted(set(re.findall(r"TAB\d+", open("/tmp/se/build/data.py").read() + open(RAW + "scb.txt").read() + open(RAW + "scb2.txt").read() + open(RAW + "housing.txt").read())), key=lambda t: int(t[3:]))
kol = sorted(set(re.findall(r"N\d{5}", open("/tmp/se/build/data.py").read() + open(RAW + "kolada.json").read()[:200000])))
PX = "https://api.scb.se/OV0104/v2beta/api/v2/tables/"

S = [
 dict(id="scb", title="Statistikdatabasen (Statistics Sweden)", publisher="Statistiska centralbyrån (SCB)", homepage="https://www.statistikdatabasen.scb.se/",
      license="CC BY 4.0", vintage="2024–2026 releases",
      description="Population and growth 2020–2025, age, country of birth, land area, earned income (median, 20+), low economic standard, education, open unemployment, housing tenure, small-house prices and rents per m², gross regional product (BRP), employed residents by SNI 2007 industry, municipal tax rates and more, for the nation, the 21 län and the 290 kommuner. Fetched through PxWebApi v2 as JSON-stat 2. Tables: " + ", ".join(scb_tabs) + ".",
      used_for=["City yields & panels", "Län panels", "Lenses", "Advisors"],
      files=[f(PX + t + "/data", None) for t in scb_tabs[:40]] + [f("scb.txt (extract)", "scb.txt"), f("scb2.txt (extract)", "scb2.txt"), f("housing.txt (extract)", "housing.txt")]),
 dict(id="scb_val", title="Riksdag election 2026: turnout and party votes by kommun", publisher="SCB / Valmyndigheten", homepage="https://www.val.se/",
      license="CC BY 4.0", vintage="2026", description="Turnout (TAB2707) and party shares of valid votes (TAB2706) in the September 2026 Riksdag election, by kommun and län (results certified by Valmyndigheten).",
      used_for=["Culture advisor", "Lenses"], files=[f(PX + "TAB2706/data"), f(PX + "TAB2707/data")]),
 dict(id="scb_yrke", title="Occupational register (yrkesregistret), SSYK 2012", publisher="Statistiska centralbyrån (SCB)", homepage="https://www.scb.se/hitta-statistik/statistik-efter-amne/arbetsmarknad/sysselsattning-forvarvsarbete-och-arbetstider/yrkesregistret-med-yrkesstatistik/",
      license="CC BY 4.0", vintage="2024", description="Employees 16–74 by occupation (SSYK 2012, 3-digit) and workplace kommun. Drives the citizen mix, the districts (location quotients) and military personnel (SSYK 011 officers, 021 specialist officers, 031 soldiers).",
      used_for=["Districts", "Citizens", "Military advisor"], files=[f("SCB YREG occupational table, workplace kommun × SSYK 3-digit", "occ.txt")]),
 dict(id="scb_geo", title="Geodata: kommun and län borders, tätorter 2025, RegSO 2025", publisher="Statistiska centralbyrån (SCB)", homepage="https://geodata.scb.se/",
      license="CC BY 4.0", vintage="2025", description="Administrative borders, urban areas (tätorter) with population and regional statistical areas, from SCB's WFS service.",
      used_for=["Map ownership", "City seats", "Place lookup"], files=[f("https://geodata.scb.se/geoserver/stat/wfs (Tatorter_2025)", "tatorter.txt"), f("https://geodata.scb.se/geoserver/stat/wfs (RegSO_2025)", "regso.txt")]),
 dict(id="scb_grid", title="Population in 1 km grid squares, 2025", publisher="Statistiska centralbyrån (SCB)", homepage="https://geodata.scb.se/",
      license="CC BY 4.0", vintage="2025", description="Residents per 1 km² SWEREF 99 square, summed into each hex to estimate hex population.",
      used_for=["Hex population", "Density lens"], files=[f("https://geodata.scb.se/geoserver/stat/wfs (befolkning_1km_2025)", "grid1km.txt")]),
 dict(id="scb_el", title="Electricity supply and use (elproduktion)", publisher="Statistiska centralbyrån / Energimyndigheten", homepage="https://www.scb.se/hitta-statistik/statistik-efter-amne/energi/",
      license="CC BY 4.0", vintage="2024", description="Electricity generation by source for Sweden and by län and kommun (many län values are suppressed for confidentiality, so the national total is used for the generation mix).",
      used_for=["Energy advisor", "Resources"], files=[f(PX + "TAB3451/data")]),
 dict(id="kolada", title="Kolada: municipal and regional key figures", publisher="RKA (Rådet för främjande av kommunala analyser)", homepage="https://www.kolada.se/",
      license="CC BY 4.0", vintage="2023–2025", description="Kommun indicators including life expectancy, self-rated health, safety, trust, school merit values, commuting, EV share, elder-care and broadband. KPIs: " + ", ".join(kol) + ".",
      used_for=["Lenses", "Advisors"], files=[f("https://api.kolada.se/v2/data/kpi/{kpi}/year/{year}", "kolada.json")]),
 dict(id="svk", title="Svenska kyrkan membership statistics", publisher="Svenska kyrkan", homepage="https://www.svenskakyrkan.se/statistik",
      license="Public statistics", vintage="2021", description="Share of residents who are members of the Church of Sweden, by kommun, 31 December 2021.",
      used_for=["Culture advisor", "Faith lens"], files=[]),
 dict(id="mcf", title="IDA: rescue-service incident statistics", publisher="Myndigheten för civilt försvar (MCF, formerly MSB)", homepage="https://ida.mcf.se/",
      license="Public statistics", vintage="2005–2025", description="Rescue-service call-outs for storm, flood, landslide and natural ground fires (with hectares burned) by kommun and year.",
      used_for=["Disasters", "Culture advisor"], files=[f("https://ida.mcf.se PxWeb tables", "mcf.json")]),
 dict(id="vindbrukskollen", title="Vindbrukskollen: wind farms in Sweden", publisher="Länsstyrelserna / Energimyndigheten", homepage="https://vbk.lansstyrelsen.se/",
      license="Open data", vintage="2025", description="Every built wind turbine with position and rated power, aggregated by hex.",
      used_for=["Resources", "Energy advisor"], files=[f("Vindbrukskollen turbine export", "wind.txt")]),
 dict(id="wikidata_power", title="Wikidata: power stations in Sweden", publisher="Wikimedia Foundation", homepage="https://query.wikidata.org/",
      license="CC0", vintage="2026", description="Nuclear, hydro and CHP plants with coordinates and capacity (SPARQL); capacities checked against operator figures for the nuclear plants.",
      used_for=["Resources", "Energy advisor"], files=[f("https://query.wikidata.org/sparql", "wikidata.json"), f("https://query.wikidata.org/sparql", "wikidata2.json")]),
 dict(id="sgu_mines", title="Mines in production", publisher="Sveriges geologiska undersökning (SGU)", homepage="https://www.sgu.se/",
      license="CC BY 4.0", vintage="2025", description="Active metal and mineral mines with location, owner and commodity.",
      used_for=["Resources"], files=[f("SGU mines list", "sgu_mines_2025.txt")]),
 dict(id="trafa_sjo", title="Shipping goods and passengers by port", publisher="Trafikanalys", homepage="https://www.trafa.se/sjofart/",
      license="CC BY 4.0", vintage="2024", description="Goods unloaded and loaded (tonnes) and passengers by Swedish port.",
      used_for=["Ports", "Commerce advisor"], files=[f("https://api.trafa.se/api/data", "trafa.json")]),
 dict(id="trafa_luft", title="Air traffic by airport", publisher="Trafikanalys", homepage="https://www.trafa.se/luftfart/",
      license="CC BY 4.0", vintage="2024", description="Passengers by Swedish airport.", used_for=["Airports", "Commerce advisor"], files=[f("https://api.trafa.se/api/data")]),
 dict(id="trafa_lastbil", title="Road goods transport (lastbilstrafik) by region", publisher="Trafikanalys", homepage="https://www.trafa.se/vagtrafik/lastbilstrafik/",
      license="CC BY 4.0", vintage="2024", description="Tonnes and tonne-km by Swedish lorries, within, out of and into each län. Values in tonnes, not kronor.",
      used_for=["Trade routes", "Commerce advisor"], files=[f("https://api.trafa.se/api/data")]),
 dict(id="nv_np", title="Nationalparker", publisher="Naturvårdsverket", homepage="https://www.naturvardsverket.se/",
      license="CC0", vintage="2025", description="Boundaries and areas of Sweden's national parks.", used_for=["Wonders"], files=[f("Naturvårdsverket protected areas download", None)]),
 dict(id="unesco_whs", title="World Heritage List", publisher="UNESCO World Heritage Centre", homepage="https://whc.unesco.org/en/list/",
      license="Public list", vintage="2025", description="The 15 World Heritage properties in Sweden with coordinates and type.", used_for=["Wonders"], files=[]),
 dict(id="uka", title="Universities: students and finances", publisher="Universitetskanslersämbetet (UKÄ)", homepage="https://www.uka.se/",
      license="Public statistics", vintage="2025", description="Full-time-equivalent students and total costs of the largest universities.",
      used_for=["Wonders", "Knowledge advisor"], files=[f("UKÄ statistics database extract", "uka_2025.txt")]),
 dict(id="sfs_2024_1333", title="Förordning (2024:1333) med instruktion för Försvarsmakten", publisher="Regeringskansliet (Svensk författningssamling)", homepage="https://www.riksdagen.se/sv/dokument-och-lagar/",
      license="Public law", vintage="2024", description="The list of Swedish Armed Forces units and their garrison towns, geocoded to tätorter.",
      used_for=["Military advisor", "Forts"], files=[f("SFS 2024:1333 unit list", "mil_sfs2024_1333.txt")]),
 dict(id="osm_military", title="OpenStreetMap military land use", publisher="OpenStreetMap contributors", homepage="https://www.openstreetmap.org/",
      license="ODbL 1.0", vintage="2026", description="Military training and firing ranges (landuse=military, military=range/training_area) via Overpass.",
      used_for=["Military ranges"], files=[f("https://overpass-api.de/api/interpreter", "osm_military.txt")]),
 dict(id="natural_earth_roads", title="Natural Earth roads and railroads (10m)", publisher="Natural Earth", homepage="https://www.naturalearthdata.com/",
      license="Public domain", vintage="v5", description="Major roads and railways, traced onto the hex grid; also coastlines, lakes and neighbouring countries.",
      used_for=["Roads & rail", "Base map"], files=[f("https://github.com/nvkelso/natural-earth-vector")]),
 dict(id="worldcover", title="ESA WorldCover 10 m 2021 v200", publisher="European Space Agency", homepage="https://esa-worldcover.org/",
      license="CC BY 4.0", vintage="2021", description="Land cover (forest, cropland, grassland, built-up, wetland, water, snow and ice) summarised per hex.",
      used_for=["Terrain", "Land advisor"], files=[f("https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/{tile}.tif")]),
 dict(id="copernicus_dem", title="Copernicus DEM GLO-90", publisher="European Space Agency / Copernicus", homepage="https://spacedata.copernicus.eu/",
      license="Copernicus DEM licence (free use)", vintage="2021", description="Elevation per hex, relief classes (hills, mountains) and the fjäll.",
      used_for=["Terrain"], files=[f("https://copernicus-dem-90m.s3.amazonaws.com/{tile}/{tile}.tif")]),
]
NR = "/tmp/nord/raw/"
def fx(url, path=None):
    d = {"url": url}
    if path and os.path.exists(NR + path):
        st = os.stat(NR + path); d["bytes"] = st.st_size
        d["retrieved"] = datetime.datetime.utcfromtimestamp(st.st_mtime).strftime("%Y-%m-%d")
    return d
SSB = "https://data.ssb.no/api/v0/no/table/"
SF = "https://pxdata.stat.fi/PxWeb/api/v1/en/StatFin/"
DST = "https://api.statbank.dk/v1/data (table "
S += [
 dict(id="eurostat_elec", title="Eurostat energy balances: gross electricity production by fuel", publisher="Eurostat",
      homepage="https://ec.europa.eu/eurostat/databrowser/view/nrg_bal_peh/default/table", license="CC BY 4.0", vintage="2024",
      description="Gross electricity production (GEP) in GWh by fuel for Sweden, Norway, Finland and Denmark, 2024: hydro, nuclear, wind, solar PV, bioenergy and fossil energy.",
      used_for=["Energy advisor: what each country generated"], files=[fx("nrg_bal_peh (nrg_bal=GEP, unit=GWH, time=2024)")]),
 dict(id="eurostat_gva", title="Eurostat national and regional accounts: gross value added by industry", publisher="Eurostat",
      homepage="https://ec.europa.eu/eurostat/databrowser/view/nama_10_a64/default/table", license="CC BY 4.0", vintage="2024 national, 2023 regional",
      description="Gross value added at basic prices, current prices, million euros, by NACE Rev. 2 section: nama_10_a64 for Sweden, Norway, Finland and Denmark (2024) and nama_10r_3gva for NUTS 3 regions (2023; Norway not published).",
      used_for=["Economy advisor: GDP by industry"], files=[fx("nama_10_a64 (B1G, CP_MEUR); nama_10r_3gva (CP_MEUR)")]),
 dict(id="nordic", title="Nordic statistics offices: SCB, SSB, Statistics Finland, Statistics Denmark", publisher="SCB · Statistisk sentralbyrå · Tilastokeskus · Danmarks Statistik",
      homepage="https://www.ssb.no/en", license="CC BY 4.0 (all four)", vintage="2023–2026 releases",
      description="Lenses that cover all four countries draw each country's figure from its own statistics office; the lens text names the table for each country and says where definitions differ. Money is converted to euros at Eurostat's 2024 annual average rates.",
      used_for=["Lenses", "City and region panels"], files=[fx("See the SSB, Statistics Finland and Statistics Denmark entries")]),
 dict(id="ssb", title="Statistikkbanken (Statistics Norway)", publisher="Statistisk sentralbyrå (SSB)", homepage="https://www.ssb.no/en/statbank",
      license="CC BY 4.0", vintage="2023–2026",
      description="Norway by kommune and fylke: population 2020–2026 (07459, history matched across the 2024 county split by name), ages, immigrants (09817), median income (05671), household after-tax income (06944), income per consumption unit by fylke (09557), Gini (09114), low income (06947), education (09429), employed residents by industry (07984), employment rate (06445), labour-force status incl. registered unemployed (13563), jobs by workplace (12540), Church of Norway members (12025), Storting election 2025 (08092, 11691, 08093) and regional accounts (09391).",
      used_for=["Norway: cities, fylker, lenses"], files=[fx(SSB + t) for t in ["07459", "09817", "05671", "06944", "09557", "09114", "06947", "09429", "07984", "06445", "13563", "12540", "12025", "08092", "11691", "08093", "09391"]] + [fx("no_ssb.txt (extract)", "no_ssb.txt"), fx("no_ssb2.txt (extract)", "no_ssb2.txt"), fx("no_ssb3.txt (extract)", "no_ssb3.txt"), fx("no_old.txt (pre-2024 codes)", "no_old.txt")]),
 dict(id="statfin", title="StatFin (Statistics Finland)", publisher="Tilastokeskus", homepage="https://pxdata.stat.fi/",
      license="CC BY 4.0", vintage="2023–2025",
      description="Finland by kunta and maakunta: key figures incl. population, foreign-born, Lutheran and Swedish-speaking shares, average age (11ra), ages (11re), education (12bq), main activity (115b), employed by industry (115i), jobs by workplace (115h), income per consumption unit, Gini and poverty rate (14ww), Eduskunta election 2023 (13sw, 13sy).",
      used_for=["Finland: cities, maakunnat, lenses"], files=[fx(SF + t) for t in ["vaerak/11ra.px", "vaerak/11re.px", "vkour/12bq.px", "tyokay/115b.px", "tyokay/115i.px", "tyokay/115h.px", "tjt/14ww.px", "evaa/13sw.px", "evaa/13sy.px"]] + [fx("fi_statfin.txt (extract)", "fi_statfin.txt"), fx("fi_statfin2.txt (extract)", "fi_statfin2.txt"), fx("fi_work.txt", "fi_work.txt")]),
 dict(id="dst", title="Statistikbanken (Statistics Denmark)", publisher="Danmarks Statistik", homepage="https://www.statbank.dk/",
      license="CC BY 4.0", vintage="2024–2026",
      description="Denmark by kommune and region: population (FOLK1A, FOLK1E), income per consumption unit (IFOR22), Gini (IFOR41), poverty (IFOR12P), education (HFUDD11), employed residents by industry (RAS301), employment rate (RAS200), unemployment (AUP01), commuting/workplace jobs (PEND100), Folkekirke members (KM6), life expectancy (HISBK), Folketing election 2026 (FVKOM, FVSTEM1) and regional accounts (NRHP).",
      used_for=["Denmark: cities, regions, lenses"], files=[fx(DST + t + ")") for t in ["FOLK1A", "FOLK1E", "IFOR22", "IFOR41", "IFOR12P", "HFUDD11", "RAS301", "RAS200", "AUP01", "PEND100", "KM6", "HISBK", "FVKOM", "FVSTEM1", "NRHP"]] + [fx("dk_dst.txt (extract)", "dk_dst.txt"), fx("dk_dst2.txt (extract)", "dk_dst2.txt"), fx("dk_dst3.txt", "dk_dst3.txt")]),
 dict(id="eurostat", title="Eurostat: regional GDP (NUTS 3) and euro exchange rates", publisher="Eurostat", homepage="https://ec.europa.eu/eurostat",
      license="CC BY 4.0", vintage="2024", description="GDP at current market prices by NUTS 3 region (nama_10r_3gdp) for Finland and Denmark, and annual average exchange rates 2024 (ert_bil_eur_a): SEK 11.4325, NOK 11.629, DKK 7.4589 per euro; price level indices 2024 for actual individual consumption (prc_ppp_ind, EU = 100): DK 142.8, NO 134.1, FI 127.2, SE 123.0.",
      used_for=["GDP (Finland, Denmark)", "Euro conversion"], files=[fx("https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/nama_10r_3gdp", "eurostat_gdp.txt"), fx("https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/ert_bil_eur_a")]),
 dict(id="hrsl", title="High Resolution Settlement Layer (HRSL)", publisher="Meta Data for Good / CIESIN, Columbia University", homepage="https://dataforgood.facebook.com/dfg/tools/high-resolution-population-density-maps",
      license="CC BY 4.0", vintage="v1.5 (2020 baseline)", description="30 m gridded population, summed to 0.01°, used only for where people live inside each Norwegian, Finnish and Danish municipality; totals come from the statistics offices. Åland is not covered, so its municipalities sit at a representative point.",
      used_for=["Hex population abroad", "Density lens", "City seats where Wikidata has none"], files=[fx("https://dataforgood-fb-data.s3.amazonaws.com/hrsl-cogs/hrsl_general/hrsl_general-latest.vrt")]),
 dict(id="geo_x", title="Municipal borders: Norway, Finland, Denmark", publisher="Kartverket (via robhop/fylker-og-kommuner) · Statistics Finland · Eurostat GISCO", homepage="https://github.com/robhop/fylker-og-kommuner",
      license="CC BY 4.0 / © EuroGeographics", vintage="2024–2025", description="Norway: Kartverket kommune borders 2024. Finland: kunta 1:1,000,000, 2025 (geo.stat.fi). Denmark: GISCO LAU 2021 1:1M. Wikidata (CC0) supplies municipal seats (P36, P625).",
      used_for=["Map ownership", "City seats"], files=[fx("https://github.com/robhop/fylker-og-kommuner"), fx("https://geo.stat.fi/geoserver/wfs (tilastointialueet:kunta1000k_2025)", "fi_kunta.txt"), fx("https://gisco-services.ec.europa.eu/distribution/v2/lau/", "dk_kommune_lonlat.txt"), fx("https://query.wikidata.org/sparql", "wd_seats.txt")]),
]

S += [
 dict(id="nve", title="NVE: hydropower and wind power plants in operation", publisher="Norges vassdrags- og energidirektorat (NVE)", homepage="https://api.nve.no/doc/kraftverk/",
      license="NLOD 2.0", vintage="retrieved 2026-12-06", description="Every Norwegian hydropower station in operation (1,868; maximum output, mean annual production 1991–2020, kommune) and every wind farm in operation (installed MW, turbines, kommune). Stations of at least 200 MW and wind farms are mapped.",
      used_for=["Resources: hydro and wind (Norway)"], files=[fx("https://api.nve.no/web/Powerplant/GetHydroPowerPlantsInOperation", "nve.json"), fx("https://api.nve.no/web/WindPowerplant/GetWindPowerPlantsInOperation")]),
 dict(id="energiavirasto", title="Energiavirasto: power plant register", publisher="Energiavirasto (Energy Authority, Finland)", homepage="https://energiavirasto.fi/toimitusvarmuus",
      license="CC BY 4.0", vintage="22 May 2026", description="Finnish power plants of at least 1 MW with type, maximum electrical capacity, location and fuel, as notified by their owners. Nuclear, thermal (≥ 100 MW) and wind are mapped.",
      used_for=["Resources: nuclear, thermal and wind (Finland)"], files=[fx("https://energiavirasto.fi/documents/11120570/0/Energiaviraston%20voimalaitosrekisteri%2022052026.xlsx", "fi_plants.json")]),
 dict(id="ens", title="Energistyrelsen: wind turbine register and plant master data", publisher="Energistyrelsen (Danish Energy Agency)", homepage="https://ens.dk/analyser-og-statistik/data-oversigt-over-energisektoren",
      license="Free reuse with attribution", vintage="October 2026 (turbines); 2025 (plants)", description="Every grid-connected Danish wind turbine with capacity, location (UTM 32) and grid date, summed per 5 km and then per hex; offshore farms included. Plant master data (stamdata, værk) for electrical capacity of thermal plants.",
      used_for=["Resources: wind and thermal (Denmark)"], files=[fx("https://ens.dk/media/8748/download", "dk_wind.json"), fx("https://ens.dk/media/7197/download")]),
 dict(id="gtk_mines", title="GTK: ore mining in Finland 2025", publisher="Geologian tutkimuskeskus (GTK), with mining data from Tukes", homepage="https://www.gtk.fi/en/current/mining-and-deposit-maps/",
      license="CC BY 4.0", vintage="24 June 2026", description="Map of Finnish mines with ore extraction in 2025 and their metals. GTK publishes tonnage per mine only as map symbols, so the mapped Finnish mines carry no tonnage.",
      used_for=["Resources: metal mines (Finland)"], files=[fx("https://www.gtk.fi/app/uploads/2026/06/Ore-mining-in-finland-2025-gtk-24062026.pdf")]),
 dict(id="eurostat_transport", title="Eurostat: maritime ports and airports", publisher="Eurostat", homepage="https://ec.europa.eu/eurostat/web/transport",
      license="CC BY 4.0", vintage="2024 (ports), 2025 (airports)", description="Gross weight of goods handled per port (mar_go_am_no, mar_go_am_fi, mar_go_am_dk; 2024, loaded + unloaded), passengers per port (mar_pa_qm_*, 2024 quarters summed) and passengers carried per airport (avia_paoa, 2025) for Norway, Finland and Denmark.",
      used_for=["Infrastructure: ports and airports (Norway, Finland, Denmark)"], files=[fx("https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/avia_paoa", "eurostat_transport.json"), fx("https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/mar_go_am_no")]),
 dict(id="wikidata_x", title="Wikidata: places in Norway, Finland and Denmark", publisher="Wikimedia Foundation (CC0)", homepage="https://query.wikidata.org/",
      license="CC0", vintage="retrieved 2026-12-06", description="Coordinates and attributes for Nordic power stations, ports (UN/LOCODE), airports (ICAO), national parks (area, inception), World Heritage sites (inscription year), universities and military bases, by SPARQL. Used for placement and for attributes no statistics office publishes.",
      used_for=["Placement of Nordic sites", "National parks", "World Heritage", "Military bases"], files=[fx("https://query.wikidata.org/sparql", "wd_layers.json"), fx("https://query.wikidata.org/sparql (Finnish national parks)", "wd_fi_parks.json")]),
 dict(id="nordic_power", title="Nordic power plant registers", publisher="NVE · Energiavirasto · Energistyrelsen", homepage="https://energiavirasto.fi/toimitusvarmuus",
      license="see the NVE, Energiavirasto and ENS entries", vintage="2025–2026", description="Umbrella entry for the thermal plant layer: Finland from Energiavirasto's register, Denmark from Energistyrelsen's plant master data (Avedøre from Wikidata).",
      used_for=["Resources: thermal plants"], files=[fx("See the Energiavirasto and ENS entries")]),
]
for s in S:
    for x in s["files"]:
        x.setdefault("retrieved", "")
json.dump(S, open("/tmp/se/web/data/sources.json", "w"), ensure_ascii=False, indent=1)
print(len(S), "sources;", len(scb_tabs), "SCB tables;", len(kol), "Kolada KPIs")
