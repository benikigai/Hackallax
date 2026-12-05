#!/usr/bin/env python3
"""Single-stage herringbone drive from the turbine to the organizer dyno (Baldor DC motor, 2500 rpm rated).

Their generator shaft carries a printed 6-lobe "pinwheel" male hub inside a printed adapter flange with
brass heat-set inserts. We supply the female socket and bolt our housing to their inserts.

Spline and mount numbers come from the organizer doc "Hackallax Challenge Specs" and its Spline Geometry.step.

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

# ---- their spline hub (Hackallax Challenge Specs doc + Spline Geometry.step, checked Dec 5) ----
# Male hub: 6 straight-sided teeth, major 32.0, minor 28.0, tooth 7.0 wide, 33 mm proud of the mount face.
# Our female socket per the spec: 0.25 mm clearance on every face.
LOBES = 6
SOCK_ID = 28.5               # minor diameter of the socket (bore)
SLOT_W = 7.5                 # slot width, parallel sides
SLOT_D = (32.5 - SOCK_ID) / 2  # slots run out to the 32.5 major diameter
SOCK_DEPTH = 32.0            # socket depth (hub is 33 long, so the socket mouth sits ~1.5 mm off the face)
SOCK_OD = 44.0               # our wall; their reference socket is 34 OD (0.75 mm over the slots), too thin for PLA
SOCK_FLOOR = 3.0
# ---- motor mount face (spec gives the SMALL-motor mount; Baldor mount assumed the same until confirmed) ----
FACE_D = 150.0               # round flat face
FLANGE_BC = 130.0            # 4 x M5 threaded inserts, 90 deg apart, 6.7 mm long
FLANGE_HOLE = 5.5            # M5 clearance
FLANGE_N = 4
FLANGE_PLATE_T = 8.0
# Axial layout: wheel z 0..W, socket floor W..W+3, socket mouth at W+3+32; mount face 1.5 mm beyond.
Z_FACE = W + SOCK_FLOOR + SOCK_DEPTH + 1.5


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
    boss = zc(SOCK_OD / 2, W - 0.5, W + SOCK_FLOOR + SOCK_DEPTH) - zc(SOCK_ID / 2, W + SOCK_FLOOR, W + SOCK_FLOOR + SOCK_DEPTH + 1)
    for k in range(LOBES):
        a = 360.0 / LOBES * k
        boss -= Rot(0, 0, a) * Pos(SOCK_ID / 2 + SLOT_D / 2 - 0.5, 0, W + SOCK_FLOOR + SOCK_DEPTH / 2 + 0.5) * Box(SLOT_D + 1, SLOT_W, SOCK_DEPTH + 1)
    boss -= zc(cad.SHAFT_D / 2 + cad.FIT_BORE / 2, W - 1, W + 4)
    return boss


def make_wheel_socket():
    """Wheel + socket printed as one part (mesh union). The wheel is carried and centred by their spline
    hub (0.25 mm clearance), so it needs no shaft or bearings of its own; it floats axially on the
    spline, which lets the herringbone centre itself."""
    g = trimesh.boolean.union([wheel_mesh(), cad.mesh_of(socket_boss())], engine="manifold")
    return g


def make_flange_plate():
    """Plate that bolts flat to their mount face (4 x M5 on 130 BC) and carries the turbine end of the
    drive: a 626 bearing pocket on the pinion shaft at the centre distance. The socket boss passes
    through the centre hole to their hub."""
    _, b_od, b_w = cad.bearing()
    z0, z1 = Z_FACE - FLANGE_PLATE_T, Z_FACE
    p = zc(FACE_D / 2, z0, z1) + Pos(0, CD / 2, (z0 + z1) / 2) * Box(40, CD, FLANGE_PLATE_T) + zc(20, z0, z1, 0, CD)
    p -= zc(SOCK_OD / 2 + 1.5, z0 - 1, z1 + 1)
    for k in range(FLANGE_N):
        a = math.radians(90 * k)
        p -= zc(FLANGE_HOLE / 2, z0 - 1, z1 + 1, FLANGE_BC / 2 * math.cos(a), FLANGE_BC / 2 * math.sin(a))
    p -= zc(b_od / 2 + 0.1, z0 - 1, z0 + b_w, 0, CD)                          # 626 pocket, wheel side
    p -= zc(4.0, z0 - 1, z1 + 1, 0, CD)                                        # shaft clearance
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
            "note": "wheel is STL only (OCC twist-extrude fails at 240T); socket-boss.step is its CAD reference", "source": "Hackallax Challenge Specs (organizer Google Doc) + Spline Geometry.step", "open": ["Baldor mount face assumed same as small-motor mount (150 face, 4xM5 on 130 BC)", "turbine housing to plate standoffs"], "z_mount_face": Z_FACE, "parts": info}
    (OUT / "spec.json").write_text(json.dumps(spec, indent=1))


if __name__ == "__main__":
    main()
