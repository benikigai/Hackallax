#!/usr/bin/env python3
"""2D engineering drawings (plan view + section A-A, key dimensions) per component, as SVG and PNG."""
from pathlib import Path
import tempfile
import numpy as np
import matplotlib
matplotlib.use("Agg")
matplotlib.rcParams["svg.fonttype"] = "none"
matplotlib.rcParams["svg.hashsalt"] = "turbine"
matplotlib.rcParams["hatch.linewidth"] = 0.4
import matplotlib.pyplot as plt
from matplotlib.path import Path as MP
from matplotlib.patches import PathPatch
import trimesh
from shapely.geometry import Polygon as SP
from build123d import import_step, export_stl

ROOT = Path(__file__).resolve().parent.parent
STEP = ROOT / "cad" / "turbine" / "step"
OUT = ROOT / "docs" / "drawings"
OUT.mkdir(parents=True, exist_ok=True)

PARTS = {
    "inlet-cap": ("Inlet cap", "PLA, 40% infill, 4 walls. Qty 1",
                  ["OD 76, 4 x 4.4 thru on 66 BC", "Plenum 50 dia x 11 deep", "NPT boss 22 OD x 14; drill 11.1 (7/16), tap 1/4-18 NPT",
                   "M5 pressure tap: drill 4.2, tap M5 (radial, 45 deg)"]),
    "nozzle-plate": ("Nozzle plate (inlet nozzles)", "PLA, 40% infill, 4 walls. Qty 1",
                     ["OD 76 x 6 plate + 26 dia x 6 closed boss", "4 nozzles 2.1 dia, 20 deg to face, exit on R16 at 45/135/225/315",
                      "626 pocket 19.15 dia x 6 (blind), downstream face", "O-ring groove R26.0-28.6 x 1.5 deep (2 mm cord)"]),
    "rotor-1": ("Rotor 1", "PLA 100% infill, then CF wrap. Qty 3 (pick best)",
                ["Printed OD 40.0, CF wrap to ~43", "Blades R13.5-18.5, 24 buckets 24/24 deg, chord 6",
                 "Bore 6.2 printed, ream to light press on 6 mm", "Hub boss 9.5 dia x 7; 2 mm cross-pin hole", "CF lock groove 0.4 deep on OD"]),
    "rotor-2": ("Rotor 2", "PLA 100% infill, then CF wrap. Qty 3 (pick best)",
                ["Same envelope as rotor 1", "24 buckets 54/54 deg", "Bore 6.2 printed, ream to light press"]),
    "rotor-ring-1": ("Ring 1 / Ring 2 (enclosure)", "PLA, 40% infill. Qty 2",
                     ["OD 76, ID 45, thickness 7", "4 x 4.4 thru on 66 BC", "1 mm radial gap to CF-wrapped rotor"]),
    "stator-redirect": ("Redirect stator", "PLA, 40% infill. Qty 1",
                        ["OD 76 x 7", "20 vanes R13.5-18.5, 33 deg in / 25 deg out", "Centre bore 10.6 = sleeve seal round 9.5 spacer"]),
    "rotor-spacer": ("Rotor spacer", "PLA 100% (or 9.5 OD brass tube). Qty 1",
                     ["OD 9.5, ID 6.2, length 7.0", "Sand to length for ~0.1 mm end play"]),
    "exhaust-outlet-vanes-2stage": ("Outlet plate (outlet vanes + rear bearing)", "PLA, 40% infill. Qty 1",
                                    ["OD 76 x 8", "12 radial vanes 1.6 thick, R13-22.5", "626 pocket 19.15 dia x 6, 8 dia shaft exit"]),
    "gear-pinion-12t": ("Pinion 12T", "PETG preferred. Qty 2", ["Module 1, 12 teeth, 20 deg PA", "Herringbone 25 deg, face 8", "Bore 6.2"]),
    "gear-wheel-60t": ("Wheel 60T", "PLA. Qty 1", ["Module 1, 60 teeth, PCD 60, OD 62", "Face 8, bore 6.2", "Centre distance to 12T: 36.0"]),
    "gear-wheel-54t": ("Wheel 54T", "PLA. Qty 1", ["Module 1, 54 teeth, PCD 54, OD 56", "Face 8, bore 6.2", "Centre distance to 12T: 33.0"]),
    "spin-fixture-6mm": ("Spin / gear stand", "PLA, 25% infill. Qty 1-2",
                         ["Base 150 x 70 x 6, 2 x M5 clamp slots", "Uprights with 626 pockets, shaft CL at 40", "Guard slots for 3 mm polycarbonate"]),
}


def mesh(name):
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "m.stl"
        export_stl(import_step(str(STEP / f"{name}.step")), str(p), tolerance=0.03, angular_tolerance=0.15)
        return trimesh.load(p, force="mesh")


def polys(sec, proj):
    loops = [SP(proj(e)).buffer(0) for e in sec.discrete if len(e) > 3]
    shape = None
    for lp in sorted(loops, key=lambda g: -g.area):
        shape = lp if shape is None else shape.symmetric_difference(lp)
    return [g for g in getattr(shape, "geoms", [shape]) if g is not None and g.geom_type == "Polygon" and not g.is_empty]


