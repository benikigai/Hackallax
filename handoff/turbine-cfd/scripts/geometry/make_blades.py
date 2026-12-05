#!/usr/bin/env python3
"""Mean-radius blade-to-blade profiles, single-stage axial impulse air turbine:
inlet nozzle (17) / impulse rotor (23) / outlet stator (19).
x axial (flow +x), y tangential (+y = rotor motion). Angles from axial, + toward +y.
"""
import json, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.path import Path

# ---------------- inputs ----------------
GAMMA, R_GAS, CP = 1.4, 287.0, 1004.5
PSI = 6894.76
P01 = 189.7 * PSI
T01 = 293.0
P4 = 14.7 * PSI
P2 = P3 = np.sqrt(P01 * P4)
RPM = 60000.0
D_TIP, H_BLADE = 50.8e-3, 5.0e-3
D_HUB = D_TIP - 2 * H_BLADE
D_MEAN = 0.5 * (D_TIP + D_HUB)
ALPHA2_DEG = 70.0
N_N, N_R, N_O = 17, 23, 19
CX_N, CX_R, CX_O = 9.0, 7.0, 8.0
GAP = 2.0
TE_T = 0.25
TMAX_N, TMAX_O = 0.18, 0.15
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
os.makedirs(OUT, exist_ok=True)
g = GAMMA
ex = (g - 1) / g

# ---------------- mean line ----------------
def AR(M):
    return (1 / M) * ((2 / (g + 1)) * (1 + (g - 1) / 2 * M * M)) ** ((g + 1) / (2 * (g - 1)))

a_snd = lambda T: np.sqrt(g * R_GAS * T)
U = np.pi * D_MEAN * RPM / 60
dh = CP * T01 * (1 - (P4 / P01) ** ex)
a2 = np.radians(ALPHA2_DEG)
T2 = T01 * (P2 / P01) ** ex
c2 = np.sqrt(2 * CP * (T01 - T2))
M2 = c2 / a_snd(T2)
c2x, c2y = c2 * np.cos(a2), c2 * np.sin(a2)
w2x, w2y = c2x, c2y - U
w2 = np.hypot(w2x, w2y)
beta2 = np.arctan2(w2y, w2x)
M2rel = w2 / a_snd(T2)
w3, beta3 = w2, -beta2
c3x, c3y = w2x, -w2y + U
c3 = np.hypot(c3x, c3y)
alpha3 = np.arctan2(c3y, c3x)
M3 = c3 / a_snd(T2)
T03 = T2 + c3**2 / (2 * CP)
p03 = P3 * (T03 / T2) ** (1 / ex)
T4 = T03 * (P4 / p03) ** ex
c4 = np.sqrt(2 * CP * (T03 - T4))
M4 = c4 / a_snd(T4)
rho3, rho4 = P3 / (R_GAS * T2), P4 / (R_GAS * T4)
alpha4 = np.arccos(rho3 * c3x / (rho4 * c4))
c4x, c4y = c4 * np.cos(alpha4), c4 * np.sin(alpha4)
on_sn = np.cos(a2) / AR(M2)
ratio = (P01 / np.sqrt(T01)) / (p03 / np.sqrt(T03))
oo_so = on_sn * ratio
oo_so_check = np.cos(alpha4) / AR(M4)
pitch_n = np.pi * D_MEAN * 1e3 / N_N
pitch_r = np.pi * D_MEAN * 1e3 / N_R
pitch_o = np.pi * D_MEAN * 1e3 / N_O
o_n_mm, o_o_mm = on_sn * pitch_n, oo_so * pitch_o
mdot = 0.04042 * (N_N * o_n_mm * 1e-3 * H_BLADE) * P01 / np.sqrt(T01)
work = U * (c2y - c3y)
power = mdot * work
eta = work / dh

# ---------------- geometry helpers ----------------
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
    for a, b, L in zip(closed[:-1], closed[1:], d):
        k = max(1, int(np.ceil(L / ds)))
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
    n = len(P)
    m = seg_hits(P, P)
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

