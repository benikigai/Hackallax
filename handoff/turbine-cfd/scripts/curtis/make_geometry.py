#!/usr/bin/env python3
"""Curtis 5-region impulse turbine blade sections at mean radius (x axial, y tangential, +y = rotor motion).
Usage: make_geometry.py [--matched-rotor2]"""
import json, os, sys
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.path import Path
import meanline as ML

MATCHED = "--matched-rotor2" in sys.argv
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out_matched" if MATCHED else "out"); os.makedirs(OUT, exist_ok=True)
R = ML.run(matched=MATCHED); S = R["stations"]
PITCH, NB, TE = ML.PITCH, ML.NB, ML.TE
CX_N, CX_B, GAP, L_OUT = 9.0, 7.0, 1.5, 15.0
warns = []

# ---------------- helpers (from reference make_blades.py) ----------------
def resample(poly, ds):
    closed = np.vstack([poly, poly[:1]]); d = np.hypot(*np.diff(closed, axis=0).T); pts = []
    for a, b, L in zip(closed[:-1], closed[1:], d):
        k = max(1, int(np.ceil(L/ds))); pts.append(a + (b-a)*(np.arange(k)/k)[:, None])
    return np.vstack(pts)
def min_dist(A, B, chunk=1500):
    best, ia, ib = 1e9, 0, 0
    for i in range(0, len(A), chunk):
        D = np.hypot(A[i:i+chunk, None, 0]-B[None, :, 0], A[i:i+chunk, None, 1]-B[None, :, 1])
        j = np.unravel_index(np.argmin(D), D.shape)
        if D[j] < best: best, ia, ib = D[j], i+j[0], j[1]
    return best, A[ia], B[ib]
def seg_hits(P, Q):
    a, b = P, np.roll(P, -1, axis=0); c, d = Q, np.roll(Q, -1, axis=0)
    cr = lambda u, v: u[..., 0]*v[..., 1]-u[..., 1]*v[..., 0]
    A_, B_, C_, D_ = a[:, None], b[:, None], c[None], d[None]
    return (cr(B_-A_, C_-A_)*cr(B_-A_, D_-A_) < 0) & (cr(D_-C_, A_-C_)*cr(D_-C_, B_-C_) < 0)
def self_intersects(P):
    n = len(P); m = seg_hits(P, P); i, j = np.indices(m.shape)
    return bool((m & ~((np.abs(i-j) <= 1) | (np.abs(i-j) == n-1))).any())
def overlap(P, Q): return bool(seg_hits(P, Q).any() or Path(P).contains_point(Q[0]) or Path(Q).contains_point(P[0]))
def throat(outline, pitch, ds=0.01):
    A = resample(outline, ds); return min_dist(A, A+np.array([0, pitch]))
def clean(P, tol=0.02):
    out = [P[0]]
    for p in P[1:]:
        if np.hypot(*(p-out[-1])) >= tol: out.append(p)
    if np.hypot(*(out[-1]-out[0])) < tol: out.pop()
    return np.array(out)

# ---------------- impulse bucket (constant width, circular arcs, flat edges) ----------------
def bucket(b, s, beta_deg, te=TE):
    """inlet metal +beta, exit -beta (flow toward +y at inlet); negative beta mirrored in y."""
    sign = 1 if beta_deg >= 0 else -1; beta = np.radians(abs(beta_deg))
    if beta < np.radians(0.3):
        return np.array([[0, 0], [b, 0], [b, te], [0, te]]), dict(Rp=np.inf, Rs=np.inf, w=s-te, y0=te, straight=True)
    Rp = b/(2*np.sin(beta)); w = s*np.cos(beta)-te; Rs = Rp-w
    assert Rs > 0, "bucket Rs<=0"
    cp = np.array([b/2, -Rp*np.cos(beta)]); cs = np.array([b/2, s-Rp*np.cos(beta)])
    th = np.linspace(-beta, beta, 90)
    press = cp + Rp*np.c_[np.sin(th), np.cos(th)]; suct = cs + Rs*np.c_[np.sin(th), np.cos(th)]
    y0 = te/np.cos(beta); rt = np.linspace(0, 1, 15)[:, None]
    right = np.array([b, y0]) + rt*(suct[-1]-np.array([b, y0])); left = suct[0] + rt*(np.array([0, y0])-suct[0])
    o = np.vstack([press, right[:-1], suct[::-1], left[1:]])
    if sign < 0: o = o*[1, -1]; o = o[::-1]; o[:, 1] += 0
    info = dict(Rp=Rp, Rs=Rs, w=w, y0=y0, straight=False)
    return o, info

