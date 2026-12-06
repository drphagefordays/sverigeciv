"""Municipality and region polygons for Norway, Finland and Denmark, in SWEREF 99 TM (EPSG:3006).

Codes are prefixed so they never clash with Swedish ones: NO0301 (kommune), NO03 (fylke); FI091 (kunta), FI01
(maakunta); DK101 (kommune), DK84 (region, NUTS 2 code). Sources:
  Norway  Kartverket 2024 via github.com/robhop/fylker-og-kommuner (CC BY 4.0), clipped to the coastline
  Finland Statistics Finland geoserver, kunta1000k_2025 (CC BY 4.0), maakunta by point-in-polygon (raw/fi_maakunta_map.txt)
  Denmark Eurostat GISCO LAU 2021 1:1M (© EuroGeographics), regions from Statistics Denmark's area hierarchy
"""
import json, os, pickle
import shapely
from shapely.geometry import shape, Polygon
from shapely.ops import unary_union, transform as shp_transform
from pyproj import Transformer

RAW = '/tmp/nord/raw'
CACHE = '/tmp/nord/cache_geom_x.pkl'
to3006 = Transformer.from_crs(4326, 3006, always_xy=True)

FYLKE = {'03': 'Oslo', '11': 'Rogaland', '15': 'Møre og Romsdal', '18': 'Nordland', '31': 'Østfold', '32': 'Akershus',
         '33': 'Buskerud', '34': 'Innlandet', '39': 'Vestfold', '40': 'Telemark', '42': 'Agder', '46': 'Vestland',
         '50': 'Trøndelag', '55': 'Troms', '56': 'Finnmark'}
MAAKUNTA = {'01': 'Uusimaa', '02': 'Varsinais-Suomi', '04': 'Satakunta', '05': 'Kanta-Häme', '06': 'Pirkanmaa',
            '07': 'Päijät-Häme', '08': 'Kymenlaakso', '09': 'Etelä-Karjala', '10': 'Etelä-Savo', '11': 'Pohjois-Savo',
            '12': 'Pohjois-Karjala', '13': 'Keski-Suomi', '14': 'Etelä-Pohjanmaa', '15': 'Pohjanmaa', '16': 'Keski-Pohjanmaa',
            '17': 'Pohjois-Pohjanmaa', '18': 'Kainuu', '19': 'Lappi', '21': 'Ahvenanmaa'}
REGION_DK = {'81': 'Nordjylland', '82': 'Midtjylland', '83': 'Syddanmark', '84': 'Hovedstaden', '85': 'Sjælland'}
# Danish kommune → region (NUTS 2 code); checked against Statistics Denmark's FOLK1A area list (see nordic_data.py)
DK_REG = {}
for reg, codes in {
    '84': '101 147 151 153 155 157 159 161 163 165 167 169 173 175 183 185 187 190 201 210 217 219 223 230 240 250 260 270 400 411',
    '85': '253 259 265 269 306 316 320 326 329 330 336 340 350 360 370 376 390',
    '83': '410 420 430 440 450 461 479 480 482 492 510 530 540 550 561 563 573 575 580 607 621 630',
    '82': '615 657 661 665 671 706 707 710 727 730 740 741 746 751 756 760 766 779 791',
    '81': '773 787 810 813 820 825 840 846 849 851 860'}.items():
    for c in codes.split(): DK_REG[c] = reg


def _decode(s, q, ll):
    polys = []
    for p in s.split('#'):
        rings = []
        for r in p.split('/'):
            X = Y = 0; pts = []
            for tok in r.split(' '):
                if ',' not in tok: continue
                dx, dy = tok.split(','); X += int(dx); Y += int(dy); pts.append((X * q, Y * q))
            if len(pts) >= 4:
                if ll:
                    xs, ys = to3006.transform([a for a, _ in pts], [b for _, b in pts]); pts = list(zip(xs, ys))
                rings.append(pts)
        if rings:
            pg = Polygon(rings[0], rings[1:])
            if not pg.is_valid: pg = pg.buffer(0)
            polys.append(pg)
    return unary_union(polys)


def load():
    """→ (kom, lan, names, lan_of, country_of): polygons keyed by prefixed code."""
    if os.path.exists(CACHE):
        return pickle.load(open(CACHE, 'rb'))
    kom, names, lan_of = {}, {}, {}
    # Norway
    d = json.load(open('/tmp/nord/dl/rh/Kommuner-M.geojson'))
    for f in d['features']:
        c = 'NO' + f['properties']['kommunenummer']
        g = shp_transform(lambda x, y, z=None: to3006.transform(x, y), shape(f['geometry']))
        kom[c] = g.buffer(0); names[c] = f['properties']['kommunenavn']; lan_of[c] = 'NO' + c[2:4]
    # Finland
    fmap = dict(t.split(':') for t in open(f'{RAW}/fi_maakunta_map.txt').read().split())
    for line in open(f'{RAW}/fi_kunta.txt').read().strip().split('\n'):
        code, name, g = line.split('|', 2)
        c = 'FI' + code; kom[c] = _decode(g, 200.0, False).buffer(0); names[c] = name; lan_of[c] = 'FI' + fmap[code]
    # Denmark (lon/lat quantised at 0.001°); Christiansø (411) has no kommune status and is left out
    for line in open(f'{RAW}/dk_kommune_lonlat.txt').read().strip().split('\n'):
        code, name, g = line.split('|', 2)
        if code == '411': continue
        c = 'DK' + code; kom[c] = _decode(g, 0.001, True).buffer(0); names[c] = name; lan_of[c] = 'DK' + DK_REG[code]
    lan = {}
    for c, g in kom.items(): lan.setdefault(lan_of[c], []).append(g)
    lan = {l: unary_union(v).buffer(0) for l, v in lan.items()}
    for l in lan:
        cc, n = l[:2], l[2:]
        names[l] = {'NO': FYLKE, 'FI': MAAKUNTA, 'DK': REGION_DK}[cc][n]
    country_of = {c: c[:2] for c in list(kom) + list(lan)}
    out = (kom, lan, names, lan_of, country_of)
    pickle.dump(out, open(CACHE, 'wb'))
    return out


if __name__ == '__main__':
    kom, lan, names, lan_of, country_of = load()
    from collections import Counter
    print(len(kom), 'municipalities', Counter(c[:2] for c in kom), len(lan), 'regions', Counter(l[:2] for l in lan))
    for cc in ('NO', 'FI', 'DK'):
        print(cc, 'area km2', round(sum(g.area for c, g in kom.items() if c[:2] == cc) / 1e6))
    from shapely.geometry import Point
    for nm, lon, lat in [('Oslo', 10.75, 59.91), ('Bergen', 5.32, 60.39), ('Helsinki', 24.94, 60.17), ('Tromsø', 18.96, 69.65),
                         ('Mariehamn', 19.94, 60.10), ('København', 12.57, 55.68), ('Aarhus', 10.21, 56.15), ('Rovaniemi', 25.73, 66.50)]:
        x, y = to3006.transform(lon, lat); p = Point(x, y)
        print(nm, [(c, names[c], lan_of[c]) for c, g in kom.items() if g.contains(p)])
