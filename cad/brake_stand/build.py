"""Air-paddle brake stand: printed parts, fit checks and exports.

Frame: origin on the output-gear axis at the dyno-side face of the motor plate,
+z away from the turbine (blockout coordinates: (128, 0, plate top)).
All dimensions in mm.  Run `python build.py` to write everything under out/.
"""
import functools
import math
from pathlib import Path

import cadquery as cq
from OCP.GProp import GProp_GProps
from OCP.BRepGProp import BRepGProp
from OCP.gp import gp_Ax1, gp_Pnt, gp_Dir
from OCP.STEPControl import STEPControl_Reader
from OCP.TopAbs import TopAbs_SOLID
from OCP.TopExp import TopExp_Explorer

HERE = Path(__file__).resolve().parent
CAD = HERE.parent
OUT = HERE / "out"

PETG_G_PER_MM3 = 1.27e-3
AXIS_XY = (128.0, 0.0)          # output axis in blockout coordinates
GEAR_TOP_BLOCKOUT_Z = 148.0     # top of output gear face in blockout / 111 in gear file
GEAR_FILE_TOP_Z = 111.0

# ---- dimensions ------------------------------------------------------------------
CLR = 0.08                       # radial print clearance
BORE_D = 6.16
FLAT_ACROSS = 5.08               # D-bore flat, measured from the far side
SHAFT_D = 6.0
SHAFT_FLAT = 1.0
BRG_OD, BRG_ID, BRG_W = 17.0, 6.0, 6.0
POCKET_R = BRG_OD / 2 + CLR      # 8.58
INSERT_D, INSERT_DEPTH = 6.4, 9.0   # no M5 insert param in the .sc files (ins_d is 8 mm, 1/4-20)
PLATE_HOLES = [(65, 0), (-65, 0), (0, 65), (0, -65)]
ARM_N, ARM_W, ARM_T, ARM_R = 4, 20.0, 10.0, 166.0
ARM_Z0, ARM_Z1 = 96.0, 106.0
ARM_MID = 0.5 * (ARM_Z0 + ARM_Z1)
SLOT_W, SLOT_R0, SLOT_R1 = 4.2, 60.0, 160.0
CROSS_R = (85.0, 135.0)
CROSS_D = 3.4
PLATE_T = 4.0
PLATE_RAD = 100.0


# ---- helpers ---------------------------------------------------------------------
def _cyl(r, z0, z1, x=0.0, y=0.0):
    return cq.Workplane("XY", origin=(x, y, z0)).circle(r).extrude(z1 - z0)


def _ycyl(d, x, z, y0, y1):
    """Cylinder along y from y0 to y1 at (x, z)."""
    return cq.Workplane("XZ", origin=(x, y0, z)).circle(d / 2).extrude(-(y1 - y0))


def _yhex(af, x, z, y0, y1):
    return (cq.Workplane("XZ", origin=(x, y0, z))
            .polygon(6, af / math.cos(math.radians(30))).extrude(-(y1 - y0)))


