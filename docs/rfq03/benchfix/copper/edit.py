"""Hand placement and hand routing for finding P1-1. Every coordinate below was chosen by hand.

Run with KiCad's Python in a directory holding the shipped project (section.kicad_pcb etc.) and a
.review marker. Moves C75/C104 (U41) and C82/C108 (U42) to the converter output pins. No router.
"""

import hashlib
from pathlib import Path

import pcbnew as p

assert __debug__ and Path(".review").is_file()
path = Path("section.kicad_pcb").absolute()
SHIPPED = "e1096a6371bdfbc2eec64a367dad9796b9e3469f42f9ab0b9ce8e3aa52119780"
assert hashlib.sha256(path.read_bytes()).hexdigest() == SHIPPED, "not the shipped board"
p.KIID.SeedGenerator(900)
assert p.GetSettingsManager().LoadProject(str(path.with_suffix(".kicad_pro")), True)
b = p.LoadBoard(str(path))


def V(q):
    return p.VECTOR2I(p.FromMM(q[0]), p.FromMM(q[1]))


def at(v):
    return (round(p.ToMM(v.x), 3), round(p.ToMM(v.y), 3))


# ref: (old x, old y, new x, new y, angle). Pad 1 is the positive rail on all four.
MOVES = {
    "C75": (47.925, 116.635, 55.9, 74.6, 270),
    "C104": (59.525, 96.735, 56.4, 78.25, 180),
    "C82": (2.325, 117.185, 9.55, 69.6, 270),
    "C108": (14.525, 92.635, 10.7, 74.5, 180),
}

# Exact existing items to remove: (net, start, end) on F.Cu, and (net, position) for vias.
DROP_TRACKS = [
    # C75 old stubs
    ("p_ha", (47.1, 114.385), (47.15, 116.635)),
    ("n_ha", (48.7, 116.635), (49.887, 117.822)),
    # C104 old pad was a junction: the p_ha path went down to it and straight back up
    ("p_ha", (57.8, 92.025), (58.05, 96.735)),
    ("p_ha", (58.05, 96.735), (58.05, 89.735)),
    # C82 old stubs (C82.1 to R118.1, C82.2 to its plane via)
    ("p_hb", (1.55, 117.185), (1.8, 117.035)),
    ("p_hb", (1.8, 117.035), (2.6, 116.235)),
    ("p_hb", (2.6, 116.235), (3.6, 116.235)),
    ("p_hb", (3.6, 116.235), (4.0, 116.635)),
    ("p_hb", (4.0, 116.635), (4.6, 116.635)),
    ("p_hb", (4.6, 116.635), (5.6, 115.635)),
    ("p_hb", (5.6, 115.635), (5.6, 114.835)),
    ("p_hb", (5.6, 114.835), (5.55, 114.635)),
    ("n_hb", (3.1, 117.185), (4.287, 118.372)),
]
DROP_VIAS = [
    ("n_ha", (49.887, 117.822)),
    ("n_hb", (4.287, 118.372)),
    # stitching vias that would sit inside a new capacitor pad
    ("n_ha", (56.1, 73.9)),
    ("n_hb", (9.8, 68.9)),
]

# (net, width, points...) all on F.Cu
ADD_TRACKS = [
    # U41 100 nF: supply pad beside pins 28/29, return pad on the n_ha copper
    ("p_ha", 0.3, (56.825, 73.825), (55.9, 73.825)),
    ("n_ha", 0.5, (55.9, 75.375), (54.65, 75.375)),
    # U41 10 uF
    ("p_ha", 0.6, (56.825, 76.1), (57.875, 77.25), (57.875, 77.8)),
    ("n_ha", 0.8, (54.925, 77.5), (54.5, 76.4), (54.5, 73.9)),
    ("n_ha", 0.6, (54.7, 78.9), (54.4, 80.25)),
    # vacated C104 site: join the two halves of the through path
    ("p_ha", 0.3, (57.8, 92.025), (58.05, 91.775), (58.05, 89.735)),
    # U42 100 nF
    ("p_hb", 0.3, (10.525, 66.9), (10.525, 68.825)),
    ("p_hb", 0.3, (10.525, 68.825), (9.55, 68.825)),
    ("n_hb", 0.5, (9.55, 70.375), (8.905, 71.02), (8.905, 71.474)),
    # U42 10 uF
    ("p_hb", 0.6, (11.4, 70.825), (11.4, 71.8), (12.2, 72.6), (12.2, 73.6)),
    ("n_hb", 0.4, (9.1, 73.6), (8.905, 71.474)),
    ("n_hb", 0.6, (9.1, 75.3), (8.6, 76.6)),
]
# (net, position) 0.6/0.3 vias into the In1 rail plane
ADD_VIAS = [
    ("n_ha", (54.4, 80.25)),
    ("n_hb", (8.6, 76.6)),
]

for ref, (ox, oy, x, y, angle) in MOVES.items():
    f = b.FindFootprintByReference(ref)
    assert at(f.GetPosition()) == (ox, oy), (ref, at(f.GetPosition()))
    f.SetOrientationDegrees(angle)
    f.SetPosition(V((x, y)))

tracks = list(b.GetTracks())
victims = []
for net, a, c in DROP_TRACKS:
    hit = [
        t
        for t in tracks
        if t.Type() == p.PCB_TRACE_T
        and t.GetNetname() == net
        and t.GetLayer() == p.F_Cu
        and {at(t.GetStart()), at(t.GetEnd())} == {a, c}
    ]
    assert len(hit) >= 1, (net, a, c)
    victims += hit
for net, q in DROP_VIAS:
    hit = [
        t
        for t in tracks
        if t.Type() == p.PCB_VIA_T and t.GetNetname() == net and at(t.GetPosition()) == q
    ]
    assert len(hit) == 1, (net, q, len(hit))
    victims += hit
for t in victims:
    b.Delete(t)

for net, width, *pts in ADD_TRACKS:
    n = b.FindNet(net)
    assert n, net
    for a, c in zip(pts, pts[1:]):
        t = p.PCB_TRACK(b)
        t.SetStart(V(a))
        t.SetEnd(V(c))
        t.SetWidth(p.FromMM(width))
        t.SetLayer(p.F_Cu)
        t.SetNet(n)
        b.Add(t)
for net, q in ADD_VIAS:
    via = p.PCB_VIA(b)
    via.SetPosition(V(q))
    via.SetWidth(p.FromMM(0.6))
    via.SetDrill(p.FromMM(0.3))
    via.SetNet(b.FindNet(net))
    b.Add(via)

# Silkscreen only: three reference texts that would now cross a mask opening.
REFS = {"R92": (60.4, 78.0, 0), "R94": (14.6, 72.9, 0), "C82": (7.3, 68.1, 0)}
for ref, (x, y, angle) in REFS.items():
    t = b.FindFootprintByReference(ref).Reference()
    t.SetTextAngle(p.EDA_ANGLE(angle, p.DEGREES_T))
    t.SetPosition(V((x, y)))

assert p.SaveBoard(str(path), b)
print("moved", len(MOVES), "removed", len(victims), "added", len(ADD_TRACKS), "paths", len(ADD_VIAS), "vias")
