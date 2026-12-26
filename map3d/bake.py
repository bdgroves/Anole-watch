"""Turn the downloads into the 3D map's files. usage: bake.py <downloads> <out> [area ...]
World: km, x east, z south, origin UTM 20N 667000 E 1788000 N."""
import sys, os, json, numpy as np, rasterio, cv2
from scipy import ndimage as ndi
from rasterio.transform import from_origin
from rasterio.warp import reproject, Resampling
D, O = sys.argv[1].rstrip('/') + '/', sys.argv[2].rstrip('/') + '/'
OX, OY, AZ = 667000.0, 1788000.0, 258.0
SRC = {'deshaies': (626800, 1801400, 631800, 1808200), 'kahouanne': (629000, 1808400, 632600, 1812200), 'petiteterre': (699400, 1787200, 703500, 1790400), 'saintes': (641000, 1750000, 655200, 1757200), 'mariegalante': (677800, 1753800, 694800, 1771800),
       'desirade': (702300, 1801000, 715800, 1810000), 'soufriere': (638800, 1770400, 646600, 1778200), 'basseterre': (625800, 1761800, 656800, 1812400), 'all': (614000, 1744000, 720000, 1832000)}
# box, mesh step, picture meters per pixel, webp quality
OUT = {'all': (SRC['all'], 80, 24, 80), 'basseterre': (SRC['basseterre'], 30, 10, 80), 'deshaies': (SRC['deshaies'], 5, 1.36, 80), 'kahouanne': ((629700, 1809300, 632200, 1811900), 3, .7, 82), 'petiteterre': (SRC['petiteterre'], 4, 1.0, 80),
       'saintes': (SRC['saintes'], 8, 2.5, 80), 'mariegalante': (SRC['mariegalante'], 16, 4.25, 80), 'desirade': (SRC['desirade'], 9, 3.0, 80), 'soufriere': (SRC['soufriere'], 6, 2.0, 80)}
ss = lambda a, lo, hi: (lambda t: t * t * (3 - 2 * t))(np.clip((a - lo) / (hi - lo), 0, 1))
gb = lambda a, s: cv2.GaussianBlur(a, (0, 0), s) if s < 40 else cv2.resize(cv2.GaussianBlur(cv2.resize(a, None, fx=1 / 8, fy=1 / 8, interpolation=cv2.INTER_AREA), (0, 0), s / 8), (a.shape[1], a.shape[0]), interpolation=cv2.INTER_CUBIC)


def warp(src, tr, box, res, alg=Resampling.bilinear, nod=None, crs='EPSG:32620'):
    w, h = round((box[2] - box[0]) / res), round((box[3] - box[1]) / res); o = np.full((h, w), np.nan, 'f4')
    reproject(src.astype('f4'), o, src_transform=tr, src_crs=crs, dst_transform=from_origin(box[0], box[3], res, res), dst_crs='EPSG:32620', resampling=alg, src_nodata=nod, dst_nodata=np.nan); return o


def rd(f, k):
    r = rasterio.open(D + f); a = r.read(1).astype('f4'); return np.where(a == -32768, np.nan, a / k), r.transform


B = np.load(D + '../bathy.npy'); BT = from_origin(-62.3005, 14.0995 + 2801 * .001, .001, .001)                        # navy seafloor, land is empty
bi = ndi.distance_transform_edt(B == -9999, return_distances=False, return_indices=True); BF = np.where(B == -9999, np.nan, B); BN = B[bi[0], bi[1]]


