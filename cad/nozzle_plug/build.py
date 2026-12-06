"""Exit plug for one nozzle passage of the L1 inlet stator.

Frame: turbine frame of cad/curtis_blockout.step (axis = +z, origin on axis).
The plug is derived from the real "L1 Inlet + nozzle housing" solid by boolean:
passage void (annular sector minus L1), cut at the throat, trimmed, then offset
inward by GLUE_GAP.  All dimensions in mm.  Run `python build.py` to write out/.

Geometry facts used (re-measured from the STEP at run time, see `passage()`):
the vanes are the same profile at every radius in (theta, z) coordinates, so the
passage is a radial extrusion of a 2D (theta, z) region.  A screw motion about z
(rotate +theta while translating +z) is therefore a plain translation of that
2D region, which is why the insertion test reduces to one direction `d`.
"""
import functools
import json
import math
import os
import tempfile
from pathlib import Path

import numpy as np
import cadquery as cq
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.BRepClass import BRepClass_FaceClassifier
from OCP.BRepExtrema import BRepExtrema_DistShapeShape
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeVertex
from OCP.IntCurvesFace import IntCurvesFace_ShapeIntersector
from OCP.STEPControl import STEPControl_Reader
from OCP.TopAbs import TopAbs_IN, TopAbs_SOLID
from OCP.TopExp import TopExp_Explorer
from OCP.gp import gp_Dir, gp_Lin, gp_Pnt, gp_Pnt2d

HERE = Path(__file__).resolve().parent
CAD = HERE.parent
OUT = HERE / "out"
STEP_PATH = CAD / "curtis_blockout.step"
L1_NAME = "L1 Inlet + nozzle housing"

# ---- design constants --------------------------------------------------------------
GLUE_GAP = 0.10          # inward offset of every face that touches L1 (gel CA bond line)
RECESS = 0.25            # exit-side face sits this far below the z=59 exit plane
Z_EXIT = 59.0            # L1 exit face
Z_ROTOR = 60.0           # rotor 1 upstream face
Z_TOP = Z_EXIT - RECESS  # flat exit-side (bed) face of the plug
MIN_WALL = 0.5           # FDM floor (0.4 mm nozzle)
FEATHER_TARGET = 0.55    # thickness at which the thin tail is truncated (> MIN_WALL)
HOLE_D, HOLE_DEPTH, HOLE_MIN_REMAIN = 1.2, 1.0, 0.8   # tweezer / pick hole
PROBE_THETA = 33.0       # deg: passage whose exit opening contains this angle at z=58.5
Z_UP = 50.5              # upstream end of the void sector (vane leading edge is z=50)
EDGE_CLEAR = 0.15        # min_wall(): ignore ray samples this close to a face edge
PRINT_GRID = (6, 4)      # plugs_x24: columns x rows
PRINT_SPACING = 4.0      # edge-to-edge gap between copies on the plate
SCREW_DEG = 32.0         # backing-out direction, degrees from tangential (+theta) toward +z.  Chosen from a
                         # sweep of 3D interference vs angle (zero contact for ~31.6..32.4, <1e-3 mm3 for
                         # ~31.2..33.0); the throat-chord normal (33.3) clips a vane edge by 1.3e-3 mm3.
THROAT_PSI_G = 110.0     # gauge pressure for the pressure-load estimate
PSI_TO_MPA = 0.00689476


# ---- helpers -----------------------------------------------------------------------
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
def load_l1():
    """L1 solid.  The 24 MB STEP takes ~40 s to read, so cache a BREP in the temp dir."""
    st = STEP_PATH.stat()
    cache = Path(tempfile.gettempdir()) / f"hackallax_L1_{st.st_size}_{int(st.st_mtime)}.brep"
    if cache.exists():
        return cq.Shape.importBrep(str(cache))
    shape = dict(_read_step(STEP_PATH))[L1_NAME]
    tmp = cache.with_suffix(f".{os.getpid()}.tmp")
    shape.exportBrep(str(tmp))
    os.replace(tmp, cache)
    return shape


