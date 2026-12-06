"""Raster samplers: Copernicus GLO-90 DEM (land elevation), ESA WorldCover 2021 (land cover),
AWS Terrain Tiles terrarium (bathymetry). Each sampler takes lon/lat arrays and returns values."""
import math, os, io, numpy as np, rasterio
from rasterio.enums import Resampling
from concurrent.futures import ThreadPoolExecutor
import urllib.request
from PIL import Image

CACHE = '/tmp/se/cache'; os.makedirs(CACHE, exist_ok=True)
os.environ.setdefault('GDAL_DISABLE_READDIR_ON_OPEN', 'EMPTY_DIR')
os.environ.setdefault('CPL_VSIL_CURL_ALLOWED_EXTENSIONS', '.tif')

def _group(lon, lat, key):
    groups = {}
    for i, k in enumerate(key):
        groups.setdefault(k, []).append(i)
    return groups

def _read_tile(url, factor, cache_name):
    p = f'{CACHE}/{cache_name}.npz'
    if os.path.exists(p):
        z = np.load(p); return z['a'], tuple(z['t'])
    try:
        with rasterio.open('/vsicurl/' + url) as d:
            h, w = d.height // factor, d.width // factor
            a = d.read(1, out_shape=(h, w), resampling=Resampling.nearest)
            b = d.bounds
            t = (b.left, b.top, (b.right - b.left) / w, (b.top - b.bottom) / h)
    except Exception as e:
        a, t = np.zeros((0, 0), dtype=np.int16), (0, 0, 0, 0)
    np.savez_compressed(p, a=a, t=np.array(t))
    return a, t

def _sample(lon, lat, tiles, nodata):
    """tiles: dict key -> (url, factor, name); key from (floor lon, floor lat) via keyfn"""
    pass

def sample_tiles(lon, lat, keyfn, urlfn, factor, nodata, threads=16):
    lon = np.asarray(lon); lat = np.asarray(lat)
    keys = [keyfn(a, b) for a, b in zip(lon, lat)]
    groups = _group(lon, lat, keys)
    out = np.full(len(lon), nodata, dtype=np.float64)
    def work(k):
        url, name = urlfn(k)
        return k, _read_tile(url, factor, name)
    with ThreadPoolExecutor(threads) as ex:
        for k, (a, t) in ex.map(work, list(groups)):
            if a.size == 0: continue
            idx = np.array(groups[k])
            left, top, dx, dy = t
            c = ((lon[idx] - left) / dx).astype(int); r = ((top - lat[idx]) / dy).astype(int)
            ok = (c >= 0) & (c < a.shape[1]) & (r >= 0) & (r < a.shape[0])
            out[idx[ok]] = a[r[ok], c[ok]]
    return out

def dem(lon, lat):
    def key(a, b): return (math.floor(a), math.floor(b))
    def url(k):
        lo, la = k
        ns = f"N{la:02d}" if la >= 0 else f"S{-la:02d}"; ew = f"E{lo:03d}" if lo >= 0 else f"W{-lo:03d}"
        n = f"Copernicus_DSM_COG_30_{ns}_00_{ew}_00_DEM"
        return f"https://copernicus-dem-90m.s3.amazonaws.com/{n}/{n}.tif", 'dem_' + n
    return sample_tiles(lon, lat, key, url, 2, -9999)

def worldcover(lon, lat):
    def key(a, b): return (math.floor(a / 3) * 3, math.floor(b / 3) * 3)
    def url(k):
        lo, la = k
        n = f"ESA_WorldCover_10m_2021_v200_N{la:02d}E{lo:03d}_Map" if lo >= 0 else f"ESA_WorldCover_10m_2021_v200_N{la:02d}W{-lo:03d}_Map"
        return f"https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/{n}.tif", 'wc_' + n
    return sample_tiles(lon, lat, key, url, 32, 0)

def _terrarium(z, x, y):
    p = f'{CACHE}/terr_{z}_{x}_{y}.npy'
    if os.path.exists(p): return np.load(p)
    try:
        b = urllib.request.urlopen(f'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png', timeout=60).read()
        im = np.asarray(Image.open(io.BytesIO(b)).convert('RGB')).astype(np.float64)
        a = im[..., 0] * 256 + im[..., 1] + im[..., 2] / 256 - 32768
    except Exception:
        a = np.full((256, 256), np.nan)
    np.save(p, a); return a

def terrarium(lon, lat, z=8):
    lon = np.asarray(lon); lat = np.asarray(lat)
    n = 2 ** z
    fx = (lon + 180) / 360 * n
    fy = (1 - np.log(np.tan(np.radians(lat)) + 1 / np.cos(np.radians(lat))) / math.pi) / 2 * n
    tx, ty = fx.astype(int), fy.astype(int)
    out = np.full(len(lon), np.nan)
    keys = {}
    for i, k in enumerate(zip(tx, ty)): keys.setdefault(k, []).append(i)
    with ThreadPoolExecutor(16) as ex:
        res = dict(zip(keys, ex.map(lambda k: _terrarium(z, *k), keys)))
    for k, idx in keys.items():
        a = res[k]; idx = np.array(idx)
        px = ((fx[idx] - k[0]) * 256).astype(int).clip(0, 255); py = ((fy[idx] - k[1]) * 256).astype(int).clip(0, 255)
        out[idx] = a[py, px]
    return out
