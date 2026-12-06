"""Place NO/FI/DK residents on the hex grid.

Spatial pattern: Meta/CIESIN High Resolution Settlement Layer (HRSL, CC BY 4.0), summed to 0.01° (hrsl_fetch.py).
Totals: each municipality's official population (SSB 1 Jan 2026, StatFin 31 Dec 2025, DST 1 Jan 2026) is spread over its
HRSL squares in proportion, so hex totals match the official counts exactly. Writes /tmp/nord/xpop.pkl.
"""
import sys, math, pickle, glob, numpy as np
from collections import defaultdict, Counter
sys.path.insert(0, '/tmp/se/build')
import shapely
from shapely.strtree import STRtree
import nordic_geom
from pyproj import Transformer

m = pickle.load(open('/tmp/se/cache/gridmeta.pkl', 'rb')); w = pickle.load(open('/tmp/se/cache/world_cls.pkl', 'rb'))
cols, rows, R, E0, N0 = m['cols'], m['rows'], m['R'], m['E0'], m['N0']; size = cols * rows; SQ3 = math.sqrt(3)
kcodes_x = m['kcodes_x']; kx = {k: i for i, k in enumerate(kcodes_x)}
owner_x, county_x, kweights_x = w['owner_x'], w['county_x'], w['kweights_x']
XM = pickle.load(open('/tmp/nord/xm.pkl', 'rb'))['XM']
kom, lan, names, lan_of, country_of = nordic_geom.load()

def cell_at(x, y):
    q = (SQ3 / 3 * x - y / 3) / R; r = (2 / 3 * y) / R
    cx, cz = q, r; cy = -cx - cz
    rx, ry, rz = math.floor(cx + .5), math.floor(cy + .5), math.floor(cz + .5)
    dx, dy, dz = abs(rx - cx), abs(ry - cy), abs(rz - cz)
    if dx > dy and dx > dz: rx = -ry - rz
    elif dy <= dz: rz = -rx - ry
    row = rz; col = rx + (row - (row & 1)) // 2
    return row * cols + col if 0 <= col < cols and 0 <= row < rows else -1
def center(i):
    c, r = i % cols, i // cols
    return SQ3 * R * (c + 0.5 * (r & 1)), 1.5 * R * r
def nbs(i):
    c, r = i % cols, i // cols
    offs = (((1,0),(0,1),(-1,1),(-1,0),(-1,-1),(0,-1)), ((1,0),(1,1),(0,1),(-1,0),(0,-1),(1,-1)))[r & 1]
    return [(r+dr)*cols + c+dc for dc, dr in offs if 0 <= c+dc < cols and 0 <= r+dr < rows]

# HRSL squares
lons, lats, vals = [], [], []
for f in glob.glob('/tmp/nord/hrsl/*.npy'):
    lo, la = map(int, f.split('/')[-1][:-4].split('_'))
    a = np.load(f)
    iy, ix = np.nonzero(a > 0.05)
    la_c = la + 1 - (iy + 0.5) / 100
    # HRSL has a few corrupt pixels (e.g. ~350,000 people in one square in central Copenhagen): cap at 20,000 people/km²
    area = 1.11195 * 1.11195 * np.cos(np.radians(la_c))
    lons.append(lo + (ix + 0.5) / 100); lats.append(la_c); vals.append(np.minimum(a[iy, ix], 20000 * area))
lons, lats, vals = np.concatenate(lons), np.concatenate(lats), np.concatenate(vals)
E, N = Transformer.from_crs(4326, 3006, always_xy=True).transform(lons, lats)
pts = shapely.points(E, N)
codes = list(kom); tree = STRtree([kom[c] for c in codes])
pi, gi = tree.query(pts, predicate='within')
gk = np.full(len(pts), -1); gk[pi] = gi
inside = gk >= 0
print('HRSL squares', len(pts), 'inside NO/FI/DK kommuner', inside.sum(), 'HRSL people inside', round(vals[inside].sum()))
# scale to official totals
hsum = defaultdict(float)
for k, v in zip(gk[inside], vals[inside]): hsum[codes[k]] += v
scale = {c: XM[c]['population'] / hsum[c] for c in codes if hsum.get(c)}
nohrsl = [c for c in codes if not hsum.get(c)]
print('kommuner without HRSL squares', nohrsl)
cellpop = np.zeros(size); cellkp = defaultdict(Counter); peak = {}
moved = lost = 0
for e, n, k, v in zip(E[inside], N[inside], gk[inside], vals[inside]):
    c = codes[k]; p = v * scale[c]
    if c not in peak or v > peak[c][2]: peak[c] = (e, n, v)
    x, y = (e - E0) / 1000, (N0 - n) / 1000
    i = cell_at(x, y)
    if i < 0: lost += p; continue
    if owner_x[i] < 0:
        cand = [j for j in nbs(i) if owner_x[j] >= 0]
        if not cand: lost += p; continue
        own = [j for j in cand if county_x[j] == kx[c]]
        i = (own or cand)[0]; moved += p
    cellpop[i] += p; cellkp[i][kx[c]] += p
# kommuner without HRSL squares (tiny islands): population at a representative point
for c in nohrsl:
    pt = kom[c].representative_point(); i = cell_at((pt.x - E0) / 1000, (N0 - pt.y) / 1000)
    if i >= 0 and owner_x[i] < 0:
        cand = [j for j in nbs(i) if owner_x[j] >= 0]; i = cand[0] if cand else -1
    if i >= 0: cellpop[i] += XM[c]['population']; cellkp[i][kx[c]] += XM[c]['population']
    peak[c] = (pt.x, pt.y, 0)
print('moved to neighbouring land hex', round(moved), 'lost (no land hex near)', round(lost), 'placed', round(cellpop.sum()),
      'official total', sum(XM[c]['population'] for c in codes))
pickle.dump(dict(cellpop=cellpop, cellkp=dict(cellkp), peak=peak), open('/tmp/nord/xpop.pkl', 'wb'))
for c in ('NO0301', 'FI091', 'DK101', 'NO5501'):
    e, n, v = peak[c]; print(c, names[c], 'peak', round(e), round(n), round(v))
