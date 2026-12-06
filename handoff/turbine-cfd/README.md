# Turbine CFD handoff (WORK IN PROGRESS)

> **WORK IN PROGRESS. Nothing here is a finished or validated design.**
> Any agent or person continuing this work must FIRST clarify the intended next step with the project owner and get confirmation before doing further work.
> Do NOT assume earlier design choices are still wanted. In particular the four-stage 50%-reaction design (`n4r50`) was REJECTED by the project owner.

(Same notice in `WIP_NOTICE.md` / `AGENTS.md`.)

## Goal and fixed inputs
Simple CFD study (OpenFOAM 14) of a small axial air turbine.

| Input | Value |
|---|---|
| Working fluid | compressed air, room temperature (293 K) |
| Inlet | 175 psig = 189.7 psia (1.308 MPa total) |
| Exhaust | atmosphere (14.7 psia) |
| Rotor tip diameter | 2 in = 50.8 mm |
| Speed start point | 60,000 rpm |
| Operating range (eventual) | roughly 50-175 psi inlet |
| Rotor material | PETG plastic, carbon-fibre overwrap on the OD |

## Current required architecture (from the project owner)
Strictly impulse, exactly five regions:
1. inlet stator (nozzle) annulus
2. rotor 1 (symmetric impulse foil)
3. redirect stator (symmetric impulse foil)
4. rotor 2 (same blade as rotor 1)
5. outlet annulus

## Status per phase
| Phase | Content | Status |
|---|---|---|
| 1 | Single stage, impulse rotor, 3 rows (nozzle, rotor, outlet stator), 2D cascades, `foamRun -solver shockFluid` | Done; design superseded (rows choke / supersonic) |
| 2 | Mean-line sweep (`explore/`), closed-form rotor stress estimate (`structure/`) | Done (stress numbers rest on assumed material values) |
| 3 | `n4r50`: four-stage 50%-reaction, 2D steady CFD per row with mass-flow matching, then 3D coupled frozen-rotor run, web viewer | Done technically; **REJECTED by the user as the wrong architecture** |
| 4 | `curtis/`: five-region impulse (above) | **IN PROGRESS, just started.** Mean-line and blade geometry were being generated; no CFD. The `curtis/` directory did not exist yet on the original host when this folder was assembled, so nothing from it is included. Look in `/home/labyoga0/src/reaction-turbine-mvp/curtis/` for newer material. |

## Key results (numbers from results files)
**Phase 1 (2D, one passage, 60 krpm, mean D 45.8 mm, U 143.9 m/s).** Mean-line design: nozzle exit M 1.485, rotor relative M 1.03, 0.652 kg/s, 47.8 kW (eff 0.48 of isentropic drop, total-to-static).
- Nozzle row CFD: mass flow 7.58 vs 7.67 kg/s/m expected; station-2 mass-averaged Mach 1.33 (design 1.485), p 59.7 psia (design 52.8), peak Mach 1.78. Choked/supersonic.
- Rotor row, with design inlet state: 4.21 kg/s/m vs 5.67 required (cannot pass the nozzle flow); force-based power 33.8 kW vs 47.8 design; relative exit M 0.92. Static pressure drop across rotor only 36 kPa (not constant pressure).
- Rotor "handoff" run (inlet total pressure raised to pass 5.61 kg/s/m): 47.2 kW, relative exit M 1.18, max Ma_rel 2.24.
- Outlet stator: station 4 Mach 1.25 (max 1.88), p 25.4 psia at exit plane vs 14.7 design.
- Pressure ratio per row about 3.6:1 (explore sweep, N=2 impulse); single-row full drop is 12.9:1.

**Phase 2 mean-line sweep** (`results/phase2_explore/summary.md`, 60 krpm, alpha2 = 70 deg): N=1 impulse stage has nozzle PR 12.9 and max M 2.10; unchoked designs appear only with N >= 4-5 impulse or N >= 3 at 50% reaction. 4 stages at 50% reaction: max M 0.756, efficiency 0.895, 31.7 kW, 0.232 kg/s (lossy, phi = psi = 0.95).

**Phase 2 stress** (`results/phase2_structure/stress_summary.md`, 23 blades, disc R 20.4 mm, bore 3 mm, 1 mm CF ring): lowest PETG safety factor (vs assumed 25 MPa across-layer allowable) 1.50 at 60 krpm, 1.10 at 70 krpm, 0.84 at 80 krpm; unwrapped 1.14 at 60 krpm. Ring SF 12.9 (1200 MPa) / 6.4 (600 MPa) at 60 krpm. Cold running (dT 43-90 K) with a bonded ring can drop PETG SF to about 0.7-1.0. Closed-form only, no FEA.

**Phase 3 n4r50 2D** (`results/phase3_n4r50_2d/stages/results.json`): all rows subsonic. Stage matched p2 (psia) 139.8 / 75.4 / 39.8 / 21.0; mass-flow mismatch below 0.04%; peak Mach nozzle 0.74-0.81, rotor relative 0.88-0.92; stage work 40.0 / 38.4 / 33.0 / 27.4 kJ/kg, sum 138.8 vs mean-line 136.5, ideal 152.6 kJ/kg; total-to-static eta per stage 0.81-0.82. Stage-to-stage inlet states are assumed from mean-line, not chained (chain check: stage-2 exit vs stage-3 assumed inlet angle differs 7.9 deg).

