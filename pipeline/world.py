"""Build the Swedish hex world (world.json + interim _world.pkl).
Projection: SWEREF 99 TM (EPSG:3006), map km with origin top-left, y down."""
import sys, json, math, pickle, numpy as np
sys.path.insert(0, '/tmp/se/build')
import shapely
from shapely.geometry import shape, Point
from shapely.strtree import STRtree
from shapely.ops import unary_union, transform as shp_transform
from pyproj import Transformer
from collections import Counter
import geom, rasters, nordic_geom

R = 10.0             # hex radius, km (20 km corner to corner)
MARGIN = 90.0        # km of context above and below the Nordic countries
MARGIN_X = 90.0      # km of context east and west
STEP = 2.0           # sample lattice step, km
OUT = '/tmp/se/web/data'
import os; os.makedirs(OUT, exist_ok=True)

kom, lan = geom.load()
kcodes = sorted(kom)
lcodes = sorted(lan)
scb = {}
for line in open('/tmp/se/raw/scb.txt').read().split('#SCB_JOBS')[0].strip().split('\n')[2:]:
    f = line.split('|'); scb[f[0]] = f[1]
kom_x, lan_x, names_x, lan_of_x, _ = nordic_geom.load()
kcodes_x = sorted(kom_x); lcodes_x = sorted(lan_x)
minx, miny, maxx, maxy = unary_union(list(lan.values()) + list(lan_x.values())).bounds
E0 = minx - MARGIN_X * 1000; N0 = maxy + MARGIN * 1000
width = (maxx - minx) / 1000 + 2 * MARGIN_X; height = (maxy - miny) / 1000 + 2 * MARGIN
SQ3 = math.sqrt(3)
cols = math.ceil(width / (SQ3 * R)) + 1; rows = math.ceil(height / (1.5 * R)) + 1
size = cols * rows
print('grid', cols, rows, size, 'w/h', width, height)

def center(i):
    c, r = i % cols, i // cols
    return SQ3 * R * (c + 0.5 * (r & 1)), 1.5 * R * r
def neighbours(i):
    c, r = i % cols, i // cols
    offs = (((1,0),(0,1),(-1,1),(-1,0),(-1,-1),(0,-1)), ((1,0),(1,1),(0,1),(-1,0),(0,-1),(1,-1)))[r & 1]
    out = []
    for dc, dr in offs:
        cc, rr = c + dc, r + dr
        if 0 <= cc < cols and 0 <= rr < rows: out.append(rr * cols + cc)
    return out

# lattice offsets inside a pointy-top hex of radius R
offs = []
n = int(R / STEP) + 2
for a in range(-n, n + 1):
    for b in range(-n, n + 1):
        x = (a + 0.5 * (b & 1)) * STEP; y = b * STEP * SQ3 / 2
        # pointy-top hex: |y| <= R, |x|*sqrt3/2 + |y|/2 <= R*sqrt3/2  (with x horizontal)
        ax, ay = abs(x), abs(y)
        if ax <= R * SQ3 / 2 and ax * 0.5 + ay * SQ3 / 2 <= R * SQ3 / 2 * SQ3 / 2 * 2 / SQ3 * SQ3 / 2 * 2 / SQ3 * 1.0 and ay <= R:
            pass
        # simpler exact test: distance in hex metric
        if ax <= R * SQ3 / 2 and (ay + ax / SQ3) <= R:
            offs.append((x, y))
offs = np.array(offs)
print('samples per hex', len(offs))

cx = np.array([center(i)[0] for i in range(size)]); cy = np.array([center(i)[1] for i in range(size)])
SX = (cx[:, None] + offs[None, :, 0]).ravel(); SY = (cy[:, None] + offs[None, :, 1]).ravel()
cell_of = np.repeat(np.arange(size), len(offs))
E = E0 + SX * 1000; N = N0 - SY * 1000
to_ll = Transformer.from_crs(3006, 4326, always_xy=True)
lon, lat = to_ll.transform(E, N)