def _sector(t0, t1, z0, z1, r0, r1, n=24):
    """Annular sector, angles in degrees."""
    ring = cq.Workplane("XY", origin=(0, 0, z0)).circle(r1).circle(r0).extrude(z1 - z0)
    pts = [(0, 0)] + [(60 * math.cos(math.radians(t0 + (t1 - t0) * i / n)),
                       60 * math.sin(math.radians(t0 + (t1 - t0) * i / n))) for i in range(n + 1)]
    wedge = cq.Workplane("XY", origin=(0, 0, z0)).polyline(pts).close().extrude(z1 - z0)
    return ring.intersect(wedge).val()


def _cyl_face(r, z0=49.0, z1=60.0):
    return (cq.Workplane("XY", origin=(0, 0, z0)).circle(r).extrude(z1 - z0)
            .faces("not(<Z or >Z)").val())


def _halfspace(origin, normal):
    """Big box occupying {p : (p - origin) . normal >= 0}."""
    n = cq.Vector(*normal).normalized()
    ref = cq.Vector(0, 0, 1) if abs(n.z) < 0.9 else cq.Vector(1, 0, 0)
    x = ref.cross(n).normalized()
    return cq.Workplane(cq.Plane(origin=cq.Vector(*origin), xDir=x, normal=n)).rect(300, 300).extrude(150).val()


def _unroll(edges, r, n=600):
    """Edges on the cylinder of radius r -> list of (theta_deg, z) sample arrays."""
    out = []
    for e in edges:
        pts = [e.positionAt(t) for t in np.linspace(0, 1, n)]
        out.append(np.array([(math.degrees(math.atan2(p.y, p.x)), p.z) for p in pts]))
    return out


def _wire_pts(wire, n=40):
    """Ordered 3D polyline (list of Vector) around a wire."""
    from OCP.BRepTools import BRepTools_WireExplorer
    ex = BRepTools_WireExplorer(wire.wrapped)
    pts = []
    while ex.More():
        e = cq.Edge(ex.Current())
        seg = [e.positionAt(t) for t in np.linspace(0, 1, n)]
        if pts and (seg[0] - pts[-1]).Length > (seg[-1] - pts[-1]).Length:
            seg.reverse()
        pts.extend(seg)
        ex.Next()
    return pts


def _rot(shape, deg):
    return shape.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), deg)



# ---- passage + throat from the real L1 ----------------------------------------------
@functools.lru_cache(maxsize=None)
def passage():
    L1 = load_l1()
    # hub/tip radii: cylindrical faces of L1 spanning the vane height
    radii = sorted({round(f._geomAdaptor().Cylinder().Radius(), 3) for f in L1.Faces()
                    if f.geomType() == "CYLINDER" and f.BoundingBox().zmin <= 50.01
                    and f.BoundingBox().zmax >= 58.99 and 20 < f._geomAdaptor().Cylinder().Radius() < 40})
    assert len(radii) == 2, radii
    rh, rt = radii
    rm = 0.5 * (rh + rt)
    l1_loc = L1.intersect(_sector(-5, 65, Z_UP - 0.6, Z_EXIT + 0.5, rh - 0.8, rt + 0.8))
    void = _sector(0, 60, Z_UP, Z_EXIT, rh, rt).cut(l1_loc)
    probe = cq.Vector(rm * math.cos(math.radians(PROBE_THETA)), rm * math.sin(math.radians(PROBE_THETA)), 58.5)
    pieces = [s for s in void.Solids() if s.isInside(probe)]
    assert len(pieces) == 1, "probe point not in exactly one void piece"
    P = pieces[0]
    bb = P.BoundingBox()
    assert 1.0 < math.degrees(math.atan2(bb.ymin, bb.xmax)) and bb.zmax <= Z_EXIT + 1e-6

    left, right = _flanks(P, rm)
    curves = _unroll(P.intersect(_cyl_face(rm)).Edges(), rm)
    k = rm * math.pi / 180.0
    lu, ru = left * np.array([k, 1.0]), right * np.array([k, 1.0])
    D = np.linalg.norm(lu[:, None, :] - ru[None, :, :], axis=2)
    i, j = np.unravel_index(np.argmin(D), D.shape)
    tb, tc = left[i], right[j]            # throat ends: vane N flank, vane N+1 flank (theta deg, z)

    def xyz(tz):
        a = math.radians(tz[0])
        return cq.Vector(rm * math.cos(a), rm * math.sin(a), tz[1])

    TB, TC = xyz(tb), xyz(tc)
    M = (TB + TC) * 0.5
    thm = math.atan2(M.y, M.x)
    rhat = cq.Vector(math.cos(thm), math.sin(thm), 0)
    that = cq.Vector(-math.sin(thm), math.cos(thm), 0)
    chord = TC - TB
    cu, cz = chord.dot(that), chord.z
    dvec = np.array([-cz, cu])            # in-plane normal to the chord
    if dvec[1] < 0:
        dvec = -dvec
    dvec /= np.linalg.norm(dvec)          # (tangential, axial) unit vector, backing-out direction
    chord_normal_deg = math.degrees(math.atan2(dvec[1], dvec[0]))
    n3 = that * float(dvec[0]) + cq.Vector(0, 0, 1) * float(dvec[1])   # throat plane normal, downstream
    alpha = SCREW_DEG
    dvec = np.array([math.cos(math.radians(alpha)), math.sin(math.radians(alpha))])
    return dict(L1=L1, l1=l1_loc, P=P, rh=rh, rt=rt, rm=rm, left=left, right=right,
                throat_width=(TC - TB).Length, TB=TB, TC=TC, M=M, thm=thm, n3=n3,
                alpha=alpha, dvec=dvec, chord_normal_deg=chord_normal_deg, curves=curves)



