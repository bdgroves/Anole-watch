"""Trees from the laser's tree heights, boats from the photo, buildings with measured heights. usage: extras.py <downloads> <out>"""
import sys, json, os, numpy as np, rasterio, cv2
from scipy import ndimage as ndi
from pyproj import Transformer
D, O = sys.argv[1] + '/', sys.argv[2] + '/'; OX, OY = 667000., 1788000.
M = json.load(open(O + 'data.json')); T = Transformer.from_crs(4326, 32620, always_xy=True)
def rd(f, k):
    r = rasterio.open(D + f); a = r.read(1).astype('f4'); return np.where(a == -32768, np.nan, a / k), r.transform
def col(n, X, Y, r):                                  # mean picture color around points
    im = cv2.GaussianBlur(cv2.imread(O + n + '-c.webp'), (0, 0), r)[:, :, ::-1]; a = M['areas'][n]; h, w = im.shape[:2]
    return im[np.clip(((Y - a['z0']) / a['d'] * h).astype(int), 0, h - 1), np.clip(((X - a['x0']) / a['w'] * w).astype(int), 0, w - 1)]
def roof(n, B):                                      # roof color from the photo itself, median over the middle of the roof
    im = cv2.imread(D + n + '-photo.jpg')[:, :, ::-1]; S = {'deshaies': (626800, 1808200, 1.), 'saintes': (641000, 1757200, 2.), 'desirade': (702300, 1810000, 2.5), 'petiteterre': (699400, 1790400, .8)}[n]; o = []
    for q in B:
        cx, cy = (q[0] * 1000 + OX - S[0]) / S[2], (S[1] - (OY - q[1] * 1000)) / S[2]; r = max(1, int(min(q[2], q[3]) * .28 / S[2])); w = im[max(0, int(cy) - r):int(cy) + r + 1, max(0, int(cx) - r):int(cx) + r + 1].reshape(-1, 3)
        c = np.median(w, 0) if len(w) else np.array([150, 140, 130]); m = c.mean(); c = m + (c - m) * 1.35; o.append(np.clip(c * 1.02 + 6, 25, 215))
    return np.array(o)
