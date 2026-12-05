#!/usr/bin/env python3
"""usage: export.py CASE OUTDIR  -> OUTDIR/turbine.bin (+ index.html copy). Read-only on CASE.
Wall patches (blade/hub/casing) + mid-span surface, per-vertex p[psia], Mach (abs in nozzles, rel in rotors), T[K]."""
import sys, os, re, json, shutil, struct, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from foamio import *
NPASS = 24


def ear_clip(P):
    """P (n,2) simple polygon -> list of index triples"""
    n = len(P); idx = list(range(n)); area = 0.5 * np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1])
    if area < 0: idx.reverse()
    cross = lambda a, b, c: (P[b, 0] - P[a, 0]) * (P[c, 1] - P[a, 1]) - (P[b, 1] - P[a, 1]) * (P[c, 0] - P[a, 0])
    def inside(p, a, b, c):
        return cross(a, b, p) >= 0 and cross(b, c, p) >= 0 and cross(c, a, p) >= 0
    out = []; guard = 0
    while len(idx) > 3 and guard < 20000:
        guard += 1; m = len(idx); cut = False
        for i in range(m):
            a, b, c = idx[i - 1], idx[i], idx[(i + 1) % m]
            if cross(a, b, c) <= 1e-18: continue
            if any(inside(q, a, b, c) for q in idx if q not in (a, b, c)): continue
            out.append((a, b, c)); idx.pop(i); cut = True; break
        if not cut: break
    if len(idx) == 3: out.append(tuple(idx))
    return out

def blade_caps(pts, fl_vi):
    """fl_vi: list of (nf,k) vertex-id arrays of the blade patch faces -> (nt,3) cap triangles over the open root/tip loops"""
    from collections import defaultdict
    cnt = defaultdict(int)
    for vi in fl_vi:
        for a, b in zip(vi.T, np.roll(vi, -1, 1).T):
            for u, v in zip(a, b): cnt[(min(u, v), max(u, v))] += 1
    adj = defaultdict(list)
    for (u, v), c in cnt.items():
        if c == 1: adj[u].append(v); adj[v].append(u)
    seen = set(); loops = []
    for s in adj:
        if s in seen: continue
        loop = [s]; seen.add(s); prev = None; cur = s
        while True:
            nx = [w for w in adj[cur] if w != prev and w not in seen]
            if not nx: break
            prev, cur = cur, nx[0]; loop.append(cur); seen.add(cur)
        if len(loop) > 8: loops.append(np.array(loop))
    if len(loops) != 2: print('  blade caps: unexpected loop count', len(loops)); 
    rm = [np.hypot(pts[l, 1], pts[l, 2]).mean() for l in loops]; tris = []
    for l, r in zip(loops, rm):
        q = pts[l]; th = np.unwrap(np.arctan2(q[:, 2], q[:, 1])); P2 = np.c_[q[:, 0], th * r]
        for a, b, c in ear_clip(P2):
            tri = np.array([l[a], l[b], l[c]]); A, B, Cc = pts[tri]; nn = np.cross(B - A, Cc - A); cen = (A + B + Cc) / 3
            want = 1 if r == max(rm) else -1
            if np.sum(nn[1:] * cen[1:]) * want < 0: tri = tri[[0, 2, 1]]
            tris.append(tri)
    return np.array(tris).reshape(-1, 3)

