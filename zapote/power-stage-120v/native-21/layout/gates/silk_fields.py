#!/usr/bin/env python3
"""Gate: no footprint field other than the reference designator prints on the silkscreen.

    KICAD_PY silk_fields.py BOARD.kicad_pcb [--json OUT]   ->  exit 0 PASS, 1 FAIL

The s57 board of record (25596d8e) shipped with board_only21.py's two provenance fields (SourceInstance, MPN) visible on
F.SilkS on all 72 board-only footprints (test points, holes, fiducials): the uploaded silk Gerber printed
"board-only (no part)" and "board-only:TPnn" over every test-point label (found 2026-11-28 by the cross-board visual
pass). DRC, DFM and the fab review all passed it: none of them reads text. This gate counts every visible field on
F.SilkS / B.SilkS whose name is not Reference; a property the layout means to print belongs on the board as text, not
as a footprint field.
"""
import json
import sys

import pcbnew

SILK = {"F.Silkscreen", "B.Silkscreen"}
ALLOWED = {"Reference"}


def offenders(path):
    b = pcbnew.LoadBoard(path)
    out = []
    for fp in b.GetFootprints():
        for f in fp.GetFields():
            if f.IsVisible() and f.GetName() not in ALLOWED and b.GetLayerName(f.GetLayer()) in SILK and f.GetText().strip():
                out.append({"ref": fp.GetReference(), "field": f.GetName(), "text": f.GetText(), "layer": b.GetLayerName(f.GetLayer())})
    return out


def main():
    path = sys.argv[1]
    bad = offenders(path)
    res = {"board": path, "visible_non_reference_silk_fields": len(bad), "first": bad[:10], "status": "PASS" if not bad else "FAIL"}
    if "--json" in sys.argv:
        open(sys.argv[sys.argv.index("--json") + 1], "w").write(json.dumps(res, indent=1) + "\n")
    print(f"SILK FIELDS {res['status']}: {len(bad)} visible non-reference fields on silk")
    sys.exit(0 if not bad else 1)


if __name__ == "__main__":
    main()