**Phase 3 n4r50 3D** (`results/phase3_n4r50_3d/results.json`, 8 rows, 24 blades/row, 235k cells, frozen rotor/MRF, 600 iterations): 0.2467 kg/s, mass imbalance 0.0025%, shaft power 32.2 kW, work 130.5 kJ/kg, eta_ts 0.855 (torque) / 0.862 (T0), peak M 0.991, no supersonic cells. 3D vs 2D differences: stage reaction 0.47-0.49 (pressure), work from torque 35.0/36.5/31.9/27.2 kJ/kg.

## Known problems and open questions
- A single nozzle row taking the whole 12.9:1 pressure drop is necessarily choked and supersonic (design rows, shocks, losses).
- An identical rotor 2 will see a large incidence mismatch (its inlet flow comes from the redirect stator at a different angle).
- Outlet annulus: plain or bladed? NOT confirmed by the user.
- Design inlet pressure within 50-175 psi: undecided.
- How to treat the 50-175 psi range (off-design, variable nozzle area, choked behavior)?
- Rotor blade count, blade height and axial lengths for the five-region design are not chosen.

## What to do next (questions to confirm with the project owner, not instructions)
1. Is the five-region impulse architecture still the target as written above?
2. Plain or bladed outlet annulus?
3. Which design inlet pressure (50-175 psi) should be used first?
4. Is a supersonic converging-diverging single nozzle acceptable, or should the pressure drop be split?
5. Should rotor 2 be the same blade as rotor 1 even with the incidence mismatch, or re-staggered?
6. Should 2D cascade CFD (as in phases 1 and 3) come first, then 3D?

## How to regenerate
OpenFOAM must be sourced as `. /opt/openfoam14/etc/bashrc ParaView_TYPE=none` on the original host (plain sourcing hangs). Paths inside scripts refer to the original layout (`reaction-turbine-mvp/...`); `scripts/` preserves relative layout.
- Phase 1 geometry: `scripts/geometry/make_blades.py` (writes csv/design.json/cascade.png). 3D preview: `scripts/preview3d/build_preview.py`.
- Mean-line sweep: `scripts/explore/meanline.py`. Stress: `scripts/structure/rotor_stress.py`.
- n4r50 stage 1: `scripts/candidates/n4r50/make_stage1.py`, `rev2/make_stage1.py`; stages 2-4: `stages/make_stage.py` + `stagelib.py`.
- 2D row case: per case `scripts/mk.sh` (gmsh -> gmshToFoam -> createPatch), `make_geo.py`, `Allrun`, `post.py`. Mass-flow matching drivers: `cases/stage1_match*/match.py`, `final.py`, `polish.py`.
- Skeleton cases (no mesh, no results) in `scripts/case_skeletons/`: `2d_shockFluid_row`, `2d_steady_row`, `3d_coupled`. The 3D skeleton has no `0/U,T,p`: `setup_case.py` writes them (nonuniform, 5 MB each).
- 3D: `scripts/candidates/n4r50/coupled3d/Allrun` (build_mesh.py -> setup_case.py -> run_case.sh -> post.py). Viewer data: `coupled3d/viewer/{export,streamlines,vtk_export}.py`.

Practical notes:
- Meshing: gmsh -> gmshToFoam -> createPatch (cyclics).
- shockFluid rows: directed total-pressure inlets, waveTransmissive outlets, `foamRun -solver shockFluid`.
- Subsonic rows: steady `foamRun -solver fluid`.
- 3D: MRF + createNonConformalCouples + rotational cyclics work in OpenFOAM 14. The energy equation needs an added source term for rotor work under MRF (coded fvModel, see `case_skeletons/3d_coupled/constant/fvModels` and `setup_case.py`). MRFnoSlip needs MRFZoneName when there are several zones.
- Streamlines were computed with a custom integrator (`streamlines.py`).

## Folder map
- `README.md`, `WIP_NOTICE.md`, `AGENTS.md`: this notice/overview.
- `SUPPLY_TEST_DATA.md`: real air supply spec, measured dump test, calibrated model and the current operating point (85 psia at the motor, 7.5 mm² throat, about 10.5 g/s). Scripts in `scripts/supply/`. **This supersedes the 175 psig inlet listed above.**
- `DESIGN_DECISIONS.md`: design decisions for the five-region Curtis machine, who made them, and open questions.
- `geometry/`: blade CSVs, design.json, cascade images per design; `geometry/README.md` has the table.
- `scripts/`: generators, drivers, post-processing, `case_skeletons/`.
- `results/`: results JSON/markdown and images per phase; `LARGE_FILES.md` lists what stayed on the original host.
- `viewer/`: web viewer (`python3 -m http.server`).

## Related online material (private, owned by the project owner)
- Design/results document: https://claude.ai/artifact/FqVpi43PweTXmcd4KnPHyH
- 3D geometry preview of the first design: https://claude.ai/artifact/P4qvjGdMF39rrwhkZ1MjFG
- 3D CFD viewer: https://claude.ai/artifact/LrhvKnmyFuq2M9zki4LxbJ

## Caveats
- Cascades are 2D at mean radius; the 3D run is one coarse mesh (235k cells), frozen rotor (MRF), 600 iterations, residual criteria mostly met only by flow/torque drift criteria.
- Phase 1 runs were short transients (0.4-0.7 ms), not fully settled.
- Stress estimate uses assumed material values (PETG, CF/epoxy), closed-form, no FEA, no printed-part test data.
- Nothing is validated against experiments.
- Curtis five-region material is incomplete or absent in this folder.
