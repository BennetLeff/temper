"""Transport pin identities and positions without relying on KiCad net codes."""

import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pcbnew as p

for role, path in (("old", sys.argv[1]), ("new", "section.kicad_pcb"), ("r8", sys.argv[2])):
    pcb = p.LoadBoard(str(Path(path).absolute()))
    for f in pcb.GetFootprints():
        ref = f.GetReference()
        if role == "r8" and ref != "J4":
            continue
        for pad in f.Pads():
            if not pad.GetNumber():
                continue
            pos = pad.GetPosition()
            print(
                role,
                ref + "." + pad.GetNumber(),
                pad.GetNetname(),
                f.GetValue(),
                f.GetFPIDAsString(),
                pos.x,
                pos.y,
                sep="\t",
            )
for role in ("old", "new"):
    xml = ET.parse(role + ".xml")
    for net in xml.findall("nets/net"):
        for pin in net.findall("node"):
            print(role + "sch", pin.get("ref") + "." + pin.get("pin"), net.get("name"), sep="\t")