def ground(n, box, res):
    """Meters above the sea, seafloor included, and a land mask."""
    g, t = rd(n + '-ground.tif', 4); c, _ = rd(n + '-coast.tif', 4)
    c = np.where(c < -60, np.nan, c); g = np.where(g < -3, np.nan, g)
    if n == 'kahouanne':                                                             # the English Head is missing from the new laser scan: use the older surface there
        top, _ = rd(n + '-top.tif', 4); x = np.isnan(g) & (c > .3); g = np.where(x, c, g)
    pr = t.a
    if n not in ('kahouanne', 'petiteterre', 'saintes', 'mariegalante', 'desirade', 'soufriere', 'deshaies') and True: pass
    isl = np.where(np.isnan(c), np.where(np.isnan(g), -1, g - .6), np.where(np.isnan(g), c, np.where(c < -.6, -1, np.maximum(c, g - .4))))      # above water?
    v = np.where(np.isnan(c) | ((c > -.3) & ~np.isnan(g)), np.where(np.isnan(g) | ((g < .5) & (np.nan_to_num(c, nan=1) < 0)), np.nan, g), c)
    al = Resampling.average if res > pr * 1.2 else Resampling.bilinear
    V = warp(v, t, box, res, al, np.nan); I = warp(isl, t, box, res, al, np.nan); land = np.nan_to_num(I, nan=-1) > .15
    b = warp(BN, BT, box, res, Resampling.cubic_spline, None, 'EPSG:4326'); b = np.minimum(b, -.4)
    cc = warp(np.where(c < -.3, c, np.nan), t, box, res, al, np.nan); ok = ~np.isnan(cc)
    # shallow laser seafloor where it exists, navy seafloor beyond, feathered
    if ok.any():
        d = ndi.distance_transform_edt(~(ok | land)) * res; w = ss(d, 0, 260); q = ndi.distance_transform_edt(~ok, return_distances=False, return_indices=True); sea = np.where(ok, np.nan_to_num(cc), cc[q[0], q[1]] * (1 - w) + b * w); sea = np.where(ok, sea, sea * 1.0)
    else: sea = b
    H = np.where(land, np.maximum(np.nan_to_num(V, nan=.8), .3), sea)
    lb, k = ndi.label(land); big = np.bincount(lb.ravel()) * res * res > (250 if res < 20 else 9000); big[0] = False; land = big[lb]
    hol, k = ndi.label(~land); hb = np.bincount(hol.ravel()) * res * res < 20000; hb[0] = False; land |= hb[hol]                              # ponds count as land
    H = np.where(land, np.maximum(H, .3), np.minimum(H, -.3)); sd = (ndi.distance_transform_edt(land) - ndi.distance_transform_edt(~land)) * res
    s = gb(np.clip(sd, -60 - res * 4, 60 + res * 4).astype('f4'), .9) ; ramp = res * 1.6                                                        # an even shoreline: height follows distance from the waterline
    H = np.where(s > 0, np.maximum(H * ss(s, 0, ramp * 1.5), np.clip(s * .06, 0, 1.6)), np.minimum(H * ss(-s, 0, ramp * 2), np.clip(s * .05, -1.5, 0)))
    return H.astype('f4'), land, s


def horizon(h, px):
    a = np.radians(AZ); ux, uy = np.sin(a), -np.cos(a); out = np.zeros(h.shape, 'f4'); d = px * 1.5; top = max(float(h.max()), 30.)
    H, W = h.shape
    while d < top / np.tan(np.radians(4.5)):
        M = np.float32([[1, 0, -ux * d / px], [0, 1, -uy * d / px]]); sh = cv2.warpAffine(h, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); np.maximum(out, (sh - h) / d, out=out); d = d * 1.09 + px * .5
    return np.degrees(np.arctan(out))


def photo(n, box, res):
    im = cv2.imread(D + n + '-photo.jpg')[:, :, ::-1]; s = SRC[n]; k = (s[2] - s[0]) / im.shape[1]
    im = im[round((s[3] - box[3]) / k):round((s[3] - box[1]) / k), round((box[0] - s[0]) / k):round((box[2] - s[0]) / k)]
    W, H = round((box[2] - box[0]) / res), round((box[3] - box[1]) / res)
    empty = ((im.min(2) > 251) | (im.max(2) < 3)).astype('u1'); empty = cv2.morphologyEx(empty, cv2.MORPH_OPEN, np.ones((9, 9), 'u1')); empty = cv2.dilate(empty, np.ones((5, 5), 'u1'))
    return cv2.resize(im, (W, H), interpolation=cv2.INTER_AREA), cv2.resize(empty, (W, H), interpolation=cv2.INTER_LINEAR) > 0


S2 = [rasterio.open(D + f's2-{k}.tif') for k in ('red', 'green', 'blue', 'nir')] if os.path.exists(D + 's2-red.tif') else None


def sat(box, res):
    W, H = round((box[2] - box[0]) / res), round((box[3] - box[1]) / res); w = rasterio.windows.from_bounds(*box, S2[0].transform)
    return np.stack([cv2.resize(r.read(1, window=w, boundless=True, fill_value=0).astype('f4'), (W, H), interpolation=cv2.INTER_CUBIC if res < 10 else cv2.INTER_AREA) for r in S2])


