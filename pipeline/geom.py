"""Load SCB RegSO 2025 polygons (EPSG:3006, delta-encoded at 50 m) and dissolve to kommun / län."""
import json, pickle, os
from shapely.geometry import Polygon, MultiPolygon
from shapely.ops import unary_union

RAW = '/tmp/se/raw'
CACHE = '/tmp/se/cache_geom.pkl'

def decode(s):
    polys = []
    for p in s.split('#'):
        rings = []
        for r in p.split('/'):
            X = Y = 0; pts = []
            for tok in r.split(' '):
                if ',' not in tok: continue
                dx, dy = tok.split(','); X += int(dx); Y += int(dy); pts.append((X * 50.0, Y * 50.0))
            if len(pts) >= 4: rings.append(pts)
        if rings:
            pg = Polygon(rings[0], rings[1:])
            if not pg.is_valid: pg = pg.buffer(0)
            polys.append(pg)
    return unary_union(polys)

def load():
    if os.path.exists(CACHE):
        return pickle.load(open(CACHE, 'rb'))
    by_k = {}
    for line in open(f'{RAW}/regso.txt').read().strip().split('\n'):
        k, r, g = line.split('|', 2)
        by_k.setdefault(k, []).append(decode(g))
    kom = {k: unary_union(v).buffer(0) for k, v in by_k.items()}
    lan = {}
    for k, g in kom.items(): lan.setdefault(k[:2], []).append(g)
    lan = {l: unary_union(v).buffer(0) for l, v in lan.items()}
    pickle.dump((kom, lan), open(CACHE, 'wb'))
    return kom, lan

if __name__ == '__main__':
    kom, lan = load()
    print(len(kom), len(lan))
    from pyproj import Transformer
    t = Transformer.from_crs(4326, 3006, always_xy=True)
    from shapely.geometry import Point
    for name, lon, lat in [('Vanern', 13.2, 58.9), ('Vattern', 14.55, 58.3), ('Malaren', 17.1, 59.45), ('Stockholm', 18.07, 59.33), ('Storsjon', 14.4, 63.15)]:
        x, y = t.transform(lon, lat); p = Point(x, y)
        print(name, [k for k, g in kom.items() if g.contains(p)])
    print('total area km2', sum(g.area for g in kom.values()) / 1e6)
