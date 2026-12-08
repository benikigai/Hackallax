#!/usr/bin/env python3
"""First-cut sizing for the Hackallax 30 s air-motor turbine (1D, no CFD).

Chain modelled, left to right:
  15 gal tank (200 psig start, 5 SCFM compressor top-up)
  -> regulator (120 psig set) -> 25 ft x 1/4" ID PU hose + couplers (Fanno flow, lumped K)
  -> 1/4" NPT inlet -> plenum -> N choked nozzles (total throat area A_n)
  -> impulse rotor (1 row, or 2-row Curtis) -> generator via gearbox.

Outputs: the nozzle throat area that maximises shaft power, the operating point (mdot, plenum
pressure, spouting velocity, RPM, U/c1, torque) and E_30. Writes cad/turbine/design.json, which
tools/make_turbine_cad.py reads. Every constant at the top is a knob; replace guesses with
measurements (hose-only blowdown video -> HOSE_FLD; dyno -> ETA_*).

    python3 tools/turbine_sizing.py
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

G, R, CP = 1.4, 287.0, 1005.0
PSI = 6894.76
P_AMB = 101325.0
T0 = 293.0

# ---- supply (organizer, Discord 12:25 PM Dec 5) -------------------------------------------------
P_TANK0_PSIG = 200.0
P_REG_PSIG = 110.0                 # organizer, confirmed to Ben 12:54 PM (Discord post said 120)
V_TANK = 15 * 3.785e-3              # m3
MDOT_COMP = 4.0 * 0.000578          # 5 SCFM @ 90 psi nameplate, less at 150-200 psi (GUESS)
N_POLY = 1.2                        # tank blowdown polytropic index (1.0 isothermal, 1.4 adiabatic)
# Calibration (organizer video IMG_3170, hose only, gauge read from stills): tank ~197 -> ~125 psig
# in ~18 s once the valve opened, i.e. 13-19 g/s depending on n. The model below gives ~16.6 g/s.
HOSE_D = 6.35e-3
HOSE_L = 25 * 0.3048
F_DARCY = 0.022                     # smooth PU, Re ~ 2e5
K_MINOR = 6.0                       # regulator outlet + 2 quick couplers + NPT fitting, lumped (GUESS)
HOSE_FLD = F_DARCY * HOSE_L / HOSE_D + K_MINOR

# ---- turbine ------------------------------------------------------------------------------------
ALPHA_DEG = 20.0                    # nozzle angle from wheel plane
PHI = 0.90                          # nozzle velocity coefficient (printed, converging only, underexpanded)
PSI_ROW = 0.80                      # blade velocity coefficient per row (small FDM blades)
CD = 0.85                           # nozzle discharge coefficient
R_MEAN = 16.0e-3                    # blade mean radius, m
RPM_MAX = 70000.0                   # burst-limited design speed (CF-wrapped PLA)
MECH_LOSS_W = 25.0                  # 2 degreased bearings + disc windage at 70k (GUESS)
GEAR_ETA = 0.90                     # two printed herringbone meshes at high pitch-line speed (GUESS)


def fanno_fld(m):
    """4fL*/D (Darcy fL*/D) from Mach m to choking."""
    return (1 - m * m) / (G * m * m) + (G + 1) / (2 * G) * math.log((G + 1) * m * m / (2 + (G - 1) * m * m))


def fanno_p_ratio(m):  # p / p*
    return (1 / m) * math.sqrt((G + 1) / (2 + (G - 1) * m * m))


def fanno_p0_ratio(m):  # p0 / p0*
    return (1 / m) * ((2 + (G - 1) * m * m) / (G + 1)) ** ((G + 1) / (2 * (G - 1)))


def hose_out(p01, m1):
    """Stagnation pressure at hose exit for inlet Mach m1 (None if the hose chokes first)."""
    f1 = fanno_fld(m1)
    f2 = f1 - HOSE_FLD
    if f2 < 0:
        return None
    lo, hi = m1, 1.0
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        lo, hi = (mid, hi) if fanno_fld(mid) > f2 else (lo, mid)
    m2 = 0.5 * (lo + hi)
    return p01 * fanno_p0_ratio(m2) / fanno_p0_ratio(m1)


def mdot_hose(p01, m1):
    a = HOSE_D ** 2 * math.pi / 4
    return p01 * a * math.sqrt(G / (R * T0)) * m1 * (1 + 0.2 * m1 * m1) ** -3


def mdot_nozzle(p0, a_n):
    pr = P_AMB / p0
    if pr <= 0.5283:
        flux = math.sqrt(G / (R * T0)) * (1 + 0.2) ** -3 * p0
    else:
        m = math.sqrt(5 * (pr ** (-1 / 3.5) - 1))
        flux = math.sqrt(G / (R * T0)) * m * (1 + 0.2 * m * m) ** -3 * p0
    return CD * a_n * flux


def operating_point(p01, a_n):
    """Match hose and nozzles: find hose inlet Mach where hose mdot = nozzle mdot at plenum p0."""
    lo, hi = 1e-4, 0.999
    while fanno_fld(hi) < HOSE_FLD:   # max inlet Mach before the hose itself chokes
        hi -= 1e-4
    for _ in range(80):
        m1 = 0.5 * (lo + hi)
        p02 = hose_out(p01, m1)
        if p02 is None or mdot_nozzle(p02, a_n) < mdot_hose(p01, m1):
            hi = m1
        else:
            lo = m1
    m1 = lo
    p02 = hose_out(p01, m1)
    return mdot_hose(p01, m1), p02


def eta_rim(u_c1, rows=1):
    """Rim (diagram) efficiency on c1^2/2 for symmetric impulse rows with loss coefficient PSI_ROW.
    Rows > 1 = velocity-compounded Curtis with an equal-loss redirect vane between rows."""
    a = math.radians(ALPHA_DEG)
    cu, cx = math.cos(a), math.sin(a)          # per unit c1
    work = 0.0
    for _ in range(rows):
        wu, wx = cu - u_c1, cx                 # relative inlet
        w = math.hypot(wu, wx) * PSI_ROW
        b = math.atan2(wx, wu)                 # symmetric blade: exit angle = inlet angle
        wu2, wx2 = -w * math.cos(b), w * math.sin(b)
        cu2 = wu2 + u_c1
        work += u_c1 * (cu - cu2)
        # redirect vane: flip swirl, apply loss
        c2 = math.hypot(cu2, wx2) * PSI_ROW
        ang = math.atan2(wx2, abs(cu2))
        cu, cx = c2 * math.cos(ang), c2 * math.sin(ang)
    return 2 * work


def triangles(c1, u, rows=1):
    a = math.radians(ALPHA_DEG)
    out, cu, cx = [], c1 * math.cos(a), c1 * math.sin(a)
    for i in range(rows):
        wu, wx = cu - u, cx
        b = math.degrees(math.atan2(wx, wu))
        w2 = math.hypot(wu, wx) * PSI_ROW
        wu2, wx2 = -w2 * math.cos(math.radians(b)), w2 * math.sin(math.radians(b))
        cu2 = wu2 + u
        out.append(dict(row=i + 1, c_in=round(math.hypot(cu, cx), 1), alpha_in_deg=round(math.degrees(math.atan2(cx, cu)), 1),
                        w_in=round(math.hypot(wu, wx), 1), beta_blade_deg=round(b, 1),
                        c_out=round(math.hypot(cu2, wx2), 1), swirl_out=round(cu2, 1)))
        c2 = math.hypot(cu2, wx2) * PSI_ROW
        ang = math.atan2(wx2, abs(cu2))
        out[-1]["redirect_vane_in_deg"] = round(math.degrees(ang), 1)
        cu, cx = c2 * math.cos(ang), c2 * math.sin(ang)
    return out


def shaft_power(mdot, p02, rpm, rows):
    dh = CP * T0 * (1 - (P_AMB / p02) ** (0.4 / 1.4))
    c0 = math.sqrt(2 * dh)
    c1 = PHI * c0
    u = rpm * 2 * math.pi / 60 * R_MEAN
    p_rim = mdot * 0.5 * c1 * c1 * eta_rim(u / c1, rows)
    return max(p_rim - MECH_LOSS_W * (rpm / RPM_MAX) ** 2, 0.0), dict(dh_is=dh, c0=c0, c1=c1, u=u, u_c1=u / c1,
                                                                       p_isentropic=mdot * dh, p_rim=p_rim)


def blowdown(a_n, rpm, rows, dt=0.05, t_end=30.0):
    """Polytropic tank + compressor top-up; regulator passes tank temperature through (isenthalpic)."""
    global T0
    t_ref = 293.0
    p_t = P_TANK0_PSIG * PSI + P_AMB
    m_tank = p_t * V_TANK / (R * t_ref)
    m0, p0_ = m_tank, p_t
    e, p_peak, log = 0.0, 0.0, []
    for k in range(int(t_end / dt)):
        p_t = p0_ * (m_tank / m0) ** N_POLY
        T0 = t_ref * (p_t / p0_) ** ((N_POLY - 1) / N_POLY)
        p_reg = min(P_REG_PSIG * PSI + P_AMB, p_t)
        mdot, p02 = operating_point(p_reg, a_n)
        p, _ = shaft_power(mdot, p02, rpm, rows)
        p *= GEAR_ETA
        e += p * dt
        p_peak = max(p_peak, p)
        m_tank += (MDOT_COMP - mdot) * dt
        if k % 40 == 0:
            log.append((round(k * dt, 1), round((p_t - P_AMB) / PSI, 1), round(mdot * 1000, 2), round((p02 - P_AMB) / PSI, 1), round(p, 1)))
    T0 = t_ref
    return e, p_peak, log


VARIANTS = {
    "A_single_row_70k": dict(rows=1, rpm=70000.0, note="1 nozzle ring + rotor 1 + outlet vanes"),
    "B_curtis_2row_70k": dict(rows=2, rpm=70000.0, note="Ben's sketch: nozzles, rotor 1, redirect stator, rotor 2, outlet vanes"),
    "C_curtis_2row_45k": dict(rows=2, rpm=45000.0, note="same stack as B, geared/loaded to run at 45k for burst margin"),
}
GEN_RPM = 2000.0          # ASSUMED generator speed at best load; replace once the test-station generator is known
R_CF_OUTER = 21.5e-3      # outer radius of the CF wrap (burst metric)
PINION_PD = 12.0e-3       # 12T module-1 pinion pitch diameter


def run_variant(rows, rpm):
    best = None
    for d_mm in np.arange(1.4, 3.21, 0.1):
        a_n = 4 * math.pi * (d_mm * 1e-3) ** 2 / 4
        e30, pk, log = blowdown(a_n, rpm, rows, dt=0.1)
        if best is None or e30 > best[0]:
            best = (e30, pk, d_mm, a_n, log)
    e30, pk, d_mm, a_n, log = best
    p_reg = P_REG_PSIG * PSI + P_AMB
    mdot, p02 = operating_point(p_reg, a_n)
    p, info = shaft_power(mdot, p02, rpm, rows)
    curve = [(r, round(shaft_power(mdot, p02, r, rows)[0] * GEAR_ETA, 1)) for r in range(10000, 100001, 10000)]
    w = rpm * 2 * math.pi / 60
    return dict(rows=rows, rpm=rpm, nozzles=4, throat_d_mm=round(d_mm, 2), throat_area_mm2=round(a_n * 1e6, 2),
                mdot_g_s=round(mdot * 1e3, 2), scfm=round(mdot / 0.000578, 1), plenum_psig=round((p02 - P_AMB) / PSI, 1),
                spouting_c0_m_s=round(info["c0"], 1), c1_m_s=round(info["c1"], 1), u_mean_m_s=round(info["u"], 1),
                u_over_c1=round(info["u_c1"], 3), p_isentropic_W=round(info["p_isentropic"], 1),
                p_shaft_W=round(p, 1), peak_W=round(pk, 1), E30_J=round(e30), torque_mNm=round(p / w * 1e3, 1),
                cf_rim_speed_m_s=round(w * R_CF_OUTER, 1), pinion_pitch_speed_m_s=round(w * PINION_PD / 2, 1),
                gear_ratio_to_gen=round(rpm / GEN_RPM, 1), triangles=triangles(info["c1"], info["u"], rows),
                power_vs_rpm_after_gear=curve, blowdown_log=log)


def main():
    p_reg = P_REG_PSIG * PSI + P_AMB
    print(f"hose fL/D + K = {HOSE_FLD:.1f}")
    m_open, _ = operating_point(p_reg, 1e-3)
    print(f"hose-only (open end) mdot at {P_REG_PSIG:.0f} psig regulated: {m_open*1e3:.1f} g/s = {m_open/0.000578:.0f} SCFM")
    design = {"inputs": dict(P_TANK0_PSIG=P_TANK0_PSIG, P_REG_PSIG=P_REG_PSIG, V_TANK_L=round(V_TANK * 1e3, 1), HOSE_FLD=round(HOSE_FLD, 1),
                             K_MINOR=K_MINOR, N_POLY=N_POLY, ALPHA_DEG=ALPHA_DEG, PHI=PHI, PSI_ROW=PSI_ROW, CD=CD,
                             R_MEAN_mm=R_MEAN * 1e3, MECH_LOSS_W=MECH_LOSS_W, GEAR_ETA=GEAR_ETA, GEN_RPM=GEN_RPM)}
    hdr = ("variant", "throat", "mdot g/s", "plenum psig", "U/c1", "peak W", "E30 kJ", "rim m/s", "ratio")
    print("\n" + " | ".join(hdr))
    for name, v in VARIANTS.items():
        r = run_variant(v["rows"], v["rpm"])
        r["note"] = v["note"]
        design[name] = r
        print(f"{name} | 4x{r['throat_d_mm']} | {r['mdot_g_s']} | {r['plenum_psig']} | {r['u_over_c1']} | {r['peak_W']} | "
              f"{r['E30_J']/1000:.1f} | {r['cf_rim_speed_m_s']} | {r['gear_ratio_to_gen']}:1")
        print("    P vs rpm:", r["power_vs_rpm_after_gear"])
        print("    triangles:", r["triangles"])
    design["1_row"] = design["A_single_row_70k"]
    design["2_row"] = design["B_curtis_2row_70k"]
    out = Path(__file__).resolve().parent.parent / "cad" / "turbine" / "design.json"
    out.write_text(json.dumps(design, indent=1))
    print(f"\nwrote {out}")


if __name__ == "__main__":
    main()
