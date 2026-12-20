"""KiCad 10 board I/O for an isolated integration study. No original writes."""

import re
import sys
from pathlib import Path

import pcbnew as p

here = Path(__file__).resolve().parent
assert Path(".scratch").is_file() and __debug__
p.KIID.SeedGenerator(815)
path = Path("section.kicad_pcb").absolute()
assert p.GetSettingsManager().LoadProject(str(path.with_suffix(".kicad_pro")), True)
b = p.LoadBoard(str(path))
fp = {f.GetReference(): f for f in b.GetFootprints()}


def pt(x, y):
    return p.VECTOR2I(round(float(x) * 1e6), round(float(y) * 1e6))


def xy(point):
    return round(point.x / 1e6, 6), round(point.y / 1e6, 6)


def net(name):
    if not b.FindNet(name):
        b.Add(p.NETINFO_ITEM(b, name))
    return b.FindNet(name)


def trace(name, side, a, c):
    if side == "V":
        t = p.PCB_VIA(b)
        t.SetPosition(a)
        t.SetLayerPair(p.F_Cu, p.B_Cu)
        t.SetDrill(300000)
        t.SetWidth(600000)
    else:
        t = p.PCB_TRACK(b)
        t.SetStart(a)
        t.SetEnd(c)
        t.SetLayer(p.F_Cu if side == "F" else p.B_Cu)
        t.SetWidth(200000)
    t.SetNet(net(name))
    b.Add(t)


def rows(file):
    return [row.split() for row in file.read_text().splitlines()]


places = {r: (x, y, d) for r, x, y, d in rows(here / "place.tsv")}
assert len(places) == 140


