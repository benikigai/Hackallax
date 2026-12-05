# Blade ("fin") geometry

Files are CSV outlines `x_mm,y_mm` (closed blade profile, x axial, y tangential, at mean radius, unrolled to 2D) plus `design.json` (all numbers incl. pitch, throat, angles) and `cascade.png` (picture of the cascade). All units mm / degrees. Row-local frame: each row's CSV starts near (0,0) at its own leading edge; `design.json` gives global axial offsets where relevant. Angles measured from the axial direction.

| Folder | Files | Row | Blades | Pitch mm | Axial chord mm | Metal angles in -> out (deg) | Throat mm | Design status |
|---|---|---|---|---|---|---|---|---|
| phase1_single_stage | nozzle.csv | inlet nozzle | 17 | 8.464 | 9 | 0 -> 67.53 | 2.482 | Phase 1, superseded (choked/supersonic) |
| phase1_single_stage | rotor.csv | impulse rotor | 23 | 6.256 | 7 | 60.34 -> -60.34 (symmetric) | arc channel 2.845 | Phase 1, superseded |
| phase1_single_stage | outlet_stator.csv | outlet stator | 19 | 7.573 | 8 | -37.42 -> 49.99 | 5.250 | Phase 1, superseded |
| n4r50_four_stage_reaction/stage1_original | nozzle.csv, rotor.csv | stage 1 | 21 / 25 | 7.151 / 6.007 | 8 / 7 | N 0 -> 65.69; R 33.53 -> -67.65 | 2.446 / 2.054 | REJECTED architecture; rotor replaced by rev2 |
| n4r50_four_stage_reaction/stage1_rev2 | nozzle.csv, rotor.csv | stage 1 | 21 / 25 | 7.151 / 6.007 | 8 / 7 | N 0 -> 65.69; R 33.53 -> -64.87 | 2.446 / 2.451 | REJECTED architecture |
| n4r50_four_stage_reaction/stage2 | nozzle.csv, rotor.csv | stage 2 | 21 / 25 | 7.151 / 6.007 | 8 / 7 | N -33.5 -> 67.60; R 31.39 -> -64.16 | 2.446 / 2.525 | REJECTED architecture |
| n4r50_four_stage_reaction/stage3 | nozzle.csv, rotor.csv | stage 3 | 21 / 25 | 6.841 / 5.746 | 8 / 7 | N -37.18 -> 67.49; R 28.30 -> -63.42 | 2.340 / 2.429 | REJECTED architecture |
| n4r50_four_stage_reaction/stage4 | nozzle.csv, rotor.csv | stage 4 | 21 / 25 | 6.104 / 5.127 | 8 / 7 | N -34.37 -> 66.39; R 31.11 -> -62.68 | 2.088 / 2.155 | REJECTED architecture |
| n4r50_four_stage_reaction/coupled3d_24blade_layout | layout.json | 3D 8-row axial layout | 24 per row | 2*pi*r/24 | 8 / 7 | see geom.py | - | REJECTED architecture |
| curtis_five_region | (none yet) | five-region impulse | - | - | - | - | - | IN PROGRESS, see its README |

Notes:
- Mean diameter / blade height: phase 1 45.8 / 5 mm; n4r50 stages 1-4: 47.8/3.0, 47.8/3.0, 45.73/5.07, 40.8/10.0 mm (design.json `D_mean_mm`, `blade_height_mm`).
- The 24-blade 3D profiles are NOT stored as files: `scripts/candidates/n4r50/coupled3d/geom.py` regenerates them (24 blades per row, tip radius 25.4 mm, blade heights 1.73 / 2.78 / 5.07 / 10.0 mm for stages 1-4). `layout.json` is the generated axial row layout.
- `phase1_single_stage/preview3d_geometry.json` is the 3D preview geometry for the first design.
- Rotor in phase 1: design.json `rotor` holds the circular-arc construction (Rp 4.03 mm, Rs 1.18 mm, channel width 2.845 mm).
