"""Apply the reviewed I/O and endpoint tables to a private copy in KiCad."""

import hashlib
import runpy
from pathlib import Path
from uuid import UUID, uuid5

import pcbnew as p

h = Path(__file__).resolve().parent
path = Path("section.kicad_pcb").absolute()
assert __debug__ and Path(".review").is_file()
assert (
    hashlib.sha256(path.read_bytes()).hexdigest()
    == "e120e269a75c1235b8e856a2c11fcd0ffe5d2ae5344ff74c632fd793d719a27a"
)
root = UUID("333dfbd3-34f7-529a-9e72-7310ff2d001b")


def uid(tag):
    return str(uuid5(root, "rfq03/benchio/" + tag))


def only(text, old, new):
    assert text.count(old) == 1, old
    return text.replace(old, new)


def rows(file):
    return [r.split() for r in file.read_text().splitlines()]


ports = {r: ns for r, *ns in rows(h / "ports.tsv")}
parts = {r: (v, f) for r, v, f, _ in rows(Path("new.tsv"))}
sch = Path("section.kicad_sch")
s = only(sch.read_text(), "2160 2710", "2160 2900")
s = only(s, "BENCH 1 STUDY - NO SEQUENCER", "BENCH IO STUDY - NO SEQUENCER")
for i, n in enumerate(ports["J11"]):
    if n.startswith("j11_"):
        key = str(uuid5(root, "rfq03/bench1/J11/net/" + str(i)))
        (line,) = [r for r in s.splitlines() if key in r]
        s = only(s, line, only(line, '"' + n[4:] + '"', '"' + n + '"'))
append = runpy.run_path(str(h.parent / "j4f/symbols.py"))["append_sheet"]
new = [r for r in ports if r != "J11"]
data = [
    (r, *parts[r], ["NC", "A", "GND", "Y", "VCC"] if r[0] == "U" else ["1", "2"], ports[r])
    for r in new
]
append(s, Path("native21.kicad_sym"), sch, data, str(root), uid, only, offset=152)
s = sch.read_text()
left = " 180) (effects (font (size 1.016 1.016)) (justify left))"
s = s.replace(left, left.replace("justify left", "justify right"))
key = '(dnp no) (uuid "' + uid("C208") + '")'
sch.write_text(only(s, key, key.replace("dnp no", "dnp yes")))
p.KIID.SeedGenerator(851)
assert p.GetSettingsManager().LoadProject(str(path.with_suffix(".kicad_pro")), True)
b = p.LoadBoard(str(path))


def assign(f, ns):
    for pad in f.Pads():
        if not pad.GetNumber():
            assert f.GetReference() == "J11" and pad.GetAttribute() == p.PAD_ATTRIB_NPTH
            continue
        name = ns[int(pad.GetNumber()) - 1]
        if not b.FindNet(name):
            b.Add(p.NETINFO_ITEM(b, name))
        pad.SetNet(b.FindNet(name))


def position(f, x, y, angle):
    f.SetOrientationDegrees(int(angle))
    f.SetPosition(p.VECTOR2I(p.FromMM(float(x)), p.FromMM(float(y))))
    f.Reference().SetLayer(p.F_Fab)
    b.Add(f)


def load(ref, value, fid):
    group, model = fid.split(":")
    f = p.FootprintLoad(str(Path("candidate-libs", group + ".pretty").absolute()), model)
    assert f and not b.FindFootprintByReference(ref)
    f.SetFPIDAsString(fid)
    f.SetReference(ref)
    f.SetValue(value)
    return f


# Replace just the five command trees. All existing pull-downs stay on the outputs.
for t in list(b.GetTracks()):
    if t.GetNetname() in ("window", "hold_a", "hold_b", "fire_a", "fire_b"):
        b.Delete(t)
assign(b.FindFootprintByReference("J11"), ports["J11"])
for ref, x, y, angle in rows(h / "moves.tsv"):
    f = load(ref, *parts[ref])
    ident = p.KIID_PATH()
    for key in (str(root), uid(ref)):
        ident.push_back(p.KIID(key))
    f.SetPath(ident)
    if ref == "C208":
        f.SetDNP(True)
    position(f, x, y, angle)
    assign(f, ports[ref])
for ref, name, x, y, side, _ in rows(h / "probes.tsv"):
    f = load(ref, name, "TestPoint:TestPoint_Pad_D1.0mm")
    f.SetAttributes(
        f.GetAttributes() | p.FP_BOARD_ONLY | p.FP_EXCLUDE_FROM_BOM | p.FP_EXCLUDE_FROM_POS_FILES
    )
    position(f, x, y, 0)
    if side == "B":
        f.Flip(f.GetPosition(), p.FLIP_DIRECTION_LEFT_RIGHT)
    assign(f, [name])

b.GetTitleBlock().SetTitle("BENCH IO STUDY - NO SEQUENCER - DO NOT BUILD OR ENERGIZE")
assert p.SaveBoard(str(path), b)
