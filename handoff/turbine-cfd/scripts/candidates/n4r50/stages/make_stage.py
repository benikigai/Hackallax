#!/usr/bin/env python3
"""Stage 1 of 4-stage 50%-reaction turbine: nozzle + rotor mean-radius profiles and CFD boundary values.
Mean-line from explore/meanline.py (N=4, R=0.5, 60k rpm, alpha2=70, h_last=10 mm, lossy).
Profile method copied from geometry/make_blades.py."""
import json, os, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.path import Path

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "explore"))
import meanline as ml

ST = int(sys.argv[1]); OUT = os.path.join(HERE, f"stage{ST}", "out"); os.makedirs(OUT, exist_ok=True)
PSI = ml.PSI
TE_T = 0.25
GAP = 2.0
N_N, N_R = 21, 25
CX_N, CX_R = 8.0, 7.0
TMAX_N, TMAX_R = 0.16, 0.14

# ---------------- mean line ----------------
M = ml.machine(4, 0.5, 60000, 70, "lossy", 0.010)
assert M["feasible"] and abs(M["maxM"] - 0.756) < 1e-3 and abs(M["eff"] - 0.895) < 1e-3 and abs(M["power"] / 1e3 - 31.7) < 0.05
S = M["stages"]; s1 = S[ST - 1]
G, RG, CP, K = ml.G, ml.RG, ml.CP, ml.K

# table
p0in = [ml.P01] + [s["p03"] for s in S[:-1]]
L = ["| st | p0in psia | p2 psia | p3 psia | T2 K | M2 | M2rel | M3rel | alpha3 deg | beta2 deg | beta3 deg | U m/s | U/c2s | h mm | eps | work kJ/kg |",
     "|--|--|--|--|--|--|--|--|--|--|--|--|--|--|--|--|"]
for i, (s, p0) in enumerate(zip(S, p0in), 1):
    L.append(f"| {i} | {p0/PSI:.2f} | {s['p2']/PSI:.2f} | {s['p3']/PSI:.2f} | {s['T2']:.1f} | {s['M2']:.3f} | {s['M2rel']:.3f} | {s['M3rel']:.3f} | "
             f"{s['alpha3']:.2f} | {s['beta2']:.2f} | {s['beta3']:.2f} | {s['U']:.1f} | {s['U_c2s']:.3f} | {s['h']*1e3:.2f} | {s['eps']:.3f} | {s['work']/1e3:.2f} |")
L += ["", f"Totals: N=4, R=0.5, 60,000 rpm, alpha2=70, h_last=10 mm, lossy (phi=0.95, psi=0.95). work {M['work']/1e3:.2f} kJ/kg, efficiency {M['eff']:.4f}, "
      f"power {M['power']/1e3:.2f} kW, mdot {M['mdot']:.4f} kg/s, max Mach {M['maxM']:.3f}, nozzle-1 PR {M['prn1']:.3f}, choked rows {M['nchoked']}."]
pass

# stage-1 quantities
U = s1["U"]; Dm = s1["Dm"]; h = s1["h"]
alpha2 = np.radians(70.0); beta2 = np.radians(s1["beta2"]); beta3 = np.radians(s1["beta3"])
c2, T2, p2, p3, w2, w3, T3 = s1["c2"], s1["T2"], s1["p2"], s1["p3"], s1["w2"], s1["w3"], s1["T3"]
a2 = ml.a_of(T2); a3 = ml.a_of(T3)
pitch_n = np.pi * Dm * 1e3 / N_N
pitch_r = np.pi * Dm * 1e3 / N_R

# ---------------- geometry (from make_blades.py) ----------------
def naca_half(s, tmax, chord, te):
    f = 5 * tmax * (0.2969 * np.sqrt(s) - 0.1260 * s - 0.3516 * s**2 + 0.2843 * s**3 - 0.1015 * s**4)
    f1 = 5 * tmax * (0.2969 - 0.1260 - 0.3516 + 0.2843 - 0.1015)
    return chord * f + s * (te / 2 - chord * f1)