def draw_polys(ax, ps, fc, hatch=None):
    for g in ps:
        g = g.simplify(0.04, preserve_topology=True)
        rings = [np.asarray(g.exterior.coords)] + [np.asarray(i.coords) for i in g.interiors]
        verts = np.concatenate(rings)
        codes = np.concatenate([[MP.MOVETO] + [MP.LINETO] * (len(r) - 2) + [MP.CLOSEPOLY] for r in rings])
        ax.add_patch(PathPatch(MP(verts, codes), fc=fc, ec="#0f172a", lw=0.7, hatch=hatch))


def dim(ax, p0, p1, text, off, horiz=True):
    (x0, y0), (x1, y1) = p0, p1
    if horiz:
        y = off
        ax.annotate("", (x0, y), (x1, y), arrowprops=dict(arrowstyle="<->", lw=0.8, color="#1d4ed8"))
        ax.plot([x0, x0], [y0, y], lw=0.4, color="#1d4ed8"); ax.plot([x1, x1], [y1, y], lw=0.4, color="#1d4ed8")
        ax.text((x0 + x1) / 2, y, text, ha="center", va="bottom", fontsize=9, color="#1d4ed8")
    else:
        x = off
        ax.annotate("", (x, y0), (x, y1), arrowprops=dict(arrowstyle="<->", lw=0.8, color="#1d4ed8"))
        ax.plot([x0, x], [y0, y0], lw=0.4, color="#1d4ed8"); ax.plot([x1, x], [y1, y1], lw=0.4, color="#1d4ed8")
        ax.text(x, (y0 + y1) / 2, text, ha="left", va="center", fontsize=9, color="#1d4ed8", rotation=90)


for name, (title, mat, notes) in PARTS.items():
    m = mesh(name)
    m.apply_translation([-(m.bounds[0][0] + m.bounds[1][0]) / 2, -(m.bounds[0][1] + m.bounds[1][1]) / 2, -m.bounds[0][2]])
    lo, hi = m.bounds
    T = hi[2]
    fig = plt.figure(figsize=(11, 8.5))
    axp = fig.add_axes([0.04, 0.30, 0.46, 0.62]); axs = fig.add_axes([0.53, 0.30, 0.44, 0.62])
    # plan view: section at mid-height (for blades) seen from +Z
    zcut = T * 0.5 if "fixture" not in name else 3.0
    sec = m.section(plane_origin=[0, 0, zcut], plane_normal=[0, 0, 1])
    if sec is not None:
        draw_polys(axp, polys(sec, lambda e: list(zip(e[:, 0], e[:, 1]))), "#e2e8f0")
    W, H = hi[0] - lo[0], hi[1] - lo[1]
    dim(axp, (lo[0], hi[1]), (hi[0], hi[1]), f"{W:.1f}", hi[1] + 0.12 * max(W, H))
    if "fixture" in name:
        dim(axp, (hi[0], lo[1]), (hi[0], hi[1]), f"{H:.1f}", hi[0] + 0.06 * W, horiz=False)
    axp.axhline(0, color="#dc2626", lw=0.6, ls="-.")
    axp.text(lo[0], 0, "A", color="#dc2626", fontsize=11, weight="bold", ha="right")
    axp.set_title(f"Plan (cut at z = {zcut:.1f})", fontsize=11)
    # section A-A on y = 0
    sec2 = m.section(plane_origin=[0, 0.01, 0], plane_normal=[0, 1, 0])
    if sec2 is not None:
        draw_polys(axs, polys(sec2, lambda e: list(zip(e[:, 0], e[:, 2]))), "#cbd5e1", hatch="////")
    dim(axs, (hi[0], 0), (hi[0], T), f"{T:.1f}", hi[0] + 0.08 * W, horiz=False)
    axs.set_title("Section A-A", fontsize=11)
    for a in (axp, axs):
        a.set_aspect("equal"); a.autoscale_view(); a.margins(0.18); a.axis("off")
    axp.set_xlim(lo[0] - 0.15 * W, hi[0] + 0.15 * W); axp.set_ylim(lo[1] - 0.15 * H, hi[1] + 0.25 * max(W, H))
    axs.set_xlim(lo[0] - 0.1 * W, hi[0] + 0.25 * W); axs.set_ylim(-0.3 * max(W, T), T + 0.3 * max(W, T))
    # title block + notes
    tb = fig.add_axes([0.03, 0.02, 0.94, 0.24]); tb.axis("off")
    tb.add_patch(plt.Rectangle((0, 0), 1, 1, fill=False, lw=1.2, transform=tb.transAxes))
    tb.text(0.015, 0.86, title, fontsize=16, weight="bold", transform=tb.transAxes, va="top")
    tb.text(0.015, 0.58, mat, fontsize=11, transform=tb.transAxes, va="top")
    tb.text(0.015, 0.36, "Hackallax air turbine Rev A  |  units mm  |  from cad/turbine/step/" + name + ".step",
            fontsize=9, color="#475569", transform=tb.transAxes, va="top")
    tb.text(0.015, 0.16, "FDM holes print ~0.2 undersize: nominal bores are +0.2 in CAD, ream to fit.", fontsize=9, color="#475569", transform=tb.transAxes, va="top")
    for i, n in enumerate(notes):
        tb.text(0.52, 0.88 - i * 0.18, "- " + n, fontsize=10.5, transform=tb.transAxes, va="top")
    fig.savefig(OUT / f"{name}.svg")  # then run tools/lean_svg.py on it
    fig.savefig(OUT / f"{name}.png", dpi=110)
    plt.close(fig)
    print(name, (OUT / f"{name}.svg").stat().st_size // 1024, "KB")