# ---- plug ---------------------------------------------------------------------------
def _flanks(P, r):
    """(left, right) flank curves of passage P at radius r as (theta_deg, z) arrays."""
    curves = _unroll(P.intersect(_cyl_face(r)).Edges(), r)
    pts = np.vstack(curves)
    pts = pts[(pts[:, 1] > 54.0) & (pts[:, 1] < Z_EXIT - 1e-3)]
    zbin = np.round(pts[:, 1] / 0.01).astype(int)
    lo, hi = {}, {}
    for t, b in zip(pts[:, 0], zbin):
        lo[b] = min(lo.get(b, 1e9), t)
        hi[b] = max(hi.get(b, -1e9), t)
    mid = {b: 0.5 * (lo[b] + hi[b]) for b in lo if hi[b] - lo[b] > 1e-3}
    left = np.array([q for q, b in zip(pts, zbin) if b in mid and q[0] < mid[b]])
    right = np.array([q for q, b in zip(pts, zbin) if b in mid and q[0] > mid[b]])
    return left, right


def _flank_theta_at_z(right, z):
    """theta (deg) on the right (vane N+1) flank where it reaches height z."""
    r = right[np.argsort(right[:, 1])]
    return float(np.interp(z, r[:, 1], r[:, 0]))


def _wall_tools(P, region, g):
    """Solids whose union is L1's g-neighbourhood inside `region`'s bbox: each planar flank facet
    of the passage thickened by g into the void, plus a radius-g cylinder along every facet-facet
    edge (rounds the convex L1 edges).  Hub/tip are handled by an annulus intersection."""
    bb = region.BoundingBox()
    pad = 4 * g
    tools, seen = [], set()
    for f in P.Faces():
        fb = f.BoundingBox()
        if (fb.xmax < bb.xmin - pad or fb.xmin > bb.xmax + pad or fb.ymax < bb.ymin - pad
                or fb.ymin > bb.ymax + pad or fb.zmax < bb.zmin - pad or fb.zmin > bb.zmax + pad):
            continue
        if f.geomType() == "CYLINDER" or fb.zlen < 1e-6:     # hub/tip, or z = 59 / z = Z_UP plane
            continue
        if f.geomType() != "PLANE":
            raise RuntimeError(f"non-planar flank face near the plug: {f.geomType()}")
        c, n = f.Center(), f.normalAt()
        if P.isInside(c + n * 1e-3):
            n = n * -1.0
        # n now points out of the void into L1; thicken into the void
        tools.append(cq.Solid.extrudeLinear(f, n * -g))
        for e in f.Edges():
            if e.geomType() != "LINE":
                continue
            a, b = e.startPoint(), e.endPoint()
            if min(a.z, b.z) > Z_TOP + 2 * g:
                continue
            key = tuple(sorted([tuple(np.round(a.toTuple(), 5)), tuple(np.round(b.toTuple(), 5))]))
            if key in seen:
                continue
            seen.add(key)
            L = (b - a)
            tools.append(cq.Solid.makeCylinder(g, L.Length, a, L))
    return tools


