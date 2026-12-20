"""Write the isolated KiCad study from the bench pin schedule and geometry patch."""

import runpy
import sys
from pathlib import Path
from uuid import UUID, uuid5

import pcbnew as p

h = Path(__file__).resolve().parent
assert Path(".review").exists() and __debug__
p.KIID.SeedGenerator(832)
path = Path("section.kicad_pcb").absolute()
assert p.GetSettingsManager().LoadProject(str(path.with_suffix(".kicad_pro")))
b = p.LoadBoard(str(path))


def point(x, y):
    return p.VECTOR2I(p.FromMM(float(x)), p.FromMM(float(y)))


def save():
    assert p.SaveBoard(str(path), b)


def trim():
    assert b.BuildConnectivity()
    g = b.GetConnectivity()
    g.RecalculateRatsnest()
    assert g.GetUnconnectedCount(False) == 0
    hits = []
    for t in b.GetTracks():
        end = p.VECTOR2I()
        if t.Type() == p.PCB_TRACE_T and g.TestTrackEndpointDangling(t, True, end):
            row = (t.GetNetname(), b.GetLayerName(t.GetLayer()), *t.GetStart(), *t.GetEnd(), *end)
            hits.append((" ".join(map(str, row)), t))
    return hits


if sys.argv[1] == "trim":
    expected = (h.parent / "bayfit/ends.txt").read_text().splitlines()
    for rows in [expected[2:13], expected[15:16]]:
        matches = trim()
        assert sorted(row for row, _ in matches) == sorted(rows), matches
        for row, track in matches:
            print(row)
            b.Delete(track)
    assert not trim()
    save()
    sys.exit(0)
if sys.argv[1] == "check":
    assert not trim()
    sys.exit(0)
assert sys.argv[1] == "place"
root = UUID("333dfbd3-34f7-529a-9e72-7310ff2d001b")


def uid(tag):
    return str(uuid5(root, "rfq03/bench1/" + tag))


def change(s, old, new):
    assert s.count(old) == 1, old
    return s.replace(old, new)


def rows(file):
    return [line.split() for line in file.read_text().splitlines()]


ports = {r: ns for r, *ns in rows(h / "ports.tsv")}
attributes = {r: (v, f) for r, v, f, _ in rows(Path("new.tsv"))}
sch = Path("section.kicad_sch")
s = change(sch.read_text(), "2160 2620", "2160 2710")
s = change(s, "UNIFIED STUDY - NO CONTROLLER", "BENCH 1 STUDY - NO SEQUENCER")
append = runpy.run_path(str(h.parent / "j4f/symbols.py"))["append_sheet"]
append(
    s,
    Path("native21.kicad_sym"),
    sch,
    [(r, *attributes[r], [str(i + 1) for i in range(len(ns))], ns) for r, ns in ports.items()],
    str(root),
    uid,
    change,
    offset=144,
)
left = " 180) (effects (font (size 1.016 1.016)) (justify left))"
sch.write_text(sch.read_text().replace(left, left.replace("justify left", "justify right")))
fp = {f.GetReference(): f for f in b.GetFootprints()}
for i in range(38, 48):
    b.Delete(fp.pop("TP" + str(i)))
fp["Q2"].Reference().SetPosition(point(76.4, 9.35))
for label in b.GetDrawings():
    if (
        isinstance(label, p.PCB_TEXT)
        and label.GetText() == "~"
        and label.GetPosition() == point(87.5, 9.8)
    ):
        label.SetPosition(point(84.6, 9.8))
for ref, x, y, angle in rows(h / "moves.tsv"):
    assert ref not in fp
    value, fid = attributes[ref]
    group, model = fid.split(":")
    f = p.FootprintLoad(str(Path("candidate-libs", group + ".pretty").absolute()), model)
    assert f
    f.SetReference(ref)
    f.SetValue(value)
    f.SetFPIDAsString(fid)
    f.SetOrientationDegrees(int(angle))
    f.SetPosition(point(x, y))
    f.Reference().SetLayer(p.F_Fab)
    path_id = p.KIID_PATH()
    for key in (str(root), uid(ref)):
        path_id.push_back(p.KIID(key))
    f.SetPath(path_id)
    b.Add(f)
    for pad in f.Pads():
        if not pad.GetNumber():
            assert pad.GetAttribute() == p.PAD_ATTRIB_NPTH or list(pad.GetLayerSet().Seq()) == [
                p.F_Paste
            ]
            continue
        name = ports[ref][int(pad.GetNumber()) - 1]
        if not b.FindNet(name):
            b.Add(p.NETINFO_ITEM(b, name))
        pad.SetNet(b.FindNet(name))

zones = {z.GetZoneName(): z for z in b.Zones()}
for text in (h / "pours.tsv").read_text().splitlines():
    name, newname, start, expected, points = text.split("\t")
    z = zones[name]
    outline = z.Outline()
    start = int(start) % outline.FullPointCount()
    before = [point(*pnt.split(",")) for pnt in expected.split()]
    assert all(outline.CVertex(start + i) == v for i, v in enumerate(before)), name
    for i in reversed(range(len(before))):
        outline.RemoveVertex(start + i)
    for pair in reversed(points.split()):
        outline.InsertVertex(start, point(*pair.split(",")))
    z.SetZoneName(newname)
b.GetTitleBlock().SetTitle("BENCH 1 STUDY - NO SEQUENCER - DO NOT BUILD OR ENERGIZE")
save()