def main(case, outdir, slfile=None):
    case = os.path.abspath(case); os.makedirs(outdir, exist_ok=True)
    mesh = case + '/constant/polyMesh'; L = json.load(open(case + '/layout.json')); rows = sorted(L['rows'], key=lambda r: r['x_in'])
    t = latest(case); print('time', t)
    p = readfield(f'{case}/{t}/p'); T = readfield(f'{case}/{t}/T'); U = readfield(f'{case}/{t}/U')
    pts = read_points(mesh); flat, off = read_faces(mesh); own = read_labels(mesh + '/owner'); nei = read_labels(mesh + '/neighbour')
    bnd = read_boundary(mesh); nc = len(p); nint = len(nei)
    if os.path.exists(f'{case}/{t}/C'): C = readfield(f'{case}/{t}/C')
    else:
        fc, _ = face_geom(pts, flat, off, np.arange(len(own))); C = np.zeros((nc, 3)); cnt = np.zeros(nc)
        for ix, a in ((own, 0), (nei, 0)):
            np.add.at(C, ix, fc[:len(ix)] if ix is own else fc[:nint]); np.add.at(cnt, ix, 1)
        C /= cnt[:, None]
    x = C[:, 0] * 1e3
    rowid = np.clip(np.searchsorted([r['x_in'] for r in rows], x, 'right') - 1, 0, len(rows) - 1)
    isR = np.array([r['kind'] == 'r' for r in rows])[rowid]
    Urot = OMEGA * np.c_[np.zeros(nc), -C[:, 2], C[:, 1]]; W = np.where(isR[:, None], U - Urot, U)
    a = np.sqrt(GAM * RGAS * T); M = np.linalg.norm(W, axis=1) / a
    cellF = {'p': p / PSI, 'M': M, 'T': T}
    rowidx = {r['name']: i for i, r in enumerate(rows)}
    pieces = []   # (name,type,row,rotates, tris(int, global pt ids), {field: per-point array})

    def build(name, typ, rowi, tris, pid_vals):
        """tris: (nt,3) point ids; pid_vals: dict field -> (ptids, values) accumulated per point"""
        used, inv = np.unique(tris.ravel(), return_inverse=True); T3 = inv.reshape(-1, 3)
        f = {}
        for k, (ids, v) in pid_vals.items():
            s = np.bincount(np.searchsorted(used, ids), v, len(used)); c = np.bincount(np.searchsorted(used, ids), minlength=len(used))
            f[k] = s / np.maximum(c, 1)
        rot = rows[rowi]['kind'] == 'r' and typ != 'casing'
        pieces.append(dict(name=name, type=typ, row=rows[rowi]['name'], rotates=bool(rot), P=pts[used] * 1e3, tri=T3, f=f))

    def tris_of(fids):
        out = []
        for k in np.unique(off[fids + 1] - off[fids]):
            m = (off[fids + 1] - off[fids]) == k; vi = flat[off[fids[m]][:, None] + np.arange(k)]
            for j in range(1, k - 1): out.append(vi[:, [0, j, j + 1]])
        return np.vstack(out)

    prof = {}
    for b in bnd:
        m = re.match(r'(blade|hub|cas|shroud|casing)_(\w+)$', b['name'])
        if b['type'] != 'wall' or not m or b['n'] == 0 or m.group(2) not in rowidx: continue
        typ = {'blade': 'blade', 'hub': 'hub'}.get(m.group(1), 'casing'); ri = rowidx[m.group(2)]
        fids = np.arange(b['start'], b['start'] + b['n']); tr = tris_of(fids)
        if typ == 'blade':
            sz_ = off[fids + 1] - off[fids]; cap = blade_caps(pts, [flat[off[fids[sz_ == k]][:, None] + np.arange(k)] for k in np.unique(sz_)])
            print(' ', b['name'], 'cap tris', len(cap)); tr = np.vstack([tr, cap])
        # per-face owner values, expanded per triangle-vertex: do via faces then points
        cells = own[fids]; ptids = []; vals = {k: [] for k in cellF}
        sz = off[fids + 1] - off[fids]
        for k in np.unique(sz):
            mm = sz == k; vi = flat[off[fids[mm]][:, None] + np.arange(k)]; ptids.append(vi.ravel())
            for fk in cellF: vals[fk].append(np.repeat(cellF[fk][cells[mm]], k))
        ptids = np.concatenate(ptids); build(b['name'], typ, ri, tr, {k: (ptids, np.concatenate(v)) for k, v in vals.items()})
        if typ in ('hub', 'casing'):
            pp = np.unique(ptids)
            xr = np.c_[pts[pp, 0] * 1e3, np.hypot(pts[pp, 1], pts[pp, 2]) * 1e3]; o = np.argsort(xr[:, 0]); prof[(rows[ri]['name'], typ)] = xr[o]
    # ---- mid-span: internal radial faces nearest zeta=0.5
    fc, fn = face_geom(pts, flat, off, np.arange(nint)); fcm = fc * 1e3; r = np.hypot(fc[:, 1], fc[:, 2]) * 1e3
    rhat = np.c_[np.zeros(nint), fc[:, 1], fc[:, 2]] / np.maximum(r[:, None] / 1e3, 1e-12)
    radial = np.abs(np.sum(fn * rhat, 1)) > 0.7 * np.linalg.norm(fn, axis=1)
    for ri, rw in enumerate(rows):
        n = rw['name']; fx = fcm[:, 0]; sel = radial & (fx >= rw['x_in']) & (fx <= rw['x_out'])
        def rprof(typ):
            xr = prof[(n, typ)]; ux = np.unique(xr[:, 0].round(4)); return ux, np.array([xr[np.abs(xr[:, 0] - u) < 1e-4, 1].mean() for u in ux])
        hx, hr = rprof('hub'); cx, cr = rprof('casing')
        rh = np.interp(fx[sel], hx, hr); rc = np.interp(fx[sel], cx, cr); z = (rc - r[sel]) / (rc - rh)
        ids = np.where(sel)[0]; z0 = z[np.argmin(np.abs(z - 0.5))]; zstar = np.median(z[np.abs(z - z0) < 0.02])
        keep = ids[np.abs(z - zstar) < 0.01]; print(n, 'midspan zeta', round(zstar, 4), 'faces', len(keep))
        tr = tris_of(keep)
        # orient outward-radial
        sz = off[keep + 1] - off[keep]; ptids = []; vals = {k: [] for k in cellF}
        for k in np.unique(sz):
            mm = sz == k; vv = flat[off[keep[mm]][:, None] + np.arange(k)]; ptids.append(vv.ravel())
            for fk in cellF: vals[fk].append(np.repeat(0.5 * (cellF[fk][own[keep[mm]]] + cellF[fk][nei[keep[mm]]]), k))
        ptids = np.concatenate(ptids)
        a_, b_, c_ = pts[tr[:, 0]], pts[tr[:, 1]], pts[tr[:, 2]]; nn = np.cross(b_ - a_, c_ - a_); cen = (a_ + b_ + c_) / 3
        flip = np.sum(nn[:, 1:] * cen[:, 1:], 1) < 0; tr[flip] = tr[flip][:, [0, 2, 1]]
        build('mid_' + n, 'mid', ri, tr, {k: (ptids, np.concatenate(v_)) for k, v_ in vals.items()})
    # ---- quantise + write
    lo = np.min([q['P'].min(0) for q in pieces], 0); hi = np.max([q['P'].max(0) for q in pieces], 0); span = np.maximum(hi - lo, 1e-9)
    fields = {}
    units = {'p': ('Static pressure', 'psia'), 'M': ('Mach (abs. in nozzles, rel. in rotors)', ''), 'T': ('Static temperature', 'K')}
    for k in cellF:
        allv = np.concatenate([q['f'][k] for q in pieces]); fields[k] = dict(label=units[k][0], unit=units[k][1], min=float(allv.min()), max=float(allv.max()),
            lo=float(np.percentile(allv, 0.5)), hi=float(np.percentile(allv, 99.5)))
    blob = bytearray(); meta = []
    def put(arr):
        o = len(blob); blob.extend(arr.tobytes()); blob.extend(b'\0' * (-len(blob) % 4)); return o
    for q in pieces:
        nv = len(q['P']); e = dict(name=q['name'], type=q['type'], row=q['row'], rotates=q['rotates'], nv=nv, nt=len(q['tri']), f={})
        e['pos'] = put(np.round((q['P'] - lo) / span * 65535).astype('<u2'))
        e['ib'] = 2 if nv < 65536 else 4; e['idx'] = put(q['tri'].astype('<u2' if nv < 65536 else '<u4').ravel())
        for k in cellF:
            g = fields[k]; e['f'][k] = put(np.round((q['f'][k] - g['min']) / max(g['max'] - g['min'], 1e-12) * 65535).astype('<u2'))
        meta.append(e)
    lines = None
    if slfile is None:
        import streamlines; os.makedirs(os.path.dirname(os.path.abspath(__file__)) + '/work', exist_ok=True)
        slfile = streamlines.run(case, os.path.dirname(os.path.abspath(__file__)) + '/work/' + os.path.basename(case) + '_sl.npz')
    if slfile != 'none':
        sl = np.load(slfile); fS = dict(label='Speed (abs. in nozzles, rel. in rotors)', unit='m/s', min=float(sl['speed'].min()), max=float(sl['speed'].max()),
                                        lo=float(np.percentile(sl['speed'], 0.5)), hi=float(np.percentile(sl['speed'], 99.5)))
        fields['S'] = fS; lines = dict(n=len(sl['npts']), nt=int(len(sl['pos'])))
        lines['npts'] = put(sl['npts'].astype('<u4')); lines['pos'] = put(sl['pos'].astype('<f4').ravel()); lines['row'] = put(sl['row'].astype('u1')); lines['f'] = {}
        for k, key in (('p', 'p'), ('M', 'M'), ('T', 'T'), ('S', 'speed')):
            g = fields[k]; lines['f'][k] = put(np.round(np.clip((sl[key] - g['min']) / max(g['max'] - g['min'], 1e-12), 0, 1) * 65535).astype('<u2'))
        shift = {}
        for j, rw in enumerate(rows):
            kk = sl['kimg'][sl['row'] == j]; shift[rw['name']] = int(np.bincount((kk - kk.min()).astype(int)).argmax() + kk.min()) if len(kk) else 0
        lines['shift'] = shift; lines['reason'] = [int(v) for v in np.bincount(sl['reason'], minlength=5)]
    head = dict(lines=lines, case=os.path.basename(case), time=t, nrows=len(rows), nstages=len({r['stage'] for r in rows}), rpm=RPM, npass=NPASS, sector_deg=360 / NPASS,
                rows=[dict(name=r['name'], shift=(lines or {}).get('shift', {}).get(r['name'], 0), kind=r['kind'], x_in=r['x_in'], x_out=r['x_out']) for r in rows], lo=lo.tolist(), span=span.tolist(), fields=fields, pieces=meta)
    hj = json.dumps(head).encode(); hj += b' ' * (-len(hj) % 4)
    open(outdir + '/turbine.bin', 'wb').write(struct.pack('<I', len(hj)) + hj + bytes(blob))
    import base64; json.dump({'b64': base64.b64encode(open(outdir + '/turbine.bin', 'rb').read()).decode()}, open(outdir + '/turbine.json', 'w'))
    print('wrote', outdir + '/turbine.bin', os.path.getsize(outdir + '/turbine.bin') / 1e6, 'MB; verts', sum(q['nv'] for q in meta), 'tris', sum(q['nt'] for q in meta))
    src = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'site', 'index.html')
    if os.path.abspath(outdir) != os.path.dirname(src) and not os.path.exists(outdir + '/index.html'): shutil.copy(src, outdir + '/index.html')

if __name__ == '__main__': main(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
