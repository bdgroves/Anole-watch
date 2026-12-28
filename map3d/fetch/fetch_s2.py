"""A cloud-free Sentinel-2 blend of the whole archipelago, 10 m, UTM 20N: red green blue nir. Mostly wanted for the sea and reefs, and for how green each island is."""
import json, os, time, urllib.request, warnings, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np, rasterio
from rasterio.vrt import WarpedVRT
from rasterio.transform import from_origin
from rasterio.enums import Resampling
from scipy import ndimage as ndi
from areas import AREAS
warnings.simplefilter('ignore')
os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR', GDAL_HTTP_MAX_RETRY='6', GDAL_HTTP_RETRY_DELAY='2', AWS_NO_SIGN_REQUEST='YES', GDAL_HTTP_MULTIPLEX='YES', VSI_CACHE='TRUE')
X0, Y0, X1, Y1 = AREAS['all']['box']; R = 10; BL = 2200                     # work in blocks of 22 km


def search():
    F, body = [], {"collections": ["sentinel-2-l2a"], "bbox": [-61.93, 15.77, -60.94, 16.56], "datetime": "2021-11-01T00:00:00Z/2026-12-20T23:59:59Z", "query": {"eo:cloud_cover": {"lt": 25}}, "limit": 200}
    while True:
        j = json.loads(urllib.request.urlopen(urllib.request.Request("https://earth-search.aws.element84.com/v1/search", data=json.dumps(body).encode(), headers={'Content-Type': 'application/json'}), timeout=90).read())
        F += j['features']; nx = [l for l in j.get('links', []) if l.get('rel') == 'next']
        if not nx or not j['features']: return F
        body = nx[0].get('body', body)


F = search(); by = {}
for f in F: by.setdefault('_'.join(f['id'].split('_')[1:3]), f)                      # one look per tile and day
S = {}
for f in sorted(by.values(), key=lambda f: f['properties']['eo:cloud_cover']): S.setdefault(f['id'].split('_')[1], []).append(f)
print({k: (len(v), round(v[0]['properties']['eo:cloud_cover'], 1), round(v[min(25, len(v) - 1)]['properties']['eo:cloud_cover'], 1)) for k, v in S.items()}, flush=True)
K = [f for v in S.values() for f in v[:26]]


def read(u, a, d, w, h):
    for k in range(4):
        try:
            with rasterio.open(u) as r, WarpedVRT(r, crs='EPSG:32620', transform=from_origin(a, d, R, R), width=w, height=h, resampling=Resampling.nearest, nodata=0) as v: return v.read(1)
        except Exception as e: err = e; time.sleep(3)
    print('  fail', u[-60:], repr(err)[:100]); return None


H, W_ = (Y1 - Y0) // R, (X1 - X0) // R; out = np.zeros((4, H, W_), 'u2'); cnt = np.zeros((H, W_), 'u1')
for j in range(0, H, BL):
    for i in range(0, W_, BL):
        h, w = min(BL, H - j), min(BL, W_ - i); a, d = X0 + i * R, Y1 - j * R

        def one(f):
            A = f['assets']; s = read(A['scl']['href'], a, d, w, h)
            if s is None: return None
            bad = ndi.binary_dilation(np.isin(s, [3, 8, 9, 10]), iterations=6) | np.isin(s, [0, 1])
            if (~bad).mean() < .08: return None
            B = [read(A[k]['href'], a, d, w, h) for k in ('red', 'green', 'blue', 'nir')]
            if any(b is None for b in B): return None
            im = np.stack(B).astype('f4'); P = f['properties']
            if float(P.get('s2:processing_baseline', '0') or 0) >= 4 and not P.get('earthsearch:boa_offset_applied', False): im -= 1000
            im[:, bad | (B[0] == 0)] = np.nan; return im.astype('f2')
        with ThreadPoolExecutor(8) as ex: st = [s for s in ex.map(one, K) if s is not None]
        if not st: print('nothing at', i, j); continue
        st = np.stack(st); n = np.isfinite(st[:, 0]).sum(0)
        for y in range(0, h, 100): out[:, j + y:j + y + 100, i:i + w] = np.nan_to_num(np.clip(np.nanpercentile(st[:, :, y:y + 100].astype('f4'), 33, axis=0), 1, 12000)).astype('u2')
        cnt[j:j + h, i:i + w] = np.clip(n, 0, 255); print('block', i // BL, j // BL, 'looks', len(st), 'median', int(np.median(n)), 'never clear', round(float((n == 0).mean()), 4), flush=True)
for k, nm in enumerate(('red', 'green', 'blue', 'nir')):
    with rasterio.open(f'data/s2-{nm}.tif', 'w', driver='GTiff', width=W_, height=H, count=1, dtype='uint16', crs='EPSG:32620', transform=from_origin(X0, Y1, R, R), compress='deflate', predictor=2, zlevel=9, tiled=True) as o: o.write(out[k], 1)
with rasterio.open('data/s2-looks.tif', 'w', driver='GTiff', width=W_, height=H, count=1, dtype='uint8', crs='EPSG:32620', transform=from_origin(X0, Y1, R, R), compress='deflate', tiled=True) as o: o.write(cnt, 1)
print('DONE')
