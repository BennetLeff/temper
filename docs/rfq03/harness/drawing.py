"""Plan view in the R43 XY frame. Heights are recorded in paths.json."""

import json
import math
from pathlib import Path

data = json.loads(Path("paths.json").read_text())
ink = "#142f3c"
sub = "#465e6a"
colors = {"J9": "#007269", "J12": "#b83c26", "J14": "#365bbb", "J15": "#8550a5"}
out = [
    '<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="880" viewBox="0 0 1200 880" role="img" aria-label="Temper harness study in plan view">',
    '<rect width="1200" height="880" fill="#f8f9f6"/>',
    '<g font-family="Arial">',
]


def text(x, y, label, size=15, c=ink, w=400, anchor="start"):
    out.append(
        f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{c}" font-weight="{w}" text-anchor="{anchor}">{label}</text>'
    )


def xy(x, y):
    return (453 + x * 2.16, 854 - y * 2.16)


def rect(x, y, w, h, c):
    out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{c}"/>')


def region(x, y, dx, dy, c):
    a, b = xy(x, y + dy)
    rect(a, b, 2.16 * dx, 2.16 * dy, c)


def line(pts, c, width=5, dash="none"):
    coords = " ".join("{:.2f},{:.2f}".format(*xy(*p[:2])) for p in pts)
    out.append(
        f'<polyline points="{coords}" fill="none" stroke="{c}" stroke-width="{width}" stroke-dasharray="{dash}" stroke-linejoin="round" stroke-linecap="round"/>'
    )


def dot(x, y, c, r=6):
    a, b = xy(x, y)
    out.append(
        f'<circle cx="{a:.2f}" cy="{b:.2f}" r="{r}" fill="{c}" stroke="white" stroke-width="2"/>'
    )


text(36, 42, "TEMPER    /    RFQ 03    /    U79–U82", 14, sub, 700)
text(36, 86, "Controller harness routes", 36, ink, 700)
text(
    36,
    116,
    "R8-VIA and the U61 enclosure trial     ·     Top view in mm     ·     Rear toward the top",
    17,
    sub,
)
text(1162, 57, "REVIEW ONLY", 16, colors["J12"], 700, "end")
text(1162, 83, "15 DEC 2026", 14, sub, 500, "end")
rect(33, 145, 835, 680, "#ffffff")
for x in range(-150, 176, 25):
    line([(x, 24), (x, 315)], "#ebefef", 1)
for y in range(25, 316, 25):
    line([(-185, y), (185, y)], "#ebefef", 1)
region(-38, 14, 206, 76, "#dfebe6")
region(-165, 43.5, 52, 109, "#e1e6eb")
region(60, 92.2, 64, 1.575, "#947a5a")
text(*xy(-146, 116), "PS3", 14, sub, 700)
text(*xy(92, 42), "R8 controller", 16, ink, 600)
for x in (-75, -135):
    region(x - 4, 90.5, 8, 8, "#4d676e")
for ref in ["J9", "J14", "J12", "J15"]:
    pts = data[ref]["sampled"]
    line(pts, "white", 9)
    line(pts, colors[ref], 5)
    x, y, _ = pts[0]
    dot(x, y, colors[ref])
    tx, ty = xy(x, y)
    text(tx, ty + 44, ref, 14, colors[ref], 700, "middle")
    if ref != "J15":
        x, y, _ = pts[-1]
        dot(x, y, colors[ref])
text(*xy(-174, 58), "M12", 15, colors["J9"], 600)
text(*xy(-95, 209), "Provisional bay sensor", 16, colors["J14"], 600, "middle")
text(*xy(-41, 110), "Two clip locations retained", 15, sub, 500, "middle")
text(*xy(70, 104), "Tie study", 14, "#806642", 600)
text(*xy(107, 55), "J15 rises vertically", 13, colors["J15"], 400, "middle")
text(*xy(152, 105), "Branch", 14, colors["J12"], 600, "middle")
line([(-170, 28), (-120, 28)], ink, 3)
text(*xy(-145, 34), "50 mm", 13, ink, 600, "middle")
text(57, 180, "SENSOR TRUNK   /   HOLD", 15, colors["J12"], 700)
text(57, 208, "The 2.3 mm route cannot take the selected jacket.", 18)
text(57, 236, "Alpha 55493 needs 5.64 mm nominal and 5.97 mm maximum.", 16, sub)
text(
    57, 263, "The existing bend reaches only 7.36 mm. The nominal requirement is 56.39 mm.", 16, sub
)
text(57, 290, "The failed trunk is omitted. The J12 branch ends at the old breakout.", 15, sub)
info = [
    (
        "J9",
        "Food probe",
        ["4 mm trial bundle", "4.6 mm clip bores", "Confirm port entry and restraint."],
    ),
    (
        "J12",
        "Rim sensor",
        ["3 mm breakout study", "Return on pin 2, drain on pin 3", "Main cable needs a new path."],
    ),
    (
        "J14",
        "Bay sensor",
        ["3 mm trial pair", "Bead at Z55, gap 8.92 mm", "At Z54 this falls to 7.98 mm."],
    ),
    (
        "J15",
        "Face fan",
        ["Vertical path only", "No fan location selected.", "The remaining route is open."],
    ),
]
for i, (ref, title, notes) in enumerate(info):
    y = 154 + i * 168
    rect(895, y, 5, 132, colors[ref])
    text(913, y + 19, ref + "   " + title, 19, colors[ref], 700)
    pts = data[ref]["sampled"]
    length = sum(math.dist(a, b) for a, b in zip(pts, pts[1:], strict=False))
    text(913, y + 48, f"{length:.1f} mm modeled", 16, ink, 600)
    for j, note in enumerate(notes):
        text(913, y + 73 + j * 23, note, 15, sub)
text(
    36,
    853,
    "Heights collapse in this projection. Lengths exclude allowances. Use the 3D checks for fit. No cut list or production approval.",
    15,
    sub,
)
Path("routes.svg").write_text("\n".join(out + ["</g></svg>"]) + "\n")
