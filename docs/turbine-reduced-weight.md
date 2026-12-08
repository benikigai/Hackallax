# Turbine reduced-weight review

Open [the eight-part assembly](../cad/print_turbine_reduced_weight.sc) in SolidCraft. Select **Motor adapter bracket** to inspect the six pockets on the outside of its three standoffs. The pockets are editable cuts in the timeline. The shared `relief_radius` parameter is 8 mm.

| Bracket measurement | Before pockets | After pockets |
| --- | ---: | ---: |
| Solid volume | 33,831 mm³ | 32,068 mm³ |
| Reduction | | 1,762 mm³ (5.2%) |

The CAD change removes the equivalent of about 2.2 g of solid PLA. SolidCraft measured eight closed bodies. Only the motor adapter bracket changed. Its mounting faces, screw bores, and overall dimensions were preserved. The pocket geometry leaves at least 2.5 mm to the nearby screw bore. Review the remaining section at each standoff and check bracket stiffness before a powered run.

## Print settings comparison

The original H2C job used 100% infill throughout and normal supports, as Claire requested. A separate fit-check test in Bambu Studio used the earlier geometry, a 0.6 mm nozzle, 0.36 mm layers, and 30% infill for the housings and bracket. Both rotors, the spacer, and the shim stayed at 100%. Normal supports stayed enabled.

| Earlier geometry, Bambu Studio estimates | Time | PLA |
| --- | ---: | ---: |
| Original 100% infill | 15 h 10 min | 1,243 g |
| Fit-check settings | 9 h 36 min | 699 g |

The print estimates measure the effect of the slicer settings. The bracket pocket savings above come from the CAD volume measurement.
