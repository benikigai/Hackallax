# Design decisions: 2 in Curtis air turbine

> **WORK IN PROGRESS.** Decisions marked "owner" were made by the project owner. Everything else is a working assumption. Confirm with the project owner before changing a decision or doing further work.

Status on 2026-12-05: the operating point changed after the real air supply was specified and an open-hose dump test was measured (see `SUPPLY_TEST_DATA.md`). The table below is current. Sections D2, D4 and "Results so far" further down were written for the earlier 175 psig, 60,000 rpm, 2 in point and are kept as history; their reasoning still applies but their numbers do not. No CFD exists yet at the current point.

## Current operating point (supersedes the numbers below)

| Item | Value | Source |
|---|---|---|
| Supply | 15 gal tank at about 200 psig, regulator about 125 psig, 25 ft of 1/4 in ID hose, 1/4 in NPT into the motor, about 30 s run | organizers / owner |
| Measured dump test | tank 200 to 120 psig in 30 s with the hose end open | measured |
| Flow the supply delivers | about 11-12 g/s open-ended (band 9.4-15.3) | derived |
| Design inlet total pressure at the motor | 85 psia (band 75-100 arriving) | derived |
| Total nozzle throat area (effective) | 7.5 mm², swappable 6 / 7.5 / 9 mm² | derived |
| Design flow | about 10.5 g/s (band 9-12.3) | derived |
| Nozzle exit Mach, pressure ratio | about 1.8, about 5.8 | derived |
| Ideal power | about 1.2 kW (band 1.0-1.55); 0.5-0.7 kW shaft at 40-60% efficiency | derived |
| Speed | 36,000 rpm | owner |
| Casing (tip) diameter | 2.5 in (63.5 mm) | owner |
| Blade speed / ideal jet speed | about 0.22 | derived |
| Admission | partial: only enough nozzle passages open to give the throat area (about 2 of 24) | working assumption |
| Goal | maximum power and efficiency on this supply | owner |

Unchanged owner decisions: Curtis stage with exactly five regions (D1), the first ring takes the whole pressure drop (D2), rotor 2 identical to rotor 1 (D3).

Geometry state: a mean-line and blade set exists for an intermediate point (90 psia, 10.5 mm² throat, 36,000 rpm, 2.5 in) outside this repo; it has not been resized to 85 psia / 7.5 mm² and is not included here.

## Earlier fixed inputs (superseded where the table above differs)

| Item | Value |
|---|---|
| Working fluid | Compressed air, room temperature (293 K) |
| Inlet pressure | 175 psig (189.7 psia) design point; must work over about 50–175 psi |
| Exhaust | Atmosphere, 14.7 psia |
| Casing (tip) diameter | 2 in (50.8 mm), constant along the machine |
| Speed | 60,000 rpm starting point |
| Rotor material | PETG with carbon-fibre overwrap on the outside diameter |
| CFD tool | OpenFOAM 14 |

## Decisions

### D1. Machine type: Curtis (velocity-compounded impulse) stage, exactly five regions (owner)

Regions in flow order: inlet nozzle ring, rotor 1, redirect stator, rotor 2, outlet annulus.

- Strictly impulse: the rotors and the redirect row use symmetric impulse foils and take no pressure drop by design.
- Replaces the earlier four-stage, 50%-reaction design (eight blade rows), which the owner rejected. That design is kept in `geometry/n4r50_four_stage_reaction/` for reference only.

### D2. The first ring takes the whole pressure drop

The nozzle ring expands the air from 189.7 psia to about atmospheric (12.9:1). The alternative of restricting the flow at the outlet was considered and rejected.

| | Drop in first ring | Drop at outlet |
|---|---|---|
| Gas speed at rotor 1 | about 525 m/s | tens of m/s |
| Shaft work | 94.5 kJ/kg from rotor 1 (mean-line) | near zero |
| Pressure around the rotors | about atmospheric | about 190 psia |
| Tip leakage and axial thrust | small | large |

Reasons for:

- Blades extract energy only from fast gas, so the expansion has to be upstream of the rotors.
- Blade speed is 144 m/s against an ideal jet speed of about 550 m/s, a ratio of 0.26. A two-row Curtis stage works best near 0.2–0.25.
- A choked first ring makes mass flow proportional to supply pressure across the operating range.
- The plastic rotor sees no pressure load.

