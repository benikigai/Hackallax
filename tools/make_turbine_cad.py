#!/usr/bin/env python3
"""Parametric build123d CAD for the Hackallax air turbine, Rev A (single impulse stage).

Coordinates: mm, turbine axis = +Z, flow travels +Z. z = 0 is the rotor's upstream blade face.
Stack (upstream -> downstream), all clamped by 4x M4 through-bolts on the R_BOLT circle:
  inlet-cap (1/4" NPT boss, plenum, M5 pressure tap) -> nozzle-plate (4 angled nozzles = partial-admission
  inlet vanes, blind front bearing pocket, face O-ring) -> rotor-ring-1 + rotor-1 -> stator-redirect ->
  rotor-ring-2 + rotor-2 -> exhaust-outlet-vanes (12 straighteners, rear bearing). Single-stage build
  drops the stator, ring 2 and rotor 2 and uses exhaust-outlet-vanes-1stage.
Rotor: one-piece PLA blisk = hub + impulse buckets + continuous shroud, recessed for a CF overwrap.
Extras: spin-test fixture (6 mm and 8 mm variants), test rotors (6 and 8 mm bore), herringbone 6:1 pair.

Reads cad/turbine/design.json from tools/turbine_sizing.py for throat size and blade angle.
Writes cad/turbine/step/*.step, cad/turbine/print/*.stl, cad/turbine/print/*.3mf, manifest.json.

    python3 tools/turbine_sizing.py && python3 tools/make_turbine_cad.py
"""
from __future__ import annotations

import hashlib
import json
import math
import sys
import tempfile
import zipfile
from pathlib import Path

import numpy as np
import trimesh
from build123d import (Align, Box, Cylinder, Plane, Polygon, Pos, Rot, Compound, export_step,
                       export_stl, extrude, make_face, Polyline, Solid, Wire)

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "cad" / "turbine"
DESIGN_ALL = json.loads((OUT / "design.json").read_text())
DESIGN = DESIGN_ALL["C_curtis_2row_45k"]     # recommended operating point; A and B use the same parts

# ---------------------------------------------------------------- parameters (edit here)
SHAFT_D = 6.0            # LOCKED by the team Dec 5 (626 bearings everywhere). 8.0 still builds.
BEARINGS = {6.0: ("626", 19.0, 6.0), 8.0: ("608", 22.0, 7.0)}   # name, OD, width
FIT_BORE = 0.20          # FDM holes print small: +0.2 mm, then ream / sand to a light press
FIT_POCKET = 0.15        # bearing pocket diametral allowance (press by hand, retain with CA)

R_MEAN = 16.0
BLADE_H = 5.0
R_HUB = R_MEAN - BLADE_H / 2      # 13.5
R_TIP = R_MEAN + BLADE_H / 2      # 18.5
SHROUD_T = 1.5                    # printed PLA shroud ring (continuous, gives the CF a round to wrap)
CF_T = 1.5                        # carbon overwrap radial build-up target
R_ROTOR = R_TIP + SHROUD_T        # 20.0 printed OD 40
R_CHAMBER = R_ROTOR + CF_T + 1.0  # 22.5 housing bore (1 mm radial to the lumpy wrap)
CHORD = 6.0                       # axial blade width
N_BLADES = 24
BETA = float(DESIGN["triangles"][0]["beta_blade_deg"])   # rotor 1 symmetric impulse bucket
BETA2 = float(DESIGN["triangles"][1]["beta_blade_deg"])  # rotor 2 (same envelope, own blade angle)
VANE_IN = float(DESIGN["triangles"][0]["redirect_vane_in_deg"])  # redirect stator inlet
VANE_OUT = 25.0                   # redirect stator exit, toward rotor 2
STATOR_W = 7.0                    # stator layer thickness (6 mm vanes + 2 x 0.5 gaps)
N_NOZ = int(DESIGN["nozzles"])
THROAT_D = float(DESIGN["throat_d_mm"])
ALPHA = 20.0                      # nozzle angle to wheel plane
NOZ_CLOCKS = [45.0 + i * 360.0 / N_NOZ for i in range(N_NOZ)]