def _box(x0, x1, y0, y1, z0, z1):
    return (cq.Workplane("XY", origin=((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
            .box(x1 - x0, y1 - y0, z1 - z0))


def _rot_z(w, deg):
    return w.rotate((0, 0, 0), (0, 0, 1), deg)


def _d_bore(z0, z1):
    """Shaft D-bore: round bore with flat so that the section is 5.08 across (flat at y=+2.0)."""
    far = -BORE_D / 2
    flat_y = far + FLAT_ACROSS
    return _cyl(BORE_D / 2, z0, z1).cut(_box(-10, 10, flat_y, 10, z0 - 1, z1 + 1))


def _clamp_features(z0, z1):
    """Slit (at +x, plane y=0) and two M3 pinch screw holes with head/nut pockets along y."""
    h = z1 - z0
    cut = _box(0, 20, -0.5, 0.5, z0 - 0.01, z1 + 0.01)
    for z in (z0 + 0.3 * h, z0 + 0.7 * h):
        cut = cut.union(_ycyl(3.4, 11.0, z, -20, 20))
        cut = cut.union(_ycyl(6.2, 11.0, z, -20, -7.2))     # head counterbore on -y side
        cut = cut.union(_yhex(5.7, 11.0, z, 7.6, 20))       # nut trap on +y side
    return cut


# ---- organizers' spline profile ---------------------------------------------------
def _read_step(path):
    r = STEPControl_Reader()
    assert r.ReadFile(str(path)) == 1, f"cannot read {path}"
    r.TransferRoots()
    tr = r.WS().TransferReader()
    out = []
    ex = TopExp_Explorer(r.OneShape(), TopAbs_SOLID)
    while ex.More():
        s = ex.Current()
        e = tr.EntityFromShapeResult(s, 1)
        name = e.Name().ToCString() if e is not None and hasattr(e, "Name") else ""
        out.append((name, cq.Shape.cast(s)))
        ex.Next()
    return out


@functools.lru_cache(maxsize=None)
def spline_profile():
    """Outer wire of the male spline in the XY plane (z = 0), copied from 'Spline Geometry.step'.

    The file's axis is x.  Body1 has a 5 mm round Ø32 head (x -5..0) and the lobed section
    from x 0 to 35, so the profile is the section at x = 15 (mid-lobed-length).
    Axes are remapped (x, y, z) -> (y, z, x).
    """
    body = [s for n, s in _read_step(CAD / "Spline Geometry.step") if n.startswith("Body")][0]
    slab = cq.Solid.makeBox(0.2, 100, 100, cq.Vector(14.9, -50, -50)).intersect(body)
    cap = [f for f in slab.Faces() if f.geomType() == "PLANE" and f.BoundingBox().xlen < 1e-6][0]
    w = cap.outerWire().moved(cq.Location(cq.Vector(-15.0, 0, 0)))
    w = w.rotate(cq.Vector(0, 0, 0), cq.Vector(1, 1, 1), 240)   # x->z, y->x, z->y
    return w


def spline_solid(z0, z1, grow=0.0):
    w = spline_profile()
    if grow:
        w = w.offset2D(grow)[0]
    sol = cq.Solid.extrudeLinear(cq.Face.makeFromWires(w), cq.Vector(0, 0, z1 - z0))
    return cq.Workplane(obj=sol.moved(cq.Location(cq.Vector(0, 0, z0))))


# ---- parts -----------------------------------------------------------------------
def make_spline_adapter():
    body = spline_solid(-33.2, 6.8)
    collar = _cyl(15, 6.8, 22).faces(">Z").edges().chamfer(1.0)   # keeps >=1 mm to the cavity cone
    body = body.union(collar).union(_cyl(4.5, 22, 28))
    body = body.cut(_d_bore(-34, 29))
    body = body.cut(_clamp_features(6.8, 22.0))
    return body


def make_housing():
    h = _cyl(75, 0, 6)
    for x, y in PLATE_HOLES:
        h = h.union(_cyl(8, 0, 12, x, y))
    h = h.union(_cyl(25, 0, 94))
    for a in (45, 135, 225, 315):
        g = (cq.Workplane("XZ").polyline([(24, 6), (70, 6), (24, 46)]).close()
             .extrude(3, both=True))
        h = h.union(_rot_z(g, a))
    prof = [(0, -1), (20, -1), (20, 19), (POCKET_R, 28), (POCKET_R, 34), (5, 34),
            (5, 88), (POCKET_R, 88), (POCKET_R, 95), (0, 95)]
    h = h.cut(cq.Workplane("XZ").polyline(prof).close().revolve(360, (0, 0, 0), (0, 1, 0)))
    for x, y in PLATE_HOLES:
        h = h.cut(_cyl(INSERT_D / 2, -1, INSERT_DEPTH, x, y))
    return h


def _arm_cuts():
    """Slot and cross holes for the +x arm."""
    c = _box(SLOT_R0, SLOT_R1, -SLOT_W / 2, SLOT_W / 2, ARM_Z0 - 1, ARM_Z1 + 1)
    for r in CROSS_R:
        c = c.union(_ycyl(CROSS_D, r, ARM_MID, -ARM_W, ARM_W))
    return c


def make_spider():
    cross = (_box(-ARM_R, ARM_R, -ARM_W / 2, ARM_W / 2, ARM_Z0, ARM_Z1)
             .union(_box(-ARM_W / 2, ARM_W / 2, -ARM_R, ARM_R, ARM_Z0, ARM_Z1)))
    cross = (cross.edges("|Z")
             .edges(cq.selectors.BoxSelector((-11, -11, ARM_Z0 - 1), (11, 11, ARM_Z1 + 1)))
             .fillet(8))
    for k in range(ARM_N):
        cross = cross.cut(_rot_z(_arm_cuts(), 90 * k))
    s = cross.union(_cyl(15, ARM_Z1, 126))
    s = s.cut(_d_bore(93, 127))
    s = s.cut(_clamp_features(ARM_Z1, 126.0))
    return s


def _plate(axial):
    p = (cq.Workplane("XY", origin=(SLOT_R0 + PLATE_RAD / 2, 0, ARM_MID))
         .box(PLATE_RAD, PLATE_T, axial).edges("|Y").fillet(3))
    for r in CROSS_R:
        p = p.cut(_ycyl(CROSS_D, r, ARM_MID, -5, 5))
    return p


def make_spacer():
    return _cyl(4.5, 94, 96).cut(_cyl(3.1, 93, 97))


def make_plug():
    p = (cq.Workplane("XY", origin=(SLOT_R0 + PLATE_RAD / 2, 0, ARM_MID))
         .box(PLATE_RAD, PLATE_T, ARM_T))
    for r in CROSS_R:
        p = p.cut(_ycyl(CROSS_D, r, ARM_MID, -5, 5))
    return p


_PARTS = None


def build_parts():
    global _PARTS
    if _PARTS is None:
        _PARTS = {
            "housing": make_housing(),
            "spline_adapter": make_spline_adapter(),
            "spider": make_spider(),
            "spacer": make_spacer(),
            "plate_80": _plate(80.0),
            "plate_40": _plate(40.0),
            "bare_arm_plug": make_plug(),
        }
    return _PARTS


# print orientation: rotation (axis, deg) applied before measuring footprint
PRINT_ROT = {
    "housing": None,
    "spline_adapter": None,
    "spider": ((0, 0, 1), 45),
    "spacer": None,
    "plate_80": ((1, 0, 0), 90),
    "plate_40": ((1, 0, 0), 90),
    "bare_arm_plug": ((1, 0, 0), 90),
}


def print_footprint(name):
    w = build_parts()[name]
    rot = PRINT_ROT[name]
    if rot:
        w = w.rotate((0, 0, 0), rot[0], rot[1])
    bb = w.val().BoundingBox()
    return bb.xlen, bb.ylen, bb.zlen


# ---- physics helpers ---------------------------------------------------------------
def paddle_power_w(width_mm, rpm, r_in=60.0, r_out=160.0, blades=4, cd=1.2, rho=1.2):
    """Flat-plate drag power: 0.5 rho cd blades w w^3 (ro^4 - ri^4) / 4 (SI inside)."""
    w = 2 * math.pi * rpm / 60.0
    return (0.5 * rho * cd * blades * (width_mm / 1000.0) * w ** 3
            * ((r_out / 1000.0) ** 4 - (r_in / 1000.0) ** 4) / 4.0)


def overlap(a, b):
    """Volume (mm^3) of the intersection of two Workplanes / Shapes."""
    sa = a.val() if hasattr(a, "val") else a
    sb = b.val() if hasattr(b, "val") else b
    ba, bb = sa.BoundingBox(), sb.BoundingBox()
    if (ba.xmax < bb.xmin or bb.xmax < ba.xmin or ba.ymax < bb.ymin or bb.ymax < ba.ymin
            or ba.zmax < bb.zmin or bb.zmax < ba.zmin):
        return 0.0
    r = sa.intersect(sb)
    return r.Volume() if r is not None else 0.0


def min_distance(a, b):
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape
    d = BRepExtrema_DistShapeShape(a.val().wrapped, b.val().wrapped)
    d.Perform()
    return d.Value(), d.PointOnShape1(1), d.PointOnShape2(1)


def mass_g(w):
    return w.val().Volume() * PETG_G_PER_MM3


def inertia_z_gmm2(shapes):
    """Moment of inertia about the frame z axis (g mm^2), PETG, for a list of Workplanes."""
    tot = 0.0
    for w in shapes:
        gp = GProp_GProps()
        BRepGProp.VolumeProperties_s(w.val().wrapped, gp)
        tot += gp.MomentOfInertia(gp_Ax1(gp_Pnt(0, 0, 0), gp_Dir(0, 0, 1))) * PETG_G_PER_MM3
    return tot


# ---- real geometry from the team's STEP files ---------------------------------------
@functools.lru_cache(maxsize=None)
def blockout():
    return _read_step(CAD / "curtis_blockout.step")


@functools.lru_cache(maxsize=None)
def plate_top_z():
    """Blockout z of the plate's dyno-side face (frame origin)."""
    plate = [s for n, s in blockout() if n.startswith("Motor plate")][0]
    return max(f.BoundingBox().zmax for f in plate.Faces()
               if f.geomType() == "PLANE" and f.BoundingBox().zlen < 1e-6)


def to_frame(shape):
    """Blockout coordinates -> brake-stand frame."""
    return shape.moved(cq.Location(cq.Vector(-AXIS_XY[0], -AXIS_XY[1], -plate_top_z())))


def from_frame(shape):
    return shape.moved(cq.Location(cq.Vector(AXIS_XY[0], AXIS_XY[1], plate_top_z())))


@functools.lru_cache(maxsize=None)
def team_solids():
    """Solids of the blockout that belong to the team's own build, in the frame.

    The organizers' mount, motor, bearings, spline and screws are the unnamed solids.
    """
    return [(n, to_frame(s)) for n, s in blockout() if n]


@functools.lru_cache(maxsize=None)
def plate_solid():
    return [s for n, s in team_solids() if n.startswith("Motor plate")][0]


def _lobe_phase(wire, rtip, cx=0.0, cy=0.0):
    """Angle (deg, mod 60) of the 6-fold lobe pattern: circular mean of tip-arc midpoints."""
    sx = sy = 0.0
    for e in wire.Edges():
        if e.geomType() == "CIRCLE" and abs(e.radius() - rtip) < 0.05:
            p = e.positionAt(0.5)
            t = 6 * math.atan2(p.y - cy, p.x - cx)
            sx += math.cos(t)
            sy += math.sin(t)
    return math.degrees(math.atan2(sy, sx)) / 6.0


@functools.lru_cache(maxsize=None)
def gear_240_in_frame():
    """240T output gear moved into the frame and rotated about z onto the adapter lobes."""
    gear = _read_step(CAD / "curtis_output_gear_240T.step")[0][1]
    cap = [f for f in gear.Faces() if f.geomType() == "PLANE" and abs(f.BoundingBox().zmin - 88.0) < 1e-3
           and f.BoundingBox().zlen < 1e-6][0]
    inner = [w for w in cap.Wires() if not w.isSame(cap.outerWire())][0]
    cx, cy = AXIS_XY
    delta = _lobe_phase(spline_profile(), 16.0) - _lobe_phase(inner, 16.08, cx, cy)
    dz = -(plate_top_z() - (GEAR_TOP_BLOCKOUT_Z - GEAR_FILE_TOP_Z))
    g = gear.moved(cq.Location(cq.Vector(-cx, -cy, dz)))
    return g.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), delta)


# ---- assembly --------------------------------------------------------------------
def make_shaft():
    s = _cyl(SHAFT_D / 2, -33, 126)
    flat_y = SHAFT_D / 2 - SHAFT_FLAT
    for z0, z1 in ((-33, 22), (94, 126)):
        s = s.cut(_box(-5, 5, flat_y, 5, z0, z1))
    return s


def make_bearing(z0):
    return _cyl(BRG_OD / 2, z0, z0 + BRG_W).cut(_cyl(BRG_ID / 2, z0 - 1, z0 + BRG_W + 1))


def build_assembly(plates="plate_80", context=False):
    parts = build_parts()
    a = cq.Assembly(name="brake_stand")
    a.add(parts["housing"], name="housing", color=cq.Color(0.25, 0.45, 0.80))
    a.add(parts["spline_adapter"], name="spline_adapter", color=cq.Color(0.95, 0.55, 0.15))
    a.add(parts["spider"], name="spider", color=cq.Color(0.30, 0.30, 0.33))
    a.add(parts["spacer"], name="spacer", color=cq.Color(0.9, 0.8, 0.2))
    a.add(make_shaft(), name="shaft", color=cq.Color(0.75, 0.75, 0.78))
    a.add(make_bearing(28), name="bearing_A", color=cq.Color(0.55, 0.55, 0.60))
    a.add(make_bearing(88), name="bearing_B", color=cq.Color(0.55, 0.55, 0.60))
    if plates in ("plate_80", "plate_40", "bare_arm_plug"):
        for k in range(ARM_N):
            a.add(parts[plates], name=f"{plates}_{k}", color=cq.Color(0.20, 0.65, 0.60),
                  loc=cq.Location(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), 90 * k))
    elif plates != "none":
        raise ValueError(plates)
    if context:
        a.add(cq.Workplane(obj=plate_solid()), name="motor_plate", color=cq.Color(0.8, 0.8, 0.8))
        a.add(cq.Workplane(obj=gear_240_in_frame()), name="gear_240T", color=cq.Color(0.85, 0.75, 0.45))
    return a


