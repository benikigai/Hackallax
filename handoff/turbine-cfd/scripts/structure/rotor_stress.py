#!/usr/bin/env python3
"""Back-of-envelope structural check: PETG turbine rotor + carbon-fibre hoop ring.
Closed-form only (rotating disc, thin ring, radial bars).  SI inside, MPa/mm/um out.

DERIVATION OF THE WRAP COMPATIBILITY EQUATION (all linear in p)
  Unknown p = smeared contact pressure between ring (inner radius rt) and blade tips.
  Force per blade tip  P = p*2*pi*rt*w/N   (compressive on blade when p>0).
  (a) PETG assembly tip radial displacement
        u_tip(p) = u_rim(omega, q) + d_blade(omega, P) - alpha*dT*rt
      * rim traction on the disc q = q0 - p*rt/b  (q0 = N*m_b*omega^2*r_cg/(2 pi b w),
        ring pressure p over radius rt carried down through the blades onto radius b)
      * u_rim from the rotating-disc solution (Lame + (3+nu)/8 rho w^2 r^2 terms)
      * blade as radial bar b..rt, axial force N(r) = rho*A*w^2*(rt^2-r^2)/2 - P:
          d_blade = rho*w^2/E * [rt^2*h/2 - (rt^3-b^3)/6] - P*h/(E*A)
      * -alpha*dT*rt : free contraction of PETG (uniform dT => no thermal stress in the disc)
  (b) ring (thin, mean radius rm, thickness t, inner radius rt):
        sigma_h = rho_c*w^2*rm^2 + p*rt/t ,   u_ring = rm*sigma_h/E_c   (CTE = 0)
  Compatibility u_tip(p) = u_ring(p).  Writing u_tip = u_tip0 - sT*p, u_ring = u_ring0 + sR*p
        p = (u_tip0 - u_ring0)/(sT + sR)
  (sT, sR >0 are found exactly by evaluating the linear functions at p=0 and p=1 Pa.)
  p<0 => ring lifts off: unbonded p=0 and gap = u_ring0 - u_tip0.  Bonded: use signed p
  (tension on blades, ring in hoop compression).  Ring assumed line-to-line (zero preload) at 293 K.
"""
import json, os, csv
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
CSV = "/home/labyoga0/src/reaction-turbine-mvp/geometry/out/rotor.csv"

# ---------------- geometry (mm) ----------------
B_DISC = 20.4e-3; H_BLADE = 5.0e-3; RT = B_DISC + H_BLADE   # 25.4 mm
N_BLADES = 23; W = 7.0e-3
BORES = [0.0, 3.0e-3, 4.0e-3]; RING_T = [0.5e-3, 1.0e-3, 2.0e-3]
RPMS = list(range(40000, 120001, 10000)); RPM_HEAD = 60000
DTS = [0.0, 43.0, 90.0]
F_TAN = 10.0; F_AX = 1.0; L_GAS = 2.5e-3          # gas load per blade at mid-height
# ---------------- materials (ASSUMPTIONS) ----------------
RHO_P = 1270.0; E_P = 2.1e9; NU = 0.38; ALPHA = 68e-6
ALLOW = {"yield_solid_50": 50e6, "print_inplane_40": 40e6, "print_across_25": 25e6}
RHO_C = 1550.0; E_C = 110e9; ALLOW_C = {"good_wind_1200": 1200e6, "hand_layup_600": 600e6}

