# Air turbine Rev A: first draft and design assessment

Dec 5, 2026, for the 2 PM regroup. Source: Granola "Working draft for tonight's test", Ben's stack sketch, organizer air-supply post (12:25 PM) and blowdown video IMG_3170, and Jascha's CFD handoff (`handoff/turbine-cfd/`). **Updated 12:58 PM: the organizers confirmed a constant 110 psig regulated (the Discord post said 120). All numbers below are at 110.** Every number below comes from `tools/turbine_sizing.py` (1D model, no CFD) and `tools/make_turbine_cad.py`. Treat powers as a model ceiling: a first printed turbine usually lands at 40 to 60 percent of it, so plan on 250 to 400 W real.

## The one finding that changes the design

**The hose, not the turbine, sets our power.** 25 ft of 1/4" ID hose plus couplers drops roughly half the pressure before air reaches us. At 110 psig regulated, the hose alone (open end) passes about 15.4 g/s (27 SCFM). The organizer video was shot at 120 psig and agrees with the model at that setting: the tank gauge falls from about 197 to 125 psig in about 18 s with only the hose open, which is 13 to 19 g/s depending on how much the tank cools, against the model's 16.6 g/s.

So the job is matching nozzle area to the hose. The model's sweet spot is **4 nozzles of 2.1 mm (14 mm² total throat)**, which holds the plenum near 55 psig at 13.4 g/s. Isentropic power available at that point is about 1.4 kW. The 110 psi change does not change the nozzle count or size (2.1 to 2.2 mm is within drill-out tolerance).

Consequence for Ben's sketch: a full ring of inlet vanes at this size has roughly 170 mm² of throat, 12x too much. The plenum then can't build pressure and the model loses 25 to 30 percent of power. **Inlet vanes become 4 discrete nozzles (partial admission)**, or a vane ring with all but 4 passages blocked. That also removes the need for a nose cone: the nozzle plate carries the front bearing in a blind pocket, so there is no shaft seal on the pressure side at all.

At 110 psig the tank stays above the regulator setpoint for the whole 30 s (it ends near 120 psig). So E_30 is about 29.5 x steady power, and anything that raises steady power raises both scores. Nothing in our design trades one score against the other.

## Three variants, same parts kit

All three use the same printed parts. A is B minus the stator, ring 2 and rotor 2. B and C are the same hardware run at different speeds, set by the gear ratio and load.

| Variant | Stack | Throats | Flow | Plenum | U/c1 | Peak W (model) | E_30 kJ | CF rim speed | Ratio to 2000 rpm gen |
|---|---|---|---|---|---|---|---|---|---|
| A: single row, 70k rpm | nozzles, rotor 1, outlet vanes | 4 x 2.2 mm | 13.8 g/s | 51 psig | 0.29 | 673 | 20.0 | 158 m/s | 35:1 |
| B: 2-row Curtis, 70k rpm | Ben's sketch | 4 x 1.9 mm | 12.5 g/s | 65 psig | 0.27 | 586 | 17.1 | 158 m/s | 35:1 |
| C: 2-row Curtis, 45k rpm | Ben's sketch | 4 x 2.1 mm | 13.4 g/s | 55 psig | 0.18 | 613 | 18.1 | 101 m/s | 22.5:1 |

(At 120 psig the same three were 749 / 664 / 685 W. Power scales roughly with supply pressure; the ranking does not change.)

How to read it. Power on an impulse wheel climbs with blade speed until U/c1 reaches about 0.45 for one row, or about 0.23 for two rows. Our blade speed is capped by burst, so we sit at the low end:

- At 70k rpm, the second row adds nothing (B < A). The air already leaves rotor 1 slowly.
- At 45k rpm the 2-row Curtis gets 91 percent of A's power at **64 percent of the rim speed, which is 41 percent of the hoop stress and imbalance force.** Its power curve is also flat from 45k to 60k (about 613 to 628 W), so a wrong gear ratio costs little.

