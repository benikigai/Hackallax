"""Lean vector BOM explosion (side section, exploded along the shaft) -> docs/bom-explosion.svg.

Hand-built SVG so it stays small enough to upload to Notion as text.
Dims in mm from tools/make_turbine_cad.py (Rev A, 6 mm shaft, variant C).
"""
from pathlib import Path

S = 3.2          # px per mm
CX = 230         # stack centre x
OUT = Path(__file__).resolve().parents[1] / "docs" / "bom-explosion.svg"

# (item, label, qty, material, dims, thickness mm, OD mm, bore mm, colour, extra)
STACK = [
    (1, "Inlet cap", 1, "PLA", "76 OD x 31, 1/4 NPT boss", 31, 76, 0, "#94a3b8", "cap"),
    (2, "O-ring", 1, "nitrile", "2.0 cord, ~52 ID", 2, 56, 52, "#e11d48", "oring"),
    (3, "Nozzle plate", 1, "PLA", "76 x 12, 4 x 2.1 nozzles", 12, 76, 19, "#f59e0b", "brg"),
    (4, "626 bearing (front)", 1, "steel", "6 x 19 x 6", 6, 19, 6, "#cbd5e1", "bearing"),
    (5, "Ring 1 + Rotor 1", "1+1", "PLA / PLA+CF", "rotor 40 OD x 7, 24 blades @ 24 deg", 7, 76, 45, "#10b981", "rotor"),
    (6, "Redirect stator", 1, "PLA", "76 OD x 7, 20 vanes 33/25 deg", 7, 76, 6.2, "#f97316", "plate"),
    (7, "Spacer", 1, "PLA or brass", "9.5 OD x 6.2 ID x 7", 7, 9.5, 6.2, "#84cc16", "spacer"),
    (8, "Ring 2 + Rotor 2", "1+1", "PLA / PLA+CF", "rotor 40 OD x 7, 24 blades @ 54 deg", 7, 76, 45, "#059669", "rotor"),
    (9, "626 bearing (rear)", 1, "steel", "6 x 19 x 6", 6, 19, 6, "#cbd5e1", "bearing"),
    (10, "Outlet plate", 1, "PLA", "76 OD x 8, 12 vanes, 626 pocket", 8, 76, 19, "#475569", "brg"),
]
GAP = 13  # mm exploded gap


def rect(x, y, w, h, fill, extra=""):
    return f'<rect x="{x:.0f}" y="{y:.0f}" width="{w:.0f}" height="{h:.0f}" fill="{fill}" stroke="#0f172a" stroke-width="1"{extra}/>'


def text(x, y, s, size=12, anchor="start", weight="normal", fill="#0f172a"):
    return f'<text x="{x:.0f}" y="{y:.0f}" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}" fill="{fill}">{s}</text>'


