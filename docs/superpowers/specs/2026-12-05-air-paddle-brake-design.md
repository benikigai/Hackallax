# Air-paddle brake stand: design

Date: 2026-12-05. Status: approved by the team 2026-12-05.

## Intent

The organizers will not let us run on their test stand before the competition. We need our own rig, built overnight on a Bambu H2D, that loads the Curtis turbine through its output gear so we can run it on air before the official run.

## Goals, non-goals, anti-goals

| | |
|---|---|
| Goal | Run the turbine under a load that cannot drop out, and read its speed |
| Goal | Find out what speed the turbine reaches under a light, dyno-like load, and whether the rotors survive it |
| Stretch | Rank the 200T / 240T / 304T gears and the 6 / 7.5 / 9 mm² throats by power |
| Non-goal | Reproducing the dyno motor's electrical behaviour |
| Non-goal | Absolute power better than about ±20% |
| Anti-goal | Any test where the turbine can reach runaway (about 77k rpm ideal) with people in the rotor plane |

## Constraints

- One night. Primary tool: Bambu H2D (350 × 320 mm bed). PETG.
- On hand: 6 mm shaft stock, 606-type bearings (17 × 6 × 6 mm), M3/M5 hardware and heat-set inserts, a phone.
- Air: 120 psig, 25 ft of 1/4 in hose (same as the competition supply chain).
- The turbine, bracket, motor plate and gears stay exactly as built. The rig bolts on where the organizers' mount would.

## The organizers' dyno, as far as we know it

From `cad/Motor Mount Geometry.step`, `cad/Spline Geometry.step` and `cad/curtis_blockout.step` (all mm):

| Item | Value |
|---|---|
| Motor | McMaster 6331K16. Body Ø54 × 94 long. Shaft Ø6.35, 25.4 exposed |
| Motor rating (McMaster listing, read from a scrambled table: verify) | 12 V DC, 3,000 rpm, 21 in·ozf (0.15 N·m) continuous, 2.4 A |
| Spline | 6 lobes, tip Ø32, root Ø28, 40 long, on the motor shaft |
| Gear bore | Same profile, tip Ø32.16, root Ø28.16. Hub Ø48, face width 12, boss Ø44 × 11 |
| Mount to our plate | 4 × M5 on a 130 mm bolt circle, at (±65, 0) and (0, ±65) about the output axis. Plate holes Ø5.5, plate 3.175 thick, Ø36 centre hole |
| Layout | Output axis parallel to the turbine axis, 128 mm away (240T). Gear and turbine on one side of the plate, dyno on the other |
| Clearance | Gear side: turbine casing is 73 mm from the output axis. Dyno side: nothing but the organizers' mount and motor |

**Open risk, not part of this build.** The listed rating does not add up (0.15 N·m at 3,000 rpm is 47 W out, 12 V × 2.4 A is 29 W in), so one figure is misread. Either way it is a tens-of-watts motor. Our gearing assumes the dyno absorbs 1.9–2.8 N·m at 2,400 rpm (0.49–0.73 kW). If the dyno can only take a fraction of a newton-metre, the turbine will run nearly unloaded at the competition and climb well past 36k rpm. The rig below is built to test that case safely.

## Approaches considered

| Approach | Trade-off | Outcome |
|---|---|---|
| Water paddle in a baffled bucket | Compact, load tuned by water level, no fast parts in air. Needs the output shaft vertical and splash control | Recommended by Claude, not chosen |
| Air paddle on the output shaft | All printed, no water, load fixed by geometry. Large (320 mm), 40 m/s tips in open air, needs a guard | **Chosen by the team** |
| Friction strap on a drum with a scale | Reads torque directly. Needs a metal drum, grabs, and loses load if the strap slackens | Rejected |

## Design

### Parts

| Part | Description |
|---|---|
| Stand-in housing | Printed block that bolts to the dyno side of our plate on the 4 × M5, 130 mm bolt circle. Holds two 606 bearings about 60 mm apart on the output axis. Tall enough that the paddle clears the plate |
| Shaft | 6 mm stock, through both bearings, with a filed flat at each end |
| Spline adapter | Printed copy of the organizers' spline (6 lobes, tip Ø32, root Ø28, 40 long) with a D-bore and a split clamp (2 × M3) on the shaft. The output gear slides on exactly as it will at the competition |
| Paddle spider | One-piece hub and four arms, 320 mm tip diameter, printed flat so the layers run along the arms. D-bore and split clamp on the shaft |
| Paddle plates | Flat plates, 100 mm radial (r = 60 to 160 mm), bolted to the arms with a radial stop so the screws do not carry the centrifugal load. Two widths |

### Load

Power absorbed is k·n³. Estimate with flat-plate drag coefficient 1.2 (uncertain by about ±40%):

| Plates | Power at 2,400 rpm | Use |
|---|---|---|
| 80 mm wide | about 590 W | Design-point load for the 240T gear |
| 40 mm wide | about 290 W | Half load |
| None (bare arms) | about 70 W | Dyno-like light load |

Peak torque through the 6 mm shaft is about 2.8 N·m. Tip speed is 40 m/s at 2,400 rpm. The paddle is proportioned to hold together at 4,800 rpm.

With the 80 mm plates the turbine sits near its design speed on the 240T gear, below it on the 200T and above it on the 304T (about 44k rpm).

### Tachometer

Phone recording, processed afterwards by a script into rpm against time. Two independent tones:

| Tone | Frequency at 2,400 rpm output |
|---|---|
| Paddle blade-pass, 4 per output rev | 160 Hz |
| Gear mesh, one per output-gear tooth | 9.6 kHz (240T) |

The script reports the steady speed, the relative power (n³ for a given plate set) and the coast-down curve.

Stretch: after the valve closes, the coast-down rate times the rotating inertia gives the paddle torque, which calibrates k in watts. The inertia is dominated by the turbine rotors (reflected through the gear ratio squared), so weigh the rotors.

### Test order

1. 80 mm plates, 240T gear, regulator low, short bursts. Check the speed reads and nothing rubs.
2. 80 mm plates at 120 psig, full 30 s.
3. 40 mm plates.
4. Bare arms only if steps 2 and 3 show the speed trend leaves margin below the rotor limit.
5. If time allows: repeat step 2 with the other throats, then the other gears.

### Safety

- Guard around the paddle plane (plywood, a table on its side). Nobody stands in the plane of the paddle or of the turbine rotors.
- A ball valve at the inlet with a hand on it for every run. Safety glasses.
- Never run without the spider fitted: a bare shaft is no load.
- Stop if the pitch keeps climbing instead of settling.

## Calls made by Claude (not decided by the team)

- Four blades and 320 mm diameter, to print the spider in one piece on the H2D.
- Live 6 mm shaft with flats and split clamps, because the bearings on hand are 6 mm bore.
- Phone audio as the tachometer, since no microcontroller or sensor was mentioned.
- Bolt-on plates in two widths instead of several whole paddles, to save print time.

## Left to the builder

- Housing shape, wall thickness, how the rig is clamped to the bench.
- Exact clamp and flat dimensions; a cross-pin is an acceptable substitute for the flats.
- Print settings. Arms and plates want solid or near-solid infill.
- CAD tool: the team's parts are in SolidCraft (`.sc`) with STEP exports.
