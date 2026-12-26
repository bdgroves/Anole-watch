"""Shom's 100 m seafloor grid, cut to the archipelago. usage: seafloor.py <MNT_ANTS100m_HOMONIM_WGS84_NM_ZNEG.asc> <bathy.npy>"""
import sys, numpy as np
f = open(sys.argv[1]); h = {k.lower(): float(v) for k, v in (f.readline().split() for _ in range(6))}; print(h)
a = np.loadtxt(f, dtype='f4').reshape(int(h['nrows']), int(h['ncols'])); np.save(sys.argv[2], a); print(a.shape, a.min(), a.max())
