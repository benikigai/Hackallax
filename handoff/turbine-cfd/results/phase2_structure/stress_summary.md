# Rotor structural back-of-envelope (closed-form, no FEA)

## Assumptions (not measured values)

| Item | Value |
|---|---|
| PETG density / E / nu | 1270 kg/m3 / 2.1 GPa / 0.38 |
| PETG allowables | 50 MPa solid/moulded yield; 40 MPa printed in-plane; 25 MPa printed across layers (applied to |stress|, compression treated same) |
| PETG CTE | 68e-6 /K |
| CF/epoxy ring | 1550 kg/m3; hoop E 110 GPa; hoop strength 1200 MPa (good wind) / 600 MPa (hand layup); hoop CTE 0 |
| Geometry | disc R 20.4 mm, t 7 mm; 23 blades 5 mm tall (tip R 25.4 mm), section A=13.96 mm2 (CSV), constant; bore 0/3/4 mm; ring ID 25.4 mm, width 7 mm, t 0.5/1/2 mm |
| Blade mass / r_cg | 0.0887 g / 22.9 mm |
| Gas load / blade | 10 N tangential + 1 N axial at 2.5 mm above root; gas-force signs scanned for worst case |
| Ring fit | line-to-line at 293 K (zero preload); thin-ring model at mean radius; ring does not touch disc rim between blades |
| Thermal | uniform dT on PETG only (43 K, 90 K), no modulus change; ring CTE 0; PETG tip radius contracts freely |

Blade section (CSV, centroidal): A=13.961 mm2, Ixx=18.289, Iyy=31.492, Ixy=0.000 mm4; principal I1=31.492, I2=18.289 mm4 at -90.0 deg.

Sanity: free PETG ring rho v^2 at 25.4 mm, 60k rpm = 32.3 MPa; solid-disc centre (no blades) = 8.82 MPa = (3+nu)/8 rho (omega r)^2 = 8.82 MPa. Blade rim traction q0 = 2.05 MPa.

## Headline at 60,000 rpm (293 K, no thermal)

| Case | Peak hoop (disc) MPa @ | Peak VM disc MPa | Blade peak MPa (direct+bend) | Governing PETG peak MPa, where | SF 50 / 40 / 25 MPa | Ring hoop MPa | Ring SF 1200 / 600 | p MPa | Rim growth um | Tip growth um |
|---|---|---|---|---|---|---|---|---|---|---|
| unwrapped, bore 0 mm | 10.87 @ centre | 10.87 | 10.11 (root dir 5.74, bend 4.37) | 10.87, disc VM @ centre | 4.60 / 3.68 / 2.30 | - | - | 0.00 | 43.8 | 50.9 |
| 1.0 mm wrap, bore 0 mm | 8.51 @ centre | 8.51 | 6.59 (root dir -0.85, bend 4.37) | 8.51, disc VM @ centre | 5.87 / 4.70 / 2.94 | 89.1 | 13.5 / 6.7 | 1.89 | 29.6 | 21.0 |
| unwrapped, bore 3 mm | 21.90 @ bore | 21.90 | 10.11 (root dir 5.74, bend 4.37) | 21.90, disc VM @ bore | 2.28 / 1.83 / 1.14 | - | - | 0.00 | 48.4 | 55.5 |
| 1.0 mm wrap, bore 3 mm | 16.67 @ bore | 16.67 | 7.15 (root dir -1.40, bend 4.37) | 16.67, disc VM @ bore | 3.00 / 2.40 / 1.50 | 93.2 | 12.9 / 6.4 | 2.05 | 31.9 | 21.9 |

All wrapped cases at 60k (bore, ring t: p MPa, ring hoop MPa, ring SF 1200/600, blade min stress MPa, peak PETG MPa, lowest SF):

| bore | ring t | p MPa | ring hoop | ring SF 1200 / 600 | blade compression MPa | peak PETG MPa | lowest SF (25 MPa) |
|---|---|---|---|---|---|---|---|
| 0 | 0.5 | 1.50 | 116.5 | 10.3 / 5.1 | -5.22 | 9.00 | 2.78 |
| 0 | 1 | 1.89 | 89.1 | 13.5 / 6.7 | -6.59 | 8.51 | 2.94 |
| 0 | 2 | 2.16 | 70.1 | 17.1 / 8.6 | -7.51 | 8.18 | 3.06 |
| 3 | 0.5 | 1.64 | 123.4 | 9.7 / 4.9 | -5.69 | 17.74 | 1.41 |
| 3 | 1 | 2.05 | 93.2 | 12.9 / 6.4 | -7.15 | 16.67 | 1.50 |
| 3 | 2 | 2.34 | 72.3 | 16.6 / 8.3 | -8.12 | 15.96 | 1.57 |
| 4 | 0.5 | 1.74 | 128.5 | 9.3 / 4.7 | -6.04 | 17.53 | 1.43 |
| 4 | 1 | 2.17 | 96.2 | 12.5 / 6.2 | -7.56 | 16.40 | 1.52 |
| 4 | 2 | 2.47 | 74.0 | 16.2 / 8.1 | -8.58 | 15.64 | 1.60 |

