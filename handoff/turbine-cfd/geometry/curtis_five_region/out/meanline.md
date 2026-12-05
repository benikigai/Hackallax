# Curtis mean-line (static p = 14.7 psia at all stations 1-4; U = 143.9 m/s)

## As built (rotor 2 = rotor-1 blade)

| st | where | p psia | T K | c m/s | cx | cy | alpha | M | w m/s | beta | Mrel | rho |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | nozzle exit / R1 in | 14.7 | 155.9 | 524.8 | 179.5 | 493.2 | 70.0 | 2.10 | 392.7 | 62.8 | 1.57 | 2.265 |
| 2 | R1 exit / redirect in | 14.7 | 173.2 | 227.3 | 158.0 | -163.5 | -46.0 | 0.86 | 345.6 | -62.8 | 1.31 | 2.039 |
| 3 | redirect exit / R2 in | 14.7 | 179.0 | 200.0 | 139.0 | 143.9 | 46.0 | 0.75 | 139.0 | -0.0 | 0.52 | 1.973 |
| 4 | R2 exit / outlet | 14.7 | 181.2 | 66.0 | 55.9 | 35.1 | 32.1 | 0.24 | 122.3 | -62.8 | 0.45 | 1.949 |

## Matched rotor 2 (comparison only)

| st | where | p psia | T K | c m/s | cx | cy | alpha | M | w m/s | beta | Mrel | rho |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | nozzle exit / R1 in | 14.7 | 155.9 | 524.8 | 179.5 | 493.2 | 70.0 | 2.10 | 392.7 | 62.8 | 1.57 | 2.265 |
| 2 | R1 exit / redirect in | 14.7 | 173.2 | 227.3 | 158.0 | -163.5 | -46.0 | 0.86 | 345.6 | -62.8 | 1.31 | 2.039 |
| 3 | redirect exit / R2 in | 14.7 | 179.0 | 200.0 | 139.0 | 143.9 | 46.0 | 0.75 | 139.0 | -0.0 | 0.52 | 1.973 |
| 4 | R2 exit / outlet | 14.7 | 181.2 | 188.9 | 122.3 | 143.9 | 49.6 | 0.70 | 122.3 | 0.0 | 0.45 | 1.949 |

## Summary

| item | as built | matched R2 |
|---|---|---|
| mass flow kg/s | 0.250 | 0.250 |
| W rotor1 J/kg | 94479.613 | 94479.613 |
| W rotor2 J/kg | 15650.100 | -7.236 |
| W total J/kg | 110129.713 | 94472.377 |
| power kW | 27.500 | 23.590 |
| eta total-to-static | 0.722 | 0.619 |
| R2 incidence deg | -62.812 | 0.000 |
| R2 metal in deg | 62.801 | -0.011 |
| R2 metal out deg | -62.801 | 0.011 |
| exit swirl cy4 m/s | 35.090 | 143.908 |
| exit angle deg | 32.113 | 49.636 |
| exit KE / dh_is | 0.014 | 0.117 |

U/c1 = 0.274
Nozzle: exit opening 1.750 mm, throat width 0.674 mm, A_exit/A_throat = 2.598 (isentropic AR would give M = 2.48; actual M1 = 2.10)

## Required height (mm) for the mass flow (nozzle 5.0 mm)
annulus, no blockage: st1=4.3, st2=5.4, st3=6.3, st4=15.9
with passage blockage: 1=4.8, 2=6.1, 3=6.8, 4=17.9, 2_redirect_in=5.8, 3_rotor2_in=15.5

Row heights used (mm): {'nozzle': 5.0, 'rotor1': 5.0, 'redirect': np.float64(6.82), 'rotor2': np.float64(17.88)}  hub dia: {'nozzle': 40.8, 'rotor1': 40.8, 'redirect': np.float64(37.2), 'rotor2': np.float64(15.0)}
Matched-R2 row heights: {'nozzle': 5.0, 'rotor1': 5.0, 'redirect': np.float64(6.82), 'rotor2': np.float64(7.66)}

## Supersonic
Absolute: st1 M=2.10
Relative: st1 Mrel=1.57, st2 Mrel=1.31