OD = 76.0
R_BOLT = 33.0
BOLT_CLR = 4.4                    # M4 clearance
GAP = 0.5                         # axial running gap nozzle face -> blades
Z_NOZ_FACE = -GAP
T_NOZ = 6.0                       # nozzle plate thickness (sets nozzle length 6/sin20 = 17.5 mm)
R_PLENUM = 25.0
NPT_TAP_DRILL = 11.1              # 7/16" tap drill for 1/4"-18 NPT. Tap it, never print threads.
M5_TAP_DRILL = 4.2

CENTER = (Align.CENTER, Align.CENTER, Align.CENTER)
BASE = (Align.CENTER, Align.CENTER, Align.MIN)


def cyl(r, z0, z1):
    return Pos(0, 0, z0) * Cylinder(r, z1 - z0, align=BASE)


def tube(ro, ri, z0, z1):
    return cyl(ro, z0, z1) - cyl(ri, z0 - 0.01, z1 + 0.01)


def bolt_holes(z0, z1):
    out = None
    for k in range(4):
        a = math.radians(k * 90.0)
        h = Pos(R_BOLT * math.cos(a), R_BOLT * math.sin(a), z0 - 0.01) * Cylinder(BOLT_CLR / 2, z1 - z0 + 0.02, align=BASE)
        out = h if out is None else out + h
    return out


def bearing(shaft_d=SHAFT_D):
    return BEARINGS[shaft_d]


# ---------------------------------------------------------------- blade section (from curtis-1 make_curtis_cad.py)
def _circle3(p1, p2, p3):
    (x1, y1), (x2, y2), (x3, y3) = p1, p2, p3
    d = 2.0 * (x1 * (y2 - y3) + x2 * (y3 - y1) + x3 * (y1 - y2))
    ux = ((x1**2 + y1**2) * (y2 - y3) + (x2**2 + y2**2) * (y3 - y1) + (x3**2 + y3**2) * (y1 - y2)) / d
    uy = ((x1**2 + y1**2) * (x3 - x2) + (x2**2 + y2**2) * (x1 - x3) + (x3**2 + y3**2) * (x2 - x1)) / d
    return ux, uy, math.hypot(x1 - ux, y1 - uy)


def bucket_profile(chord, beta_in, beta_out, t_max=1.5, t_edge=0.5, n_seg=10):
    """Crescent impulse bucket as (s, x): s tangential (+rotation), x axial from leading edge."""
    pa, pb = math.radians(90.0 - beta_in), math.radians(90.0 - beta_out)
    r = chord / (math.sin(pa) + math.sin(pb))
    xc = r * math.sin(pa)
    press = [(r * math.cos(a), xc + r * math.sin(a)) for a in np.linspace(-pa, pb, n_seg + 1)]
    e_in, e_out, mid = (r * math.cos(pa) + t_edge, 0.0), (r * math.cos(pb) + t_edge, chord), (r + t_max, xc)
    cs, cx, r2 = _circle3(e_in, mid, e_out)
    a_in, a_out = math.atan2(e_in[1] - cx, e_in[0] - cs), math.atan2(e_out[1] - cx, e_out[0] - cs)
    back = [(cs + r2 * math.cos(a), cx + r2 * math.sin(a)) for a in np.linspace(a_out, a_in, n_seg + 1)]
    pts = press + back
    s_mid = 0.5 * (min(p[0] for p in pts) + max(p[0] for p in pts))
    return [(p[0] - s_mid, p[1]) for p in pts]


