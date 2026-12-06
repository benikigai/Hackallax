"""Figures and headline numbers for the final presentation.

Run from this folder:  python3 make_figures.py   (numpy + matplotlib)
Writes ../assets/figures/*.png and prints the numbers quoted on the slides.

Sources
- Operating point: handoff/turbine-cfd/SUPPLY_TEST_DATA.md section 5 and DESIGN_DECISIONS.md
  (85 psia at the motor, 7.5 mm2 throat, ~10.5 g/s, 36,000 rpm, U/c ~0.22, 40-60 % efficiency band).
- Stress: handoff/turbine-cfd/results/phase2_structure/stress_summary.md (closed-form, earlier
  2 in rotor, bore 3 mm, 1 mm CF ring), re-plotted against blade-tip speed.
- Blade-efficiency curves: textbook lossless results for nozzle angle alpha from the wheel plane.
"""
import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "figures")
os.makedirs(OUT, exist_ok=True)

# ---------- theme (dark slide surface; palette validated with the dataviz validator) ----------
BG, INK, INK2, GRID = "#0b1220", "#e8edf5", "#9aa7b8", "#26324a"
S1, S2, S3 = "#338ced", "#e76624", "#00a888"          # categorical slots 1-3 (dark steps)
plt.rcParams.update({
    "figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG,
    "axes.edgecolor": GRID, "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
    "text.color": INK, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8,
    "axes.spines.top": False, "axes.spines.right": False, "font.size": 13,
    "axes.titlesize": 15, "axes.titleweight": "bold", "axes.titlecolor": INK, "axes.titlelocation": "left",
    "lines.linewidth": 2, "legend.frameon": False, "legend.labelcolor": INK,
})

# ---------- operating point ----------
G, CP, T0 = 1.4, 1004.5, 293.0
P0, PA = 85.0, 14.696            # psia at the motor, ambient
MDOT = 10.5e-3                   # kg/s
N_DES = 36000                    # rpm
SIGMA_DES = 0.22                 # U / c_is at design (DESIGN_DECISIONS.md)
ETA_LO, ETA_HI = 0.40, 0.60      # overall turbine efficiency band
ALPHA = np.radians(90 - 70)      # nozzle exit 70 deg from axial = 20 deg from the wheel plane
GEARS = {"200T · 12.5:1": 200 / 16, "240T · 15:1 (built)": 240 / 16, "304T · 19:1": 304 / 16}
ETA_GEAR = 0.97                  # one herringbone mesh, assumed

dh_is = CP * T0 * (1 - (PA / P0) ** ((G - 1) / G))
c_is = np.sqrt(2 * dh_is)
P_ideal = MDOT * dh_is
U_des = SIGMA_DES * c_is
D_mean = U_des / (np.pi * N_DES / 60)
rpm_at = lambda sigma: sigma * c_is / (np.pi * D_mean) * 60

eta_curtis = lambda s: 8 * s * (np.cos(ALPHA) - 2 * s)
eta_single = lambda s: 4 * s * (np.cos(ALPHA) - s)
eta_react = lambda s: 2 * s * (2 * np.cos(ALPHA) - s) / (1 + 2 * s * np.cos(ALPHA) - s ** 2)
opt = {"curtis": np.cos(ALPHA) / 4, "single": np.cos(ALPHA) / 2, "react": np.cos(ALPHA)}

print(f"isentropic work {dh_is/1e3:.1f} kJ/kg, ideal jet {c_is:.0f} m/s, ideal power {P_ideal:.0f} W")
print(f"design U {U_des:.0f} m/s -> mean diameter {D_mean*1e3:.1f} mm")
for k, s in opt.items():
    print(f"  optimum U/c {k:7s} {s:.3f} -> {rpm_at(s):,.0f} rpm at the same diameter")