# ---------------- blade section from CSV ----------------
def section_props():
    d = np.loadtxt(CSV, delimiter=",", skiprows=1) * 1e-3
    if np.hypot(*(d[0] - d[-1])) > 1e-12: d = np.vstack([d, d[0]])
    x, y = d[:, 0], d[:, 1]
    cr = x[:-1] * y[1:] - x[1:] * y[:-1]
    A = cr.sum() / 2
    if A < 0: d = d[::-1]; x, y = d[:, 0], d[:, 1]; cr = x[:-1]*y[1:] - x[1:]*y[:-1]; A = -A
    cx = ((x[:-1] + x[1:]) * cr).sum() / (6 * A); cy = ((y[:-1] + y[1:]) * cr).sum() / (6 * A)
    Ixx = ((y[:-1]**2 + y[:-1]*y[1:] + y[1:]**2) * cr).sum() / 12
    Iyy = ((x[:-1]**2 + x[:-1]*x[1:] + x[1:]**2) * cr).sum() / 12
    Ixy = ((x[:-1]*y[1:] + 2*x[:-1]*y[:-1] + 2*x[1:]*y[1:] + x[1:]*y[:-1]) * cr).sum() / 24
    Ixx -= A*cy**2; Iyy -= A*cx**2; Ixy -= A*cx*cy          # about centroid
    th = 0.5 * np.arctan2(-2*Ixy, Ixx - Iyy)
    I1 = (Ixx+Iyy)/2 + np.hypot((Ixx-Iyy)/2, Ixy); I2 = (Ixx+Iyy)/2 - np.hypot((Ixx-Iyy)/2, Ixy)
    return dict(A=A, cx=cx, cy=cy, Ixx=Ixx, Iyy=Iyy, Ixy=Ixy, I1=I1, I2=I2,
                theta_deg=np.degrees(th), vx=x - cx, vy=y - cy)
SEC = section_props()
A_B = SEC["A"]; M_BLADE = RHO_P * A_B * H_BLADE
R_CG = (RT**3 - B_DISC**3) / (3 * (RT**2 - B_DISC**2) / 2) * 0 + (RT + B_DISC) / 2  # constant section -> mid-height

def blade_cf(om):   # total centrifugal force of one blade
    return RHO_P * A_B * om**2 * (RT**2 - B_DISC**2) / 2
def q0(om):         # smeared rim traction from blades
    return N_BLADES * blade_cf(om) / (2*np.pi*B_DISC*W)

# ---------------- rotating disc ----------------
def disc_AB(a, om, q):
    k = RHO_P*om**2; c1 = (3+NU)/8
    if a <= 0: return q + c1*k*B_DISC**2, 0.0
    B = (q + c1*k*(B_DISC**2 - a**2)) / (1/a**2 - 1/B_DISC**2)
    return B/a**2 + c1*k*a**2, B
def disc_stress(a, om, q, r):
    A, B = disc_AB(a, om, q); k = RHO_P*om**2
    sr = A - B/r**2 - (3+NU)/8*k*r**2
    st = A + B/r**2 - (1+3*NU)/8*k*r**2
    return sr, st
def u_rim(a, om, q):
    sr, st = disc_stress(a, om, q, B_DISC)
    return B_DISC*(st - NU*sr)/E_P
def vm2d(sr, st): return np.sqrt(sr**2 - sr*st + st**2)

def disc_summary(a, om, q, n=201):
    r = np.linspace(max(a, 1e-6), B_DISC, n)
    sr, st = disc_stress(a, om, q, r); vm = vm2d(sr, st)
    i = int(np.argmax(vm)); j = int(np.argmax(np.abs(st)))
    return dict(r_mm=(r*1e3).tolist(), sigma_r_MPa=(sr/1e6).tolist(), sigma_theta_MPa=(st/1e6).tolist(),
                vm_MPa=(vm/1e6).tolist(), peak_vm_MPa=vm[i]/1e6, peak_vm_r_mm=r[i]*1e3,
                peak_hoop_MPa=st[j]/1e6, peak_hoop_r_mm=r[j]*1e3,
                peak_hoop_loc=("bore" if a > 0 and j == 0 else ("centre" if a <= 0 and j == 0 else ("rim" if j == n-1 else "r=%.1f mm" % (r[j]*1e3)))),
                peak_vm_loc=("bore" if a > 0 and i == 0 else ("centre" if a <= 0 and i == 0 else ("rim" if i == n-1 else "r=%.1f mm" % (r[i]*1e3)))))

