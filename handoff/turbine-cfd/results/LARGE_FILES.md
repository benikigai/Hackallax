# Large artefacts NOT copied (original host, sizes approximate)

Host: the machine where `/home/labyoga0/src/reaction-turbine-mvp/` lives (not in this repo). Meshes, time directories and processor dirs were deliberately excluded.

| Path | Size | Contents |
|---|---|---|
| /home/labyoga0/src/reaction-turbine-mvp/candidates/n4r50/coupled3d/viewer/vtk/full_coarse_vtk.tar.gz | 52 MB | VTK export of the 3D full 8-row run (235k cells) |
| /home/labyoga0/src/reaction-turbine-mvp/candidates/n4r50/coupled3d/viewer/vtk/gate1_vtk.tar.gz | 16 MB | VTK export of the 3D stage-1-only run (gate 1) |
| /home/labyoga0/src/reaction-turbine-mvp/candidates/n4r50/coupled3d/viewer/work/full_sl.npz | 4.9 MB | streamline data for the viewer |
| /home/labyoga0/src/reaction-turbine-mvp/candidates/n4r50/coupled3d/cases/full_coarse | 417 MB | 3D case that produced the reported 3D results (meshes, processor*, time 600) |
| /home/labyoga0/src/reaction-turbine-mvp/candidates/n4r50/coupled3d/cases/gate1 | 363 MB | 3D stage-1 case |
| /home/labyoga0/src/reaction-turbine-mvp/candidates/n4r50/coupled3d/cases/full | 507 MB | discarded 649k-cell first build |
| /home/labyoga0/src/reaction-turbine-mvp/candidates/n4r50/coupled3d/cases/full_old | 295 MB | older build |
| /home/labyoga0/src/reaction-turbine-mvp/candidates/n4r50/cases | 998 MB | 2D steady/shockFluid cases for stage 1 incl. matching sweeps |
| /home/labyoga0/src/reaction-turbine-mvp/candidates/n4r50/stages | 820 MB | 2D cases for stages 2-4 |
| /home/labyoga0/src/reaction-turbine-mvp/cases | 403 MB | phase 1 cases: nozzle 65 MB, outlet_stator 82 MB, rotor 107 MB, rotor_handoff 151 MB |

Each case dir also holds logs (`log.*`), `postProcessing/` (forces, mass flow, pressure histories) and gmsh `.msh` meshes.
