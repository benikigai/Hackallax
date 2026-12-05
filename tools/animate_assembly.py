#!/usr/bin/env python3
"""Assembly + airflow animation from the real CAD (about 42 s at 10 fps).

Parts fly in one at a time in build order, each with a caption on what it does, then the housing
cuts open, air particles trace the flow path and the rotors and gears turn down to the generator.
Writes docs/turbine-assembly.mp4 and docs/turbine-assembly.gif (frames go to /tmp/turbine-anim).
"""
import math
import subprocess
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import trimesh

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import render_system as R  # noqa: E402  (builds the part meshes in system position)

P, S = R.P, R.S
FPS = 10
FRAMES = Path("/tmp/turbine-anim")
UP, DOWN, LEFT, BACK, SIDE = (130, 0, 0), (-130, 0, 0), (0, 0, -230), (0, 0, 160), (0, -170, 0)
STEPS = [
    (["mount"], DOWN, "Bench mount", "Holds turbine, gearbox and generator in line. C-clamps to the bench."),
    (["cap"], LEFT, "Inlet cap", "Takes the 110 psi hose on a 1/4 NPT thread. Its plenum spreads the air evenly."),
    (["nozzle", "brg-f"], LEFT, "Nozzle plate", "Turns plenum pressure (~55 psi) into 4 near-sonic jets. Holds the front bearing."),
    (["shaft", "rotor-1", "ring-1"], LEFT, "Rotor 1", "24 buckets catch the jets and reverse them. Most of the push happens here."),
    (["stator", "spacer"], LEFT, "Redirect stator", "Fixed vanes turn the leftover swirl back around for a second hit."),
    (["rotor-2", "ring-2"], LEFT, "Rotor 2", "Takes that second hit on the same shaft: more power at a safer speed."),
    (["outlet", "brg-r"], LEFT, "Outlet plate", "Straightens the exhaust and holds the rear bearing."),
    (["bolts"], LEFT, "4 x M4 rods", "Clamp the whole stack together and onto the mount flange."),
    (["pin-a", "w60", "pin-b", "w54", "shaft-i", "shaft-o", "brg-g"], UP, "Gearbox 22.5:1",
     "Two herringbone stages take ~45,000 rpm down to ~2,000 rpm for the generator."),
    (["coupler", "gen"], BACK, "Generator", "Turns shaft power into the watts the judges measure."),
    (["ring", "shield"], UP, "Burst ring + shield", "4 in steel pipe ring and a polycarbonate sheet contain a failure."),
    (["fitting", "hose"], LEFT, "Air hookup", "Hose plug threads into the cap with PTFE tape. Hose is zip-tied to the mount."),
]
SHIELD_FROM = SIDE
FLY, HOLD = 15, 11
N_INTRO, N_CUT, N_END = 14, 100, 18
CUT_SET = {"ring", "cap", "nozzle", "ring-1", "stator", "ring-2", "outlet", "mount"}
SPIN = {"shaft": (0, 0, 1.0), "rotor-1": (0, 0, 1.0), "rotor-2": (0, 0, 1.0), "spacer": (0, 0, 1.0), "pin-a": (0, 0, 1.0),
        "w60": (0, S["Y_INT"], -12 / 60), "pin-b": (0, S["Y_INT"], -12 / 60), "shaft-i": (0, S["Y_INT"], -12 / 60),
        "w54": (0, S["Y_OUT"], 12 / 60 * 12 / 54), "shaft-o": (0, S["Y_OUT"], 12 / 60 * 12 / 54),
        "coupler": (0, S["Y_OUT"], 12 / 60 * 12 / 54)}
DEG_PER_FRAME = 7.0


def ease(t):
    t = min(max(t, 0.0), 1.0)
    return 1 - (1 - t) ** 3


def flow_paths():
    """Air path in the cut plane (y ~ +1 mm), above and below the axis: (x up, z axial)."""
    pts = [(0, -150), (0, -40), (14, -22), (16, -2), (16, 3), (16, 10), (16, 17), (16, 25), (18, 33), (60, 35)]
    paths = []
    for sgn in (1, -1):
        p = np.array([(sgn * x, 1.5, z) for x, z in pts], float)
        seg = np.linalg.norm(np.diff(p, axis=0), axis=1)
        paths.append((p, np.concatenate([[0], np.cumsum(seg)])))
    return paths


PATHS = flow_paths()


def along(path, s):
    p, cum = path
    s = s % cum[-1]
    i = min(np.searchsorted(cum, s) - 1, len(p) - 2)
    i = max(i, 0)
    f = (s - cum[i]) / (cum[i + 1] - cum[i])
    return p[i] + f * (p[i + 1] - p[i])


def spun(name, ang):
    m = P[name][0]
    if name not in SPIN or ang == 0:
        return m
    x, y, k = SPIN[name]
    T = trimesh.transformations.rotation_matrix(math.radians(ang * k), [0, 0, 1], [x, y, 0])
    m = m.copy(); m.apply_transform(T)
    return m