def shift_to_origin(o):  # make min y = 0
    o = o.copy(); o[:, 1] -= o[:, 1].min(); return o

def gap_widths(b, s, beta_deg):
    """concentric-arc channel width scan: min distance from each suction-surface arc point to neighbour pressure arc."""
    beta = np.radians(abs(beta_deg))
    if beta < np.radians(0.3): return s-TE, s-TE
    Rp = b/(2*np.sin(beta)); w = s*np.cos(beta)-TE; Rs = Rp-w
    th = np.linspace(-beta, beta, 90)
    cp = np.array([b/2, -Rp*np.cos(beta)]); cs = cp+[0, s]
    press = cp + Rp*np.c_[np.sin(th), np.cos(th)] + [0, s]
    pd = resample(np.vstack([press, press[::-1][1:-1]]), 0.005)
    sa = cs + Rs*np.c_[np.sin(th), np.cos(th)]
    g = np.array([np.min(np.hypot(*(pd-p).T)) for p in sa])
    # first/last points are at the flat edges; report the arc-interior range
    return float(g[3:-3].min()), float(g[3:-3].max())

# ---------------- con-di nozzle vane ----------------
def nozzle_vane(cx, pitch, alpha_deg, w_e, w_t, ut=0.5, te_le_vert=0.4, n=400):
    a = np.radians(alpha_deg); w_in = pitch-te_le_vert
    u = np.linspace(0, 1.35, 1500); ucl = np.clip(u, 0, 1)
    sm = lambda v: 3*v**2-2*v**3
    th = a*sm(ucl)
    x_c = cx*u
    # centerline y from slope; extended straight beyond u=1
    y_c = np.concatenate([[0], np.cumsum(np.tan(th[1:])*np.diff(x_c))])
    w = np.where(ucl < ut, w_t + (w_in-w_t)*0.5*(1+np.cos(np.pi*ucl/ut)),
                 w_t + (w_e-w_t)*sm((ucl-ut)/(1-ut)))
    # offset along local normal (theta of the centerline)
    nx, ny = -np.sin(th), np.cos(th)
    up_w = np.c_[x_c + w/2*nx, y_c + w/2*ny]          # upper wall of passage k  = vane lower surface
    lo_w = np.c_[x_c - w/2*nx, y_c - w/2*ny + pitch]  # lower wall of passage k+1 = vane upper surface
    def clip(P):
        i = np.where(P[:, 0] >= cx)[0][0]; t = (cx-P[i-1, 0])/(P[i, 0]-P[i-1, 0])
        return np.vstack([P[:i], P[i-1] + t*(P[i]-P[i-1])])
    lo, up = clip(up_w), clip(lo_w)
    keep = lambda P: P[P[:, 0] >= 0]
    lo, up = keep(lo), keep(up)
    outline = np.vstack([lo, up[::-1]])
    return outline

def solve_nozzle():
    w_e = ML.PITCH*np.cos(np.radians(ML.ALPHA1)) - TE      # exit opening, mean-line value
    w_t_target = R["nozzle_throat_width_mm"]; w_t = w_t_target
    for _ in range(6):
        o = nozzle_vane(CX_N, PITCH, ML.ALPHA1, w_e, w_t)
        meas = throat(o, PITCH, 0.005)[0]
        w_t *= w_t_target/meas
    return o, w_t, w_e, meas

