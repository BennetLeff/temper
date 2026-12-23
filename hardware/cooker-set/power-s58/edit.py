"""Turn the s57 power board into s58. Run by build.sh with KiCad's Python in a folder holding the s57 project.

L1   pin rows 25.0 to 19.5 mm, holes 2.5 to 3.0 (TDK B82726S22*3A020 drawing p. 3: 19.5 +/-0.5 rows, 2.0 +/-0.1 pins)
PS2  holes 1.5 to 1.9; J1 1.3 to 1.5; J6 1.4 to 1.6 (reasons in ../lands). Pads do not change.
RV1  hole 2 moves 2.75 mm sideways to where the lead is.
l_filt pour on the back: 2 mm from L1 pin 1 instead of 0.2.
C126 to C129  6.3 V to 16 V parts on the same land.
Every position was chosen by hand. No router is used.
"""
import hashlib, re
from pathlib import Path
import pcbnew as p

S57 = "609c901d49151b26596b3a9f9eb6ba9d0b2f416e20076969d5b949a664dcac19"
path, sch = Path("section.kicad_pcb").absolute(), Path("section.kicad_sch")
assert hashlib.sha256(path.read_bytes()).hexdigest() == S57, "not the s57 board"
p.GetSettingsManager().LoadProject(str(path.with_suffix(".kicad_pro")), True)
p.KIID.SeedGenerator(5800)
b = p.LoadBoard(str(path))
V = lambda x, y: p.VECTOR2I(p.FromMM(x), p.FromMM(y))
at = lambda v: (round(p.ToMM(v.x), 3), round(p.ToMM(v.y), 3))
part = b.FindFootprintByReference


def holes(ref, old, new):
    for q in part(ref).Pads():
        assert at(q.GetDrillSize()) == (old, old), (ref, at(q.GetDrillSize()))
        q.SetDrillSize(V(new, new))


for h in (("L1", 2.5, 3.0), ("PS2", 1.5, 1.9), ("J1", 1.3, 1.5), ("J6", 1.4, 1.6)):
    holes(*h)

# L1: pins 3 and 4 move 5.5 mm towards pins 1 and 2; the outline becomes the largest base, 45 x 25.5, centred on the pins
f = part("L1")
for n, x in (("3", 242), ("4", 232)):
    q = f.FindPadByNumber(n)
    assert at(q.GetPosition()) == (x, 56)
    q.SetPosition(V(x, 50.5))
BOX = {p.F_Fab: (214.5, 28, 259.5, 53.5), p.F_SilkS: (214.39, 27.89, 259.61, 53.61), p.F_CrtYd: (214, 27.5, 260, 54)}
for layer, (x0, y0, x1, y1) in BOX.items():
    lines = [g for g in f.GraphicalItems() if g.GetClass() == "PCB_SHAPE" and g.GetLayer() == layer]
    assert len(lines) == 4
    c = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    for g, a, e in zip(lines, c, c[1:] + c[:1]):
        g.SetStart(V(*a))
        g.SetEnd(V(*e))
f.Value().SetPosition(V(237, 55))

# RV1: lead 2 stands 1.5 to 4.0 mm to one side (Littelfuse TMOV p. 6), so its hole moves 2.75 mm and nothing needs bending.
# Side: with lead 1 on the left of the drawing's bottom view, lead 2 is towards the front face.
q = part("RV1").FindPadByNumber("2")
assert at(q.GetPosition()) == (276.5, 31.751), at(q.GetPosition())
q.SetPosition(V(273.75, 31.751))

# two 1 mm tracks that began at the old pads now reach the new ones; the line current runs in the pours
for net, layer, x in (("l_filt", p.F_Cu, 232), ("n_filt", p.B_Cu, 242)):
    t = p.PCB_TRACK(b)
    t.SetStart(V(x, 50.5))
    t.SetEnd(V(x, 56))
    t.SetWidth(p.FromMM(1))
    t.SetLayer(layer)
    t.SetNet(b.FindNet(net))
    b.Add(t)

# pin 4 now stands in the n_filt pour: raise the pour's top edge from y 40 to 36 to give the width back
(z,) = [z for z in b.Zones() if z.GetZoneName().startswith("n_filt BR1.3")]
o = z.Outline()
top = [i for i in range(o.TotalVertices()) if at(o.CVertex(i)) in ((246, 40), (226, 40))]
assert len(top) == 2
for i in top:
    o.SetVertex(i, V(at(o.CVertex(i))[0], 36))
z.HatchBorder()

# the choke's output pour on the back came within 0.2 mm of input pin 1: pull it back 2 mm there, and widen it on the free
# side so the current path does not narrow
(z,) = [z for z in b.Zones() if z.GetZoneName().startswith("l_filt BR1.2")]
o = z.Outline().Outline(0)
pts = [at(o.CPoint(i)) for i in range(o.PointCount())]
i = pts.index((226, 34))
assert pts[i:i + 4] == [(226, 34), (226, 58), (236, 58), (236, 29.1)], pts
pts[i:i + 4] = [(216, 34), (216, 50), (226, 50), (226, 58), (236, 58), (236, 35), (228, 35), (228, 29.1)]
o.Clear()
for q in pts:
    o.Append(V(*q))
o.SetClosed(True)
z.HatchBorder()

OLD, NEW = "6SVPC220MV", "16SVPK220M"
for r in ("C126", "C127", "C128", "C129"):
    g = part(r)
    assert g.GetValue() == OLD
    g.SetValue(NEW)
    g.SetField("MPN", NEW)
(t,) = [t for t in b.GetDrawings() if isinstance(t, p.PCB_TEXT) and "REV A  2026-10" in t.GetText()]
t.SetText(t.GetText().replace("REV A  2026-10", "REV B  2026-12"))

p.ZONE_FILLER(b).Fill(b.Zones())
assert p.SaveBoard(str(path), b)
s, n = re.subn(OLD, NEW, sch.read_text())
assert n and OLD not in s
sch.write_text(s)
print("s58 written")
