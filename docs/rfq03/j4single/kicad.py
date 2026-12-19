"""KiCad 10 project I/O for the J4 design study. Run in a new build folder."""

import sys
from pathlib import Path
from uuid import UUID, uuid5

import pcbnew as p

here = Path(__file__).resolve().parent
root = "333dfbd3-34f7-529a-9e72-7310ff2d001b"
board = Path("section.kicad_pcb")
sch = Path("section.kicad_sch")
rules = Path("section.kicad_dru")
lib = Path("native21.kicad_sym")
p.KIID.SeedGenerator(723 if sys.argv[1] == "route" else 722)
assert p.GetSettingsManager().LoadProject(str(Path("section.kicad_pro").absolute()), True)
b = p.LoadBoard(str(board.absolute()))
parts = [s.split() for s in (here / "parts.tsv").read_text().splitlines()]


def uid(tag):
    return str(uuid5(UUID(root), "single-j4/" + tag))


def point(x, y):
    return p.VECTOR2I(round(float(x) * 1e6), round(float(y) * 1e6))


def net(name):
    if not b.FindNet(name):
        b.Add(p.NETINFO_ITEM(b, name))
    return b.FindNet(name)


def insert(text, old, new):
    assert text.count(old) == 1, old
    return text.replace(old, new)


def sheet_and_footprints():
    s = sch.read_text()
    for old, new, x in [
        ("v15_selv", "bias_good", "848.3600 1176.0200"),
        ("permit", "permit_safe", "619.7600 495.3000"),
        ("permit", "permit_safe", "1648.4600 495.3000"),
    ]:
        a = f'global_label "{old}" (shape bidirectional) (at {x}'
        s = insert(s, a, a.replace(old, new))
    s = insert(s, "21-candidate", "J4-B STUDY ONLY - DO NOT BUILD")
    s = insert(s, "2160 1400", "2160 1700")
    defs, items = [], []
    for idx, (ref, value, x, y, names, *nets) in enumerate(parts):
        pins = names.split(",")
        assert len(nets) == len(pins)
        fp = {
            "R": "Resistor_SMD:R_0603_1608Metric",
            "C": "Capacitor_SMD:C_0603_1608Metric",
            "U": {
                8: "Package_SO:SSOP-8_2.95x2.8mm_P0.65mm",
                3: "Package_TO_SOT_SMD:SOT-23",
                5: "Package_TO_SOT_SMD:SOT-23-5",
                6: "Package_TO_SOT_SMD:SOT-23-6",
            }.get(len(pins)),
        }[ref[0]]
        group, model = fp.split(":")
        f = p.FootprintLoad(str(Path("candidate-libs", group + ".pretty").absolute()), model)
        f.SetFPIDAsString(fp)
        f.SetReference(ref)
        f.SetValue(value)
        f.SetPosition(point(x, y))
        f.Reference().SetLayer(p.F_Fab)
        path = p.KIID_PATH()
        for key in (root, uid(ref)):
            path.push_back(p.KIID(key))
        f.SetPath(path)
        b.Add(f)
        for pad in f.Pads():
            pad.SetNet(net(nets[int(pad.GetNumber()) - 1]))
        # Same global-label convention and 1.27 mm grid as the pinned sheet.
        cx, cy = 76.2 + idx % 9 * 215.9, 1397 + idx // 9 * 76.2

        def fields(a, c, values):
            return "".join(
                f'(property "{k}" "{v}" (at {a:.4f} {c + dy:.4f} 0) (effects (font (size 1.27 1.27)){hide}))\n'
                for k, v, dy, hide in zip(  # noqa: B905 - KiCad embeds Python 3.9
                    ("Reference", "Value", "Footprint", "Datasheet"),
                    values,
                    (-15.24, 15.24, 0, 0),
                    ("", "", " hide", " hide"),
                )
            )

        sym = f'(symbol "Part_{ref}" (pin_names (offset 0.508)) (in_bom yes) (on_board yes)\n'
        sym += fields(0, 0, [ref[0], value, "", ""])
        sym += f'(symbol "Part_{ref}_0_1" (rectangle (start -12.7 -12.7) (end 12.7 12.7) (stroke (width 0.254) (type default)) (fill (type background))))\n(symbol "Part_{ref}_1_1"\n'
        inst = f'(symbol (lib_id "Native21:Part_{ref}") (at {cx:.4f} {cy:.4f} 0) (unit 1) (in_bom yes) (on_board yes) (dnp no) (uuid "{uid(ref)}")\n'
        inst += fields(cx, cy, [ref, value, fp, ""])
        for j, pin in enumerate(pins):
            n = nets[j]
            half = (len(pins) + 1) // 2
            left = j < half
            dx = -15.24 if left else 15.24
            dy = 2.54 * ((half if left else len(pins) - half) - 1 - 2 * (j % half))
            typ = (
                "passive"
                if ref[0] != "U" or pin in ("NC", "Cext", "RCext")
                else "power_in"
                if pin in ("VDD", "VCC", "GND")
                else "output"
                if pin in ("Y", "Q", "~{Q}", "~{RESET}")
                else "input"
            )
            sym += f'(pin {typ} line (at {dx:.4f} {dy:.4f} {0 if left else 180}) (length 2.54) (name "{pin}" (effects (font (size 1.016 1.016)))) (number "{j + 1}" (effects (font (size 1.016 1.016)))))\n'
            inst += f'(pin "{j + 1}" (uuid "{uid(ref + "/pin/" + str(j))}"))'
            items.append(
                f'(global_label "{n}" (shape bidirectional) (at {cx + dx:.4f} {cy - dy:.4f} {180 if left else 0}) (effects (font (size 1.016 1.016)) (justify left)) (uuid "{uid(ref + "/net/" + str(j))}"))'
            )
        defs.append(sym + "))")
        items.append(
            inst + f'(instances (project "section" (path "/{root}" (reference "{ref}") (unit 1)))))'
        )
    addition = "\n".join(defs)
    lib.write_text(lib.read_text().rstrip()[:-1] + "\n" + addition + ")\n")
    s = insert(
        s,
        "(lib_symbols ",
        "(lib_symbols "
        + addition.replace('(symbol "Part_', '(symbol "Native21:Part_', 1).replace(
            '\n(symbol "Part_', '\n(symbol "Native21:Part_'
        )
        + "\n",
    )
    # Only top-level symbol names are qualified in embedded libraries.
    for ref, *_ in parts:
        for suffix in ["_0_1", "_1_1"]:
            s = s.replace(f'"Native21:Part_{ref}{suffix}"', f'"Part_{ref}{suffix}"')
    sch.write_text(insert(s, "(sheet_instances ", "\n".join(items) + "\n(sheet_instances "))
    selvs = sorted(
        {
            n
            for row in parts
            for n in row[5:]
            if n.startswith("j4_") or n in ("bias_good", "permit_safe")
        }
    )
    cond = "A.NetName == 'permit'"
    rules.write_text(
        insert(rules.read_text(), cond, cond + "".join(f" || A.NetName == '{n}'" for n in selvs))
    )


