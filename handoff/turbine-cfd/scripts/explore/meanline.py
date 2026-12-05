"""Mean-line design-space sweep for small multi-stage axial air turbine."""
import math, json, csv, os, itertools
import numpy as np

G = 1.4; RG = 287.0; CP = 1004.5; K = (G - 1) / G
PSI = 6894.76
P01 = 189.7 * PSI; T01 = 293.0; PEXH = 14.7 * PSI
DTIP = 0.0508
HMIN = 0.003; HLASTS = (0.008, 0.010, 0.012); HHEAD = 0.010
NAN = float("nan")


def a_of(T):
    return math.sqrt(G * RG * T)


def stage(p0in, T0in, p3, R, alpha2_deg, rpm, h, phi, psi):
    a2r = math.radians(alpha2_deg)
    dhs = CP * T0in * (1 - (p3 / p0in) ** K)
    c2s = math.sqrt(2 * (1 - R) * dhs)
    p2 = p0in * (1 - (1 - R) * dhs / (CP * T0in)) ** (1 / K)
    c2 = phi * c2s
    T2 = T0in - c2 ** 2 / (2 * CP)
    M2 = c2 / a_of(T2)
    c2x, c2y = c2 * math.cos(a2r), c2 * math.sin(a2r)
    Dm = DTIP - h
    U = math.pi * Dm * rpm / 60
    w2x, w2y = c2x, c2y - U
    w2 = math.hypot(w2x, w2y)
    beta2 = math.atan2(w2y, w2x)
    M2rel = w2 / a_of(T2)
    T0rel = T2 + w2 ** 2 / (2 * CP)
    p0rel = p2 * (T0rel / T2) ** (1 / K)
    base = 1 - (p3 / p0rel) ** K
    if base < 0:
        return None
    w3s = math.sqrt(2 * CP * T0rel * base)
    w3 = psi * w3s
    T3 = T0rel - w3 ** 2 / (2 * CP)
    M3rel = w3 / a_of(T3)
    beta3 = -(beta2 + (a2r - beta2) * min(R, 0.5) / 0.5)
    w3x, w3y = w3 * math.cos(beta3), w3 * math.sin(beta3)
    c3x, c3y = w3x, w3y + U
    c3 = math.hypot(c3x, c3y)
    alpha3 = math.degrees(math.atan2(c3y, c3x))
    M3 = c3 / a_of(T3)
    work = U * (c2y - c3y)
    T03 = T3 + c3 ** 2 / (2 * CP)
    p03 = p3 * (T03 / T3) ** (1 / K)
    rho2 = p2 / (RG * T2)
    mdot = rho2 * c2x * math.pi * Dm * h
    return dict(p2=p2, p3=p3, c2s=c2s, c2=c2, M2=M2, M2rel=M2rel, M3rel=M3rel, U=U,
                U_c2s=(U / c2s if c2s > 0 else NAN), work=work, T03=T03, p03=p03, mdot=mdot,
                beta2=math.degrees(beta2), beta3=math.degrees(beta3), alpha3=alpha3, M3=M3,
                c3=c3, w2=w2, w3=w3, T2=T2, T3=T3, h=h, Dm=Dm, rho2c2x=rho2 * c2x)


def solve_h(rho2c2x, mdot):
    """smaller root of mdot = rho2c2x*pi*(D-h)*h (exact; replaces bisection). None if no real root."""
    A = mdot / (rho2c2x * math.pi)
    disc = DTIP ** 2 - 4 * A
    if disc < 0:
        return None
    return (DTIP - math.sqrt(disc)) / 2


def losses(setting, R):
    if setting == "ideal":
        return 1.0, 1.0
    return 0.95, {0.0: 0.88, 0.25: 0.92, 0.5: 0.95}[R]


def _march(N, R, rpm, alpha2, phi, psi, hlast, mdot):
    p0, T0 = P01, T01
    stages = []
    for i in range(1, N + 1):
        p3 = P01 * (PEXH / P01) ** (i / N)
        probe = stage(p0, T0, p3, R, alpha2, rpm, hlast, phi, psi)
        if probe is None:
            return None
        if i == N:
            hreq = hlast; eps = 1.0; hused = hlast
        else:
            hreq = solve_h(probe["rho2c2x"], mdot)
            if hreq is None:
                hreq = DTIP / 2  # clamp during iteration only
            if hreq < HMIN:
                hused = HMIN
                eps = hreq * (DTIP - hreq) / (HMIN * (DTIP - HMIN))
            else:
                hused, eps = hreq, 1.0
        s = stage(p0, T0, p3, R, alpha2, rpm, hused, phi, psi)
        if s is None:
            return None
        s["eps"] = eps; s["h_req"] = hreq
        s["mdot_stage"] = s["mdot"] * eps
        stages.append(s)
        p0, T0 = s["p03"], s["T03"]
    return stages


