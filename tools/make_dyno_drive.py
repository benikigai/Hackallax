#!/usr/bin/env python3
"""Single-stage herringbone drive from the turbine to the organizer dyno (Baldor DC motor, 2500 rpm rated).

Their generator shaft carries a printed 6-lobe "pinwheel" male hub inside a printed adapter flange with
brass heat-set inserts. We supply the female socket and bolt our housing to their inserts.

ALL interface dimensions below marked PLACEHOLDER come from Ben's photos, not from the organizer
cross-section drawing. Replace them from the drawing, then rerun: python3 tools/make_dyno_drive.py

Frame: generator axis = Z (pointing at the generator, +Z), wheel centre at the origin; the turbine
axis is parallel, offset +Y by the centre distance.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
import trimesh
from shapely.geometry import Point, Polygon

from build123d import Box, Cylinder, Pos, Rot, export_step

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import make_turbine_cad as cad  # noqa: E402

OUT = cad.OUT / "dyno-drive"
M = 1.0                      # module (0.75 leaves <1 mm of PETG round a 6 mm bore on a 12T pinion)
Z_PIN, Z_WHEEL = 12, 240     # 20:1 -> generator ~2400 rpm at the turbine peak (10 ohm load)
W = cad.GEAR_W               # 10 mm face
CD = M * (Z_PIN + Z_WHEEL) / 2   # 126 mm centre distance; wheel tip dia 242 mm fits the H2S bed
HELIX = 25.0                 # deg, same as cad.make_herringbone

# ---- their pinwheel coupling (PLACEHOLDER, from photos) ----
LOBES = 6
SOCK_OD = 50.0               # red socket outside diameter
SOCK_ID = 36.0               # bore over the lobe tips (+0.6 clearance on the measured tip diameter)
SLOT_W, SLOT_D = 8.0, 4.5    # slot width and radial depth for each lobe
SOCK_DEPTH = 22.0            # engagement length
# ---- their adapter flange (PLACEHOLDER) ----
FLANGE_BC = 120.0            # bolt circle of the brass inserts we bolt to
FLANGE_HOLE = 4.5            # clearance for M4 (insert size unknown)
FLANGE_N = 4
FLANGE_PLATE_T = 8.0


def zc(r, z0, z1, x=0.0, y=0.0):
    return Pos(x, y, (z0 + z1) / 2) * Cylinder(r, z1 - z0)


def wheel_mesh():
    """240T herringbone wheel as a mesh. OCC cannot twist-extrude an outline this big into a valid solid,
    so we sweep the 2D section in trimesh. Helix hand is OPPOSITE to the pinion (cad.make_herringbone
    twists +), as mating external helical gears need."""
    rp = Z_WHEEL * M / 2
    twist = (W / 2) * math.tan(math.radians(HELIX)) / rp          # rad at the mid plane
    sec = Polygon(cad.involute_outline(Z_WHEEL, M, n_inv=6)).buffer(0)
    sec = sec.difference(Point(0, 0).buffer(cad.SHAFT_D / 2 + cad.FIT_BORE / 2, 48))
    for k in range(6):                                              # same lightening holes as cad.make_herringbone
        a = math.radians(k * 60)
        sec = sec.difference(Point(0.55 * rp * math.cos(a), 0.55 * rp * math.sin(a)).buffer(0.16 * rp, 64))
    path = np.array([[0, 0, 0], [0, 0, W / 2], [0, 0, W]], float)
    g = trimesh.creation.sweep_polygon(sec, path, angles=[0.0, -twist, 0.0])
    g.fix_normals()
    return g


def socket_boss():
    """Female pinwheel socket boss that sits on the back face of the wheel (z = W up)."""
    boss = zc(SOCK_OD / 2, W - 0.5, W + SOCK_DEPTH + 3) - zc(SOCK_ID / 2, W + 3, W + SOCK_DEPTH + 4)
    for k in range(LOBES):
        a = 360.0 / LOBES * k
        boss -= Rot(0, 0, a) * Pos(SOCK_ID / 2 + SLOT_D / 2 - 0.5, 0, W + 3 + SOCK_DEPTH / 2 + 0.5) * Box(SLOT_D + 1, SLOT_W, SOCK_DEPTH + 1)
    boss -= zc(cad.SHAFT_D / 2 + cad.FIT_BORE / 2, W - 1, W + 4)
    return boss


def make_wheel_socket():
    """Wheel + socket printed as one part (mesh union). A 6 mm stub shaft through the centre rides in
    two 626 bearings in our housing."""
    g = trimesh.boolean.union([wheel_mesh(), cad.mesh_of(socket_boss())], engine="manifold")
    return g


def make_flange_plate():
    """Plate that bolts to their adapter inserts; carries the wheel stub bearing and the turbine flange."""
    _, b_od, b_w = cad.bearing()
    span_y = CD + 60
    p = Pos(0, CD / 2, -FLANGE_PLATE_T / 2) * Box(FLANGE_BC + 20, span_y + FLANGE_BC / 2, FLANGE_PLATE_T)
    p -= zc(SOCK_OD / 2 + 2, -FLANGE_PLATE_T - 1, 1)                          # socket passes through to their hub
    for k in range(FLANGE_N):
        a = math.radians(45 + 90 * k)
        p -= zc(FLANGE_HOLE / 2, -FLANGE_PLATE_T - 1, 1, FLANGE_BC / 2 * math.cos(a), FLANGE_BC / 2 * math.sin(a))
    p -= zc(4.5, -FLANGE_PLATE_T - 1, 1, 0, CD)                                # turbine shaft
    return p


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    parts = {"gear-pinion-12t": cad.make_herringbone(Z_PIN, M, W, cad.SHAFT_D),
             "dyno-flange-plate": make_flange_plate(),
             "socket-boss": socket_boss()}
    info = {}
    meshes = {}
    for n, s in parts.items():
        export_step(s, str(OUT / f"{n}.step"))
        bb = s.bounding_box()
        info[n] = {"valid": bool(s.is_valid), "kind": getattr(s, "label", ""), "size_mm": [round(bb.size.X, 1), round(bb.size.Y, 1), round(bb.size.Z, 1)],
                   "volume_cm3": round(s.volume / 1000, 1)}
        meshes[n] = cad.mesh_of(s)
    wheel = make_wheel_socket()
    e = wheel.extents
    info["gear-wheel-240t-socket"] = {"valid": bool(wheel.is_watertight and wheel.is_volume), "kind": "herringbone (mesh sweep, STL only)",
                                      "size_mm": [round(float(v), 1) for v in e], "volume_cm3": round(wheel.volume / 1000, 1)}
    meshes["gear-wheel-240t-socket"] = wheel
    for n, m in meshes.items():
        if n == "socket-boss":
            continue
        lo, hi = m.bounds
        m = m.copy()
        m.apply_translation([-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2]])
        m.export(OUT / f"{n}.stl")
        print(n, info[n])
    spec = {"ratio": Z_WHEEL / Z_PIN, "module": M, "teeth": [Z_PIN, Z_WHEEL], "centre_distance_mm": CD, "face_mm": W,
            "turbine_rpm_at_2400": 2400 * Z_WHEEL / Z_PIN, "helix_deg": HELIX,
            "note": "wheel is STL only (OCC twist-extrude fails at 240T); socket-boss.step is its CAD reference", "placeholders": ["SOCK_*", "SLOT_*", "LOBES", "FLANGE_*"], "parts": info}
    (OUT / "spec.json").write_text(json.dumps(spec, indent=1))


if __name__ == "__main__":
    main()
