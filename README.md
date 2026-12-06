# sverigeciv: Sweden as a strategy game

This project draws Sweden as a hex map in the style of Civilization. It uses real public data on people, money, energy, land, trade, culture, disasters and defence. It is a fork of [usaciv](https://karpathy.ai/usaciv/) by Andrej Karpathy (MIT). The frontend is his code, adapted to Swedish data.

## Run it

The site is static. Serve `web/` with any static file server:

```sh
cd web && python3 -m http.server 8765
# open http://localhost:8765
```

## Model

- **Grid:** SWEREF 99 TM projection, flat hexes with a 10 km radius, 84 × 120 cells.
- **States = län:** the 21 counties (regions).
- **Cities = kommuner:** the 290 municipalities. Sweden has no unit between kommun and län that matches a US metro area, so each kommun is both a city (banner) and a fine-level unit.
- **Money:** Swedish kronor (kr).

## Data

Every number comes from a public source. The Almanac's **Sources** page lists all 23 sources with licence, vintage and files (`web/data/sources.json`). The main ones:

- **SCB (Statistics Sweden)** via PxWebApi v2, 25 tables: population, income, housing prices and rents, BRP, occupations (SSYK 2012), electricity and the 2026 Riksdag election.
- **SCB geodata:** borders, tätorter (urban areas) and the 1 km population grid.
- **Kolada:** 20 KPIs.
- **MCF (IDA):** rescue-service incidents for storm, flood, landslide and wildfire.
- **Trafikanalys:** ports, airports and road freight.
- **Energy and mines:** Vindbrukskollen wind farms, Wikidata power stations, SGU mines.
- **Heritage and universities:** Naturvårdsverket national parks, UNESCO World Heritage sites, UKÄ universities.
- **Defence:** SFS 2024:1333 (Försvarsmakten units) and OpenStreetMap military ranges.
- **Terrain and base map:** ESA WorldCover, Copernicus DEM, Natural Earth.

Known gaps, which the page also states:

- Freight is in tonnes, not kronor.
- Kommuner have no BRP by industry, because SCB publishes it only for län.
- Many län electricity values are confidential, so the generation mix is national.
- Svenska kyrkan membership is from 2021.

## Layout

- `web/` is the site: Karpathy's frontend with Swedish data in `web/data/`.
- `pipeline/` holds the Python build scripts:
  - `world.py`, `geom.py` and `rasters.py` build the grid and terrain.
  - `data.py` builds cities, län, kommuner and lenses.
  - `layers.py` builds resources, infrastructure, trade, wonders, military, disasters, citizens and districts.
  - `sources.py` writes the source list.
- `raw/` holds the extracts the pipeline read. These were fetched from SCB, Kolada, MCF, Trafa and others.

The scripts were written for a scratch build. They use absolute paths (`/tmp/se/...`), so change those before you re-run them. Run them in this order: `world.py`, `data.py`, `layers.py`, `sources.py`.

### Pitfall

JSON-stat `category.index` objects lose their order when parsed in JavaScript, because integer-like keys come first. Always sort categories by their index value.

## License

MIT. See `LICENSE`; the frontend is © 2026 Andrej Karpathy. The data keeps each publisher's licence, as listed in `web/data/sources.json`.
