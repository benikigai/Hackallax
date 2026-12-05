"""Minimal OpenFOAM ascii reader (copied/adapted from ../post.py readfield). No case writes."""
import re, os, numpy as np
RGAS = 8314.462 / 28.97; CP = 1004.5; GAM = CP / (CP - RGAS); PSI = 6894.757
RPM = 60000; OMEGA = RPM * 2 * np.pi / 60

def latest(case):
    ts = [d for d in os.listdir(case) if re.fullmatch(r'[0-9]+(\.[0-9]+)?', d) and float(d) != 0]
    return max(ts, key=float)

def readfield(f):
    t = open(f).read(); i = t.index('internalField')
    m = re.match(r'internalField\s+(uniform\s+([^;]+);|nonuniform\s+List<(\w+)>\s*(\d+)\s*\()', t[i:])
    if m.group(2) is not None: return ('u', m.group(2))
    n = int(m.group(4)); s = t[i + m.end():]; typ = m.group(3)
    if typ == 'scalar': return np.fromstring(s[:s.index('\n)')], sep=' ', count=n)
    s = s[:s.index('\n)')].replace('(', ' ').replace(')', ' ')
    return np.fromstring(s, sep=' ', count=3 * n).reshape(n, 3)

def _body(path):
    lines = open(path).read().split('\n')
    k = next(i for i, l in enumerate(lines) if i > 10 and re.fullmatch(r'\d+', l.strip()))
    n = int(lines[k]); return n, lines[k + 2:k + 2 + n]

def read_points(mesh):
    n, ls = _body(mesh + '/points')
    return np.fromstring(' '.join(ls).replace('(', ' ').replace(')', ' '), sep=' ', count=3 * n).reshape(n, 3)

def read_labels(f):
    n, ls = _body(f); return np.array(ls, dtype=np.int64)

def read_faces(mesh):
    """-> (flat vertex ids, offsets[nFaces+1])"""
    n, ls = _body(mesh + '/faces')
    a = np.fromstring(' '.join(ls).replace('(', ' ').replace(')', ' '), sep=' ').astype(np.int64)
    if a.size == 5 * n and (a[::5] == 4).all():
        return a.reshape(n, 5)[:, 1:].ravel(), np.arange(n + 1) * 4
    off = np.zeros(n + 1, np.int64); flat = []; p = 0
    for i in range(n):
        k = int(a[p]); flat.append(a[p + 1:p + 1 + k]); off[i + 1] = off[i] + k; p += k + 1
    return np.concatenate(flat), off

def read_boundary(mesh):
    t = open(mesh + '/boundary').read(); t = t[t.index('('):]
    out = []
    for m in re.finditer(r'(\w+)\s*\{([^}]*)\}', t):
        b = m.group(2)
        g = lambda k: re.search(k + r'\s+(\w+);', b)
        out.append(dict(name=m.group(1), type=g('type').group(1), n=int(g('nFaces').group(1)), start=int(g('startFace').group(1))))
    return out

def face_geom(pts, flat, off, ids):
    """centres and area-normals (unnormalised) for faces `ids`"""
    ids = np.asarray(ids); sz = off[ids + 1] - off[ids]
    c = np.zeros((len(ids), 3)); nrm = np.zeros((len(ids), 3))
    for k in np.unique(sz):
        m = sz == k; vi = flat[off[ids[m]][:, None] + np.arange(k)]; P = pts[vi]
        c[m] = P.mean(1)
        Q = np.roll(P, -1, axis=1); nrm[m] = 0.5 * np.cross(P - c[m][:, None], Q - c[m][:, None]).sum(1)
    return c, nrm

def cell_state(case, t, mesh_data=None):
    """cell centres, p, T, U, absolute Mach, row-frame Mach (relative in rotor rows). mesh_data=(pts,flat,off,own,nei) only needed if no C file."""
    import json
    rows = sorted(json.load(open(case + '/layout.json'))['rows'], key=lambda r: r['x_in'])
    p = readfield(f'{case}/{t}/p'); T = readfield(f'{case}/{t}/T'); U = readfield(f'{case}/{t}/U'); nc = len(p)
    if os.path.exists(f'{case}/{t}/C'): C = readfield(f'{case}/{t}/C')
    else:
        pts, flat, off, own, nei = mesh_data; fc, _ = face_geom(pts, flat, off, np.arange(len(own))); C = np.zeros((nc, 3)); cnt = np.zeros(nc)
        for ix in (own, nei): np.add.at(C, ix, fc[:len(ix)]); np.add.at(cnt, ix, 1)
        C /= cnt[:, None]
    rowid = np.clip(np.searchsorted([r['x_in'] for r in rows], C[:, 0] * 1e3, 'right') - 1, 0, len(rows) - 1)
    isR = np.array([r['kind'] == 'r' for r in rows])[rowid]
    W = np.where(isR[:, None], U - OMEGA * np.c_[np.zeros(nc), -C[:, 2], C[:, 1]], U); a = np.sqrt(GAM * RGAS * T)
    return dict(C=C, p=p, T=T, U=U, W=W, Mach=np.linalg.norm(U, axis=1) / a, Mach_row=np.linalg.norm(W, axis=1) / a)