**Recommendation: build Ben's 2-stage stack and run it at 45k to 55k rpm (variant C).** Test A first tonight because it needs fewer parts. If a wrapped rotor survives a spin test well past 70k, A is the peak-power play. If not, C is the one that finishes the 30 s run.

## What it looks like

![Exploded and assembled views](../cad/turbine/exploded-2stage.png)

The enclosure is six 76 mm discs stacked along the shaft and clamped by 4 M4 bolts. Inside, the two rotors and the spacer ride on the 6 mm shaft between two 626 bearings. The rotor hubs bear on the bearings' inner races, so nothing else locates them axially and there are no e-clips. Regenerate with `python3 tools/render_turbine_exploded.py`. The half-section in `cad/turbine/section-2stage.png` shows the same stack in 2D with dimensions.

## Decisions

- **Dec 5, 1:39 PM: 6 mm shaft locked (Ben).** 626 bearings (6 x 19 x 6) everywhere: turbine front and rear, spin fixture, and both gear shafts. All gear bores are 6 mm. 8 mm parts (test-rotor-8mm, spin-fixture-8mm) stay in the repo for reference only.
- Variant C (2-row Curtis, 45k rpm, 22.5:1) is the recommendation. Test A first on the same parts.
- Inlet is 4 discrete 2.1 mm nozzles (partial admission), not a full vane ring.

### Why 6 mm over 8 mm

![6 mm vs 8 mm shaft](shaft-6-vs-8.png)

At 45-70k rpm the 626 runs at a lower bearing speed factor (n x dm) and less drag than the 608, and the 12T pinion keeps a 1.75 mm wall around a 6 mm bore versus 0.75 mm around 8 mm. Torque is only about 0.14 N m at the rotor, so stiffness is not the limit: critical speed is about 280k rpm on 6 mm.

## Every part, and how it fits together

![BOM explosion](bom-explosion.svg)

![Parts sheet](parts-sheet.png)

| Part | Qty | Material | Key dims |
|---|---|---|---|
| Inlet cap | 1 | PLA | 76 OD x 31, 1/4" NPT boss (drill 11.1, tap) |
| Nozzle plate | 1 | PLA | 76 OD x 12, 4 x 2.1 mm nozzles at 20 deg, O-ring groove, front bearing pocket |
| Rotor 1 | 1 (+2 spare) | PLA 100% + CF wrap | 40 OD (43 wrapped) x 7, 24 blades at 24 deg |
| Rotor ring 1, 2 | 2 | PLA | 76 OD x 45 ID x 7 |
| Redirect stator | 1 | PLA | 76 OD x 7, 20 vanes 33 deg in / 25 deg out |
| Rotor 2 | 1 (+2 spare) | PLA 100% + CF wrap | 40 OD x 7, 24 blades at 54 deg |
| Rotor spacer | 1 | PLA or brass tube | 9.5 OD x 6.2 ID x 7 |
| Outlet plate | 1 | PLA | 76 OD x 8, 12 outlet vanes, rear bearing pocket |
| Shaft | 3 | steel rod | 6 x 65 turbine, 6 x 36 middle, 6 x 73 output |
| 626 bearing | 2 (+4 gear) | off the shelf | 6 x 19 x 6 |
| Pinion 12T | 2 | PETG or PLA | m1 herringbone, 14 OD x 8 |
| Wheel 60T / 54T | 1 / 1 | PLA | 62 / 56 OD x 8 |
| Bench mount | 1 | PLA, 15% infill | 234 x 180 x 115, flange, gear plates, generator bracket, clamp slots (`plate-5-mount`) |
| Burst ring | 1 | steel | 4 in Sch 40 pipe, 50 long |
| Shield | 1 | polycarbonate | 3 mm, 140 x 120 |
| Shaft coupler | 1 | off the shelf | 5 to 6 mm (assumes a 5 mm generator shaft) |
| C-clamps | 4 | off the shelf | bench hold-down |
| Air fittings | 1 set | off the shelf | 1/4 NPT male nipple, plug matching their coupler, PTFE tape |
| M4 threaded rod | 4 | steel | ~95 long, + nuts, washers, 4 wave washers |
| O-ring | 1 | nitrile | 2.0 mm cord, ~52 ID, cap to nozzle plate |