print(f"shaft power {P_ideal*ETA_LO:.0f}-{P_ideal*ETA_HI:.0f} W; runaway (ideal, unloaded) {rpm_at(np.cos(ALPHA)/2):,.0f} rpm")
for name, r in GEARS.items():
    n_out = N_DES / r
    tq = [P_ideal * e * ETA_GEAR / (2 * np.pi * n_out / 60) for e in (ETA_LO, ETA_HI)]
    print(f"  {name:22s} dyno {n_out:,.0f} rpm, torque {tq[0]:.2f}-{tq[1]:.2f} N m")


def save(fig, name):
    fig.savefig(os.path.join(OUT, name), dpi=200, bbox_inches="tight")
    plt.close(fig)


# ---------- 1. Why Curtis: blade efficiency vs blade-speed ratio ----------
s = np.linspace(0, 1.0, 400)
fig, ax = plt.subplots(figsize=(7.6, 4.6))
curves = [("Two-row Curtis (ours)", eta_curtis, S2, "curtis"),
          ("Single-row impulse", eta_single, S1, "single"),
          ("50 % reaction", eta_react, S3, "react")]
for label, f, col, key in curves:
    y = f(s); y[y < 0] = np.nan
    ax.plot(s, y * 100, color=col, lw=2.4 if key == "curtis" else 2, label=label)
    so = opt[key]
    ax.plot(so, f(so) * 100, "o", ms=8, color=col, mec=BG, mew=2)
    ax.annotate(f"peak: {rpm_at(so)/1000:.0f}k rpm", (so, f(so) * 100), xytext=(0, 10),
                textcoords="offset points", ha="center", va="bottom", fontsize=11, color=INK2)
ax.axvline(SIGMA_DES, color=INK2, lw=1, ls=(0, (4, 3)))
ax.text(SIGMA_DES + 0.012, 8, f"our design\nU/c = {SIGMA_DES}, 36k rpm", fontsize=11, color=INK)
ax.set_xlim(0, 1.05); ax.set_ylim(0, 108)
ax.set_yticks(range(0, 101, 20))
ax.set_xlabel("blade speed / ideal jet speed  (U / c)")
ax.set_ylabel("ideal blade efficiency, %")
ax.set_title("Same air, same 56 mm rotor: Curtis peaks at the lowest rpm")
ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=3, fontsize=11)
save(fig, "turbine_type_efficiency.png")

# ---------- 2. Carbon-fibre wrap: PETG safety factor vs tip speed ----------
rpm = np.array([40, 50, 60, 70, 80, 90, 100, 110, 120]) * 1000
sf_bare = np.array([2.57, 1.64, 1.14, 0.84, 0.64, 0.51, 0.41, 0.34, 0.29])
sf_wrap = np.array([3.37, 2.16, 1.50, 1.10, 0.84, 0.67, 0.54, 0.45, 0.37])
v_tip_old = rpm * 2 * np.pi / 60 * 0.0254            # stress study: 25.4 mm tip radius
v_ours = N_DES * 2 * np.pi / 60 * 0.03372           # our rotor shroud OD radius (CAD) 33.72 mm
sfb, sfw = np.interp(v_ours, v_tip_old, sf_bare), np.interp(v_ours, v_tip_old, sf_wrap)
print(f"tip speed {v_ours:.0f} m/s: PETG SF bare {sfb:.2f}, wrapped {sfw:.2f} (+{(sfw/sfb-1)*100:.0f} %)")