def seacolor(a):
    r = a[:3] / 10000.; W = np.clip((r - np.array([.006, .010, .016])[:, None, None]) / np.array([.21, .20, .22])[:, None, None], 0, 1.2) ** .72; br = np.clip(W[1] * 1.6, 0, 1)
    deep = np.array([.022, .125, .235])[:, None, None]; W = deep * (1 - br) + W * np.array([.90, 1.06, 1.05])[:, None, None] * (.35 + .65 * br) + deep * .25 * br; return np.clip(W, 0, 1).transpose(1, 2, 0).astype('f4')


def landcolor(a):
    r = a[:3] / 10000.; L = np.clip((r - np.array([.006, .012, .010])[:, None, None]) / .27, 0, 1.4) ** .60; g = L.mean(0); L = g + (L - g) * 1.04; L *= np.array([1.03, .985, .92])[:, None, None]; L[2] = np.minimum(L[2], np.maximum(L[0], L[1]) * .96); return np.clip(L, 0, 1).transpose(1, 2, 0).astype('f4')


def grade(p):
    """The aerial photo, lifted out of its own shade so the map's sun can do the lighting."""
    v = (p / 255.).astype('f4') ** 2.2; v = np.maximum(v - .004, 0); L = (v / .36) ** (1 / 1.85); g = L.mean(2, keepdims=True); L = g + (L - g) * 1.25; L = L * np.array([1.02, 1.0, .95], 'f4'); return np.clip(L * (.80 + .20 * np.clip(g, 0, 1)), 0, 1.1)


