#!/usr/bin/env python3
"""Whole-system renders on the bench mount: exploded view, step-by-step assembly, final view.

Reads the STEP files from make_turbine_cad.py and make_turbine_mount.py plus cad/turbine/system.json.
Writes docs/system-exploded.png, docs/assembly-sequence.png, docs/system-final.png and
docs/steps/step-N.png.
"""
import json
import math
import sys
import tempfile
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import trimesh
from build123d import import_step, export_stl, Cylinder, Pos

ROOT = Path(__file__).resolve().parent.parent
STEP = ROOT / "cad" / "turbine" / "step"
DOCS = ROOT / "docs"
sys.path.insert(0, str(ROOT / "tools"))
import make_turbine_cad as cad  # noqa: E402

S = json.loads((ROOT / "cad" / "turbine" / "system.json").read_text())
_, B_OD, B_W = cad.bearing()
LIGHT = np.array([0.35, -0.55, 0.75]); LIGHT /= np.linalg.norm(LIGHT)
ROT45 = trimesh.transformations.rotation_matrix(math.radians(S["clock_deg"]), [0, 0, 1])


def mesh(shape, tol=0.12):
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "m.stl"
        export_stl(shape, str(p), tolerance=tol, angular_tolerance=0.35)
        return trimesh.load(p, force="mesh")


def load(name, at=(0, 0, 0), clock=False):
    m = mesh(import_step(str(STEP / f"{name}.step")))
    if clock:
        m.apply_transform(ROT45)
    m.apply_translation(at)
    return m


def zc(r, x, y, z0, z1, ri=0.0):
    s = Pos(x, y, (z0 + z1) / 2) * Cylinder(r, z1 - z0)
    if ri:
        s -= Pos(x, y, (z0 + z1) / 2) * Cylinder(ri, z1 - z0 + 1)
    return mesh(s)


def bearing(x, y, z0):
    return zc(B_OD / 2, x, y, z0, z0 + B_W, cad.SHAFT_D / 2)


# ---------------------------------------------------------------- parts: name -> (mesh, colour, group, label)
Zg1, Zg2 = S["Z_G1"], S["Z_G2"]
Yi, Yo = S["Y_INT"], S["Y_OUT"]
bolts = [zc(2.0, cad.R_BOLT * math.cos(math.radians(45 + 90 * k)), cad.R_BOLT * math.sin(math.radians(45 + 90 * k)),
            -39.0, S["Z_FL"][1] + 2) for k in range(4)]
bolt = trimesh.util.concatenate(bolts)
P = {
    "mount": (load("bench-mount"), "#cbd5e1", "mount", "Bench mount\n(C-clamp to bench)"),
    "shaft": (load("shaft-turbine-6x65"), "#3b82f6", "rotor", "6 mm shaft"),
    "rotor-1": (load("rotor-1", clock=True), "#10b981", "rotor", "Rotor 1"),
    "spacer": (load("rotor-spacer"), "#a3e635", "rotor", "Spacer"),
    "rotor-2": (load("rotor-2", clock=True), "#059669", "rotor", "Rotor 2"),
    "cap": (load("inlet-cap", clock=True), "#94a3b8", "stack", "Inlet cap"),
    "nozzle": (load("nozzle-plate", clock=True), "#f59e0b", "stack", "Nozzle plate"),
    "brg-f": (bearing(0, 0, cad.Z_NOZ_FACE - B_W), "#e5e7eb", "stack", ""),
    "ring-1": (load("rotor-ring-1", clock=True), "#e2e8f0", "stack", "Ring 1"),
    "stator": (load("stator-redirect", clock=True), "#f97316", "stack", "Stator"),
    "ring-2": (load("rotor-ring-2", clock=True), "#e2e8f0", "stack", "Ring 2"),
    "brg-r": (bearing(0, 0, cad.Z_EXH_2), "#e5e7eb", "stack", ""),
    "outlet": (load("exhaust-outlet-vanes-2stage", clock=True), "#475569", "stack", "Outlet plate"),
    "bolts": (bolt, "#334155", "stack", "4 x M4 rod"),
    "pin-a": (load("gear-pinion-12t", (0, 0, Zg1)), "#a78bfa", "gear", "13a"),
    "w60": (load("gear-wheel-60t", (0, Yi, Zg1)), "#7c3aed", "gear", "60T"),
    "pin-b": (load("gear-pinion-12t", (0, Yi, Zg2)), "#a78bfa", "gear", ""),
    "w54": (load("gear-wheel-54t", (0, Yo, Zg2)), "#6d28d9", "gear", "54T"),
    "shaft-i": (load("shaft-intermediate-6x36"), "#3b82f6", "gear", ""),
    "shaft-o": (load("shaft-output-6x73"), "#3b82f6", "gear", ""),
    "brg-g": (trimesh.util.concatenate([bearing(0, Yi, S["Z_FL"][1] - B_W), bearing(0, Yi, S["Z_RP"][0]),
                                        bearing(0, Yo, S["Z_RP"][0]), bearing(0, Yo, S["Z_GP"][0])]), "#e5e7eb", "gear", ""),
    "coupler": (load("coupler-5x6"), "#fbbf24", "gen", "Coupler"),
    "gen": (load("generator-placeholder"), "#1f2937", "gen", "Generator\n(TBD)"),
    "ring": (load("burst-ring-4in-sch40"), "#9ca3af", "safety", "4 in Sch 40\nburst ring"),
    "shield": (load("shield-pc-3mm"), "#bae6fd", "safety", "3 mm PC shield"),
    "fitting": (trimesh.util.concatenate([zc(6.5, 0, 0, -62, -34), zc(8.5, 0, 0, -54, -46)]), "#d97706", "air", "1/4 NPT male\n+ PTFE tape"),
    "hose": (trimesh.util.concatenate([zc(6.0, 0, 0, -86, -62), zc(6.5, 0, 0, -150, -86)]), "#dc2626", "air", "110 psi hose\n(quick-connect)"),
}
SHOW_CUT = {"ring", "cap", "nozzle", "ring-1", "stator", "ring-2", "outlet"}


