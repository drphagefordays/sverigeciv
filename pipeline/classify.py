import sys, json, math, pickle, numpy as np
sys.path.insert(0, '/tmp/se/build')
from collections import Counter
m = pickle.load(open('/tmp/se/cache/gridmeta.pkl', 'rb'))
z = np.load('/tmp/se/cache/samples.npz')
cols, rows, R, ns = m['cols'], m['rows'], m['R'], m['nsamp']
size = cols * rows
kidx = z['kidx'].reshape(size, ns); kidx_x = z['kidx_x'].reshape(size, ns); fidx = z['fidx'].reshape(size, ns); onland = z['onland'].reshape(size, ns)
wc = z['wc'].reshape(size, ns); dem = z['dem'].reshape(size, ns); bathy = z['bathy'].reshape(size, ns)
kcodes, lcodes = m['kcodes'], m['lcodes']
lan_of_k = np.array([lcodes.index(k[:2]) for k in kcodes])
isw = (wc == 80) | (wc == 0)
swe_land = (kidx >= 0) & ~isw
x_land = (kidx < 0) & (kidx_x >= 0) & ~isw
for_land = (kidx < 0) & (kidx_x < 0) & (fidx >= 0) & ~isw
kcodes_x, lcodes_x, lan_of_x = m['kcodes_x'], m['lcodes_x'], m['lan_of_x']
lan_of_kx = np.array([lcodes_x.index(lan_of_x[k]) for k in kcodes_x])
lake = isw & (onland | (dem > 2))   # inland water: inside the Natural Earth land outline, or a water surface above 2 m (Copernicus DEM)
sea = isw & ~lake
std_all = []
stats = {}
def nb(i):
    c, r = i % cols, i // cols
    offs = (((1,0),(0,1),(-1,1),(-1,0),(-1,-1),(0,-1)), ((1,0),(1,1),(0,1),(-1,0),(0,-1),(1,-1)))[r & 1]
    return [(r+dr)*cols + c+dc for dc, dr in offs if 0 <= c+dc < cols and 0 <= r+dr < rows]
nsw = swe_land.sum(1); nx = x_land.sum(1); nfo = for_land.sum(1); nlake = lake.sum(1); nsea = sea.sum(1)
land_share = (nsw + nx + nfo) / ns
std = np.zeros(size); mean = np.zeros(size)
for i in range(size):
    v = dem[i][(swe_land[i] | x_land[i] | for_land[i]) & (dem[i] > -9000)]
    if len(v): mean[i] = v.mean(); std[i] = v.std()
sel = nsw > ns / 2
print('swedish land hexes', sel.sum())
for q in [50, 75, 90, 95, 98, 99]: print('std p', q, round(np.percentile(std[sel], q)), 'mean p', round(np.percentile(mean[sel], q)))
bu = np.array([(wc[i][swe_land[i]] == 50).mean() if nsw[i] else 0 for i in range(size)])
for q in [90, 95, 98, 99, 99.5]: print('built p', q, round(np.percentile(bu[sel], q) * 100, 1))
print('top built', sorted(bu[sel])[-15:])

# ---------------- classification ----------------
LAND, OCEAN, COAST, LAKE = 0, 1, 2, 3
owner = [-1] * size; water = [OCEAN] * size; county = [-1] * size
owner_x = [-1] * size; county_x = [-1] * size; kweights_x = [None] * size
elev = [0] * size; elev_max = [0] * size; relief = [0] * size; cover = [0] * size
PCTK = ['forest', 'crop', 'pasture', 'grass', 'shrub', 'wetland', 'developed']
pct = {k: [0] * size for k in PCTK}
kweights = [None] * size   # per cell: {kommun index: share of the cell's Swedish land samples}
URBAN_MIN_PCT = 8
H_HILLS, H_MOUNT, MEAN_MOUNT, MEAN_PEAK = 60, 150, 750, 1000
def classify_relief(mn, sd):
    if mn >= MEAN_PEAK: return 3
    if sd >= H_MOUNT or mn >= MEAN_MOUNT: return 2
    if sd >= H_HILLS: return 1
    return 0
def valley(v):
    if len(v) < 6: return False
    v = sorted(v); lo = v[:max(3, int(len(v) * 0.6))]
    return lo[-1] < 400 and lo[-1] - lo[0] < 60