![Assembly steps](assembly-steps.png)

### Engineering drawings

One sheet per printed part, plan cut plus section A-A, in `docs/drawings/` (SVG and PNG; SVGs are shrunk with `tools/lean_svg.py` so they upload to Notion). Notion page: Hackallax team hub, Turbine Rev A proposal: inlet-cap, nozzle-plate, rotor-1, rotor-ring-1, stator-redirect, rotor-2, rotor-spacer, exhaust-outlet-vanes-2stage, gear-pinion-12t, gear-wheel-60t, gear-wheel-54t, spin-fixture-6mm.

## Build plan: hand-in, print order, simulation checklist

![Build plan](build-plan.png)

**What we hand in Sunday 2 PM:**
- the 1-min public demo video (film tonight's spin tests)
- the public repo (Ben flips it just before submitting)
- CAD (`cad/turbine/step/`, ready)
- photos of the parts made here (start now, keep the timestamps)
- the project description and engineering approach (this doc, plus test numbers)
- a schematic (generator to load resistor to scope, not drawn yet)
- the motor, ready for the 3 PM live test

**Print order:**
1. `plate-1-fastfail` and `plate-1b-fixtures` on two printers at once.
2. `plate-3-rotors`
3. `plate-2-stack`
4. `plate-4-gears`
5. `plate-5-mount` (long print; replaces the spin / gear stand for the real run)
6. SLS rotors only once the geometry is proven.

Rotors print hub down with supports under the 0.5 mm step (Rev B will remove that step).

**Why we can call it optimized:** each design choice has a model sweep behind it and a bench test that checks it.

| Choice | Model behind it | Bench test that checks it |
|---|---|---|
| Nozzle area | Sweep against the hose | Plenum gauge |
| Stage count | Variants A, B and C | 1-stage run, then 2-stage run |
| Speed | Power-vs-rpm curve | Load sweep with resistors |
| Burst margin | Stress check | Shielded spin test to 1.2x speed |
| Gear ratio | Needs the generator spec | Not yet |

## Design point (variant C)

- Mean blade radius 16 mm, blade height 5 mm (hub 13.5, tip 18.5), axial chord 6 mm, 24 buckets per rotor
- Printed rotor OD 40 mm (1.5 mm PLA shroud), CF overwrap to about 43 mm, housing bore 45 mm
- Nozzles: 4 x 2.1 mm, 20 degrees to the wheel plane, on the 16 mm radius, at 45/135/225/315 degrees
- Jet: spouting velocity 461 m/s, nozzle exit about 414 m/s, blade speed 75 m/s
- Rotor 1 buckets 24/24 deg, redirect stator 33 deg in and 25 deg out, rotor 2 buckets 54/54 deg (same hub, shroud and bore as rotor 1, different blade angle; see risks)
- Torque at the turbine shaft about 0.14 N·m. That is tiny, and it matters for the shaft joint (below).
- Stack OD 76 mm, 4 x M4 through-bolts on a 66 mm bolt circle. Total 2-stage stack length about 65 mm plus the NPT boss.

Layer order (CAD names): `inlet-cap` (1/4" NPT boss, 11.1 mm tap drill, plenum, M5 pressure tap), `nozzle-plate` (4 nozzles, blind front bearing pocket, face O-ring groove), `rotor-ring-1` + `rotor-1`, `stator-redirect` (sleeve seal around the rotor spacer), `rotor-ring-2` + `rotor-2`, `exhaust-outlet-vanes-2stage` (12 straighteners and the rear bearing). The shaft runs out the back to the gearbox.

## Assessment against the Granola notes

**Velocity triangles and staging.** Pure impulse is the right call. All the pressure drop happens in the nozzles, so the stages downstream sit near ambient and the sleeve seals between stages have almost no pressure to hold. Rotor 1 strips most of the swirl: the jet arrives at 414 m/s and leaves at about 215 m/s with -182 m/s of swirl. The stator turns that back into rotor 2, which takes out most of the rest (exit swirl about 19 m/s, nearly axial). That is why the outlet vanes are simple straight straighteners: there is little swirl left for them to recover.

**Identical rotors.** The notes want identical, interchangeable rotors. Mechanically they are (same bore, hub, shroud, CF wrap). Aerodynamically, rotor 2 wants 54 deg buckets against rotor 1's 24 deg. Running two 24 deg rotors puts rotor 2 far off incidence, and it will extract little. Print 3 of each and keep them labelled.

**Burst.** The hoop stress in the PLA shroud is about ρU². At 70k rpm that is about 27 MPa before the blades hang on it, which is right at FDM PLA strength. At 45k it is about 11 MPa. So the CF wrap is structural at 70k and only insurance at 45k. Print rotors flat so the layers run in the hoop direction.

**Runaway is the real burst risk.** With the load disconnected, an impulse wheel free-runs at roughly 2 to 3x its loaded speed. A stripped gear, a slipped coupler or an open generator circuit means the rotor sees 150k+ rpm within a second and bursts. Never open the valve without the load connected. Run every test inside containment and out of the rotor plane.

**Balance.** 0.1 g of uneven epoxy at the wrap radius makes 115 N of rotating force at 70k rpm and 48 N at 45k, against a rotor that weighs about 7 g. The notes' plan (print 3, pick the best) is right. Add a static balance check: put the rotor on its shaft across two knife edges or a pair of degreased bearings, let it settle, sand or add CA at the light spot.

**Seals and cold shrink.** Only one joint holds plenum pressure, the inlet cap to nozzle plate, and the CAD puts the O-ring groove there (2.0 mm cord, about 52 mm ID, 25 percent squeeze). The jet leaves the nozzles at about -90 °C static. Parts in the gas path will chill to about -30 °C over 30 s. PLA shrinks about 0.3 percent over that, against 0.06 percent for the steel bolts:
- The 1 mm radial gap between the CF wrap and the housing bore survives it.
- The rotor hubs tighten onto the steel shaft. That helps.
- The stack loses about 0.2 mm of length against the bolts, so preload drops. Put a spring or wave washer under each nut. The O-ring's 0.5 mm squeeze still covers a 0.2 mm loss.

**Shaft: use 6 mm.** The reasons, in order:
1. Bearing speed. A 626 (6x19x6) at 45 to 70k rpm is past its catalogue rating but survivable for 30 s degreased with a drop of light oil. A 608 is about 20 percent worse on n·dm and drags more.
2. The pinion. A module-1 12-tooth pinion has a 9.5 mm root. On a 6 mm bore that leaves a 1.75 mm wall. On 8 mm it leaves 0.75 mm, which you can't print.
3. Hub stress. A smaller bore gives a lower stress concentration at the hub.
4. Stiffness is not a problem either way. A 6 mm shaft over the 33 mm bearing span has its first bending critical speed near 280k rpm.

Use 8 mm only if 626 bearings aren't in the kit; the CAD rebuilds for 608 with `SHAFT_D = 8.0`.

**Shaft to rotor.** Torque is only about 0.14 N·m, so the joint just needs to stay put. Bore prints 0.2 mm oversize nominal: ream it to a light press and wick in thin CA. The 2 mm cross-pin hole is already in each hub as the drill-through fallback. The staff signalled no welding, and we don't need it.

**Gear reduction.** The ratio is turbine rpm divided by the generator's best rpm. I assumed 2000 rpm for the generator. **We need the real generator, or the test station's input spec, before locking this.** At that assumption:
- C wants 22.5:1, built as two parallel herringbone stages: 12T to 60T (5:1), then 12T to 54T (4.5:1), module 1, 8 mm face.
- A or B want 35:1, which is 12T to 72T twice (6 x 6 = 36:1).

At 45k the first pinion's pitch line runs at 28 m/s, and at 70k it runs at 44 m/s. That is the hottest, fastest PLA in the machine: grease it and print it in PETG if you can.

I read "PLA ratio" as the printed gear ratio. If it meant a planetary, I'd avoid one at this input speed: more meshes, and planet bearings running at 45k+.

## How this lines up with Jascha's CFD handoff

Jascha's `handoff/turbine-cfd/` (merged in PR 2) is a serious piece of work: OpenFOAM cascades, a mean-line for the same five-region impulse layout as Ben's sketch, and a closed-form rotor stress estimate. It is marked work in progress, and his notes say not to extend it without the owner's go-ahead, so I only read it.

**Where we agree**
- Architecture. His phase 4 is exactly Ben's sketch: inlet nozzle ring, rotor 1, redirect stator, rotor 2, outlet annulus, strictly impulse.
- Identical rotors don't work aerodynamically. His mean-line puts rotor 2 at about 63 deg of incidence; it extracts 15.7 kJ/kg on paper against 94.5 for rotor 1, and probably less once the flow separates. Mine says the same: rotor 2 needs its own blade angle.
- At U/c1 around 0.27 a second row adds little. His "matched rotor 2" case extracts essentially zero at 60k and 144 m/s blade speed. That is my variant B result, and it's why C runs slower.
- Burst margin is thin above 60k. His PETG estimate (2" rotor, 3 mm bore, 1 mm CF ring) gives a safety factor of 1.5 at 60k, 1.1 at 70k and 0.84 at 80k against the across-layer allowable, with the bore the critical spot. Our rotor is smaller (40 mm printed, 43 mm wrapped) but has a 6 mm bore, so the trend carries over. That supports running C at 45 to 55k rather than chasing 70k+.
- Cold running hurts. He finds a 43 to 90 K chill can pull the safety factor down to 0.7 to 1.0 with a bonded ring. In our layout the PLA shroud shrinks away from a zero-CTE carbon wrap, so the wrap can go slack exactly when the jet chills the rotor. Wind the CF under tension and let the CA wick into the shroud so it stays bonded.

**Where we conflict, and why it matters**
- **Supply.** His inputs are 175 psig at the turbine inlet and a full annulus on a 50.8 mm rotor, which gives 0.25 kg/s (27 kW on paper). The real supply delivers about 0.014 kg/s at about 55 psig after the hose, roughly 18x less flow. Built as drawn, that nozzle ring is about 18x too open: the plenum would sit near hose-exit pressure and the jets would be weak. His geometry needs rescaling to partial admission (4 nozzles) before any of his CFD applies to our test.
- **Nozzle manufacturability.** His converging-diverging nozzle vanes have 0.67 mm throats. FDM can't hold that. Our 2.1 mm drilled-and-reamed bores can be checked with a pin gauge.
- **Size.** 2" casing versus our 45 mm chamber bore. Either works. At the same rpm the smaller rotor runs lower rim stress, and it keeps print times short.

**What his work is good for next.** Once the plenum pressure is measured (fast-fail test 1), his 2D nozzle and rotor cascade cases are the right tool to check one passage at our real conditions: about 55 psig, 2.1 mm round jets, 75 m/s blade speed. That's a 1 to 2 hour job if Jascha wants it. It isn't needed before printing.

## What to print first (fast-fail, in this order)

1. **Flow test, about 1 h print** (`plate-1-fastfail`: `inlet-cap` + `nozzle-plate`, plus 3 test rotors). Bolt the cap to the nozzle plate with the O-ring, tap the 1/4" NPT and the M5 port, put a gauge on the M5 port and open the valve at 110 psig. The model says about 55 psig in the plenum at 110 psig regulated. This single number calibrates the whole hose model. If it reads much lower, the fittings lose more than assumed: shrink the throats with a smaller drill.
2. **CF wrap spin test** (`plate-1b-fixtures` + test rotors). Wrap 3 rotors, static-balance them, spin them in the 6 mm fixture with bench air inside the blast chamber. Measure rpm with a phone tachometer app or by audio pitch. Keep the best one.
3. **Bearing drag.** Degrease a 626 and a 608 and compare spin-down times on the fixture. That confirms the 6 mm call.
4. **Spline socket fit** (`cad/turbine/dyno-drive/socket-fit-test.stl`, about 1 h, floor down, no supports). Slide it onto the organizer hub: no rock, no force. Adjust the 0.25 mm clearance if it binds.
5. **Gear mesh** (`cad/turbine/dyno-drive/gear-pinion-12t.stl` + `gear-wheel-240t-socket.stl`). Run the pinion and wheel on a drill for 30 s and feel for heat and backlash. Do **not** print `plate-4-gears`: those old 2-stage gears share one helix hand and will not mesh.
6. **Single-stage stack** (`plate-2-stack` minus stator and ring 2), loaded, at reduced pressure in the blast chamber. Then add the stator and rotor 2.

## Ranked risks and what to change

1. **Rotor burst from runaway or imbalance.** Run at 45 to 55k (variant C), balance every rotor, and never run unloaded. Containment and the out-of-plane stance are non-negotiable.
2. **Inlet geometry mismatched to the hose.** Use 4 discrete nozzles, not a full vane ring (this also applies to Jascha's 175 psig CFD geometry). Calibrate with test 1 before printing the rest.
3. **First gear stage at 28 to 44 m/s pitch line.** Use PETG or a greased PLA herringbone. If the generator can take a high-rpm input, take one gear stage out.
4. **Generator unknown.** The gear ratio can't be final until we know its speed and Kv. Get this from the organizers today.
5. **Identical rotors.** Rotor 2 needs its own blade angle.
6. **Stack preload loss in the cold.** Wave washers on the through-bolts.
7. **Bearings over their rated speed.** Small 626s, degreased, a drop of light oil, 30 s runs only.

## Bench mount, air hookup and animation

![Final assembly](system-final.png)
![Exploded](system-exploded.png)
![Assembly sequence](assembly-sequence.png)
![Air hookup and mount layout](system-layout.svg)

- Shaft centre line 70 mm above the bench. Stack clocked 45 deg so the M4 rods sit on the diagonals.
- Exhaust leaves radially through the 12 mm standoff gap between the outlet plate and the flange.
- Middle shaft +36 mm and output shaft +69 mm sideways; output bearings live in the rear gear plate and bearing plate (a flange pocket would clash with the 60T).
- Generator bracket is generic (22 mm pilot, slotted M3 on 25 mm square) until the generator is known.
- Air: compressor, regulator 110 psig, 25 ft 1/4 in hose (theirs), their coupler (type TBD), our plug + 1/4 NPT male nipple with PTFE into the cap. Zip-tie the hose to the mount anchor.
- Animation: `turbine-assembly.mp4` / `.gif` (44 s, real CAD, parts fly in with captions, then a cut-away with airflow). `turbine-assembly-anim.svg` is the lean looping version for Notion.
- Rebuild: `tools/make_turbine_mount.py`, `tools/render_system.py`, `tools/render_system_layout.py`, `tools/animate_assembly.py`, `tools/render_anim_svg.py`.
- Known caveat: about 30 mm of turbine shaft overhang from the rear bearing to the pinion.

## Dyno drive: one herringbone stage into the 1 HP generator

The organizer dyno is a Baldor CDP3450 (1 HP, 90 V PMDC, 2,500 rpm) loaded by power resistors. We chose it over the 2 HP CDP3590, which has twice the Ke and brakes about 4 times harder into the same resistor.

- Ratio: **20:1**, a 12T PETG pinion into a 240T wheel at module 1 (242 mm across, 126 mm centre distance, 10 mm face, 25 deg helix). At a 10 ohm load the model settles at turbine 47.6k rpm, generator 2,380 rpm, 76 V, 7.6 A, about 577 W into the resistor. 22:1 is 1.5 % better on paper but puts the rotor at 52.8k, near the 55k cap. See `tools/gen_ratio_sweep.py` and `docs/gen-ratio-sweep.png`.
- The best ratio moves with the load: about 28:1 at 5 ohm, 16:1 at 20 ohm. **Confirm the resistance with the organizers.**
- Coupling (organizer doc "Hackallax Challenge Specs" + Spline Geometry.step): their shaft carries a male 6-tooth straight-sided spline hub (32.0 major, 28.0 minor, 7.0 teeth, 33 mm proud of the mount face). Our female socket is 32.5 / 28.5 / 7.5, 32 deep, 44 OD, printed as one part with the wheel. Their hub STEP fits our socket with zero interference (0.19 mm min gap). The spline carries and centres the wheel, so it needs no shaft or bearings, and it floats axially so the herringbone can centre itself.
- Mount: an 8 mm plate bolts flat on their 150 mm face with 4 x M5 x 14 into inserts on a 130 mm circle. It carries a 626 pocket for the pinion shaft at 126 mm. **The spec gives this face only for the small motors; confirm the 1 HP uses the same one.**
- Load (organizer Discord, Dec 5 1:22 PM): one resistor only, **1 ohm or 10 ohm**, no series/parallel; one motor per team. **Choice: 1 HP + 10 ohm + 20:1.** Model, best ratio with the rotor capped at 55k: 1 HP/10 ohm 586 W at 22.6:1 (577 W at 20:1, 7.6 A); 2 HP/10 ohm 582 W but needs 48:1 (two stages); 1 HP/1 ohm 453 W at 60:1 with 21 A (2.2x rated, 193 W burnt in the armature); 2 HP/1 ohm 431 W at 120:1. Score is V^2/R, 30 s average plus best 1 s. Air is a tank blowdown (compressor off). Inlet stays female 1/4 NPT; buy a QD plug with 1/4 NPT male thread.
- The wheel is built as a mesh sweep (STL only) because OCC cannot twist-extrude a valid 240T solid. Its helix hand is opposite to the pinion's.
- Note: the old 2-stage gears in `make_turbine_cad.py` were all built with the same helix hand, which would not mesh. They are reference only.

Outputs: `cad/turbine/dyno-drive/` (pinion, wheel with socket, flange plate, spec.json) and `docs/drawings/dyno-interface.svg`.

## Files

- `cad/turbine/step/`: STEP per part, plus `assembly-2stage.step` and `assembly-1stage.step` (open in Onshape or FreeCAD to look around)
- `cad/turbine/print/`: STL per part and four 3MF plates, already oriented flat on the bed
- `cad/turbine/design.json`: all three variants, velocity triangles, power-vs-rpm curves, 30 s blowdown logs
- `cad/turbine/manifest.json`: per-part validity, volume, watertightness and a clash check of the 2-stage stack

## Tools and file flow

- **CAD:** build123d, Python code-CAD. The geometry is parametric and lives in git, so anyone, or Claude, can change a number and rebuild in about 90 s. Use Onshape (free) to view, measure and mark up: import the STEP files. Don't remodel in Onshape, or the two copies drift.
- **Bambu Lab H2S:** open the `.3mf` plate (or individual `.stl`) in **Bambu Studio**, slice, and send to the printer over LAN or Bambu Handy. Suggested settings: PLA, 0.2 mm layers, 4 walls. Rotors at 100 percent infill, everything else 40 percent. No supports except under the NPT boss.
- **Formlabs SLS (one revision only):** **PreForm** takes the same STL or 3MF. Save it for the final rotors once the geometry is proven.
- **Laser cutter:** a 3 mm polycarbonate guard for the spin fixture (slots are in the base, 120 x 80 mm) as DXF or SVG.

Rebuild everything:

```
pip install build123d trimesh
python3 tools/turbine_sizing.py      # about 60 s, writes cad/turbine/design.json
python3 tools/make_turbine_cad.py    # about 90 s, writes step/, print/, manifest.json
```
