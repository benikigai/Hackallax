#!/usr/bin/env python3
"""Parts sheet (one render per component + qty/material/dims), shaft comparison chart, assembly steps."""
from pathlib import Path
import math
import sys
import tempfile

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import trimesh
from build123d import import_step, export_stl, Cylinder, Pos, Align

ROOT = Path(__file__).resolve().parent.parent
STEP = ROOT / "cad" / "turbine" / "step"
OUT = ROOT / "docs"
LIGHT = np.array([0.5, -0.4, 0.75]); LIGHT /= np.linalg.norm(LIGHT)


def mesh(shp, tol=0.06):
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "m.stl"
        export_stl(shp, str(p), tolerance=tol, angular_tolerance=0.25)
        m = trimesh.load(p, force="mesh")
    m.apply_translation(-m.bounding_box.centroid)
    return m


def step(name):
    return mesh(import_step(str(STEP / f"{name}.step")))


def tube(ro, ri, h):
    a = (Align.CENTER, Align.CENTER, Align.MIN)
    return mesh(Cylinder(ro, h, align=a) - Cylinder(ri, h, align=a))


# name, mesh, colour, qty, material, dims
P = [
    ("Inlet cap", step("inlet-cap"), "#94a3b8", "1", "PLA (FDM)", "76 OD x 31; 1/4\" NPT boss\n(drill 11.1, tap), M5 port"),
    ("Nozzle plate", step("nozzle-plate"), "#f59e0b", "1", "PLA (FDM)", "76 OD x 12; 4 x 2.1 mm nozzles\n@ 20 deg; O-ring groove"),
    ("Rotor 1", step("rotor-1"), "#10b981", "1 (+2 spare)", "PLA + CF wrap", "40 OD (43 wrapped) x 7\n24 blades @ 24 deg, 6 mm bore"),
    ("Ring 1 / Ring 2", step("rotor-ring-1"), "#cbd5e1", "2", "PLA (FDM)", "76 OD x 45 ID x 7\nenclosure around each rotor"),
    ("Redirect stator", step("stator-redirect"), "#f97316", "1", "PLA (FDM)", "76 OD x 7; 20 vanes\n33 deg in / 25 deg out"),
    ("Rotor 2", step("rotor-2"), "#059669", "1 (+2 spare)", "PLA + CF wrap", "40 OD (43 wrapped) x 7\n24 blades @ 54 deg, 6 mm bore"),
    ("Spacer", step("rotor-spacer"), "#a3e635", "1", "PLA (or brass tube)", "9.5 OD x 6.2 ID x 7\nsand for 0.1 mm end play"),
    ("Outlet plate", step("exhaust-outlet-vanes-2stage"), "#64748b", "1", "PLA (FDM)", "76 OD x 8; 12 outlet vanes\nrear bearing pocket"),
    ("Shaft", step("shaft-6mm-2stage"), "#3b82f6", "1 (+2 gearbox)", "6 mm steel rod", "6 x 60 (turbine)\n6 x ~40 (gear shafts)"),
    ("626 bearing", tube(9.5, 3.0, 6.0), "#e5e7eb", "2 (+4 gearbox)", "off the shelf", "6 ID x 19 OD x 6\ndegrease, 1 drop light oil"),
    ("Pinion 12T", step("gear-pinion-12t"), "#a78bfa", "2", "PETG or PLA", "module 1, 14 OD x 8\nherringbone, 6 mm bore"),
    ("Wheel 60T", step("gear-wheel-60t"), "#7c3aed", "1", "PLA (FDM)", "62 OD x 8, stage 1 (5:1)\n6 mm bore"),
    ("Wheel 54T", step("gear-wheel-54t"), "#6d28d9", "1", "PLA (FDM)", "56 OD x 8, stage 2 (4.5:1)\n6 mm bore"),
    ("Spin / gear stand", step("spin-fixture-6mm"), "#94a3b8", "1-2", "PLA (FDM)", "150 x 70 x 60; two 626 pockets\nspin tests, then gear shafts"),
    ("M4 bolts", tube(2.0, 0.0, 65.0) if False else mesh(Cylinder(2.0, 65.0)), "#475569", "4 + nuts", "steel", "M4 x 65, 4 nuts, 8 washers\n4 wave/spring washers"),
    ("O-ring", mesh(Cylinder(28.0, 2.0) - Cylinder(26.0, 2.0)), "#e11d48", "1", "nitrile (kit)", "2.0 mm cord, ~52 ID\ncap / nozzle-plate joint"),
]


