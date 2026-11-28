#!/usr/bin/env python3
"""Copper metrics of the built boards: per-net routed track length and via count, totals, silk reference count.

    KIKIT_PY layout/metrics.py OUT.json [PCB_DIR]

Used to compare a layout change before and after (DECISIONS U34: a change after review must be better on every count).
"""
from __future__ import annotations

import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import pcbnew

UNIT = Path(__file__).resolve().parents[1]


def board_metrics(path: Path) -> dict:
    b = pcbnew.LoadBoard(str(path))
    mm = pcbnew.ToMM
    length = defaultdict(float)
    vias = defaultdict(int)
    for t in b.GetTracks():
        n = t.GetNetname()
        if t.Type() == pcbnew.PCB_VIA_T:
            vias[n] += 1
        else:
            length[n] += math.dist((mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetEnd().x), mm(t.GetEnd().y)))
    nets = sorted(set(length) | set(vias))
    silk_refs = 0
    for fp in b.GetFootprints():
        for it in fp.GraphicalItems():
            if it.GetClass() == "PCB_TEXT" and it.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS) and it.IsVisible() \
                    and it.GetText() in ("${REFERENCE}", fp.GetReference()):
                silk_refs += 1
        r = fp.Reference()
        if r.IsVisible() and r.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS):
            silk_refs += 1
    return {"nets": {n: {"track_mm": round(length[n], 2), "vias": vias[n]} for n in nets},
            "track_mm_total": round(sum(length.values()), 1), "vias_total": sum(vias.values()),
            "signal_track_mm": round(sum(v for k, v in length.items() if k not in ("GND", "V3V3")), 1),
            "signal_vias": sum(v for k, v in vias.items() if k not in ("GND", "V3V3")),
            "silk_reference_designators": silk_refs,
            "parts": sum(1 for fp in b.GetFootprints() if not fp.IsBoardOnly())}


def main():
    out = Path(sys.argv[1])
    d = Path(sys.argv[2]) if len(sys.argv) > 2 else UNIT / "pcb"
    res = {name: board_metrics(d / f"{name}.kicad_pcb") for name in ("ui", "tab")}
    out.write_text(json.dumps(res, indent=1, sort_keys=True) + "\n")
    for k, v in res.items():
        print(k, {kk: vv for kk, vv in v.items() if kk != "nets"})


if __name__ == "__main__":
    main()
