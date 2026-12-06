# Final presentation

Jupyter slide deck for the Parallax Hackathon final: the Curtis air turbine.

| File | What it is |
|---|---|
| `final_presentation.ipynb` | **The deck. Edit this.** One markdown cell per slide (View → Cell Toolbar → Slideshow shows slide types); speaker notes are `notes` cells. |
| `slides.html` | Exported reveal.js deck. Open in a browser; works offline. `S` = speaker notes, `F` = full screen. |
| `assets/cad_viewer.html` | Self-contained 3D viewer (exploded, rotating, section cut), embedded on slide 2. Also works on its own. |
| `assets/figures/` | Chart PNGs; `numbers.txt` lists every number quoted on the slides. |
| `build.sh` | Re-exports `slides.html` from the notebook. `./build.sh --all` also regenerates figures and the viewer. |
| `build/` | Sources: `make_figures.py`, `export_cad.py` (STEP → meshes), `viewer/` (three.js viewer). |

## Slides

1. Title: team, headline numbers
2. The challenge: the air supply and what reaches the turbine
3. How an impulse turbine works: nozzle, blades, second row
4. Why a Curtis turbine
5. The device: interactive exploded CAD
6. How we adapted: two stages down to one (timeline + designed vs as-built CAD)
7. Why stage 2 came out: assembly-order deadlock animation (`assets/assembly_deadlock.html`, iframe)
8. Two-stage design vs one-stage as built (table)
9. What we built, next to the CAD (labeled photo of the three as-built pieces)
10. Built to be changed: the modular choices, with the labeled assembled photo
11. The plate: one part, three gear ratios
12. How we used Claude Code for CAD and design
13. Key design decisions, and why
14. Carbon-fibre hoop wrap
15. From air to the dyno: speed, power and gearing
16. CFD: 3D flow animation (`assets/cfd_flow.html`, iframe), mid-span Mach map, key numbers (from the `feat/cfd-slide` branch)
17. Results: predicted values shown, measured values **to fill in**

Each content slide ends with an orange `key` box: the one point to remember.

Still to fill in: dyno motor model / Kv (slide 8), measured results (slide 10).

## Editing

Fill in the blank slides: replace the `<div class="placeholder">…</div>` in the CFD / Results cell with your content, for example
`<img src="assets/figures/cfd_mach.png">`. Put images in `assets/figures/`. Then run `./build.sh`.

To present from Jupyter instead (RISE / JupyterLab slideshow), the notebook works as is. The exported `slides.html` is the reliable option: it has no internet dependency.

## CAD viewer

- The loop runs: assembled, explode along the shaft, hold, collapse, section cut. Drag to orbit (the auto-rotate pauses for 8 s), scroll to zoom.
- Buttons: pause, explode slider (double-click to return to auto), Section, As built (middle section and rotor 2 removed, outlet moved 26 mm toward the inlet), X-ray, Dyno (the organizers' dyno motor and mount, hidden by default).
- URL options for stills: `cad_viewer.html?t=9&yaw=15&section` (`t` = seconds into the 22 s loop; also `xray`, `dyno`, `asbuilt`).
- Source geometry: `../cad/curtis_blockout.step`. After a CAD change: `OCP_PYTHON=/path/to/python-with-cadquery-ocp ./build.sh --all`
  (`pip install cadquery-ocp numpy`). Part roles (explode offset, colour, spin) are matched by part name in `build/viewer/viewer.js`.
- The gears are the assembly's pitch cylinders. The separate herringbone exports don't match the assembly's module (240T at m 1.25 vs pinion at m 1).

## Where the numbers come from

- Supply and operating point: `handoff/turbine-cfd/SUPPLY_TEST_DATA.md` §5 and `DESIGN_DECISIONS.md`.
- Turbine-type chart: textbook lossless blade efficiency (nozzle at 70° from axial), with rpm at our 482 m/s ideal jet and 56 mm mean diameter.
- Carbon-fibre chart: `handoff/turbine-cfd/results/phase2_structure/stress_summary.md` (closed form, earlier 2 in rotor), re-plotted against tip speed.
- Power and torque curves: ideal two-row Curtis curve shape, scaled to a 40–60 % overall-efficiency band; 97 % gear mesh efficiency assumed.

## Build photos

`assets/photos/` holds the team's as-built photos (downscaled) and CAD viewer stills. `python3 build/make_photo_figures.py` draws the labeled figures into `assets/figures/` (callout positions are set by hand in the script).