def track(name, layer, a, c, width=0.2):
    t = p.PCB_VIA(b) if layer == "V" else p.PCB_TRACK(b)
    if layer == "V":
        t.SetPosition(a)
        t.SetLayerPair(p.F_Cu, p.B_Cu)
        t.SetDrill(300000)
        width = 0.6
    else:
        t.SetStart(a)
        t.SetEnd(c)
        t.SetLayer(p.F_Cu if layer == "F" else p.B_Cu)
    t.SetWidth(round(width * 1e6))
    t.SetNet(net(name))
    b.Add(t)


def prep():
    sheet_and_footprints()
    for ref, pin, old, new in [
        ("J4", "1", "v15_selv", "bias_good"),
        ("R6", "1", "permit", "permit_safe"),
        ("R14", "1", "permit", "permit_safe"),
        ("TP17", "1", "permit", "permit_safe"),
    ]:
        f = b.FindFootprintByReference(ref)
        pad = f.FindPadByNumber(pin)
        assert pad.GetNetname() == old
        pad.SetNet(net(new))
        if ref == "TP17":
            f.SetValue(new)
    for t in list(b.GetTracks()):
        a, c = t.GetStart(), t.GetEnd()
        if t.GetNetname() == "v15_selv":
            if min(a.x, c.x) < 133967999:
                if max(a.x, c.x) > 133967999:
                    assert a == point(142.1, 123.6)
                    t.SetEnd(point(133.968, 131.732))
                else:
                    b.Remove(t)
        elif t.GetNetname() == "permit":
            if max(a.y, c.y) < 150000000:
                t.SetNet(net("permit_safe"))
            elif min(a.y, c.y) < 150000000:
                assert a == point(44.3, 131.4) and c == point(44.3, 170.8)
                t.SetStart(point(44.3, 154))
                track("permit_safe", "B", point(44.3, 131.4), point(44.3, 148), 0.3)
    p.SaveBoard(str(board.absolute()), b)


def export():
    new = {row[0] for row in parts}
    for f in b.GetFootprints():
        for pad in f.Pads():
            pos = pad.GetPosition()
            if pos.x > 51e6 or pos.y < 120e6:
                continue
            bb = pad.GetBoundingBox()
            print(
                "P",
                pad.GetNetname() or "-",
                f.GetReference(),
                pad.GetNumber() or "-",
                pos.x,
                pos.y,
                bb.GetWidth(),
                bb.GetHeight(),
                "X" if pad.GetDrillSize().x else "F" if pad.IsOnLayer(p.F_Cu) else "B",
                int(f.GetReference() in new),
                pad.GetRoundRectCornerRadius(p.F_Cu)
                if f.GetReference() in new and pad.GetShape(p.F_Cu) == p.PAD_SHAPE_ROUNDRECT
                else 0,
            )
    for t in b.GetTracks():
        a, c = t.GetStart(), t.GetEnd()
        if min(a.x, c.x) > 51e6 or max(a.y, c.y) < 120e6:
            continue
        print(
            "T",
            t.GetNetname(),
            "X" if isinstance(t, p.PCB_VIA) else t.GetLayerName()[0],
            a.x,
            a.y,
            c.x,
            c.y,
            t.GetWidth(p.F_Cu) if isinstance(t, p.PCB_VIA) else t.GetWidth(),
        )


if sys.argv[1] == "prep":
    prep()
elif sys.argv[1] == "export":
    export()
elif sys.argv[1] == "route":
    for line in Path("route.tsv").read_text().splitlines():
        n, layer, x, y, u, v = line.split()
        track(n, layer, point(x, y), point(u, v))
    p.SaveBoard(str(board.absolute()), b)
elif sys.argv[1] == "refill":
    assert b.BuildConnectivity()
    for z in b.Zones():
        if not z.GetIsRuleArea():
            z.UnFill()
    assert p.ZONE_FILLER(b).Fill(b.Zones())
    assert b.BuildConnectivity()
    graph = b.GetConnectivity()
    graph.RecalculateRatsnest()
    print("unconnected", graph.GetUnconnectedCount(False))
    assert p.SaveBoard(str(board.absolute()), b)
