#!/usr/bin/env python3
"""JLC fabrication + assembly package for the UI board / sensor tab panel (panel/panel.kicad_pcb).

    KIKIT_PY layout/fab.py        -> fab/

fab/gerbers/                Gerber X2 (F.Cu, In1.Cu, In2.Cu, B.Cu, masks, paste, silk, Edge.Cuts) + Excellon PTH / NPTH
fab/ui-panel-gerbers.zip    the same for upload (drill maps left out)
fab/bom-jlcpcb.csv          Comment, Designator, Footprint, LCSC Part # (one line per LCSC code; both tab copies)
fab/cpl-jlcpcb.csv          Designator, Mid X, Mid Y, Layer, Rotation (Gerber coordinates: X = kx, Y = -ky, mm)
fab/manifest.json           sha256 of every upload file
CPL position = JLC's footprint origin carried into our footprint (layout/landcpl.py), rotation = KiCad's + the offset
below (top) or (180 - KiCad's) + the offset (bottom, Bouni/kicad-jlcpcb-tools convention). The offsets are written here
by LCSC code, one entry per code on the BOM (none is defaulted): layout/gates.py fails if a code is missing or if an
entry differs from the geometry of JLC's own footprint (evidence/layout/jlc-pads).
"""
from __future__ import annotations

import csv
import hashlib
import json
import shutil
import subprocess
import sys
import zipfile
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
UNIT = HERE.parent
sys.path.insert(0, str(HERE))

CLI = "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"
PANEL = UNIT / "panel/panel.kicad_pcb"
FAB = UNIT / "fab"
LAYERS = "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,Edge.Cuts"

# JLC footprint (EasyEDA record) against ours: the 90-degree step that puts JLC's numbered pads on ours
# (landcpl.fit on the committed records). Every BOM code has an explicit entry, 0 included.
CPL_ROTATION_OFFSET = {
    "C530415": 0,     # GSD9605YB-5V2800 buzzer: JLC pad 1 (+) at -y, as ours
    "C45783": 0,      # 22 uF 0805
    "C19702": 0,      # 10 uF 0603
    "C14663": 0,      # 100 nF 0603
    "C15849": 0,      # 1 uF 0603
    "C2128": 0,       # 1N4148WS SOD-323: JLC pad 1 (cathode) at -x, as ours
    "C2905423": 270,  # KH-2.54FH-1X20P-H8.5: JLC's row lies along x with pin 1 at -x; ours along y from pin 1
    "C158027": 180,   # B12B-XH-A: JLC pin 1 at +x (the controller's C53 set 11 B1 finding)
    "C160409": 0,     # SM10B-SRSS-TB: same orientation; JLC numbers the mount pads 11 and 12
    "C20917": 180,    # AO3400A SOT-23
    "C21190": 0,      # 1 k 0603
    "C25804": 0,      # 10 k 0603
    "C22775": 0,      # 100 R 0603
    "C25803": 0,      # 100 k 0603
    "C23151": 0,      # 390 R 0603
    "C2798957": 0,    # KSC223G LFG: 4-pad land, rows at y -2 (ours "1" = JLC 3, 4) and y +2 (ours "2" = JLC 1, 2)
    "C152205": 270,   # MCP23S08 SOIC-18W
    "C91874": 180,    # SN74LVC2G32DCU VSSOP-8
    "C2877606": 180,  # TMP122 SOT-23-6
    "C2836319": 270,  # SRV05-4 SOT-23-6 (as the controller)
    "C5220642": 270,  # TMAG5170 VSSOP-8 (DGK)
    "C7826": 180,     # SN74LVC1G00 SOT-23-5
}
LAND_EXCEPTIONS: dict[str, str] = {}      # none: every placed code has a JLC pad record


def run(*args):
    r = subprocess.run([CLI, *args], capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(f"kicad-cli {' '.join(args[:3])} failed: {r.stderr[-800:]}")
    return r.stdout


def natural(ref):
    base = ref.split("_")[0]
    p = base.rstrip("0123456789")
    return (p, int(base[len(p):] or 0), ref)


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    import pcbnew
    import landcpl as L
    if FAB.exists():
        shutil.rmtree(FAB)
    g = FAB / "gerbers"
    g.mkdir(parents=True)
    run("pcb", "export", "gerbers", "--layers", LAYERS, "--subtract-soldermask", "--no-protel-ext", "-o", str(g), str(PANEL))
    run("pcb", "export", "drill", "--format", "excellon", "--excellon-units", "mm", "--excellon-separate-th",
        "--generate-map", "--map-format", "gerberx2", "-o", str(g) + "/", str(PANEL))
    # drop the creation-date lines so a rebuild of the same board gives byte-identical files (and the same hashes)
    import re
    for f in g.iterdir():
        if f.suffix in (".gbr", ".drl", ".gbrjob"):
            txt = f.read_text()
            txt = "\n".join(l for l in txt.splitlines() if "CreationDate" not in l and not re.match(r"^; DRILL file .* date", l)
                            and not re.match(r"^G04 Created by KiCad .* date", l)) + "\n"
            f.write_text(txt)
    zpath = FAB / "ui-panel-gerbers.zip"
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(g.iterdir()):
            if "drl_map" in f.name or f.suffix == ".gbrjob":
                continue
            zi = zipfile.ZipInfo(f.name, date_time=(2026, 11, 28, 0, 0, 0))
            zi.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(zi, f.read_bytes())
    # gerber files carry a creation date: hash the zip as written; the gate reproduces content, not bytes
    parts = json.loads((UNIT / "bom/ui-parts.json").read_text())["parts"]
    code_of, mpn_of = {}, {}
    for mpn, r in parts.items():
        for d in r.get("designators", []):
            code_of[d], mpn_of[d] = r["lcsc"], mpn
    recs = L.records()
    b = pcbnew.LoadBoard(str(PANEL))
    lines = defaultdict(list)
    cpl = []
    for fp in sorted(b.GetFootprints(), key=lambda f: natural(f.GetReference())):
        if fp.IsBoardOnly() or fp.IsExcludedFromPosFiles():
            continue
        ref = fp.GetReference()
        base = ref.split("_")[0]
        code = code_of[base]
        lib = fp.GetFPID().GetLibItemName().wx_str()
        lines[(mpn_of[base], lib, code)].append(ref)
        if code not in CPL_ROTATION_OFFSET:
            raise SystemExit(f"{ref} {code}: no CPL_ROTATION_OFFSET entry (no default)")
        x, y, side, rot, _f = L.cpl_row(fp, recs[code], code, CPL_ROTATION_OFFSET[code])
        cpl.append([ref, f"{x:.4f}mm", f"{-y:.4f}mm", side, f"{rot:g}"])
    with (FAB / "bom-jlcpcb.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for (mpn, lib, code), refs in sorted(lines.items(), key=lambda kv: natural(sorted(kv[1], key=natural)[0])):
            w.writerow([mpn, ",".join(sorted(refs, key=natural)), lib, code])
    with (FAB / "cpl-jlcpcb.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        w.writerows(cpl)
    man = {p.name: sha(p) for p in (zpath, FAB / "bom-jlcpcb.csv", FAB / "cpl-jlcpcb.csv")}
    (FAB / "manifest.json").write_text(json.dumps({"files": man, "bom_lines": len(lines), "placements": len(cpl),
                                                   "top": sum(1 for c in cpl if c[3] == "Top"),
                                                   "bottom": sum(1 for c in cpl if c[3] == "Bottom")}, indent=1) + "\n")
    print(json.dumps(json.loads((FAB / "manifest.json").read_text()), indent=1))


if __name__ == "__main__":
    main()
