#!/usr/bin/env python3
"""Mean-line for 5-region impulse Curtis (velocity-compounded) axial air turbine.
Stations: 0 inlet total | 1 nozzle exit = R1 in | 2 R1 exit = redirect in | 3 redirect exit = R2 in
          | 4 R2 exit = outlet annulus in.  Static p = 14.7 psia at 1..4 (no pressure drop in bladed rows).
Angles from axial, + toward +y (rotor motion).  Constant mean radius / U for all rows (see notes)."""
import json, os, numpy as np
G, RG = 1.4, 287.0; CP = G*RG/(G-1); EX = (G-1)/G
PSI = 6894.76
P0, T0, PE = 189.7*PSI, 293.0, 14.7*PSI
RPM = 60000.0
D_TIP, H0 = 50.8e-3, 5.0e-3
D_MEAN = D_TIP - H0
U = np.pi*D_MEAN*RPM/60
NB = 24
PITCH = np.pi*D_MEAN*1e3/NB        # mm
ALPHA1 = 70.0
KN, KR, KS = 0.95, 0.88, 0.88
TE = 0.3                           # mm, TE/LE thickness of bucket rows and nozzle TE
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
a_of = lambda T: np.sqrt(G*RG*T)
MFP = np.sqrt(G/RG)*(2/(G+1))**((G+1)/(2*(G-1)))   # 0.0404 critical flow param
deg, rad = np.degrees, np.radians

def AR(M): return (1/M)*((2/(G+1))*(1+(G-1)/2*M*M))**((G+1)/(2*(G-1)))