# ---------------- blade root / along height ----------------
def blade_stress(om, P):
    """P = ring force per blade (compressive, N, signed).  Returns worst tension/compression over
    section vertices and heights z (0 root..h); bending only below mid-height; sign of gas
    forces scanned (worst case)."""
    I = SEC; M = np.array([[I["Ixy"], I["Ixx"]], [I["Iyy"], I["Ixy"]]])
    best_t, best_c = -1e30, 1e30; loc_t = loc_c = None
    for z in np.linspace(0, H_BLADE, 26):
        r_z = B_DISC + z
        N = RHO_P*A_B*om**2*(RT**2 - r_z**2)/2 - P       # axial (tension +)
        arm = max(L_GAS - z, 0.0)
        for s1 in (1, -1):
            for s2 in (1, -1):
                a_, b_ = np.linalg.solve(M, [s1*F_TAN*arm, s2*F_AX*arm])
                s = N/A_B + a_*I["vx"] + b_*I["vy"]
                if s.max() > best_t: best_t, loc_t = s.max(), z
                if s.min() < best_c: best_c, loc_c = s.min(), z
    # components at root for reporting
    Nroot = RHO_P*A_B*om**2*(RT**2 - B_DISC**2)/2 - P
    bend = 1e30
    mx = 0
    for s1 in (1, -1):
        for s2 in (1, -1):
            a_, b_ = np.linalg.solve(M, [s1*F_TAN*L_GAS, s2*F_AX*L_GAS])
            mx = max(mx, np.abs(a_*I["vx"] + b_*I["vy"]).max())
    return dict(direct_root_MPa=Nroot/A_B/1e6, bending_root_max_MPa=mx/1e6,
                max_tension_MPa=best_t/1e6, max_tension_z_mm=loc_t*1e3,
                max_compression_MPa=best_c/1e6, max_compression_z_mm=loc_c*1e3,
                peak_abs_MPa=max(best_t, -best_c)/1e6)

# ---------------- blade bar elongation ----------------
def d_blade(om, P):
    return RHO_P*om**2/E_P*(RT**2*H_BLADE/2 - (RT**3 - B_DISC**3)/6) - P*H_BLADE/(E_P*A_B)

def sfs(stress_pa, allow):
    return {k: (v/stress_pa if stress_pa > 0 else float("inf")) for k, v in allow.items()}

# ---------------- one case ----------------
def evaluate(bore, t, rpm, dT=0.0, bonded=False):
    om = rpm*2*np.pi/60; Q0 = q0(om)
    res = dict(bore_mm=bore*1e3, ring_t_mm=(t*1e3 if t else 0), rpm=rpm, dT=dT, bonded=bonded)
    P0 = 0.0
    uF = u_rim(bore, om, Q0) + d_blade(om, 0.0)               # free tip radius growth (no ring, no dT)
    res["rim_growth_um"] = u_rim(bore, om, Q0)*1e6; res["tip_growth_um_free"] = uF*1e6
    p = 0.0
    if t:
        rm = RT + t/2
        def utip(pp):
            P = pp*2*np.pi*RT*W/N_BLADES
            return u_rim(bore, om, Q0 - pp*RT/B_DISC) + d_blade(om, P) - ALPHA*dT*RT
        def uring(pp): return rm*(RHO_C*om**2*rm**2 + pp*RT/t)/E_C
        u0t, u0r = utip(0.0), uring(0.0)
        sT = -(utip(1.0) - u0t); sR = uring(1.0) - u0r
        p_sol = (u0t - u0r)/(sT + sR)
        res.update(p_solved_MPa=p_sol/1e6, gap_um=max(u0r - u0t, 0)*1e6,
                   ring_free_growth_um=u0r*1e6, tip_thermal_contraction_um=ALPHA*dT*RT*1e6)
        p = p_sol if (p_sol >= 0 or bonded) else 0.0
        res["contact"] = "contact" if p_sol >= 0 else ("bonded_in_tension" if bonded else "gap_open")
        sig_h = RHO_C*om**2*rm**2 + p*RT/t
        res["ring_hoop_MPa"] = sig_h/1e6
        res["ring_SF"] = {k: (v/sig_h if sig_h > 0 else None) for k, v in ALLOW_C.items()}
        res["ring_note"] = "hoop compressive: buckling/wrinkling not checked" if sig_h < 0 else ""
    P = p*2*np.pi*RT*W/N_BLADES
    res["contact_pressure_MPa"] = p/1e6; res["force_per_blade_N"] = P
    res["interface_stress_MPa"] = -P/A_B/1e6    # tension +  (P/A_tip), tip area ~ section area
    q = Q0 - p*RT/B_DISC
    res["rim_traction_MPa"] = q/1e6
    ds = disc_summary(bore, om, q); res["disc"] = ds
    bl = blade_stress(om, P); res["blade"] = bl
    res["tip_radius_growth_um"] = (u_rim(bore, om, q) + d_blade(om, P) - ALPHA*dT*RT)*1e6
    res["rim_growth_um"] = u_rim(bore, om, q)*1e6
    peak = max(ds["peak_vm_MPa"], bl["peak_abs_MPa"])
    res["peak_PETG_MPa"] = peak
    res["peak_PETG_where"] = ("disc VM @ " + ds["peak_vm_loc"]) if ds["peak_vm_MPa"] >= bl["peak_abs_MPa"] else "blade (root/tip section)"
    res["SF_disc"] = sfs(ds["peak_vm_MPa"]*1e6, ALLOW)
    res["SF_blade"] = sfs(bl["peak_abs_MPa"]*1e6, ALLOW)
    res["SF_PETG"] = sfs(peak*1e6, ALLOW)
    res["SF_governing_lowest_of_three"] = min(res["SF_PETG"].values())
    return res

