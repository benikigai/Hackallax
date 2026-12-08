#!/usr/bin/env python3
"""Gear-ratio sweep: Rev A 2-row turbine at 110 psig -> one herringbone stage -> Baldor CDP3450 (1 HP, 90 V
PMDC) as generator into a resistor. Finds the steady operating point for each ratio and load.

Generator data (Baldor infopacket CDP3450, typical): Ra 0.425 ohm @25C, no-load 0.7 A at 90 V / 2699 rpm,
9.8 A at 2547 rpm. -> Ke = 0.0335 V/rpm, Kt = 0.320 N m/A, friction+iron torque ~ Kt*0.7 A = 0.22 N m.
"""
import json
import math
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
matplotlib.rcParams["svg.fonttype"] = "none"
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import turbine_sizing as t  # noqa: E402

RA, KE = 0.425, (90 - 0.7 * 0.425) / 2699.0     # ohm, V/rpm
KT = KE * 60 / (2 * math.pi)                    # N m / A
T_LOSS = KT * 0.7                               # N m, brush friction + iron at no load
ETA_G = 0.95                                    # one printed herringbone mesh
RPM_CAP = 55000                                 # burst margin on the CF-wrapped rotors

p_reg = t.P_REG_PSIG * t.PSI + t.P_AMB
a_n = 4 * math.pi * (2.1e-3) ** 2 / 4
mdot, p02 = t.operating_point(p_reg, a_n)


def p_turb(n):
    return t.shaft_power(mdot, p02, n, 2)[0] * ETA_G


def gen_demand(n_g, r):
    """Mechanical power the generator absorbs at n_g rpm into load r."""
    e = KE * n_g
    i = e / (r + RA)
    w = n_g * 2 * math.pi / 60
    return e * i + T_LOSS * w, i * i * r, e, i


def operating_point(g, r):
    lo, hi = 500.0, 120000.0
    for _ in range(80):
        n = (lo + hi) / 2
        if p_turb(n) > gen_demand(n / g, r)[0]:
            lo = n
        else:
            hi = n
    n = lo
    _, p_load, e, i = gen_demand(n / g, r)
    return dict(ratio=g, R=r, turbine_rpm=round(n), gen_rpm=round(n / g), volts=round(i * r, 1), amps=round(i, 2),
                shaft_W=round(p_turb(n)), load_W=round(p_load))


def main():
    ratios = list(range(10, 31))
    loads = [5.0, 10.0, 20.0]
    res = {r: [operating_point(g, r) for g in ratios] for r in loads}
    fig, ax = plt.subplots(1, 2, figsize=(13, 5), dpi=120)
    colors = {5.0: "#2563eb", 10.0: "#16a34a", 20.0: "#dc2626"}
    for r, rows in res.items():
        ax[0].plot(ratios, [x["load_W"] for x in rows], color=colors[r], lw=2, label=f"{r:.0f} ohm load")
        ax[1].plot(ratios, [min(x["turbine_rpm"] / 1000, 75) for x in rows], color=colors[r], lw=2)
        best = max((x for x in rows if x["turbine_rpm"] <= RPM_CAP), key=lambda x: x["load_W"])
        ax[0].plot(best["ratio"], best["load_W"], "o", color=colors[r])
        ax[0].annotate(f'{best["ratio"]}:1, {best["load_W"]} W\n{best["gen_rpm"]} rpm, {best["volts"]} V',
                       (best["ratio"], best["load_W"]), textcoords="offset points", xytext=(6, -30), fontsize=8, color=colors[r])
    ax[1].axhspan(RPM_CAP / 1000, 75, color="#fee2e2")
    ax[1].text(10.5, RPM_CAP / 1000 + 1, "over burst margin", fontsize=8, color="#b91c1c")
    ax[0].set(title="Power into the load resistor (model, 110 psig)", xlabel="gear ratio (one herringbone stage)", ylabel="W")
    ax[1].set(title="Where the turbine settles", xlabel="gear ratio", ylabel="turbine rpm (thousands)", ylim=(0, 75))
    ax[0].legend(frameon=False)
    for a in ax:
        a.grid(alpha=0.3)
        a.spines[["top", "right"]].set_visible(False)
    fig.suptitle("Baldor CDP3450 (1 HP, 90 V) as the load: gear ratio vs power", fontweight="bold")
    fig.tight_layout()
    out = ROOT / "docs" / "gen-ratio-sweep.png"
    fig.savefig(out)
    fig.savefig(out.with_suffix(".svg"))
    (ROOT / "cad" / "turbine" / "gen_ratio_sweep.json").write_text(json.dumps({str(k): v for k, v in res.items()}, indent=1))
    print(f"Ke {KE:.4f} V/rpm  Kt {KT:.3f} N m/A  T_loss {T_LOSS:.3f} N m")
    for r, rows in res.items():
        print(f"R={r}")
        for x in rows:
            if x["ratio"] % 2 == 0:
                print("  ", x)


if __name__ == "__main__":
    main()