def blade_row(n, r0, r1, z0, b_in=None, b_out=None, mirror=False):
    b_in = BETA if b_in is None else b_in
    b_out = b_in if b_out is None else b_out
    pts = bucket_profile(CHORD, b_in, b_out)
    if mirror:
        pts = [(-p[0], p[1]) for p in reversed(pts)]
    prof = Polygon(*pts, align=None)
    prism = extrude(prof, r1 - r0, dir=(0, 0, 1))
    row = None
    for i in range(n):
        a = math.radians(i * 360.0 / n)
        er = (math.cos(a), math.sin(a), 0.0)
        et = (-math.sin(a), math.cos(a), 0.0)
        # local x = tangential, local y = axial (+Z), local z = radial
        loc = Plane(origin=(r0 * er[0], r0 * er[1], z0), x_dir=et, z_dir=er).location
        b = loc * prism
        row = b if row is None else row + b
    return row


# ---------------------------------------------------------------- parts
def make_rotor(shaft_d=SHAFT_D, beta=None):
    z0, z1 = 0.0, CHORD
    r = cyl(R_HUB, z0, z1)
    r += cyl(4.75, Z_NOZ_FACE, z1 + GAP)                  # hub boss d 9.5: bears on inner race / spacer
    r += tube(R_ROTOR, R_TIP - 0.3, z0, z1)               # continuous shroud, CF wraps over it
    r += blade_row(N_BLADES, R_HUB - 0.4, R_TIP + 0.4, z0, beta) & tube(R_TIP, R_HUB - 0.4, z0, z1)
    r -= cyl(shaft_d / 2 + FIT_BORE / 2, -5, 15)
    # 2 mm cross-pin hole through hub and shaft (drill-through fallback; symmetric so it stays balanced)
    r -= Pos(0, 0, z1 / 2) * Rot(0, 90, 0) * Cylinder(1.0, 2 * R_HUB + 2, align=CENTER)
    # shallow CF lock groove on the shroud OD (0.4 mm) so the first wrap cannot walk off axially
    r -= tube(R_ROTOR + 1, R_ROTOR - 0.4, z0 + 1.0, z1 - 1.0)
    return r


def nozzle_cutter(clock_deg, d, length=40.0):
    """Straight bore whose exit is centred on the mean radius at the nozzle face, aimed 20 deg to the
    wheel plane along +rotation (tangent +theta)."""
    a = math.radians(clock_deg)
    p = np.array([R_MEAN * math.cos(a), R_MEAN * math.sin(a), Z_NOZ_FACE])
    et = np.array([-math.sin(a), math.cos(a), 0.0])
    al = math.radians(ALPHA)
    jet = math.cos(al) * et + np.array([0, 0, math.sin(al)])
    start = p - jet * length * 0.8
    pl = Plane(origin=tuple(start), z_dir=tuple(jet))
    return pl.location * Cylinder(d / 2, length, align=BASE)


def make_nozzle_plate(shaft_d=SHAFT_D):
    _, b_od, b_w = bearing(shaft_d)
    z1 = Z_NOZ_FACE
    z0 = z1 - T_NOZ
    p = cyl(OD / 2, z0, z1)
    p += cyl(13.0, z0 - b_w, z0)                          # closed boss behind the blind bearing pocket
    p -= cyl(b_od / 2 + FIT_POCKET / 2, z1 - b_w, z1 + 0.1)
    p -= cyl(shaft_d / 2 + 1.0, z1 - b_w - 1.0, z1)       # shaft-end relief (still blind)
    for c in NOZ_CLOCKS:
        p -= nozzle_cutter(c, THROAT_D) & cyl(R_PLENUM + 4, z0 - 10, z1 + 0.01)
    p -= bolt_holes(z0 - 20, z1)
    # face O-ring groove (the ONLY joint that sees plenum pressure): 2.0 mm cord, ~ID 52, 2.6 w x 1.5 d
    p -= tube(R_PLENUM + 3.6, R_PLENUM + 1.0, z0 - 0.01, z0 + 1.5)
    return p


