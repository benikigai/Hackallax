# Final presentation

Jupyter slide deck for the Parallax Hackathon final: the Curtis air turbine.

| File | What it is |
|---|---|
| `final_presentation.ipynb` | **The deck. Edit this.** One markdown cell per slide (View → Cell Toolbar → Slideshow shows slide types); speaker notes are `notes` cells. |
| `slides.html` | Exported reveal.js deck. Open in a browser; works offline. `S` = speaker notes, `F` = full screen. |
| `assets/cfd_flow.html` | Self-contained 3D CFD flow animation, embedded on slide 6 (`?noui` hides the controls). |
| `assets/cad_viewer.html` | Self-contained 3D viewer (exploded, rotating, section cut), embedded on slide 2. Also works on its own. |
| `assets/figures/` | Chart PNGs; `numbers.txt` lists every number quoted on the slides. |
| `build.sh` | Re-exports `slides.html` from the notebook. `./build.sh --all` also regenerates figures and the viewer. |
| `build/` | Sources: `make_figures.py`, `export_cad.py` (STEP → meshes), `viewer/` (three.js viewer). |

## Slides

1. Title
2. The device: interactive exploded CAD
3. Why a Curtis turbine: characteristics, and why we picked it
4. Engineering highlights: carbon-fibre hoop wrap, printed bolted stack
5. Motor selection logic and projected power
6. CFD analysis: 3D flow animation (`assets/cfd_flow.html`, iframe), mid-span Mach map (`assets/figures/cfd_mach_midspan.png`), key numbers
7. Results: **blank, to fill in**

Still to fill in: team names (slide 1), dyno motor model / Kv (slide 5).

## Editing

Fill in the blank slides: replace the `<div class="placeholder">…</div>` in the CFD / Results cell with your content, for example
`<img src="assets/figures/cfd_mach.png">`. Put images in `assets/figures/`. Then run `./build.sh`.

To present from Jupyter instead (RISE / JupyterLab slideshow), the notebook works as is. The exported `slides.html` is the reliable option: it has no internet dependency.

## CAD viewer

- The loop runs: assembled, explode along the shaft, hold, collapse, section cut. Drag to orbit (the auto-rotate pauses for 8 s), scroll to zoom.
- Buttons: pause, explode slider (double-click to return to auto), Section, X-ray, Dyno (the organizers' dyno motor and mount, hidden by default).
- URL options for stills: `cad_viewer.html?t=9&yaw=15&section` (`t` = seconds into the 22 s loop; also `xray`, `dyno`).
- Source geometry: `../cad/curtis_blockout.step`. After a CAD change: `OCP_PYTHON=/path/to/python-with-cadquery-ocp ./build.sh --all`
  (`pip install cadquery-ocp numpy`). Part roles (explode offset, colour, spin) are matched by part name in `build/viewer/viewer.js`.
- The gears are the assembly's pitch cylinders. The separate herringbone exports don't match the assembly's module (240T at m 1.25 vs pinion at m 1).

## Where the numbers come from

- Supply and operating point: `handoff/turbine-cfd/SUPPLY_TEST_DATA.md` §5 and `DESIGN_DECISIONS.md`.
- Turbine-type chart: textbook lossless blade efficiency (nozzle at 70° from axial), with rpm at our 482 m/s ideal jet and 56 mm mean diameter.
- Carbon-fibre chart: `handoff/turbine-cfd/results/phase2_structure/stress_summary.md` (closed form, earlier 2 in rotor), re-plotted against tip speed.
- Power and torque curves: ideal two-row Curtis curve shape, scaled to a 40–60 % overall-efficiency band; 97 % gear mesh efficiency assumed.
