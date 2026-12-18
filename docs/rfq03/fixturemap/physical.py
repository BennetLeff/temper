"""Read actual front contacts and clearance on this exact KiCad revision. Units are nm."""
from collections import defaultdict
import csv
from math import hypot
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

import pcbnew as k

assert k.GetBuildVersion() == "10.0.4"
board = k.LoadBoard(str(Path("controller.kicad_pcb").resolve()))
xml = ET.parse("fresh.xml")
sheet = {n.get("name"): sorted(node.get("ref") + "." + node.get("pin") for node in n)
         for n in xml.findall("nets/net")}
copper = defaultdict(list)
for pad in board.GetPads():
    if pad.GetNumber():
        copper[pad.GetNetname()].append(pad.GetParentFootprint().GetReference() + "." + pad.GetNumber())
parts = {"U4": "ESP32-S3-WROOM-1U-N8", "U8": "TCA9555PWR", "U52": "EMC2301-1-ACZL-TR",
         "J11": "TC2050-IDC-NL-LAND", "R20": "RC0603FR-07100KL", "R110": "RC0603FR-07100KL",
         "R109": "RC0603FR-0710KL", "R111": "RC0603FR-074K7L", "C91": "CL10A105KB8NNNC"}
for ref, part in parts.items():
    comp = xml.find(f"components/comp[@ref='{ref}']")
    assert comp.findtext("value") == part
    assert board.FindFootprintByReference(ref).GetValue() == part
for name, endpoints in {
    "MCU_EN": "C91.1 J11.2 R109.2 U4.3",
    "I2C_SCL_BOOT": "J11.3 R111.2 U4.27 U52.2 U8.22",
    "UART0_TX": "J11.4 U4.37", "USB_DN": "J11.6 U4.13", "USB_DP": "J11.7 U4.14",
    "p9": "J11.9", "p10": "J11.10", "UI_MISO": "R115.1 U4.36", "J7_MISO": "J7.7 R115.2 U38.4",
    "FAN_PWM": "R20.1 R21.1 U4.16", "UI_DC": "R110.1 R118.1 U4.26",
}.items():
    assert sorted(endpoints.split()) == sheet[name] == sorted(copper[name]), name
for rail, items in [("selv_gnd", "J11.5 J11.8 C91.2 R110.2 R20.2"), ("v3v3", "J11.1 R109.1 R111.1")]:
    assert all(set(items.split()) <= set(source[rail]) for source in (sheet, copper))
assert not ({"VBUS", "USB_VBUS"} & set(sheet))
j = board.FindFootprintByReference("J11")
assert j.GetFPIDAsString() == "Connector:Tag-Connect_TC2050-IDC-NL_2x05_P1.27mm_Vertical"
assert not j.IsFlipped() and j.GetOrientationDegrees() == 90
assert j.IsExcludedFromBOM() and j.IsExcludedFromPosFiles()
assert j.GetPosition() == k.VECTOR2I(196000000, 91000000)
pads = {int(p.GetNumber()): p for p in j.Pads() if p.GetNumber()}
assert set(pads) == set(range(1, 11))
guides = set()
for p in j.Pads():
    if p.GetNumber():
        continue
    assert p.GetAttribute() == k.PAD_ATTRIB_NPTH and p.GetDrillSize() == k.VECTOR2I(990600, 990600)
    guides.add((p.GetPosition().x, p.GetPosition().y))
assert guides == {(196000000, 94810000), (194984000, 87190000), (197016000, 87190000)}

locations = {}
for row in csv.DictReader((Path(__file__).parent / "contacts.tsv").open(), delimiter="\t"):
    i, net = int(row["contact"]), row["net"]
    pad = pads[i]
    assert pad.GetNetname() == net and f"J11.{i}" in sheet[net]
    for data in (sheet, copper):
        assert sorted(node[3:] for node in data[net] if node.startswith("U4.")) == (
            [] if row["module_pad"] == "-" else row["module_pad"].split(","))
    assert pad.GetShape() == k.PAD_SHAPE_CIRCLE and pad.GetSize() == k.VECTOR2I(787400, 787400)
    assert pad.GetDrillSize() == k.VECTOR2I(0, 0)
    assert set(pad.GetLayerSet().Seq()) == {k.F_Cu, k.F_Mask}
    assert pad.GetSolderMaskExpansion(k.F_Mask) == 0
    point = pad.GetPosition()
    xy = (point.x, point.y)
    assert xy == tuple(round(float(row[label])*1e6) for label in ("board_x_mm", "board_y_mm"))
    # Top view with the single guide at the foot and paired guides at the head.
    assert xy == (196000000 + (635000 if i <= 5 else -635000), 93540000 - 1270000*min(i-1, 10-i))
    locations[i] = xy
assert len(locations) == 10


def distance(p, a, b):
    u, v = b.x - a.x, b.y - a.y
    dx, dy = p[0] - a.x, p[1] - a.y
    t = max(0, min(1, (dx*u + dy*v) / (u*u + v*v))) if u or v else 0
    return hypot(dx - t*u, dy - t*v)


radius = 393700
exits = set()
via_gap = drill_gap = routing_gap = float("inf")
via7 = float("inf")
for track in board.GetTracks():
    assert track.GetNetname() not in {"p9", "p10"}
    if not track.IsOnLayer(k.F_Cu):
        continue
    a, b = track.GetStart(), track.GetEnd()
    via = isinstance(track, k.PCB_VIA)
    width = track.GetWidth(k.F_Cu) if via else track.GetWidth()
    assert (via or track.GetClass() == "PCB_TRACK") and width > 0
    # The central no-copper strip is the rectangle from the C53 service screen.
    assert (max(a.x, b.x) + width/2 < 195758700 or min(a.x, b.x) - width/2 > 196241300
            or max(a.y, b.y) + width/2 < 87393200 or min(a.y, b.y) - width/2 > 94606800)
    for number, point in locations.items():
        gap = distance(point, a, b) - radius
        if via:
            via_gap = min(via_gap, gap - width/2)
            drill_gap = min(drill_gap, gap - track.GetDrillValue()/2)
            if number == 7:
                via7 = min(via7, gap - width/2)
        elif point in ((a.x, a.y), (b.x, b.y)):
            assert track.GetNetname() == pads[number].GetNetname()
            other = b if point == (a.x, a.y) else a
            assert (other.x > point[0] if number <= 5 else other.x < point[0])
            exits.add(number)
            continue
        routing_gap = min(routing_gap, gap - width/2)
assert exits == set(range(1, 9))
fill_gap = min(z.GetFilledPolysList(k.F_Cu).Distance(p.GetPosition()) - radius
               for z in board.Zones() if not z.GetIsRuleArea() and z.IsOnLayer(k.F_Cu) for p in pads.values())
gaps = via_gap, drill_gap, routing_gap, fill_gap
assert round(via7) == 789245
assert min(gaps) >= 508000 and gaps == (671300, 821300, 671300, 671300), gaps
print(sys.argv[1], "10 lands, 3 guides. Via/drill/route/fill minimum gaps (mm)",
      *(f"{g/1e6:.6f}" for g in gaps), f"pad 7 nearest via {via7/1e6:.6f} mm")
