#!/usr/bin/env python3
"""Half-section drawing of the 2-stage stack (cut on the XZ plane) from the exported STEP files."""
from pathlib import Path
import sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import trimesh
from build123d import import_step, export_stl
import tempfile

ROOT = Path(__file__).resolve().parent.parent
STEP = ROOT / "cad" / "turbine" / "step"
PARTS = [("inlet-cap", "#94a3b8"), ("nozzle-plate", "#f59e0b"), ("rotor-1", "#10b981"), ("rotor-ring-1", "#cbd5e1"),
         ("stator-redirect", "#f97316"), ("rotor-spacer", "#a3e635"), ("rotor-2", "#059669"), ("rotor-ring-2", "#cbd5e1"),
         ("exhaust-outlet-vanes-2stage", "#64748b"), ("shaft-6mm-2stage", "#3b82f6")]
fig, ax = plt.subplots(figsize=(11, 6.5), dpi=160)
for name, col in PARTS:
    shp = import_step(str(STEP / f"{name}.step"))
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "m.stl"
        export_stl(shp, str(p), tolerance=0.02, angular_tolerance=0.1)
        m = trimesh.load(p, force="mesh")
    sec = m.section(plane_origin=[0, 0.001, 0], plane_normal=[0, 1, 0])
    if sec is None:
        continue
    from shapely.geometry import Polygon as SP
    from shapely.ops import unary_union
    loops = [SP(list(zip(e[:, 2], e[:, 0]))).buffer(0) for e in sec.discrete if len(e) > 3]
    # even-odd fill: XOR the loops so holes stay holes
    shape = None
    for lp in sorted(loops, key=lambda g: -g.area):
        shape = lp if shape is None else shape.symmetric_difference(lp)
    geoms = getattr(shape, "geoms", [shape])
    for g in geoms:
        if g.is_empty or g.geom_type != "Polygon":
            continue
        from matplotlib.path import Path as MP
        from matplotlib.patches import PathPatch
        import numpy as np
        rings = [np.asarray(g.exterior.coords)] + [np.asarray(i.coords) for i in g.interiors]
        verts = np.concatenate(rings)
        codes = np.concatenate([[MP.MOVETO] + [MP.LINETO] * (len(r) - 2) + [MP.CLOSEPOLY] for r in rings])
        ax.add_patch(PathPatch(MP(verts, codes), fc=col, ec="k", lw=0.4, alpha=0.9))
    ax.plot([], [], color=col, lw=6, label=name)
ax.set_aspect("equal")
ax.set_xlim(-42, 58)
ax.set_ylim(-42, 42)
ax.set_xlabel("axial z (mm), flow ->")
ax.set_ylabel("radius x (mm)")
ax.set_title("Air turbine Rev A, 2-stage stack, half-section y = 0 (bearings not drawn: 626 in the blind nozzle-plate pocket and the outlet hub)")
ax.legend(fontsize=7, loc="upper left", bbox_to_anchor=(1.01, 1))
ax.grid(alpha=0.2)
out = ROOT / "cad" / "turbine" / "section-2stage.png"
fig.tight_layout()
fig.savefig(out)
print(out)