def run(matched=False, blockage=True):
    S = {}
    # --- nozzle
    dh_is = CP*T0*(1-(PE/P0)**EX)
    c1 = KN*np.sqrt(2*dh_is); T1 = T0 - c1**2/(2*CP)
    a1 = np.radians(ALPHA1)
    c1x, c1y = c1*np.cos(a1), c1*np.sin(a1)
    w1x, w1y = c1x, c1y-U; w1 = np.hypot(w1x, w1y); b1 = np.arctan2(w1y, w1x)
    rho1 = PE/(RG*T1)
    # nozzle exit opening (blockage by 0.3 mm TE) -> mass flow
    o_n = PITCH*np.cos(a1) - TE*(1 if blockage else 0)
    A_exit = NB*o_n*1e-3*H0
    mdot = rho1*c1*A_exit
    A_th = mdot/(MFP*P0/np.sqrt(T0))
    S[1] = dict(c=c1, cx=c1x, cy=c1y, alpha=ALPHA1, w=w1, wx=w1x, wy=w1y, beta=deg(b1), T=T1)
    # --- rotor 1: exit relative angle = -b1 (metal), |w2| = KR*w1 ; rothalpy const
    w2 = KR*w1; w2x, w2y = w2*np.cos(b1), -w2*np.sin(b1)
    T2 = T1 + (w1**2-w2**2)/(2*CP)
    c2x, c2y = w2x, w2y+U; c2 = np.hypot(c2x, c2y); al2 = np.arctan2(c2y, c2x)
    S[2] = dict(c=c2, cx=c2x, cy=c2y, alpha=deg(al2), w=w2, wx=w2x, wy=w2y, beta=-deg(b1), T=T2)
    # --- redirect: exit angle = -al2, |c3| = KS*c2
    c3 = KS*c2; c3x, c3y = c3*np.cos(al2), -c3*np.sin(al2)
    T3 = T2 + (c2**2-c3**2)/(2*CP)
    w3x, w3y = c3x, c3y-U; w3 = np.hypot(w3x, w3y); b3 = np.arctan2(w3y, w3x)
    S[3] = dict(c=c3, cx=c3x, cy=c3y, alpha=-deg(al2), w=w3, wx=w3x, wy=w3y, beta=deg(b3), T=T3)
    # --- rotor 2
    metal_in = deg(b1)                    # rotor-1 inlet metal angle (same blade)
    if matched: metal_in = deg(b3)
    inc = deg(b3) - metal_in
    bexit = -metal_in                     # exit metal / assumed exit relative flow angle
    w4 = KR*w3; w4x, w4y = w4*np.cos(rad(bexit)), w4*np.sin(rad(bexit))
    T4 = T3 + (w3**2-w4**2)/(2*CP)
    c4x, c4y = w4x, w4y+U; c4 = np.hypot(c4x, c4y); al4 = np.arctan2(c4y, c4x)
    S[4] = dict(c=c4, cx=c4x, cy=c4y, alpha=deg(al4), w=w4, wx=w4x, wy=w4y, beta=bexit, T=T4)
    for k, s in S.items():
        s["a"] = a_of(s["T"]); s["M"] = s["c"]/s["a"]; s["Mrel"] = s["w"]/s["a"]
        s["rho"] = PE/(RG*s["T"]); s["p_psia"] = PE/PSI
        s["T0"] = s["T"]+s["c"]**2/(2*CP); s["T0rel"] = s["T"]+s["w"]**2/(2*CP)
    # work
    W1 = U*(c1y-c2y); W2 = 0.0; W3 = U*(c3y-c4y); W = W1+W3
    eta = W/dh_is
    res = dict(matched=matched, U=U, mdot=mdot, dh_is=dh_is, A_exit_mm2=A_exit*1e6, A_throat_mm2=A_th*1e6,
               nozzle_exit_opening_mm=o_n, nozzle_throat_width_mm=A_th/(NB*H0)*1e3,
               area_ratio_exit_over_throat=A_exit/A_th, M1_isentropic_for_that_AR=None,
               W_rotor1=W1, W_redirect=W2, W_rotor2=W3, W_total=W, power_W=mdot*W, power_kW=mdot*W/1e3,
               eta_ts=eta, U_over_c1=U/c1, exit_swirl_c4y=c4y, exit_swirl_angle_deg=deg(al4),
               exit_KE_frac_of_dh=0.5*c4**2/dh_is, rotor2_incidence_deg=inc,
               rotor2_metal_in_deg=metal_in, rotor2_metal_out_deg=bexit,
               rotor1_metal_in_deg=deg(b1), redirect_metal_in_deg=deg(al2), redirect_metal_out_deg=-deg(al2))
    # isentropic Mach for given AR (supersonic root)
    from scipy.optimize import brentq
    res["M1_isentropic_for_that_AR"] = brentq(lambda M: AR(M)-res["area_ratio_exit_over_throat"], 1.0001, 6)
    # required heights: row passage widths (normal to flow) with blockage by TE
    def req_h(st, ang_metal_deg):
        s = S[st]; o = PITCH*np.cos(rad(ang_metal_deg)) - TE
        return mdot/(s["rho"]*s["w"]*NB*o*1e-3)*1e3 if False else None
    H = {}
    def h_annulus(cx_, rho_): return mdot/(rho_*cx_*np.pi*D_MEAN)*1e3   # mm, no blockage
    for k in S: H[k] = h_annulus(S[k]["cx"], S[k]["rho"])
    # with passage blockage: stations 1,2: rotor1 opening; 2,3: redirect opening; 3,4: rotor2 opening
    ow = lambda ang: PITCH*np.cos(rad(ang))-TE
    Hb = {1: mdot/(S[1]["rho"]*S[1]["w"]*NB*ow(deg(b1))*1e-3)*1e3,
          2: mdot/(S[2]["rho"]*S[2]["w"]*NB*ow(deg(b1))*1e-3)*1e3,
          3: mdot/(S[3]["rho"]*S[3]["c"]*NB*ow(deg(al2))*1e-3)*1e3,   # redirect exit
          4: mdot/(S[4]["rho"]*S[4]["w"]*NB*ow(metal_in)*1e-3)*1e3}   # rotor 2 exit
    Hb["2_redirect_in"] = mdot/(S[2]["rho"]*S[2]["c"]*NB*ow(deg(al2))*1e-3)*1e3
    Hb["3_rotor2_in"] = mdot/(S[3]["rho"]*S[3]["w"]*NB*ow(metal_in)*1e-3)*1e3
    res["height_required_mm_annulus_no_blockage"] = H
    res["height_required_mm_with_passage_blockage"] = Hb
    res["channel_open_width_mm"] = dict(rotor1=ow(deg(b1)), redirect=ow(deg(al2)), rotor2=ow(metal_in))
    hr = {"nozzle": H0*1e3, "rotor1": H0*1e3, "redirect": max(Hb["2_redirect_in"], Hb[3]), "rotor2": max(Hb["3_rotor2_in"], Hb[4])}
    hr["redirect"] = max(hr["redirect"], H0*1e3); hr["rotor2"] = max(hr["rotor2"], H0*1e3)
    res["row_heights_mm"] = hr
    res["row_hub_dia_mm"] = {k: D_TIP*1e3-2*v for k, v in hr.items()}
    res["rotor1_height_needed_at_exit_mm"] = Hb[2]
    res["stations"] = S
    return res