Costs accepted:

- The nozzle is choked and supersonic (about Mach 2) by design. Its fixed shape is correct at one pressure only; at 50 psi it is over-expanded and a shock sits in the diverging part.
- Rotor 1 meets the gas at relative Mach 1.57, so there are shock losses on the buckets.
- Nozzle throat is 0.67 mm, so manufacturing tolerance moves the mass flow directly.
- Nozzle exit temperature is about 153 K; moisture in the supply air will ice.
- The supersonic coupled flow is hard to simulate with the steady solver.

Alternative not taken: splitting the drop in two by making the redirect row a second nozzle (pressure compounding). It could be more efficient (speed ratio 0.34 against an ideal near 0.47) but puts rotor 1 at about 53 psia and breaks D1.

### D3. Rotor 2 is identical to rotor 1 (owner)

- Same part: metal angles ±62.8°, 7 mm chord, 24 blades.
- Known cost: the gas reaching rotor 2 is slow (about 200 m/s), so its relative inflow is roughly axial against a 62.8° blade, about 63° of incidence. Mean-line gives at most 15.7 kJ/kg for rotor 2 against 94.5 kJ/kg for rotor 1, and it may brake.
- A textbook Curtis second row has shallower angles and taller blades (about 18 mm by continuity). That geometry can be generated with `scripts/curtis/make_geometry.py --matched-rotor2` but has no CFD.

### D4. Blade counts and sizes

| Region | Blades | Key dimensions |
|---|---|---|
| Nozzle ring | 24 | Converging-diverging, 0.67 mm throat, 1.75 mm exit opening, 9 mm chord, 70° exit angle, 5.0 mm height |
| Rotor 1 | 24 | ±62.8°, 7 mm chord, 6.1 mm height |
| Redirect stator | 24 | ±46°, 7 mm chord, 6.1 mm height |
| Rotor 2 | 24 | Same as rotor 1 |
| Outlet annulus | 0 | Plain duct, 15 mm long, 6.1 mm height |

- Equal blade counts in every row let the CFD use one 15° passage per row.
- Blade height steps from 5.0 mm to 6.1 mm after the nozzle because continuity at rotor 1 exit needs it. Hub radius 19.3 mm downstream of the nozzle.
- Axial gaps 1.5 mm.
- The outlet annulus is assumed unbladed.

### D5. CFD approach

- One passage per row, rotors in a rotating reference frame (frozen rotor), row interfaces coupled, steady where it converges.
- An added energy source term in the rotor zones is required for the rotating-frame model to extract work in this OpenFOAM version.
- The steady solver converged for the nozzle alone but failed for nozzle plus rotor 1. A time-stepped start-up from the converged nozzle flow is being tried.
- Target run time about 2 hours per case (owner).

## Results so far

| Quantity | 3D CFD (nozzle only) | Mean-line |
|---|---|---|
| Mass flow | 0.247 kg/s | 0.250 kg/s |
| Nozzle exit Mach | 2.02 | 2.10 |
| Nozzle exit angle | 67.6° | 70° |
| Nozzle exit static pressure | 20.5 psia | 14.7 psia |
| Nozzle exit temperature | 153 K | 156 K |
| Rotor 1 work | not obtained | 94.5 kJ/kg (23.6 kW) |
| Rotor 2 work | not obtained | at most 15.7 kJ/kg |

- The nozzle under-expands (20.5 psia at exit), so rotor 1 will see some pressure drop, which departs from pure impulse.
- A few cells behind the nozzle trailing edges show Mach 4–5 and 60 K; this is probably a numerical artefact on a skewed mesh.
- Mean-line efficiency estimate is 0.62–0.72 with assumed loss coefficients (0.95 nozzle, 0.88 buckets and redirect).

## Open questions for the owner

- Design inlet pressure within the 50–175 psi range (sets the nozzle area ratio).
- Whether rotor 2 stays identical once CFD shows what it does.
- Air supply capacity and target shaft power.
- Shaft and bore size, and print process, for the rotor stress estimate.
