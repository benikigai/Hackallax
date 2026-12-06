# Air-paddle brake stand

A printed stand-in for the organizers' dyno motor. It bolts to our motor plate where their mount goes, carries the output gear on a copy of their spline, and loads it with a four-blade air paddle. Speed is read from a phone recording.

Design: `docs/superpowers/specs/2026-12-05-air-paddle-brake-design.md`.

**Nothing here has been printed or run yet.** Fits are checked in CAD only. Paddle power figures are estimates, uncertain by about ±40%.

## Print list

Files are in `out/` (STL and STEP). PETG.

| Part | Qty | Orientation | Walls / infill |
|---|---|---|---|
| `housing` | 1 | Flange down | 4 walls, 25% |
| `spline_adapter` | 1 | Axis vertical, nose up | Solid |
| `spider` | 1 | Flat, clamp hub up, rotated 45° on the bed | Solid |
| `plate_80` | 4 | Flat | Solid |
| `plate_40` | 4 | Flat | Solid |
| `bare_arm_plug` | 4 | Flat | Solid |
| `spacer` | 1 | Flat | Solid |

Print the spider and plates first: they are the parts that must not fail.

## Hardware

| Item | Qty | Notes |
|---|---|---|
| 6 mm shaft | 1 | 159 mm long. File flats 1.0 mm deep: 55 mm long on the gear end, 32 mm on the paddle end, on the same side |
| 606 bearing (17 × 6 × 6) | 2 | Same as the turbine's |
| M5 heat-set insert | 4 | Holes are Ø6.4 × 9. Check against your inserts before printing the housing |
| M5 screw, about 10 mm | 4 | Through the plate into the housing |
| M3 screw and nut, about 25 mm | 12 | 8 for the plates, 4 for the two pinch clamps |

## Assembly

1. Press both bearings into the housing. Bearing A goes in from the flange side, bearing B from the top.
2. Set the four M5 inserts into the flange face.
3. Clamp the spline adapter onto the gear end of the shaft, flat to flat, nose toward the long end. **Do this now: the clamp screws cannot be reached once the adapter is inside the housing.**
4. Bolt the housing to the dyno side of the plate with the four M5 screws, from the turbine side.
5. From the turbine side, pass the shaft through the plate hole and both bearings until the adapter nose seats on bearing A.
6. Slide the output gear onto the spline and lock its grub screw.
7. On the far end: spacer, then the spider, pushed down until the spacer is trapped against bearing B. Tighten the spider clamp.
8. Fit plates through the arm slots, centred, two M3 screws and nuts each. All four arms must carry the same plate.
9. Spin by hand. Nothing should rub, and the shaft should have no end float.

## Running

Set up a guard in the plane of the paddle (plywood, or a table on its side). Nobody stands in that plane or in the plane of the turbine rotors. Safety glasses. One person keeps a hand on a ball valve at the inlet for every run.

| Step | Plates | Supply | What to look for |
|---|---|---|---|
| 1 | 80 mm | Regulator low, 2–3 s bursts | Speed reads, nothing rubs, clamps hold |
| 2 | 80 mm | 120 psig, up to 30 s | Steady speed, near 2,400 rpm output if the turbine makes design power |
| 3 | 40 mm | 120 psig | Higher steady speed |
| 4 | Plugs only (bare arms) | Start low | Only if steps 2 and 3 leave margin. This is the weak-dyno case |
| 5 | 80 mm | 120 psig | Other throats, then other gears, if time allows |

- Never run with the spider off. A bare shaft is no load and the turbine will run away.
- Close the valve if the pitch keeps rising instead of settling.
- Check the clamp screws and plate screws after every run.

Expected load, estimated: 590 W at 2,400 rpm with 80 mm plates, 290 W with 40 mm, about 70 W with bare arms. Power goes as rpm cubed.

## Reading speed

Record each run on a phone 1–2 m away, off to the side, away from the compressor. Start recording before opening the valve and stop after the paddle has coasted down.

```
python tools/tach/tach.py recording.m4a --teeth 240 --ratio 15 --plates 80 --out run1/
```

Use `--teeth 200 --ratio 12.5` or `--teeth 304 --ratio 19` for the other gears, and `--plates 40` or `--plates 0` to match what is fitted. Non-WAV recordings need `ffmpeg` installed.

Open `run1/rpm.png` and check that the overlaid track sits on the tones before trusting the numbers.

Comparing two runs **with the same plates**: the one with the higher steady rpm made more power, by three times the percentage difference in rpm. That comparison does not depend on the ±40%.

## Regenerating the CAD

```
python cad/brake_stand/build.py        # writes out/
pytest cad/brake_stand -q              # fit checks against the team's STEP files
```

Needs `cadquery`. Dimensions are constants at the top of `build.py`.
