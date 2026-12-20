"""Read KiCad board objects after serialization and zone refill."""

from pathlib import Path

import pcbnew as p

assert p.GetSettingsManager().LoadProject(str(Path("section.kicad_pro").absolute()), True)
b = p.LoadBoard(str(Path("section.kicad_pcb").absolute()))
assert b.BuildConnectivity()
graph = b.GetConnectivity()
graph.RecalculateRatsnest()
print("unconnected", graph.GetUnconnectedCount(False))
for f in b.GetFootprints():
    name = f.GetReference()
    x = f.GetPosition()
    print(
        "body",
        name,
        x.x,
        x.y,
        f.GetOrientationDegrees(),
        f.GetValue(),
        f.GetFPIDAsString(),
        sep="\t",
    )
    for pad in f.Pads():
        if pad.GetNumber() or name == "PS2":
            a = pad.GetPosition()
            print(
                "pin",
                name + "." + pad.GetNumber(),
                pad.GetNetname(),
                a.x,
                a.y,
                pad.GetDrillSize().x,
                sep="\t",
            )
for z in b.Zones():
    if z.GetZoneName() not in {
        "hv_ret trunk",
        "n_filt BR1.3-L1-C2",
        "bus_p trunk",
        "rect_p BR1.1-J7",
        "rect_n BR1.4-J9",
        "sw_a Q2.3-T1.1",
    }:
        continue
    for lay in z.GetLayerSet().Seq():
        shape = z.GetFilledPolysList(lay)
        for i in range(shape.OutlineCount()):
            ring = shape.Outline(i)
            print(
                "zone",
                z.GetNetname(),
                lay,
                *[
                    str(ring.CPoint(j).x) + "," + str(ring.CPoint(j).y)
                    for j in range(ring.PointCount())
                ],
                sep="\t",
            )
