"""Mesh every named solid of the turbine STEP into one compact binary for the slide viewer.

Usage:  python export_cad.py ../../cad/curtis_blockout.step ../build/viewer/cad_parts
Needs:  pip install cadquery-ocp numpy

Writes <out>.bin (per part: float32 xyz positions then uint16/uint32 indices,
vertices kept per CAD face so edges stay crisp) and <out>.json (name, offsets, counts, bbox).
"""
import sys, json
import numpy as np
from OCP.STEPControl import STEPControl_Reader
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_SOLID, TopAbs_FACE, TopAbs_REVERSED
from OCP.TopoDS import TopoDS
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.BRep import BRep_Tool
from OCP.TopLoc import TopLoc_Location

src, out = sys.argv[1], sys.argv[2]
LIN, ANG = 0.12, 0.35  # mm chordal deflection, rad angular deflection

reader = STEPControl_Reader()
assert reader.ReadFile(src) == 1, "cannot read STEP"
reader.TransferRoots()
shape = reader.OneShape()
tr = reader.WS().TransferReader()


def mesh_solid(solid):
    BRepMesh_IncrementalMesh(solid, LIN, False, ANG, True)
    V, F, off = [], [], 0
    ex = TopExp_Explorer(solid, TopAbs_FACE)
    while ex.More():
        face = TopoDS.Face(ex.Current())
        loc = TopLoc_Location()
        tri = BRep_Tool.Triangulation_s(face, loc)
        if tri is not None:
            t = loc.Transformation()
            for i in range(1, tri.NbNodes() + 1):
                p = tri.Node(i).Transformed(t)
                V.append((p.X(), p.Y(), p.Z()))
            rev = face.Orientation() == TopAbs_REVERSED
            for i in range(1, tri.NbTriangles() + 1):
                a, b, c = tri.Triangle(i).Get()
                F.append((off + a - 1, off + c - 1, off + b - 1) if rev else (off + a - 1, off + b - 1, off + c - 1))
            off += tri.NbNodes()
        ex.Next()
    return np.asarray(V, np.float32), np.asarray(F, np.int64)


parts, blob, used = [], bytearray(), set()
ex = TopExp_Explorer(shape, TopAbs_SOLID)
n = 0
while ex.More():
    solid = ex.Current()
    ent = tr.EntityFromShapeResult(solid, 1)
    name = ent.Name().ToCString() if ent is not None and hasattr(ent, "Name") else ""
    if not name or name == "NONE":
        name = f"solid_{n}"
    V, F = mesh_solid(solid)
    if len(F):
        base, k = name, 2
        while name in used:
            name, k = f"{base} #{k}", k + 1
        used.add(name)
        idx_t = np.uint16 if len(V) < 65536 else np.uint32
        while len(blob) % 4:
            blob += b"\0"
        p_off = len(blob); blob += V.tobytes()
        i_off = len(blob); blob += F.astype(idx_t).tobytes()
        parts.append(dict(name=name, pos=p_off, nv=len(V), idx=i_off, ni=F.size,
                          i32=idx_t is np.uint32,
                          bbox=[V.min(0).round(2).tolist(), V.max(0).round(2).tolist()]))
    n += 1
    ex.Next()

open(out + ".bin", "wb").write(bytes(blob))
json.dump(parts, open(out + ".json", "w"), indent=0)
print(f"{len(parts)} parts, {sum(p['ni'] for p in parts)//3} triangles, {len(blob)/1e6:.2f} MB")
