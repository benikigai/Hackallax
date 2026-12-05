# Air turbine Rev A: first draft and design assessment

Dec 5, 2026, for the 2 PM regroup. Source: Granola "Working draft for tonight's test", Ben's stack sketch, organizer air-supply post (12:25 PM) and blowdown video IMG_3170. Every number below comes from `tools/turbine_sizing.py` (1D model, no CFD) and `tools/make_turbine_cad.py`. Treat powers as a model ceiling: a first printed turbine usually lands at 40 to 60 percent of it, so plan on 300 to 450 W real.

## The one finding that changes the design

**The hose, not the turbine, sets our power.** 25 ft of 1/4" ID hose plus couplers drops roughly half the pressure before air reaches us. At 120 psig regulated, the hose alone (open end) passes about 16.6 g/s (29 SCFM). The organizer video agrees: the tank gauge falls from about 197 to 125 psig in about 18 s with only the hose open, which is 13 to 19 g/s depending on how much the tank cools.

So the job is matching nozzle area to the hose. The model's sweet spot is **4 nozzles of 2.1 mm (14 mm² total throat)**, which holds the plenum near 61 psig at 14.5 g/s. Isentropic power available at that point is about 1.6 kW.

Consequence for Ben's sketch: a full ring of inlet vanes at this size has roughly 170 mm² of throat, 12x too much. The plenum then can't build pressure and the model loses 25 to 30 percent of power. **Inlet vanes become 4 discrete nozzles (partial admission)**, or a vane ring with all but 4 passages blocked. That also removes the need for a nose cone: the nozzle plate carries the front bearing in a blind pocket, so there is no shaft seal on the pressure side at all.

The tank holds the 120 psig regulator setpoint for about 25 s at this flow, then sags. So E_30 is roughly 29 x peak power, and anything that raises steady power raises both scores. Nothing in our design trades one score against the other.

## Three variants, same parts kit

All three use the same printed parts. A is B minus the stator, ring 2 and rotor 2. B and C are the same hardware run at different speeds, set by the gear ratio and load.

| Variant | Stack | Throats | Flow | Plenum | U/c1 | Peak W (model) | E_30 kJ | CF rim speed | Ratio to 2000 rpm gen |
|---|---|---|---|---|---|---|---|---|---|
| A: single row, 70k rpm | nozzles, rotor 1, outlet vanes | 4 x 2.1 mm | 14.5 g/s | 61 psig | 0.28 | 749 | 22.1 | 158 m/s | 35:1 |
| B: 2-row Curtis, 70k rpm | Ben's sketch | 4 x 1.9 mm | 13.5 g/s | 72 psig | 0.27 | 664 | 19.3 | 158 m/s | 35:1 |
| C: 2-row Curtis, 45k rpm | Ben's sketch | 4 x 2.1 mm | 14.5 g/s | 61 psig | 0.18 | 685 | 20.1 | 101 m/s | 22.5:1 |

How to read it. Power on an impulse wheel climbs with blade speed until U/c1 reaches about 0.45 for one row, or about 0.23 for two rows. Our blade speed is capped by burst, so we sit at the low end:

- At 70k rpm, the second row adds nothing (B < A). The air already leaves rotor 1 slowly.
- At 45k rpm the 2-row Curtis gets 92 percent of A's power at **64 percent of the rim speed, which is 41 percent of the hoop stress and imbalance force.** Its power curve is also flat from 45k to 60k (about 685 to 705 W), so a wrong gear ratio costs little.

**Recommendation: build Ben's 2-stage stack and run it at 45k to 55k rpm (variant C).** Test A first tonight because it needs fewer parts. If a wrapped rotor survives a spin test well past 70k, A is the peak-power play. If not, C is the one that finishes the 30 s run.

## Design point (variant C)

- Mean blade radius 16 mm, blade height 5 mm (hub 13.5, tip 18.5), axial chord 6 mm, 24 buckets per rotor
- Printed rotor OD 40 mm (1.5 mm PLA shroud), CF overwrap to about 43 mm, housing bore 45 mm
- Nozzles: 4 x 2.1 mm, 20 degrees to the wheel plane, on the 16 mm radius, at 45/135/225/315 degrees
- Jet: spouting velocity 469 m/s, nozzle exit about 422 m/s, blade speed 75 m/s
- Rotor 1 buckets 24/24 deg, redirect stator 32 deg in and 25 deg out, rotor 2 buckets 53/53 deg (same hub, shroud and bore as rotor 1, different blade angle; see risks)
- Torque at the turbine shaft about 0.16 N·m. That is tiny, and it matters for the shaft joint (below).
- Stack OD 76 mm, 4 x M4 through-bolts on a 66 mm bolt circle. Total 2-stage stack length about 65 mm plus the NPT boss.