def machine(N, R, rpm, alpha2, setting, hlast=HHEAD):
    phi, psi = losses(setting, R)
    out = dict(setting=setting, N=N, R=R, rpm=rpm, alpha2=alpha2, hlast=hlast, feasible=False, stages=[])
    mdot = 0.5
    st = None
    for it in range(300):
        st = _march(N, R, rpm, alpha2, phi, psi, hlast, mdot)
        if st is None:
            return out
        new = st[-1]["mdot_stage"]
        if abs(new - mdot) < 1e-10 * new:
            mdot = new; break
        mdot = 0.5 * mdot + 0.5 * new
    else:
        out["note"] = "no convergence"
        return out
    st = _march(N, R, rpm, alpha2, phi, psi, hlast, mdot)
    mdot = st[-1]["mdot_stage"]
    if any(abs(s["mdot_stage"] / mdot - 1) > 1e-3 and s["eps"] == 1.0 for s in st[:-1]):
        out["note"] = "mass flow mismatch"
        return out
    work = sum(s["work"] for s in st)
    wis = CP * T01 * (1 - (PEXH / P01) ** K)
    nch = sum((s["M2"] >= 1.0) + (s["M3rel"] >= 1.0) for s in st)
    out.update(feasible=True, stages=st, mdot=mdot, work=work, eff=work / wis, power=mdot * work,
               maxM=max(max(s["M2"], s["M2rel"], s["M3rel"]) for s in st), nchoked=nch,
               h1=st[0]["h"], hN=st[-1]["h"], mineps=min(s["eps"] for s in st), tip=math.pi * DTIP * rpm / 60,
               prn1=P01 / st[0]["p2"])
    return out


def sanity():
    s = stage(P01, T01, PEXH, 0.5, 70, 60000, 0.005, 1.0, 1.0)
    chk = dict(U=(s["U"], 143.9), c2=(s["c2"], 390.626 / 390.626 * 390.6), M2=(s["M2"], 1.32), M2rel=(s["M2rel"], 0.88), M3rel=(s["M3rel"], 1.97))
    for k, (v, ref) in chk.items():
        assert abs(v / ref - 1) < 0.02, (k, v, ref)
    return {k: round(v, 3) for k, (v, ref) in chk.items()}


