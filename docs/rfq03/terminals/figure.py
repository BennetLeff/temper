"""Plot four local In2 sense paths against their In1 reference after audit.sh."""

import contextlib
import io
import runpy
from pathlib import Path

import pcbnew as k

with contextlib.redirect_stdout(io.StringIO()):
    check = runpy.run_path(str(Path(__file__).with_name("readback.py")))

sites = [
    ("UI_CS_EXP_N", 202000000, 56400000),
    ("v3v3", 202835698, 35663198),
    ("rtd_force_p", 204500000, 28800000),
    ("rtd_pan.adc-sdi", 214200000, 34600000),
]
out = [
    '<svg xmlns="http://www.w3.org/2000/svg" width="1140" height="950" viewBox="0 0 1140 950">',
    "<title>J3 sense routing across ground plane openings</title>",
    '<rect width="1140" height="950" fill="#fafbf9"/>',
]


def label(x, y, text, size=16, weight=400, anchor="start", fill="#183343"):
    out.append(
        f'<text x="{x}" y="{y}" font-family="Helvetica,Arial,sans-serif" font-size="{size}" fill="{fill}" font-weight="{weight}" text-anchor="{anchor}">{text}</text>'
    )


def patch(p, color):
    pieces = []
    for i in range(p.OutlineCount()):
        for ring in [p.COutline(i)] + [p.CHole(i, j) for j in range(p.HoleCount(i))]:
            pts = [ring.CPoint(n) for n in range(ring.PointCount())]
            pieces.append(
                "M"
                + " ".join(
                    f"{cx + (v.x - x) * 0.00011:.3f},{cy + (v.y - y) * 0.00011:.3f}" for v in pts
                )
                + "Z"
            )
    if pieces:
        out.append(f'<path fill="{color}" fill-rule="evenodd" d="{" ".join(pieces)}"/>')


label(36, 43, "J3 sense routing over the ground plane", 30, 700)
label(
    36,
    73,
    "Four In2.Cu crossings over In1.Cu openings   /   R8 controller trial   /   Each view spans 2.40 × 1.60 mm",
)
for at, color, desc in [
    (36, "#c9e8df", "In1 ground"),
    (211, "#234d74", "Sense trace"),
    (390, "#93b8d5", "0.125 mm band"),
    (610, "#c23838", "Trace beyond ground"),
    (865, "#faaf36", "Band beyond ground"),
]:
    out.append(f'<rect x="{at}" y="97" width="18" height="18" fill="{color}"/>')
    label(at + 26, 111, desc, 15)
label(36, 153, "Opening at via", 18, 700)
for j, (case, name) in enumerate(
    [("reference", "U100"), ("minimal", "Smaller change"), ("routes", "Wider reroute")]
):
    b = k.LoadBoard(str(Path(case, "controller.kicad_pcb").resolve()))
    fill = check["fill_from_plot"](Path(case, "artwork/rings.txt"), b)
    plane = max((fill.Subset(i, i + 1) for i in range(fill.OutlineCount())), key=lambda p: p.Area())
    cx = 402 + 285 * j
    label(cx, 153, name, 18, 700, "middle")
    for i, (via, x, y) in enumerate(sites):
        cy = 257 + 190 * i
        net = "rtd_sense_n_ext" if i == 3 else "rtd_sense_p_ext"
        assert any(
            o.GetNetname() == via
            and isinstance(o, k.PCB_VIA)
            and (o.GetPosition().x, o.GetPosition().y) == (x, y)
            for o in b.GetTracks()
        )
        if not j:
            label(36, cy - 25, via, 19, 700)
            label(36, cy + 3, f"({x / 1e6:.4f}, {y / 1e6:.4f}) mm", 14)
            label(36, cy + 31, net, 15, 400, "start", "#234d74")
        frame = k.SHAPE_POLY_SET()
        frame.NewOutline()
        for dx, dy in [(-1, -1), (1, -1), (1, 1), (-1, 1)]:
            frame.Append(x + dx * 1200000, y + dy * 800000)
        patch(frame, "#fff")
        g = k.SHAPE_POLY_SET(plane)
        g.BooleanIntersection(frame)
        patch(g, "#c9e8df")
        traces = [
            o
            for o in b.GetTracks()
            if not isinstance(o, k.PCB_VIA) and o.GetLayer() == k.In2_Cu and o.GetNetname() == net
        ]
        for grow, clr, miss in [(125000, "#93b8d5", "#faaf36"), (0, "#234d74", "#c23838")]:
            sig = k.SHAPE_POLY_SET()
            for line in sorted(
                traces, key=lambda o: (o.GetStart().x, o.GetStart().y, o.GetEnd().x, o.GetEnd().y)
            ):
                sig.BooleanAdd(check["shape"](line, k.In2_Cu, grow))
            sig.BooleanIntersection(frame)
            patch(sig, clr)
            sig.BooleanSubtract(g)
            patch(sig, miss)
        out.append(
            f'<rect x="{cx - 132}" y="{cy - 88}" width="264" height="176" stroke="#adc5c2" stroke-width="1" fill="none"/>'
        )
        out.append(f'<circle cx="{cx}" cy="{cy}" r="3" fill="#415964"/>')
label(
    36,
    936,
    "Dots mark the four via centers. Only the named sense path is shown. The full-route test also checks surface lands.",
    15,
)
Path("crossings.svg").write_text("\n".join(out + ["</svg>"]) + "\n")
