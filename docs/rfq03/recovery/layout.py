"""Apply the routing schedule to an isolated stage15b copy via KiCad 10."""

from pathlib import Path
from shutil import copyfile

import pcbnew as p

if not Path(".review").is_file() or not __debug__:
    raise SystemExit("Require isolated review directory and enabled assertions")
here = Path(__file__).resolve().parent
p.KIID.SeedGenerator(807)
board = Path("section.kicad_pcb").absolute()
assert p.GetSettingsManager().LoadProject(str(board.with_suffix(".kicad_pro")), True)
b = p.LoadBoard(str(board))
fp = {x.GetReference(): x for x in b.GetFootprints()}
assert len(fp) == 398


def pt(x, y):
    return p.VECTOR2I(round(float(x) * 1e6), round(float(y) * 1e6))


for line in (here / "trial.tsv").read_text().splitlines():
    op, name, *args = line.split()
    if op == "move":
        d = pt(*args)
        obj = fp[name]
        for pad in obj.Pads():
            if not pad.GetNetname():
                continue
            for t in b.GetTracks():
                if t.GetNetname() == pad.GetNetname():
                    if t.GetStart() == pad.GetPosition():
                        t.SetStart(p.VECTOR2I(t.GetStart().x + d.x, t.GetStart().y + d.y))
                    if t.GetEnd() == pad.GetPosition():
                        t.SetEnd(p.VECTOR2I(t.GetEnd().x + d.x, t.GetEnd().y + d.y))
        obj.Move(d)
        for z in b.Zones():
            if (
                z.GetZoneName().startswith("PE_" + name + "_")
                or z.GetZoneName() == name + " stud land"
            ):
                z.Move(d)
    elif op == "replace":
        old = fp[name]
        nets = {pad.GetNumber(): pad.GetNetname() for pad in old.Pads()}
        assert nets == {"1": "tco_l", "2": "n_filt", "3": "n_ls", "4": "v24_raw"}
        lib = Path("candidate-libs/Converter_ACDC.pretty").absolute()
        key = "MPM30_ReviewOnly"
        copyfile(here / (key + ".kicad_mod"), lib / (key + ".kicad_mod"))
        f = p.FootprintLoad(str(lib), key)
        f.SetFPIDAsString("Converter_ACDC:" + key)
        f.SetReference(name)
        f.SetValue("MPM-30-24")
        f.SetPosition(pt(*args))
        f.SetPath(old.GetPath())
        b.Delete(old)
        b.Add(f)
        for pad in f.Pads():
            if pad.GetNumber():
                pad.SetNet(b.FindNet(nets[pad.GetNumber()]))
        for file in ("section.kicad_sch", "native21.kicad_sym"):
            path = Path(file)
            text = path.read_text().replace("IRM-20-24", "MPM-30-24")
            if file.endswith("sch"):
                before, rest = text.split('(property "Reference" "PS2"', 1)
                text = (
                    before
                    + '(property "Reference" "PS2"'
                    + rest.replace("Converter_ACDC_MeanWell_IRM-20-xx_THT", key, 1)
                )
            path.write_text(text)
    elif op == "vertex":
        (z,) = [
            z
            for z in b.Zones()
            if z.GetZoneName() == (name + " trunk" if name == "hv_ret" else "n_filt BR1.3-L1-C2")
        ]
        poly = z.Outline()
        (i,) = [i for i in range(poly.FullPointCount()) if poly.CVertex(i) == pt(*args[:2])]
        poly.SetVertex(i, pt(*args[2:]))
    elif op == "delete":
        a, e = pt(*args[:2]), pt(*args[2:])
        (t,) = [
            v
            for v in b.GetTracks()
            if v.GetNetname() == name and v.GetStart() == a and v.GetEnd() == e
        ]
        b.Delete(t)
    elif op == "run":
        layer, width, *coords = args
        points = [pt(*coords[i : i + 2]) for i in range(0, len(coords), 2)]
        for i in range(1, len(points)):
            a, e = points[i - 1], points[i]
            t = p.PCB_TRACK(b)
            t.SetStart(a)
            t.SetEnd(e)
            t.SetWidth(p.FromMM(float(width)))
            t.SetLayer(b.GetLayerID(layer))
            t.SetNet(b.FindNet(name))
            b.Add(t)
    else:
        raise ValueError(op)
b.GetTitleBlock().SetTitle("MPM-30 FIT ONLY - STAGE15B J4 UNSAFE - DO NOT BUILD OR POWER")
assert p.SaveBoard(str(board), b)