# ---------------- impulse rotor (constant-width channel) ----------------
def rotor_profile(b, s, beta):
    Rp = b / (2 * np.sin(beta))
    w = s * np.cos(beta) - TE_T
    Rs = Rp - w
    assert Rs > 0, "Rs <= 0"
    cp_ = np.array([b / 2, -Rp * np.cos(beta)])
    cs_ = np.array([b / 2, s - Rp * np.cos(beta)])
    th = np.linspace(-beta, beta, 90)
    press = cp_ + Rp * np.c_[np.sin(th), np.cos(th)]          # LE -> TE
    suct = cs_ + Rs * np.c_[np.sin(th), np.cos(th)]           # left -> right
    y0 = TE_T / np.cos(beta)
    nl = 14
    rt = np.linspace(0, 1, nl + 1)[:, None]
    right = np.array([b, y0]) + rt * (suct[-1] - np.array([b, y0]))     # (b,y0) -> arc right end
    left = suct[0] + rt * (np.array([0, y0]) - suct[0])                 # arc left end -> (0,y0)
    outline = np.vstack([press,
                         right[:-1],            # includes (b,y0); excludes arc end (in suct)
                         suct[::-1],            # right end -> left end
                         left[1:],              # excludes arc left end, includes (0,y0)
                         ])
    # outline ends at (0,y0); closing edge to (0,0) = first point (vertical flat edge)
    return outline, dict(Rp=Rp, Rs=Rs, w=w, press=press, suct=suct, cs=cs_, cp=cp_, y0=y0)

# ---------------- build rows (local frames) ----------------
a_n, nz, _, nz_chord, tm_n = build("nozzle", CX_N, 0.0, TMAX_N, pitch_n, o_n_mm, 55.0, 82.0)
ro, rinfo = rotor_profile(CX_R, pitch_r, beta2)
alpha3_deg = np.degrees(alpha3)
a_o, os_, _, os_chord, tm_o = build("outlet stator", CX_O, alpha3_deg, TMAX_O, pitch_o, o_o_mm, 20.0, 75.0)

assert not self_intersects(ro), "rotor self-intersects"
assert not polygons_overlap(ro, ro + [0, pitch_r]), "rotor blades overlap"

thr_n, pn_a, pn_b = throat(nz, pitch_n, 0.005)
thr_o, po_a, po_b = throat(os_, pitch_o, 0.005)
rot_min, rot_a, rot_b = throat(ro, pitch_r, 0.005)
# channel gap along the concentric arc part: suction-arc points vs next blade's pressure face
pr_dense = resample(np.vstack([rinfo["press"], rinfo["press"][::-1][1:-1]]), 0.005) + np.array([0, pitch_r])  # open arc (doubled back to avoid chord)
sa = rinfo["suct"]
gaps = np.array([np.min(np.hypot(*(pr_dense - p).T)) for p in sa])
gap_min, gap_max = float(gaps.min()), float(gaps.max())

# ---------------- global placement ----------------
dx_n, dx_r, dx_o = 0.0, 0.0, 0.0
nz_xmax = nz[:, 0].max()
dx_r = nz_xmax + GAP - ro[:, 0].min()
ro_xmax = ro[:, 0].max() + dx_r
dx_o = ro_xmax + GAP - os_[:, 0].min()
G_nz, G_ro, G_os = nz.copy(), ro + [dx_r, 0], os_ + [dx_o, 0]
hdr = "x_mm,y_mm"
for nm, P in (("nozzle", G_nz), ("rotor", G_ro), ("outlet_stator", G_os)):
    np.savetxt(os.path.join(OUT, nm + ".csv"), P, delimiter=",", header=hdr, comments="", fmt="%.5f")
old = os.path.join(OUT, "stator.csv")
if os.path.exists(old): os.remove(old)

x1_st = nz[:, 0].min() - 2.0
x2_st = 0.5 * (nz_xmax + G_ro[:, 0].min())
x3_st = 0.5 * (G_ro[:, 0].max() + G_os[:, 0].min())
x4_st = G_os[:, 0].max() + 2.0

hand = dict(p2_psia=52.8, T2=203.3, c2=424.5, M2=1.49, beta2_deg=60.3, M2rel=1.03, alpha3_deg=-37.4, M3=0.64,
            p03_psia=69.5, T03=219.9, M4=1.67, alpha4_deg=24.5, on_sn=0.293, oo_so=0.695, mdot=0.65,
            work_kJ=73.4, eta=0.48)
calc = dict(p2_psia=P2 / PSI, T2=T2, c2=c2, M2=M2, beta2_deg=np.degrees(beta2), M2rel=M2rel,
            alpha3_deg=alpha3_deg, M3=M3, p03_psia=p03 / PSI, T03=T03, M4=M4, alpha4_deg=np.degrees(alpha4),
            on_sn=on_sn, oo_so=oo_so, mdot=mdot, work_kJ=work / 1e3, eta=eta)
mismatch = {k: dict(hand=hand[k], calc=float(calc[k]), pct=float(100 * (calc[k] - hand[k]) / abs(hand[k])))
            for k in hand if abs(calc[k] - hand[k]) / abs(hand[k]) > 0.03}