@functools.lru_cache(maxsize=None)
def make_plug():
    p = passage()
    g, rm, rh, rt = GLUE_GAP, p["rm"], p["rh"], p["rt"]
    P, M, n3 = p["P"], p["M"], p["n3"]
    # feather truncation: vertical plane through the points where the plug thickness (exit face
    # down to the offset flank) falls to FEATHER_TARGET at the hub-side and tip-side faces
    z_flank = Z_TOP - FEATHER_TARGET - g * 1.05
    cutpts = []
    for r in (rh + g, rt - g):
        a = math.radians(_flank_theta_at_z(_flanks(P, r)[1], z_flank))
        cutpts.append(cq.Vector(r * math.cos(a), r * math.sin(a), 0))
    cdir = cutpts[1] - cutpts[0]
    cnorm = cq.Vector(0, 0, 1).cross(cdir).normalized()       # horizontal normal of the cut plane
    if cnorm.dot(cq.Vector(-math.sin(p["thm"]), math.cos(p["thm"]), 0)) > 0:
        cnorm = cnorm * -1.0                                    # keep the side toward the nose
    ann = (cq.Workplane("XY", origin=(0, 0, 49)).circle(rt - g).circle(rh + g).extrude(11)).val()
    Pt = P
    for h in (_halfspace(M, n3), _halfspace((0, 0, Z_TOP), (0, 0, -1)), _halfspace(cutpts[0], cnorm), ann):
        Pt = Pt.intersect(h)
    assert len(Pt.Solids()) == 1
    Pt = Pt.Solids()[0]
    tools = _wall_tools(P, Pt, g)
    cut = Pt.cut(*tools, tol=1e-6)    # fuzzy: tool faces are coplanar with Pt's wall faces
    sols = sorted(cut.Solids(), key=lambda s: -s.Volume())
    plug = sols[0]
    assert plug.isValid()
    # tiny slivers left by the boolean (< 0.05 mm3) are dropped; anything bigger is an error
    assert all(s.Volume() < 0.05 for s in sols[1:]), [s.Volume() for s in sols]
    plug = plug.clean()
    th_cut = math.degrees(math.atan2(cutpts[0].y, cutpts[0].x))

    # tweezer hole in the exit face; keep only if the wall left around it is >= HOLE_MIN_REMAIN
    hole = dict(added=False, reason="")
    best = None
    th_nose = math.degrees(p["thm"]) + 0.0
    for th in np.arange(th_nose, th_cut, 0.25):
        cand = _hole_cut(plug, p, th)
        if cand is None:
            continue
        t = min_wall(cand, n=14, only=lambda f: _in_hole(f, p, th))
        if t >= HOLE_MIN_REMAIN and (best is None or t > best[0]):
            best = (t, th, cand)
    if best is not None:
        plug = best[2]
        hole = dict(added=True, theta_deg=best[1], wall_left_mm=best[0])
    else:
        hole["reason"] = "no position leaves >= %.1f mm around a %.1f mm x %.1f mm hole" % (
            HOLE_MIN_REMAIN, HOLE_D, HOLE_DEPTH)
    assert len(plug.Solids()) == 1 and plug.isValid()
    return dict(plug=plug, th_cut=th_cut, hole=hole, tools=len(tools))


def _hole_xy(p, th_deg):
    a = math.radians(th_deg)
    return p["rm"] * math.cos(a), p["rm"] * math.sin(a)


def _hole_cut(plug, p, th_deg):
    x, y = _hole_xy(p, th_deg)
    cyl = cq.Workplane("XY", origin=(x, y, Z_TOP - HOLE_DEPTH)).circle(HOLE_D / 2).extrude(HOLE_DEPTH + 0.5).val()
    # hole must lie fully inside the exit face
    if plug.intersect(cyl).Volume() < 0.999 * math.pi * (HOLE_D / 2) ** 2 * HOLE_DEPTH:
        return None
    out = plug.cut(cyl)
    return out.Solids()[0] if len(out.Solids()) == 1 else None


