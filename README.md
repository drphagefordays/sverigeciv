# sverigeciv: Sweden as a strategy game, built from real data

**Live: [drphagefordays.github.io/sverigeciv](https://drphagefordays.github.io/sverigeciv/)**

![Sweden drawn as a 4X strategy map: painted hex terrain, the fjäll, län borders and city banners](media/hero.jpg)

A visualiser (not a game) that draws the **real** Sweden like a turn-based strategy map. Each of the 290 kommuner
is a city with yield banners. Every län is a state. The hex terrain comes from elevation and land-cover data, and
the resources are real power plants, wind farms and mines. Roads, railways, ports, airports, Försvarsmakten units,
national parks and World Heritage sites sit on the tiles. Every number traces back to a public source in the
in-app **Almanac**.

## Credit

This is a fork of **[usaciv](https://karpathy.ai/usaciv/) by [Andrej Karpathy](https://karpathy.ai)**, released
under the MIT licence ([unmodified mirror](https://github.com/kvnloo/usaciv)). The frontend is his code: the
Canvas renderer, all the tile and city art, the lenses, the City View, the Advisors, the Explorer, the share
images, the art gallery and the in-browser trailer maker. I swapped in Swedish data, rewired the panels for what
Swedish statistics actually publish, and added Swedish terms and flavour. All the credit for the engine and the
art goes to him.

<table>
  <tr>
    <td><img src="media/fjall.jpg" alt="The fjäll around Kiruna and Gällivare: snowy peaks, mountain birch and mining towns"></td>
    <td><img src="media/lens-income.jpg" alt="The income lens: every kommun coloured by median earned income"></td>
  </tr>
  <tr>
    <td><img src="media/city-view.jpg" alt="Stockholm's City View: citizens by occupation, age, commute and education"></td>
    <td><img src="media/lund.jpg" alt="Lund, a college town, with its Campus district and the national workforce mix"></td>
  </tr>
</table>

## What's in it

- **Map:** SWEREF 99 TM projection, 10 km hexes. Terrain from Copernicus DEM and ESA WorldCover, with
  rivers, lakes and the archipelagos.
- **Yields:** Food, Production, Gold, Science and Culture. Gold is BRP (gross regional product, SCB).
  The other four are employed residents by SNI industry.
- **Lenses:** 54 in all. Income, house prices, rent per m², degrees, unemployment, the 2026 Riksdag vote,
  turnout, Svenska kyrkan membership, life expectancy, trust, broadband, EV share and more.
- **City View:**
  - Citizens by occupation (SSYK 2012), age, commute, education and country of birth.
  - Districts from occupational location quotients, with a city-type badge such as "Knowledge city",
    "Steel town" or "Military town".
- **Advisors:** People, Economy, Prosperity & Housing, Knowledge, Land, Energy, Military, Commerce, Culture,
  and the Explorer.
- **Layers:**
  - Nuclear, hydro and CHP plants, wind farms and SGU mines.
  - Ports and airports from Trafikanalys.
  - Lorry-freight routes between län.
  - Försvarsmakten units and ranges.
  - National parks, World Heritage sites and universities.
  - MCF storm, flood and wildfire history.
- **Dev pages:** `/dev/art.html` is the art gallery. `/dev/trailer.html` renders a 30-second 1080p trailer in the
  browser, with the storyboard adapted to Sweden.

## Run it

`docs/` is a self-contained static site (GitHub Pages serves it from this folder):

```sh
cd docs && python3 -m http.server 8765    # http://localhost:8765
```

## Data

There are 23 public sources. The Almanac's **Sources** page (`docs/data/sources.json`) lists each one with its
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

**Known gaps** (also stated on the page):

- Freight is measured in tonnes, not kronor, because Trafikanalys publishes no value by län pair.
- Kommuner have no BRP by industry, since SCB publishes that only for län.
- Many län electricity values are confidential, so the generation mix is national.
- Svenska kyrkan membership is from 2021.
- Sweden has no regional defence-spending or veteran statistics to match the US versions.

## Layout

- `docs/` holds the site. It is Karpathy's frontend with Swedish data in `docs/data/`.
- `pipeline/` holds the Python build scripts. Run them in this order:
  1. `world.py`, `geom.py` and `rasters.py` build the grid and terrain.
  2. `data.py` builds cities, län, kommuner and lenses.
  3. `layers.py` builds resources, infrastructure, trade, wonders, military, disasters, citizens and districts.
  4. `sources.py` writes the bibliography.
- `raw/` holds the extracts the pipeline read from SCB, Kolada, MCF, Trafikanalys and the other sources.
- `media/` holds the README screenshots.

The scripts were written for a scratch build and use absolute paths (`/tmp/se/...`), so change those before
re-running them.

**Pitfall for anyone reusing this with PxWeb:** JSON-stat `category.index` objects lose their order when parsed in
JavaScript, because integer-like keys come first. Always sort categories by their index value.

## License

MIT, see `LICENSE`. The frontend is © 2026 Andrej Karpathy. The data keeps each publisher's licence, as listed
in `docs/data/sources.json`.