def draw(ax, m, colour):
    v = m.vertices
    pts = np.column_stack([v[:, 0], v[:, 1], v[:, 2]])
    n = m.face_normals
    shade = 0.38 + 0.62 * np.abs(n @ LIGHT)
    rgb = np.array(matplotlib.colors.to_rgb(colour))
    ax.add_collection3d(Poly3DCollection(pts[m.faces], facecolors=np.clip(rgb * shade[:, None], 0, 1), edgecolors="none"))
    r = max(m.extents) / 2 * 1.02
    ax.set_xlim(-r, r); ax.set_ylim(-r, r); ax.set_zlim(-r, r)
    ax.set_box_aspect((1, 1, 1), zoom=1.25)
    ax.view_init(elev=28, azim=-55)
    ax.set_axis_off()


cols = 4
rows = math.ceil(len(P) / cols)
fig = plt.figure(figsize=(20, 5.6 * rows + 1.5), dpi=110)
fig.suptitle("Air turbine Rev A: every part (6 mm shaft, variant C)", fontsize=24, weight="bold", y=0.995)
for i, (name, m, c, qty, mat, dims) in enumerate(P):
    ax = fig.add_subplot(rows, cols, i + 1, projection="3d")
    draw(ax, m, c)
    ax.set_title(f"{name}   x{qty}", fontsize=15, weight="bold", pad=-4)
    ax.text2D(0.5, -0.02, f"{mat}\n{dims}", transform=ax.transAxes, ha="center", va="top", fontsize=11.5, color="#334155")
fig.subplots_adjust(left=0.01, right=0.99, top=0.95, bottom=0.04, hspace=0.45, wspace=0.05)
fig.savefig(OUT / "parts-sheet.png")
print(OUT / "parts-sheet.png")

# ------------------------------------------------------------------ 6 vs 8 comparison
rows = [
    ("Bearing", "626: 6 x 19 x 6", "608: 8 x 22 x 7", "6"),
    ("Bearing pitch dia (sets speed limit + drag)", "12.5 mm", "15 mm", "6"),
    ("Speed factor n x dm at 45k rpm", "0.56 M", "0.68 M (+20%)", "6"),
    ("Speed factor at 70k rpm", "0.88 M", "1.05 M", "6"),
    ("Catalogue speed limit (oil, approx)", "~40k rpm", "~34k rpm", "6"),
    ("Bearing drag (scales with dm)", "baseline", "~+20%", "6"),
    ("12T pinion wall (root 9.5 mm)", "1.75 mm, printable", "0.75 mm, not printable", "6"),
    ("Rotor hub boss", "9.5 mm, 1.6 mm wall", "needs ~12 mm boss", "6"),
    ("Rotor bore stress", "baseline", "about the same (+1-2%)", "tie"),
    ("Shaft bending critical speed, 33 mm span", "~280k rpm (6x margin)", "~500k rpm", "8, but 6 is plenty"),
    ("Torque capacity vs 0.14 N.m needed", "huge margin", "huge margin", "tie"),
    ("In the kit", "yes (confirm 626 count: 6)", "yes", "check"),
]
fig, ax = plt.subplots(figsize=(18, 9.5), dpi=110)
ax.axis("off")
ax.set_title("Shaft: 6 mm vs 8 mm.  Decision: 6 mm (locked Dec 5)", fontsize=22, weight="bold", loc="left")
hdr = ["", "6 mm shaft", "8 mm shaft", "Better"]
xs = [0.0, 0.40, 0.63, 0.86]
y = 0.95
for x, h in zip(xs, hdr):
    ax.text(x, y, h, fontsize=15, weight="bold", transform=ax.transAxes)
