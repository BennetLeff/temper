"""Read this KiCad 10.0.4 X2 subset and reuse the U357 projection algorithms."""
from pathlib import Path
import re
import runpy

import pcbnew as k

NET = "BIAS_GOOD_RB"
COPPER = "controller.kicad_pcb"
HERE = Path(__file__).resolve().parent
assert k.GetBuildVersion() == "10.0.4" and Path(".scratch").is_file()


def artwork(name, layer):
    lines = Path("plots/controller-" + name).read_text().splitlines()
    for tag in ["%TF.GenerationSoftware,KiCad,Pcbnew,10.0.4*%", "%MOMM*%", "%LPD*%",
                "%TF.FilePolarity,Positive*%", "%FSLAX46Y46*%",
                "%TF.FileFunction,Copper," + layer + "*%"]:
        assert tag in lines
    assert lines[-1] == "M02*"
    assert not any(line.startswith(("%LPC", "G02", "G03", "G91", "%SR")) for line in lines)
    return lines


def rings(name, layer, count, target):
    # The two inner planes consist entirely of straight, closed selv_gnd regions.
    net = ring = None
    rows = []
    for line in artwork(name, layer):
        if line == "G36*":
            assert ring is None and net == "selv_gnd"
            ring = []
        elif line == "G37*":
            assert ring and len(ring) > 3 and ring[0] == ring[-1]
            rows.append(" ".join(ring))
            ring = None
        elif ring is not None and line != "G01*":
            m = re.fullmatch(r"X(\d+)Y-(\d+)D0([12])\*", line)
            assert m and m[3] == ("1" if ring else "2"), line
            ring.append(m[1] + "," + m[2])
        elif line.startswith("%TO.N,"):
            net = line[6:-2]
        elif line in ("%TD*%", "%TD.N*%"):
            net = None
    assert ring is None and len(rows) == count
    target.write_text("\n".join(rows) + "\n")


def strokes(name, layer):
    selected = False
    aperture = start = None
    widths = {}
    rows = []
    for line in artwork(name, layer):
        if line.startswith("%TO.N,") or line in ("%TD*%", "%TD.N*%"):
            selected = line == "%TO.N," + NET + "*%"
            start = None
        elif line.startswith("%ADD") and "C," in line:
            key, width = line[4:-2].split("C,")
            widths[key] = int(width.replace(".", ""))
        elif line.startswith("D"):
            aperture = line[1:-1]
        elif selected and line.startswith("X"):
            m = re.fullmatch(r"X(\d+)Y-(\d+)D0([123])\*", line)
            assert m, line
            end = int(m[1]), int(m[2])
            if m[3] == "1":
                assert start and widths[aperture] == 150000
                rows.append((*start, *end))
            start = None if m[3] == "3" else end
    return sorted(rows)


def bounds(board, lib, main, layer, inner, nominal):
    # Independently locate every nominal box with the same terminal subtraction.
    items = [o for o in board.GetTracks() if o.GetNetname() == NET]
    pads = [o for o in board.GetPads() if o.GetNetname() == NET]
    assert all(not p.IsOnLayer(inner) for p in pads)
    vias = sorted((o.GetPosition().x, o.GetPosition().y, o)
                  for o in items if isinstance(o, k.PCB_VIA))
    tracks = sorted((o.GetStart().x, o.GetStart().y, o.GetEnd().x, o.GetEnd().y)
                    for o in items if not isinstance(o, k.PCB_VIA) and o.GetLayer() == layer)
    name, identity = ("F_Cu.gtl", "L1,Top") if layer == k.F_Cu else ("B_Cu.gbl", "L6,Bot")
    assert tracks == strokes(name, identity)
    actual = k.SHAPE_POLY_SET()
    for item in sorted((o for o in items if not isinstance(o, k.PCB_VIA) and o.GetLayer() == layer),
                       key=lambda o: (o.GetStart().x, o.GetStart().y, o.GetEnd().x, o.GetEnd().y)):
        actual.BooleanAdd(lib["shape"](item, layer, 0))
    for pad in sorted(pads, key=lambda o: (o.GetPosition().x, o.GetPosition().y)):
        if pad.IsOnLayer(layer):
            actual.BooleanAdd(lib["shape"](pad, layer, 0))
    assert len(vias) == 4
    for _, _, via in vias:
        actual.BooleanSubtract(lib["shape"](via, inner, 200000, True))
    actual.BooleanSubtract(main)
    assert (actual.OutlineCount(), f"{actual.Area() / 1e12:.9f}") == nominal
    for i in range(actual.OutlineCount()):
        part = actual.Subset(i, i + 1)
        box = part.BBox()
        x, y, w, h = box.GetX(), box.GetY(), box.GetWidth(), box.GetHeight()
        near = any(max(abs(x-a), abs(x+w-a), abs(y-b), abs(y+h-b)) <= 600000
                   for a, b, _ in vias)
        yield (board.GetLayerName(layer), x, y, w, h, f"{part.Area()/1e12:.9f}", int(near))


def save(name, rows):
    Path(name).write_text("".join("\t".join(map(str, row)) + "\n" for row in rows))


def inspect():
    board = k.LoadBoard(str(Path(COPPER).resolve()))
    analog = (HERE.parent / "clock/nets.tsv").read_text().splitlines()
    assert len(analog) == 22
    clocks = ["UI_SCK", "RTD_SCK", "J7_SCK"]
    legacy, feedback, boxes = [], [], []
    for source, inner, layers, nets, file, number, count in [
        ("project", k.In1_Cu, (k.F_Cu, k.In2_Cu), analog + clocks, "In1_Cu.g1", 2, 91),
        ("clock", k.In4_Cu, (k.In3_Cu, k.B_Cu), clocks, "In4_Cu.g4", 5, 31),
    ]:
        lib = runpy.run_path(f"../adapters/{source}.py")
        target = Path(source + ".rings")
        rings(file, f"L{number},Inr", count, target)
        plane = lib["fill_from_plot"](target, board)
        main = max((plane.Subset(i, i+1) for i in range(plane.OutlineCount())), key=lambda p: p.Area())
        assert main.Area() > 13000e12
        for net in nets + ["bias_good_j16", NET]:
            for layer in layers:
                results = lib["project"](board, main, net, layer)
                records = legacy if net in nets else feedback
                records.append(("balanced", net, board.GetLayerName(layer), *results))
                if net == NET and layer in (k.F_Cu, k.B_Cu):
                    boxes.extend(bounds(board, lib, main, layer, inner, results[2:4]))
    assert len(feedback) == 8 and len(legacy) == 56
    save("planes.tsv", legacy)
    save("feedback.tsv", feedback)
    save("bounds.tsv", sorted(boxes))


if __name__ == "__main__":
    inspect()
