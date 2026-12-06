# Air supply: test data and calibrated model

> **WORK IN PROGRESS. Nothing here is a finished or validated design.** The supply model below is calibrated to a single two-point measurement; confirm the next step with the project owner before relying on it.

Status of each item is marked **GIVEN** (stated by the organizers or owner), **MEASURED**, **DERIVED** (arithmetic from given or measured values) or **ASSUMED** (model choice, not verified).

## 1. Supply specification (GIVEN)

| Item | Value |
|---|---|
| Tank | 15 gal (56.8 L), charged to about 200 psig, 225 psi max |
| Compressor | 5.0 SCFM at 90 psi (2.84 g/s), 1.6 HP; cut-in pressure not known |
| Regulator | set to 125 psig for the dump test; organizers earlier said 110 or 120 psig for the run |
| Hose | 25 ft (7.62 m), 1/4 in = 6.35 mm ID, polyurethane |
| Motor inlet | 1/4 in NPT |
| Exhaust | atmosphere |
| Run length | about 30 s |
| Air temperature | room temperature (293 K) |

## 2. Open-ended hose dump test (MEASURED, 2026-12-05)

Hose end open to atmosphere, 25 ft x 6.35 mm ID hose, 15 gal tank.

| Time | Tank gauge | Line gauge | Regulator set point |
|---|---|---|---|
| 0 s | 200 psig | not recorded | 125 psig |
| 30 s | 120 psig | 120 psig | 125 psig |

That is all the data. There are no intermediate readings. Whether the compressor ran during the test is not known. Whether the 30 s readings were taken while air was still flowing is not known.

## 3. Derived quantities (DERIVED)

Ideal-gas air, gamma 1.4, R 287.05 J/kg/K, 293 K, 14.696 psia ambient.

| Quantity | Isothermal tank | Adiabatic tank |
|---|---|---|
| Air removed from tank, 200 to 120 psig | 372 g | 283 g |
| Mean hose flow, compressor off | 12.4 g/s | 9.4 g/s |
| Mean hose flow, compressor on for all 30 s | 15.3 g/s | 12.3 g/s |

- Mean dump flow: **best estimate 11-12 g/s, band 9.4-15.3 g/s.** A real tank over 30 s sits between the two thermal bounds, and the compressor probably ran for part of the test.
- A smooth 6.35 mm x 25 ft hose alone would pass 22.2 g/s from 125 psig. The measured flow is about half of that, so the supply path has an extra restriction equal to an orifice of roughly 4-9 mm2 effective area (2.3-3.4 mm equivalent bore).
- The tank stayed above the 125 psig set point for about 28 of the 30 s in every calibration, so the test was essentially a constant-125-psig test.
- Line gauge = tank gauge = 120 psig at 30 s: if read while flowing, the wide-open regulator drops less than the gauge resolution at about 11 g/s, which puts the restriction downstream of the line gauge (outlet coupler, hose-end fittings). If read after the flow stopped, it says nothing.

## 4. Calibrated supply model (ASSUMED model, calibrated to the measurement)

- Regulator: ideal, outlet = min(tank pressure, set point).
- Hose: adiabatic Fanno flow, 6.35 mm x 7.62 m, smooth-tube Darcy friction factor at the actual Reynolds number.
- One lumped restriction, an isentropic orifice of effective area Ae with full loss of the jet (chokes at pressure ratio 0.528), sized so the simulated dump test ends at 120 psig tank pressure after 30 s. Two bounding placements: **U** = all upstream of the hose, **D** = all at the hose exit (assumed still present when the motor is connected).
- Air reaches the motor at 293 K. Throat areas are effective areas (Cd x geometric).

| Tank / compressor assumption | Dump flow at 125 psig | Ae, placement U | Ae, placement D |
|---|---|---|---|
| Adiabatic, compressor never | 9.4 g/s | 4.15 mm2 | 4.57 mm2 |
| Adiabatic, compressor cuts in at 160 psig | 11.3 g/s | 4.97 mm2 | 5.70 mm2 |
| Isothermal, compressor never | 12.4 g/s | 5.51 mm2 | 6.47 mm2 |
| Isothermal, compressor cuts in at 160 psig | 14.0 g/s | 6.39 mm2 | 7.68 mm2 |
| Isothermal, compressor on throughout | 15.3 g/s | 7.26 mm2 | 8.81 mm2 |

Arriving total pressure at the motor (psig) against flow, 125 psig set point:

| Flow (g/s) | 4 | 6 | 8 | 9 | 10 | 11 | 12 | 14 |
|---|---|---|---|---|---|---|---|---|
| Adiabatic / never, U | 116 | 104 | 82 | 61 | - | - | - | - |
| Adiabatic / never, D | 117 | 107 | 89 | 73 | - | - | - | - |
| Adiabatic / 160, U | 118 | 109 | 95 | 84 | 70 | 43 | - | - |
| Adiabatic / 160, D | 119 | 112 | 100 | 93 | 82 | 65 | - | - |
| Isothermal / never, U | 119 | 111 | 99 | 91 | 81 | 67 | 42 | - |
| Isothermal / never, D | 120 | 114 | 104 | 98 | 90 | 81 | 66 | - |
| Isothermal / on throughout, U | 120 | 115 | 107 | 102 | 96 | 89 | 80 | 54 |
| Isothermal / on throughout, D | 121 | 116 | 110 | 106 | 101 | 95 | 89 | 71 |