for i in range(size):
    land_n = nsw[i] + nx[i] + nfo[i]
    if land_n * 2 >= ns and land_n > 0:
        water[i] = LAND
        if nsw[i] >= nfo[i] and nsw[i] >= nx[i]:
            ks = Counter(kidx[i][swe_land[i]].tolist())
            ls = Counter()
            for k, c in ks.items(): ls[lan_of_k[k]] += c
            owner[i] = int(ls.most_common(1)[0][0])
            county[i] = int(max((k for k in ks if lan_of_k[k] == owner[i]), key=lambda k: ks[k]))
            tot = sum(ks.values()); kweights[i] = {int(k): c / tot for k, c in ks.items()}
        else:
            owner[i] = -2
            if nx[i] >= nfo[i]:
                ks = Counter(kidx_x[i][x_land[i]].tolist()); ls = Counter()
                for k, c in ks.items(): ls[lan_of_kx[k]] += c
                owner_x[i] = int(ls.most_common(1)[0][0])
                county_x[i] = int(max((k for k in ks if lan_of_kx[k] == owner_x[i]), key=lambda k: ks[k]))
                tot = sum(ks.values()); kweights_x[i] = {int(k): c / tot for k, c in ks.items()}
        lm = (swe_land[i] | x_land[i] | for_land[i]) & (dem[i] > -9000)
        v = dem[i][lm]
        if len(v):
            elev[i] = int(round(v.mean())); elev_max[i] = int(round(v.max()))
            rl = classify_relief(v.mean(), v.std())
            if rl in (1, 2) and valley(v.tolist()): rl -= 1
            relief[i] = rl
        if owner[i] >= 0 or owner_x[i] >= 0:
            cls = wc[i][swe_land[i]] if owner[i] >= 0 else wc[i][x_land[i]]
            n = len(cls); cnt = Counter(cls.tolist())
            share = lambda codes: sum(cnt[c] for c in codes)
            P = {'forest': share([10]), 'crop': share([40]), 'pasture': 0, 'grass': share([30]), 'shrub': share([20, 100]),
                 'wetland': share([90, 95]), 'developed': share([50])}
            for k in PCTK: pct[k][i] = int(round(100 * P[k] / n))
            if pct['developed'][i] >= URBAN_MIN_PCT: cover[i] = 9
            else:
                groups = [('forest', 3, [10]), ('scrub', 4, [20, 100]), ('grass', 5, [30]), ('crop', 7, [40]), ('wet', 8, [90, 95]), ('bare', 10, [60]), ('ice', 11, [70])]
                best = max(groups, key=lambda g: share(g[2]))
                cover[i] = best[1] if share(best[2]) > 0 else 0
    else:
        wv = bathy[i][sea[i] | lake[i]]
        if nlake[i] > nsea[i]:
            water[i] = LAKE; elev[i] = 0
        else:
            d = bathy[i][sea[i]]
            elev[i] = int(round(min(0, d.mean()))) if len(d) else -4000
# coast vs ocean
for i in range(size):
    if water[i] == OCEAN:
        if elev[i] > -50 or any(water[j] == LAND for j in nb(i)): water[i] = COAST
print('cells: land swe', sum(1 for o in owner if o >= 0), 'foreign', owner.count(-2), 'lake', water.count(LAKE), 'coast', water.count(COAST), 'ocean', water.count(OCEAN))
print('relief', Counter(relief[i] for i in range(size) if owner[i] >= 0))
print('cover', Counter(cover[i] for i in range(size) if owner[i] >= 0))
miss = [kcodes[k] for k in range(len(kcodes)) if k not in set(county)]
print('kommuner without own cell', len(miss))
pickle.dump(dict(owner=owner, water=water, county=county, elev=elev, elev_max=elev_max, relief=relief, cover=cover, pct=pct,
                 kweights=kweights, owner_x=owner_x, county_x=county_x, kweights_x=kweights_x, URBAN_MIN_PCT=URBAN_MIN_PCT, thresholds=(H_HILLS, H_MOUNT, MEAN_MOUNT, MEAN_PEAK)), open('/tmp/se/cache/world_cls.pkl', 'wb'))
