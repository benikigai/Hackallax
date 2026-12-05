#!/usr/bin/env python3
"""Row profiles (make_stage.py method, 24 blades/row) + axial layout + gmsh .geo writer + 3D point mapping."""
import json, numpy as np
from matplotlib.path import Path

RTIP = 25.4          # mm
NB = 24
TE_T = 0.25
CX = {'n': 8.0, 'r': 7.0}; TMAX = {'n': 0.16, 'r': 0.14}
GAP_NR = 2.0         # mm nozzle TE -> rotor LE
GAP_STAGE = [7.0, 12.0, 24.0]    # rotor TE -> next nozzle LE (hub ramp length = gap-2 -> max slope <20 deg)
DUCT_IN, DUCT_OUT = 8.0, 12.0
# per stage (1..4): blade height mm, nozzle inlet angle, rotor inlet metal angle, rotor o/s, abs exit angle (CFD) of the stage
ST = {1: dict(h=1.73, a_n=0.0,   b_r=33.52957683512725, os_r=0.408, a_exit=-33.5),
      2: dict(h=2.78, a_n=-33.5, b_r=31.394048468775328, os_r=0.420, a_exit=-29.3),
      3: dict(h=5.07, a_n=-29.3, b_r=28.30250692596496,  os_r=0.423, a_exit=-25.7),
      4: dict(h=10.0, a_n=-25.7, b_r=31.114739697633535, os_r=0.420, a_exit=-25.7)}
for k in ST: ST[k]['rm'] = RTIP - ST[k]['h'] / 2; ST[k]['pitch'] = 2 * np.pi * ST[k]['rm'] / NB; ST[k]['rhub'] = RTIP - ST[k]['h']

# ---------------- profile (from stages/make_stage.py) ----------------
def naca_half(s, tmax, chord, te):
    f = 5 * tmax * (0.2969 * np.sqrt(s) - 0.1260 * s - 0.3516 * s**2 + 0.2843 * s**3 - 0.1015 * s**4)
    f1 = 5 * tmax * (0.2969 - 0.1260 - 0.3516 + 0.2843 - 0.1015)
    return chord * f + s * (te / 2 - chord * f1)
def make_profile(cx, a_in_deg, a_out_deg, tmax, n=140):
    ti, to = np.tan(np.radians(a_in_deg)), np.tan(np.radians(a_out_deg))
    x1 = cx / 2
    P0 = np.array([0.0, 0.0]); P1 = np.array([x1, x1 * ti]); P2_ = np.array([cx, x1 * ti + (cx - x1) * to])
    chord = np.linalg.norm(P2_ - P0)
    tt = np.linspace(0, 1, 4000)[:, None]
    C = (1 - tt)**2 * P0 + 2 * (1 - tt) * tt * P1 + tt**2 * P2_
    dC = 2 * (1 - tt) * (P1 - P0) + 2 * tt * (P2_ - P1)
    seg = np.r_[0, np.cumsum(np.hypot(*np.diff(C, axis=0).T))]; s_arc = seg / seg[-1]
    sp = 0.5 * (1 - np.cos(np.linspace(0, np.pi, n)))
    idx = np.interp(sp, s_arc, np.arange(len(tt)))
    Cc = np.array([np.interp(idx, np.arange(len(tt)), C[:, k]) for k in range(2)]).T
    dc = np.array([np.interp(idx, np.arange(len(tt)), dC[:, k]) for k in range(2)]).T
    dc /= np.linalg.norm(dc, axis=1)[:, None]
    nrm = np.c_[-dc[:, 1], dc[:, 0]]
    th = naca_half(sp, tmax, chord, TE_T)[:, None]
    return np.vstack([Cc + th * nrm, (Cc - th * nrm)[::-1][:-1]]), Cc, chord
def resample(poly, ds):
    closed = np.vstack([poly, poly[:1]]); d = np.hypot(*np.diff(closed, axis=0).T); pts = []
    for a, b, Ln in zip(closed[:-1], closed[1:], d):
        k = max(1, int(np.ceil(Ln / ds))); pts.append(a + (b - a) * (np.arange(k) / k)[:, None])
    return np.vstack(pts)
def min_dist(A, B, chunk=1500):
    best = 1e9
    for i in range(0, len(A), chunk):
        D = np.hypot(A[i:i+chunk, None, 0] - B[None, :, 0], A[i:i+chunk, None, 1] - B[None, :, 1]); best = min(best, D.min())
    return best
