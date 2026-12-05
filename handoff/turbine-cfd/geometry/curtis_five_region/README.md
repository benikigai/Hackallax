# curtis_five_region (Phase 4, in progress)

> **WORK IN PROGRESS.** Mean-line and blade geometry only. No CFD result yet. Confirm next steps with the project owner before doing further work.

The project owner's required architecture: strictly impulse, exactly five regions.

| # | Region | File | Blades | Geometry | Flow leaving it (mean-line) |
|---|---|---|---|---|---|
| 1 | Inlet nozzle ring (fixed) | `out/nozzle.csv` | 24 | Converging-diverging vanes, 0.67 mm throat, 1.75 mm exit opening, 9 mm chord | 525 m/s, Mach 2.10, 70° |
| 2 | Rotor 1 (moves) | `out/rotor1.csv` | 24 | Symmetric impulse bucket, metal angles ±62.8°, 7 mm chord, 2.44 mm passage | 227 m/s at −46°; relative Mach 1.57 in, 1.31 out |
| 3 | Redirect stator (fixed) | `out/redirect.csv` | 24 | Symmetric impulse foil, metal angles ±46°, 7 mm chord | 200 m/s at +46° |
| 4 | Rotor 2 (moves) | `out/rotor2.csv` | 24 | Identical to rotor 1 (owner's decision) | 66 m/s |
| 5 | Outlet annulus | none | 0 | Plain annular duct, 15 mm | |

Units: mm; x axial, y tangential at the mean radius (mean diameter 45.8 mm, pitch 5.995 mm); y is local to each row. Angles are from axial. Casing diameter 50.8 mm, 60,000 rpm, blade speed 143.9 m/s at the mean radius. Inlet 189.7 psia total, 293 K; exhaust 14.7 psia.

Files: `out/design.json` (all dimensions), `out/meanline.md` and `out/meanline.json` (station table), `out/cascade.png` (layout drawing). Generators: `../../scripts/curtis/meanline.py`, `../../scripts/curtis/make_geometry.py`.

## Known problems (from the mean-line, assumed loss coefficients 0.95 nozzle, 0.88 buckets and redirect)

- The nozzle takes the whole 12.9:1 pressure drop, so it is choked and supersonic by design.
- Rotor 2, being identical to rotor 1, sees roughly axial relative inflow against a 62.8° blade (about 63° of incidence). Rotor 1 takes 94.5 kJ/kg; rotor 2 at most 15.7 kJ/kg on paper, and likely less because the flow will separate. The owner chose to keep rotor 2 identical knowing this.
- Continuity asks for about 6.1 mm blade height at rotor 1 exit against 5.0 mm at the nozzle, and far more for an identical rotor 2. The 3D CFD setup in progress uses 5.0 mm for the nozzle and 6.1 mm for every region after it.
- Mean-line totals: 0.250 kg/s, 23.6 kW from rotor 1 alone, 27.5 kW if rotor 2 delivered its paper figure.

## Open questions

- Design inlet pressure within the 50–175 psi operating range.
- Whether a lower speed or a steeper redirect stator should be used so rotor 2 does useful work.
