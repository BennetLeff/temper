"""Transport only. Export native board and schematic records for the Rust checker."""

import csv
import sys
from pathlib import Path
from xml.etree import ElementTree

import pcbnew

if pcbnew.GetBuildVersion() != "10.0.4":
    raise SystemExit("Expected pcbnew 10.0.4")
section, controller = sys.argv[1:]
for name, source in (("section", section), ("controller", controller)):
    board = pcbnew.LoadBoard(source)
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            print(
                name,
                "pcb",
                fp.GetReference(),
                pad.GetNumber(),
                fp.GetValue(),
                pad.GetNetname(),
                "-",
                "-",
                sep="\t",
            )
    doc = ElementTree.parse(name + ".xml")
    values = {el.attrib["ref"]: el.findtext("value") for el in doc.findall("components/comp")}
    for net in doc.findall("nets/net"):
        for node in net.findall("node"):
            ref = node.attrib["ref"]
            print(
                name,
                "sch",
                ref,
                node.attrib["pin"],
                values[ref],
                net.attrib["name"],
                node.get("pinfunction", "-"),
                node.get("pintype", "-"),
                sep="\t",
            )
with Path("bom.csv").open(encoding="utf-8-sig", newline="") as handle:
    for row in csv.DictReader(handle):
        for ref in row["Designator"].split(","):
            print(
                "controller",
                "bom",
                ref,
                "-",
                row["Comment"],
                row["LCSC Part #"],
                "-",
                "-",
                sep="\t",
            )
