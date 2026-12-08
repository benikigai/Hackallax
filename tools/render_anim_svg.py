#!/usr/bin/env python3
"""Animated (SMIL) plan-section SVG of the Rev A turbine for Notion.

Notion only takes images from this cloud container as SVG text, so this is the
lean stand-in for docs/turbine-assembly.mp4: parts slide in one at a time with
a caption, then air dots run inlet -> nozzles -> rotor 1 -> stator -> rotor 2
-> exhaust while the gear train lights up. Geometry is the system layout
(plan view: Z = air flow, left to right; Y = gear train direction, down).
"""
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "docs" / "turbine-assembly-anim.svg"
W, H = 900, 560
S = 2.2                      # px per mm
Z0, Y0 = -150, -78           # mm at the drawing origin
OX, OY = 40, 70              # px offset of the drawing


def zx(z):
    return OX + (z - Z0) * S


def yy(y):
    return OY + (y - Y0) * S


def rect(z0, z1, y0, y1, fill, stroke="#333", extra=""):
    x, y = zx(z0), yy(y0)
    return (f'<rect x="{x:.1f}" y="{y:.1f}" width="{(z1 - z0) * S:.1f}" '
            f'height="{(y1 - y0) * S:.1f}" fill="{fill}" stroke="{stroke}" '
            f'{extra}/>')


# (title, caption, fly (dz, dy) in mm, shapes)
STEPS = [
    ("Bench mount", "One printed base holds everything on one centre line and clamps to the bench.",
     (0, 60), [rect(-75, 159, -75, 105, "#eceff3", "#9aa3ad"),
               rect(40.5, 48.5, -40, 80, "#c9ced6"), rect(72, 80, -20, 90, "#c9ced6"),
               rect(105, 111, 50, 90, "#c9ced6"), rect(145, 151, 45, 95, "#c9ced6")]),
    ("Inlet cap", "Takes the hose on a 1/4 NPT thread and spreads the air into a plenum.",
     (-60, 0), [rect(-37.5, -12.5, -38, 38, "#9aa3ad")]),
    ("Nozzle plate", "Four 2.1 mm nozzles turn ~55 psi plenum air into fast angled jets.",
     (-60, 0), [rect(-12.5, -0.5, -38, 38, "#e8833a")]),
    ("Rotor 1", "First row of blades: the jets push on them and spin the 6 mm shaft.",
     (0, -60), [rect(-0.5, 6.5, -20, 20, "#2a9d8f"), rect(-0.5, 6.5, -38, -20, "#cfd5dc"),
                rect(-0.5, 6.5, 20, 38, "#cfd5dc")]),
    ("Stator", "Fixed vanes turn the leftover swirl back so rotor 2 can use it.",
     (0, -60), [rect(6.5, 13.5, -38, 38, "#e8833a")]),
    ("Rotor 2", "Second blade row picks up the energy rotor 1 left behind.",
     (0, -60), [rect(13.5, 20.5, -20, 20, "#2a9d8f"), rect(13.5, 20.5, -38, -20, "#cfd5dc"),
                rect(13.5, 20.5, 20, 38, "#cfd5dc")]),
    ("Outlet + bearings", "Exhaust plate and two 626 bearings carry the shaft; air leaves sideways.",
     (60, 0), [rect(20.5, 28.5, -38, 38, "#9aa3ad"), rect(-6.5, -0.5, -9.5, 9.5, "#555"),
               rect(20.5, 26.5, -9.5, 9.5, "#555"), rect(-6.2, 59, -3, 3, "#4a6fd1")]),
    ("Tie rods", "Four M4 rods clamp the whole stack to the mount flange.",
     (-60, 0), [rect(-39, 50.5, -27, -24, "#444"), rect(-39, 50.5, 24, 27, "#444")]),
    ("Gearbox", "12/60 then 12/54 herringbone gears: 22.5:1 down to generator speed.",
     (0, 60), [rect(51, 59, -7, 7, "#7b3fc4"), rect(51, 59, 5, 67, "#9b6bd8"),
               rect(61, 69, 29, 43, "#7b3fc4"), rect(61, 69, 41, 97, "#9b6bd8"),
               rect(42.5, 78, 33, 39, "#4a6fd1"), rect(60.5, 133, 66, 72, "#4a6fd1")]),
    ("Generator", "Coupled to the output shaft; this is where we measure electrical power.",
     (60, 0), [rect(123, 136, 62, 76, "#e9b949"), rect(136, 196, 51, 87, "#222")]),
    ("Burst ring + shield", "4 in steel pipe ring around the rotors and a polycarbonate sheet. Never spin without them.",
     (0, -60), [rect(-18, 32, -57, -51, "#6b7480"), rect(-18, 32, 51, 57, "#6b7480"),
                rect(-60, 60, -67.5, -64.5, "#8fd3ff")]),
    ("Air hookup", "Compressor, regulator at 110 psi, 25 ft hose, quick-connect, 1/4 NPT nipple with PTFE.",
     (-60, 0), [rect(-62, -34, -8.5, 8.5, "#e9b949"), rect(-150, -62, -6.5, 6.5, "#c0392b")]),
]