design = {
    "U_m_s": U, "D_mean_mm": D_MEAN * 1e3, "dh_total_J_kg": dh,
    "p2_psia": P2 / PSI, "p4_psia": P4 / PSI, "T2_K": T2, "c2_m_s": c2, "M2": M2, "c2x_m_s": c2x, "c2y_m_s": c2y,
    "w2_m_s": w2, "w2x_m_s": w2x, "w2y_m_s": w2y, "beta2_deg": np.degrees(beta2), "M2_rel": M2rel,
    "beta3_deg": np.degrees(beta3),
    "c3_m_s": c3, "c3x_m_s": c3x, "c3y_m_s": c3y, "alpha3_deg": alpha3_deg, "M3": M3,
    "T03_K": T03, "p03_psia": p03 / PSI, "T4_K": T4, "c4_m_s": c4, "M4": M4, "alpha4_deg": np.degrees(alpha4),
    "c4x_m_s": c4x, "c4y_m_s": c4y, "rho3": rho3, "rho4": rho4,
    "on_over_sn": on_sn, "oo_over_so": oo_so, "oo_over_so_crosscheck_cosalpha4_over_AR_M4": oo_so_check,
    "oo_so_crosscheck_diff_pct": 100 * (oo_so_check - oo_so) / oo_so,
    "mass_flow_kg_s": mdot, "specific_work_J_kg": work, "power_W": power, "efficiency_work_over_dh": eta,
    "pitch_mm": {"nozzle": pitch_n, "rotor": pitch_r, "outlet_stator": pitch_o},
    "n_blades": {"nozzle": N_N, "rotor": N_R, "outlet_stator": N_O},
    "axial_chord_mm": {"nozzle": CX_N, "rotor": CX_R, "outlet_stator": CX_O},
    "nozzle_throat_target_mm": o_n_mm, "nozzle_throat_measured_mm": thr_n,
    "nozzle_throat_points_mm_global": [pn_a.tolist(), pn_b.tolist()],
    "outlet_stator_throat_target_mm": o_o_mm, "outlet_stator_throat_measured_mm": thr_o,
    "outlet_stator_throat_points_mm_global": [(po_a + [dx_o, 0]).tolist(), (po_b + [dx_o, 0]).tolist()],
    "nozzle_inlet_metal_deg": 0.0, "nozzle_exit_metal_deg": a_n, "nozzle_tmax_frac": tm_n,
    "outlet_stator_inlet_metal_deg": alpha3_deg, "outlet_stator_exit_metal_deg": a_o, "outlet_stator_tmax_frac": tm_o,
    "rotor": {"Rp_mm": rinfo["Rp"], "Rs_mm": rinfo["Rs"], "channel_width_w_mm": rinfo["w"],
              "arc_gap_min_mm": gap_min, "arc_gap_max_mm": gap_max,
              "min_distance_between_neighbours_overall_mm": rot_min,
              "flat_edge_height_mm": rinfo["y0"]},
    "global_x_offsets_mm": {"nozzle": dx_n, "rotor": dx_r, "outlet_stator": dx_o},
    "stations_x_mm": {"1": x1_st, "2": x2_st, "3": x3_st, "4": x4_st},
    "csv_frame": "global: x=0 at nozzle camber LE; all rows at axial positions; y local to each row (y=0 at each row's camber/blade LE)",
    "hand_check_mismatches_over_3pct": mismatch,
}
with open(os.path.join(OUT, "design.json"), "w") as f:
    json.dump(design, f, indent=2)

# ---------------- figure ----------------
CN, CR, CO = "#3b6ea5", "#d9822b", "#4a9a5b"
fig, ax = plt.subplots(figsize=(16, 10), dpi=100, facecolor="white")
ks = [-1, 0, 1]
for k in ks:
    ax.fill(G_nz[:, 0], G_nz[:, 1] + k * pitch_n, fc=CN, ec="k", lw=0.6, zorder=3)
    ax.fill(G_ro[:, 0], G_ro[:, 1] + k * pitch_r, fc=CR, ec="k", lw=0.6, zorder=3)
    ax.fill(G_os[:, 0], G_os[:, 1] + k * pitch_o, fc=CO, ec="k", lw=0.6, zorder=3)