class Scene:
    def __init__(self):
        self.tris, self.cols = [], []

    def add(self, m, colour, off=(0, 0, 0), cut=False, alpha_grey=False):
        m = m.copy()
        if cut:
            m = m.slice_plane([0, 0, 0], [0, 1, 0]) if len(m.faces) else m
            if m is None or len(m.faces) == 0:
                return
        v = m.vertices + np.array(off)
        pts = np.column_stack([v[:, 2], v[:, 1], v[:, 0]])       # render: x = axis, z = up
        n = m.face_normals[:, [2, 1, 0]]
        shade = 0.42 + 0.58 * np.abs(n @ LIGHT)
        rgb = np.array(matplotlib.colors.to_rgb(colour))
        if alpha_grey:
            rgb = 0.55 * rgb + 0.45 * np.array([0.93, 0.94, 0.96])
        self.tris.append(pts[m.faces])
        self.cols.append(np.clip(rgb[None, :] * shade[:, None], 0, 1))

    def draw(self, ax):
        if self.tris:
            ax.add_collection3d(Poly3DCollection(np.concatenate(self.tris), facecolors=np.concatenate(self.cols), edgecolors="none"))


def setup(ax, xl=(-160, 205), yl=(-80, 110), zl=(-75, 70), elev=22, azim=-62, zoom=1.25, title=""):
    ax.set_xlim(*xl); ax.set_ylim(*yl); ax.set_zlim(*zl)
    ax.set_box_aspect((xl[1] - xl[0], yl[1] - yl[0], zl[1] - zl[0]), zoom=zoom)
    ax.view_init(elev=elev, azim=azim)
    ax.set_axis_off()
    if title:
        ax.set_title(title, fontsize=13, pad=-4, loc="left")


def label(ax, name, off, dz=14, txt=None):
    m = P[name][0]
    c = (m.bounds[0] + m.bounds[1]) / 2 + np.array(off)
    top = m.bounds[1][0] + off[0]
    ax.text(c[2], c[1], top + dz, txt or P[name][3], fontsize=9, ha="center", zorder=50,
            bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.85))


