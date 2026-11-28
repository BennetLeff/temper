#!/usr/bin/env python3
"""Panelise 1 UI board + 2 sensor tabs into one JLC Standard PCBA panel with KiKit 1.8 (Python API).

    KIKIT_PY layout/panel.py           -> panel/panel.kicad_pcb (+ .kicad_pro), panel/instances.json

Layout (panel mm, x right, y down, origin = panel top-left):
  top rail      y 0..5            (5 mm tooling edge; 2 mm tooling holes; 1 mm fiducials, 3.85 mm from the panel edge)
  UI board      x 0..170, y 7..88  (2 mm routed gaps to the rails and to the tabs)
  tab A         x 172..236, y 7..39   (flush with the UI board's top edge)
  tab B         x 172..236, y 56..88  (flush with its bottom edge); the tab between them is not needed (17 mm gap)
  bottom rail   y 90..95
Breakaway tabs: 5 mm wide (JLC: >= 5 mm with mouse-bites), 0.5 mm mouse-bite holes on a 0.75 mm pitch (JLC: 0.5-0.8 mm holes,
0.2-0.3 mm between holes), offset 0.25 mm into the board. Placed by hand (world.BITE_SITES) away from the E1 notch, J9's mating side
and the board holes. Each panel instance keeps its references (tab B: suffix _2) and gets a net prefix (UI-, TA-, TB-),
so the boards stay electrically separate in the panel's DRC.
JLC rules (read 2026-11-26, evidence/jlc-max-r1/reads/jlc-pages/capabilities_pcb-capabilities.txt): "For SMT assembly at
JLCPCB, use 5 mm tooling edges, 2 mm tooling holes, and 1 mm fiducials centered at 3.85 mm from the panel edges."
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import pcbnew
from kikit import panelize
from kikit.annotations import TabAnnotation
from kikit.defs import Layer
from shapely.geometry import box

HERE = Path(__file__).resolve().parent
UNIT = HERE.parent
sys.path.insert(0, str(HERE))
import world as W  # noqa: E402

OUT = UNIT / "panel"
X0, Y0 = 20.0, 20.0                       # panel top-left in KiCad mm
RAIL, GAP = 5.0, 2.0
TABW = 5.0
BITE_D, BITE_PITCH, BITE_OFF = 0.5, 0.75, 0.25
UI_W, UI_H = 170.0, 81.0
TAB_W, TAB_H = 64.0, 32.0
PANEL_W = UI_W + GAP + TAB_W               # 236
PANEL_H = UI_H + 2 * (RAIL + GAP)          # 95
INSTANCES = [
    {"board": "ui", "net_prefix": "UI-", "ref_suffix": "", "tag": "UI/", "at": (0.0, RAIL + GAP)},
    {"board": "tab", "net_prefix": "TA-", "ref_suffix": "", "tag": "TA/", "at": (UI_W + GAP, RAIL + GAP)},
    {"board": "tab", "net_prefix": "TB-", "ref_suffix": "_2", "tag": "TB/", "at": (UI_W + GAP, RAIL + GAP + UI_H - TAB_H)},
]
# breakaway tab sites: world.BITE_SITES (board-local u or v on a named edge; the boards keep copper away from them)
TAB_SITES = W.BITE_SITES
FIDUCIALS_X = {"top": [10.0, 90.0, PANEL_W - 10.0], "bottom": [10.0, 146.0, PANEL_W - 10.0]}
TOOLING_X = [5.0, PANEL_W - 5.0]


def P(x, y):
    return pcbnew.VECTOR2I(pcbnew.FromMM(X0 + x), pcbnew.FromMM(Y0 + y))


def board_box(inst):
    w, h = (UI_W, UI_H) if inst["board"] == "ui" else (TAB_W, TAB_H)
    x, y = inst["at"]
    return x, y, x + w, y + h


def main():
    pcbnew.KIID.SeedGenerator(20261128)   # deterministic item UUIDs, so a rebuild saves identical files
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    panel = panelize.Panel(str(OUT / "panel.kicad_pcb"))
    subs = []
    for i, ins in enumerate(INSTANCES):
        src = UNIT / "pcb" / f"{ins['board']}.kicad_pcb"
        x0, y0, _, _ = board_box(ins)
        pre, suf = ins["net_prefix"], ins["ref_suffix"]
        panel.appendBoard(str(src), P(x0, y0), origin=panelize.Origin.TopLeft, tolerance=pcbnew.FromMM(1),
                          netRenamer=lambda n, name, pre=pre: (pre + name) if name else name,
                          refRenamer=lambda n, ref, suf=suf: ref + suf if not ref.startswith(("H", "KiKit")) else f"{ref}{suf}_{n}",
                          inheritDrc=False)   # no custom rules: pcb/*.kicad_dru are empty; panel.kicad_pro carries the rules
        subs.append(panel.substrates[-1])
    # ghost rails for the partition lines, then annotations at the chosen sites
    # KiKit puts the partition line midway between a board and its neighbour, and a tab runs from the board to that
    # line. The ghost rails therefore end GHOST mm short of the real rails (5 mm), so the line, and every tab, reaches
    # 0.05 mm into the real rail instead of stopping in the middle of the 2 mm gap.
    GHOST = RAIL - GAP - 0.1
    top = box(pcbnew.FromMM(X0), pcbnew.FromMM(Y0), pcbnew.FromMM(X0 + PANEL_W), pcbnew.FromMM(Y0 + GHOST))
    bot = box(pcbnew.FromMM(X0), pcbnew.FromMM(Y0 + PANEL_H - GHOST), pcbnew.FromMM(X0 + PANEL_W), pcbnew.FromMM(Y0 + PANEL_H))
    from kikit.substrate import Substrate
    ghosts = [Substrate([]), Substrate([])]
    ghosts[0].union(top)
    ghosts[1].union(bot)
    panel.buildPartitionLineFromBB(ghosts)
    w_ = pcbnew.FromMM(TABW)
    sites = []
    for ins, s in zip(INSTANCES, subs):
        x0, y0, x1, y1 = board_box(ins)
        if ins["board"] == "ui":
            u0 = W.UI_OUTLINE_UV[0]
            for u in TAB_SITES["ui"]["top"]:
                sites.append((s, (x0 + u - u0, y0), (0, 1)))
            for u in TAB_SITES["ui"]["bottom"]:
                sites.append((s, (x0 + u - u0, y1), (0, -1)))
        else:
            u0, v1 = W.TAB_OUTLINE_UV[0], W.TAB_OUTLINE_UV[3]
            touches_top = abs(y0 - (RAIL + GAP)) < 1e-6
            touches_bot = abs(y1 - (PANEL_H - RAIL - GAP)) < 1e-6
            if touches_top:
                for u in TAB_SITES["tab"]["top"]:
                    sites.append((s, (x0 + u - u0, y0), (0, 1)))
            if touches_bot:
                for u in TAB_SITES["tab"]["bottom"]:
                    sites.append((s, (x0 + u - u0, y1), (0, -1)))
            for v in TAB_SITES["tab"]["left"]:
                y = y0 + (v1 - v)
                sites.append((s, (x0, y), (1, 0)))                  # into the tab from its left edge
                sites.append((subs[0], (UI_W, y), (-1, 0)))          # the matching half from the UI board's right edge
                v_ui = W.UI_OUTLINE_UV[3] - (y - (RAIL + GAP))
                if min(abs(v_ui - s_) for s_ in TAB_SITES["ui"]["right"]) > 1e-6:
                    raise SystemExit(f"UI right-edge bite at v {v_ui} is not in world.BITE_SITES['ui']['right']")
    for s, (x, y), d in sites:
        s.annotations.append(TabAnnotation(None, (pcbnew.FromMM(X0 + x), pcbnew.FromMM(Y0 + y)), d, w_))
    cuts = panel.buildTabsFromAnnotations(fillet=0)
    panel.makeRailsTb(pcbnew.FromMM(RAIL), vspace=pcbnew.FromMM(GAP))
    panel.makeMouseBites(cuts, pcbnew.FromMM(BITE_D), pcbnew.FromMM(BITE_PITCH), offset=pcbnew.FromMM(BITE_OFF),
                         prolongation=pcbnew.FromMM(0.5))
    # tooling holes (rail centre) and fiducials (3.85 mm from the panel edge), both sides
    for x in TOOLING_X:
        for y in (RAIL / 2, PANEL_H - RAIL / 2):
            panel.addNPTHole(P(x, y), pcbnew.FromMM(2.0), ref=f"TH{int(x)}_{int(y)}", excludedFromPos=True)
    k = 0
    for side, ys in (("top", 3.85), ("bottom", PANEL_H - 3.85)):
        for x in FIDUCIALS_X[side]:
            for bottom in (False, True):
                k += 1
                panel.addFiducial(P(x, ys), pcbnew.FromMM(1.0), pcbnew.FromMM(2.0), bottom=bottom, ref=f"FID{k}")
    for fp in panel.board.GetFootprints():
        if fp.GetReference().startswith(("FID", "TH", "KiKit")):
            fp.SetExcludedFromPosFiles(True)
            fp.SetExcludedFromBOM(True)
            fp.SetBoardOnly(True)
    # panel label on the top rail, between the fiducials
    panel.addText("TEMPER UI L1 + SENSOR TAB x2", P(PANEL_W / 2, RAIL / 2), width=pcbnew.FromMM(1.2), height=pcbnew.FromMM(1.2),
                  thickness=pcbnew.FromMM(0.2), layer=Layer.F_SilkS)
    panel.inheritDesignSettings(pcbnew.LoadBoard(str(UNIT / "pcb/ui.kicad_pcb")))
    panel.inheritProperties(pcbnew.LoadBoard(str(UNIT / "pcb/ui.kicad_pcb")))
    panel.save(reconstructArcs=True, refillAllZones=True)
    (OUT / "instances.json").write_text(json.dumps([{k_: v for k_, v in i.items() if k_ != "at"} for i in INSTANCES], indent=1) + "\n")
    # project file: the boards' rules (copied from ui.kicad_pro; KiKit writes its own, keep ours for the DRC)
    proj = json.loads((UNIT / "pcb/ui.kicad_pro").read_text())
    proj["meta"]["filename"] = "panel.kicad_pro"
    import uuid
    proj["sheets"] = [[str(uuid.uuid5(uuid.NAMESPACE_URL, "temper-ui-board/panel/root")), "Root"]]
    (OUT / "panel.kicad_pro").write_text(json.dumps(proj, indent=2) + "\n")
    shutil.copy2(UNIT / "pcb/fp-lib-table", OUT / "fp-lib-table")
    if (OUT / "libs").exists():
        shutil.rmtree(OUT / "libs")
    shutil.copytree(UNIT / "pcb/libs", OUT / "libs")
    print("panel", PANEL_W, "x", PANEL_H, "mm;", len(cuts), "breakaway tabs")
    if panel.hasErrors():
        raise SystemExit("KiKit reported errors")


if __name__ == "__main__":
    main()