def make_profile(cx, a_in_deg, a_out_deg, tmax, n=140):
    ti, to = np.tan(np.radians(a_in_deg)), np.tan(np.radians(a_out_deg))
    x1 = cx / 2
    P0 = np.array([0.0, 0.0]); P1 = np.array([x1, x1 * ti])
    P2_ = np.array([cx, x1 * ti + (cx - x1) * to])
    chord = np.linalg.norm(P2_ - P0)
    tt = np.linspace(0, 1, 4000)[:, None]
    C = (1 - tt)**2 * P0 + 2 * (1 - tt) * tt * P1 + tt**2 * P2_
    dC = 2 * (1 - tt) * (P1 - P0) + 2 * tt * (P2_ - P1)
    seg = np.r_[0, np.cumsum(np.hypot(*np.diff(C, axis=0).T))]
    s_arc = seg / seg[-1]
    sp = 0.5 * (1 - np.cos(np.linspace(0, np.pi, n)))
    idx = np.interp(sp, s_arc, np.arange(len(tt)))
    Cc = np.array([np.interp(idx, np.arange(len(tt)), C[:, k]) for k in range(2)]).T
    dc = np.array([np.interp(idx, np.arange(len(tt)), dC[:, k]) for k in range(2)]).T
    dc /= np.linalg.norm(dc, axis=1)[:, None]
    nrm = np.c_[-dc[:, 1], dc[:, 0]]
    th = naca_half(sp, tmax, chord, TE_T)[:, None]
    outline = np.vstack([Cc + th * nrm, (Cc - th * nrm)[::-1][:-1]])
    return outline, Cc, chord

def resample(poly, ds):
    closed = np.vstack([poly, poly[:1]])
    d = np.hypot(*np.diff(closed, axis=0).T)
    pts = []
    for a, b, Ln in zip(closed[:-1], closed[1:], d):
        k = max(1, int(np.ceil(Ln / ds)))
        pts.append(a + (b - a) * (np.arange(k) / k)[:, None])
    return np.vstack(pts)

def min_dist(A, B, chunk=1500):
    best, ia, ib = 1e9, 0, 0
    for i in range(0, len(A), chunk):
        D = np.hypot(A[i:i+chunk, None, 0] - B[None, :, 0], A[i:i+chunk, None, 1] - B[None, :, 1])
        j = np.unravel_index(np.argmin(D), D.shape)
        if D[j] < best:
            best, ia, ib = D[j], i + j[0], j[1]
    return best, A[ia], B[ib]

def seg_hits(P, Q):
    a, b = P, np.roll(P, -1, axis=0); c, d = Q, np.roll(Q, -1, axis=0)
    cr = lambda u, v: u[..., 0] * v[..., 1] - u[..., 1] * v[..., 0]
    A_, B_, C_, D_ = a[:, None], b[:, None], c[None], d[None]
    d1 = cr(B_ - A_, C_ - A_); d2 = cr(B_ - A_, D_ - A_)
    d3 = cr(D_ - C_, A_ - C_); d4 = cr(D_ - C_, B_ - C_)
    return (d1 * d2 < 0) & (d3 * d4 < 0)

def self_intersects(P):
    n = len(P); m = seg_hits(P, P)
    i, j = np.indices(m.shape)
    adj = (np.abs(i - j) <= 1) | (np.abs(i - j) == n - 1)
    return bool((m & ~adj).any())

def polygons_overlap(P, Q):
    return bool(seg_hits(P, Q).any() or Path(P).contains_point(Q[0]) or Path(Q).contains_point(P[0]))

def throat(outline, pitch, ds=0.02):
    A = resample(outline, ds)
    return min_dist(A, A + np.array([0, pitch]))

def solve_exit(cx, a_in, tmax, pitch, target, lo, hi):
    f = lambda a: throat(make_profile(cx, a_in, a, tmax)[0], pitch)[0] - target
    flo, fhi = f(lo), f(hi)
    if flo * fhi > 0:
        raise RuntimeError(f"no bracket: f({lo})={flo:.3f}, f({hi})={fhi:.3f}")
    for _ in range(45):
        mid = 0.5 * (lo + hi); fm = f(mid)
        if fm * flo > 0: lo, flo = mid, fm
        else: hi = mid
        if hi - lo < 1e-5: break
    return 0.5 * (lo + hi)

