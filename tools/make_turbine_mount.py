#!/usr/bin/env python3
"""Bench mount for the Rev A turbine: holds the stack, the 22.5:1 gearbox and the generator on one
printed base that C-clamps to the bench, with saddles for a steel burst ring around the rotor plane.

Frame (same as make_turbine_cad.py): turbine axis = Z (air flows +Z), +X = up, Y = sideways.
The turbine stack is clocked 45 deg about Z on the mount so its M4 bolts sit on the diagonals and
the gear train can run straight out along +Y.

Outputs: cad/turbine/step/{bench-mount, shaft-*, burst-ring, ...}.step, print/bench-mount.stl,
print/plate-5-mount.3mf, and cad/turbine/system.json (positions the renderer reads).
"""
import json
import math
import sys
from pathlib import Path

from build123d import Box, Cylinder, Pos, Rot, export_step, export_stl

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import make_turbine_cad as cad  # noqa: E402

STEP = cad.OUT / "step"
PRINT = cad.OUT / "print"
_, B_OD, B_W = cad.bearing()
POCKET_R = (B_OD + cad.FIT_POCKET) / 2

# ---------------------------------------------------------------- layout (mm)
H = 70.0                    # shaft centre line above the bench
X_BASE = -H                 # base underside
T_BASE = 8.0
X_TOP = X_BASE + T_BASE     # base top surface (-62)
CLOCK = 45.0                # stack rotation on the mount
Z_STACK_END = cad.Z_EXH_2 + B_W + 2.0     # 28.5, outlet plate rear face
STANDOFF = 12.0             # exhaust escapes radially through this gap
Z_FL0 = Z_STACK_END + STANDOFF            # 40.5 turbine flange
Z_FL1 = Z_FL0 + 8.0                        # 48.5
Y_INT = 36.0                # intermediate shaft (12T->60T centre distance)
Y_OUT = Y_INT + 33.0        # output shaft (12T->54T centre distance)
Z_G1 = Z_FL1 + 2.5          # gear plane 1: pinion 13a + wheel 14 (60T)
Z_G2 = Z_G1 + 8.0 + 2.0     # gear plane 2: pinion 13b + wheel 15 (54T)
Z_RP0 = Z_G2 + 8.0 + 3.0    # rear gear plate
Z_RP1 = Z_RP0 + 8.0
Z_GP0 = Z_RP1 + 25.0        # output-shaft second bearing plate
Z_GP1 = Z_GP0 + 6.0
Z_GEN0 = Z_GP1 + 34.0       # generator bracket (coupler lives between)
Z_GEN1 = Z_GEN0 + 6.0
PIPE_OD, PIPE_ID, PIPE_L = 114.3, 102.3, 50.0   # 4 in Sch 40 steel, cut ring
Z_PIPE0 = -18.0
SHAFT_T = (-6.2, Z_G1 + 8.0)                   # turbine shaft, pinion 13a on its tail
SHAFT_I = (Z_FL1 - B_W, Z_RP0 + B_W)           # intermediate: flange pocket -> rear plate pocket
SHAFT_O = (Z_G2 - 0.5, Z_GEN0 - 12.0)          # output: rear plate + bearing plate, coupler at the end


def box(x0, x1, y0, y1, z0, z1):
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(x1 - x0, y1 - y0, z1 - z0)


def zcyl(r, x, y, z0, z1):
    return Pos(x, y, (z0 + z1) / 2) * Cylinder(r, z1 - z0)


def bolt_xy():
    return [(cad.R_BOLT * math.cos(math.radians(CLOCK + 90 * k)), cad.R_BOLT * math.sin(math.radians(CLOCK + 90 * k))) for k in range(4)]