def make_inlet_cap():
    z1 = Z_NOZ_FACE - T_NOZ                               # mates the nozzle plate upstream face
    b_w = 7.0
    z_back = z1 - b_w - 4.0                               # 4 mm of plenum behind the nozzle-plate boss
    c = cyl(OD / 2, z_back - 6.0, z1)
    c -= cyl(R_PLENUM, z_back, z1 + 0.1)                  # plenum
    c += Pos(0, 0, z_back - 6.0 - 14.0) * Cylinder(11.0, 14.01, align=BASE)   # NPT boss
    c -= cyl(NPT_TAP_DRILL / 2, z_back - 6.0 - 15.0, z_back + 0.1)
    # M5 plenum pressure tap, radial, at 90 deg clear of bolts (bolts at 0/90/180/270 -> use 45)
    a = math.radians(45.0)
    c -= Plane(origin=(0, 0, z_back - 3.0), z_dir=(math.cos(a), math.sin(a), 0)).location * Cylinder(M5_TAP_DRILL / 2, 60, align=BASE)
    c -= bolt_holes(z_back - 7, z1)
    return c


def make_rotor_ring(z0=Z_NOZ_FACE):
    z1 = z0 + CHORD + 2 * GAP
    r = tube(OD / 2, R_CHAMBER, z0, z1)
    r -= bolt_holes(z0, z1)
    return r


def make_exhaust_plate(shaft_d=SHAFT_D, z0=CHORD + GAP):
    """Outlet vanes + rear bearing. Rotor 2 exit is near-axial (pure impulse), so the outlet vanes are
    12 straight radial straighteners: they stop residual swirl and carry the bearing hub."""
    _, b_od, b_w = bearing(shaft_d)
    z1 = z0 + b_w + 2.0
    p = cyl(OD / 2, z0, z1)
    win = tube(R_CHAMBER, 13.0, z0 - 0.1, z1 + 0.1)
    for k in range(12):
        win -= Rot(0, 0, k * 30.0) * Pos(R_CHAMBER / 2 + 6, 0, z0) * Box(R_CHAMBER + 2, 1.6, 40, align=CENTER)
    p -= win
    p -= cyl(b_od / 2 + FIT_POCKET / 2, z0 - 0.1, z0 + b_w)   # pocket open to the rotor side
    p -= cyl(shaft_d / 2 + 1.0, z0, z1 + 0.1)                  # lip keeps the bearing; shaft passes out
    p -= bolt_holes(z0, z1)
    return p


def make_stator(z0):
    """Redirect stator: turns rotor-1 exit swirl back into rotor 2. Bore runs 0.55 mm radial around the
    rotor spacer = the sleeve seal between stages (pure impulse, so ~zero dp across it)."""
    z1 = z0 + STATOR_W
    st = tube(OD / 2, R_TIP, z0, z1)                       # outer band = stack layer with bolt holes
    st += tube(R_HUB, 5.3, z0, z1)                         # inner band / sleeve seal
    vanes = blade_row(N_BLADES - 4, R_HUB - 0.4, R_TIP + 0.4, z0 + GAP, VANE_IN, VANE_OUT, mirror=True)
    st += vanes & tube(R_TIP + 0.01, R_HUB - 0.01, z0 + GAP, z1 - GAP)
    st -= bolt_holes(z0, z1)
    return st


def make_spacer(z0, length):
    return tube(4.75, SHAFT_D / 2 + FIT_BORE / 2, z0, z0 + length)


def make_shaft(shaft_d=SHAFT_D, length=45.0):
    _, _, b_w = bearing(shaft_d)
    z0 = Z_NOZ_FACE - b_w + 0.3
    return cyl(shaft_d / 2, z0, z0 + length)