Layer order (CAD names): `inlet-cap` (1/4" NPT boss, 11.1 mm tap drill, plenum, M5 pressure tap), `nozzle-plate` (4 nozzles, blind front bearing pocket, face O-ring groove), `rotor-ring-1` + `rotor-1`, `stator-redirect` (sleeve seal around the rotor spacer), `rotor-ring-2` + `rotor-2`, `exhaust-outlet-vanes-2stage` (12 straighteners and the rear bearing). The shaft runs out the back to the gearbox.

## Assessment against the Granola notes

**Velocity triangles and staging.** Pure impulse is the right call. All the pressure drop happens in the nozzles, so the stages downstream sit near ambient and the sleeve seals between stages have almost no pressure to hold. Rotor 1 strips most of the swirl: the jet arrives at 422 m/s and leaves at about 215 m/s with -182 m/s of swirl. The stator turns that back into rotor 2, which takes out most of the rest (exit swirl about 19 m/s, nearly axial). That is why the outlet vanes are simple straight straighteners: there is little swirl left for them to recover.

**Identical rotors.** The notes want identical, interchangeable rotors. Mechanically they are (same bore, hub, shroud, CF wrap). Aerodynamically, rotor 2 wants 53 deg buckets against rotor 1's 24 deg. Running two 24 deg rotors puts rotor 2 far off incidence, and it will extract little. Print 3 of each and keep them labelled.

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

**Shaft to rotor.** Torque is only about 0.16 N·m, so the joint just needs to stay put. Bore prints 0.2 mm oversize nominal: ream it to a light press and wick in thin CA. The 2 mm cross-pin hole is already in each hub as the drill-through fallback. The staff signalled no welding, and we don't need it.

**Gear reduction.** The ratio is turbine rpm divided by the generator's best rpm. I assumed 2000 rpm for the generator. **We need the real generator, or the test station's input spec, before locking this.** At that assumption:
- C wants 22.5:1, built as two parallel herringbone stages: 12T to 60T (5:1), then 12T to 54T (4.5:1), module 1, 8 mm face.
- A or B want 35:1, which is 12T to 72T twice (6 x 6 = 36:1).

At 45k the first pinion's pitch line runs at 28 m/s, and at 70k it runs at 44 m/s. That is the hottest, fastest PLA in the machine: grease it and print it in PETG if you can.

I read "PLA ratio" as the printed gear ratio. If it meant a planetary, I'd avoid one at this input speed: more meshes, and planet bearings running at 45k+.

## What to print first (fast-fail, in this order)

1. **Flow test, about 1 h print** (`plate-1-fastfail`: `inlet-cap` + `nozzle-plate`, plus 3 test rotors). Bolt the cap to the nozzle plate with the O-ring, tap the 1/4" NPT and the M5 port, put a gauge on the M5 port and open the valve at 120 psig. The model says about 61 psig in the plenum. This single number calibrates the whole hose model. If it reads much lower, the fittings lose more than assumed: shrink the throats with a smaller drill.
2. **CF wrap spin test** (`plate-1b-fixtures` + test rotors). Wrap 3 rotors, static-balance them, spin them in the 6 mm fixture with bench air inside the blast chamber. Measure rpm with a phone tachometer app or by audio pitch. Keep the best one.
3. **Bearing drag.** Degrease a 626 and a 608 and compare spin-down times on the fixture. That confirms the 6 mm call.
4. **Gear mesh** (`plate-4-gears`). Run the pinion and wheel on a drill for 30 s and feel for heat and backlash.
5. **Single-stage stack** (`plate-2-stack` minus stator and ring 2), loaded, at reduced pressure in the blast chamber. Then add the stator and rotor 2.

## Ranked risks and what to change

1. **Rotor burst from runaway or imbalance.** Run at 45 to 55k (variant C), balance every rotor, and never run unloaded. Containment and the out-of-plane stance are non-negotiable.
2. **Inlet geometry mismatched to the hose.** Use 4 discrete nozzles, not a full vane ring. Calibrate with test 1 before printing the rest.
3. **First gear stage at 28 to 44 m/s pitch line.** Use PETG or a greased PLA herringbone. If the generator can take a high-rpm input, take one gear stage out.
4. **Generator unknown.** The gear ratio can't be final until we know its speed and Kv. Get this from the organizers today.
5. **Identical rotors.** Rotor 2 needs its own blade angle.
6. **Stack preload loss in the cold.** Wave washers on the through-bolts.
7. **Bearings over their rated speed.** Small 626s, degreased, a drop of light oil, 30 s runs only.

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
