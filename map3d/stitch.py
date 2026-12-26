"""Join the ten satellite pieces into one 10 m picture of the archipelago. usage: stitch.py <out dir> <pieces dir> [older pieces dir]"""
import sys, glob, os, numpy as np, rasterio, cv2
from rasterio.transform import from_origin
from scipy import ndimage as ndi
X0, Y1, W, H = 614000, 1832000, 10600, 8800; O = sys.argv[1]
A = np.zeros((4, H, W), 'u2')
for d in sys.argv[2:]:
    for f in sorted(glob.glob(d + '/**/*.npz', recursive=True)):
        z = np.load(f); a = z['a']; x, y = z['at']; h, w = a.shape[1:]; s = A[:, y:y + h, x:x + w]; m = (s[0] == 0) & (a[0] > 0) & (z['n'] >= (3 if d == sys.argv[2] else 2)); s[:, m] = a[:, m]
miss = A[0] == 0; print('still empty', round(float(miss.mean()), 4))
if miss.any():                                       # fill what no pass saw clearly from the nearest good spot, softly, worked out at an eighth of the size
    q = 8; m = miss[::q, ::q]; i = ndi.distance_transform_edt(m, return_distances=False, return_indices=True)
    for k in range(4):
        f = A[k][::q, ::q][i[0], i[1]].astype('f4'); b = cv2.resize(cv2.GaussianBlur(f, (0, 0), 6), (W, H), interpolation=cv2.INTER_LINEAR); np.copyto(A[k], b.astype('u2'), where=miss); del b
for k, n in enumerate(('red', 'green', 'blue', 'nir')):
    with rasterio.open(f'{O}/s2-{n}.tif', 'w', driver='GTiff', width=W, height=H, count=1, dtype='uint16', crs='EPSG:32620', transform=from_origin(X0, Y1, 10, 10), compress='deflate', tiled=True) as r: r.write(A[k], 1)
r = A[:3, ::5, ::5] / 10000; L = np.clip(r / .2, 0, 1) ** .6; cv2.imwrite(O + '/s2-look.jpg', (L.transpose(1, 2, 0)[:, :, ::-1] * 255).astype('u1'))