def timeline():
    """List of frame specs."""
    fr = []
    for i in range(N_INTRO):
        fr.append(("intro", i))
    for si in range(len(STEPS)):
        for i in range(FLY + HOLD):
            fr.append(("step", si, i))
    for i in range(N_CUT):
        fr.append(("cut", i))
    for i in range(N_END):
        fr.append(("end", i))
    return fr


def camera(spec):
    if spec[0] == "intro":
        return 24, -70
    if spec[0] == "step":
        f = (spec[1] * (FLY + HOLD) + spec[2]) / (len(STEPS) * (FLY + HOLD))
        return 24, -70 + 14 * f
    if spec[0] == "cut":
        f = ease(spec[1] / 25)
        return 24 - 12 * f, -56 - 24 * f
    return 12, -80


def render(args):
    idx, spec = args
    fig = plt.figure(figsize=(12.8, 7.2), dpi=100)
    ax = fig.add_axes([0, 0.06, 1, 0.86], projection="3d")
    ax.computed_zorder = False
    sc = R.Scene()
    caption, head = "", ""
    if spec[0] == "intro":
        head = "Hackallax air turbine Rev A"
        caption = "How it goes together, and what each part does"
    elif spec[0] == "step":
        si, i = spec[1], spec[2]
        for sj in range(si + 1):
            names, d, *_ = STEPS[sj]
            t = 1.0 if sj < si else ease(i / FLY)
            for nm in names:
                dd = SHIELD_FROM if nm == "shield" else d
                off = np.array(dd, float) * (1 - t)
                sc.add(P[nm][0], P[nm][1], off, alpha_grey=(sj < si))
        _, _, title, what = STEPS[si]
        head = f"{si + 1}. {title}"
        caption = what
    else:
        cut_i = spec[1] if spec[0] == "cut" else N_CUT
        ang = DEG_PER_FRAME * cut_i
        for nm, (m, c, g, lab) in P.items():
            if nm == "shield":
                continue
            sc.add(spun(nm, ang), c, cut=(nm in CUT_SET and cut_i > 6))
        if spec[0] == "cut":
            head = "Cut open: how the air does the work"
            caption = ("Hose -> plenum -> 4 nozzles -> rotor 1 -> stator turns the flow -> rotor 2 -> out the side gap.  "
                       "Shaft -> 12T/60T -> 12T/54T -> generator.")
        else:
            head = "Rev A: 6 mm shaft, 2 rotors, 22.5:1 to the generator"
            caption = "Model ceiling ~613 W peak, ~18 kJ in 30 s at 110 psi. Expect 40-60% of that on the first print."
    sc.draw(ax)
    if spec[0] in ("cut", "end"):
        k = spec[1] if spec[0] == "cut" else N_CUT
        if k > 10:
            for path in PATHS:
                p = path[0]
                ax.plot(p[:, 2], p[:, 1], p[:, 0], color="#0ea5e9", lw=1.0, alpha=0.5, zorder=40)
                L = path[1][-1]
                for j in range(14):
                    s = (j / 14) * L + k * 9.0
                    q = along(path, s)
                    ax.scatter([q[2]], [q[1]], [q[0]], s=26, color="#0284c7", edgecolors="white", linewidths=0.6, zorder=41)
    elev, azim = camera(spec)
    R.setup(ax, xl=(-170, 215), yl=(-80, 110), zl=(-75, 70), elev=elev, azim=azim, zoom=1.32)
    fig.text(0.03, 0.95, head, fontsize=20, weight="bold", va="top")
    fig.text(0.5, 0.035, caption, fontsize=14, ha="center", va="center",
             bbox=dict(boxstyle="round,pad=0.5", fc="#f8fafc", ec="#cbd5e1"))
    fig.text(0.97, 0.95, "real CAD, not to scale in time", fontsize=9, ha="right", va="top", color="#94a3b8")
    fig.savefig(FRAMES / f"f{idx:04d}.png", facecolor="white")
    plt.close(fig)
    return idx


def main():
    FRAMES.mkdir(exist_ok=True)
    for f in FRAMES.glob("*.png"):
        f.unlink()
    specs = list(enumerate(timeline()))
    with Pool(4) as pool:
        for n in pool.imap_unordered(render, specs, chunksize=4):
            if n % 50 == 0:
                print("frame", n, flush=True)
    mp4 = ROOT / "docs" / "turbine-assembly.mp4"
    gif = ROOT / "docs" / "turbine-assembly.gif"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", str(FRAMES / "f%04d.png"),
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "23", "-movflags", "+faststart", str(mp4)], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", str(FRAMES / "f%04d.png"),
                    "-vf", "fps=8,scale=800:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=96[p];[b][p]paletteuse=dither=bayer:bayer_scale=4",
                    str(gif)], check=True)
    print(len(specs), "frames", len(specs) / FPS, "s", mp4.stat().st_size // 1024, "KB mp4", gif.stat().st_size // 1024, "KB gif")


if __name__ == "__main__":
    main()