y -= 0.07
for i, r in enumerate(rows):
    if i % 2 == 0:
        ax.add_patch(plt.Rectangle((-0.01, y - 0.025), 1.02, 0.07, transform=ax.transAxes, color="#f1f5f9", zorder=0))
    for j, (x, cell) in enumerate(zip(xs, r)):
        col = "#0f172a"
        if j == 3:
            col = "#16a34a" if cell == "6" else ("#64748b" if cell in ("tie",) else "#d97706")
        ax.text(x, y, cell, fontsize=13.5, transform=ax.transAxes, color=col, weight="bold" if j in (0, 3) else "normal")
    y -= 0.07
ax.text(0.0, y - 0.02, "Why it matters: the turbine runs 45-70k rpm, past both bearings' catalogue limits. The smaller 626 is ~20% easier on speed and drag,\n"
        "and only a 6 mm bore leaves the gear pinion a printable wall. Stiffness and torque don't separate them.",
        fontsize=13, transform=ax.transAxes, color="#334155", va="top")
fig.savefig(OUT / "shaft-6-vs-8.png", bbox_inches="tight")
print(OUT / "shaft-6-vs-8.png")

# ------------------------------------------------------------------ assembly steps
steps = [
    "Prep the cap: drill/clean the 11.1 mm hole, tap 1/4\" NPT, tap the M5 port. Thread in the inlet fitting with PTFE tape.",
    "Prep rotors: ream bores to a light press on the 6 mm shaft. Wrap CF under tension, wick CA, cure. Static-balance all 3, keep the best.",
    "Degrease both 626 bearings, 1 drop of light oil each. Press one into the nozzle plate's blind pocket (dab of CA on the outer race).",
    "Lay the O-ring in the nozzle plate groove. Bolt the cap on last (step 9) so you can see inside until then.",
    "Shaft into the front bearing. Slide rotor 1 on until its hub touches the bearing's inner race. Thin CA.",
    "Ring 1 over rotor 1, onto the nozzle plate. Check the rotor spins without touching.",
    "Spacer onto the shaft, then the redirect stator onto ring 1 (spacer passes through the stator's centre hole).",
    "Rotor 2 onto the shaft against the spacer. Ring 2 over it. Press the rear 626 into the outlet plate and slide it on.",
    "4 x M4 bolts through everything, wave washer under each nut, snug evenly in a cross pattern. Spin by hand: free, no rub, ~0.1 mm end play (sand the spacer if tight).",
    "Pinion on the shaft tail. Gear stand: 60T + 12T on shaft 2, 54T on shaft 3, generator coupled to shaft 3.",
    "Before air: clamp to the bench, containment ring + shield on, load resistor connected. First run at low pressure.",
]
img = plt.imread(str(ROOT / "cad" / "turbine" / "exploded-2stage.png"))
fig = plt.figure(figsize=(22, 15), dpi=110)
ax0 = fig.add_axes([0.0, 0.40, 1.0, 0.58]); ax0.imshow(img); ax0.axis("off")
ax1 = fig.add_axes([0.02, 0.0, 0.96, 0.40]); ax1.axis("off")
ax1.text(0, 0.98, "How it goes together (front to back)", fontsize=20, weight="bold", va="top")
y = 0.88
for i, s_ in enumerate(steps, 1):
    ax1.text(0.0, y, f"{i}", fontsize=14, weight="bold", color="white", va="top",
             bbox=dict(boxstyle="circle,pad=0.3", fc="#0f172a"))
    ax1.text(0.03, y, s_, fontsize=13.5, va="top", color="#0f172a")
    y -= 0.08
fig.savefig(OUT / "assembly-steps.png", bbox_inches="tight")
print(OUT / "assembly-steps.png")
