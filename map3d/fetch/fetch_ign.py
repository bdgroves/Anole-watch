"""Aerial photos (BD ORTHO), laser terrain and tree heights (LiDAR HD) and coast terrain with shallow seafloor (RGE ALTI) from IGN,
the French mapping agency. Open Licence 2.0. usage: fetch_ign.py area [area ...]"""
import sys, io, time, urllib.request, urllib.error, numpy as np, rasterio
from rasterio.transform import from_origin, from_bounds
from rasterio.warp import reproject, Resampling
from rasterio.io import MemoryFile
from pyproj import Transformer
from concurrent.futures import ThreadPoolExecutor
from areas import AREAS
W = 'https://data.geopf.fr/wms-r/wms?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&STYLES='
G = 'ELEVATION.ELEVATIONGRIDCOVERAGE.'
LAY = {'photo': 'HR.ORTHOIMAGERY.ORTHOPHOTOS', 'ground': 'IGNF_LIDAR-HD_MNT_' + G + 'WGS84G', 'trees': 'IGNF_LIDAR-HD_MNH_' + G + 'WGS84G', 'coast': G + 'HIGHRES', 'top': G + 'HIGHRES.MNS'}
B2L = Transformer.from_crs(32620, 4326, always_xy=True)


def get(u):
    for k in range(7):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'map-data/1.0'}), timeout=180) as r:
                b = r.read()
                if b[:5] == b'<?xml' or b[:8] == b'<Service': raise ValueError(b[:200])
                return b
        except Exception as e:
            err = e; time.sleep(2 + 4 * k)
    print('  gave up', repr(err)[:160], u[:200]); return None


def layer(kind, box, res):
    """One layer over one box, asked for in lat/lon tiles and warped onto the UTM grid."""
    x0, y0, x1, y1 = box; w, h = round((x1 - x0) / res), round((y1 - y0) / res); photo = kind == 'photo'
    out = np.zeros((3, h, w), 'u1') if photo else np.full((1, h, w), -9999, 'f4')
    T, jobs = 1600, []
    for j in range(0, h, T):
        for i in range(0, w, T):
            jobs.append((j, i, min(T, h - j), min(T, w - i)))

    def one(q):
        j, i, hh, ww = q; a, b, c, d = x0 + i * res, y1 - (j + hh) * res, x0 + (i + ww) * res, y1 - j * res
        P = [B2L.transform(x, y) for x in np.linspace(a, c, 5) for y in np.linspace(b, d, 5)]; lo = [p[0] for p in P]; la = [p[1] for p in P]
        m = res / 105000 * 3; W_, E_, S_, N_ = min(lo) - m, max(lo) + m, min(la) - m, max(la) + m
        pw, ph = int((E_ - W_) * 106900 / res) + 1, int((N_ - S_) * 110650 / res) + 1
        u = f'{W}&LAYERS={LAY[kind]}&CRS=EPSG:4326&BBOX={S_},{W_},{N_},{E_}&WIDTH={pw}&HEIGHT={ph}&FORMAT=' + ('image/png' if photo else 'image/x-bil;bits=32')
        r = get(u)
        if r is None: return
        if photo:
            from PIL import Image
            src = np.asarray(Image.open(io.BytesIO(r)).convert('RGB')).transpose(2, 0, 1)
        else:
            src = np.frombuffer(r, '<f4').reshape(1, ph, pw).copy(); src[(src < -900) | (src > 5000)] = -9999
        dst = np.zeros((src.shape[0], hh, ww), src.dtype) if photo else np.full((1, hh, ww), -9999, 'f4')
        reproject(src, dst, src_transform=from_bounds(W_, S_, E_, N_, pw, ph), src_crs='EPSG:4326', dst_transform=from_origin(a, d, res, res), dst_crs='EPSG:32620',
                  resampling=Resampling.cubic if photo else Resampling.bilinear if kind != 'trees' else Resampling.nearest, src_nodata=None if photo else -9999, dst_nodata=None if photo else -9999)
        out[:, j:j + hh, i:i + ww] = dst
    with ThreadPoolExecutor(6) as ex: list(ex.map(one, jobs))
    return out


for n in sys.argv[1:]:
    A = AREAS[n]; box = A['box']
    for kind, res in (('photo', A['photo']), ('ground', A['ground']), ('coast', A['ground']), ('trees', A['trees']), ('top', A['ground'] if n == 'kahouanne' else None)):
        if not res: continue
        t = time.time(); a = layer(kind, box, res); tr = from_origin(box[0], box[3], res, res)
        if kind == 'photo':
            from PIL import Image
            Image.fromarray(a.transpose(1, 2, 0)).save(f'data/{n}-photo.jpg', quality=95, subsampling=0)
        else:
            bad = a < -9000; q = np.where(bad, -32768, np.clip(np.round(a * (4 if kind != 'trees' else 10)), -32000, 32000)).astype('i2')      # quarter meters, trees in decimeters
            with rasterio.open(f'data/{n}-{kind}.tif', 'w', driver='GTiff', width=q.shape[2], height=q.shape[1], count=1, dtype='int16', crs='EPSG:32620', transform=tr, compress='deflate', predictor=2, zlevel=9, tiled=True, nodata=-32768) as o: o.write(q)
        g = a[a > -9000] if kind != 'photo' else a
        print(n, kind, a.shape, 'missing %.3f' % (0 if kind == 'photo' else (a < -9000).mean()), 'range', round(float(g.min()), 1) if g.size else None, round(float(g.max()), 1) if g.size else None, '%ds' % (time.time() - t), flush=True)