def _in_hole(face, p, th_deg):
    x, y = _hole_xy(p, th_deg)
    c = face.Center()
    return math.hypot(c.x - x, c.y - y) < HOLE_D / 2 + 1e-3 and c.z > Z_TOP - HOLE_DEPTH - 1e-3 and face.Area() < 20


# ---- measurements ---------------------------------------------------------------------
def _face_samples(face, n, edge_clear=0.0):
    """Interior (u,v) samples of a face: list of (point, outward normal).  Samples closer than
    `edge_clear` to the face boundary are dropped."""
    ad = BRepAdaptor_Surface(face.wrapped)
    u0, u1, v0, v1 = ad.FirstUParameter(), ad.LastUParameter(), ad.FirstVParameter(), ad.LastVParameter()
    pts = []
    for u in np.linspace(u0, u1, n + 2)[1:-1]:
        for v in np.linspace(v0, v1, n + 2)[1:-1]:
            c = BRepClass_FaceClassifier(face.wrapped, gp_Pnt2d(float(u), float(v)), 1e-7)
            if c.State() == TopAbs_IN:
                pt = ad.Value(float(u), float(v))
                pts.append(cq.Vector(pt.X(), pt.Y(), pt.Z()))
    out = []
    for pt in pts:
        if edge_clear > 0:
            v = BRepBuilderAPI_MakeVertex(gp_Pnt(pt.x, pt.y, pt.z)).Vertex()
            ds = BRepExtrema_DistShapeShape(v, face.outerWire().wrapped)
            ds.Perform()
            if ds.Value() < edge_clear:
                continue
        out.append((pt, face.normalAt(pt)))
    return out