def build(name, cx, a_in, tmax, pitch, target, lo, hi):
    tm = tmax
    while True:
        try:
            a_out = solve_exit(cx, a_in, tm, pitch, target, lo, hi)
            out, Cc, chord = make_profile(cx, a_in, a_out, tm)
            if (not self_intersects(out)) and (not polygons_overlap(out, out + [0, pitch])):
                return a_out, out, Cc, chord, tm
            print(f"{name}: invalid shape at tmax={tm:.3f}")
        except RuntimeError as e:
            print(f"{name}: solve failed at tmax={tm:.3f}: {e}")
        tm -= 0.01
        if tm < 0.05:
            raise SystemExit(f"{name}: cannot build valid profile")

# ---------------- build rows ----------------
o_n = pitch_n * np.cos(alpha2)
rho2_ = p2 / (RG * T2); rho3_ = p3 / (RG * T3)
mp_need = rho2_ * c2 * np.cos(alpha2) * pitch_n * 1e-3 * N_N / N_R           # kg/s/m per rotor passage (mean-line)
O_OVER_S_CONT = mp_need / (rho3_ * w3 * pitch_r * 1e-3)
O_OVER_S = float(os.environ.get("O_OVER_S", O_OVER_S_CONT))
o_r = pitch_r * O_OVER_S   # rev2: opened throat (rev1 was cos(beta3) = 0.3420)
A_IN_N = 0.0 if ST == 1 else float(os.environ.get("A_IN_N", S[ST - 2]["alpha3"]))
a_n, nz, _, _, tm_n = build("nozzle", CX_N, A_IN_N, TMAX_N, pitch_n, o_n, 40.0, 85.0)
beta2_deg = np.degrees(beta2); beta3_deg = np.degrees(beta3)
a_r, ro, _, _, tm_r = build("rotor", CX_R, beta2_deg, TMAX_R, pitch_r, o_r, -85.0, -30.0)
thr_n, pn_a, pn_b = throat(nz, pitch_n, 0.005)
thr_r, pr_a, pr_b = throat(ro, pitch_r, 0.005)

dx_r = nz[:, 0].max() + GAP - ro[:, 0].min()
G_nz, G_ro = nz.copy(), ro + [dx_r, 0]
# duplicate / closure checks
for nm, P in (("nozzle", G_nz), ("rotor", G_ro)):
    assert not np.allclose(P[0], P[-1]), nm + " first point repeated"
    assert not self_intersects(P), nm + " self-intersects"
    if True:   # rev2: drop the micron-spaced TE points (8 points around the TE, indices ite0-3..ite0+4)
        i0 = int(P[:, 0].argmax()); P = np.vstack([P[:i0 - 3], P[i0 + 5:]])
        dd = np.hypot(*np.diff(P, axis=0).T); assert dd.min() > 0.005, dd.min()
    np.savetxt(os.path.join(OUT, nm + ".csv"), P, delimiter=",", header="x_mm,y_mm", comments="", fmt="%.5f")
assert not polygons_overlap(G_nz, G_nz + [0, pitch_n]) and not polygons_overlap(G_ro, G_ro + [0, pitch_r])
gap_rows = G_ro[:, 0].min() - G_nz[:, 0].max()

x1 = G_nz[:, 0].min() - 2.0
x2 = 0.5 * (G_nz[:, 0].max() + G_ro[:, 0].min())
x3 = G_ro[:, 0].max() + 2.0

# ---------------- CFD boundary values ----------------
rho2 = p2 / (RG * T2)
c2x, c2y = c2 * np.cos(alpha2), c2 * np.sin(alpha2)
w2x, w2y = c2x, c2y - U
w3x, w3y = w3 * np.cos(beta3), w3 * np.sin(beta3)
T0rel = T2 + w2**2 / (2 * CP); p0rel = p2 * (T0rel / T2) ** (1 / K)
mp_n = rho2 * c2x * pitch_n * 1e-3
mp_r = rho2 * w2x * pitch_r * 1e-3
cfd = {
  "nozzle_case": {
    "p0_Pa": ml.P01, "T0_K": ml.T01, "inlet_direction": [1.0, 0.0], "outlet_static_p_Pa": p2,
    "expected_exit_Mach": s1["M2"], "expected_exit_speed_m_s": c2, "expected_exit_angle_deg": 70.0,
    "expected_exit_static_T_K": T2, "expected_exit_density_kg_m3": rho2,
    "expected_mdot_per_passage_per_m_span_kg_s_m": mp_n},
  "rotor_case_relative_frame": {
    "p0_rel_Pa": p0rel, "T0_rel_K": T0rel,
    "inlet_direction_unit_xy": [float(np.cos(beta2)), float(np.sin(beta2))], "inlet_rel_angle_deg": beta2_deg,
    "outlet_static_p_Pa": p3, "expected_exit_rel_Mach": s1["M3rel"], "expected_exit_rel_speed_m_s": w3,
    "expected_exit_rel_angle_deg": beta3_deg, "expected_exit_static_T_K": T3,
    "inlet_rel_speed_m_s": w2, "inlet_rel_Mach": s1["M2rel"],
    "expected_mdot_per_passage_per_m_span_kg_s_m": mp_r,
    "expected_tangential_force_per_m_span_N_m": mp_r * (w2y - w3y),
    "blade_speed_U_m_s": U}}