def seg_hits(P, Q):
    a, b = P, np.roll(P, -1, axis=0); c, d = Q, np.roll(Q, -1, axis=0)
    cr = lambda u, v: u[..., 0] * v[..., 1] - u[..., 1] * v[..., 0]
    A_, B_, C_, D_ = a[:, None], b[:, None], c[None], d[None]
    return (cr(B_ - A_, C_ - A_) * cr(B_ - A_, D_ - A_) < 0) & (cr(D_ - C_, A_ - C_) * cr(D_ - C_, B_ - C_) < 0)
def self_intersects(P):
    m = seg_hits(P, P); i, j = np.indices(m.shape); n = len(P)
    return bool((m & ~((np.abs(i - j) <= 1) | (np.abs(i - j) == n - 1))).any())
def polygons_overlap(P, Q):
    return bool(seg_hits(P, Q).any() or Path(P).contains_point(Q[0]) or Path(Q).contains_point(P[0]))
def throat(outline, pitch, ds=0.02):
    A = resample(outline, ds); return min_dist(A, A + np.array([0, pitch]))
def solve_exit(cx, a_in, tmax, pitch, target, lo, hi):
    f = lambda a: throat(make_profile(cx, a_in, a, tmax)[0], pitch) - target
    flo, fhi = f(lo), f(hi)
    if flo * fhi > 0: raise RuntimeError(f"no bracket {flo} {fhi}")
    for _ in range(45):
        mid = 0.5 * (lo + hi); fm = f(mid)
        if fm * flo > 0: lo, flo = mid, fm
        else: hi = mid
        if hi - lo < 1e-5: break
    return 0.5 * (lo + hi)
def build_profile(kind, a_in, pitch, target):
    lo, hi = (40.0, 85.0) if kind == 'n' else (-85.0, -30.0)
    tm = TMAX[kind]
    while True:
        try:
            a_out = solve_exit(CX[kind], a_in, tm, pitch, target, lo, hi)
            out, Cc, chord = make_profile(CX[kind], a_in, a_out, tm)
            if (not self_intersects(out)) and (not polygons_overlap(out, out + [0, pitch])):
                i0 = int(out[:, 0].argmax()); out = np.vstack([out[:i0 - 3], out[i0 + 5:]])   # drop micron TE points
                return dict(a_out=a_out, outline=out, tmax=tm, throat=throat(out, pitch, 0.005))
        except RuntimeError as e: print('retry', e)
        tm -= 0.01
        if tm < 0.05: raise SystemExit('cannot build profile')

def make_rows(stages):
    """Return list of row dicts in flow order with global x layout (mm). stages: e.g. [1] or [1,2,3,4]."""
    rows = []; x = 0.0
    for si, s in enumerate(stages):
        P = ST[s]; p = P['pitch']
        n = build_profile('n', P['a_n'], p, p * np.cos(np.radians(70)))
        r = build_profile('r', P['b_r'], p, p * P['os_r'])
        xmin_n = n['outline'][:, 0].min()
        sh_n = (DUCT_IN if si == 0 else GAP_STAGE[s - 2] / 2 + 0.0) * 0   # placeholder, set below
        rows.append(dict(stage=s, kind='n', prof=n)); rows.append(dict(stage=s, kind='r', prof=r))
    # axial placement
    xle = DUCT_IN                      # first nozzle LE at x = DUCT_IN (x_in = 0)
    ifs = []                           # interface positions
    for i, row in enumerate(rows):
        o = row['prof']['outline']; w = o[:, 0].max() - o[:, 0].min()
        if row['kind'] == 'n':
            row['xshift'] = xle - o[:, 0].min(); row['le'] = xle; row['te'] = xle + w; xle_next = row['te'] + GAP_NR
        else:
            row['xshift'] = xle_next - o[:, 0].min(); row['le'] = xle_next; row['te'] = xle_next + w
            if row['stage'] != stages[-1]: xle = row['te'] + GAP_STAGE[row['stage'] - 1]
    for i, row in enumerate(rows):
        row['x_in'] = 0.0 if i == 0 else rows[i - 1]['x_out']
        if i == len(rows) - 1: row['x_out'] = row['te'] + DUCT_OUT
        elif row['kind'] == 'n': row['x_out'] = 0.5 * (row['te'] + rows[i + 1]['le'])
        else: row['x_out'] = 0.5 * (row['te'] + rows[i + 1]['le'])
        row['name'] = f"{'N' if row['kind']=='n' else 'R'}{row['stage']}"
        row['a_in_ext'] = None
        # downstream extension target angle (rotor: next nozzle inlet/abs exit angle)
        row['a_out_tgt'] = ST[row['stage']]['a_exit'] if row['kind'] == 'r' else None
    return rows

