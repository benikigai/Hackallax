"""Usage: python build/make_as_built_step.py ../cad/curtis_blockout.step ../cad/curtis_as_built_1stage.step  (needs cadquery-ocp)"""
# As-built one-stage STEP from the two-stage assembly. Reads every named solid (as export_cad.py does),
# drops L3+L4, rotor 2 (+CF, flange, its 4 screws) and the spacer, moves parts downstream of the cut 26 mm
# toward the inlet, and writes a flat named assembly.
import sys, re
from OCP.STEPControl import STEPControl_Reader, STEPControl_AsIs
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_SOLID
from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib
from OCP.gp import gp_Trsf, gp_Vec
from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString
from OCP.XCAFDoc import XCAFDoc_DocumentTool
from OCP.TDataStd import TDataStd_Name
from OCP.STEPCAFControl import STEPCAFControl_Writer
from OCP.TopoDS import TopoDS_Compound
from OCP.BRep import BRep_Builder
src, out = sys.argv[1], sys.argv[2]
r = STEPControl_Reader(); assert r.ReadFile(src) == 1; r.TransferRoots()
shape = r.OneShape(); tr = r.WS().TransferReader()
doc = TDocStd_Document(TCollection_ExtendedString("XmlOcaf"))
st = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
asm = BRep_Builder(); comp = TopoDS_Compound(); asm.MakeCompound(comp)
kept = []
ex = TopExp_Explorer(shape, TopAbs_SOLID); n = 0; drop = shift = 0
while ex.More():
    s = ex.Current(); ent = tr.EntityFromShapeResult(s, 1)
    nm = ent.Name().ToCString() if ent is not None and hasattr(ent, "Name") else ""
    if not nm or nm == "NONE": nm = f"dyno part {n}"
    n += 1; ex.Next()
    b = Bnd_Box(); BRepBndLib.Add_s(s, b); z0 = b.CornerMin().Z()
    if re.match(r'^(L3\+L4|Rotor 2|Rotor spacer)', nm) or (nm.startswith('Flange screw') and z0 > 75):
        drop += 1; continue
    if z0 >= 82.5 and not re.match(r'^(Shaft$|Case (bolt|nut))', nm):
        t = gp_Trsf(); t.SetTranslation(gp_Vec(0, 0, -26)); s = BRepBuilderAPI_Transform(s, t, True).Shape(); shift += 1
    kept.append((nm, s))
root = st.NewShape()
TDataStd_Name.Set_s(root, TCollection_ExtendedString("Curtis air turbine, as built (one stage)"))
for nm, s in kept:
    lab = st.AddShape(s, False)
    TDataStd_Name.Set_s(lab, TCollection_ExtendedString(nm))
    from OCP.TopLoc import TopLoc_Location
    c = st.AddComponent(root, lab, TopLoc_Location())
    TDataStd_Name.Set_s(c, TCollection_ExtendedString(nm))
st.UpdateAssemblies()
w = STEPCAFControl_Writer(); w.SetNameMode(True); w.Transfer(doc, STEPControl_AsIs); w.Write(out)
print(f"kept {len(kept)}, dropped {drop}, moved {shift}")