design = {
  "source": "explore/meanline.py machine(4,0.5,60000,70,'lossy',0.010), stage 1",
  "pitch_mm": {"nozzle": pitch_n, "rotor": pitch_r}, "n_blades": {"nozzle": N_N, "rotor": N_R},
  "axial_chord_mm": {"nozzle": CX_N, "rotor": CX_R},
  "metal_angles_deg": {"nozzle_in": A_IN_N, "nozzle_exit": a_n, "rotor_in": beta2_deg, "rotor_exit": a_r},
  "tmax_frac": {"nozzle": tm_n, "rotor": tm_r, "nozzle_requested": TMAX_N, "rotor_requested": TMAX_R},
  "o_over_s_rotor": O_OVER_S, "o_over_s_rotor_continuity": O_OVER_S_CONT, "throat_mm": {"nozzle_target": o_n, "nozzle_measured": thr_n, "rotor_target": o_r, "rotor_measured": thr_r},
  "throat_points_mm_global": {"nozzle": [pn_a.tolist(), pn_b.tolist()], "rotor": [(pr_a + [dx_r, 0]).tolist(), (pr_b + [dx_r, 0]).tolist()]},
  "stations_x_mm": {"1": x1, "2": x2, "3": x3}, "row_axial_gap_mm": gap_rows, "rotor_x_offset_mm": dx_r,
  "D_mean_mm": Dm * 1e3, "blade_height_mm": h * 1e3, "admission_fraction_eps": s1["eps"], "U_m_s": U,
  "mdot_machine_kg_s": M["mdot"], "cfd": cfd}
T0rel_ = T0rel
p0in_s = ([ml.P01] + [x["p03"] for x in S[:-1]])[ST - 1]; T0in_s = ([ml.T01] + [x["T03"] for x in S[:-1]])[ST - 1]
design["config"] = {"stage": ST, "p0in_Pa": p0in_s, "T0in_K": T0in_s, "inlet_angle_deg": A_IN_N, "p2_design_Pa": p2, "p3_Pa": p3, "U": U,
   "T2": T2, "p0rel": p0rel, "T0rel": T0rel, "beta2_deg": beta2_deg, "mp_rotor_meanline": mp_need, "mp_nozzle_meanline": mp_need * N_R / N_N,
   "meanline": {k: s1[k] for k in ("p2","p3","M2","M2rel","M3rel","alpha3","beta2","beta3","work","p03","T03","U","h","Dm","T2","T3")},
   "next_stage_assumed_inlet": (None if ST == 4 else {"p0_Pa": S[ST]["p3"] * 0 + p0in_s * 0 + ([ml.P01] + [x["p03"] for x in S[:-1]])[ST], "T0_K": ([ml.T01] + [x["T03"] for x in S[:-1]])[ST], "alpha_deg": s1["alpha3"]})}
json.dump(design, open(os.path.join(OUT, "design.json"), "w"), indent=2)

# ---------------- figure ----------------
CN, CR = "#3b6ea5", "#d9822b"
fig, ax = plt.subplots(figsize=(14, 10), dpi=100, facecolor="white")
for k in (-1, 0, 1):
    ax.fill(G_nz[:, 0], G_nz[:, 1] + k * pitch_n, fc=CN, ec="k", lw=0.6, zorder=3)
    ax.fill(G_ro[:, 0], G_ro[:, 1] + k * pitch_r, fc=CR, ec="k", lw=0.6, zorder=3)
