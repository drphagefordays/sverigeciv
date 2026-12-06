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
for s in S:
    for x in s["files"]:
        x.setdefault("retrieved", "")
json.dump(S, open("/tmp/se/web/data/sources.json", "w"), ensure_ascii=False, indent=1)
print(len(S), "sources;", len(scb_tabs), "SCB tables;", len(kol), "Kolada KPIs")
