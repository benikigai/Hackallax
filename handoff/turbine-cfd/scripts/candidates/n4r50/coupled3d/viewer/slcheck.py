import sys, os, numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from foamio import *
case, npz = os.path.abspath(sys.argv[1]), sys.argv[2]; mesh = case + '/constant/polyMesh'
pts = read_points(mesh); flat, off = read_faces(mesh); bnd = [b for b in read_boundary(mesh) if b['name'].startswith('blade_')]
d = np.load(npz); P = d['pos'] * 1e-3; sector = 2 * np.pi / 24; bad = 0; tot = 0; mind = []
for b in bnd:
    fi = np.arange(b['start'], b['start'] + b['n']); fc, fn = face_geom(pts, flat, off, fi); fn /= np.linalg.norm(fn, axis=1)[:, None]
    # replicate +-1 sector
    cs, ns = [fc], [fn]
    for a in (sector, -sector, 2*sector, -2*sector):
        R = lambda q: np.c_[q[:, 0], q[:, 1] * np.cos(a) - q[:, 2] * np.sin(a), q[:, 1] * np.sin(a) + q[:, 2] * np.cos(a)]
        cs.append(R(fc)); ns.append(R(fn))
    cs = np.vstack(cs); ns = np.vstack(ns); tr = cKDTree(cs)
    m = (P[:, 0] > fc[:, 0].min() - 1e-3) & (P[:, 0] < fc[:, 0].max() + 1e-3)
    # lines live anywhere in the annulus: test against copies of the blade rotated by multiples of sector
    for k in range(24):
        a = k * sector; Q = np.c_[P[m, 0], P[m, 1] * np.cos(-a) - P[m, 2] * np.sin(-a), P[m, 1] * np.sin(-a) + P[m, 2] * np.cos(-a)]
        dd, ii = tr.query(Q); close = dd < 1.5e-3; s = np.sum((Q[close] - cs[ii[close]]) * ns[ii[close]], 1)
        bad += (s > 1e-6).sum(); tot += close.sum()
print('points within 1.5 mm of a blade face:', tot, ' on the solid side (outward normal > 0):', bad)