def make_spin_fixture(shaft_d):
    """Fast-fail spin stand: base clamps to the bench, two pillow uprights 30 mm apart with bearing
    pockets, test rotor sits between them, centre height 40 mm. A polycarbonate guard drops into
    the two slots (laser-cut 3 mm, 120 x 80) so nobody stands in the burst plane."""
    _, b_od, b_w = bearing(shaft_d)
    h = 40.0
    base = Box(150, 70, 6, align=BASE)
    for x in (-60, 60):                                   # M5 clamp slots
        base -= Pos(x, 0, 0) * Box(6, 30, 20, align=CENTER)
    for yy in (-12.0 - b_w, 12.0):
        up = Pos(0, yy + b_w / 2 + 2, 6) * Box(56, b_w + 4, h - 6 + 20, align=BASE)
        up -= Pos(0, yy + b_w / 2 + 2, h) * Rot(90, 0, 0) * Cylinder(b_od / 2 + FIT_POCKET / 2, b_w + 4.2, align=CENTER)
        base += up
    # re-cut through-holes for the shaft and pockets (pockets face inward toward the rotor)
    for yy in (-12.0 - b_w, 12.0):
        base -= Pos(0, yy + b_w / 2 + 2, h) * Rot(90, 0, 0) * Cylinder(b_od / 2 + FIT_POCKET / 2, b_w, align=CENTER)
    base -= Pos(0, 0, h) * Rot(90, 0, 0) * Cylinder(shaft_d / 2 + 1.0, 100, align=CENTER)
    for x in (-40, 40):                                   # guard slots
        base -= Pos(x, 0, 3) * Box(3.4, 60, 10, align=CENTER)
    return base


# -- herringbone gear (involute, lofted twist) --------------------------------------------------
def involute_outline(z, m, pa_deg=20.0, n_inv=8):
    rp = z * m / 2
    rb = rp * math.cos(math.radians(pa_deg))
    ra = rp + m
    rf = max(rp - 1.25 * m, rb * 0.98) if z < 20 else rp - 1.25 * m
    inv = lambda a: math.tan(a) - a
    ap = math.radians(pa_deg)
    half_tooth = math.pi / (2 * z) + inv(ap)              # half angular thickness at base circle
    t_max = math.sqrt((ra / rb) ** 2 - 1)
    pts = []
    for k in range(z):
        c = 2 * math.pi * k / z
        flank1, flank2 = [], []
        for t in np.linspace(0, t_max, n_inv):
            r = rb * math.sqrt(1 + t * t)
            th = t - math.atan(t)
            flank1.append((r, c - half_tooth + th))
            flank2.append((r, c + half_tooth - th))
        dr = min(0.02, (math.pi / z - half_tooth) * 0.4)   # root fillet step, never past the neighbour
        pts.append((rf, c - half_tooth - dr))
        pts += flank1
        pts += list(reversed(flank2))
        pts.append((rf, c + half_tooth + dr))
    return [(r * math.cos(a), r * math.sin(a)) for r, a in pts]


def make_herringbone(z, m, width, bore, helix_deg=25.0):
    """Herringbone = two opposite-hand helical halves (twist-extruded involute). Falls back to a spur
    gear if OCC cannot make a valid solid (happens for big tooth counts); flagged in the manifest."""
    rp = z * m / 2
    twist = math.degrees((width / 2) * math.tan(math.radians(helix_deg)) / rp)
    w = Wire(Polyline(*involute_outline(z, m, n_inv=6), close=True).edges())
    g = Solid.extrude_linear_with_rotation(w, (0, 0, 0), (0, 0, width / 2), twist)
    g = g + Solid.extrude_linear_with_rotation(Pos(0, 0, width / 2) * Rot(0, 0, twist) * w, (0, 0, width / 2), (0, 0, width / 2), -twist)
    kind = "herringbone"
    if not g.is_valid:
        g = extrude(make_face(w), width)
        kind = "spur (herringbone loft failed)"
    g -= cyl(bore / 2 + FIT_BORE / 2, -1, width + 1)
    if z > 30:
        for k in range(6):
            a = math.radians(k * 60)
            g -= Pos(0.55 * rp * math.cos(a), 0.55 * rp * math.sin(a), -1) * Cylinder(0.16 * rp, width + 2, align=BASE)
    g.label = kind
    return g


GEAR_W = 10.0            # face width of the single-stage dyno drive (tools/make_dyno_drive.py)


# axial stations, 2-stage stack (rotor 1 blades at z 0..6)
Z_R1 = 0.0
Z_STATOR = CHORD + GAP                    # 6.5
Z_R2 = Z_STATOR + STATOR_W + GAP          # 14.0
Z_EXH_2 = Z_R2 + CHORD + GAP              # 20.5
Z_EXH_1 = CHORD + GAP                     # 6.5 (single-stage build)