def make_mount():
    m = box(X_BASE, X_TOP, -75, 105, -75, Z_GEN1 + 8)
    # C-clamp / M6 bench-bolt slots in the four corners
    for y in (-62, 92):
        for z in (-62, Z_GEN1 - 4):
            m -= box(X_BASE - 1, X_TOP + 1, y - 3.5, y + 3.5, z - 10, z + 10)
    # cradle under the inlet cap (stack cantilevers off the flange; this takes the hose load)
    cr = box(X_TOP, -24, -30, 30, -34, -26) - zcyl(38.4, 0, 0, -40, -20)
    # saddles for the steel burst ring
    for z0 in (Z_PIPE0 + 2, Z_PIPE0 + PIPE_L - 10):
        cr += box(X_TOP, -36, -50, 50, z0, z0 + 8) - zcyl(PIPE_OD / 2 + 0.3, 0, 0, z0 - 1, z0 + 9)
    m += cr
    # turbine flange + standoffs
    fl = box(X_TOP, 45, -48, Y_INT + 20, Z_FL0, Z_FL1)
    for x, y in bolt_xy():
        fl += zcyl(5.5, x, y, Z_STACK_END, Z_FL0 + 0.1)
    fl -= zcyl(4.5, 0, 0, Z_FL0 - 1, Z_FL1 + 1)                       # turbine shaft clearance
    fl -= zcyl(POCKET_R, 0, Y_INT, Z_FL1 - B_W, Z_FL1 + 1)           # intermediate bearing, opens to gears
    fl -= zcyl(4.0, 0, Y_INT, Z_FL0 - 1, Z_FL1)
    for x, y in bolt_xy():
        fl -= zcyl(cad.BOLT_CLR / 2, x, y, Z_STACK_END - 1, Z_FL1 + 1)
        fl -= zcyl(4.2, x, y, Z_FL1 - 4.0, Z_FL1 + 1)   # nut counterbore: keeps the M4 nuts clear of the 60T wheel
    m += fl
    # rear gear plate: intermediate + output bearings, pockets open toward the gears
    rp = box(X_TOP, 22, Y_INT - 18, Y_OUT + 16, Z_RP0, Z_RP1)
    for y in (Y_INT, Y_OUT):
        rp -= zcyl(POCKET_R, 0, y, Z_RP0 - 1, Z_RP0 + B_W)
        rp -= zcyl(4.0, 0, y, Z_RP0, Z_RP1 + 1)
    m += rp
    # second output bearing plate
    gp = box(X_TOP, 18, Y_OUT - 18, Y_OUT + 18, Z_GP0, Z_GP1) - zcyl(POCKET_R, 0, Y_OUT, Z_GP0 - 1, Z_GP0 + B_W) \
        - zcyl(4.0, 0, Y_OUT, Z_GP0, Z_GP1 + 1)
    m += gp
    # generator bracket: 22 mm pilot hole + slotted M3 on a 25 mm square (adapt once we know the generator)
    gb = box(X_TOP, 30, Y_OUT - 30, Y_OUT + 30, Z_GEN0, Z_GEN1) - zcyl(11.5, 0, Y_OUT, Z_GEN0 - 1, Z_GEN1 + 1)
    for a in (45, 135, 225, 315):
        cx, cy = 17.7 * math.cos(math.radians(a)), Y_OUT + 17.7 * math.sin(math.radians(a))
        gb -= Pos(cx, cy, (Z_GEN0 + Z_GEN1) / 2) * Rot(0, 0, a) * Box(8, 3.4, 10)
    m += gb
    # operator-side polycarbonate shield rail (3 mm sheet drops in) and hose whip anchor
    m += box(X_TOP, X_TOP + 12, -72, -60, -60, 60) - box(X_TOP + 2, X_TOP + 13, -67.7, -64.3, -61, 61)
    m += box(X_TOP, X_TOP + 18, -10, 10, -75, -63) - box(X_TOP + 6, X_TOP + 12, -11, 11, -76, -62)
    return m


def make_shaft(z0, z1, y=0.0):
    return zcyl(cad.SHAFT_D / 2, 0, y, z0, z1)


def make_ring():
    return zcyl(PIPE_OD / 2, 0, 0, Z_PIPE0, Z_PIPE0 + PIPE_L) - zcyl(PIPE_ID / 2, 0, 0, Z_PIPE0 - 1, Z_PIPE0 + PIPE_L + 1)


def main():
    parts = {
        "bench-mount": make_mount(),
        "shaft-turbine-6x65": make_shaft(*SHAFT_T),
        "shaft-intermediate-6x36": make_shaft(*SHAFT_I, y=Y_INT),
        "shaft-output-6x73": make_shaft(*SHAFT_O, y=Y_OUT),
        "burst-ring-4in-sch40": make_ring(),
        "shield-pc-3mm": box(X_TOP + 2, X_TOP + 142, -67.5, -64.5, -60, 60),
        "coupler-5x6": zcyl(9.5, 0, Y_OUT, SHAFT_O[1] - 10, SHAFT_O[1] + 15),
        "generator-placeholder": zcyl(18.0, 0, Y_OUT, Z_GEN1, Z_GEN1 + 45) + zcyl(3.0, 0, Y_OUT, SHAFT_O[1] + 3, Z_GEN1),
    }
    info = {}
    for n, s in parts.items():
        export_step(s, str(STEP / f"{n}.step"))
        bb = s.bounding_box()
        info[n] = {"valid": bool(s.is_valid), "size_mm": [round(bb.size.X, 1), round(bb.size.Y, 1), round(bb.size.Z, 1)],
                   "volume_cm3": round(s.volume / 1000, 1)}
        print(n, info[n])
    # print file: mount prints base-down (-X down)
    m = cad.mesh_of(parts["bench-mount"], tol=0.05, ang=0.2)
    import trimesh
    m.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [0, 1, 0]))  # +X -> -Z... base down
    if m.bounds[1][2] - m.bounds[0][2] > 150:      # wrong way round, flip
        m.apply_transform(trimesh.transformations.rotation_matrix(math.pi, [0, 1, 0]))
    lo, hi = m.bounds
    m.apply_translation([-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2]])
    m.export(PRINT / "bench-mount.stl")
    cad.write_3mf(PRINT / "plate-5-mount.3mf", [("bench-mount", m, 170.0, 160.0)], "plate-5-mount")
    info["bench-mount"]["print_extents_mm"] = [round(v, 1) for v in m.extents]
    sysj = {"clock_deg": CLOCK, "H": H, "Y_INT": Y_INT, "Y_OUT": Y_OUT, "Z_G1": Z_G1, "Z_G2": Z_G2,
            "Z_FL": [Z_FL0, Z_FL1], "Z_RP": [Z_RP0, Z_RP1], "Z_GP": [Z_GP0, Z_GP1], "Z_GEN": [Z_GEN0, Z_GEN1],
            "Z_PIPE0": Z_PIPE0, "shafts": {"turbine": SHAFT_T, "intermediate": SHAFT_I, "output": SHAFT_O},
            "bolt_len_mm": round(Z_FL1 - (-37.5) + 6, 1), "parts": info}
    (cad.OUT / "system.json").write_text(json.dumps(sysj, indent=1))
    print(json.dumps({k: v for k, v in sysj.items() if k != "parts"}))


if __name__ == "__main__":
    main()
