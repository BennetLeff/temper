"""Generate the review figure from sampled points on the measured circles."""

import json
from pathlib import Path

data = json.loads(Path(__file__).with_name("curves.json").read_text())
ink = "#15303D"
blue = "#1066A4"
green = "#007669"
red = "#AC382C"
tan = "#A75506"
sub = "#4C636B"


def rect(x, y, w, h, color, edge="none", r=0):
    print(
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{color}" stroke="{edge}" rx="{r}"/>'
    )


def label(x, y, s, size=16, fill=ink, bold=400, anchor="start"):
    print(
        f'<text x="{x}" y="{y}" font-family="Arial, sans-serif" font-size="{size}" font-weight="{bold}" fill="{fill}" text-anchor="{anchor}">{s}</text>'
    )


def path(pts, color, width=2, dash="none"):
    xy = " ".join(f"{x:.2f},{y:.2f}" for x, y in pts)
    print(
        f'<polyline points="{xy}" fill="none" stroke="{color}" stroke-width="{width}" stroke-linejoin="round" stroke-linecap="round" stroke-dasharray="{dash}"/>'
    )


def pos(x, y):
    return (118 + 2.38 * x, 1013 - 2.38 * y)


def block(x, y, w, h, color, edge="none"):
    rect(*pos(x - w / 2, y + h / 2), 2.38 * w, 2.38 * h, color, edge)


print('<svg xmlns="http://www.w3.org/2000/svg" width="1160" height="932" viewBox="0 0 1160 932">')
rect(0, 0, 1160, 932, "#FFFFFF")
label(34, 36, "TEMPER     /     RFQ 03     /     R8-VIA + U61 IN THE R43 ENCLOSURE", 14, sub, 700)
label(34, 78, "Sensor cable and service loop", 34, ink, 700)
rect(930, 34, 196, 40, "#FCEAE4", "none", 6)
label(1028, 60, "TRIAL ONLY   ·   HOLD", 15, red, 700, "middle")
rect(32, 107, 550, 789, "#F4F7F7", "#D7E0E3", 9)
label(492, 159, "REAR", 13, sub, 700)
block(95, 336, 110, 80, "#F6E4D5", "#C18452")
label(344, 212, "EMI module", 18, tan, 700, "middle")
label(344, 235, "Y ≥ 296", 14, tan, 400, "middle")
block(66, 166, 166, 140, "#E5EBEE", "#ADBDC2")
label(268, 565, "Power PCB", 20, sub, 700, "middle")
label(268, 588, "partial outline", 15, sub, 400, "middle")
block(150, 78, 36, 24, "#DCEDE9")
path([pos(183.73, 376), pos(183.73, 68)], sub, 2)
block(2, 364, 20, 24, "#D9E1E5", sub)
for x in [60, 120]:
    block(x, 281, 10, 11, "#D9E1E5", sub)
block(173, 165.5, 10, 10, "#D9E1E5", sub)
block(135, 285, 28, 18, "none", red)
for a in [-1, 1]:
    path([pos(129, 285 + 5 * a), pos(141, 285 - 5 * a)], red, 2)
for name, color, w in [
    ("Pigtail", green, 4.5),
    ("Jacket", blue, 5.969),
    ("J3", blue, 3.6),
    ("J12", tan, 3.2),
]:
    path([pos(x, y) for x, y, _ in data["curves"][name]], color, 2.38 * w)
for name in ("Entry", "Tail", "Inline", "Split", "Plug3", "Plug12"):
    x, y, _, w, h, _ = data["boxes"][name]
    block(x, y, w, h, ink if name == "Inline" else "#FFFFFF", ink)
path([pos(0, 261), (165, 435)], sub, 1.3)
label(173, 442, "Cartridge exit", 16, ink, 700)
label(48, 149, "Loop", 15, green, 700)
label(209, 330, "4.5 mm pigtail", 16, green, 700)
label(191, 377, "Two replacement guides", 15, sub)
path([pos(135, 276), (410, 396), (381, 396)], red, 1.3)
label(374, 401, "Old inline position", 15, red, 700, "end")
label(454, 471, "Inline plug", 16, ink, 700, "end")
label(454, 493, "X173  Y225", 14, sub, 400, "end")
path([(461, 478), (505, 478)], ink, 1.3)
label(454, 632, "Straight jacket", 16, blue, 700, "end")
label(454, 653, "67 mm", 15, blue, 400, "end")
label(454, 742, "Split", 15, ink, 700, "end")
label(397, 814, "J12", 15, tan, 700, "end")
label(490, 790, "J3", 15, blue, 700, "middle")
path([(64, 853), (183, 853)], sub, 2)
for x in (64, 183):
    path([(x, 848), (x, 858)], sub)
label(124, 877, "50 mm", 14, sub, 400, "middle")
label(325, 876, "Selected obstacles shown", 14, sub)
for y, num, title in [
    (136, "01", "Keep the jacket straight"),
    (332, "02", "Allow the pigtail to slide"),
    (532, "03", "Keep the header fit open"),
]:
    label(621, y, num, 15, green, 700)
    label(659, y, title, 23, ink, 700)
for y, lines in [
    (
        171,
        [
            "The 5.969 mm jacket runs between the entry and",
            "the split at Z67. A 6.8 mm saddle uses the Y165",
            "bracket. The 18 × 28 × 14 mm inline allocation",
            "leaves 1.73 mm to the side wall.",
        ],
    ),
    (
        368,
        [
            "The loop stores an extra 172.35 mm. Moving the",
            "plug end 12 mm shifts the loop apex by 6 mm.",
            "The keeper leaves 1.75 mm at all 13 positions.",
            "Cover removal and latch access remain untested.",
        ],
    ),
    (
        570,
        [
            "The projected J3 and J12 pad gaps exceed 21 mm.",
            "The actual header bodies are much closer to the",
            "power board edge. The 8 mm screen still fails.",
        ],
    ),
]:
    for i, line in enumerate(lines):
        label(621, y + 26 * i, line, 18, sub)
for y in (288, 486):
    path([(621, y), (1121, y)], "#CDDBDF", 1)
label(621, 682, "HEADER BODY TO POWER BOARD EDGE", 14, sub, 700)
for i, (name, d) in enumerate([("J3, J10, J12, J15", 7.075875), ("J9", 7.174125), ("J14", 7.955)]):
    y = 723 + i * 44
    label(621, y, name, 15, ink)
    rect(767, y - 13, 220, 14, "#EDF0F1")
    rect(767, y - 13, 220 * d / 8, 14, "#BA5442")
    label(1094, y, f"{d:.3f} mm", 16, red, 700, "end")
path([(987, 697), (987, 826)], ink, 1.5)
label(987, 844, "8 mm", 14, ink, 700, "middle")
label(621, 882, "Nominal geometry only. Dimensions are in millimetres.", 15, sub)
print("</svg>")