STEP_T = 1.6        # s per part
FLOW_T = 9.0        # s of airflow at the end
T = round(len(STEPS) * STEP_T + FLOW_T, 1)


def kt(t):
    return f"{min(max(t / T, 0), 1):.4f}"


def group(i, fly, shapes):
    t0, t1 = i * STEP_T, i * STEP_T + 0.9
    dx, dy = fly[0] * S, fly[1] * S
    k = f"0;{kt(t0)};{kt(t1)};1"
    return (f'<g opacity="0">'
            f'<animate attributeName="opacity" values="0;0;1;1" keyTimes="{k}" dur="{T}s" repeatCount="indefinite"/>'
            f'<animateTransform attributeName="transform" type="translate" '
            f'values="{dx:.0f},{dy:.0f};{dx:.0f},{dy:.0f};0,0;0,0" keyTimes="{k}" dur="{T}s" repeatCount="indefinite"/>'
            + "".join(shapes) + "</g>")


def caption(i, title, text, last=False):
    t0 = i * STEP_T + 0.2
    t1 = (i + 1) * STEP_T if not last else T - 0.3
    k = f"0;{kt(t0)};{kt(t0 + 0.2)};{kt(t1 - 0.15)};{kt(t1)};1"
    return (f'<g opacity="0"><animate attributeName="opacity" values="0;0;1;1;0;0" keyTimes="{k}" '
            f'dur="{T}s" repeatCount="indefinite"/>'
            f'<text x="{W / 2}" y="{H - 52}" text-anchor="middle" font-size="20" font-weight="700">'
            f'{i + 1 if not last else ""}{". " if not last else ""}{title}</text>'
            f'<text x="{W / 2}" y="{H - 26}" text-anchor="middle" font-size="15" fill="#444">{text}</text></g>')


def flow():
    t0 = len(STEPS) * STEP_T
    # air path in plan: along the hose, through cap/nozzles, rotor 1, stator, rotor 2, out sideways
    pts = [(-150, 0), (-34, 0), (-20, 0), (-12, 14), (-1, 14), (3, 14), (10, 14),
           (17, 14), (24, 14), (34, 30), (36, 48)]
    d = "M " + " L ".join(f"{zx(z):.1f},{yy(y):.1f}" for z, y in pts)
    pts2 = [(p[0], -p[1]) for p in pts]
    d2 = "M " + " L ".join(f"{zx(z):.1f},{yy(y):.1f}" for z, y in pts2)
    show = f"0;{kt(t0)};{kt(t0 + 0.3)};{kt(T - 0.3)};1"
    out = [f'<g opacity="0"><animate attributeName="opacity" values="0;0;1;1;0" keyTimes="{show}" '
           f'dur="{T}s" repeatCount="indefinite"/>']
    out.append(f'<path id="fa" d="{d}" fill="none"/><path id="fb" d="{d2}" fill="none"/>')
    for pid in ("fa", "fb"):
        for j in range(6):
            out.append(f'<circle r="3" fill="#1e88e5"><animateMotion dur="1.8s" begin="{j * 0.3:.1f}s" '
                       f'repeatCount="indefinite"><mpath href="#{pid}"/></animateMotion></circle>')
    # spinning hints: dashed rings on the gear faces
    for (z0, z1, y0, y1, dur) in [(51, 59, 5, 67, "1.2s"), (61, 69, 41, 97, "3s"), (-0.5, 20.5, -20, 20, "0.3s")]:
        x, y = zx(z0), yy(y0)
        out.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{(z1 - z0) * S:.1f}" height="{(y1 - y0) * S:.1f}" '
                   f'fill="none" stroke="#fff" stroke-width="2" stroke-dasharray="4 6">'
                   f'<animate attributeName="stroke-dashoffset" values="0;20" dur="{dur}" repeatCount="indefinite"/></rect>')
    out.append("</g>")
    return "".join(out)


def main():
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
             f'font-family="Helvetica,Arial,sans-serif">',
             f'<style>rect{{stroke-width:1}}</style><rect width="{W}" height="{H}" fill="#fff" style="stroke:none"/>',
             '<text x="24" y="34" font-size="22" font-weight="700">Turbine Rev A: how it goes together</text>',
             '<text x="24" y="56" font-size="13" fill="#666">Plan section from the CAD. Air flows left to right; gears step down toward the generator.</text>']
    for i, (title, text, fly, shapes) in enumerate(STEPS):
        parts.append(group(i, fly, shapes))
    parts.append(flow())
    for i, (title, text, fly, shapes) in enumerate(STEPS):
        parts.append(caption(i, title, text))
    parts.append(caption(len(STEPS), "Running: inlet, nozzles, rotor 1, stator, rotor 2, out",
                         "Air expands through two blade rows; the shaft drives 22.5:1 gears to the generator.",
                         last=True).replace(f'dur="{T}s"', f'dur="{T}s"', 1))
    parts.append("</svg>")
    svg = "\n".join(parts)
    # last caption keyTimes start at the flow phase
    OUT.write_text(svg)
    print(OUT, len(svg.encode()), "bytes", f"{T:.1f} s loop")


if __name__ == "__main__":
    main()
