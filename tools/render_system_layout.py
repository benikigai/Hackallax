#!/usr/bin/env python3
"""Lean vector layout of the whole rig: air hookup chain + side and plan views of the bench mount.
Writes docs/system-layout.svg (kept small so it uploads to Notion as text). Units mm, from system.json."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
S = json.loads((ROOT / "cad" / "turbine" / "system.json").read_text())
K = 1.9                 # px per mm
Z0 = -160               # leftmost z shown
X_ORG = 120             # svg x of z = Z0
out = []


def sx(z):
    return X_ORG + (z - Z0) * K


def r(z0, z1, a0, a1, cy, fill, extra=""):
    """rectangle spanning axis z0..z1 and cross-axis a0..a1 (mm), cross-axis up = negative svg y."""
    x, w = sx(z0), (z1 - z0) * K
    y, h = cy - a1 * K, (a1 - a0) * K
    out.append(f'<rect x="{x:.0f}" y="{y:.0f}" width="{w:.0f}" height="{h:.0f}" fill="{fill}"{extra}/>')


def t(x, y, s, size=12, anchor="start", bold=False, fill=None):
    a = f' text-anchor="{anchor}"' if anchor != "start" else ""
    b = ' font-weight="bold"' if bold else ""
    f = f' fill="{fill}"' if fill else ""
    sz = f' font-size="{size}"' if size != 12 else ""
    out.append(f'<text x="{x:.0f}" y="{y:.0f}"{sz}{a}{b}{f}>{s}</text>')


def line(x1, y1, x2, y2, col="#0f172a", extra=""):
    out.append(f'<line x1="{x1:.0f}" y1="{y1:.0f}" x2="{x2:.0f}" y2="{y2:.0f}" stroke="{col}"{extra}/>')


W, H = 1060, 1010
out.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
           'font-family="Helvetica,Arial,sans-serif" font-size="12" fill="#0f172a">'
           '<style>rect{stroke:#0f172a;stroke-width:1}</style><rect width="100%" height="100%" fill="#fff" style="stroke:none"/>'
           '<defs><marker id="a" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0 0L8 4L0 8z" fill="#0f172a"/></marker></defs>')
t(W / 2, 32, "Air turbine Rev A: air hookup and bench mount", 22, "middle", True)

# ---- air chain
chain = [("Compressor", "organizer DeWalt 15 gal", "#e2e8f0"), ("Regulator", "set 110 psig (theirs)", "#e2e8f0"),
         ("25 ft hose", "1/4 in ID PU (theirs)", "#e2e8f0"), ("Hose coupler", "theirs: confirm type", "#fde68a"),
         ("Plug + nipple", "1/4 NPT male, PTFE x3", "#fed7aa"), ("Inlet cap", "female 1/4-18 NPT", "#cbd5e1")]
bx, by, bw, bh, gap = 30, 62, 148, 54, 22
for i, (a, b, c) in enumerate(chain):
    x = bx + i * (bw + gap)
    out.append(f'<rect x="{x}" y="{by}" width="{bw}" height="{bh}" rx="6" fill="{c}"/>')
    t(x + bw / 2, by + 22, a, 13, "middle", True)
    t(x + bw / 2, by + 41, b, 11, "middle")
    if i < len(chain) - 1:
        line(x + bw + 2, by + bh / 2, x + bw + gap - 2, by + bh / 2, extra=' marker-end="url(#a)"')
t(30, 140, "Theirs = organizer test stand. Ours = bring a plug that matches their coupler, already threaded into a short 1/4 NPT nipple. "
  "Hand-tight + 1.5 turns into the printed cap; never over-torque PLA.", 11, fill="#475569")
t(30, 157, "Zip-tie the hose to the anchor on the mount (whip restraint). Optional M5 tap on the cap for a plenum gauge. "
  "Air leaves radially through the 12 mm gap behind the outlet plate.", 11, fill="#475569")

# ---- side view
cy = 390
t(30, 200, "Side view (operator side, guard removed). Mount 234 long x 180 wide x 115 tall", 15, bold=True)
base_col, pr = "#cbd5e1", "#e2e8f0"
r(-75, S["Z_GEN"][1] + 8, -70, -62, cy, base_col)
r(-34, -26, -62, -38, cy, base_col)                                    # cap cradle
for z0 in (S["Z_PIPE0"] + 2, S["Z_PIPE0"] + 40):
    r(z0, z0 + 8, -62, -57, cy, base_col)                              # ring saddles
r(-75, -63, -62, -44, cy, base_col)                                    # hose anchor
r(S["Z_PIPE0"], S["Z_PIPE0"] + 50, -57, 57, cy, "#d1d5db", ' fill-opacity="0.45" stroke-dasharray="5 3"')
r(-37.5, -6.5, -38, 38, cy, "#94a3b8"); r(-12.5, -0.5, -38, 38, cy, "#f59e0b")
r(-0.5, 6.5, -38, 38, cy, pr); r(6.5, 13.5, -38, 38, cy, "#f97316"); r(13.5, 20.5, -38, 38, cy, pr); r(20.5, 28.5, -38, 38, cy, "#475569")
for a in (-23.3, 23.3):
    r(28.5, 40.5, a - 5.5, a + 5.5, cy, base_col)
r(S["Z_FL"][0], S["Z_FL"][1], -62, 45, cy, base_col)
r(S["Z_RP"][0], S["Z_RP"][1], -62, 22, cy, base_col)
r(S["Z_GP"][0], S["Z_GP"][1], -62, 18, cy, base_col)
r(S["Z_GEN"][0], S["Z_GEN"][1], -62, 30, cy, base_col)
r(S["Z_G1"], S["Z_G1"] + 8, -31, 31, cy, "#7c3aed", ' fill-opacity="0.35"')
r(S["Z_G2"], S["Z_G2"] + 8, -28, 28, cy, "#6d28d9", ' fill-opacity="0.35"')
r(S["Z_G1"], S["Z_G1"] + 8, -7, 7, cy, "#a78bfa")
st, so = S["shafts"]["turbine"], S["shafts"]["output"]
r(st[0], st[1], -3, 3, cy, "#3b82f6"); r(so[0], so[1], -3, 3, cy, "#3b82f6", ' fill-opacity="0.6"')
r(so[1] - 10, so[1] + 15, -9.5, 9.5, cy, "#fbbf24")
r(S["Z_GEN"][1], S["Z_GEN"][1] + 45, -18, 18, cy, "#1f2937")
r(-62, -34, -6.5, 6.5, cy, "#d97706"); r(-54, -46, -8.5, 8.5, cy, "#d97706")
r(-160, -62, -6, 6, cy, "#dc2626")
line(sx(-160), cy, sx(S["Z_GEN"][1] + 50), cy, "#ef4444", ' stroke-dasharray="10 4 2 4"')
for z, lab, dy in ((-24, "inlet cap", -125), (-6, "nozzle plate", -105), (12, "rotors + stator", -150), (44.5, "turbine flange", -125),
                   (55, "13a / 60T", -85), (76, "rear gear plate", -105), (65, "54T", 80), (108, "bearing plate", -125),
                   (132, "coupler", -45), (172, "generator (TBD)", -60), (-110, "hose", -22), (-48, "NPT plug", 30),
                   (-69, "whip anchor", 118), (7, "steel burst ring", 126), (34.5, "standoffs: exhaust exits here", 146)):
    t(sx(z), cy + dy, lab, 11, "middle")
# dims
line(sx(-75) - 30, cy, sx(-75) - 30, cy + 70 * K, "#1d4ed8"); t(sx(-75) - 36, cy + 70, "CL 70", 11, "end", fill="#1d4ed8")
yd = cy + 70 * K + 50


# ---- plan view
cy2 = 735
t(30, 600, "Plan view (from above)", 15, bold=True)
def rp(z0, z1, y0, y1, fill, extra=""):
    r(z0, z1, -y1, -y0, cy2, fill, extra)            # +Y (gear side) drawn downward
rp(-75, S["Z_GEN"][1] + 8, -75, 105, "#f1f5f9")
rp(-60, 60, -67.7, -64.3, "#bae6fd")
rp(S["Z_PIPE0"], S["Z_PIPE0"] + 50, -57, 57, "#d1d5db", ' fill-opacity="0.45" stroke-dasharray="5 3"')
rp(-37.5, 28.5, -38, 38, "#94a3b8")
rp(S["Z_FL"][0], S["Z_FL"][1], -48, 56, base_col)
rp(S["Z_RP"][0], S["Z_RP"][1], 18, 85, base_col)
rp(S["Z_GP"][0], S["Z_GP"][1], 51, 87, base_col)
rp(S["Z_GEN"][0], S["Z_GEN"][1], 39, 99, base_col)
rp(S["Z_G1"], S["Z_G1"] + 8, 5, 67, "#7c3aed", ' fill-opacity="0.45"'); rp(S["Z_G1"], S["Z_G1"] + 8, -7, 7, "#a78bfa")
rp(S["Z_G2"], S["Z_G2"] + 8, 41, 97, "#6d28d9", ' fill-opacity="0.45"'); rp(S["Z_G2"], S["Z_G2"] + 8, 29, 43, "#a78bfa")
for (a, b), y in ((st, 0), (S["shafts"]["intermediate"], 36), (so, 69)):
    rp(a, b, y - 3, y + 3, "#3b82f6")
rp(so[1] - 10, so[1] + 15, 59.5, 78.5, "#fbbf24"); rp(S["Z_GEN"][1], S["Z_GEN"][1] + 45, 51, 87, "#1f2937")
rp(-62, -34, -6.5, 6.5, "#d97706"); rp(-160, -62, -6, 6, "#dc2626")
for z, y in ((-62, -62), (-62, 92), (S["Z_GEN"][1] - 4, -62), (S["Z_GEN"][1] - 4, 92)):
    rp(z - 10, z + 10, y - 3.5, y + 3.5, "#ffffff")
for z, yv, lab in ((-62, -80, "C-clamp slots (x4)"), (0, -72, "3 mm PC shield rail, operator side"), (S["Z_G1"] - 14, 50, "60T"),
                   (S["Z_G2"] + 22, 100, "54T"), (222, 70, "generator"), (-100, 10, "air in")):
    t(sx(z), cy2 + yv * K, lab, 11, "middle")
t(sx(-75), cy2 + 118 * K, "shaft centres: turbine 0, middle +36, output +69 (sideways)", 11)
out.append("</svg>")
svg = "".join(out)
(ROOT / "docs" / "system-layout.svg").write_text(svg)
print(len(svg))