def build():
    parts = {
        "inlet-cap": (make_inlet_cap(), "PLA", (0, 0, 1)),
        "nozzle-plate": (make_nozzle_plate(), "PLA", (0, 0, -1)),
        "rotor-1": (make_rotor(), "PLA + CF overwrap", (0, 0, 1)),
        "rotor-ring-1": (make_rotor_ring(), "PLA", (0, 0, 1)),
        "stator-redirect": (make_stator(Z_STATOR), "PLA", (0, 0, 1)),
        "rotor-2": (Pos(0, 0, Z_R2) * make_rotor(beta=BETA2), "PLA + CF overwrap", (0, 0, 1)),
        "rotor-ring-2": (make_rotor_ring(Z_R2 - GAP), "PLA", (0, 0, 1)),
        "rotor-spacer": (make_spacer(Z_STATOR, STATOR_W), "PLA (or brass tube 9.5 OD)", (0, 0, 1)),
        "exhaust-outlet-vanes-2stage": (make_exhaust_plate(z0=Z_EXH_2), "PLA", (0, 0, -1)),
        "exhaust-outlet-vanes-1stage": (make_exhaust_plate(z0=Z_EXH_1), "PLA", (0, 0, -1)),
        "shaft-6mm-2stage": (make_shaft(length=60.0), "6 mm steel rod, cut 60 mm", None),
        "test-rotor-6mm": (make_rotor(6.0), "PLA (CF wrap trial)", (0, 0, 1)),
        "test-rotor-8mm": (make_rotor(8.0), "PLA (CF wrap trial)", (0, 0, 1)),
        "spin-fixture-6mm": (make_spin_fixture(6.0), "PLA/PETG", (0, 0, 1)),
        "spin-fixture-8mm": (make_spin_fixture(8.0), "PLA/PETG", (0, 0, 1)),
        "gear-pinion-12t": (make_herringbone(12, 1.0, 8.0, SHAFT_D), "PETG/PLA, 2 off", (0, 0, 1)),
        "gear-wheel-60t": (make_herringbone(60, 1.0, 8.0, SHAFT_D), "PLA, stage 1 (5:1)", (0, 0, 1)),
        "gear-wheel-54t": (make_herringbone(54, 1.0, 8.0, SHAFT_D), "PLA, stage 2 (4.5:1)", (0, 0, 1)),
    }
    return parts


# ---------------------------------------------------------------- export
def mesh_of(shape, tol=0.01, ang=0.1):
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "m.stl"
        export_stl(shape, str(p), tolerance=tol, angular_tolerance=ang)
        m = trimesh.load(p, force="mesh", process=True)
    m.merge_vertices()
    return m


def write_3mf(path: Path, items, title: str):
    objs, build_ = [], []
    for oid, (name, m, x, y) in enumerate(items, start=1):
        v = "\n".join(f'<vertex x="{a:.4f}" y="{b:.4f}" z="{c:.4f}"/>' for a, b, c in m.vertices)
        t = "\n".join(f'<triangle v1="{i}" v2="{j}" v3="{k}"/>' for i, j, k in m.faces)
        objs.append(f'<object id="{oid}" name="{name}" type="model"><mesh><vertices>\n{v}\n</vertices><triangles>\n{t}\n</triangles></mesh></object>')
        build_.append(f'<item objectid="{oid}" transform="1 0 0 0 1 0 0 0 1 {x:.3f} {y:.3f} 0"/>')
    model = ('<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" '
             'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">\n'
             f'<metadata name="Title">{title}</metadata>\n<resources>\n' + "\n".join(objs) +
             '\n</resources>\n<build>\n' + "\n".join(build_) + '\n</build>\n</model>\n')
    types = ('<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
             '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
             '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>\n')
    rels = ('<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>\n')
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", types)
        z.writestr("_rels/.rels", rels)
        z.writestr("3D/3dmodel.model", model)