def section(y, t, od, bore, col, kind):
    """Half-section pair (left and right of the axis) for one part."""
    h = t * S
    out = []
    if kind == "rotor":
        # outer ring
        out += [rect(CX - 38 * S, y, (38 - 22.5) * S, h, "#e2e8f0"), rect(CX + 22.5 * S, y, (38 - 22.5) * S, h, "#e2e8f0")]
        # rotor disc with blade band
        for sgn in (-1, 1):
            x0 = CX + sgn * 3 * S
            out.append(rect(min(x0, x0 + sgn * 10.5 * S), y, 10.5 * S, h, col))
            xb = CX + sgn * 13.5 * S
            out.append(rect(min(xb, xb + sgn * 5 * S), y + 1, 5 * S, h - 2, col, ' fill-opacity="0.55" stroke-dasharray="3 2"'))
            xs = CX + sgn * 18.5 * S
            out.append(rect(min(xs, xs + sgn * 1.5 * S), y, 1.5 * S, h, "#1f2937"))
        return out
    if kind == "bearing":
        for sgn in (-1, 1):
            x0 = CX + sgn * 3 * S
            out.append(rect(min(x0, x0 + sgn * 6.5 * S), y, 6.5 * S, h, col))
            out.append(f'<circle cx="{CX + sgn * 6.25 * S:.0f}" cy="{y + h / 2:.0f}" r="{2 * S:.0f}" fill="#64748b"/>')
        return out
    if kind == "oring":
        for sgn in (-1, 1):
            out.append(f'<circle cx="{CX + sgn * 27 * S:.0f}" cy="{y + h / 2:.0f}" r="{S * 1.1:.0f}" fill="{col}"/>')
        return out
    r_in = bore / 2
    for sgn in (-1, 1):
        x0 = CX + sgn * r_in * S
        w = (od / 2 - r_in) * S
        out.append(rect(min(x0, x0 + sgn * w), y, w, h, col))
    if kind == "cap":   # plenum cavity + NPT bore
        out.append(rect(CX - 25 * S, y + 10 * S, 50 * S, (t - 10) * S, "#ffffff"))
        out.append(rect(CX - 5.5 * S, y, 11 * S, 10 * S, "#ffffff"))
    if kind == "brg":   # blind pocket look: shaft hole smaller than pocket
        out.append(rect(CX - 4 * S, y, 8 * S, h, "#ffffff"))
    return out


