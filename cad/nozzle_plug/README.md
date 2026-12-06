# Nozzle exit plug

A small printed plug that blocks one nozzle passage of the turbine's inlet stator (L1). It is glued in from the exit face with gel cyanoacrylate. Print as many as you want passages blocked.

The plug is cut from the real L1 solid in `cad/curtis_blockout.step` (passage void = annular sector minus L1), not from typed-in vane coordinates. It fills the pocket downstream of the throat plus a nose that stops at the throat plane, so it closes the passage at its narrowest section and cannot be inserted past it.

**Nothing here has been printed or tested.** Fits are checked in CAD only. Retention is by glue alone.

## Print

Files are in `out/`. `plug.stl` is one plug, exit-side face down on z = 0. `plugs_x24.stl` is 24 copies (6 x 4, 4 mm between parts). `plug.step` is the same part in the print frame.

| Setting | Value |
|---|---|
| Orientation | Flat exit-side face on the bed (as exported) |
| Material | PETG |
| Infill | 100% |
| Layer height | 0.1 to 0.15 mm |
| Supports | None. The upper flank (about 1.4 mm long) is a 34 degree overhang; cool it well |

Size is 5.4 x 6.5 x 2.9 mm. The sloped flank is stair-stepped by the layers. The bond line is 0.1 mm, sized for gel CA. Dry-fit every plug and lightly sand any bead on the flank faces before gluing.

## Gluing

1. Remove the 8 case bolts and pull the L3 casing to expose the exit face.
2. Degrease the passage and the plug (isopropyl alcohol).
3. Dry-fit with the motion below. It should drop to the throat and stop with the exit face below the L1 face.
4. Put gel CA on the two flank faces and the hub and tip faces of the plug. Keep it off the nose face and the exit face.
5. Insert with the screw motion below. The plug stops at the throat.
6. Lay a straightedge across the exit face: the plug must be flush or below. It sits 0.25 mm below by design.
7. Cure fully before reassembly.

Leave the open passages adjacent, in one arc, rather than scattered around the ring.

First run at low pressure, then step up.

## Insertion motion

A screw motion about the turbine axis. Going in (reverse of backing out) the plug rotates toward -theta while moving -z. Backing out it rotates toward +theta while moving +z, along 32.0 degrees from the tangent direction (pitch 114.8 mm per turn at r = 29.25 mm).

Swept in CAD in 46 steps until fully clear of L1: zero interference at every step, and also at 31.6 and 32.4 degrees. A pure axial pull was not tested, because the passage leans about 33 degrees from the tangent. The throat-chord normal (33.3 degrees) clips a vane edge by 1.3e-3 mm3, so 32.0 is used instead. In practice: slide it in along the passage direction, as a rigid body, not straight down.

## Numbers

| Quantity | Value |
|---|---|
| Hub / tip radius (from STEP) | 26.75 / 31.75 mm |
| Throat width (min flank to flank, r = 29.25) | 2.44 mm |
| Throat area (section at throat plane) | 12.2 mm2 |
| Throat load at 110 psig (area x 0.758 MPa) | 9.3 N |
| Bond area (plug faces within 0.15 mm of L1) | 51 mm2 |
| Plug volume | 40.5 mm3 |
| Exit-side face recess below z = 59 | 0.25 mm (gap to rotor at z = 60: 1.25 mm) |
| Glue gap (all faces touching L1) | 0.10 mm |
| Open area left at throat before glue | 1.45 mm2 (glue-gap ring: 1.49 mm2) |
| Minimum wall | 0.60 mm (tail is truncated at 0.55 mm thick) |
| Pick hole in exit face | 1.2 mm dia x 1.0 mm deep; 0.80 mm wall left |

The 9.3 N is throat area times gauge pressure, an upper-bound style estimate; recompute if the throat area changes. Bond shear strength has not been measured. The plug is wedge-shaped and pushed downstream into the larger pocket by pressure, so the glue is the only thing holding it.

Minimum wall is approximate: rays cast inward along the surface normals from sample points on every face, skipping samples within 0.15 mm of a face edge (at a corner the ray exits a neighbouring face after microns, which is not a thin wall).

## Regenerate

```
python build.py          # writes out/ (STEP, STL, PNG, measurements.json)
python -m pytest -s test_build.py
```

Needs `cadquery`, `numpy` and `matplotlib` (plots only). The first run reads the 24 MB STEP, about 40 s, and caches L1 as a BREP in the temp dir.

`out/unrolled.png` is the view at r = 29.25 (theta x r against z) with the plug in its passage. `out/end_view.png` looks down -z at the exit face. `out/check_assembly.step` is L1 plus one plug in the turbine frame.
