"""KiCad 10.0.4 adapter for project-local footprints, copper pours and connectivity."""

import re
import sys
from pathlib import Path

import pcbnew as k

stem, task = sys.argv[1:]
project = Path(stem + ".kicad_pro").resolve()
assert k.GetBuildVersion() == "10.0.4"
assert k.GetSettingsManager().LoadProject(str(project), True)
board = k.LoadBoard(str(project.with_suffix(".kicad_pcb")))


def opens():
    assert board.BuildConnectivity()
    graph = board.GetConnectivity()
    graph.RecalculateRatsnest()
    return graph.GetUnconnectedCount(False)


def polygons():
    return {
        (z.m_Uuid.AsString(), z.GetNetname(), layer): k.SHAPE_POLY_SET(z.GetFilledPolysList(layer))
        for z in board.Zones()
        if not z.GetIsRuleArea()
        for layer in z.GetLayerSet().Seq()
        if layer in board.GetEnabledLayers().CuStack()
    }


def refill():
    saved_opens = opens()
    saved = polygons()
    for z in board.Zones():
        if not z.GetIsRuleArea():
            z.UnFill()
    empty = polygons()
    filler = k.ZONE_FILLER(board)
    assert filler.Fill(board.Zones())
    rebuilt = polygons()
    assert saved.keys() == empty.keys() == rebuilt.keys()
    for key, before in saved.items():
        assert empty[key].Area() == 0
        delta = k.SHAPE_POLY_SET(before)
        delta.BooleanXor(rebuilt[key])
        assert delta.OutlineCount() == 0 and delta.Area() == 0, key
    largest = max(saved, key=lambda key: saved[key].Area())
    probe = k.SHAPE_POLY_SET(rebuilt[largest])
    probe.Move(k.VECTOR2I(1000, 0))
    probe.BooleanXor(saved[largest])
    assert probe.OutlineCount() > 0 and probe.Area() > 0
    print("zone layers", len(saved), "opens before and after", saved_opens, opens())
    assert k.SaveBoard(str(Path("out", stem + ".kicad_pcb").resolve()), board)


def footprints():
    # Deliberately restrict lookup to the project table. These pinned files
    # use a single local KiCad path per line. Reject other table syntax.
    text = Path("fp-lib-table").read_text()
    pattern = r'\(lib \(name "([^"]+)"\)\s*\(type "KiCad"\)\s*\(uri "\$\{KIPRJMOD\}/([^"]+)"\)'
    mapping = dict(re.findall(pattern, text))
    assert len(mapping) == text.count("(lib ") > 0
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        key, colon, item = fp.GetFPIDAsString().partition(":")
        if not colon:
            assert fp.IsBoardOnly()
            print("bare", key)
            continue
        if key not in mapping:
            print("missing", ref, key)
            continue
        folder = Path(mapping[key]).resolve()
        assert folder.is_relative_to(project.parent)
        assert (folder / (item + ".kicad_mod")).is_file()
        lib = k.FootprintLoad(str(folder), item)
        if fp.FootprintNeedsUpdate(lib):
            if ref in ("FID1", "FID2", "FID3") and stem == "controller":
                # The placement and board-only flags belong to these instances.
                assert lib.GetAttributes() ^ fp.GetAttributes() == (
                    k.FP_BOARD_ONLY | k.FP_EXCLUDE_FROM_POS_FILES
                )
                lib.SetAttributes(fp.GetAttributes())
                assert not fp.FootprintNeedsUpdate(lib)
                print("attributes", ref)
            else:
                print("different", ref)
        else:
            print("match", ref)
        if ref == "U26" and stem == "section":
            # Increase a pad width in memory to exercise the comparison.
            pad = next(p for p in lib.Pads() if p.GetNumber() == "1")
            size = pad.GetSize()
            pad.SetSize(k.VECTOR2I(size.x + 100000, size.y))
            assert fp.FootprintNeedsUpdate(lib)
            print("detected", ref)


if task == "refill":
    refill()
else:
    assert task == "library"
    footprints()