def hub_profile(rows):
    """hub radius function r_hub(x) (mm): constant per stage, cosine ramp centred on each rotor->nozzle interface"""
    stages = sorted({r['stage'] for r in rows}); xs = []; 
    ramps = []
    for r1, r2 in zip(rows[:-1], rows[1:]):
        if r1['kind'] == 'r' and r2['kind'] == 'n':
            xi = r1['x_out']; L = r2['le'] - r1['te'] - 2.0
            ramps.append((xi, L, ST[r1['stage']]['rhub'], ST[r2['stage']]['rhub']))
    def rhub(x):
        x = np.asarray(x, float); out = np.empty_like(x)
        cur = ST[rows[0]['stage']]['rhub']; out[:] = cur
        for xi, L, a, b in ramps:
            t = np.clip((x - (xi - L / 2)) / L, 0, 1); s = 0.5 * (1 - np.cos(np.pi * t))
            out = np.where(x >= xi - L / 2, a + (b - a) * s, out)
        return out
    return rhub, ramps

def zeta_levels(n, a=1.9):
    i = np.arange(1, n + 1); return 0.5 * (1 + np.tanh(a * (2 * i / n - 1)) / np.tanh(a))

def write_geo(row, LC, BW, NL, nz, fname):
    """gmsh geo (mm) for one row passage (extruded in z in [0,1]). Returns window lower-edge y at inlet/outlet."""
    d = row['prof']['outline'] + [row['xshift'], 0.0]
    pitch = ST[row['stage']]['pitch']; X_IN, X_OUT = row['x_in'], row['x_out']
    LE, TE = float(d[:, 0].min()), float(d[:, 0].max())
    seg = np.hypot(*np.diff(d, axis=0).T); cand = np.where((d[:-1, 0] > TE - 0.3) & (d[1:, 0] > TE - 0.3))[0]; ite = int(cand[np.argmax(seg[cand])])
    low_s = d[:ite + 1]; up_s = d[ite + 1:][::-1]
    def resamp(c, n=200):
        s = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))]; s /= s[-1]; t = np.linspace(0, 1, n)
        return np.c_[np.interp(t, s, c[:, 0]), np.interp(t, s, c[:, 1])]
    cam = 0.5 * (resamp(low_s) + resamp(up_s))
    a_in = np.arctan2(*(cam[5] - cam[0])[::-1]); a_out = np.arctan2(*(cam[-1] - cam[-6])[::-1])
    cam = cam[np.r_[np.arange(0, len(cam), 8), len(cam) - 1]]
    x0, y0 = cam[0]; xe, ye = cam[-1]
    pts = [(x, y0 + (x - x0) * np.tan(a_in)) for x in np.linspace(X_IN, x0 - 0.5, 4)]
    pts += [tuple(p) for p in cam]
    # downstream extension: bend from camber exit tangent to target angle over <=4 mm
    xs = np.linspace(xe + 0.5, X_OUT, 5 if X_OUT - xe < 3 else 9)
    tgt = np.radians(row['a_out_tgt']) if row['a_out_tgt'] is not None else a_out
    Lb = min(5.0, X_OUT - xe); xf = np.linspace(xe, X_OUT, 400); t = np.clip((xf - xe) / Lb, 0, 1); s = 0.5 * (1 - np.cos(np.pi * t))
    ang = a_out + (tgt - a_out) * s; yf = ye + np.r_[0, np.cumsum(0.5 * (np.tan(ang[1:]) + np.tan(ang[:-1])) * np.diff(xf))]
    pts += [(x, float(np.interp(x, xf, yf))) for x in xs]
    mid = np.array(pts); assert np.all(np.diff(mid[:, 0]) > 0), 'x not monotone'
    low = mid - [0, pitch / 2]; up = low + [0, pitch]
    o = []; n = [0]
    def P(x, y, lc): n[0] += 1; o.append(f'Point({n[0]})={{{x:.6f},{y:.6f},0,{lc}}};'); return n[0]
    lp = [P(x, y, LC) for x, y in low]; upp = [P(x, y, LC) for x, y in up]; sp = [P(x, y, 0.05) for x, y in d]
    S = lambda i: sp[i]; N = len(d)
    o += ['Spline(1)={%s};' % ','.join(map(str, lp)), 'Spline(2)={%s};' % ','.join(map(str, upp)),
          f'Line(3)={{{lp[0]},{upp[0]}}};', f'Line(4)={{{lp[-1]},{upp[-1]}}};',
          'Spline(5)={%s};' % ','.join(str(S(i)) for i in range(0, ite + 1)), f'Line(7)={{{S(ite)},{S(ite+1)}}};',
          'Spline(6)={%s};' % ','.join([str(S(i)) for i in range(ite + 1, N)] + [str(S(0))]),
          'Curve Loop(1)={1,4,-2,-3};', 'Curve Loop(2)={5,7,6};', 'Plane Surface(1)={1,2};',
          'Periodic Curve{2}={1} Translate{0,%.8f,0};' % pitch,
          'Field[1]=Distance; Field[1].CurvesList={5,6,7}; Field[1].Sampling=500;',
          f'Field[2]=Threshold; Field[2].InField=1; Field[2].SizeMin={LC*0.4}; Field[2].SizeMax={LC*0.8}; Field[2].DistMin=0.1; Field[2].DistMax=1.5;',
          f'Field[3]=Box; Field[3].VIn={LC*0.6}; Field[3].VOut={LC}; Field[3].XMin={LE-1}; Field[3].XMax={TE+3}; Field[3].YMin=-400; Field[3].YMax=400; Field[3].Thickness=3;',
          f'Field[4]=Distance; Field[4].PointsList={{{S(ite)},{S(ite+1)}}};',
          f'Field[5]=Threshold; Field[5].InField=4; Field[5].SizeMin={LC*0.4}; Field[5].SizeMax={LC}; Field[5].DistMin=0.3; Field[5].DistMax=4;']
    th = BW * ((1.2**NL - 1) / 0.2)
    o.append(f'Field[6]=BoundaryLayer; Field[6].CurvesList={{5,6,7}}; Field[6].PointsList={{{S(ite)},{S(ite+1)}}}; Field[6].Quads=1; Field[6].hwall_n={BW}; Field[6].ratio=1.2; Field[6].thickness={th}; Field[6].AnisoMax=10; Field[6].IntersectMetrics=0;')
    z = zeta_levels(nz)
    o += ['Field[7]=Min; Field[7].FieldsList={2,3,5};', 'BoundaryLayer Field=6;', 'Background Field=7;',
          'Mesh.MeshSizeExtendFromBoundary=0; Mesh.MeshSizeFromPoints=0; Mesh.MeshSizeFromCurvature=0;',
          'Mesh.Algorithm=8; Mesh.RecombineAll=1; Mesh.RecombinationAlgorithm=3; Mesh.SubdivisionAlgorithm=0;', 'Mesh.MshFileVersion=2.2;',
          'out[]=Extrude{0,0,1}{Surface{1}; Layers{{%s},{%s}}; Recombine;};' % (','.join(['1'] * nz), ','.join(f'{v:.6f}' for v in z)),
          'Physical Surface("lower")={out[2]};', 'Physical Surface("outlet")={out[3]};', 'Physical Surface("upper")={out[4]};',
          'Physical Surface("inlet")={out[5]};', 'Physical Surface("blade")={out[6],out[7],out[8]};',
          'Physical Surface("cas")={1};', 'Physical Surface("hub")={out[0]};', 'Physical Volume("fluid")={out[1]};']
    open(fname, 'w').write('\n'.join(o) + '\n')
    return float(low[0, 1]), float(low[-1, 1])

def write_points(case, row, rhub, theta_in, y_lo_in):
    """Map the gmshToFoam point cloud (mm, z=zeta in [0,1], z=0 casing) to the real annular-sector shape (m)."""
    f = case + '/constant/polyMesh/points'
    txt = open(f).read().split('\n'); i0 = next(i for i, l in enumerate(txt) if l.strip().isdigit()); n = int(txt[i0])
    P = np.loadtxt(txt[i0 + 2:i0 + 2 + n], dtype=float, converters=None) if False else np.array([l.strip('()').split() for l in txt[i0 + 2:i0 + 2 + n]], float)
    x, y, zeta = P[:, 0], P[:, 1], P[:, 2]
    r = RTIP - zeta * (RTIP - rhub(x))            # zeta=0 casing, zeta=1 hub (keeps right-handed cells)
    th = theta_in + (y - y_lo_in) / ST[row['stage']]['rm']
    X = np.c_[x * 1e-3, r * np.cos(th) * 1e-3, r * np.sin(th) * 1e-3]
    hdr = '\n'.join(txt[:i0 + 2])
    with open(f, 'w') as fh:
        fh.write(hdr + '\n'); np.savetxt(fh, X, fmt='(%.9g %.9g %.9g)'); fh.write(')\n')
