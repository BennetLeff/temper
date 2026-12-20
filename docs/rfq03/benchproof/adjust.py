"""Apply a bounded zone experiment to a scratch copy. All units in mm."""

import hashlib
import sys
from pathlib import Path

import pcbnew as p

p.KIID.SeedGenerator(841)
file = Path("section.kicad_pcb").absolute()
assert __debug__ and Path(".review").is_file()
assert (
    hashlib.sha256(file.read_bytes()).hexdigest()
    == "2789ca106563191fd0f7fd7620959227207732a7cd612318e62ca9f870a8a30e"
)
assert p.GetSettingsManager().LoadProject(str(file.with_suffix(".kicad_pro")), True)
b = p.LoadBoard(str(file))


def pt(v):
    x, y = v.split(",")
    return p.VECTOR2I(p.FromMM(float(x)), p.FromMM(float(y)))


for line in Path(sys.argv[1]).read_text().splitlines():
    key, old, new = line.split("\t")
    (z,) = [z for z in b.Zones() if z.GetZoneName() == key]
    if old == "F.Cu":
        assert new == "B.Cu" and z.GetLayer() == p.F_Cu
        layers = z.GetLayerSet()
        layers.AddLayer(p.B_Cu)
        z.SetLayerSet(layers)
        continue
    o = z.Outline()
    before = [pt(v) for v in old.split()]
    (idx,) = [
        i
        for i in range(o.FullPointCount() - len(before) + 1)
        if all(o.CVertex(i + j) == v for j, v in enumerate(before))
    ]
    for i in reversed(range(len(before))):
        o.RemoveVertex(idx + i)
    for v in reversed(new.split()):
        o.InsertVertex(idx, pt(v))

# Keep the probe at its original position. Move only the via and the three
# incident segments of the low-side gate output. Match exact old endpoints.
gate = [t for t in b.GetTracks() if t.GetNetname() == "leg_a-out_l"]


def segment(layer, a, z):
    (track,) = [
        t for t in gate if t.GetLayer() == layer and t.GetStart() == pt(a) and t.GetEnd() == pt(z)
    ]
    return track


q = pt("83.95,35.65")
via = segment(p.F_Cu, "82,37", "82,37")
assert isinstance(via, p.PCB_VIA) and via.GetDrillValue() == 300000
probe = segment(p.In1_Cu, "82,34.7", "82,37")
probe.SetLayer(p.B_Cu)
probe.SetStart(q)
segment(p.In1_Cu, "56,34.7", "82,34.7").SetEnd(q)
segment(p.F_Cu, "82,37", "83.17,39.9").SetStart(q)
via.SetPosition(q)
b.GetTitleBlock().SetTitle("BENCH 1 COPPER TRIAL - NO SEQUENCER - DO NOT BUILD OR ENERGIZE")
assert p.SaveBoard(str(file), b)