allp = np.concatenate([G_nz[:, 1] + pitch_n, G_ro[:, 1] + pitch_r, G_os[:, 1] + pitch_o])
allm = np.concatenate([G_nz[:, 1] - pitch_n, G_ro[:, 1] - pitch_r, G_os[:, 1] - pitch_o])
top, bot = allp.max() + 3, allm.min() - 3
for x, lab in [(x1_st, "1"), (x2_st, "2"), (x3_st, "3"), (x4_st, "4")]:
    ax.plot([x, x], [bot, top], "k--", lw=0.8, zorder=1)
    ax.text(x, top + 0.4, lab, ha="center", va="bottom", fontsize=16, weight="bold")

def label_line(a, b, dx, txt, xt, yt):
    ax.plot([a[0] + dx, b[0] + dx], [a[1], b[1]], color="red", lw=2.0, zorder=5)
    mx, my = 0.5 * (a[0] + b[0]) + dx, 0.5 * (a[1] + b[1])
    ax.annotate(txt, (mx, my), xytext=(xt, yt), fontsize=12, color="red",
                arrowprops=dict(arrowstyle="-", color="red", lw=0.8), zorder=6,
                bbox=dict(fc="white", ec="red", lw=0.6, pad=1.5))

label_line(pn_a, pn_b, 0.0, f"throat {thr_n:.2f} mm", -3.0, 15.0)
label_line(po_a, po_b, dx_o, f"throat {thr_o:.2f} mm", 31.0, 3.0)
# rotor channel width (concentric arcs at apex)
ap = rinfo["suct"][len(rinfo["suct"]) // 2]
bp = ap + np.array([0, gaps[len(gaps) // 2]])
label_line(ap, bp, dx_r, f"channel w = {rinfo['w']:.2f} mm", 13.0, 13.2)

L = 7.0
def arrow(x, y, ang, txt, col, tx, ty, ha="left"):
    ax.annotate("", (x + L * np.cos(ang), y + L * np.sin(ang)), (x, y),
                arrowprops=dict(arrowstyle="-|>", lw=2.5, color=col), zorder=6)
    ax.text(tx, ty, txt, ha=ha, va="center", fontsize=12, color=col)

ax.annotate("", (x1_st + 5.5, 0), (x1_st, 0), arrowprops=dict(arrowstyle="-|>", lw=2.5, color="k"))
ax.text(x1_st - 0.2, 0.8, "inlet flow\n(axial)", ha="right", va="bottom", fontsize=12)
arrow(x2_st, 12.5, a2, f"c2 = {c2:.0f} m/s\nM2 = {M2:.2f}", "darkblue",
      x2_st + L * np.cos(a2) + 0.6, 12.5 + L * np.sin(a2) - 1.5)
arrow(x3_st, 19.5, alpha3, f"c3 = {c3:.0f} m/s\nM3 = {M3:.2f}", "purple",
      x3_st + L * np.cos(alpha3) + 0.6, 19.5 + L * np.sin(alpha3) + 0.5)
arrow(x4_st, -10.0, alpha4, f"c4 = {c4:.0f} m/s\nM4 = {M4:.2f}", "darkred",
      x4_st + 0.6, -10.0 + L * np.sin(alpha4) + 1.8)
xu = 0.5 * (G_ro[:, 0].min() + G_ro[:, 0].max())
ytop = allm.min() + 0.0
ax.annotate("", (xu, bot + 6.5), (xu, bot + 1.0), arrowprops=dict(arrowstyle="-|>", lw=3, color="k"))
ax.text(xu + 0.5, bot + 3.8, f"U = {U:.1f} m/s", rotation=90, va="center", ha="left", fontsize=13)
for xs, nm, col in [(0.5 * nz_xmax, f"Inlet nozzle ({N_N})", CN), (0.5 * (G_ro[:, 0].min() + G_ro[:, 0].max()), f"Rotor ({N_R})", CR),
                    (0.5 * (G_os[:, 0].min() + G_os[:, 0].max()), f"Outlet stator ({N_O})", CO)]:
    ax.text(xs, bot - 0.3, nm, ha="center", va="top", fontsize=13, color=col, weight="bold")
ax.set_aspect("equal")
ax.set_xlim(x1_st - 8, x4_st + 10)
ax.set_ylim(bot - 3, top + 3)
ax.set_xlabel("x, axial [mm]"); ax.set_ylabel("y, tangential (rotor motion +y) [mm]")
ax.set_title("Mean-radius blade section: impulse stage, 60,000 rpm", fontsize=16)
ax.grid(alpha=0.2)
fig.tight_layout()
fig.savefig(os.path.join(OUT, "cascade.png"), dpi=100, facecolor="white")

print(json.dumps({k: (round(v, 4) if isinstance(v, float) else v) for k, v in design.items()
                  if "points" not in k}, indent=1))
print("pts", len(G_nz), len(G_ro), len(G_os))
