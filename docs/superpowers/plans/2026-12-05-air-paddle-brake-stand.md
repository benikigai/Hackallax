# Air-Paddle Brake Stand Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Printable CAD for a stand-in dyno with an air-paddle brake, and a script that turns a phone recording into rpm against time.

**Architecture:** One cadquery script generates every printed part in a shared output-axis frame, checks fits against the team's existing STEP files, and exports STEP and STL. A separate, dependency-light Python script tracks the paddle blade-pass and gear-mesh tones in an audio file.

**Tech Stack:** Python 3, cadquery (OCP), numpy, scipy, matplotlib, pytest, ffmpeg for non-WAV audio.

**Spec:** `docs/superpowers/specs/2026-12-05-air-paddle-brake-design.md`

## Global Constraints

- Do not modify any existing file under `cad/`, `handoff/` or `presentation/`.
- Do not commit; leave the work in the tree for the team to review.
- All dimensions in mm. Material PETG. Printer bed 350 × 320 mm.
- Print clearance convention already used by the team: +0.08 radial on bearing pockets, shaft bores Ø6.16.
- Python environment with OCP: `/tmp/claude-1000/s/950676929196/scratchpad/v` (add cadquery, scipy, matplotlib, pytest there if missing).

## Review Focus

1. Spline adapter does not fit the printed gear bore (tip Ø32.16, root Ø28.16): expect a sliding fit with 0.08 radial clearance, checked against `cad/curtis_output_gear_240T.step`.
2. Housing bolt pattern or centre cavity fouls the real plate: expect zero interference against the plate solid in `cad/curtis_blockout.step`.
3. Paddle hits the housing, plate or turbine when it rotates: expect the swept volume to clear everything.
4. A part does not fit the bed: expect every part's printed footprint within 350 × 320.
5. Tach locks onto a harmonic or onto noise: expect synthetic tests with harmonics, noise and a coast-down to recover rpm within 1%.

---

## Frame (shared by all CAD)

Origin on the output-gear axis at the dyno-side face of the motor plate. +z points away from the turbine. In `curtis_blockout.step` coordinates that origin is (128, 0, 157.18) for the 240T layout, with the same axis directions.

| Feature | z range | Notes |
|---|---|---|
| Plate | -3.175 to 0 | Ø36 centre hole; 4 × Ø5.5 at (±65, 0), (0, ±65) |
| Output gear (boss + face) | -32 to -9 | On the spline |
| Spline adapter, splined length | -33.2 to 6.8 | Profile copied from `cad/Spline Geometry.step` (6 lobes, tip Ø32, root Ø28) |
| Adapter clamp collar | 6.8 to 22 | Ø30, one radial slit, 2 × M3 pinch screws |
| Adapter nose | 22 to 28 | Ø9, bears on bearing A inner race |
| Bearing A | 28 to 34 | 606: 17 × 6 × 6. Pocket Ø17.16, pressed from the -z side through the cavity |
| Bearing B | 88 to 94 | Pocket Ø17.16, pressed from the +z end |
| Paddle hub nose | 94 to 96 | Ø9, bears on bearing B inner race |
| Spider arms | 96 to 106 | Mid-plane z = 101 |
| Hub clamp | 106 to 126 | Ø30, one slit, 2 × M3 pinch screws |
| Shaft | -33 to 126 | Ø6, 159 long. Flats 1.0 deep over z -33 to 22 and 94 to 126 |

## Parts

| Part | Geometry |
|---|---|
| `housing` | Flange Ø150 × 6 with four bosses Ø16 × 12 tall at the plate hole positions, each with an M5 heat-set insert hole opening on the plate face (z = 0). Insert hole diameter: use the M5 insert hole parameter from the team's `.sc` files if one exists, else Ø6.4 × 9 deep. Tower Ø50 from z = 0 to 94. Cavity Ø40 from z = 0 to 26, chamfered up to the bearing A pocket. Through bore Ø10 between the bearing shoulders. Four gussets from tower to flange |
| `spline_adapter` | As in the frame table. D-bore Ø6.16 with a flat at 5.08 from the far side, through the full length |
| `spider` | Hub as in the frame table, same D-bore. Four arms at 90°, 20 wide (tangential) × 10 thick, out to r = 166. Each arm has a through slot 4.2 wide from r = 60 to r = 160 that the plate passes through. Two Ø3.4 cross holes per arm at r = 85 and r = 135, tangential, through both rails. Fillet the arm roots R8. Print flat, rotated 45° on the bed |
| `plate_80`, `plate_40` | 100 (radial) × 80 or 40 (axial) × 4 thick, centred on the arm mid-plane so it extends equally to both sides in z. Two Ø3.4 holes matching the arm cross holes. Corners R3 |
| `bare_arm_plug` | 100 × 10 × 4 filler with the same two holes, so the bare-arm run still ties the rails together |

### Task 1: CAD generator

**Files:**
- Create: `cad/brake_stand/build.py`
- Create: `cad/brake_stand/test_build.py`
- Output (generated): `cad/brake_stand/out/{housing,spline_adapter,spider,plate_80,plate_40,bare_arm_plug}.{step,stl}`, `cad/brake_stand/out/assembly.step`, `cad/brake_stand/out/assembly_{side,top}.png`