def table(r):
    S = r["stations"]
    rows = ["| st | where | p psia | T K | c m/s | cx | cy | alpha | M | w m/s | beta | Mrel | rho |", "|"+"---|"*13]
    names = {1:"nozzle exit / R1 in",2:"R1 exit / redirect in",3:"redirect exit / R2 in",4:"R2 exit / outlet"}
    for k in (1,2,3,4):
        s=S[k]
        rows.append(f"| {k} | {names[k]} | {s['p_psia']:.1f} | {s['T']:.1f} | {s['c']:.1f} | {s['cx']:.1f} | {s['cy']:.1f} | {s['alpha']:.1f} | {s['M']:.2f} | {s['w']:.1f} | {s['beta']:.1f} | {s['Mrel']:.2f} | {s['rho']:.3f} |")
    return "\n".join(rows)

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    A, B = run(False), run(True)
    json.dump(dict(as_built=A, matched_rotor2=B,
        inputs=dict(P0=P0, T0=T0, PE=PE, rpm=RPM, D_mean_mm=D_MEAN*1e3, h_mm=H0*1e3, pitch_mm=PITCH, N=NB,
                    alpha1=ALPHA1, Kn=KN, Kr=KR, Ks=KS, TE_mm=TE)),
              open(os.path.join(OUT, "meanline.json"), "w"), indent=1, default=float)
    S = A["stations"]
    md = ["# Curtis mean-line (static p = 14.7 psia at all stations 1-4; U = %.1f m/s)\n" % U,
          "## As built (rotor 2 = rotor-1 blade)\n", table(A), "",
          "## Matched rotor 2 (comparison only)\n", table(B), "",
          "## Summary\n", "| item | as built | matched R2 |", "|---|---|---|"]
    for k, lab in [("mdot","mass flow kg/s"),("W_rotor1","W rotor1 J/kg"),("W_rotor2","W rotor2 J/kg"),("W_total","W total J/kg"),
                   ("power_kW","power kW"),("eta_ts","eta total-to-static"),("rotor2_incidence_deg","R2 incidence deg"),
                   ("rotor2_metal_in_deg","R2 metal in deg"),("rotor2_metal_out_deg","R2 metal out deg"),
                   ("exit_swirl_c4y","exit swirl cy4 m/s"),("exit_swirl_angle_deg","exit angle deg"),("exit_KE_frac_of_dh","exit KE / dh_is")]:
        md.append(f"| {lab} | {A[k]:.3f} | {B[k]:.3f} |")
    md += ["", f"U/c1 = {A['U_over_c1']:.3f}", f"Nozzle: exit opening {A['nozzle_exit_opening_mm']:.3f} mm, throat width {A['nozzle_throat_width_mm']:.3f} mm, A_exit/A_throat = {A['area_ratio_exit_over_throat']:.3f} (isentropic AR would give M = {A['M1_isentropic_for_that_AR']:.2f}; actual M1 = {S[1]['M']:.2f})",
           "", "## Required height (mm) for the mass flow (nozzle 5.0 mm)",
           "annulus, no blockage: " + ", ".join(f"st{k}={v:.1f}" for k,v in A["height_required_mm_annulus_no_blockage"].items()),
           "with passage blockage: " + ", ".join(f"{k}={v:.1f}" for k,v in A["height_required_mm_with_passage_blockage"].items()),
           "", "Row heights used (mm): " + str({k: round(v,2) for k,v in A["row_heights_mm"].items()}) + "  hub dia: " + str({k: round(v,1) for k,v in A["row_hub_dia_mm"].items()}),
           "Matched-R2 row heights: " + str({k: round(v,2) for k,v in B["row_heights_mm"].items()}),
           "", "## Supersonic",
           "Absolute: " + ", ".join(f"st{k} M={S[k]['M']:.2f}" for k in S if S[k]['M']>1) or "none",
           "Relative: " + ", ".join(f"st{k} Mrel={S[k]['Mrel']:.2f}" for k in S if S[k]['Mrel']>1) or "none"]
    open(os.path.join(OUT, "meanline.md"), "w").write("\n".join(md))
    print("\n".join(md))
