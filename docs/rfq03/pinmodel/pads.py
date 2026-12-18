"""Read the pinned board in KiCad and call the owner's single-device current model."""
import sys
from pathlib import Path

import pcbnew

sys.path.insert(0, str(Path.cwd() / "tools"))
from verify_controller import MODELS, Netlist, v3v3_load

board = pcbnew.LoadBoard(str(Path.cwd() / "balanced/controller.kicad_pcb"))
watchdog = Netlist({}, {})
with open("pads.tsv", "w") as pads:
    for fp in sorted(board.GetFootprints(), key=lambda item: item.GetReference()):
        ref = fp.GetReference()
        if ref[0] not in "UCR":
            continue
        mpn, path = fp.GetFieldText("MPN"), fp.GetFieldText("SourceInstance")
        model = MODELS.get(mpn)
        for pad in fp.Pads():
            number, net = pad.GetNumber(), pad.GetNetname()
            if not number:
                continue
            role = model.pins.get(number, "-") if model else "?"
            pos = pad.GetPosition()
            print(ref, number, net, mpn, fp.GetValue(), path, role, pos.x, pos.y,
                  board.GetLayerName(fp.GetLayer()), int(fp.IsDNP()), sep="\t", file=pads)
            if ref == "U21":
                watchdog.refs[ref], watchdog.mpn[ref] = path, mpn
                watchdog.nets.setdefault(net, []).append((ref, number))
with open("tracks.tsv", "w") as tracks:
    for t in board.GetTracks():
        if t.GetLayer() == pcbnew.F_Cu and t.GetNetname() in ("v3v3", "selv_gnd"):
            a, b = t.GetStart(), t.GetEnd()
            print(t.GetNetname(), type(t).__name__, a.x, a.y, b.x, b.y, sep="\t", file=tracks)
rows, total = v3v3_load(watchdog, "U21 only", {})
print(len(rows), total, rows[0]["basis"], sep="\t")