def energy(bore, t, rpm):
    om = rpm*2*np.pi/60
    Id = 0.5*RHO_P*np.pi*(B_DISC**2 - bore**2)*W*(B_DISC**2 + bore**2)
    Ib = N_BLADES*RHO_P*A_B*(RT**3 - B_DISC**3)/3
    Ir = 0
    if t:
        ro = RT + t; Ir = 0.5*RHO_C*np.pi*(ro**2 - RT**2)*W*(ro**2 + RT**2)
    return dict(disc_J=0.5*Id*om**2, blades_J=0.5*Ib*om**2, ring_J=0.5*Ir*om**2, total_J=0.5*(Id+Ib+Ir)*om**2)

# ---------------- main ----------------
def key(b, t, rpm, dT, bonded=False): return "bore%g_ring%g_rpm%d_dT%g%s" % (b*1e3, (t*1e3 if t else 0), rpm, dT, "_bonded" if bonded else "")

def main():
    cases = {}
    for b in BORES:
        for t in [None] + RING_T:
            for rpm in RPMS:
                for dT in (DTS if t else [0.0]):
                    r = evaluate(b, t, rpm, dT); 
                    if rpm != RPM_HEAD or dT != 0: r["disc"] = {k: v for k, v in r["disc"].items() if not isinstance(v, list)}
                    cases[key(b, t, rpm, dT)] = r
                    if t and r["p_solved_MPa"] < 0:
                        rb = evaluate(b, t, rpm, dT, bonded=True); rb["disc"] = {k: v for k, v in rb["disc"].items() if not isinstance(v, list)}
                        cases[key(b, t, rpm, dT, True)] = rb
    # liftoff rpm (contact starts) per thermal case
    lift = {}
    for b in BORES:
        for t in RING_T:
            for dT in DTS:
                lo, hi = 1000, 400000
                f = lambda rp: evaluate(b, t, rp, dT)["p_solved_MPa"]
                if f(lo) >= 0: lift[key(b, t, 0, dT)] = 0; continue
                if f(hi) < 0: lift[key(b, t, 0, dT)] = None; continue
                for _ in range(50):
                    mid = 0.5*(lo+hi); lo, hi = (mid, hi) if f(mid) < 0 else (lo, mid)
                lift[key(b, t, 0, dT)] = hi
    en = {("bore%g_ring%g" % (b*1e3, (t*1e3 if t else 0))): energy(b, t, RPM_HEAD) for b in BORES for t in [None]+RING_T}
    sec = {k: float(v) for k, v in SEC.items() if not isinstance(v, np.ndarray)}
    with open(os.path.join(OUT, "stress.json"), "w") as f:
        json.dump(dict(section=sec, blade_mass_g=M_BLADE*1e3, r_cg_mm=R_CG*1e3, cases=cases,
                       liftoff_rpm=lift, energy_60k=en), f, indent=1, default=float)

    # ------------- sanity -------------
    om = RPM_HEAD*2*np.pi/60
    print("Section: A=%.3f mm2, Ixx=%.3f Iyy=%.3f Ixy=%.3f mm4, I1=%.3f I2=%.3f theta=%.1f deg" % (
        A_B*1e6, SEC["Ixx"]*1e12, SEC["Iyy"]*1e12, SEC["Ixy"]*1e12, SEC["I1"]*1e12, SEC["I2"]*1e12, SEC["theta_deg"]))
    print("Sanity ring rho*v^2 PETG r=25.4mm 60krpm: %.2f MPa (expect ~32)" % (RHO_P*(om*RT)**2/1e6))
    s0 = disc_stress(0, om, 0.0, 1e-9)[1]
    print("Sanity solid disc centre (q=0): %.3f MPa vs (3+nu)/8*rho*(om*b)^2 = %.3f MPa" % (s0/1e6, (3+NU)/8*RHO_P*(om*B_DISC)**2/1e6))
    print("q0 at 60k = %.2f MPa, blade mass %.4f g" % (q0(om)/1e6, M_BLADE*1e3))

    # ------------- summary md -------------
    H = lambda b, t, dT=0.0, bonded=False, rpm=RPM_HEAD: cases[key(b, t, rpm, dT, bonded)]
    L = []; w = L.append
    w("# Rotor structural back-of-envelope (closed-form, no FEA)\n")
    w("## Assumptions (not measured values)\n")
    w("| Item | Value |\n|---|---|")
    for r_ in [("PETG density / E / nu", "1270 kg/m3 / 2.1 GPa / 0.38"), ("PETG allowables", "50 MPa solid/moulded yield; 40 MPa printed in-plane; 25 MPa printed across layers (applied to |stress|, compression treated same)"),
               ("PETG CTE", "68e-6 /K"), ("CF/epoxy ring", "1550 kg/m3; hoop E 110 GPa; hoop strength 1200 MPa (good wind) / 600 MPa (hand layup); hoop CTE 0"),
               ("Geometry", "disc R 20.4 mm, t 7 mm; 23 blades 5 mm tall (tip R 25.4 mm), section A=%.2f mm2 (CSV), constant; bore 0/3/4 mm; ring ID 25.4 mm, width 7 mm, t 0.5/1/2 mm" % (A_B*1e6)),
               ("Blade mass / r_cg", "%.4f g / %.1f mm" % (M_BLADE*1e3, R_CG*1e3)),
               ("Gas load / blade", "10 N tangential + 1 N axial at 2.5 mm above root; gas-force signs scanned for worst case"),
               ("Ring fit", "line-to-line at 293 K (zero preload); thin-ring model at mean radius; ring does not touch disc rim between blades"),
               ("Thermal", "uniform dT on PETG only (43 K, 90 K), no modulus change; ring CTE 0; PETG tip radius contracts freely")]:
        w("| %s | %s |" % r_)
    w("\nBlade section (CSV, centroidal): A=%.3f mm2, Ixx=%.3f, Iyy=%.3f, Ixy=%.3f mm4; principal I1=%.3f, I2=%.3f mm4 at %.1f deg." % (
        A_B*1e6, SEC["Ixx"]*1e12, SEC["Iyy"]*1e12, SEC["Ixy"]*1e12, SEC["I1"]*1e12, SEC["I2"]*1e12, SEC["theta_deg"]))
    w("\nSanity: free PETG ring rho v^2 at 25.4 mm, 60k rpm = %.1f MPa; solid-disc centre (no blades) = %.2f MPa = (3+nu)/8 rho (omega r)^2 = %.2f MPa. Blade rim traction q0 = %.2f MPa.\n" % (
        RHO_P*(om*RT)**2/1e6, s0/1e6, (3+NU)/8*RHO_P*(om*B_DISC)**2/1e6, q0(om)/1e6))
    w("## Headline at 60,000 rpm (293 K, no thermal)\n")
    w("| Case | Peak hoop (disc) MPa @ | Peak VM disc MPa | Blade peak MPa (direct+bend) | Governing PETG peak MPa, where | SF 50 / 40 / 25 MPa | Ring hoop MPa | Ring SF 1200 / 600 | p MPa | Rim growth um | Tip growth um |")
    w("|---|---|---|---|---|---|---|---|---|---|---|")
    for b in (0.0, 3e-3):
        for t in (None, 1e-3):
            c = H(b, t); d = c["disc"]
            sf = c["SF_PETG"]
            w("| %s, bore %g mm | %.2f @ %s | %.2f | %.2f (root dir %.2f, bend %.2f) | %.2f, %s | %.2f / %.2f / %.2f | %s | %s | %.2f | %.1f | %.1f |" % (
                "unwrapped" if not t else "1.0 mm wrap", b*1e3, d["peak_hoop_MPa"], d["peak_hoop_loc"], d["peak_vm_MPa"], c["blade"]["peak_abs_MPa"],
                c["blade"]["direct_root_MPa"], c["blade"]["bending_root_max_MPa"], c["peak_PETG_MPa"], c["peak_PETG_where"],
                sf["yield_solid_50"], sf["print_inplane_40"], sf["print_across_25"],
                "%.1f" % c["ring_hoop_MPa"] if t else "-", ("%.1f / %.1f" % (c["ring_SF"]["good_wind_1200"], c["ring_SF"]["hand_layup_600"])) if t else "-",
                c["contact_pressure_MPa"], c["rim_growth_um"], c["tip_radius_growth_um"]))
    w("\nAll wrapped cases at 60k (bore, ring t: p MPa, ring hoop MPa, ring SF 1200/600, blade min stress MPa, peak PETG MPa, lowest SF):\n")
    w("| bore | ring t | p MPa | ring hoop | ring SF 1200 / 600 | blade compression MPa | peak PETG MPa | lowest SF (25 MPa) |\n|---|---|---|---|---|---|---|---|")
    for b in BORES:
        for t in RING_T:
            c = H(b, t)
            w("| %g | %g | %.2f | %.1f | %.1f / %.1f | %.2f | %.2f | %.2f |" % (b*1e3, t*1e3, c["contact_pressure_MPa"], c["ring_hoop_MPa"], c["ring_SF"]["good_wind_1200"], c["ring_SF"]["hand_layup_600"],
                                                          c["blade"]["max_compression_MPa"], c["peak_PETG_MPa"], c["SF_governing_lowest_of_three"]))
    w("\n## Thermal (cold running; ring CTE 0, PETG contracts) at 60,000 rpm\n")
    w("Gap = ring ID minus blade-tip radius (positive means ring loose). 'Bonded' = signed p with ring glued to blade tips; blade tension and interface stress (P/A_tip) are what the bond must carry.\n")
    w("| bore | ring t | dT K | gap um | p (unbonded) MPa | contact starts above rpm | bonded: blade max tension MPa | bonded: interface stress MPa | bonded: ring hoop MPa | bonded: lowest PETG SF (25 MPa) |\n|---|---|---|---|---|---|---|---|---|---|")
    for b in BORES:
        for t in RING_T:
            for dT in (43.0, 90.0):
                c = H(b, t, dT); lf = lift[key(b, t, 0, dT)]
                if c["p_solved_MPa"] < 0:
                    cb = H(b, t, dT, True)
                    w("| %g | %g | %g | %.0f | 0 (gap) | %s | %.1f | %.1f | %.0f | %.2f |" % (b*1e3, t*1e3, dT, c["gap_um"], ("%.0f" % lf) if lf else ">4e5",
                        cb["blade"]["max_tension_MPa"], cb["interface_stress_MPa"], cb["ring_hoop_MPa"], cb["SF_governing_lowest_of_three"]))
                else:
                    w("| %g | %g | %g | none | %.2f (still loaded) | - | - | - | %.1f | %.2f |" % (b*1e3, t*1e3, dT, c["contact_pressure_MPa"], c["ring_hoop_MPa"], c["SF_governing_lowest_of_three"]))
    e = en["bore3_ring1"]
    w("\n## Energy at 60,000 rpm (bore 3 mm, 1.0 mm ring)\n")
    w("KE = %.0f J total (disc %.0f, blades %.0f, ring %.0f)." % (e["total_J"], e["disc_J"], e["blades_J"], e["ring_J"]))
    w("\n## Governing (lowest of the three PETG allowables, i.e. the 25 MPa across-layer value) SF vs rpm; in brackets the 40 MPa in-plane SF\n")
    w("Wrapped = 1.0 mm ring, line-to-line at 293 K, no thermal. Bore 3 mm.\n")
    w("| rpm | unwrapped | 1.0 mm wrap |\n|---|---|---|")
    for rpm in RPMS:
        u = H(3e-3, None, rpm=rpm); v = H(3e-3, 1e-3, rpm=rpm)
        w("| %d | %.2f (%.2f) | %.2f (%.2f) |" % (rpm, u["SF_governing_lowest_of_three"], u["SF_PETG"]["print_inplane_40"], v["SF_governing_lowest_of_three"], v["SF_PETG"]["print_inplane_40"]))
    w("\nRing SF (1200/600 MPa) vs rpm, 1.0 mm ring, bore 3 mm:\n")
    w("| rpm | p MPa | ring hoop MPa | SF 1200 | SF 600 |\n|---|---|---|---|---|")
    for rpm in RPMS:
        v = H(3e-3, 1e-3, rpm=rpm)
        w("| %d | %.2f | %.1f | %.1f | %.1f |" % (rpm, v["contact_pressure_MPa"], v["ring_hoop_MPa"], v["ring_SF"]["good_wind_1200"], v["ring_SF"]["hand_layup_600"]))
    with open(os.path.join(OUT, "stress_summary.md"), "w") as f: f.write("\n".join(L) + "\n")

    # ------------- plot -------------
    rp = np.arange(40000, 120001, 2000)
    fig, axs = plt.subplots(1, 2, figsize=(14, 9), dpi=100, facecolor="white", sharey=True)
    cols = {0.0: "#1b6ca8", 3e-3: "#d2691e", 4e-3: "#2e8b57"}
    for ax, (ak, title) in zip(axs, [("print_inplane_40", "vs 40 MPa (printed, in-plane)"), ("print_across_25", "vs 25 MPa (printed, across layers)")]):
        for b in BORES:
            for t, ls in ((None, "-"), (1e-3, "--")):
                sf = [evaluate(b, t, int(r_))["SF_PETG"][ak] for r_ in rp]
                ax.plot(rp/1e3, sf, ls, color=cols[b], lw=2.4, label="%s, bore %g mm" % ("unwrapped" if not t else "1.0 mm CF wrap", b*1e3))
        ax.axhline(1, color="red", lw=2); ax.axhline(2, color="black", lw=1.6, ls=":")
        ax.text(41, 1.04, "SF = 1", color="red", fontsize=13); ax.text(41, 2.08, "SF = 2", fontsize=13)
        ax.set_yscale("log"); ax.set_xlabel("shaft speed, krpm", fontsize=14); ax.set_title("Governing PETG SF " + title, fontsize=15)
        ax.grid(True, which="both", alpha=.3); ax.tick_params(labelsize=13); ax.set_xlim(40, 120)
        ax.set_yticks([0.25, 0.5, 1, 2, 5, 10, 20]); ax.set_yticklabels(["0.25", "0.5", "1", "2", "5", "10", "20"])
    axs[0].set_ylabel("safety factor (log scale)", fontsize=14); axs[0].set_ylim(0.25, 25)
    axs[1].legend(fontsize=12, loc="upper right"); axs[0].text(41, 0.28, "bore 3 and 4 mm nearly coincide", fontsize=11)
    fig.tight_layout(); fig.savefig(os.path.join(OUT, "sf_vs_rpm.png"), facecolor="white")

if __name__ == "__main__":
    main()