# ---------------- build rows ----------------
b1 = R["rotor1_metal_in_deg"]; al2 = R["redirect_metal_in_deg"]; b2 = R["rotor2_metal_in_deg"]
nz, wt_param, we_param, nz_throat_meas = solve_nozzle()
r1, i1 = bucket(CX_B, PITCH, b1)
rd, id_ = bucket(CX_B, PITCH, al2)
r2, i2 = bucket(CX_B, PITCH, b2)
rd = shift_to_origin(rd) if False else rd
rows = dict(nozzle=nz, rotor1=r1, redirect=rd, rotor2=r2)
for k in rows: rows[k] = clean(rows[k])
x_nz = 0.0; x_r1 = CX_N+GAP; x_rd = x_r1+CX_B+GAP; x_r2 = x_rd+CX_B+GAP; x_out0 = x_r2+CX_B+GAP; x_out1 = x_out0+L_OUT
G = dict(nozzle=rows["nozzle"], rotor1=rows["rotor1"]+[x_r1, 0], redirect=rows["redirect"]+[x_rd, 0], rotor2=rows["rotor2"]+[x_r2, 0])
for k, P in G.items():
    np.savetxt(os.path.join(OUT, k+".csv"), P, delimiter=",", header="x_mm,y_mm", comments="", fmt="%.5f")

# ---------------- checks ----------------
chk = {}
for k, P in G.items():
    si = self_intersects(P); ov = overlap(P, P+[0, PITCH]); ov2 = overlap(P, P-[0, PITCH])
    d = np.hypot(*np.diff(np.vstack([P, P[:1]]), axis=0).T)
    chk[k] = dict(self_intersect=si, overlaps_neighbour=ov or ov2, min_segment_mm=float(d.min()), n_pts=len(P),
                  blade_xmin=float(P[:, 0].min()), blade_xmax=float(P[:, 0].max()))
    if si or ov or ov2: warns.append(f"{k}: self-intersect={si} neighbour overlap={ov or ov2}")
    if d.min() < 0.01: warns.append(f"{k}: micron-scale segment {d.min():.4f} mm")
xr = [(k, G[k][:, 0].min(), G[k][:, 0].max()) for k in G]
for (a, _, xa), (b, xb, _) in zip(xr[:-1], xr[1:]):
    if xb < xa: warns.append(f"rows {a}/{b} axial overlap")
thr = {}
for k in G:
    d, pa, pb = throat(G[k], PITCH, 0.005); thr[k] = (d, pa, pb)
g1 = gap_widths(CX_B, PITCH, b1); gd = gap_widths(CX_B, PITCH, al2); g2 = gap_widths(CX_B, PITCH, b2)
# needed passage widths from continuity at the row height used
H = R["row_heights_mm"]; mdot = R["mdot"]
def need(st, v, h): return mdot/(S[st]["rho"]*v*ML.NB*h*1e-3)*1e3
need_w = dict(nozzle_throat=R["nozzle_throat_width_mm"],
              rotor1_in=need(1, S[1]["w"], H["rotor1"]), rotor1_out=need(2, S[2]["w"], H["rotor1"]),
              redirect_in=need(2, S[2]["c"], H["redirect"]), redirect_out=need(3, S[3]["c"], H["redirect"]),
              rotor2_in=need(3, S[3]["w"], H["rotor2"]), rotor2_out=need(4, S[4]["w"], H["rotor2"]))
avail = dict(rotor1=i1["w"], redirect=id_["w"], rotor2=i2["w"])
if abs(nz_throat_meas-R["nozzle_throat_width_mm"]) > 0.02: warns.append(f"nozzle throat {nz_throat_meas:.3f} vs target {R['nozzle_throat_width_mm']:.3f}")
for nm, key, av in [("rotor1_out", "rotor1", avail["rotor1"]), ("redirect_out", "redirect", avail["redirect"]),
                    ("rotor2_out", "rotor2", avail["rotor2"]), ("rotor1_in", "rotor1", avail["rotor1"]),
                    ("redirect_in", "redirect", avail["redirect"]), ("rotor2_in", "rotor2", avail["rotor2"])]:
    if need_w[nm] > av*1.02: warns.append(f"{nm}: continuity needs {need_w[nm]:.2f} mm, bucket passage is {av:.2f} mm at height {H[key]:.2f} mm")
if abs(R["rotor2_incidence_deg"]) > 5: warns.append(f"Rotor 2 incidence {R['rotor2_incidence_deg']:.1f} deg vs rotor-1 metal angle: flow will not follow; work in mean-line is optimistic")
if H["rotor1"] < R["rotor1_height_needed_at_exit_mm"]*0.98: warns.append(f"Rotor 1 exit needs {R['rotor1_height_needed_at_exit_mm']:.1f} mm height, kept at {H['rotor1']:.1f} mm")
if S[4]["M"] < 1 and False: pass
for wmsg in warns: print("WARNING:", wmsg)

