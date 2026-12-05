#!/usr/bin/env python3
"""usage: streamlines.py CASE OUT.npz   Streamlines through all rows, absolute velocity in nozzles, relative (U - Omega x r) in rotors.
Cell-centre KD-tree + inverse-distance interpolation, sector replicas (+-1) handle the periodic sides, RK2, step = size/3. Read-only on CASE."""
import sys, os, json, numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from foamio import *

def run(case, outnpz, nrad=8, ntan=24, maxsteps=30000):
    case = os.path.abspath(case); mesh = case + '/constant/polyMesh'; t = latest(case)
    rows = sorted(json.load(open(case + '/layout.json'))['rows'], key=lambda r: r['x_in']); nr = len(rows)
    pts = read_points(mesh); flat, off = read_faces(mesh); own = read_labels(mesh + '/owner'); nei = read_labels(mesh + '/neighbour')
    S = cell_state(case, t, (pts, flat, off, own, nei)); C = S['C']; U = S['U']; nc = len(C)
    xin = np.array([r['x_in'] for r in rows]) * 1e-3; xend = rows[-1]['x_out'] * 1e-3
    rowid = np.clip(np.searchsorted(xin, C[:, 0], 'right') - 1, 0, nr - 1); isR = np.array([r['kind'] == 'r' for r in rows])
    W = np.where(isR[rowid][:, None], U - OMEGA * np.c_[np.zeros(nc), -C[:, 2], C[:, 1]], U)
    V = readfield(f'{case}/{t}/Vc') if os.path.exists(f'{case}/{t}/Vc') else None
    size = np.cbrt(V) if V is not None and not isinstance(V, tuple) else None
    sector = 2 * np.pi / 24; fields = np.c_[S['p'] / PSI, S['T'], S['Mach_row']]
    R = []
    for j in range(nr):
        m = np.where(rowid == j)[0]; c = C[m]; th = np.arctan2(c[:, 2], c[:, 1]); xb = np.linspace(c[:, 0].min(), c[:, 0].max(), 41); bi = np.clip(np.digitize(c[:, 0], xb) - 1, 0, 39)
        tb = np.unwrap([np.arctan2(np.sin(th[bi == b]).mean(), np.cos(th[bi == b]).mean()) if (bi == b).any() else np.nan for b in range(40)]); ok = ~np.isnan(tb)
        thc = (0.5 * (xb[1:] + xb[:-1])[ok], tb[ok])
        rep = np.vstack([c] + [np.c_[c[:, 0], c[:, 1] * np.cos(a) - c[:, 2] * np.sin(a), c[:, 1] * np.sin(a) + c[:, 2] * np.cos(a)] for a in (sector, -sector)])
        tr = cKDTree(rep); sz = size[m] if size is not None else cKDTree(c).query(c, 2)[0][:, 1]
        R.append(dict(m=m, n=len(m), tree=tr, thc=thc, size=sz, W=W[m], F=fields[m]))
    ang = np.array([0, sector, -sector])
    def look(P, want_f=False):
        """P (N,3) -> v (N,3), dist/size ratio, h (step), scalars"""
        N = len(P); cn = np.zeros((N, 3)); v = np.zeros((N, 3)); K = np.zeros(N); ratio = np.zeros(N); h = np.zeros(N); F = np.zeros((N, 4))
        rj = np.clip(np.searchsorted(xin, P[:, 0], 'right') - 1, 0, nr - 1)
        for j in np.unique(rj):
            i = np.where(rj == j)[0]; r = R[j]; th = np.arctan2(P[i, 2], P[i, 1]); tc = np.interp(P[i, 0], *r['thc']); k = np.round(((th - tc + np.pi) % (2 * np.pi) - np.pi) / sector)
            a = -k * sector; q = np.c_[P[i, 0], P[i, 1] * np.cos(a) - P[i, 2] * np.sin(a), P[i, 1] * np.sin(a) + P[i, 2] * np.cos(a)]
            d, ix = r['tree'].query(q, k=6); o = ix % r['n']; rp = ix // r['n']; s0 = r['size'][o[:, 0]]
            w = 1.0 / (d + 0.05 * s0[:, None]) ** 2; w /= w.sum(1, keepdims=True); aa = ang[rp]
            wv = r['W'][o]; vy = wv[..., 1] * np.cos(aa) - wv[..., 2] * np.sin(aa); vz = wv[..., 1] * np.sin(aa) + wv[..., 2] * np.cos(aa)
            vq = np.c_[(w * wv[..., 0]).sum(1), (w * vy).sum(1), (w * vz).sum(1)]
            b = k * sector; v[i] = np.c_[vq[:, 0], vq[:, 1] * np.cos(b) - vq[:, 2] * np.sin(b), vq[:, 1] * np.sin(b) + vq[:, 2] * np.cos(b)]
            cq = r['tree'].data[ix[:, 0]]; cn[i] = np.c_[cq[:, 0], cq[:, 1] * np.cos(b) - cq[:, 2] * np.sin(b), cq[:, 1] * np.sin(b) + cq[:, 2] * np.cos(b)]
            K[i] = k; ratio[i] = d[:, 0] / s0; h[i] = np.clip(s0 / 3, 3e-5, 3e-4)
            if want_f: F[i, :3] = (w[..., None] * r['F'][o]).sum(1); F[i, 3] = np.linalg.norm(v[i], axis=1)
        return v, ratio, h, F, cn, K
    # seeds on the inlet patch
    bnd = {b['name']: b for b in read_boundary(mesh)}; b = bnd['inlet']; fi = np.arange(b['start'], b['start'] + b['n'])
    ids = np.unique(flat[np.concatenate([np.arange(off[f], off[f + 1]) for f in fi])]); P0 = pts[ids]
    rr = np.hypot(P0[:, 1], P0[:, 2]); th = np.arctan2(P0[:, 2], P0[:, 1]); thm = np.arctan2(np.sin(th).mean(), np.cos(th).mean()); dth = (th - thm + np.pi) % (2 * np.pi) - np.pi
    zr = np.linspace(0.06, 0.94, nrad); tg = np.linspace(0.02, 0.98, ntan)
    rad = rr.min() + zr * (rr.max() - rr.min()); tan_ = thm + dth.min() + tg * (dth.max() - dth.min())
    Rg, Tg = np.meshgrid(rad, tan_, indexing='ij'); pos = np.c_[np.full(Rg.size, P0[:, 0].mean() + 3e-4), (Rg * np.cos(Tg)).ravel(), (Rg * np.sin(Tg)).ravel()]
    n = len(pos); print('seeds', n, 'sector deg', np.degrees(dth.max() - dth.min()))
    hist = [pos.copy()]; active = np.ones(n, bool); reason = np.zeros(n, int); last = np.full(n, 0)   # reason 0 running,1 outlet,2 wall/outside,3 stalled,4 limit
    for step in range(maxsteps):
        ia = np.where(active)[0]
        if not len(ia): break
        v1, ratio, h, _, _, _ = look(pos[ia]); sp = np.linalg.norm(v1, axis=1)
        bad = (ratio > 1.6) | (sp < 1.0); reason[ia[ratio > 1.6]] = 2; reason[ia[(sp < 1.0) & (ratio <= 1.6)]] = 3; active[ia[bad]] = False
        g = ~bad; ia, v1, h, sp = ia[g], v1[g], h[g], sp[g]
        if not len(ia): continue
        pm = pos[ia] + 0.5 * h[:, None] * v1 / sp[:, None]; v2, _, _, _, _, _ = look(pm); s2 = np.maximum(np.linalg.norm(v2, axis=1), 1e-9)
        pos[ia] += h[:, None] * v2 / s2[:, None]; last[ia] = step + 1
        _, rt2, _, _, cn2, _ = look(pos[ia]); o = rt2 > 1.0          # slid into a wall: pull back toward the nearest cell centre
        pos[ia[o]] += (cn2[o] - pos[ia[o]]) * (1 - 1 / rt2[o])[:, None]
        done = pos[ia, 0] >= xend - 2e-4; reason[ia[done]] = 1; active[ia[done]] = False
        hist.append(pos.copy())
    reason[active] = 4; H = np.array(hist)
    if os.environ.get('DBG'):
        lp = np.array([H[last[i], i] for i in range(n)]); vv, rt, hh, _, _, _ = look(lp); print('last ratio', rt[:8], 'speed', np.linalg.norm(vv, axis=1)[:8], 'h', hh[:8], 'x', lp[:8, 0] * 1e3)   # (steps+1, n, 3)
    # decimate by arclength and record scalars
    out = []; lines = []
    for i in range(n):
        P = H[:last[i] + 1, i]; seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        keep = np.unique(np.r_[np.searchsorted(seg, np.arange(0, seg[-1], 6e-4)), len(P) - 1]); lines.append(P[keep])
    allp = np.vstack(lines); _, _, _, F, _, KK = look(allp, True)
    npl = np.array([len(l) for l in lines]); row = np.clip(np.searchsorted(xin, allp[:, 0], 'right') - 1, 0, nr - 1)
    np.savez(outnpz, pos=allp * 1e3, npts=npl, row=row, p=F[:, 0], T=F[:, 1], M=F[:, 2], speed=F[:, 3], kimg=KK, reason=reason, seed=np.c_[np.hypot(pos[:, 1], pos[:, 2])])
    print('lines', n, 'points', len(allp), 'reasons (0 run,1 outlet,2 wall,3 stalled,4 limit):', np.bincount(reason, minlength=5), 'steps', len(hist))
    return outnpz
if __name__ == '__main__': run(sys.argv[1], sys.argv[2])
