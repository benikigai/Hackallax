#!/usr/bin/env python3
"""Drawing: female 6-lobe pinwheel socket (end view + section) and how our gear housing bolts to the
organizer's motor mount face. Numbers from the organizer doc "Hackallax Challenge Specs" and
Spline Geometry.step; keep them in step with tools/make_dyno_drive.py."""
import math
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "docs" / "drawings" / "dyno-interface.svg"
S = 4.0  # px per mm for the socket views
SOCK_OD, SOCK_ID, SLOT_W, SLOT_D, DEPTH, LOBES = 44.0, 28.5, 7.5, 2.0, 32.0, 6
BC, N_BOLT, FACE_D = 130.0, 4, 150.0


def t(x, y, s, size=12, anchor="middle", w="normal", fill="#0f172a"):
    return f'<text x="{x:.0f}" y="{y:.0f}" font-size="{size}" text-anchor="{anchor}" font-weight="{w}" fill="{fill}">{s}</text>'


def socket_end(cx, cy):
    r_o, r_i, r_s = SOCK_OD / 2 * S, SOCK_ID / 2 * S, (SOCK_ID / 2 + SLOT_D) * S
    pts = []
    for k in range(LOBES * 2):
        pass
    # inner profile: circle r_i with 6 rectangular slots out to r_s
    path = []
    half = math.degrees(math.asin(SLOT_W / 2 / (SOCK_ID / 2)))
    for k in range(LOBES):
        a0 = 360 / LOBES * k
        for a, r in [(a0 - half, r_i), (a0 - half, None), (a0 + half, None), (a0 + half, r_i)]:
            ar = math.radians(a)
            if r is None:  # slot corner: keep slot walls parallel
                sx = r_s
                side = -1 if a < a0 else 1
                x = cx + sx * math.cos(math.radians(a0)) - side * SLOT_W / 2 * S * math.sin(math.radians(a0))
                y = cy + sx * math.sin(math.radians(a0)) + side * SLOT_W / 2 * S * math.cos(math.radians(a0))
            else:
                x, y = cx + r * math.cos(ar), cy + r * math.sin(ar)
            path.append((x, y, r is not None))
    d = ""
    for i, (x, y, on_circle) in enumerate(path):
        if i == 0:
            d += f"M{x:.1f},{y:.1f} "
        elif on_circle and path[i - 1][2]:
            d += f"A{r_i:.1f},{r_i:.1f} 0 0 1 {x:.1f},{y:.1f} "
        else:
            d += f"L{x:.1f},{y:.1f} "
    x0, y0, _ = path[0]
    d += f"A{r_i:.1f},{r_i:.1f} 0 0 1 {x0:.1f},{y0:.1f} Z"
    g = [f'<circle cx="{cx}" cy="{cy}" r="{r_o:.1f}" fill="#fca5a5" stroke="#0f172a"/>',
         f'<path d="{d}" fill="#fff" stroke="#0f172a"/>',
         ]
    g.append(t(20, cy - r_o - 60, "A. Female 6-slot socket, end view (from the generator side)", 14, "start", w="bold"))
    g.append(f'<line x1="{cx-r_o}" y1="{cy+r_o+18}" x2="{cx+r_o}" y2="{cy+r_o+18}" stroke="#1d4ed8"/>')
    g.append(t(cx, cy + r_o + 34, f"OD {SOCK_OD:.0f}", 12, fill="#1d4ed8"))
    g.append(t(cx + r_o + 12, cy - 24, f"bore (minor) {SOCK_ID}, slots out to 32.5", 12, "start", fill="#1d4ed8"))
    g.append(t(cx + r_o + 12, cy - 6, f"{LOBES} slots, {SLOT_W} wide, parallel sides", 12, "start", fill="#1d4ed8"))
    g.append(t(cx + r_o + 12, cy + 12, "0.25 clearance on their 32/28/7.0 hub", 12, "start", fill="#1d4ed8"))
    return "".join(g)