PLATES = {
    "plate-1-fastfail": ["inlet-cap", "nozzle-plate", "test-rotor-6mm", "test-rotor-6mm", "test-rotor-6mm"],
    "plate-1b-fixtures": ["spin-fixture-6mm"],
    "plate-2-stack": ["rotor-ring-1", "stator-redirect", "rotor-ring-2", "exhaust-outlet-vanes-2stage", "exhaust-outlet-vanes-1stage", "rotor-spacer"],
    "plate-3-rotors": ["rotor-1", "rotor-1", "rotor-1", "rotor-2", "rotor-2", "rotor-2"],
    "plate-4-gears": ["gear-pinion-12t", "gear-pinion-12t", "gear-wheel-60t", "gear-wheel-54t"],
}


def main():
    step_dir, print_dir = OUT / "step", OUT / "print"
    step_dir.mkdir(parents=True, exist_ok=True)
    print_dir.mkdir(parents=True, exist_ok=True)
    parts = build()
    manifest = {"design_point": {k: DESIGN[k] for k in ("rows", "rpm", "nozzles", "throat_d_mm", "mdot_g_s", "plenum_psig", "u_mean_m_s", "peak_W", "E30_J")},
                "blade_angles_deg": {"rotor1": BETA, "rotor2": BETA2, "stator_in": VANE_IN, "stator_out": VANE_OUT},
                "shaft_d_mm": SHAFT_D, "bearing": bearing(), "blade_beta_deg": BETA, "parts": {}}
    meshes = {}
    for name, (shape, mat, up) in parts.items():
        ok = shape.is_valid
        export_step(shape, str(step_dir / f"{name}.step"))
        bb = shape.bounding_box()
        info = {"kind": getattr(shape, "label", "") or "", "material": mat, "valid": bool(ok), "volume_cm3": round(shape.volume / 1000, 2),
                "size_mm": [round(bb.size.X, 1), round(bb.size.Y, 1), round(bb.size.Z, 1)]}
        if up is not None:
            m = mesh_of(shape)
            if up[2] < 0:
                m.apply_transform(trimesh.transformations.rotation_matrix(math.pi, [1, 0, 0]))
            lo = m.bounds[0]; hi = m.bounds[1]
            m.apply_translation([-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2]])
            m.export(print_dir / f"{name}.stl")
            meshes[name] = m
            info["watertight"] = bool(m.is_watertight)
        manifest["parts"][name] = info
        print(f"{name:18s} valid={ok} vol={info['volume_cm3']} cm3 size={info['size_mm']} wt={info.get('watertight')}")
    # assembly STEP (turbine stack only, in place)
    two = ("inlet-cap", "nozzle-plate", "rotor-1", "rotor-ring-1", "stator-redirect", "rotor-spacer", "rotor-2",
           "rotor-ring-2", "exhaust-outlet-vanes-2stage", "shaft-6mm-2stage")
    one = ("inlet-cap", "nozzle-plate", "rotor-1", "rotor-ring-1", "exhaust-outlet-vanes-1stage")
    export_step(Compound(children=[parts[n][0] for n in two]), str(step_dir / "assembly-2stage.step"))
    export_step(Compound(children=[parts[n][0] for n in one]), str(step_dir / "assembly-1stage.step"))
    # interference check between neighbours in the 2-stage stack
    clashes = []
    for i, a in enumerate(two):
        for b in two[i + 1:]:
            v = (parts[a][0] & parts[b][0]).volume
            if v > 0.5:
                clashes.append((a, b, round(v, 2)))
    manifest["clashes_2stage_mm3"] = clashes
    print("clashes:", clashes)
    for plate, names in PLATES.items():
        items, x = [], 20.0
        y = 40.0
        for n in names:
            m = meshes[n]
            w, d = m.extents[0], m.extents[1]
            if x + w > 320:
                x, y = 20.0, y + 90.0
            items.append((n, m, x + w / 2, y + d / 2 - 20))
            x += w + 8
        write_3mf(print_dir / f"{plate}.3mf", items, plate)
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=1))
    print("done")


if __name__ == "__main__":
    main()
