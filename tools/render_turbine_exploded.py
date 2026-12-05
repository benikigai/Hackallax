#!/usr/bin/env python3
"""Assembled (half-cut) and exploded views of the Rev A 2-stage turbine, rendered from the STEP files."""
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
sys.path.insert(0, str(ROOT / "tools"))
import make_turbine_cad as cad  # noqa: E402


def mesh_from_shape(shp, tol=0.08):
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "m.stl"
        export_stl(shp, str(p), tolerance=tol, angular_tolerance=0.3)
        return trimesh.load(p, force="mesh")


def load(name):
    return mesh_from_shape(import_step(str(STEP / f"{name}.step")))


def bearing_mesh(z0):
    _, od, w = cad.bearing()
    b = Pos(0, 0, z0) * (Cylinder(od / 2, w, align=(Align.CENTER, Align.CENTER, Align.MIN))
                         - Cylinder(cad.SHAFT_D / 2, w, align=(Align.CENTER, Align.CENTER, Align.MIN)))
    return mesh_from_shape(b)


# name, mesh, colour, explode offset along axis (mm), cut in half?, label
_, _, bw = cad.bearing()
Z_SHAFT_END = cad.Z_EXH_2 + bw + 2.0
parts = [
    ("inlet-cap", load("inlet-cap"), "#94a3b8", -95, True, "Inlet cap\n1/4\" NPT + plenum"),
    ("nozzle-plate", load("nozzle-plate"), "#f59e0b", -62, True, "Nozzle plate\n4 x 2.1 mm nozzles"),
    ("bearing-front", bearing_mesh(cad.Z_NOZ_FACE - bw), "#e5e7eb", -38, False, "626 bearing\n(blind pocket)"),
    ("rotor-ring-1", load("rotor-ring-1"), "#cbd5e1", -15, True, "Ring 1\n(enclosure)"),
    ("rotor-1", load("rotor-1"), "#10b981", -15, False, "Rotor 1\n+ CF wrap"),
    ("stator-redirect", load("stator-redirect"), "#f97316", 10, True, "Redirect\nstator"),
    ("rotor-spacer", load("rotor-spacer"), "#a3e635", 10, False, "Spacer"),
    ("rotor-ring-2", load("rotor-ring-2"), "#cbd5e1", 35, True, "Ring 2\n(enclosure)"),
    ("rotor-2", load("rotor-2"), "#059669", 35, False, "Rotor 2"),
    ("bearing-rear", bearing_mesh(cad.Z_EXH_2), "#e5e7eb", 55, False, "626 bearing"),
    ("exhaust", load("exhaust-outlet-vanes-2stage"), "#64748b", 72, True, "Outlet vanes\n+ rear bearing hub"),
    ("shaft", load("shaft-6mm-2stage"), "#3b82f6", 0, False, "6 mm shaft"),
]
# gearbox: pinion on the shaft end, 60T wheel beside it, then 12T -> 54T
g_z = Z_SHAFT_END + 4.0
pin = load("gear-pinion-12t"); pin.apply_translation([0, 0, g_z])
w60 = load("gear-wheel-60t"); w60.apply_translation([-36.0, 0, g_z])
pin2 = load("gear-pinion-12t"); pin2.apply_translation([-36.0, 0, g_z + 10])
w54 = load("gear-wheel-54t"); w54.apply_translation([-36.0 + 33.0, 0, g_z + 10])
for nm, m, c, lab in (("pinion", pin, "#a78bfa", "12T pinion"), ("wheel60", w60, "#7c3aed", "60T wheel\n(5:1)"),
                      ("pinion2", pin2, "#a78bfa", ""), ("wheel54", w54, "#6d28d9", "54T wheel (4.5:1)\n-> generator")):
    parts.append((nm, m, c, 110, False, lab))

bolts = []
for k in range(4):
    a = math.radians(k * 90)
    b = Pos(cad.R_BOLT * math.cos(a), cad.R_BOLT * math.sin(a), -24.5) * Cylinder(2.0, 56, align=(Align.CENTER, Align.CENTER, Align.MIN))
    bolts.append(mesh_from_shape(b))

LIGHT = np.array([0.4, -0.6, 0.7]); LIGHT /= np.linalg.norm(LIGHT)


