"""Export raw KiCad fields. All comparison and topology checks run in inspect.rs."""
import sys
from pathlib import Path
import xml.etree.ElementTree as ET

import pcbnew as k


def rows(filename):
    for net in ET.parse(filename).findall("./nets/net"):
        for pin in net.findall("node"):
            yield (pin.attrib["ref"], pin.attrib["pin"], net.attrib["name"], pin.attrib["pintype"])


def native(board):
    for fp in board.GetFootprints():
        yield ("part", fp.GetReference(), fp.GetValue(), fp.GetFPIDAsString(),
               *fp.GetPosition(), fp.GetOrientationDegrees(), fp.GetLayerName(), fp.GetPath().AsString())
        for pad in fp.Pads():
            yield ("pad", pad.m_Uuid.AsString(), fp.GetReference(), pad.GetNumber(),
                   pad.GetNetname(), *pad.GetPosition(), *pad.GetSize(), pad.GetOrientationDegrees())
    for track in board.GetTracks():
        yield ("route", track.m_Uuid.AsString(), track.GetClass(), track.GetNetname(),
               track.GetLayerName(), *track.GetStart(), *track.GetEnd(), track.GetWidth())
    for zone in board.Zones():
        yield ("zone", zone.m_Uuid.AsString(), zone.GetNetname(), zone.GetZoneName())


def emit(filename, records):
    with open(filename, "w", encoding="utf-8") as dest:
        for record in sorted(records):
            print(*record, sep="\t", file=dest)


assert Path(".scratch").is_file() and k.GetBuildVersion() == "10.0.4"
for folder in sys.argv[1:]:
    path = Path(folder)
    emit(path / "pins.tsv", rows(path / "endpoints.xml"))
    emit(path / "items.tsv", native(k.LoadBoard(str((path / "controller.kicad_pcb").resolve()))))