def prepare():
    assert len(fp) == 398
    sch = Path("section.kicad_sch")
    before, after = sch.read_text().split('(property "Reference" "PS2"', 1)
    s = (
        before
        + '(property "Reference" "PS2"'
        + after.replace("Converter_ACDC_MeanWell_IRM-20-xx_THT", "MPM30_ReviewOnly", 1)
    )
    s = s.replace("MPM-20-24", "MPM-30-24").replace(
        "SHUTDOWN STUDY - NO CONTROLLER", "UNIFIED STUDY - NO CONTROLLER"
    )

    def divider(text, marker):
        before, after = text.split(marker, 1)
        return before + marker + after.replace("RC1206FR-07220KL", "RC2512FK-07220KL", 1)

    s = divider(s, '(symbol "Native21:Part_R159"')
    s = divider(s, '(property "Reference" "R159"')
    before, after = s.split('(property "Reference" "R159"', 1)
    s = (
        before
        + '(property "Reference" "R159"'
        + after.replace("R_1206_3216Metric", "R_2512_6332Metric", 1)
    )
    sch.write_text(s)
    lib = Path("native21.kicad_sym")
    lib.write_text(
        divider(lib.read_text().replace("MPM-20-24", "MPM-30-24"), '(symbol "Part_R159"')
    )
    parts = {ref: (v, f) for ref, v, f, _ in rows(Path("new.tsv"))}
    pins = dict(rows(Path("pins.tsv")))
    pins.update({"TP14.1": "g_ha", "TP15.1": "g_la", "TP16.1": "g_hb", "TP17.1": "permit_safe"})
    for pin, n, _ in rows(here / "harness.tsv"):
        pins[pin] = n
        parts[pin.split(".")[0]] = (
            n,
            "temper:" + ("AC" if n in ("l_filt", "bridge_feed") else "Field") + "_Link_ReviewOnly",
        )
    # A rectangular envelope trial. Keep all mounting and datum coordinates.
    edges = [e for e in b.GetDrawings() if e.GetLayer() == p.Edge_Cuts]
    assert len(edges) == 6
    for e in edges:
        a, c = xy(e.GetStart()), xy(e.GetEnd())
        if a in [(91, 140), (290, 140)] and c in [(91, 140), (91, 190)]:
            b.Delete(e)
        if a == (91, 190):
            e.SetStart(pt(290, 190))
        if c == (290, 140):
            e.SetEnd(pt(290, 190))
    assert len([e for e in b.GetDrawings() if e.GetLayer() == p.Edge_Cuts]) == 4
    for z in list(b.Zones()):
        pol = z.Outline()
        if z.GetZoneName() in ("selv_gnd SELV island", "v3v3 SELV island"):
            pts = [xy(pol.CVertex(i)) for i in range(pol.FullPointCount())]
            j = pts.index((90.4, 189.4))
            assert pts[j + 1] == (90.4, 139.4)
            pol.SetVertex(j, pt(134, 189.4))
            pol.SetVertex(j + 1, pt(134, 157))
            for x, y in reversed([(194, 157), (194, 189.4), (214, 189.4), (214, 139.4)]):
                pol.InsertVertex(j + 2, pt(x, y))
        if z.GetZoneName() == "l_filt BR1.2-L1":
            # End the incoming pour on TP39. No copper link to BR1.2.
            assert pol.FullPointCount() == 18
            for i in range(13, 9, -1):
                pol.RemoveVertex(i)
            pol.SetVertex(10, pt(101, 9.8))
            pol.SetVertex(12, pt(101, 21))
            pol.SetVertex(13, pt(113.2, 21))
            z.SetZoneName("l_filt TP39-L1")
            add = p.ZONE(b)
            add.SetNet(net("bridge_feed"))
            add.SetZoneName("K2 return TP38-BR1.2")
            add.SetLayer(p.F_Cu)
            add.SetPadConnection(p.ZONE_CONNECTION_FULL)
            add.SetLocalClearance(p.FromMM(0.3))
            add.Outline().NewOutline()
            for x, y in [(87, 0.65), (94, 0.65), (94, 14.5), (87, 14.5)]:
                add.Outline().Append(pt(x, y))
            b.Add(add)
    # Shift the case and the bounded bleed escapes together with their tracks.
    for r, dy in [("PS2", 0.6)] + [("R" + str(i), 1.45) for i in range(22, 26)]:
        f = fp[r]
        for pad in f.Pads():
            for t in b.GetTracks():
                if pad.GetNetname() and t.GetNetname() == pad.GetNetname():
                    for get, setter in [(t.GetStart, t.SetStart), (t.GetEnd, t.SetEnd)]:
                        if get() == pad.GetPosition():
                            setter(get() + pt(0, dy))
        f.Move(pt(0, dy))
        for z in b.Zones():
            if z.GetZoneName().startswith("PE_" + r + "_"):
                z.Move(pt(0, dy))
    for r in ("R22", "R23", "R24", "R25", "C21"):
        fp[r].Reference().SetLayer(p.F_Fab)
    for t in b.GetDrawings():
        if isinstance(t, p.PCB_TEXT):
            if t.GetText().startswith("TEMPER POWER STAGE 120V"):
                t.SetText("TEMPER STUDY\nDO NOT ENERGIZE")
                t.SetPosition(pt(255, 170))
            if t.GetText().startswith("H2-H7:"):
                t.SetPosition(pt(255, 180))
            if t.GetText() == "~" and xy(t.GetPosition()) == (91.7, 9.8):
                t.SetPosition(pt(87.5, 9.8))
    # Dogleg around the fifth PS2 position, after clearing the moved J7 bank.
    for t in list(b.GetTracks()):
        if t.GetNetname() == "l_filt" and xy(t.GetStart()) == (112.6, 16.1):
            assert xy(t.GetEnd()) == (150.0, 16.1)
            t.SetEnd(pt(139.0, 16.1))
            for start, end in [((139, 16.1), (139.6, 16.7)), ((139.6, 16.7), (150.6, 16.7))]:
                tr = p.PCB_TRACK(b)
                tr.SetStart(pt(*start))
                tr.SetEnd(pt(*end))
                tr.SetWidth(400000)
                tr.SetNet(net("l_filt"))
                tr.SetLayer(p.B_Cu)
                b.Add(tr)
        elif t.GetNetname() == "l_filt" and xy(t.GetStart()) == (150.0, 16.1):
            t.SetStart(pt(150.6, 16.7))
    for r, f in fp.items():
        if r in parts:
            assert f.GetFPIDAsString() == parts[r][1], r
            f.SetValue(parts[r][0])
        if r in ("TP14", "TP15", "TP16", "TP17"):
            f.SetValue(pins[r + ".1"])
        for pad in f.Pads():
            pin = r + "." + pad.GetNumber()
            if pin in pins:
                pad.SetNet(net(pins[pin]))
    gates = {
        "pwm_ha": "g_ha",
        "pwm_la": "g_la",
        "pwm_hb": "g_hb",
        "pwm_lb": "g_lb",
        "permit": "permit_safe",
    }
    for t in list(b.GetTracks()):
        n = t.GetNetname()
        a, c = t.GetStart(), t.GetEnd()
        if n == "l_filt" and min(a.x, c.x) < 101300000:
            b.Delete(t)
        elif n == "v15_selv" and min(a.x, c.x) < 133967999:
            if max(a.x, c.x) > 133967999:
                assert a == pt(142.1, 123.6)
                t.SetEnd(pt(133.968, 131.732))
            else:
                b.Delete(t)
        elif n in gates:
            if min(a.y, c.y) > 140000000:
                b.Delete(t)
            else:
                if max(a.y, c.y) > 140000000:
                    assert a.x == c.x and a.y < c.y
                    t.SetEnd(p.VECTOR2I(a.x, 140000000))
                t.SetNet(net(gates[n]))
    for r, (x, y, d) in places.items():
        assert r not in fp
        val, fid = parts[r]
        group, model = fid.split(":")
        f = p.FootprintLoad(str(Path("candidate-libs", group + ".pretty").absolute()), model)
        assert f, r
        f.SetFPIDAsString(fid)
        f.SetReference(r)
        f.SetValue(val)
        f.SetOrientationDegrees(int(d))
        f.SetPosition(pt(x, y))
        f.Reference().SetLayer(p.F_Fab)
        if r.startswith("TP"):
            f.SetAttributes(
                f.GetAttributes()
                | p.FP_BOARD_ONLY
                | p.FP_EXCLUDE_FROM_BOM
                | p.FP_EXCLUDE_FROM_POS_FILES
            )
        else:
            ident = re.search(
                r'\(symbol \(lib_id "Native21:Part_' + r + r'"[^\n]*\(uuid "([^"]+)"', s
            )
            assert ident, r
            link = p.KIID_PATH()
            for key in ("333dfbd3-34f7-529a-9e72-7310ff2d001b", ident[1]):
                link.push_back(p.KIID(key))
            f.SetPath(link)
        b.Add(f)
        for pad in f.Pads():
            pad.SetNet(net(pins[r + "." + pad.GetNumber()]))
    b.GetTitleBlock().SetTitle("UNIFIED LAYOUT STUDY - NO SEQUENCER - DO NOT BUILD OR ENERGIZE")
    assert p.SaveBoard(str(path), b)


