# Curtis Air Turbine

**Just Impulse** · Hackallax · December 5–6, 2026  
Benjamin Shyong, Fan Wang, Jascha Wilcox, and Claire Traweek

We’re building a two-row Curtis impulse turbine for Hackallax’s 30-Second Air Motor Challenge. Compressed air drives the first rotor. A fixed row of vanes redirects the flow into the second rotor on the same shaft.

## Open the design

- [Interactive CAD viewer](presentation/assets/cad_viewer.html) shows the assembly, exploded view, and section cut. Download the HTML file and open it in a browser. It works offline.
- [Slide deck](presentation/slides.html) opens in a browser. Download the full `presentation/` directory to keep the deck and its local assets together. Use the [presentation README](presentation/README.md) to edit or rebuild it.
- Open the [native assembly](cad/curtis_full_assembly.sc) in SolidCraft or import the [assembly STEP](cad/curtis_blockout.step) into a STEP-compatible CAD tool.

## What we built at Parallax

We split the housing into the inlet, redirect stator, and outlet so we could check each interface and print parts in parallel. We started a two-rotor PLA print on a Bambu H2C and prepared separate jobs for the housings and motor adapter bracket. The [current CAD](cad/) incorporates fit updates for the bearings and locating lip, flat gear faces, and screw clearance beneath the inserts.

The CAD includes a [16-tooth pinion](cad/curtis_pinion_16T.step) and [200-tooth](cad/curtis_output_gear_200T.step), [240-tooth](cad/curtis_output_gear_240T.step), and [304-tooth](cad/curtis_output_gear_304T.step) output gear options. The 240-tooth configuration is the current design default.

## Documentation and results

- [Air supply notes](docs/air-supply-spec.md) record the event setup and the assumptions to check on the official rig.
- [CFD handoff](handoff/turbine-cfd/README.md) records the analysis that informed the design. It includes earlier assumptions and exploratory simulations.
- The challenge measures peak power in watts and total energy in joules over 30 seconds. Scored results are pending.