fig, ax = plt.subplots(figsize=(7.0, 4.4))
ax.plot(v_tip_old, sf_wrap, color=S2, lw=2.4, marker="o", ms=6, mec=BG, label="with 1 mm CF hoop wrap")
ax.plot(v_tip_old, sf_bare, color=S1, marker="o", ms=6, mec=BG, label="bare printed PETG")
ax.axhline(1, color=INK2, lw=1)
ax.text(330, 1.06, "failure (SF = 1)", ha="right", fontsize=11, color=INK2)
ax.axvline(v_ours, color=INK2, lw=1, ls=(0, (4, 3)))
ax.text(v_ours + 4, 3.15, f"our rotor\n{v_ours:.0f} m/s @ 36k rpm", fontsize=11, color=INK)
ax.annotate(f"SF {sfw:.1f}", (v_ours, sfw), xytext=(-58, -4), textcoords="offset points", color=INK, fontsize=12, weight="bold")
ax.annotate(f"SF {sfb:.1f}", (v_ours, sfb), xytext=(-58, -10), textcoords="offset points", color=INK, fontsize=12, weight="bold")
ax.set_xlim(60, 330); ax.set_ylim(0, 3.6)
ax.plot([v_ours, v_ours], [sfb, sfw], "o", ms=7, color=INK, mec=BG)
ax.set_xlabel("blade-tip speed, m/s")
ax.set_ylabel("PETG safety factor (25 MPa, across layers)")
ax.set_title("The wrap carries the hoop load the printed layers can't")
ax.legend(loc="center right", fontsize=11)
save(fig, "cf_safety_factor.png")

# ---------- 3. Projected shaft power vs turbine speed ----------
N = np.linspace(0, 80000, 400)
shape = eta_curtis(N / N_DES * SIGMA_DES) / eta_curtis(SIGMA_DES)
shape[shape < 0] = np.nan
fig, ax = plt.subplots(figsize=(6.6, 4.4))
ax.fill_between(N / 1000, P_ideal * ETA_LO * shape, P_ideal * ETA_HI * shape, color=S2, alpha=0.25, lw=0)
ax.plot(N / 1000, P_ideal * 0.5 * shape, color=S2, lw=2.4)
ax.plot(N_DES / 1000, P_ideal * 0.5, "o", ms=9, color=S2, mec=BG, mew=2)
ax.annotate(f"design point\n36k rpm · {P_ideal*ETA_LO:.0f}–{P_ideal*ETA_HI:.0f} W", (36, P_ideal * 0.5),
            xytext=(-30, 70), textcoords="offset points", fontsize=11, color=INK)
ax.axhline(P_ideal, color=INK2, lw=1, ls=(0, (4, 3)))
ax.text(79, P_ideal + 25, f"ideal (isentropic) {P_ideal/1000:.2f} kW", ha="right", fontsize=11, color=INK2)
ax.set_xlim(0, 80); ax.set_ylim(0, 1400)
ax.set_xlabel("turbine speed, krpm")
ax.set_ylabel("shaft power, W")
ax.set_title("Projected shaft power (40–60 % band)")
save(fig, "projected_power.png")

# ---------- 4. Torque the dyno sees for each gear option ----------
fig, ax = plt.subplots(figsize=(6.6, 4.4))
for (name, r), col in zip(GEARS.items(), (S1, S2, S3)):
    n_out = N / r
    with np.errstate(divide="ignore", invalid="ignore"):
        tq = P_ideal * 0.5 * shape * ETA_GEAR / (2 * np.pi * n_out / 60)
    ax.plot(n_out, tq, color=col, lw=2.4 if "built" in name else 2, label=name)
    d = N_DES / r; td = P_ideal * 0.5 * ETA_GEAR / (2 * np.pi * d / 60)
    ax.plot(d, td, "o", ms=8, color=col, mec=BG, mew=2)
    off = {"200T": (14, 0), "240T": (14, 14), "304T": (-60, 16)}[name[:4]]
    ax.annotate(f"{d:,.0f} rpm · {td:.1f} N·m", (d, td), xytext=off, textcoords="offset points", fontsize=10.5, color=INK)
ax.set_xlim(0, 5000); ax.set_ylim(0, 6)
ax.set_xlabel("dyno speed, rpm")
ax.set_ylabel("torque at dyno, N·m")
ax.set_title("Gear ratio sets where the dyno runs (50 % case)")
ax.legend(loc="upper right", fontsize=11)
save(fig, "gear_options_torque.png")
print("figures ->", os.path.abspath(OUT))