## Thermal (cold running; ring CTE 0, PETG contracts) at 60,000 rpm

Gap = ring ID minus blade-tip radius (positive means ring loose). 'Bonded' = signed p with ring glued to blade tips; blade tension and interface stress (P/A_tip) are what the bond must carry.

| bore | ring t | dT K | gap um | p (unbonded) MPa | contact starts above rpm | bonded: blade max tension MPa | bonded: interface stress MPa | bonded: ring hoop MPa | bonded: lowest PETG SF (25 MPa) |
|---|---|---|---|---|---|---|---|---|---|
| 0 | 0.5 | 43 | 33 | 0 (gap) | 80279 | 14.2 | 4.1 | -20 | 1.76 |
| 0 | 0.5 | 90 | 114 | 0 (gap) | 116142 | 24.5 | 14.4 | -169 | 1.02 |
| 0 | 1 | 43 | 33 | 0 (gap) | 80549 | 15.4 | 5.3 | 2 | 1.62 |
| 0 | 1 | 90 | 114 | 0 (gap) | 116532 | 28.4 | 18.3 | -92 | 0.88 |
| 0 | 2 | 43 | 34 | 0 (gap) | 81112 | 16.3 | 6.2 | 20 | 1.53 |
| 0 | 2 | 90 | 115 | 0 (gap) | 117348 | 31.3 | 21.2 | -35 | 0.80 |
| 3 | 0.5 | 43 | 28 | 0 (gap) | 76179 | 13.6 | 3.5 | -11 | 1.02 |
| 3 | 0.5 | 90 | 109 | 0 (gap) | 110210 | 23.6 | 13.5 | -157 | 0.79 |
| 3 | 1 | 43 | 28 | 0 (gap) | 76409 | 14.5 | 4.4 | 9 | 0.99 |
| 3 | 1 | 90 | 110 | 0 (gap) | 110543 | 27.2 | 17.1 | -84 | 0.73 |
| 3 | 2 | 43 | 29 | 0 (gap) | 76890 | 15.3 | 5.2 | 24 | 0.97 |
| 3 | 2 | 90 | 110 | 0 (gap) | 111238 | 29.9 | 19.8 | -30 | 0.69 |
| 4 | 0.5 | 43 | 25 | 0 (gap) | 73370 | 13.1 | 3.0 | -3 | 1.03 |
| 4 | 0.5 | 90 | 106 | 0 (gap) | 106147 | 23.0 | 12.9 | -148 | 0.79 |
| 4 | 1 | 43 | 25 | 0 (gap) | 73576 | 13.9 | 3.8 | 13 | 1.01 |
| 4 | 1 | 90 | 106 | 0 (gap) | 106445 | 26.3 | 16.2 | -77 | 0.73 |
| 4 | 2 | 43 | 25 | 0 (gap) | 74005 | 14.6 | 4.5 | 26 | 0.99 |
| 4 | 2 | 90 | 107 | 0 (gap) | 107065 | 28.8 | 18.7 | -26 | 0.69 |

## Energy at 60,000 rpm (bore 3 mm, 1.0 mm ring)

KE = 92 J total (disc 48, blades 21, ring 23).

## Governing (lowest of the three PETG allowables, i.e. the 25 MPa across-layer value) SF vs rpm; in brackets the 40 MPa in-plane SF

Wrapped = 1.0 mm ring, line-to-line at 293 K, no thermal. Bore 3 mm.

| rpm | unwrapped | 1.0 mm wrap |
|---|---|---|
| 40000 | 2.57 (4.11) | 3.37 (5.40) |
| 50000 | 1.64 (2.63) | 2.16 (3.45) |
| 60000 | 1.14 (1.83) | 1.50 (2.40) |
| 70000 | 0.84 (1.34) | 1.10 (1.76) |
| 80000 | 0.64 (1.03) | 0.84 (1.35) |
| 90000 | 0.51 (0.81) | 0.67 (1.07) |
| 100000 | 0.41 (0.66) | 0.54 (0.86) |
| 110000 | 0.34 (0.54) | 0.45 (0.71) |
| 120000 | 0.29 (0.46) | 0.37 (0.60) |

Ring SF (1200/600 MPa) vs rpm, 1.0 mm ring, bore 3 mm:

| rpm | p MPa | ring hoop MPa | SF 1200 | SF 600 |
|---|---|---|---|---|
| 40000 | 0.91 | 41.4 | 29.0 | 14.5 |
| 50000 | 1.43 | 64.7 | 18.5 | 9.3 |
| 60000 | 2.05 | 93.2 | 12.9 | 6.4 |
| 70000 | 2.80 | 126.9 | 9.5 | 4.7 |
| 80000 | 3.65 | 165.7 | 7.2 | 3.6 |
| 90000 | 4.62 | 209.7 | 5.7 | 2.9 |
| 100000 | 5.71 | 258.9 | 4.6 | 2.3 |
| 110000 | 6.90 | 313.3 | 3.8 | 1.9 |
| 120000 | 8.22 | 372.9 | 3.2 | 1.6 |
