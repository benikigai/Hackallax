#!/usr/bin/env python3
"""One-page plan: what we hand in, what to print, what to simulate and how each is proven."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

ROOT = Path(__file__).resolve().parent.parent
fig = plt.figure(figsize=(22, 25), dpi=110)
ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 100); ax.set_ylim(0, 115); ax.axis("off")

DONE, TODO, NEED = "#16a34a", "#d97706", "#dc2626"


def box(x, y, w, h, fc, ec="#334155"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.25,rounding_size=0.8", fc=fc, ec=ec, lw=1.2))


def section(y, title, sub):
    ax.text(2, y, title, fontsize=24, weight="bold", color="#0f172a", va="top")
    ax.text(2, y - 2.3, sub, fontsize=13, color="#475569", va="top")


def table(y0, cols, widths, rows, row_h=3.1, colours=None, fs=11.5):
    x = 2
    xs = []
    for w in widths:
        xs.append(x); x += w
    box(2, y0 - 2.2, sum(widths), 2.2, "#1e293b")
    for cx, c in zip(xs, cols):
        ax.text(cx + 0.6, y0 - 1.1, c, fontsize=12.5, weight="bold", color="white", va="center")
    y = y0 - 2.2
    for i, r in enumerate(rows):
        fc = "#f8fafc" if i % 2 == 0 else "#eef2f7"
        box(2, y - row_h, sum(widths), row_h, fc, ec="#cbd5e1")
        for j, (cx, cell) in enumerate(zip(xs, r)):
            col = "#0f172a"
            if colours and j == len(r) - 1:
                col = colours[i]
            ax.text(cx + 0.6, y - row_h / 2, cell, fontsize=fs, va="center", color=col,
                    weight="bold" if (colours and j == len(r) - 1) or j == 0 else "normal")
        y -= row_h
    return y


ax.text(2, 113, "Air turbine: what we hand in, what we print, what we simulate", fontsize=30, weight="bold", va="top")
ax.text(2, 109.6, "Rev A, variant C (2 rotors + redirect stator). Due Sun Dec 6, 2:00 PM PT. Live 30 s air test 3:00 PM.", fontsize=15, color="#475569", va="top")

# 1. deliverables
section(106, "1. What we hand in (Sunday 2 PM)", "Each item and where it comes from. Repo must be public before submitting.")
rows = [
    ("1-min public demo video", "Film tonight's spin tests + Sunday run; cut in the exploded render", "phone video, media/, cad/turbine/exploded-2stage.png", "film tonight"),
    ("Public GitHub repo", "benikigai/Hackallax with design, code, CAD, test data", "flip to public just before submitting", "Ben flips"),
    ("CAD files", "STEP per part + assemblies, print files", "cad/turbine/step/, cad/turbine/print/", "ready"),
    ("Photos of parts made here", "Every print, CF wrap, assembly; keep timestamps", "media/build/ (phone photos)", "start now"),
    ("Project description + engineering approach", "Hose-matched sizing, 3 variants, risks, test results", "docs/turbine-rev-a.md (+ test numbers)", "draft ready"),
    ("Schematic", "Generator -> load resistor -> scope; air path diagram", "not drawn yet", "to do"),
    ("Motor ready for the live test", "Assembled, balanced, load wired, containment", "the hardware", "tonight + Sun AM"),
]
y = table(102.5, ["Deliverable", "What it shows", "Source file / owner", "Status"], [20, 36, 30, 10], rows,
          colours=[TODO, NEED, DONE, TODO, DONE, NEED, TODO])

# 2. print plan
y -= 3
section(y, "2. What to print, in order (Bambu H2S, PLA, 0.4 mm nozzle)", "Open each .3mf in Bambu Studio, slice, send. Times are rough; trust Bambu Studio's estimate.")
rows = [
    ("1", "plate-1-fastfail", "inlet cap, nozzle plate, 2-3 test rotors", "cap: boss down + tree supports\nplate: flat face down", "~2.5 h", "Flow test: plenum psi"),
    ("1b", "plate-1b-fixtures", "spin fixture 6 mm (8 mm optional)", "flat on bed, 25% infill", "~2 h each", "CF wrap spin test"),
    ("2", "plate-3-rotors", "3 x rotor 1, 3 x rotor 2", "hub down, 100% infill,\nsupports under the 0.5 mm step", "~1.5 h", "Pick best-balanced"),
    ("3", "plate-2-stack", "rings 1-2, stator, outlet plates, spacer", "flat, 40% infill, 4 walls", "~2.5 h", "Full stack"),
    ("4", "plate-4-gears", "2 x 12T pinion, 60T, 54T wheels", "flat, PETG if we have it", "~1 h", "Gear mesh test"),
    ("Sun", "Formlabs SLS (1 run)", "final rotors only, once geometry is proven", "PreForm, STL/3MF", "overnight", "Optional upgrade"),
]
y = table(y - 5, ["#", "File", "Parts", "Orientation / settings", "Time", "Feeds"], [5, 16, 25, 24, 8, 18], rows, row_h=3.6)
ax.text(2.5, y - 1.6, "Run plates 1 and 1b on two printers at once. Laser cutter: 3 mm polycarbonate guard (120 x 80) for the spin fixture.",
        fontsize=12.5, color="#334155", va="top")
y -= 4

# 3. simulation checklist
section(y, "3. What we simulate to show it's optimized, and the bench test that proves each", "Green = done in tools/turbine_sizing.py. Amber = to do. Red = blocked on a missing input.")
rows = [
    ("Nozzle area vs hose", "Sweep throat size; pick max power at the real supply", "4 x 2.1 mm, plenum ~55 psig", "Gauge on M5 port at 110 psi", "done"),
    ("30 s energy", "Tank + regulator + hose blowdown over 30 s", "regulator holds all 30 s", "Log power for the full run", "done"),
    ("Stage count (A/B/C)", "1 rotor vs 2 rotors, at 70k and 45k rpm", "C: 613 W at 64% rim speed", "Run 1-stage, then add stage 2", "done"),
    ("Power vs rpm curve", "Where the power peak sits for each variant", "C flat 45k-60k", "rpm (phone tach) vs load resistor", "done"),
    ("Rotor burst / stress", "Hoop + bore stress vs rpm, cold, with CF wrap", "Jascha's tool, rerun on our rotor", "Spin test to 1.2x speed, shielded", "to do"),
    ("Balance", "Imbalance force vs rpm (0.1 g -> 48 N at 45k)", "done (hand calc)", "Knife-edge check, pick best of 3", "done"),
    ("Gear ratio vs generator", "Match turbine rpm to generator's best rpm and Kv", "need generator spec", "Load sweep: 3 resistor values", "blocked"),
    ("One-passage CFD (optional)", "2D nozzle + blade cascade at real conditions", "Jascha's OpenFOAM cases", "Compare to measured plenum psi", "optional"),
]
y = table(y - 5, ["Question", "What the model does", "Answer so far", "Bench test that proves it", "Status"], [16, 29, 19, 22, 10], rows,
          colours=[DONE, DONE, DONE, DONE, TODO, DONE, NEED, "#64748b"])
ax.text(2.5, y - 1.6, "The one number that calibrates everything: plenum pressure at 110 psi regulated. If it reads ~55 psig, the model holds.",
        fontsize=14, weight="bold", color="#0f172a", va="top")
out = ROOT / "docs" / "build-plan.png"
fig.savefig(out, bbox_inches="tight")
print(out)