allp = np.concatenate([G_nz[:, 1] + pitch_n, G_ro[:, 1] + pitch_r]); allm = np.concatenate([G_nz[:, 1] - pitch_n, G_ro[:, 1] - pitch_r])
top, bot = allp.max() + 3, allm.min() - 3
for x, lab in [(x1, "1"), (x2, "2"), (x3, "3")]:
    ax.plot([x, x], [bot, top], "k--", lw=0.8, zorder=1)
    ax.text(x, top + 0.4, lab, ha="center", va="bottom", fontsize=16, weight="bold")

def label_line(a, b, dx, txt, xt, yt):
    ax.plot([a[0] + dx, b[0] + dx], [a[1], b[1]], color="red", lw=2.0, zorder=5)
    mx, my = 0.5 * (a[0] + b[0]) + dx, 0.5 * (a[1] + b[1])
    ax.annotate(txt, (mx, my), xytext=(xt, yt), fontsize=12, color="red",
                arrowprops=dict(arrowstyle="-", color="red", lw=0.8), zorder=6, bbox=dict(fc="white", ec="red", lw=0.6, pad=1.5))
label_line(pn_a, pn_b, 0.0, f"nozzle throat {thr_n:.2f} mm", x1 - 1, pitch_n * 0.9 + 4)
label_line(pr_a, pr_b, dx_r, f"rotor throat {thr_r:.2f} mm", x3 + 1.5, 4.0)

Ln = 6.0
def arrow(x, y, ang, txt, col, tx, ty, ha="left"):
    ax.annotate("", (x + Ln * np.cos(ang), y + Ln * np.sin(ang)), (x, y), arrowprops=dict(arrowstyle="-|>", lw=2.5, color=col), zorder=6)
    ax.text(tx, ty, txt, ha=ha, va="center", fontsize=12, color=col)
y0 = 0.5 * pitch_n
ax.annotate("", (x1 + 5.0, y0), (x1, y0), arrowprops=dict(arrowstyle="-|>", lw=2.5, color="k"))
ax.text(x1 - 0.3, y0 + 0.6, "absolute flow 1\naxial, p0 = 189.7 psia", ha="right", va="bottom", fontsize=12)
y2 = top - 7
arrow(x2, y2, alpha2, f"absolute 2: c2 = {c2:.0f} m/s\nM2 = {s1['M2']:.2f}, alpha2 = 70 deg", "darkblue", x2 + Ln * np.cos(alpha2) + 0.4, y2 + Ln * np.sin(alpha2) - 1.0)
y3 = bot + 12
arrow(x3, y3, beta3, f"relative 3: w3 = {w3:.0f} m/s\nM3rel = {s1['M3rel']:.2f}, beta3 = {beta3_deg:.0f} deg", "darkred", x3 + 0.8, y3 + Ln * np.sin(beta3) - 1.5)
xu = 0.5 * (G_ro[:, 0].min() + G_ro[:, 0].max())
xU = x3 + 12.5
ax.annotate("", (xU, bot + 7.5), (xU, bot + 1.5), arrowprops=dict(arrowstyle="-|>", lw=3, color="k"))
ax.text(xU + 0.5, bot + 4.5, f"U = {U:.1f} m/s", rotation=90, va="center", ha="left", fontsize=13)
for xs, nm, col in [(0.5 * G_nz[:, 0].max(), f"Nozzle ({N_N})", CN), (xu, f"Rotor ({N_R})", CR)]:
    ax.text(xs, bot - 0.3, nm, ha="center", va="top", fontsize=13, color=col, weight="bold")
ax.set_aspect("equal"); ax.set_xlim(x1 - 10, x3 + 16); ax.set_ylim(bot - 3, top + 3)
ax.set_xlabel("x, axial [mm]"); ax.set_ylabel("y, tangential (rotor motion +y) [mm]")
ax.set_title(f"Stage {ST} of 4, 60,000 rpm", fontsize=16); ax.grid(alpha=0.2)
fig.tight_layout(); fig.savefig(os.path.join(OUT, "cascade.png"), dpi=100, facecolor="white")
print(json.dumps(design, indent=1))