# ---- rendering -------------------------------------------------------------------
def _mesh(shape, tol, ang=0.3):
    v, t = shape.tessellate(tol, ang)
    return [(p.x, p.y, p.z) for p in v], t


def render(plates="plate_80"):
    import numpy as np
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection

    parts = build_parts()
    items = [(parts["housing"].val(), (0.25, 0.45, 0.80), 0.3, 1.0),
             (parts["spline_adapter"].val(), (0.95, 0.55, 0.15), 0.3, 1.0),
             (parts["spider"].val(), (0.35, 0.35, 0.40), 0.5, 1.0),
             (make_shaft().val(), (0.75, 0.75, 0.78), 0.2, 1.0),
             (plate_solid(), (0.7, 0.7, 0.7), 1.0, 0.35),
             (gear_240_in_frame(), (0.85, 0.75, 0.45), 1.0, 0.45)]
    for k in range(ARM_N):
        items.append((parts[plates].val().moved(cq.Location(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), 90 * k)),
                      (0.15, 0.65, 0.60), 0.3, 0.85))
    meshes = []
    for sh, col, tol, alpha in items:
        v, t = _mesh(sh, tol, 0.4)
        v = np.array(v)
        tri = v[np.array(t)]
        n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        n /= (np.linalg.norm(n, axis=1, keepdims=True) + 1e-12)
        meshes.append((tri, n, col, alpha))

    def draw(fname, elev, azim, lim, zlim, size):
        fig = plt.figure(figsize=size, dpi=140)
        ax = fig.add_subplot(111, projection="3d", proj_type="ortho")
        light = np.array([0.4, -0.5, 0.75]); light /= np.linalg.norm(light)
        for tri, n, col, alpha in meshes:
            sh = 0.35 + 0.65 * np.abs(n @ light)
            fc = np.clip(np.array(col)[None, :] * sh[:, None], 0, 1)
            fc = np.concatenate([fc, np.full((len(fc), 1), alpha)], axis=1)
            pc = Poly3DCollection(tri, facecolors=fc, edgecolors="none", linewidths=0)
            ax.add_collection3d(pc)
        ax.set_xlim(-lim, lim); ax.set_ylim(-lim, lim); ax.set_zlim(*zlim)
        ax.set_box_aspect((2 * lim, 2 * lim, zlim[1] - zlim[0]))
        ax.view_init(elev=elev, azim=azim)
        ax.set_axis_off()
        fig.subplots_adjust(0, 0, 1, 1)
        fig.savefig(fname)
        plt.close(fig)

    draw(OUT / "assembly_side.png", 14, -60, 170, (-40, 140), (11, 8))
    draw(OUT / "assembly_top.png", 90, -90, 175, (-40, 140), (9, 9))


def export_all():
    OUT.mkdir(exist_ok=True)
    for name, w in build_parts().items():
        cq.exporters.export(w, str(OUT / f"{name}.step"))
        cq.exporters.export(w, str(OUT / f"{name}.stl"), tolerance=0.02, angularTolerance=0.1)
    build_assembly().save(str(OUT / "assembly.step"))
    render()


if __name__ == "__main__":
    export_all()
    for n, w in build_parts().items():
        print(f"{n:16s} {w.val().Volume():10.0f} mm3  {mass_g(w):7.1f} g")
