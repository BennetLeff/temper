"""Parts list and placement file of panel R2: L1's, with the new parts added. Positions come from the board. Run with KiCad's Python: fab.py L1_FAB_FOLDER BOARD OUT_FOLDER"""
import csv, sys
from pathlib import Path
import pcbnew as p
old, board, out = map(Path, sys.argv[1:4])
rows = list(csv.reader((old / "REVIEW-ui-bom.csv").open(newline="")))
row = lambda mpn: next(r for r in rows if r[0] == mpn)
row("CC0603KRX7R9BB104")[1] += ",C40,C41,C42,C43,C48,C49,C51"; row("CL10A105KB8NNNC")[1] += ",C50"; row("0603WAF1001T5E")[1] += ",R42,R43,R45"
sw = row("KSC321GLFS"); sw[0], sw[3] = "KSC201GLFS", "C221724"
rows += [["GRM31C5C1H104JA01L", "C44,C45", "1206", "C97946"], ["CL10C102JB8NNNC", "C46,C47", "0603", "C163508"], ["B6B-XH-A(LF)(SN)", "J10", "Plugin,P=2.5mm", "C144397"],
         ["S6B-PH-SM4-TB(LF)(SN)", "J11", "SMD,P=2mm,Surface Mount,Right Angle", "C265405"], ["RC1206FR-7W22RL", "R40", "1206", "C859157"], ["PTFR0805B4K30N9", "R41", "0805", "C351563"],
         ["0603WAF2201T5E", "R44", "0603", "C4190"], ["RC0603FR-071ML", "R47,R48", "0603", "C105578"], ["RT0603BRD071KL", "R49,R50,R51,R52", "0603", "C110776"], ["MAX31865AAP+T", "U11", "SSOP-20-208mil", "C779509"],
         ["SN74LVC1G32DBVR", "U12", "SOT-23-5", "C10096"], ["TPD4E05U06DQAR", "U13", "USON-10(1x2.5)", "C138714"]]
F = {f.GetReference(): f for f in p.LoadBoard(str(board)).GetFootprints()}
want = {r: q for q in rows[1:] for r in q[1].split(",")}
fit = {r for r, f in F.items() if not f.IsDNP() and not r.startswith(("H", "JP"))}
assert set(want) == fit, (set(want) ^ fit)
for r, q in want.items(): assert F[r].GetValue() == q[0], (r, F[r].GetValue(), q[0])       # board and list name the same part
# KiCad's angle to JLCPCB's, found by laying JLCPCB's own footprint on the board's pads. Back side: 180 - KiCad's angle, plus this:
TURN = {"U11": 270, "U12": 180, "U13": 270}
FRONT = {"J11": 180}
lines = [list(r) for r in csv.reader((old / "REVIEW-ui-cpl.csv").open(newline=""))]
have = {r[0] for r in lines[1:]}
for r in sorted(fit - have):
    f = F[r]; q = [a.GetPosition() for a in f.Pads()]; x, y = ((min(v) + max(v)) / 2e6 for v in ([a.x for a in q], [a.y for a in q])); k = f.GetOrientationDegrees()
    a = (180 - k + TURN.get(r, 0)) % 360 if f.IsFlipped() else (k + FRONT.get(r, 0)) % 360
    lines.append([r, f"{x:.4f}mm", f"{-y:.4f}mm", "Bottom" if f.IsFlipped() else "Top", f"{a:.0f}"])
key = lambda r: (r[0].rstrip("0123456789"), int("".join(c for c in r[0] if c.isdigit())))
lines[1:] = sorted(lines[1:], key=key); assert {r[0] for r in lines[1:]} == fit
for q in rows[1:]: q[1] = ",".join(sorted(q[1].split(","), key=lambda r: key([r])))
for name, data in (("bom", rows), ("cpl", lines)):
    with (out / f"REVIEW-ui-{name}.csv").open("w", newline="") as f: csv.writer(f, lineterminator="\r\n" if b"\r\n" in (old / f"REVIEW-ui-{name}.csv").read_bytes() else "\n").writerows(data)
print(len(rows) - 1, "lines,", len(lines) - 1, "placements; not placed:", sorted(set(F) - fit))