meta = json.load(open(O + 'data.json')) if os.path.exists(O + 'data.json') else dict(origin=[OX, OY], az=AZ, areas={})
for n in sys.argv[3:] or OUT:
    box, step, res, q = OUT[n]; W, H = round((box[2] - box[0]) / res), round((box[3] - box[1]) / res)
    h, land, sd = ground(n, box, step); nz, nx = h.shape
    if n not in ('all', 'basseterre', 'mariegalante'):                                  # let the forest stand up from the ground, as the laser saw it
        t, tt = rd(n + '-trees.tif', 10); t = np.where((t < 0) | (t > 60), 0, np.nan_to_num(t)); C = np.nan_to_num(warp(t, tt, box, step, Resampling.average, None)); can = np.where(land, C * (.6 if n in ('kahouanne', 'petiteterre', 'deshaies') else .85) * ss(sd, 2, 14), 0).astype('f4')
    else: can = 0
    gnd = h; h = h + can
    # heights, 5 cm to a unit (all: 25 cm): red*256+green, offset
    lo, un = (-1600, .05) if n != 'all' else (-6000, .25); v = np.clip(np.round((h - lo) / un), 0, 65535).astype('u4'); lz = lambda f, a: cv2.imwrite(O + f, a, [cv2.IMWRITE_WEBP_QUALITY, 101])
    lz(n + '-h.webp', np.dstack([v * 0, v & 255, v >> 8]).astype('u1'))
    # tree heights, shade angle and shore distance on one picture
    ax = step if n != 'all' else 60; aw, ah = round((box[2] - box[0]) / ax), round((box[3] - box[1]) / ax); up = lambda a: cv2.resize(a.astype('f4'), (aw, ah), interpolation=cv2.INTER_LINEAR if aw >= nx else cv2.INTER_AREA)
    if n != 'all':
        t, tt = rd(n + '-trees.tif', 10); t = np.where((t < 0) | (t > 60), 0, np.nan_to_num(t)); T = warp(t, tt, box, ax, Resampling.average, None); T = np.nan_to_num(T)
    else:
        t, tt = rd('basseterre-trees.tif', 10); T = np.zeros((ah, aw), 'f4')
        for m in ('basseterre', 'mariegalante', 'desirade', 'saintes', 'petiteterre'): t, tt = rd(m + '-trees.tif', 10); t = np.where((t < 0) | (t > 60), 0, np.nan_to_num(t)); T = np.maximum(T, np.nan_to_num(warp(t, tt, box, ax, Resampling.average, None)))
    hh = np.maximum(up(h), 0); hz = horizon(hh, ax); hz = np.minimum(hz, 63); SD = up(np.clip(sd, -260, 260))
    qz = lambda a, k: np.clip(np.round(a / k) * k, 0, 255); aux = np.dstack([qz(T * 6, 6), qz(128 + SD * .5, 1), qz(hz * 4, 4)]).astype('u1'); lz(n + '-x.webp', aux)          # opencv writes BGR: R shade, G shore, B trees
    # picture
    p, empty = photo(n, box, res); L = grade(p); mk0 = cv2.resize(sd, (W, H), interpolation=cv2.INTER_CUBIC) > 0; L[:, :, 2] = np.where(mk0, np.minimum(L[:, :, 2], np.maximum(L[:, :, 0], L[:, :, 1]) * .92), L[:, :, 2]); mk = cv2.resize(sd, (W, H), interpolation=cv2.INTER_CUBIC); nzz = np.random.RandomState(4).randn(H // 2 + 1, W // 2 + 1).astype('f4'); nzz = cv2.resize(gb(nzz, 1.4), (W, H)); mk = mk + nzz / nzz.std() * res * .5
    if S2:
        a = sat(box, res); sea = seacolor(a); dw = ss(cv2.resize(-gnd, (W, H), interpolation=cv2.INTER_LINEAR), 20, 62)[..., None]; sea = (sea * (1 - dw) + np.array([.022, .125, .235], 'f4') * dw).astype('f4')          # deep water gets one even blue, so satellite passes don't show their edges
        ref = landcolor(a); ok = (a[0] > 0).astype('f4')
        sg = max(180 / res, 3); lm = ((mk > 10) & ~empty).astype('f4') * ok; w = gb(lm, sg) + 1e-3; R = np.dstack([gb(ref[:, :, k] * lm, sg) / w for k in range(3)]); G = np.dstack([gb(np.minimum(L[:, :, k], .95) * lm, sg) / w for k in range(3)])
        ratio = np.clip(R / np.maximum(G, .02), .55, 1.9); rm = ratio.mean(2, keepdims=True); ratio = rm + (ratio - rm) * .8; L = L * (1 + (ratio - 1) * .85)
        far = ss(-mk, 25, 110) if res < 6 else ss(-mk, 5, 30); W_ = L * .92; far = np.maximum(far, empty)[..., None]
        # near the shore keep the photo's surf and shallows, matched to the satellite sea
        sm = ((mk < -5) & ~empty).astype('f4'); s3 = max(90 / res, 2); w = gb(sm, s3) + 1e-3; r2 = np.dstack([gb(sea[:, :, k] * sm, s3) / w for k in range(3)]) / np.maximum(np.dstack([gb(np.minimum(W_[:, :, k], 1) * sm, s3) / w for k in range(3)]), .03); W_ = W_ * np.clip(r2, .4, 1.8)
        water = W_ * (1 - far) + sea * far
    else: water = L * .9; water[empty] = (.03, .13, .24)
    m = ss(mk, -res * .8, res * .8)[..., None]; c = np.clip(L * m + water * (1 - m), 0, 1); im = (c[:, :, ::-1] * 255).astype('u1'); im = cv2.addWeighted(im, 1.45, cv2.GaussianBlur(im, (0, 0), 1.3), -.45, 0)
    cv2.imwrite(O + n + '-c.webp', im, [cv2.IMWRITE_WEBP_QUALITY, q]); cv2.imwrite(O + n + '-cs.webp', cv2.resize(im, (W // 2, H // 2), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_WEBP_QUALITY, q - 2])
    meta['areas'][n] = dict(x0=round((box[0] - OX) / 1000, 4), z0=round(-(box[3] - OY) / 1000, 4), w=round((box[2] - box[0]) / 1000, 4), d=round((box[3] - box[1]) / 1000, 4), nx=nx, nz=nz, step=step / 1000, lo=lo, un=un, max=round(float(h.max()), 1))
    json.dump(meta, open(O + 'data.json', 'w'), separators=(',', ':'))
    print(n, 'mesh', nx, nz, 'land km2 %.2f' % (land.sum() * step * step / 1e6), 'max', round(float(h.max())), 'min', round(float(h.min())), {f: os.path.getsize(O + n + f) // 1024 for f in ('-c.webp', '-cs.webp', '-h.webp', '-x.webp')}, flush=True)
