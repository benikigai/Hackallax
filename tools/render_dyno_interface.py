#!/usr/bin/env python3
"""Drawing: female 6-lobe pinwheel socket (end view + section) and how our gear housing bolts to the
organizer's 4-bolt adapter flange. Dimensions are PLACEHOLDERS from photos; values live in
tools/make_dyno_drive.py and get replaced from the organizer cross-section."""
import math
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "docs" / "drawings" / "dyno-interface.svg"
S = 4.0  # px per mm for the socket views
SOCK_OD, SOCK_ID, SLOT_W, SLOT_D, DEPTH, LOBES = 50.0, 36.0, 8.0, 4.5, 22.0, 6
BC, N_BOLT = 120.0, 4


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
         f'<circle cx="{cx}" cy="{cy}" r="{3.1*S:.1f}" fill="#e2e8f0" stroke="#0f172a" stroke-dasharray="3 2"/>']
    g.append(t(20, cy - r_o - 60, "A. Female 6-slot socket, end view (from the generator side)", 14, "start", w="bold"))
    g.append(f'<line x1="{cx-r_o}" y1="{cy+r_o+18}" x2="{cx+r_o}" y2="{cy+r_o+18}" stroke="#1d4ed8"/>')
    g.append(t(cx, cy + r_o + 34, f"OD {SOCK_OD:.0f}", 12, fill="#1d4ed8"))
    g.append(t(cx + r_o + 12, cy - 24, f"bore over lobe tips {SOCK_ID:.0f}", 12, "start", fill="#1d4ed8"))
    g.append(t(cx + r_o + 12, cy - 6, f"{LOBES} slots, {SLOT_W:.0f} wide x {SLOT_D} deep", 12, "start", fill="#1d4ed8"))
    g.append(t(cx + r_o + 12, cy + 12, "6 mm stub shaft hole (dashed)", 12, "start", fill="#1d4ed8"))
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
    g.append(f'<rect x="{x0-60}" y="{cy-3*S}" width="{W+base+60}" height="{6*S}" fill="#3b82f6" stroke="#0f172a"/>')
    g.append(t(x0 - 64, cy + 30, "6 mm stub, 2 x 626 in our plate", 11, "end"))
    g.append(f'<line x1="{x0+W+base}" y1="{cy+ro+16}" x2="{x0+W+base+d}" y2="{cy+ro+16}" stroke="#1d4ed8"/>')
    g.append(t(x0 + W + base + d / 2, cy + ro + 32, f"engagement {DEPTH:.0f}", 12, fill="#1d4ed8"))
    g.append(t(x0 + W + base + d + 10, cy + 4, "open end slides over their lobes", 11, "start"))
    g.append(t(x0 + W + base + d + 10, cy + 20, "(axial float centres the herringbone)", 11, "start"))
    g.append(t(x0 + 70, cy + rw + 18, "wheel shown at half scale radially", 10, fill="#64748b"))
    return "".join(g)


def bolt_on(x0, y0):
    s = 1.6; cx = x0 + 210; cy = y0 + 200
    g = [t(x0 + 300, y0, "C. Bolting our gear housing to their 4-bolt adapter flange", 14, w="bold")]
    # their adapter
    g.append(f'<circle cx="{cx}" cy="{cy}" r="{80*s}" fill="#475569" stroke="#0f172a"/>')
    g.append(f'<circle cx="{cx}" cy="{cy}" r="{57*s}" fill="#a8a29e" stroke="#0f172a"/>')
    g.append(f'<circle cx="{cx}" cy="{cy}" r="{17*s}" fill="#111827"/>')
    g.append(t(cx, cy + 4, "lobes", 10, fill="#fff"))
    for k in range(4):
        a = math.radians(45 + 90 * k)
        g.append(f'<circle cx="{cx+74.6*s*math.cos(a):.1f}" cy="{cy+74.6*s*math.sin(a):.1f}" r="{6*s}" fill="#94a3b8" stroke="#0f172a"/>')
    for k in range(N_BOLT):
        a = math.radians(90 * k)
        g.append(f'<circle cx="{cx+BC/2*s*math.cos(a):.1f}" cy="{cy+BC/2*s*math.sin(a):.1f}" r="{3*s}" fill="#eab308" stroke="#0f172a"/>')
    g.append(t(cx, cy + 80 * s + 20, "Their side (photo): grey printed adapter on the motor C-face,", 11))
    g.append(t(cx, cy + 80 * s + 36, "4 big socket-head bolts (theirs, leave alone), brass inserts (ours to use)", 11))
    # steps
    steps = ["1. Measure on the bench: insert count, bolt circle, thread (M4 or M5?), pilot diameter.",
             "2. Update FLANGE_* in tools/make_dyno_drive.py and reprint the flange plate.",
             "3. Slide the wheel socket onto their lobes first; check it turns freely.",
             "4. Offer the plate up so its pilot ring centres on their adapter recess.",
             "5. Four socket-head screws through the plate into the brass inserts, snug in a cross.",
             "6. Hand-spin from the turbine side: smooth, slight backlash, no rub.",
             "7. Burst ring + PC shield on, hose whip-tied, then air."]
    for i, st in enumerate(steps):
        g.append(t(x0 + 400, y0 + 60 + i * 26, st, 12, "start"))
    g.append(t(x0 + 400, y0 + 60 + 7 * 26 + 10, "Yellow = brass inserts we bolt to (count and circle are PLACEHOLDERS).", 11, "start", fill="#a16207"))
    g.append(t(x0 + 400, y0 + 60 + 8 * 26 + 6, "Grey = their C-face bolts (5.875 in circle on both 56C and 145TC).", 11, "start", fill="#475569"))
    return "".join(g)


def main():
    W, H = 1100, 1000
    body = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="Helvetica,Arial,sans-serif">',
            f'<rect width="{W}" height="{H}" fill="#fff"/>',
            t(W / 2, 32, "Dyno interface: female pinwheel socket and 4-bolt flange", 22, w="bold"),
            t(W / 2, 54, "PLACEHOLDER dimensions (mm) from photos. Replace from the organizer cross-section before printing.", 13, fill="#b91c1c"),
            socket_end(200, 300), socket_section(640, 300), bolt_on(20, 560), "</svg>"]
    OUT.write_text("".join(body))
    print(OUT, OUT.stat().st_size)


if __name__ == "__main__":
    main()