# --- polygons ---
pts = shapely.points(E, N)
ktree = STRtree([kom[k] for k in kcodes])
pi, gi = ktree.query(pts, predicate='within')
kidx = np.full(len(E), -1); kidx[pi] = gi
xtree = STRtree([kom_x[k] for k in kcodes_x])
pi, gi = xtree.query(pts, predicate='within')
kidx_x = np.full(len(E), -1); kidx_x[pi] = gi
# foreign countries (Natural Earth 10m via world-atlas)
from_ll = Transformer.from_crs(4326, 3006, always_xy=True)
tj = json.load(open('/tmp/se/raw/npm/world-atlas-2.0.2/package/countries-10m.json'))
def topo_features(t, obj):
    sc = t['transform']['scale']; tr = t['transform']['translate']
    arcs = []
    for a in t['arcs']:
        x = y = 0; pts_ = []
        for dx, dy in a:
            x += dx; y += dy; pts_.append((x * sc[0] + tr[0], y * sc[1] + tr[1]))
        arcs.append(pts_)
    def ring(ix):
        out = []
        for k in ix:
            seg = arcs[k] if k >= 0 else arcs[~k][::-1]
            out.extend(seg if not out else seg[1:])
        return out
    feats = []
    for g in t['objects'][obj]['geometries']:
        if g['type'] == 'Polygon': polys = [g['arcs']]
        elif g['type'] == 'MultiPolygon': polys = g['arcs']
        else: continue
        feats.append((g.get('properties', {}).get('name'), polys, ring))
    return feats
foreign = []
for name, polys, ring in topo_features(tj, 'countries'):
    if name in ('Sweden', 'Norway', 'Finland', 'Denmark'): continue
    for p in polys:
        rings = [ring(r) for r in p]
        lons = [q[0] for q in rings[0]]; lats = [q[1] for q in rings[0]]
        if max(lons) < 0 or min(lons) > 40 or max(lats) < 50 or min(lats) > 73: continue
        try:
            pr = [list(zip(*from_ll.transform([q[0] for q in r], [q[1] for q in r]))) for r in rings]
            pg = shapely.Polygon(pr[0], pr[1:]).buffer(0)
            foreign.append((name, pg))
        except Exception as e:
            pass
fnames = sorted(set(n for n, _ in foreign))
ftree = STRtree([g for _, g in foreign])
pi, gi = ftree.query(pts, predicate='within')
fidx = np.full(len(E), -1); fidx[pi] = gi
# Natural Earth land (to tell lake water from sea water inside kommun polygons, which include territorial sea)
lj = json.load(open('/tmp/se/raw/npm/world-atlas-2.0.2/package/land-10m.json'))
landpolys = []
for _, polys, ring in topo_features(lj, 'land'):
    for p in polys:
        rings = [ring(r) for r in p]
        lons = [q[0] for q in rings[0]]; lats = [q[1] for q in rings[0]]
        if max(lons) < 0 or min(lons) > 40 or max(lats) < 50 or min(lats) > 73: continue
        pr = [list(zip(*from_ll.transform([q[0] for q in r], [q[1] for q in r]))) for r in rings]
        landpolys.append(shapely.Polygon(pr[0], pr[1:]).buffer(0))
ltree = STRtree(landpolys)
pi, gi = ltree.query(pts, predicate='within')
onland = np.zeros(len(E), bool); onland[pi] = True
print('polygons done')

# --- rasters ---
wc = rasters.worldcover(lon, lat).astype(int)
print('worldcover done')
dem = rasters.dem(lon, lat)
print('dem done')
bathy = rasters.terrarium(lon, lat, 8)
print('terrarium done')

np.savez_compressed('/tmp/se/cache/samples.npz', kidx=kidx, kidx_x=kidx_x, fidx=fidx, onland=onland, wc=wc, dem=dem, bathy=bathy, E=E, N=N)
pickle.dump(dict(cols=cols, rows=rows, R=R, E0=E0, N0=N0, width=width, height=height, MARGIN=MARGIN, kcodes=kcodes, lcodes=lcodes, kcodes_x=kcodes_x, lcodes_x=lcodes_x, names_x=names_x, lan_of_x=lan_of_x,
                 fnames=[n for n, _ in foreign], nsamp=len(offs), offs=offs), open('/tmp/se/cache/gridmeta.pkl', 'wb'))
print('saved')
