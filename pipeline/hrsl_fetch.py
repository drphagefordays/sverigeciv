"""Sum Meta/CIESIN High Resolution Settlement Layer (HRSL, CC BY 4.0) population into a 0.01-degree grid over NO/FI/DK.
Reads the public COGs on AWS (dataforgood-fb-data) at full 1-arc-second resolution, one 1x1 degree square per task."""
import rasterio, numpy as np, os, sys
from rasterio.windows import from_bounds
from concurrent.futures import ThreadPoolExecutor
URL = '/vsicurl/https://dataforgood-fb-data.s3.amazonaws.com/hrsl-cogs/hrsl_general/hrsl_general-latest.vrt'
os.environ['GDAL_DISABLE_READDIR_ON_OPEN'] = 'EMPTY_DIR'
LON0, LON1, LAT0, LAT1 = 4, 32, 54, 72
def job(sq):
    lon, lat = sq
    out = f'/tmp/nord/hrsl/{lon}_{lat}.npy'
    if os.path.exists(out): return
    with rasterio.open(URL) as src:
        top = min(lat + 1, 71.33)
        if top <= lat: np.save(out, np.zeros((100, 100), np.float32)); return
        w = from_bounds(lon, lat, lon + 1, top, src.transform)
        a = src.read(1, window=w, boundless=True, fill_value=np.nan)
    a = np.nan_to_num(a)
    full = np.zeros((3600, 3600), np.float32); full[3600 - a.shape[0]:, :a.shape[1]] = a[:, :3600] if a.shape[0] <= 3600 else a[-3600:, :3600]
    s = full.reshape(100, 36, 100, 36).sum(axis=(1, 3))   # row 0 = north edge
    np.save(out, s.astype(np.float32))
sqs = [(lo, la) for lo in range(LON0, LON1) for la in range(LAT0, LAT1)]
with ThreadPoolExecutor(8) as ex:
    for i, _ in enumerate(ex.map(job, sqs)):
        if i % 50 == 0: print(i, len(sqs), flush=True)
print('done')
