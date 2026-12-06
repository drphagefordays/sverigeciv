# sverigeciv: Norden as a strategy game, built from real data

**Live: [drphagefordays.github.io/sverigeciv](https://drphagefordays.github.io/sverigeciv/)**

![Sweden drawn as a 4X strategy map: painted hex terrain, the fjäll, län borders and city banners](media/hero.jpg)

A visualiser (not a game) that draws the **real** Nordic countries (Sweden, Norway, Finland and Denmark) like a
turn-based strategy map. Each of the 1,053 municipalities (290 Swedish kommuner, 357 Norwegian kommuner, 308 Finnish
kunnat, 98 Danish kommuner) is a city with yield banners. Every län, fylke, maakunta and Danish region is a state. The hex terrain comes from elevation and land-cover data, and
the resources are real power plants, wind farms and mines. Roads, railways, ports, airports, Försvarsmakten units,
national parks and World Heritage sites sit on the tiles. Every number traces back to a public source in the
in-app **Almanac**.

## Credit

This is a fork of **[usaciv](https://karpathy.ai/usaciv/) by [Andrej Karpathy](https://karpathy.ai)**, released
under the MIT licence ([unmodified mirror](https://github.com/kvnloo/usaciv)). The frontend is his code: the
Canvas renderer, all the tile and city art, the lenses, the City View, the Advisors, the Explorer, the share
images, the art gallery and the in-browser trailer maker. I swapped in Nordic data, rewired the panels for what
the four statistics offices actually publish, and added local terms and flavour. All the credit for the engine and the
art goes to him.

<table>
  <tr>
    <td><img src="media/fjall.jpg" alt="The fjäll around Kiruna and Gällivare: snowy peaks, mountain birch and mining towns"></td>
    <td><img src="media/lens-income.jpg" alt="The income lens: every kommun coloured by median earned income"></td>
  </tr>
  <tr>
    <td><img src="media/city-view.jpg" alt="Stockholm's City View: citizens by occu## What's in it

- **Map:** SWEREF 99 TM projection over all four countries, 10 km hexes. Terrain from Copernicus DEM and ESA
  WorldCover, with rivers, lakes, fjords and the archipelagos. Money is in euros at Eurostat's 2024 average rates.
- **Yields:** Food, Production, Gold, Science and Culture. Gold is regional GDP (SCB by kommun; Eurostat NUTS 3
  for Finland and Denmark; SSB mainland value added for Norway, shared among municipalities by jobs). The other
  four are employed residents by NACE section (SCB, SSB, Statistics Finland, Statistics Denmark).
- **Lenses:** income per consumption unit, Gini, low income, degrees, unemployment, age, born abroad, growth,
  turnout and largest party in each country's latest election, folk-church membership, land cover and more for
  all four countries; a further set (house prices, rents, EV share, crime, health, broadband and others) for Sweden only.
- **City View:** citizens by age, education and origin in all four countries; occupations and commuting in
  Sweden. Districts from location quotients (occupations in Sweden, industries elsewhere) with a city-type badge.
- **Advisors:** People, Economy (GDP by industry from Eurostat, per country), Prosperity & Housing, Knowledge,
  Land, Energy (2024 generation by country from Eurostat), Military, Commerce, Culture, and the Explorer.
- **Layers:**
  - Nuclear, hydro, thermal and wind (SCB/Wikidata/Vindbrukskollen for Sweden; NVE, Energiavirasto and
    Energistyrelsen elsewhere) and mines (SGU, GTK).
  - Ports and airports (Trafikanalys for Sweden, Eurostat for the others).
  - Lorry-freight routes between Swedish län.
  - Bases in all four countries; Försvarsmakten units and ranges in Sweden.
  - National parks, World Heritage sites and universities in all four countries.
  - MCF storm, flood and wildfire history (Sweden).
- **Dev pages:** `/dev/art.html` is the art gallery. `/dev/trailer.html` renders a 30-second 1080p trailer in the
  browser.

 wildfire history.
- **Dev pages:** `/dev/art.html` is the art gallery. `/dev/trailer.html` renders a 30-second 1080p trailer in the
  browser, with the storyboard adapted to Sweden.

## Run it

`docs/` is a self-contained static site (GitHub Pages serves it from this folder):

```sh
cd docs && python3 -m http.server 8765    # http://localhost:8765
```

## Data

There are 39 public sources. The Almanac's **Sources** page (`docs/data/sources.json`) lists each one with its
licence, vintage and files. The main ones:

| Source | Publisher | Used for |
|---|---|---|
| Statistikdatabasen, PxWebApi v2 (25 tables) | SCB | Population, income, housing, BRP, jobs, electricity |
| Riksdag election 2026 (TAB2706, TAB2707) | SCB / Valmyndigheten | Vote and turnout lenses |
| Occupational register, SSYK 2012 | SCB | Citizens, districts, military personnel |
| Geodata: borders, tätorter, 1 km population grid | SCB | Map ownership, city seats, hex population |
| Kolada (20 KPIs) | RKA | Health, trust, schools, broadband, commuting |
| Svenska kyrkan membership | Svenska kyrkan | Faith lens |
| IDA incident statistics | MCF | Disasters |
| Sjöfart, Luftfart, Lastbilstrafik | Trafikanalys | Ports, airports, trade routes |
| Vindbrukskollen | Länsstyrelserna | Wind farms |
| Power stations (SPARQL) | Wikidata | Nuclear, hydro, CHP |
| Mines in production | SGU | Mines |
| Nationalparker | Naturvårdsverket | Park wonders |
| World Heritage List | UNESCO | Heritage wonders |
| University statistics | UKÄ | Universities |
| SFS 2024:1333 | Regeringskansliet | Försvarsmakten units |
| Military land use | OpenStreetMap | Ranges |
| WorldCover 2021, Copernicus DEM GLO-90 | ESA | Terrain |
| Roads, railways, coastlines | Natural Earth | Base map |
| StatBank tables (population, education, income, jobs, elections, church) | SSB | Norway |
| StatFin tables (population, education, income, jobs, elections, church) | Statistics Finland | Finland |
| Statbank tables (FOLK1A, HFUDD11, IFOR22, RAS301, AUP01, KM6 and others) | Statistics Denmark | Denmark |
| Regional GDP and value added, electricity, ports, airports | Eurostat | All four |
| Power stations, wind farms | NVE, Energiavirasto, Energistyrelsen | Norway, Finland, Denmark |
| Mines | GTK | Finland |
| Bases, parks, ports and airports (coordinates) | Wikidata | Norway, Finland, Denmark |

**Known gaps** (also stated on the page):

- Occupations, commuting, house prices, rents, broadband, crime, health and disaster call-outs are Sweden only:
  comparable municipal series for Norway, Finland and Denmark were not found or are not on the map yet.
- Unemployment follows each country's own definition, so the advisors rank places within one country at a time.
- Municipal GDP outside Sweden is an estimate (regional GDP shared by jobs); Norway's excludes the continental shelf.
- Life expectancy by municipality exists for Sweden and Denmark only. Denmark publishes no regional income median.
- About 2.3 GW of Finnish wind could not be placed; Finnish and Norwegian mines carry no tonnage.
- Freight is measured in tonnes, not kronor, because Trafikanalys publishes no value by län pair.
- Svenska kyrkan membership is from 2021.

## Layout

- `docs/` holds the site. It is Karpathy's frontend with Swedish data in `docs/data/`.
- `pipeline/` holds the Python build scripts. Run them in this order:
  1. `world.py`, `geom.py` and `rasters.py` build the grid and terrain.
  2. `nordic_data.py`, `nordic_extra.py` and `nordic_region_extra.py` parse the Norwegian, Finnish and Danish
     extracts; `data.py` then builds cities, regions, municipalities and lenses for all four countries.
  3. `layers.py` builds resources, infrastructure, trade, wonders, military, disasters, citizens and districts.
  4. `sources.py` writes the bibliography.
- `raw/` holds the extracts the pipeline read from SCB, Kolada, MCF, Trafikanalys and the other sources;
  `raw/nordic/` holds the SSB, Statistics Finland, Statistics Denmark, Eurostat, NVE, Energiavirasto, Energistyrelsen,
  GTK and Wikidata extracts.
- `media/` holds the README screenshots.

The scripts were written for a scratch build and use absolute paths (`/tmp/se/...`, `/tmp/nord/...`), so change those before
re-running them.

**Pitfall for anyone reusing this with PxWeb:** JSON-stat `category.index` objects lose their order when parsed in
JavaScript, because integer-like keys come first. Always sort categories by their index value.

## License

MIT, see `LICENSE`. The frontend is © 2026 Andrej Karpathy. The data keeps each publisher's licence, as listed
in `docs/data/sources.json`.