def obstacles():
    for f in sorted(fp.values(), key=lambda x: x.GetReference()):
        r = f.GetReference()
        box = f.GetBoundingBox(False, False)
        print("B", r, *xy(box.GetOrigin()), *xy(box.GetEnd()))
        for pad in f.Pads():
            box = pad.GetBoundingBox()
            print(
                "P",
                pad.GetNetname() or "-",
                r + "." + (pad.GetNumber() or "-"),
                "X" if pad.GetDrillSize().x else "F" if pad.IsOnLayer(p.F_Cu) else "B",
                *xy(pad.GetPosition()),
                *xy(box.GetSize()),
                int(r in places),
            )
    for t in b.GetTracks():
        via = isinstance(t, p.PCB_VIA)
        print(
            "T",
            t.GetNetname(),
            "X" if via else t.GetLayerName()[0],
            *xy(t.GetStart()),
            *xy(t.GetEnd()),
            (t.GetWidth(p.F_Cu) if via else t.GetWidth()) / 1e6,
        )


if sys.argv[1] == "prepare":
    prepare()
elif sys.argv[1] == "export":
    obstacles()
elif sys.argv[1] == "route":
    for name, layer, x, y, u, v in rows(Path("route.tsv")):
        trace(name, layer, pt(x, y), pt(u, v))
    assert p.SaveBoard(str(path), b)
else:
    raise ValueError(sys.argv[1])
