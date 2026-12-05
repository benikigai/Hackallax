# 3D CFD viewer (n4r50 four-stage design, REJECTED architecture; kept for reference)

Static site: `index.html` + `turbine.json` (4.5 MB). Serve locally:

    cd handoff/turbine-cfd/viewer && python3 -m http.server 8000
    # open http://localhost:8000

Data comes from the coarse 3D frozen-rotor run (`results/phase3_n4r50_3d/`), exported by `scripts/candidates/n4r50/coupled3d/viewer/export.py` (+ `streamlines.py`, `vtk_export.py`). Hosted copy: https://claude.ai/artifact/LrhvKnmyFuq2M9zki4LxbJ (private, owned by the project owner).
