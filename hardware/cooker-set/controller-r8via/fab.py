"""BOM and placement files for R2. A line R1 already had keeps its part number at JLC; a part that did not move keeps its checked place and turn.
Run with KiCad's Python: fab.py R1_FAB_FOLDER BOARD OUT_FOLDER"""
import csv, math, os, sys
from pathlib import Path
import pcbnew as p
old, board, out = map(Path, sys.argv[1:4])
rows = list(csv.DictReader((old / "REVIEW-bom.csv").open(newline="")))
cpl = {r["Designator"]: r for r in csv.DictReader((old / "REVIEW-cpl.csv").open(newline=""))}
line_of = {ref: r for r in rows for ref in r["Designator"].split(",")}
# New parts: JLC's number, read on its public pages 2026-12-29
NEW = {"TPS3703A4330DSER": ("WSON-6(1.5x1.5)", "C2861205"), "TLV9031QDBVRQ1": ("SOT-23-5", "C37076458"), "74LVC74APW,118": ("TSSOP-14", "C6100"),
       "AD8436ACPZ-R7": ("LFCSP-20(4x4)", "C578724"), "MCP3208T-CI/SL": ("SOIC-16", "C626764"), "SN74LVC2G07DBVR": ("SOT-23-6", "C37708"), "LTC4365HTS8#TRPBF": ("TSOT-23-8", "C688321"), "AO4882": ("SOIC-8", "C477943"),
       "AO3400A": ("SOT-23", "C20917"), "0454005.MR": ("2410", "C179007"), "1206L020YR": ("1206", "C207035"), "SMAJ24CA": ("SMA(DO-214AC)", "C148223"), "B4B-PH-K-S(LF)(SN)": ("Plugin,P=2mm", "C131334"),
       "B5B-PH-K-S(LF)(SN)": ("Plugin,P=2mm", "C157993"), "B3P-VH(LF)(SN)": ("Plugin,P=3.96mm", "C160316"), "47053-1000": ("Plugin,P=2.54mm", "C240840"), "63849-1": ("Plugin,P=5.08mm", "C86469"),
       "19-217/G7C-AN1P2/6T": ("0603", "C2986030"), "KT-0603R": ("0603", "C2286"), "0603WAF100JT5E": ("0603", "C22859"), "0603WAF1001T5E": ("0603", "C21190"), "RC0603FR-07348KL": ("0603", "C273746"),
       "RC0603FR-07510KL": ("0603", "C114066"), "RC0603FR-075K1L": ("0603", "C105580"), "MAX823SEUK+T": ("SOT-23-5", "C239902")}
# Turn of JLC's own drawing against ours, and its middle in our land's own axes (x right, y up): fitted pad by pad with JLC's record of each part (tool land.py)
FIT = {"JST_XH_B5B-XH-A_1x05_P2.50mm_Vertical": (180, 5, 0), "JST_PH_B5B-PH-K_1x05_P2.00mm_Vertical": (180, 4, 0), "JST_PH_B4B-PH-K_1x04_P2.00mm_Vertical": (180, 3, 0), "Molex_47053-1000_1x04_P2.54mm": (180, 3.81, 0),
       "JST_VH_B3P-VH_1x03_P3.96mm_Vertical": (0, 3.96, 0), "SOT-23-6": (180, 0, 0), "SOT-23-5": (180, 0, 0), "SOT-23": (180, 0, 0), "TSOT-23-8": (180, 0, 0), "SOIC-8_3.9x4.9mm_P1.27mm": (270, 0, 0),
       "SOIC-16_3.9x9.9mm_P1.27mm": (270, 0, 0), "TSSOP-14_4.4x5mm_P0.65mm": (270, 0, 0)}
