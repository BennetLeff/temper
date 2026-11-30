#!/usr/bin/env python3
"""3D envelope models for the controller parts that have no usable model, and the gate that every part has one.

    KICAD_PY layout/models3d.py envelopes            # fab outlines of the vendored footprints -> layout/models3d/envelopes.json
    uv run --offline --no-project --with cadquery-ocp python layout/models3d_step.py   # envelopes.json -> layout/models3d/*.step
    KICAD_PY layout/models3d.py apply pcb/controller.kicad_pcb   # point those footprints at the envelope models (idempotent)
    KICAD_PY layout/models3d.py check pcb/controller.kicad_pcb [--json OUT]   # gate: every part's model resolves

Why (2026-11-30): the C53 STEP export drew U4, J4, J13, L2 and U34 with no body. U4, J4 and J13 referenced KiCad library
models (RF_Module, Connector_Molex, Connector_JST .3dshapes) that the KiCad install here does not ship; L2 and U34 are
project footprints with no model. Nothing failed: kicad-cli only warns, so every enclosure-fit and mock-up check that
reads the STEP silently missed those bodies. Each now gets a tracked envelope: its footprint's F.Fab outline extruded to
the documented height (a box, not the part's shape). build_board.py calls attach() as it loads each footprint, so a
rebuild keeps them; `apply` sets them on an existing board without touching anything else.
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

import pcbnew  # type: ignore[import-not-found]

HERE = Path(__file__).resolve().parent
MODELS = HERE / "models3d"
PCB_LIBS = HERE.parent / "pcb" / "libs"
REL = "${KIPRJMOD}/../layout/models3d"          # the board lives in pcb/, so KIPRJMOD = pcb/
KICAD_3D = "/Applications/KiCad/KiCad.app/Contents/SharedSupport/3dmodels"

H = "ENCLOSURE-HANDOFF.md 'Height and cable exit'"
SPEC = {  # footprint "lib:name": (height above the board top, mm; source)
    "RF_Module:ESP32-S3-WROOM-1U": (3.2, f"{H}: WROOM-1U 3.2 +/- 0.15 mm (Espressif WROOM-1/-1U DS v1.8 10.1); U.FL plug not drawn"),
    "Connector_Molex:Molex_Micro-Fit_3.0_43045-1600_2x08_P3.00mm_Horizontal":
        (10.29, f"{H}: 43045 series mated height 10.29 mm; header footprint only, the plug's overhang past the edge is not drawn"),
    "Connector_JST:JST_VH_B2P-VH_1x02_P3.96mm_Vertical": (16.5, f"{H}: B2P-VH mounting height 16.5 mm mated (JST eVH p.1)"),
    "Temper_Controller:L_Sunlord_SWRB1205S": (6.0, f"{H}: SWRB1205S 6.0 mm max (Sunlord SWRB-S rev 2017/04/15)"),
    "Temper_RTD:TPS389001DSER_WSON-6_DSE": (0.8, "TI TPS389001 DSE package (WSON-6 1.5 x 1.5): 0.8 mm max"),
}
NO_BODY = {"Connector:Tag-Connect_TC2050-IDC-NL_2x05_P1.27mm_Vertical": "J11 is a flush Tag-Connect land, nothing fitted"}


def step_name(fpid: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]", "_", fpid.split(":", 1)[1]) + "-envelope.step"


def attach(fp, fpid: str | None = None) -> bool:
    """Replace the footprint's models with its envelope if it has one in SPEC; True if it did."""
    fpid = fpid or fp.GetFPIDAsString()
    if fpid not in SPEC:
        return False
    fp.Models().clear()
    m = pcbnew.FP_3DMODEL()
    m.m_Filename = f"{REL}/{step_name(fpid)}"
    m.m_Show = True
    fp.Models().push_back(m)
    return True


def envelopes():
    """Fab-outline boxes in footprint-local mm (KiCad frame, Y down) from the vendored footprints."""
    out = {}
    for fpid, (h, src) in SPEC.items():
        lib, name = fpid.split(":", 1)
        fp = pcbnew.FootprintLoad(str(PCB_LIBS / f"{lib}.pretty"), name)
        xs, ys = [], []
        for g in fp.GraphicalItems():
            if g.GetLayer() == pcbnew.F_Fab:
                bb = g.GetBoundingBox()
                xs += [bb.GetLeft(), bb.GetRight()]
                ys += [bb.GetTop(), bb.GetBottom()]
        if not xs:
            raise SystemExit(f"{fpid}: no F.Fab outline")
        out[fpid] = {"step": step_name(fpid), "box": [round(v / 1e6, 4) for v in (min(xs), min(ys), max(xs), max(ys))],
                     "h": h, "source": src}
    MODELS.mkdir(exist_ok=True)
    (MODELS / "envelopes.json").write_text(json.dumps(out, indent=1) + "\n")
    print(f"{len(out)} envelopes -> {MODELS / 'envelopes.json'}")


def resolve(path: str, board_dir: Path) -> Path | None:
    env = {"KIPRJMOD": str(board_dir), "KICAD10_3DMODEL_DIR": KICAD_3D, "KICAD9_3DMODEL_DIR": KICAD_3D}
    p = Path(os.path.normpath(re.sub(r"\$\{(\w+)\}", lambda m: env.get(m.group(1), m.group(0)), path)))
    if not p.is_absolute():
        p = board_dir / p
    for cand in (p, p.with_suffix(".step"), p.with_suffix(".stp")):
        if cand.is_file():
            return cand
    return None


def check(board_path: str):
    b = pcbnew.LoadBoard(board_path)
    bd = Path(board_path).resolve().parent
    bad, ok = [], 0
    for fp in b.GetFootprints():
        if fp.IsBoardOnly() or fp.GetFPIDAsString() in NO_BODY:
            continue
        ms = [m for m in fp.Models() if m.m_Show]
        if not any(resolve(m.m_Filename, bd) for m in ms):
            bad.append({"ref": fp.GetReference(), "fp": fp.GetFPIDAsString(), "models": [m.m_Filename for m in ms]})
        else:
            ok += 1
    return {"board": Path(board_path).name, "parts_with_model": ok, "missing": bad, "exempt": NO_BODY,
            "status": "PASS" if not bad else "FAIL"}


def main():
    cmd = sys.argv[1]
    if cmd == "envelopes":
        envelopes()
    elif cmd == "apply":
        b = pcbnew.LoadBoard(sys.argv[2])
        n = [fp.GetReference() for fp in b.GetFootprints() if attach(fp)]
        pcbnew.SaveBoard(sys.argv[2], b)
        print(f"envelope models on {len(n)}: {' '.join(sorted(n))}")
    elif cmd == "check":
        r = check(sys.argv[2])
        if "--json" in sys.argv:
            Path(sys.argv[sys.argv.index("--json") + 1]).write_text(json.dumps(r, indent=1) + "\n")
        print(f"3D MODELS {r['status']}: {r['parts_with_model']} parts resolve, missing {[m['ref'] for m in r['missing']]}")
        sys.exit(0 if r["status"] == "PASS" else 1)
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