def build():
    W, H = 1040, 1000
    g = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="Helvetica,Arial,sans-serif">',
         f'<rect width="{W}" height="{H}" fill="#ffffff"/>',
         text(W / 2, 34, "Air turbine Rev A: BOM explosion (6 mm shaft, variant C)", 22, "middle", "bold"),
         text(W / 2, 56, "Side section, exploded along the shaft. Air enters at the top, exits at the bottom. Units mm.", 13, "middle", fill="#475569")]
    y = 90
    ys = []
    for item, label, *_r, t, od, bore, col, kind in STACK:
        g += section(y, t, od, bore, col, kind)
        ys.append((item, y + t * S / 2))
        y += (t + GAP) * S
    y_end = y - GAP * S
    # axis + shaft (drawn separately to the left, exploded)
    g.append(f'<line x1="{CX}" y1="76" x2="{CX}" y2="{y_end + 20:.0f}" stroke="#ef4444" stroke-width="1" stroke-dasharray="10 4 2 4"/>')
    sx = CX + 62 * S
    g.append(rect(sx - 3 * S, 300, 6 * S, 60 * S, "#2563eb"))
    g.append(text(sx, 290, "11", 13, "middle", "bold"))
    # bolts
    bx = CX + 49 * S
    g.append(rect(bx - 2 * S, 120, 4 * S, 65 * S, "#334155"))
    g.append(rect(bx - 3.5 * S, 108, 7 * S, 4 * S, "#334155"))
    g.append(text(bx, 100, "12", 13, "middle", "bold"))
    # balloons
    for item, yc in ys:
        x1 = CX - 38 * S - 8
        g.append(f'<line x1="{x1:.0f}" y1="{yc:.0f}" x2="{x1 - 38:.0f}" y2="{yc:.0f}" stroke="#64748b"/>')
        g.append(f'<circle cx="{x1 - 50:.0f}" cy="{yc:.0f}" r="12" fill="#ffffff"/>')
        g.append(text(x1 - 50, yc + 4, item, 12, "middle", "bold"))
    # gearbox sketch
    gy = y_end + 50
    g.append(text(40, gy, "Gearbox (on the spin / gear stand), 22.5:1 to a 2000 rpm generator", 14, weight="bold"))
    def gear(cx, cy, d, col, n):
        return [f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="{d / 2 * 1.6:.0f}" fill="{col}" stroke="#0f172a"/>',
                f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="{3 * 1.6:.0f}" fill="#ffffff" stroke="#0f172a"/>',
                text(cx, cy - d / 2 * 1.6 - 6, n, 12, "middle", "bold")]
    cy = gy + 85
    g += gear(70, cy, 14, "#a78bfa", "13a")
    g += gear(70 + 36 * 1.6, cy, 62, "#7c3aed", "14")
    g.append(text(70 + 18 * 1.6, cy + 70, "Stage 1: 5:1", 12, "middle", "bold"))
    x2 = 330
    g += gear(x2, cy, 14, "#a78bfa", "13b")
    g += gear(x2 + 33 * 1.6, cy, 56, "#6d28d9", "15")
    g.append(text(x2 + 16 * 1.6, cy + 70, "Stage 2: 4.5:1", 12, "middle", "bold"))
    g.append(text(40, cy + 92, "13a sits on the turbine shaft. 13b shares a shaft with 14. 15 drives the generator.", 12, fill="#475569"))
    # BOM table
    rows = [(i, l, q, m, d) for i, l, q, m, d, *_ in STACK] + [
        (11, "Shaft", "1+2", "steel rod", "6 x 60; gear shafts 6 x 40"),
        (12, "M4 x 65 bolts", 4, "steel", "+ nuts, washers, wave washers"),
        (13, "Pinion 12T", 2, "PETG/PLA", "m1 herringbone, 14 OD x 8, 6 bore"),
        (14, "Wheel 60T", 1, "PLA", "62 OD x 8, 6 bore (stage 1, 5:1)"),
        (15, "Wheel 54T", 1, "PLA", "56 OD x 8, 6 bore (stage 2, 4.5:1)"),
        (16, "Spin / gear stand", "1-2", "PLA", "150 x 70 x 60, 2 x 626 pockets"),
        (17, "626 bearings (gearbox)", 4, "steel", "6 x 19 x 6"),
    ]
    tx, ty = 510, 90
    cols = [(0, "#"), (26, "Part"), (180, "Qty"), (218, "Material"), (316, "Key dims")]
    g.append(rect(tx - 6, ty - 18, 524, 26, "#0f172a"))
    for dx, h in cols:
        g.append(text(tx + dx, ty, h, 12, weight="bold", fill="#ffffff"))
    for k, (i, l, q, m, d) in enumerate(rows):
        yy = ty + 26 + k * 24
        if k % 2 == 0:
            g.append(f'<rect x="{tx - 6}" y="{yy - 16}" width="524" height="24" fill="#f1f5f9" style="stroke:none"/>')
        for (dx, _), v in zip(cols, (i, l, q, m, d)):
            g.append(text(tx + dx, yy, v, 11 if dx == 316 else 12, weight="bold" if dx == 0 else "normal"))
    ny = ty + 26 + len(rows) * 24 + 20
    for k, line in enumerate([
        "Printed parts: about 14 (plus 4 spare rotors). Bought: 6 bearings, 3 rods, 4 bolt sets, 1 O-ring.",
        "Stack is clamped by the 4 bolts; only the cap / nozzle-plate joint sees pressure (O-ring).",
        "Both bearings sit in blind pockets, so there is no shaft seal on the pressure side.",
        "Rotors: 100% infill, ream bore to light press on 6 mm, CA, then CF wrap to ~43 OD.",
        "Rotor-to-ring radial clearance ~1 mm; spacer sets 0.1 mm end play.",
    ]):
        g.append(text(tx, ny + k * 20, "- " + line, 12, fill="#334155"))
    g.append("</svg>")
    svg = "".join(g)
    # strip defaults so the file stays small (style block supplies them)
    for a in (' text-anchor="start"', ' font-weight="normal"', ' fill="#0f172a"', ' stroke="#0f172a" stroke-width="1"', ' font-size="12"'):
        svg = svg.replace(a, "")
    svg = svg.replace('font-family="Helvetica,Arial,sans-serif">',
                      'font-family="Helvetica,Arial,sans-serif" font-size="12" fill="#0f172a">'
                      '<style>rect,circle{stroke:#0f172a;stroke-width:1}</style>', 1)
    OUT.write_text(svg)
    print(OUT, len(svg))


if __name__ == "__main__":
    build()
