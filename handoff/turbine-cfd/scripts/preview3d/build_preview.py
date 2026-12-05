#!/usr/bin/env python3
"""Read 2D blade outlines from ../geometry/out and write geometry.json."""
import csv, json, pathlib
here = pathlib.Path(__file__).parent
src = here.parent / "geometry" / "out"
design = json.loads((src / "design.json").read_text())
rows = [("nozzle", "Inlet nozzle", "#3b6ea5"),
        ("rotor", "Rotor", "#e08a2c"),
        ("outlet_stator", "Outlet stator", "#4a9a5a")]
out = {"radii": {"hub": 20.4, "mean": 22.9, "tip": 25.4}, "rows": []}
for key, label, colour in rows:
    with open(src / f"{key}.csv") as f:
        pts = [[float(r["x_mm"]), float(r["y_mm"])] for r in csv.DictReader(f)]
    if pts[0] == pts[-1]:
        pts.pop()
    out["rows"].append({"name": label, "count": design["n_blades"][key],
                        "pitch_mm": design["pitch_mm"][key], "colour": colour,
                        "outline": [[round(x, 4), round(y, 4)] for x, y in pts]})
(here / "geometry.json").write_text(json.dumps(out, separators=(",", ":")))