("-" = the supply cannot pass that flow.)

Best throat for a choked nozzle on the hose end, 30 s run from 200 psig, 125 psig set point. Ideal power = flow x isentropic work to atmosphere.

| Calibration | Placement | Best effective throat | Flow | Motor inlet total pressure | Ideal mean power | Air used in 30 s | Throat range within 3% |
|---|---|---|---|---|---|---|---|
| Adiabatic / never | U | 6.25 mm2 | 8.6 g/s | 85 psia | 1002 W | 0.26 kg | 5.0-7.75 |
| Adiabatic / never | D | 6.25 mm2 | 9.0 g/s | 88 psia | 1059 W | 0.27 kg | 5.25-7.5 |
| Adiabatic / 160 | U | 7.5 mm2 | 10.1 g/s | 83 psia | 1158 W | 0.30 kg | 6.0-9.5 |
| Adiabatic / 160 | D | 7.5 mm2 | 10.6 g/s | 87 psia | 1250 W | 0.32 kg | 6.25-9.25 |
| Isothermal / never | U | 8.25 mm2 | 11.0 g/s | 82 psia | 1251 W | 0.33 kg | 6.5-10.5 |
| Isothermal / never | D | 8.5 mm2 | 11.7 g/s | 85 psia | 1363 W | 0.35 kg | 6.75-10.25 |
| Isothermal / 160 | U | 9.25 mm2 | 12.2 g/s | 81 psia | 1387 W | 0.37 kg | 7.25-11.75 |
| Isothermal / 160 | D | 9.5 mm2 | 13.1 g/s | 85 psia | 1515 W | 0.39 kg | 7.75-11.75 |
| Isothermal / on throughout | U | 10.0 mm2 | 13.2 g/s | 81 psia | 1500 W | 0.40 kg | 8.0-12.0 |
| Isothermal / on throughout | D | 10.5 mm2 | 14.2 g/s | 83 psia | 1629 W | 0.43 kg | 8.5-12.0 |

- At the best throat the tank ends the 30 s run at 124-133 psig, so the regulator holds for essentially the whole run: flow, pressure and power are constant in time, and the 30 s-energy optimum is the same throat as the peak-power optimum.
- Restriction placement changes the best throat by 0.5 mm2 or less and the ideal power by 6-9% (D is higher). The dominant unknown is the flow level (tank thermal behaviour and compressor state), not the placement.
- Set point 120 psig instead of 125: about 5% less power. Set point 110 psig: about 15% less. The best throat does not move.

## 5. Recommended operating point (DERIVED from the calibrated model)

| Item | Value | Band |
|---|---|---|
| Effective throat area, total | 7.5 mm2 | swappable 6 / 7.5 / 9 mm2 |
| Nozzle design inlet total pressure | 85 psia (70 psig) | 75-100 psia arriving, depending on calibration |
| Design pressure ratio, exit Mach, exit/throat area ratio | 5.8, about 1.8, about 1.45 | |
| Mass flow | about 10.5 g/s | 9-12.3 g/s |
| Ideal mean power over 30 s | about 1.2 kW | 1.0-1.55 kW |
| Shaft power at 40-60% turbine efficiency | about 0.5-0.7 kW | 0.4-0.9 kW |
| Air used in 30 s | about 0.31 kg | 0.27-0.37 kg |

- A fixed 7.5 mm2 throat is within about 6% of the best 30 s energy in every calibration above.
- This supersedes the pre-measurement estimate (10-11 mm2, 90 psia, about 16 g/s, 1.6-2.0 kW ideal), which assumed the hose was the only restriction.
- The CFD inlet condition in README.md (175 psig) is well above what this supply delivers to the motor.

## 6. Open measurements

1. **Most useful single measurement:** a gauge on a tee at the motor end of the hose, read while flowing through a known orifice near the design throat (for example a 3.0 mm drilled plug) or through the actual nozzle, with the regulator at the run set point. This gives one point on the delivered pressure-flow curve without any tank-thermodynamics assumption. The models above predict 78-104 psia at 7 mm2 effective.
2. Line gauge reading a few seconds into a dump, while flowing: about 125 psig means the restriction is downstream of the gauge; 60-85 psig means the regulator is the restriction.
3. Dump test with the compressor unplugged, and the tank gauge read again several minutes after the valve closes (tank rewarmed): mass used is then exactly 4.65 g per psi of tank pressure.
4. Tank and line gauge readings every 5 s during a dump.
5. Compressor cut-in pressure.
6. What fittings were on the hose during the dump test, their bores, and whether the same ones will be in line for the run.
7. The regulator set point for the actual run (110, 120 or 125 psig).

## 7. Reproducing the numbers

Scripts are in `scripts/supply/` (Python 3 with numpy and scipy).

| Script | Contents |
|---|---|
| `calib.py` | Everything in sections 3-5: dump-test mass balance, restriction calibration, delivered-pressure curves, throat optimisation, 30 s run simulation. Runs in about 2 minutes. |
| `aircheck.py` | Earlier first-principles check at 110 psig (tank mass, isentropic work, Fanno hose, stored energy). Predates the measurement. |
| `opt.py` | Earlier throat optimisation at 125 psig with the hose as the only restriction. Predates the measurement; superseded by `calib.py`. |