def min_wall(solid, n=24, only=None, edge_clear=EDGE_CLEAR):
    """Approximate minimum wall: cast a ray inward from sample points on every face
    along the inward normal and take the distance to the next surface hit.  Samples within
    `edge_clear` of a face edge are skipped: at a corner the normal ray exits through the
    neighbouring face after a few microns, which is a corner, not a thin wall.  (The only
    designed thin end, the truncated tail, is sized by FEATHER_TARGET instead.)"""
    inter = IntCurvesFace_ShapeIntersector()
    inter.Load(solid.wrapped, 1e-6)
    best = 1e9
    for f in solid.Faces():
        if only is not None and not only(f):
            continue
        samples = _face_samples(f, n, edge_clear)
        if not samples:
            continue
        # make sure the normal points outward
        p0, n0 = samples[len(samples) // 2]
        if solid.isInside(p0 - n0 * 1e-3):
            sign = 1.0
        else:
            sign = -1.0
        for pt, nn in samples:
            d = nn * (-sign)
            lin = gp_Lin(gp_Pnt(pt.x, pt.y, pt.z), gp_Dir(d.x, d.y, d.z))
            inter.Perform(lin, 1e-4, 50.0)
            ts = [inter.WParameter(i) for i in range(1, inter.NbPnt() + 1)]
            ts = [t for t in ts if t > 1e-4]
            if ts:
                best = min(best, min(ts))
    return best


def bond_area(plug, l1, tol=GLUE_GAP + 0.05, n=12):
    """Area of plug faces within `tol` of L1 (area-weighted sampling per face)."""
    total = 0.0
    for f in plug.Faces():
        samples = _face_samples(f, n)
        if not samples:
            continue
        near = 0
        for pt, _ in samples:
            v = BRepBuilderAPI_MakeVertex(gp_Pnt(pt.x, pt.y, pt.z)).Vertex()
            ds = BRepExtrema_DistShapeShape(v, l1.wrapped)
            ds.Perform()
            if ds.Value() <= tol:
                near += 1
        total += f.Area() * near / len(samples)
    return total


def screw(shape, t, alpha_dir, rm):
    """Back the shape out by path length t along the screw direction (installed -> out)."""
    phi = math.degrees(t * alpha_dir[0] / rm)
    return _rot(shape, phi).translate(cq.Vector(0, 0, t * alpha_dir[1]))


def insertion_sweep(plug, p, steps=None):
    """Interference volume at each step of the backing-out screw motion until fully clear."""
    zmin = plug.BoundingBox().zmin
    t_end = (Z_EXIT - zmin) / p["dvec"][1] + 0.3
    if steps is None:
        steps = sorted(set(list(np.linspace(0, t_end, 40)) + [0.02, 0.05, 0.1, 0.2, 0.3, 0.5]))
    res = []
    for t in steps:
        moved = screw(plug, t, p["dvec"], p["rm"])
        res.append((float(t), moved.intersect(p["l1"]).Volume()))
    return res


def section_area(shape, origin, normal):
    pl = cq.Face.makePlane(300, 300, cq.Vector(*origin), cq.Vector(*normal))
    out = shape.intersect(pl)
    faces = out.Faces()
    return sum(f.Area() for f in faces), sum(e.Length() for f in faces for e in f.Wires()[0].Edges())


def closure(p, plug, s=0.02):
    """Open area left at the throat after the plug is in, vs. the glue-gap ring."""
    org = p["M"] + p["n3"] * s
    a_void, per = section_area(p["P"], org, p["n3"])
    a_plug, _ = section_area(plug, org, p["n3"])
    a_throat, per_throat = section_area(p["P"], p["M"], p["n3"])
    return dict(a_throat=a_throat, per_throat=per_throat, a_open=a_void - a_plug,
                ring=per_throat * GLUE_GAP)


# ---- orientation + exports ------------------------------------------------------------
def to_print(shape, th_ref_deg):
    """Installed frame -> print frame: rotate plug to the +x axis, flip so the exit face is down."""
    s = _rot(shape, -th_ref_deg).rotate(cq.Vector(0, 0, 0), cq.Vector(1, 0, 0), 180)
    return s


def print_plug(plug, p):
    s = to_print(plug, math.degrees(p["thm"]))
    bb = s.BoundingBox()
    return s.translate(cq.Vector(-(bb.xmin + bb.xmax) / 2, -(bb.ymin + bb.ymax) / 2, -bb.zmin))


def plug_grid(printed):
    bb = printed.BoundingBox()
    nx, ny = PRINT_GRID
    dx, dy = bb.xlen + PRINT_SPACING, bb.ylen + PRINT_SPACING
    parts = [printed.translate(cq.Vector((i - (nx - 1) / 2) * dx, (j - (ny - 1) / 2) * dy, 0))
             for j in range(ny) for i in range(nx)]
    return cq.Compound.makeCompound(parts)


def _plot(p, plug):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    rm, k = p["rm"], p["rm"] * math.pi / 180.0
    L1, l1 = p["L1"], p["l1"]
    # --- unrolled view at mean radius
    fig, ax = plt.subplots(figsize=(13, 5.5))
    vanes = l1.intersect(_cyl_face(rm))
    for f in vanes.Faces():
        for w in f.Wires():
            for c in _unroll(w.Edges(), rm, 150):
                ax.plot(c[:, 0] * k, c[:, 1], color="0.25", lw=1.0)
    secp = plug.intersect(_cyl_face(rm))
    for f in secp.Faces():
        for w in f.Wires():
            q = np.array([(math.degrees(math.atan2(v.y, v.x)) * k, v.z) for v in _wire_pts(w, 150)])
            ax.fill(q[:, 0], q[:, 1], color="C3", alpha=0.25)
            ax.plot(q[:, 0], q[:, 1], color="C3", lw=1.6)
    ax.axhline(Z_EXIT, color="C0", ls="--", lw=0.8)
    ax.axhline(Z_TOP, color="C3", ls=":", lw=0.8)
    ax.axhline(Z_ROTOR, color="0.5", ls="--", lw=0.8)
    ax.annotate("z=59 exit face of L1", (8.5, Z_EXIT + 0.08), fontsize=8, color="C0")
    ax.annotate("rotor 1 face z=60", (8.5, Z_ROTOR + 0.08), fontsize=8, color="0.4")
    tb, tc = p["TB"], p["TC"]
    ua = lambda v: rm * math.atan2(v.y, v.x)
    ax.plot([ua(tb), ua(tc)], [tb.z, tc.z], color="C2", lw=2, label="throat")
    ax.set_xlim(8, 30)
    ax.set_ylim(53.5, 60.6)
    ax.set_aspect(1)
    ax.set_xlabel(f"theta * r  at r = {rm} mm  [mm]")
    ax.set_ylabel("z [mm]")
    ax.set_title("Unrolled view at mean radius: vanes (grey), plug section (red), throat (green)")
    ax.legend(loc="lower right")
    fig.tight_layout()
    fig.savefig(OUT / "unrolled.png", dpi=130)
    plt.close(fig)

    # --- end view: looking along -z at the exit face
    fig, ax = plt.subplots(figsize=(8, 8))
    thm = math.degrees(p["thm"])
    zs = Z_TOP - 0.3
    view = _sector(thm - 40, thm + 40, zs - 0.05, zs + 0.05, p["rh"], p["rt"])
    slab = l1.intersect(cq.Face.makePlane(300, 300, cq.Vector(0, 0, zs), cq.Vector(0, 0, 1))).intersect(view)
    for f in slab.Faces():
        for w in f.Wires():
            q = np.array([(v.x, v.y) for v in _wire_pts(w)])
            ax.fill(q[:, 0], q[:, 1], color="0.72", ec="0.25", lw=0.6)
    top = plug.intersect(cq.Face.makePlane(300, 300, cq.Vector(0, 0, Z_TOP - 0.01), cq.Vector(0, 0, 1)))
    for f in top.Faces():
        for w in f.Wires():
            q = np.array([(v.x, v.y) for v in _wire_pts(w)])
            ax.fill(q[:, 0], q[:, 1], color="C3", alpha=0.8, ec="C3", lw=1.0)
    for r in (p["rh"], p["rt"]):
        a = np.radians(np.linspace(thm - 40, thm + 40, 200))
        ax.plot(r * np.cos(a), r * np.sin(a), color="0.3", lw=0.8)
    ax.set_aspect(1)
    ax.set_title(f"End view along -z, slice at z = {zs:.2f}: vanes (grey), plug exit face (red, z = {Z_TOP})")
    fig.tight_layout()
    fig.savefig(OUT / "end_view.png", dpi=130)
    plt.close(fig)


def main():
    OUT.mkdir(exist_ok=True)
    p = passage()
    mp = make_plug()
    plug = mp["plug"]
    printed = print_plug(plug, p)
    cq.exporters.export(printed, str(OUT / "plug.step"))
    cq.exporters.export(printed, str(OUT / "plug.stl"), tolerance=0.005, angularTolerance=0.05)
    cq.exporters.export(plug_grid(printed), str(OUT / "plugs_x24.stl"), tolerance=0.005, angularTolerance=0.05)
    asm = cq.Compound.makeCompound([p["L1"], plug])
    cq.exporters.export(asm, str(OUT / "check_assembly.step"))
    _plot(p, plug)
    cl = closure(p, plug)
    sweep = insertion_sweep(plug, p)
    bb = plug.BoundingBox()
    meas = dict(
        rh=p["rh"], rt=p["rt"], throat_width_mm=p["throat_width"], throat_area_mm2=cl["a_throat"],
        pressure_load_N=cl["a_throat"] * THROAT_PSI_G * PSI_TO_MPA,
        screw_dir_deg_from_tangential=p["alpha"], throat_chord_normal_deg=p["chord_normal_deg"],
        screw_pitch_mm_per_rev=2 * math.pi * p["rm"] * math.tan(math.radians(p["alpha"])),
        plug_volume_mm3=plug.Volume(), plug_z_max=bb.zmax, recess=RECESS, glue_gap=GLUE_GAP,
        bond_area_mm2=bond_area(plug, p["l1"]), min_wall_mm=min_wall(plug),
        open_area_mm2=cl["a_open"], gap_ring_mm2=cl["ring"], hole=mp["hole"],
        max_sweep_interference_mm3=max(v for _, v in sweep), sweep_steps=len(sweep),
    )
    (OUT / "measurements.json").write_text(json.dumps(meas, indent=2, default=float))
    print(json.dumps(meas, indent=2, default=float))


if __name__ == "__main__":
    main()
