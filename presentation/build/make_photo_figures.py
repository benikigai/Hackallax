"""Label the as-built photos against the CAD for the deck.

Usage:  python build/make_photo_figures.py      (from presentation/)
Inputs: assets/photos/*.jpg (team photos, 1600 px wide) and assets/photos/cad-*.png
        (stills of assets/cad_viewer.html, e.g. cad_viewer.html?t=9&yaw=15&asbuilt).
Writes: assets/figures/photo_parts_vs_cad.png, photo_assembled_vs_cad.png, design_evolution.png
Callout points are pixel positions in the 1600 px photos, placed by hand.
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image

BG, INK, INK2, ACC, RED = "#0b1220", "#e8edf5", "#9aa7b8", "#ff6a00", "#ff4d4d"
P = "assets/photos/"
plt.rcParams.update({"font.family": "DejaVu Sans", "text.color": INK})


def show(ax, img, title=None):
    ax.imshow(img); ax.set_axis_off()
    if title:
        ax.set_title(title, color=INK, fontsize=15, fontweight="bold", loc="left", pad=8)


def callouts(ax, pts):
    """pts: (label, (x, y) target, (x, y) text) in image pixels."""
    for label, xy, txt in pts:
        ax.annotate(label, xy=xy, xytext=txt, fontsize=11.5, color="white", fontweight="bold",
                    ha="center", va="center",
                    bbox=dict(boxstyle="round,pad=0.35", fc="#0b1220dd", ec=ACC, lw=1.4),
                    arrowprops=dict(arrowstyle="-", color=ACC, lw=1.6, shrinkA=0, shrinkB=2))
        ax.plot(*xy, "o", ms=6, mfc=ACC, mec="white", mew=1.2)


def crop(path, box):
    return Image.open(path).convert("RGB").crop(box)


def save(fig, name):
    fig.savefig(f"assets/figures/{name}", dpi=100, facecolor=BG)
    plt.close(fig)
    print("wrote", name)


# 1. Parts laid out vs the exploded as-built CAD
fig, (a, b) = plt.subplots(1, 2, figsize=(17, 6.4), gridspec_kw=dict(width_ratios=[1.75, 1]))
fig.patch.set_facecolor(BG)
show(a, Image.open(P + "parts-layout-top.jpg"), "As built: the three pieces")
callouts(a, [
    ("Outlet housing (L5+L6)", (112, 384), (190, 60)),
    ("De-swirl vanes", (240, 276), (470, 120)),
    ("626 bearing, 6 mm bore", (298, 370), (330, 650)),
    ("Clamp flange + M3 screws", (772, 328), (700, 150)),
    ("Rotor, PLA (Rotor 1 file)", (864, 312), (960, 70)),
    ("Carbon-fibre hoop band", (896, 376), (1060, 600)),
    ("6 mm steel shaft", (792, 512), (720, 650)),
    ("8 through-bolt holes", (1232, 232), (1340, 60)),
    ("Inlet + C-D nozzle housing (L1)", (1192, 520), (1280, 670)),
    ("Air quick-connect", (1432, 344), (1500, 470)),
])
show(b, crop(P + "cad-asbuilt-exploded.png", (440, 90, 990, 720)), "CAD, as-built mode")
fig.tight_layout(pad=0.6)
save(fig, "photo_parts_vs_cad.png")

# 2. Assembled turbine + gears vs the assembled as-built CAD
fig, (a, b) = plt.subplots(1, 2, figsize=(17, 6.9), gridspec_kw=dict(width_ratios=[1.65, 1]))
fig.patch.set_facecolor(BG)
show(a, Image.open(P + "assembled-with-gears.jpg"), "As built: assembled stack and gear train")
callouts(a, [
    ("Output shaft to pinion", (308, 192), (330, 50)),
    ("1/4-20 case bolts", (112, 264), (110, 150)),
    ("Heat-set inserts", (460, 326), (620, 170)),
    ("Outlet housing (L5+L6)", (144, 376), (120, 470)),
    ("Inlet + nozzle housing (L1)", (264, 696), (150, 800)),
    ("Air quick-connect", (360, 864), (330, 940)),
    ("Splined hub", (1032, 448), (1000, 330)),
    ("Output gear, 240T", (1200, 760), (1150, 880)),
    ("Pinion, 16T", (1496, 524), (1480, 400)),
])
show(b, crop(P + "cad-asbuilt-assembled.png", (430, 40, 1000, 700)), "CAD, as-built mode")
fig.tight_layout(pad=0.6)
save(fig, "photo_assembled_vs_cad.png")

# 2b. The same labeled photo on its own, for the "Built to be changed" slide
ASSEMBLED = [
    ("Output shaft", (308, 192), (330, 50)),
    ("1/4-20 case bolts", (112, 264), (130, 140)),
    ("Heat-set inserts", (460, 326), (640, 170)),
    ("Outlet housing", (144, 376), (120, 470)),
    ("Inlet + nozzle housing", (264, 696), (150, 800)),
    ("Air quick-connect", (360, 864), (330, 940)),
    ("Splined hub", (1032, 448), (1000, 330)),
    ("Output gear, 240T", (1200, 760), (1150, 880)),
    ("Pinion, 16T", (1496, 524), (1480, 400)),
]
fig, a = plt.subplots(figsize=(11, 6.8))
fig.patch.set_facecolor(BG)
show(a, Image.open(P + "assembled-with-gears.jpg"))
for label, xy, txt in ASSEMBLED:
    a.annotate(label, xy=xy, xytext=txt, fontsize=16, color="white", fontweight="bold", ha="center", va="center",
               bbox=dict(boxstyle="round,pad=0.35", fc="#0b1220dd", ec=ACC, lw=1.6),
               arrowprops=dict(arrowstyle="-", color=ACC, lw=2, shrinkA=0, shrinkB=2))
    a.plot(*xy, "o", ms=8, mfc=ACC, mec="white", mew=1.4)
fig.tight_layout(pad=0.2)
save(fig, "photo_assembled_labeled.png")

# 3. Designed vs as built
fig, (a, b) = plt.subplots(1, 2, figsize=(15, 6.2))
fig.patch.set_facecolor(BG)
show(a, crop(P + "cad-design-exploded.png", (440, 90, 990, 720)), "Designed: two stages (two rotor rows)")
show(b, crop(P + "cad-asbuilt-exploded.png", (440, 90, 990, 720)), "As built: one stage (single rotor)")
a.annotate("Removed on Sunday:\nmiddle section (rotor-1 casing\n+ redirect stator) and rotor 2",
           xy=(250, 360), xytext=(20, 120), fontsize=12, color="white", fontweight="bold",
           bbox=dict(boxstyle="round,pad=0.4", fc="#0b1220ee", ec=RED, lw=1.6),
           arrowprops=dict(arrowstyle="->", color=RED, lw=2))
fig.tight_layout(pad=0.6)
save(fig, "design_evolution.png")

# 4. Motor plate: bare, and with the turbine and 240T gear on the dyno motor
fig, (a, b) = plt.subplots(1, 2, figsize=(17, 6.6), gridspec_kw=dict(width_ratios=[1.6, 1]))
fig.patch.set_facecolor(BG)
show(a, Image.open(P + "plate-bare.jpg"), "1/8 in aluminium plate, 293 x 178 mm")
callouts(a, [
    ("Dyno motor shaft + bolt holes", (512, 480), (420, 100)),
    ("Turbine for 200T\n108 mm centres", (1006, 490), (930, 860)),
    ("Turbine for 240T (as built)\n128 mm centres", (1096, 490), (1080, 120)),
    ("Turbine for 304T\n160 mm centres", (1242, 488), (1380, 860)),
])
im = Image.open(P + "plate-mounted.jpg")
show(b, im, "Turbine and 240T gear on the dyno motor")
s = im.size[0] / 1876
callouts(b, [
    ("Dyno motor", (980 * s, 330 * s), (1000 * s, 120 * s)),
    ("Motor plate", (110 * s, 820 * s), (260 * s, 600 * s)),
    ("One-stage turbine", (420 * s, 1250 * s), (380 * s, 1820 * s)),
    ("240T gear on splined hub", (1180 * s, 1230 * s), (1300 * s, 1700 * s)),
])
fig.tight_layout(pad=1.4)
save(fig, "plate_positions.png")