def fmtl(v, d=3):
    return json.dumps([round(x, d) for x in v], separators=(",", ":"))


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    out = os.path.join(here, "out")
    os.makedirs(out, exist_ok=True)
    san = sanity()
    print("sanity OK", san)
    Ns = list(range(1, 9)); Rs = [0.0, 0.25, 0.5]; rpms = list(range(40000, 120001, 10000)); alphas = [65, 70, 75]
    res = []
    for setting in ("ideal", "lossy"):
        for hl, N, R, rpm, al in itertools.product(HLASTS, Ns, Rs, rpms, alphas):
            res.append(machine(N, R, rpm, al, setting, hl))
    cols = ["setting", "h_last_mm", "N", "R", "rpm", "alpha2", "feasible", "mdot_kgs", "work_Jkg", "eff", "power_W", "maxM", "nchoked",
            "h1_mm", "hN_mm", "min_eps", "tip_ms", "noz1_PR", "h_mm", "eps", "p2_psia", "p3_psia", "M2", "M2rel", "M3rel", "U_c2s", "stage_work"]
    with open(os.path.join(out, "sweep.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(cols)
        for r in res:
            base = [r["setting"], r["hlast"] * 1e3, r["N"], r["R"], r["rpm"], r["alpha2"], int(r["feasible"])]
            if not r["feasible"]:
                w.writerow(base + [""] * 20); continue
            S = r["stages"]
            w.writerow(base + [f"{r['mdot']:.5f}", f"{r['work']:.1f}", f"{r['eff']:.4f}", f"{r['power']:.1f}", f"{r['maxM']:.4f}", r["nchoked"],
                        f"{r['h1']*1e3:.3f}", f"{r['hN']*1e3:.3f}", f"{r['mineps']:.3f}", f"{r['tip']:.1f}", f"{r['prn1']:.4f}",
                        fmtl([s["h"] * 1e3 for s in S]), fmtl([s["eps"] for s in S]), fmtl([s["p2"] / PSI for s in S], 2), fmtl([s["p3"] / PSI for s in S], 2),
                        fmtl([s["M2"] for s in S]), fmtl([s["M2rel"] for s in S]), fmtl([s["M3rel"] for s in S]),
                        fmtl([s["U_c2s"] for s in S]), fmtl([s["work"] for s in S], 0)])
    lossy = [r for r in res if r["setting"] == "lossy"]
    feas = [r for r in lossy if r["feasible"]]
    head = [r for r in lossy if abs(r["hlast"] - HHEAD) < 1e-9]
    find = lambda N, R, rpm, al: next(r for r in head if (r["N"], r["R"], r["rpm"], r["alpha2"]) == (N, R, rpm, al))

    def brief(r):
        d = dict(N=r["N"], R=r["R"], rpm=r["rpm"], alpha2=r["alpha2"], h_last_mm=round(r["hlast"] * 1e3, 1), feasible=r["feasible"])
        if r["feasible"]:
            d.update(noz1_PR=round(r["prn1"], 3), maxM=round(r["maxM"], 3), nchoked=r["nchoked"], eff=round(r["eff"], 4),
                     power_W=round(r["power"], 1), mdot_kgs=round(r["mdot"], 5), h1_mm=round(r["h1"] * 1e3, 2), hN_mm=round(r["hN"] * 1e3, 2),
                     min_eps=round(r["mineps"], 3), tip_ms=round(r["tip"], 1))
        return d

    def detail(r):
        d = brief(r)
        d["choked"] = r["nchoked"] > 0
        d["total_work_Jkg"] = round(r["work"], 0)
        d["stages"] = [dict(stage=i + 1, p2_psia=round(s["p2"] / PSI, 2), p3_psia=round(s["p3"] / PSI, 2), M2=round(s["M2"], 3), M2rel=round(s["M2rel"], 3),
                            M3rel=round(s["M3rel"], 3), U_c2s=round(s["U_c2s"], 3), h_mm=round(s["h"] * 1e3, 2), eps=round(s["eps"], 3),
                            work_Jkg=round(s["work"], 0), U=round(s["U"], 1), c2=round(s["c2"], 1), w2=round(s["w2"], 1), w3=round(s["w3"], 1),
                            beta2=round(s["beta2"], 2), beta3=round(s["beta3"], 2), alpha3=round(s["alpha3"], 2), M3_abs=round(s["M3"], 3),
                            T2=round(s["T2"], 1), T3=round(s["T3"], 1)) for i, s in enumerate(r["stages"])]
        return d

    explicit = {"N2_R0": detail(find(2, 0.0, 60000, 70)), "N2_R0.5": detail(find(2, 0.5, 60000, 70))}
    t2 = [brief(find(N, R, 60000, 70)) for R in Rs for N in Ns]
    t3 = []
    for R in Rs:
        for N in Ns:
            c = [r for r in head if r["N"] == N and r["R"] == R and r["alpha2"] == 70 and r["feasible"]]
            if c:
                t3.append(brief(max(c, key=lambda r: r["eff"])))
    short = sorted([r for r in feas if r["maxM"] <= 0.90], key=lambda r: -r["eff"])
    top15 = [brief(r) for r in short[:15]]
    fewest = []
    for R in Rs:
        c = [r for r in head if r["R"] == R and r["alpha2"] == 70 and r["rpm"] == 60000 and r["feasible"] and r["maxM"] <= 0.90]
        fewest.append({"where": "60k rpm, a70, hlast10"} | (brief(min(c, key=lambda r: (r["N"], -r["eff"]))) if c else {"none": True}))
        c = [r for r in head if r["R"] == R and r["feasible"] and r["maxM"] <= 0.90]
        fewest.append({"where": "best rpm (any rpm/alpha2), hlast10"} | (brief(min(c, key=lambda r: (r["N"], -r["eff"]))) if c else {"none": True}))
    pool = short if short else sorted(feas, key=lambda r: r["maxM"])
    best_detail = [detail(r) for r in pool[:4]]
    lowest = [brief(r) for r in sorted(feas, key=lambda r: r["maxM"])[:8]]
    summary = dict(sanity=san, headline_h_last_mm=HHEAD, explicit=explicit, table_60k_a70=t2, table_best_rpm_a70=t3, shortlist_top15=top15,
                   fewest_stage_maxM_le_0p9=fewest, best_detail_is_shortlist=bool(short), best_detail=best_detail, lowest_maxM_overall=lowest,
                   counts=dict(total=len(res), infeasible=sum(not r["feasible"] for r in res), lossy_feasible=len(feas),
                               lossy_unchoked=sum(1 for r in feas if r["nchoked"] == 0), lossy_maxM_le_0p9=len(short),
                               lossy_infeasible_notes=sorted({r.get("note", "march failed") for r in lossy if not r["feasible"]})))
    json.dump(summary, open(os.path.join(out, "summary.json"), "w"), indent=1)

    def stab(d):
        L = ["| st | p2 psia | p3 psia | M2 | M2rel | M3rel | U/c2s | h mm | eps | work kJ/kg | beta2 | beta3 | alpha3 | M3abs |", "|--|--|--|--|--|--|--|--|--|--|--|--|--|--|"]
        for s in d["stages"]:
            L.append(f"| {s['stage']} | {s['p2_psia']} | {s['p3_psia']} | {s['M2']} | {s['M2rel']} | {s['M3rel']} | {s['U_c2s']} | {s['h_mm']} | {s['eps']} | {s['work_Jkg']/1e3:.1f} | {s['beta2']} | {s['beta3']} | {s['alpha3']} | {s['M3_abs']} |")
        return L + ["", f"Totals: work {d['total_work_Jkg']:.0f} J/kg, eff {d['eff']}, power {d['power_W']} W, mdot {d['mdot_kgs']} kg/s, maxM {d['maxM']}, "
                    f"choked rows {d['nchoked']} -> **{'CHOKED' if d['choked'] else 'not choked'}**, min eps {d['min_eps']}", ""]
    L = ["# Mean-line sweep summary (lossy, h_last = 10 mm unless noted)", "", "Sanity (ideal N=1 R=0.5 60k a70 h5, direct stage eval): " + json.dumps(san), ""]
    for k, d in explicit.items():
        L += [f"## Explicit case {k} (60,000 rpm, alpha2=70)", ""]
        L += stab(d) if d["feasible"] else ["INFEASIBLE"]
    hdr = "| N | R | rpm | tip m/s | noz1 PR | maxM | choked | eff | power W | mdot kg/s | h1 mm | hN mm | min eps |\n|--|--|--|--|--|--|--|--|--|--|--|--|--|"
    def row(b):
        if not b["feasible"]:
            return f"| {b['N']} | {b['R']} | {b['rpm']} | infeasible |"
        return f"| {b['N']} | {b['R']} | {b['rpm']} | {b['tip_ms']} | {b['noz1_PR']} | {b['maxM']} | {b['nchoked']} | {b['eff']} | {b['power_W']} | {b['mdot_kgs']} | {b['h1_mm']} | {b['hN_mm']} | {b['min_eps']} |"
    L += ["## Table A: 60,000 rpm, alpha2=70", "", hdr.replace("\\n", "\n")] + [row(b) for b in t2]
    L += ["", "## Table B: best-efficiency rpm per (N,R), alpha2=70", "", hdr.replace("\\n", "\n")] + [row(b) for b in t3]
    L += ["", "## Shortlist: maxM <= 0.90, top 15 by efficiency (all rpm, alpha2, h_last)", "",
          "| N | R | rpm | alpha2 | h_last | maxM | choked | eff | power W | mdot | h1 | hN | min eps |", "|--|--|--|--|--|--|--|--|--|--|--|--|--|"]
    L += [f"| {b['N']} | {b['R']} | {b['rpm']} | {b['alpha2']} | {b['h_last_mm']} | {b['maxM']} | {b['nchoked']} | {b['eff']} | {b['power_W']} | {b['mdot_kgs']} | {b['h1_mm']} | {b['hN_mm']} | {b['min_eps']} |" for b in top15]
    L += ["", "## Fewest stages with maxM <= 0.90", "", "| R | where | N | rpm | alpha2 | maxM | eff | power W | min eps |", "|--|--|--|--|--|--|--|--|--|"]
    for b in fewest:
        L.append(f"| {b['R']} | {b['where']} | none | | | | | | |" if b.get("none") else
                 f"| {b['R']} | {b['where']} | {b['N']} | {b['rpm']} | {b['alpha2']} | {b['maxM']} | {b['eff']} | {b['power_W']} | {b['min_eps']} |")
    L += ["", "## Detail for best " + ("shortlist entries" if short else "(lowest max Mach; shortlist empty)"), ""]
    for d in best_detail:
        L += [f"### N={d['N']} R={d['R']} rpm={d['rpm']} alpha2={d['alpha2']} h_last={d['h_last_mm']}", ""] + stab(d)
    open(os.path.join(out, "summary.md"), "w").write("\n".join(L) + "\n")

    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 14, "figure.facecolor": "white", "axes.facecolor": "white"})
    cols_R = {0.0: "#1f77b4", 0.25: "#2ca02c", 0.5: "#d62728"}
    fig, ax = plt.subplots(figsize=(14, 9), dpi=100)
    for R in Rs:
        pts = [(N, find(N, R, 60000, 70)) for N in Ns]
        pts = [(N, r["maxM"]) for N, r in pts if r["feasible"]]
        if pts:
            ax.plot(*zip(*pts), "o-", lw=2.5, ms=8, color=cols_R[R], label=f"R = {R}")
    ax.axhline(1.0, color="k", ls="--"); ax.text(8.15, 1.01, "choked (M = 1)", ha="right", va="bottom")
    ax.axhline(0.9, color="gray", ls=":"); ax.text(8.15, 0.91, "M = 0.9", ha="right", va="bottom")
    ax.set_xticks(Ns); ax.set_xlim(0.8, 8.2)
    ax.set(xlabel="Number of stages N", ylabel="Max Mach over all rows", title="Max Mach vs stages (60,000 rpm, alpha2=70, h_last=10 mm, lossy)")
    ax.grid(alpha=.3); ax.legend(); fig.tight_layout(); fig.savefig(os.path.join(out, "maxmach_vs_stages.png")); plt.close(fig)

    fig, axs = plt.subplots(1, 3, figsize=(14, 9), dpi=100, sharey=True)
    cm = plt.get_cmap("viridis")
    for ax, R in zip(axs, Rs):
        for N in Ns:
            pts = [(rpm / 1000, find(N, R, rpm, 70)) for rpm in rpms]
            pts = [(x, r["eff"]) for x, r in pts if r["feasible"]]
            if pts:
                ax.plot(*zip(*pts), "o-", color=cm((N - 1) / 7), lw=2, label=f"N={N}")
        ax.set(title=f"R = {R}", xlabel="rpm (thousands)"); ax.grid(alpha=.3)
    axs[0].set_ylabel("Total-to-static efficiency"); axs[0].legend(ncol=2, fontsize=11)
    fig.suptitle("Efficiency vs rpm (alpha2=70, h_last=10 mm, lossy)"); fig.tight_layout(); fig.savefig(os.path.join(out, "efficiency_vs_rpm.png")); plt.close(fig)

    fig, axs = plt.subplots(1, 2, figsize=(14, 9), dpi=100)
    for ax, R in zip(axs, [0.0, 0.5]):
        Z = np.full((len(Ns), len(rpms)), np.nan); C = np.zeros_like(Z, dtype=bool)
        for i, N in enumerate(Ns):
            for j, rpm in enumerate(rpms):
                r = find(N, R, rpm, 70)
                if r["feasible"]:
                    Z[i, j] = r["eff"]; C[i, j] = r["nchoked"] > 0
        im = ax.imshow(Z, origin="lower", aspect="auto", cmap="viridis", vmin=0, vmax=max(0.01, np.nanmax(Z)))
        for i in range(len(Ns)):
            for j in range(len(rpms)):
                if np.isnan(Z[i, j]):
                    ax.text(j, i, "n/a", ha="center", va="center", fontsize=9)
                else:
                    ax.text(j, i, f"{Z[i,j]:.2f}" + ("\nX" if C[i, j] else ""), ha="center", va="center", fontsize=9,
                            color="white" if Z[i, j] < 0.6 * np.nanmax(Z) else "black")
                    if C[i, j]:
                        ax.add_patch(plt.Rectangle((j - .5, i - .5), 1, 1, fill=False, hatch="//", edgecolor="red", lw=0))
        ax.set_xticks(range(len(rpms))); ax.set_xticklabels([f"{r//1000}k" for r in rpms])
        ax.set_yticks(range(len(Ns))); ax.set_yticklabels(Ns)
        ax.set(xlabel="rpm", ylabel="N stages", title=f"R = {R}")
        fig.colorbar(im, ax=ax, label="efficiency")
    fig.suptitle("Efficiency map (alpha2=70, h_last=10, lossy). Red hatch + X = has a choked row; n/a = no solution")
    fig.tight_layout(); fig.savefig(os.path.join(out, "map_N_rpm.png")); plt.close(fig)
    print(json.dumps(summary["counts"]))


if __name__ == "__main__":
    main()