def main():
    # ---------------------------------------------------------------- 1. exploded system
    EXPLODE = {"mount": (0, 0, 0), "rotor": (0, 0, -150), "stack": (0, 0, -150), "gear": (75, 0, 0), "gen": (0, 0, 45),
               "safety": (95, 0, -150), "air": (0, 0, -250)}
    STACK_EX = {"cap": -95, "nozzle": -60, "brg-f": -40, "ring-1": -15, "rotor-1": -15, "stator": 8, "spacer": 8,
                "ring-2": 30, "rotor-2": 30, "brg-r": 50, "outlet": 68, "shaft": 0, "bolts": 0, "fitting": -30, "hose": -30}
    fig = plt.figure(figsize=(24, 13), dpi=110)
    ax = fig.add_subplot(111, projection="3d")
    sc = Scene()
    for nm, (m, c, g, lab) in P.items():
        off = np.array(EXPLODE[g], float)
        off[2] += STACK_EX.get(nm, 0)
        if nm == "shield":
            off = np.array((0, 190, -40), float)
        sc.add(m, c, off, cut=(nm == "ring"))
    sc.draw(ax)
    for nm, dz in (("mount", -95), ("cap", 18), ("nozzle", 18), ("rotor-1", -70), ("stator", 18), ("rotor-2", -70), ("outlet", 18),
                   ("w60", 14), ("w54", 14), ("gen", 14), ("ring", 8), ("fitting", 14), ("hose", 14), ("shield", 10), ("bolts", -88)):
        g = P[nm][2]
        off = np.array(EXPLODE[g], float); off[2] += STACK_EX.get(nm, 0)
        if nm == "shield":
            off = np.array((0, 190, -40), float)
        label(ax, nm, off, dz)
    setup(ax, xl=(-430, 230), yl=(-120, 260), zl=(-80, 190), elev=20, azim=-62, zoom=1.7)
    fig.suptitle("Air turbine Rev A on its bench mount: exploded (air enters from the left)", fontsize=16, y=0.93)
    fig.savefig(DOCS / "system-exploded.png", bbox_inches="tight")
    plt.close(fig)
    print("exploded done")

    # ---------------------------------------------------------------- 2. assembly sequence
    STEPS = [
        ("1. Rotor shaft", ["shaft", "rotor-1", "spacer", "rotor-2"],
         "Ream rotor bores, press + CA rotor 1, spacer, rotor 2 on the 6 mm shaft. CF-wrap both rotors. Balance-check."),
        ("2. Inlet end", ["cap", "nozzle", "brg-f"],
         "Front 626 into the nozzle-plate pocket. O-ring in groove. Cap on. Tap the cap 1/4-18 NPT."),
        ("3. Rotor stack", ["ring-1", "stator", "ring-2"],
         "Shaft into the front bearing. Ring 1 over rotor 1, stator, ring 2 over rotor 2. Spin by hand."),
        ("4. Close the stack", ["brg-r", "outlet", "bolts"],
         "Rear 626 in the outlet plate. 4 x M4 threaded rod through all layers. Snug evenly with wave washers."),
        ("5. Mount", ["mount"],
         "C-clamp the mount to the bench. Turbine bolts to the flange on the same rods (nuts in the counterbores)."),
        ("6. Gearbox", ["pin-a", "w60", "pin-b", "w54", "shaft-i", "shaft-o", "brg-g"],
         "13a on the turbine shaft tail. 60T + 13b on the middle shaft, 54T on the output shaft, 4 x 626 in the pockets."),
        ("7. Generator", ["coupler", "gen"],
         "Flexible coupler on the output shaft. Generator on the bracket, slots let you line it up."),
        ("8. Guard + air", ["ring", "shield", "fitting", "hose"],
         "Steel ring in the saddles (zip-tie). PC sheet in its rail. NPT nipple with PTFE tape, hose on, whip-tie to the anchor."),
    ]
    fig = plt.figure(figsize=(24, 26), dpi=90)
    done = []
    STEP_DIR = DOCS / "steps"
    STEP_DIR.mkdir(exist_ok=True)
    for i, (title, new, note) in enumerate(STEPS):
        for target in ("grid", "single"):
            if target == "grid":
                a = fig.add_subplot(4, 2, i + 1, projection="3d")
            else:
                f1 = plt.figure(figsize=(12, 7), dpi=110)
                a = f1.add_subplot(111, projection="3d")
            s = Scene()
            for nm in done:
                s.add(P[nm][0], P[nm][1], cut=(nm in SHOW_CUT and i >= 4), alpha_grey=True)
            for nm in new:
                s.add(P[nm][0], P[nm][1], cut=(nm in SHOW_CUT and i >= 4 and nm == "ring"))
            s.draw(a)
            if i < 4:
                setup(a, xl=(-75, 85), yl=(-50, 50), zl=(-50, 50), elev=20, azim=-60, zoom=1.2, title=title)
            else:
                setup(a, xl=(-160, 205), yl=(-80, 110), zl=(-75, 70), elev=24, azim=-60, zoom=1.25, title=title)
            a.text2D(0.02, 0.02, note, transform=a.transAxes, fontsize=11 if target == "grid" else 12, wrap=True)
            if target == "single":
                f1.savefig(STEP_DIR / f"step-{i + 1}.png", bbox_inches="tight")
                plt.close(f1)
        done += new
        print("step", i + 1)
    fig.suptitle("Assembly, step by step (new parts in colour, earlier parts faded)", fontsize=18, y=0.995)
    fig.tight_layout()
    fig.savefig(DOCS / "assembly-sequence.png", bbox_inches="tight")
    plt.close(fig)

    # ---------------------------------------------------------------- 3. final view
    fig = plt.figure(figsize=(20, 10), dpi=110)
    a1 = fig.add_subplot(1, 2, 1, projection="3d")
    s = Scene()
    for nm, (m, c, g, lab) in P.items():
        s.add(m, c)
    s.draw(a1)
    setup(a1, xl=(-160, 205), yl=(-80, 110), zl=(-75, 70), elev=26, azim=-58, zoom=1.3, title="Ready to run (guard on)")
    a2 = fig.add_subplot(1, 2, 2, projection="3d")
    s = Scene()
    for nm, (m, c, g, lab) in P.items():
        if nm == "shield":
            continue
        s.add(m, c, cut=nm in SHOW_CUT)
    s.draw(a2)
    setup(a2, xl=(-160, 205), yl=(-80, 110), zl=(-75, 70), elev=12, azim=-80, zoom=1.3, title="Same, cut open: ring, stack and gear train")
    fig.tight_layout()
    fig.savefig(DOCS / "system-final.png", bbox_inches="tight")
    print("final done")


if __name__ == "__main__":
    main()