design = dict(
    matched_rotor2=MATCHED, n_blades_per_row=NB, pitch_mm_at_mean_radius=PITCH, D_mean_mm=ML.D_MEAN*1e3, D_tip_mm=ML.D_TIP*1e3,
    nozzle_type="converging-diverging passage (real geometric throat + diverging section), exit cut by vertical plane at x=chord",
    axial_chord_mm=dict(nozzle=CX_N, rotor1=CX_B, redirect=CX_B, rotor2=CX_B), axial_gap_mm=GAP, outlet_annulus_length_mm=L_OUT,
    x_start_mm=dict(nozzle=x_nz, rotor1=x_r1, redirect=x_rd, rotor2=x_r2, outlet=x_out0), x_end_outlet_mm=x_out1,
    heights_mm=H, hub_dia_mm=R["row_hub_dia_mm"],
    metal_angles_deg=dict(nozzle_in=0.0, nozzle_exit=ML.ALPHA1, rotor1_in=b1, rotor1_out=-b1, redirect_in=al2, redirect_out=-al2,
                          rotor2_in=b2, rotor2_out=-b2),
    nozzle=dict(throat_width_target_mm=R["nozzle_throat_width_mm"], throat_width_measured_mm=nz_throat_meas, exit_opening_mm=we_param,
                area_ratio_exit_over_throat=we_param/R["nozzle_throat_width_mm"], throat_x_mm=CX_N*0.5, divergence="smoothstep, mean half-angle ~%.1f deg" % np.degrees(np.arctan(0.5*(we_param-wt_param)/(0.5*CX_N)))),
    bucket=dict(rotor=dict(i1, passage_arc_gap_range_mm=g1, flat_edge_vertical_mm=i1["y0"]),
                redirect=dict(id_, passage_arc_gap_range_mm=gd), rotor2=dict(i2, passage_arc_gap_range_mm=g2)),
    throat_min_distance_mm={k: v[0] for k, v in thr.items()}, continuity_needed_passage_width_mm=need_w, available_passage_width_mm=avail,
    checks=chk, warnings=warns, meanline_summary={k: R[k] for k in ["mdot", "W_total", "power_kW", "eta_ts", "rotor2_incidence_deg", "U_over_c1"]},
    csv_frame="common x axial (x=0 nozzle LE); y local to each row (blade periodic by pitch); mean radius section, unwrapped")
json.dump(design, open(os.path.join(OUT, "design.json"), "w"), indent=1, default=float)

# ---------------- figure ----------------
CN, CR, CD, CO = "#3b6ea5", "#d9822b", "#8a6bb5", "#4a9a5b"
bot = -PITCH-1; top = 2*PITCH+max(G[k][:, 1].max() for k in G)+0.5
fig, ax = plt.subplots(figsize=(13, 13), dpi=100, facecolor="white")
for k, c in [("nozzle", CN), ("rotor1", CR), ("redirect", CD), ("rotor2", CR)]:
    for j in (-1, 0, 1): ax.fill(G[k][:, 0], G[k][:, 1]+j*PITCH, fc=c, ec="k", lw=0.6, zorder=3)
ax.add_patch(plt.Rectangle((x_out0, bot), L_OUT, top-bot, fc="#e8e8e8", ec="gray", ls="--", hatch="//", alpha=0.5, zorder=1))
xs = {0: -1.0, 1: CX_N+GAP/2, 2: x_r1+CX_B+GAP/2, 3: x_rd+CX_B+GAP/2, 4: x_r2+CX_B+GAP/2, 5: x_out1}
for i, x in xs.items():
    ax.plot([x, x], [bot, top+1], "k--", lw=0.8, zorder=1)
    ax.text(x, top+1.3, f"st {i}", ha="center", va="bottom", fontsize=13, weight="bold")