for n, lo, cap in (('kahouanne', 2.2, 60000), ('petiteterre', 1.3, 60000), ('deshaies', 3.0, 120000)):
    t, tr = rd(n + '-trees.tif', 10); g, gt = rd(n + '-ground.tif', 4); c, _ = rd(n + '-coast.tif', 4); a = M['areas'][n]
    t = np.where((t < 0) | (t > 55), 0, np.nan_to_num(t)).astype('f4'); s = cv2.GaussianBlur(t, (0, 0), .8 if n != 'petiteterre' else .7)
    mx = np.zeros(s.shape, bool)
    for h0, h1, k in (((lo, 5, 3), (5, 10, 3), (10, 17, 5), (17, 60, 7)) if n == 'kahouanne' else ((lo, 5, 3), (5, 10, 5), (10, 17, 7), (17, 60, 9))): mx |= (s >= h0) & (s < h1) & (s == ndi.maximum_filter(s, footprint=cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))))
    j, i = np.nonzero(mx); E = tr.c + (i + .5) * tr.a; N = tr.f - (j + .5) * tr.a; H = np.maximum(s[j, i] * 1.04, lo); gi = np.clip(((E - gt.c) / gt.a).astype(int), 0, g.shape[1] - 1); gj = np.clip(((gt.f - N) / gt.a).astype(int), 0, g.shape[0] - 1); G = g[gj, gi]
    X, Z = (E - OX) / 1000, -(N - OY) / 1000; ok = np.isfinite(G) & (G > .4) & (X > a['x0']) & (Z > a['z0']) & (X < a['x0'] + a['w']) & (Z < a['z0'] + a['d'])
    sx = cv2.imread(O + n + '-x.webp')[:, :, 1]; ok &= sx[np.clip(((Z - a['z0']) / a['d'] * sx.shape[0]).astype(int), 0, sx.shape[0] - 1), np.clip(((X - a['x0']) / a['w'] * sx.shape[1]).astype(int), 0, sx.shape[1] - 1)] > 129
    # leave out roofs: the picture has to be green or gray-green there
    X, Z, H, G = X[ok], Z[ok], H[ok], G[ok]; C = col(n, X, Z, 2.2).astype('f4'); veg = (C[:, 1] >= C[:, 0] * .93) & (C[:, 1] > C[:, 2] * 1.02) & (C.max(1) < 215)
    if n == 'deshaies': X, Z, H, G, C = [q[veg] for q in (X, Z, H, G, C)]
    if n == 'deshaies':
        P = [((T.transform(*p)[0] - OX) / 1000, -(T.transform(*p)[1] - OY) / 1000) for p in ((-61.7946, 16.3062), (-61.7950, 16.3110), (-61.7935, 16.3165), (-61.7925, 16.3230), (-61.7890, 16.3280), (-61.7855, 16.3340), (-61.7805, 16.3400), (-61.7760, 16.3440))]
        d = np.min([np.hypot(X - x, Z - z) for x, z in P], 0); k = np.argsort(d)[:cap]; print('trees reach', d[k].max(), 'km'); X, Z, H, G, C = [q[k] for q in (X, Z, H, G, C)]
    p = np.random.RandomState(1).permutation(len(X))[:cap]; X, Z, H, G, C = [q[p] for q in (X, Z, H, G, C)]
    R = np.clip(1.1 + .235 * H, 1.4, 7.5) if n != 'petiteterre' else np.clip(.6 + .32 * H, .8, 4); top = np.clip((G + H) / .05, 0, 65535)
    with open(O + n + '-t.bin', 'wb') as f:
        f.write(np.array([len(X)], '<u4').tobytes()); f.write(np.c_[(X - a['x0']) / a['w'] * 65535, (Z - a['z0']) / a['d'] * 65535, top].round().astype('<u2').tobytes()); f.write(np.c_[np.clip(H / .2, 0, 255), np.clip(R / .05, 0, 255), C].round().astype('u1').tobytes())
    print(n, 'trees', len(X), 'tallest %.1f' % H.max(), 'median %.1f' % np.median(H), os.path.getsize(O + n + '-t.bin') // 1024, 'KB')
# boats: small bright things floating off the towns
M['boats'] = {}
for n, bx in (('deshaies', (-61.805, 16.3015, -61.7945, 16.3115)), ('saintes', (-61.600, 15.862, -61.578, 15.876))):
    im = cv2.imread(D + n + '-photo.jpg').astype('f4'); r = rasterio.open(D + n + '-trees.tif'); k = 1.0 if n == 'deshaies' else 2.0; x0, y0 = r.transform.c, r.transform.f
    a = M['areas'][n]; ax = cv2.imread(O + n + '-x.webp'); sd = cv2.resize(ax[:, :, 1].astype('f4'), (im.shape[1], im.shape[0]), interpolation=cv2.INTER_LINEAR); sd = (sd - 128) * 2
    v = im.min(2); bg = cv2.medianBlur(v.astype('u1'), 31).astype('f4'); m = (v - bg > 38) & (sd < -22); lb, q = ndi.label(m, np.ones((3, 3))); L = []
    for o, s in enumerate(ndi.find_objects(lb), 1):
        yy, xx = np.nonzero(lb[s] == o); ln = np.hypot(np.ptp(yy) + 1, np.ptp(xx) + 1) * k
        if len(yy) < 3 or not 5 < ln < 34: continue
        cy, cx = yy.mean() + s[0].start + .5, xx.mean() + s[1].start + .5; E, N = x0 + cx * k, y0 - cy * k; u = np.linalg.svd(np.c_[xx - xx.mean(), yy - yy.mean()], full_matrices=False)[2][0] if len(yy) > 2 else (1, 0)
        w, so, e, no = [*T.transform(bx[0], bx[1]), *T.transform(bx[2], bx[3])]
        if w < E < e and so < N < no: L += [round((E - OX) / 1000, 4), round(-(N - OY) / 1000, 4), round(float(-np.arctan2(u[1], u[0])), 2), round(float(np.clip(ln, 8, 22)), 1)]
    M['boats'][n] = L; print(n, 'boats', len(L) // 4)
M['buildings'] = {}
for n in ('deshaies', 'saintes', 'desirade', 'petiteterre'):
    f = D + f'bati-{n}.json'
    if not os.path.exists(f): continue
    a = M['areas'][n]; B = []
    for b in json.load(open(f)):
        g = b['g']; polys = g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]
        for po in polys:
            p = np.array([T.transform(q[0], q[1]) for q in po[0]]); hull = cv2.minAreaRect(((p - p[0]) * 20).astype('f4')); (cx, cy), (w, d), an = hull; cx, cy = p[0] + np.array([cx, cy]) / 20; w /= 20; d /= 20
            if w * d < 14: continue
            x, z = (cx - OX) / 1000, -(cy - OY) / 1000
            if not (a['x0'] < x < a['x0'] + a['w'] and a['z0'] < z < a['z0'] + a['d']): continue
            B.append((x, z, w, d, np.radians(an), b['h'] or 3.5))
    if not B: continue
    B = np.array(B); C = roof(n, B); M['buildings'][n] = [v for q, c in zip(B, C) for v in (round(q[0], 4), round(q[1], 4), round(q[2], 1), round(q[3], 1), round(q[4], 3), round(q[5], 1), int(c[0]), int(c[1]), int(c[2]))]; print(n, 'buildings', len(B), 'median height', np.median(B[:, 5]))
json.dump(M, open(O + 'data.json', 'w'), separators=(',', ':'))