**Interfaces:**
- Produces: `build_parts() -> dict[str, cq.Workplane]` with the six part names above, each positioned in the shared frame; `build_assembly(plates: str = "plate_80") -> cq.Assembly`; `python build.py` writes everything under `out/`.

- [ ] **Step 1:** Write `test_build.py` with these tests, all operating on `build_parts()`:
  - `test_part_names`: exactly the six names.
  - `test_bed_fit`: each part's footprint in its print orientation fits 350 × 320 (spider measured after a 45° rotation about z).
  - `test_no_mutual_interference`: pairwise intersection volume between housing, spline_adapter and spider is below 0.01 mm³; each of the four placed `plate_80` copies against the housing is below 0.01 mm³.
  - `test_spline_fits_gear`: intersection volume of `spline_adapter` with the 240T gear solid (loaded from `cad/curtis_output_gear_240T.step` and moved into the frame) is below 0.01 mm³, and the adapter grown by 0.2 radially does intersect it.
  - `test_clears_blockout`: housing against every solid of `cad/curtis_blockout.step` that belongs to the team's own build (exclude the organizers' mount, motor, spline and screws) is below 0.01 mm³; a cylinder Ø340 from z = 55 to 147 minus the tower region clears the same solids.
  - `test_bolt_pattern`: four cylinders Ø5 through the plate holes pass into the housing insert holes without touching the plate solid.
  - `test_paddle_power`: a helper `paddle_power_w(width_mm, rpm, r_in=60, r_out=160, blades=4, cd=1.2, rho=1.2)` returns 590 ± 15 for (80, 2400) and scales as rpm cubed.
- [ ] **Step 2:** Run `pytest cad/brake_stand -q`; expect failures on import.
- [ ] **Step 3:** Implement `build.py`. The spline cross-section is taken from the 'Spline Geometry' solid in `cad/Spline Geometry.step` (section at mid-length, extruded), not re-drawn.
- [ ] **Step 4:** Run `pytest cad/brake_stand -q`; expect all pass. Run `python cad/brake_stand/build.py`; expect the output files listed above.
- [ ] **Step 5:** Render `assembly_side.png` and `assembly_top.png` (any method) with the plate and 240T gear shown for context.

### Task 2: Audio tachometer

**Files:**
- Create: `tools/tach/tach.py`
- Create: `tools/tach/test_tach.py`

**Interfaces:**
- Produces: `track_rpm(samples: np.ndarray, fs: int, teeth: int = 240, blades: int = 4, rpm_min: float = 200, rpm_max: float = 6000) -> tuple[np.ndarray, np.ndarray, np.ndarray]` returning (time_s, output_rpm, confidence 0..1); `summarize(time_s, rpm, conf) -> dict` with keys `steady_rpm`, `steady_start_s`, `steady_end_s`, `peak_rpm`, `coast_k` (fit of d(rpm)/dt = -coast_k · rpm² over the coast-down, or None).
- CLI: `python tach.py RECORDING [--teeth 240] [--blades 4] [--ratio 15] [--plates 80|40|0] [--out DIR]` writes `rpm.csv`, `rpm.png` (spectrogram with the track overlaid, and rpm against time with turbine rpm on a second axis), and prints the summary plus estimated power from `paddle_power_w` (duplicated here as a ten-line function, with the ±40% caveat in the output).

Method: short-time spectrum, then for each frame score every candidate output speed by the sum of spectral magnitude at blade-pass harmonics 1 to 3 and at the mesh frequency (when below Nyquist), each normalised by the local noise floor; pick the path through time with a dynamic-programming continuity penalty. Non-WAV input is converted with ffmpeg.

- [ ] **Step 1:** Write `test_tach.py` with synthetic signals at fs = 44100:
  - `test_steady`: 2,400 rpm, blade-pass plus mesh tones in white noise at 0 dB SNR; `steady_rpm` within 1%.
  - `test_run_profile`: 3 s spin-up to 2,600 rpm, 10 s steady, 6 s coast-down following d(rpm)/dt = -k·rpm²; median error over frames with confidence above 0.5 below 1%, `coast_k` within 10%.
  - `test_blade_pass_only`: no mesh tone (as if masked); still within 1%.
  - `test_strong_second_harmonic`: blade-pass second harmonic 6 dB above the fundamental; does not report double speed.
  - `test_other_gear`: teeth = 200, 2,880 rpm; within 1%.
  - `test_silence`: noise only; confidence below 0.3 throughout and `steady_rpm` is None.
- [ ] **Step 2:** Run `pytest tools/tach -q`; expect failures on import.
- [ ] **Step 3:** Implement `tach.py`.
- [ ] **Step 4:** Run `pytest tools/tach -q`; expect all pass. Run the CLI on a generated WAV; expect `rpm.csv` and `rpm.png`.

### Task 3: Build and run sheet

**Files:**
- Create: `cad/brake_stand/README.md`

- [ ] **Step 1:** Write the print list (part, quantity, orientation, infill), hardware list, assembly order, the test order and safety rules from the spec, and the tach command line.