sc = 0.012
ya, yr = top+23, top+7
def arr(x, y, c, ang, col):
    a = np.radians(ang)
    ax.annotate("", (x+sc*c*np.cos(a), y+sc*c*np.sin(a)), (x, y), arrowprops=dict(arrowstyle="-|>", lw=2.2, color=col), zorder=6)
ax.annotate("", (xs[0]+6, 1.5), (xs[0], 1.5), arrowprops=dict(arrowstyle="-|>", lw=2.2, color="k"))
ax.text(xs[0]+0.2, 2.2, "axial inlet", fontsize=9)
ax.text(-7.5, ya+3, "ABSOLUTE velocity c", color="darkblue", fontsize=10, weight="bold")
ax.text(-7.5, yr+3.5, "RELATIVE velocity w", color="#b35c00", fontsize=10, weight="bold")
for i in (1, 2, 3, 4):
    s = S[i]; x = xs[i]
    arr(x, ya, s["c"], s["alpha"], "darkblue"); arr(x, yr, s["w"], s["beta"], "#b35c00")
    ax.text(x+1.5, ya+8, f"c{i}={s['c']:.0f} m/s\nM={s['M']:.2f}\nα={s['alpha']:.1f}°", ha="center", va="bottom", fontsize=8.5, color="darkblue")
    ax.text(x+1.5, yr+6.5, f"w{i}={s['w']:.0f} m/s\nMrel={s['Mrel']:.2f}\nβ={s['beta']:.1f}°", ha="center", va="bottom", fontsize=8.5, color="#b35c00")
for nm, xc in [("R1", x_r1+CX_B/2), ("R2", x_r2+CX_B/2)]:
    ax.annotate("", (xc, top-1), (xc, top-8), arrowprops=dict(arrowstyle="-|>", lw=3, color="k"), zorder=6)
    ax.text(xc+0.5, top-4.5, f"U =\n{ML.U:.1f}\nm/s", va="center", fontsize=9, zorder=6)
lab = [("Inlet nozzle\n(fixed)", CX_N/2, CN, 0), ("Rotor 1\n(moves)", x_r1+CX_B/2, CR, 5), ("Redirect stator\n(fixed)", x_rd+CX_B/2, CD, 0),
       ("Rotor 2 (moves,\nsame blade as rotor 1)", x_r2+CX_B/2, CR, 5), ("Outlet annulus", (x_out0+x_out1)/2, "gray", 0)]
for t, x, c, dy in lab: ax.text(x, bot-4.5-dy, t, ha="center", va="top", fontsize=10.5, color=c, weight="bold")
d, pa, pb = thr["nozzle"]
ax.plot([pa[0], pb[0]], [pa[1], pb[1]], color="red", lw=3, zorder=5)
ax.annotate(f"nozzle throat {d:.2f} mm\n(exit opening {we_param:.2f} mm)", pa, xytext=(-7.5, 21), fontsize=9, color="red", arrowprops=dict(arrowstyle="-", color="red"), bbox=dict(fc="w", ec="red", pad=1), zorder=8)
ax.text(x_out0+L_OUT/2, (top+bot)/2, f"unbladed annular exhaust\n15 mm, exit p = 14.7 psia\nc4={S[4]['c']:.0f} m/s, M={S[4]['M']:.2f}\nswirl cy={S[4]['cy']:.0f} m/s", ha="center", va="center", fontsize=9, bbox=dict(fc="w", ec="gray"), zorder=4)
ax.set_aspect("equal"); ax.set_xlim(-8, x_out1+2); ax.set_ylim(bot-14, ya+17)
ax.set_xlabel("x, axial [mm]"); ax.set_ylabel("y, tangential (rotor motion +y) [mm]")
ax.set_title("Curtis impulse turbine, mean-radius section (24 blades/row)" + ("  [matched rotor 2]" if MATCHED else ""), fontsize=14)
ax.grid(alpha=0.2); fig.tight_layout(); fig.savefig(os.path.join(OUT, "cascade.png"), dpi=100, facecolor="white")
print(json.dumps({k: design[k] for k in ["nozzle", "throat_min_distance_mm", "continuity_needed_passage_width_mm", "available_passage_width_mm", "metal_angles_deg", "heights_mm"]}, indent=1, default=float))
print({k: (v["n_pts"], round(v["min_segment_mm"], 3)) for k, v in chk.items()})