class Scene:
    def __init__(self):
        self.tris, self.cols = [], []

    def add(self, mesh, colour, dz=0.0, cut=False):
        m = mesh.copy()
        if cut:   # housing cut open: drop the half nearest the camera
            m = m.slice_plane([0, 0, 0], [0, 1, 0])
        v = m.vertices
        pts = np.column_stack([v[:, 2] + dz, v[:, 1], v[:, 0]])
        n = m.face_normals[:, [2, 1, 0]]
        shade = 0.40 + 0.60 * np.abs(n @ LIGHT)
        rgb = np.array(matplotlib.colors.to_rgb(colour))
        self.tris.append(pts[m.faces])
        self.cols.append(np.clip(rgb[None, :] * shade[:, None], 0, 1))

    def draw(self, ax):
        pc = Poly3DCollection(np.concatenate(self.tris), facecolors=np.concatenate(self.cols), edgecolors="none")
        ax.add_collection3d(pc)


def setup(ax, xlim, title):
    ax.set_xlim(*xlim); ax.set_ylim(-45, 45); ax.set_zlim(-75, 45)
    span = xlim[1] - xlim[0]
    ax.set_box_aspect((span, 90, 120), zoom=1.35)
    ax.view_init(elev=16, azim=-58)
    ax.set_axis_off()
    ax.set_title(title, fontsize=13, pad=0)


fig = plt.figure(figsize=(22, 15), dpi=120)
ax2 = fig.add_subplot(2, 1, 1, projection="3d")
sc = Scene()
LABEL_BELOW = {"rotor-1", "rotor-2", "rotor-spacer", "bearing-front", "bearing-rear", "wheel60"}
for nm, m, c, dz, cut, lab in parts:
    sc.add(m, c, dz, cut)
    if lab:
        zc = (m.bounds[0][2] + m.bounds[1][2]) / 2 + dz
        if nm == "shaft":
            zc, h = m.bounds[1][2] - 6, 9
        elif nm in LABEL_BELOW:
            h = -52 if nm != "wheel60" else -70
        else:
            h = 44
        ax2.text(zc, 0, h, lab, fontsize=10, ha="center", zorder=20,
                 bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.8))
sc.draw(ax2)
ax2.plot([-140, 200], [0, 0], [0, 0], color="#1e293b", lw=0.6, ls="--")
ax2.text(-150, 0, 6, "air in", fontsize=11)
setup(ax2, (-145, 200), "Exploded, in assembly order (4 x M4 through-bolts and the face O-ring not shown)")

ax1 = fig.add_subplot(2, 2, 3, projection="3d")
sc1 = Scene()
for nm, m, c, dz, cut, lab in parts:
    sc1.add(m, c, 0.0, cut)
for bm in bolts:
    sc1.add(bm, "#475569", 0.0, True)
sc1.draw(ax1)
setup(ax1, (-45, 85), "Assembled, enclosure cut in half")

ax3 = fig.add_subplot(2, 2, 4)
ax3.axis("off")
rows = [
    ("Enclosure", "inlet cap, nozzle plate, ring 1, stator, ring 2, outlet plate: six 76 mm discs, stacked and clamped by 4 x M4 bolts"),
    ("Moving parts", "6 mm shaft with rotor 1, spacer and rotor 2 on it, held between two 626 bearings; the rotor hubs bear on the inner races, so no e-clips"),
    ("Air path", "NPT in -> plenum -> 4 nozzles -> rotor 1 -> stator turns the flow -> rotor 2 -> outlet vanes -> out the back windows"),
    ("Sealing", "only the cap / nozzle-plate joint holds pressure (O-ring). Downstream joints sit near atmospheric"),
    ("Output", "12T pinion on the shaft -> 60T, then 12T -> 54T: 22.5:1, about 2000 rpm out at 45k"),
    ("Size", "stack about 76 mm across x 52 mm long plus the NPT boss; rotors 40 mm printed, about 43 mm with CF wrap"),
]
y = 0.95
for k, v in rows:
    ax3.text(0.0, y, k, fontsize=13, weight="bold", va="top")
    ax3.text(0.22, y, v, fontsize=12, va="top", wrap=True)
    y -= 0.15
fig.suptitle("Hackallax air turbine Rev A, variant C (2 rotors + redirect stator), 76 mm OD stack", fontsize=15)
fig.tight_layout()
out = ROOT / "cad" / "turbine" / "exploded-2stage.png"
fig.savefig(out, bbox_inches="tight")
print(out)