LED = {"19-217/G7C-AN1P2/6T": 180, "KT-0603R": 0, "MAX823SEUK+T": 180}                                     # by pin name: JLC draws the first with its anode on the left, the second with its cathode there
b = p.LoadBoard(str(board)); was = {f.GetReference(): f for f in p.LoadBoard(str(old.parent / "r1/controller.kicad_pcb")).GetFootprints()}
F = {f.GetReference(): f for f in b.GetFootprints() if not f.IsDNP() and not f.GetReference().startswith(("H", "TP", "FID")) and f.GetReference() != "J11"}        # J11 is bare land for the programming plug
number = lambda s: float(s.removesuffix("mm"))
key = lambda r: (r.rstrip("0123456789"), int("0" + "".join(c for c in r if c.isdigit())))
known = {r["Comment"]: r for r in rows}; bom, lines, checked = {}, [], 0
for r in sorted(F, key=key):
    f = F[r]; v = f.GetValue(); g = was.get(r); same = g is not None and g.GetValue() == v and g.GetFPID().GetLibItemName() == f.GetFPID().GetLibItemName()
    if v in NEW: pack, code = NEW[v]; name = v
    else:
        q = line_of[r] if same and r in line_of else known.get(v)
        if q is None: print(f"FAIL {r} {v}: no JLC number"); sys.stdout.flush(); os._exit(1)
        pack, code, name = q["Footprint"], q["LCSC Part #"], q["Comment"]
    bom.setdefault((name, pack, code), []).append(r)
    x, y, rot = f.GetPosition().x / 1e6, f.GetPosition().y / 1e6, f.GetOrientationDegrees(); mount = "THT" if "Plugin" in pack or "Push" in pack else "SMD"
    lib = str(f.GetFPID().GetLibItemName()); turn, dx, dy = FIT.get(lib, (0, 0, 0)); turn = LED.get(v, turn); a = math.radians(rot)
    nx, ny, nr = x + dx * math.cos(a) + dy * math.sin(a), y - dx * math.sin(a) + dy * math.cos(a), (rot + turn) % 360
    if same and r in cpl:                                                                 # the same part as in R1: its checked place and turn, carried along
        c = cpl[r]; mount = c["Mount"]; px, py, pr = g.GetPosition().x / 1e6, g.GetPosition().y / 1e6, g.GetOrientationDegrees(); t = math.radians(rot - pr); ex, ey = number(c["Mid X"]) - px, -number(c["Mid Y"]) - py
        nx, ny, nr = x + ex * math.cos(t) + ey * math.sin(t), y - ex * math.sin(t) + ey * math.cos(t), (float(c["Rotation"]) + rot - pr) % 360
    else:                                                                                 # a turn belongs to JLC's part number, not to the land: R1 has two among its SOT-23-5
        twin = next((q for q, h in was.items() if q in cpl and h.GetValue() == v and h.GetFPID().GetLibItemName() == f.GetFPID().GetLibItemName()), None)
        if twin:
            t2 = (float(cpl[twin]["Rotation"]) - was[twin].GetOrientationDegrees()) % 360; two = len(list(f.Pads())) == 2 and r[0] in "RC"
            if t2 != turn % 360 and not two: print(f"FAIL {r}: {twin} was turned {t2}, the fit says {turn}"); sys.stdout.flush(); os._exit(1)
            checked += not two
        print(f"  new {r:5s} {v:22s} turn {turn:3d}" + (f"  as {twin} in R1" if twin else ""))
    lines.append([r, f"{nx:.3f}mm", f"{-ny:.3f}mm", "Top", f"{nr:.0f}", mount])
with (out / "REVIEW-bom.csv").open("w", newline="") as h:
    w = csv.writer(h, lineterminator="\n"); w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"]); w.writerows([n, ",".join(sorted(rs, key=key)), k, c] for (n, k, c), rs in sorted(bom.items(), key=lambda q: key(q[1][0])))
with (out / "REVIEW-cpl.csv").open("w", newline="") as h: csv.writer(h, lineterminator="\n").writerows([["Designator", "Mid X", "Mid Y", "Layer", "Rotation", "Mount"], *lines])
print(f"{len(lines)} placements, {len(bom)} BOM lines; {checked} new parts' turns also seen in R1's file; not placed:", " ".join(sorted(set(F) - {q[0] for q in lines})) or "none")
print("in R1's files and no longer on the board:", " ".join(sorted(set(cpl) - set(F), key=key)))
sys.stdout.flush(); os._exit(0)