def socket_section(x0, cy):
    W = 10 * S; d = DEPTH * S; base = 3 * S; ro = SOCK_OD / 2 * S; ri = SOCK_ID / 2 * S; rw = 85 * S * 0.5
    g = [t(x0 - 40, cy - rw - 30, "B. Section: wheel + socket, one printed part", 14, "start", w="bold")]
    # wheel (scaled half size radially for space)
    g.append(f'<rect x="{x0}" y="{cy-rw}" width="{W}" height="{2*rw}" fill="#c4b5fd" stroke="#0f172a"/>')
    g.append(t(x0 + W + 8, cy - rw + 14, "wheel, 10 mm face", 11, "start"))
    g.append(f'<rect x="{x0+W}" y="{cy-ro}" width="{base+d}" height="{ro-ri}" fill="#fca5a5" stroke="#0f172a"/>')
    g.append(f'<rect x="{x0+W}" y="{cy+ri}" width="{base+d}" height="{ro-ri}" fill="#fca5a5" stroke="#0f172a"/>')
    g.append(f'<rect x="{x0+W}" y="{cy-ri}" width="{base}" height="{2*ri}" fill="#fca5a5" stroke="#0f172a"/>')
    g.append(t(x0 + 90, cy + rw + 36, "no shaft or bearings: the spline hub carries the wheel", 11, "start"))
    g.append(f'<line x1="{x0+W+base}" y1="{cy+ro+16}" x2="{x0+W+base+d}" y2="{cy+ro+16}" stroke="#1d4ed8"/>')
    g.append(t(x0 + W + base + d / 2, cy + ro + 32, f"socket depth {DEPTH:.0f} (hub 33 proud)", 12, fill="#1d4ed8"))
    g.append(t(x0 + W + base + d + 10, cy + 4, "open end slides over their spline hub", 11, "start"))
    g.append(t(x0 + W + base + d + 10, cy + 20, "(axial float centres the herringbone)", 11, "start"))
    g.append(t(x0 + 70, cy + rw + 18, "wheel shown at half scale radially", 10, fill="#64748b"))
    return "".join(g)


def bolt_on(x0, y0):
    s = 1.6; cx = x0 + 210; cy = y0 + 200
    g = [t(x0 + 300, y0, "C. Bolting our plate to their mount face (4 x M5 on 130 BC)", 14, w="bold")]
    # their adapter
    g.append(f'<circle cx="{cx}" cy="{cy}" r="{FACE_D/2*s}" fill="#a8a29e" stroke="#0f172a"/>')
    g.append(f'<circle cx="{cx}" cy="{cy}" r="{17*s}" fill="#111827"/>')
    g.append(t(cx, cy + 4, "hub", 10, fill="#fff"))
    for k in range(N_BOLT):
        a = math.radians(90 * k)
        g.append(f'<circle cx="{cx+BC/2*s*math.cos(a):.1f}" cy="{cy+BC/2*s*math.sin(a):.1f}" r="{3*s}" fill="#eab308" stroke="#0f172a"/>')
    g.append(t(cx, cy + 80 * s + 20, "Their side: 150 mm round mount face, spline hub centred,", 11))
    g.append(t(cx, cy + 80 * s + 36, "4 x M5 threaded inserts (6.7 mm long) on a 130 mm circle", 11))
    # steps
    steps = ["1. Confirm the 1 HP Baldor mount uses this same face (spec only shows the small motors).",
             "2. Dry-fit the printed socket on their hub: slides on, no rock, turns their shaft.",
             "3. Slide the wheel socket onto their spline hub first; check it turns freely.",
             "4. Offer the plate up flat on the mount face, pinion into mesh.",
             "5. Four M5 x 14 socket-heads through the 8 mm plate into the inserts, snug in a cross.",
             "6. Hand-spin from the turbine side: smooth, slight backlash, no rub.",
             "7. Burst ring + PC shield on, hose whip-tied, then air."]
    for i, st in enumerate(steps):
        g.append(t(x0 + 400, y0 + 60 + i * 26, st, 12, "start"))
    g.append(t(x0 + 400, y0 + 60 + 7 * 26 + 10, "Yellow = M5 inserts we bolt to. Screw must not bottom: 8 mm plate + under 6.7 mm thread.", 11, "start", fill="#a16207"))
    return "".join(g)


def main():
    W, H = 1100, 1000
    body = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="Helvetica,Arial,sans-serif">',
            f'<rect width="{W}" height="{H}" fill="#fff"/>',
            t(W / 2, 32, "Dyno interface: female spline socket and 4-bolt mount", 22, w="bold"),
            t(W / 2, 54, "Dimensions in mm, from the organizer spec doc and Spline Geometry.step (fit checked in CAD: 0.19 mm min gap).", 13, fill="#15803d"),
            socket_end(200, 300), socket_section(640, 300), bolt_on(20, 560), "</svg>"]
    OUT.write_text("".join(body))
    print(OUT, OUT.stat().st_size)


if __name__ == "__main__":
    main()
