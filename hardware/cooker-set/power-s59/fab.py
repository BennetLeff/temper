"""BOM and placement files for s59: s58's, less the parts that went, plus the new ones. Positions come from the board.
Run with KiCad's Python: fab.py S58_FAB_FOLDER BOARD OUT_FOLDER"""
import csv, math, sys
from pathlib import Path
import pcbnew as p
old, board, out = map(Path, sys.argv[1:4])
rows = list(csv.reader((old / "bom-jlcpcb-order.csv").open(newline="")))
row = lambda ref: next(r for r in rows if ref in r[1].split(","))
for r in ("F2", "R130"):
    if any(r in q[1].split(",") for q in rows):
        q = row(r); assert q[1] == r; rows.remove(q)
row("J3")[1] = "J3"
q = row("C21"); q[1] = ",".join(f"C{n}" for n in (*range(201, 208), *range(211, 218))); q[2] = "Bank_Film_P22.5_Radial"
q[6] = "JLC (Extended), Global Sourcing; no public JLC number: select the private-library stock at the BOM step; JLC hand-solders. C208 and C218 stay empty"
q = row("R125"); assert q[1] == "R125"; rows.remove(q); row("R124")[1] += ",R125"      # 33 k to 10 k
row("J6")[1] = "J6,J17"; row("D6")[1] += ",D10"; row("R134")[1] += ",R150"; row("C27")[1] += ",C182"
rows += [["HF105F-1/012D-1HSTF", "K1", "Relay_Hongfa_HF105F-1_1A", "C5312067", "HF105F-1/012D-1HSTF", "THT", "JLC (Extended); 365 in stock 2026-12-23; JLC hand-solders"],
         ["RC2512FK-7W120RL", "R152", "R_2512_6332Metric", "C7276687", "RC2512FK-7W120RL", "SMD", "JLC (Extended); the 2 W type (7W), not the 1 W one"],
         ["3403.0160.11", "F3", "Fuse_Schurter_UMT250", "C3156959", "3403.0160.11", "SMD", "JLC (Extended); 69 in stock 2026-12-23"],
         ["AC05000003309JAC00", "R147", "R_Axial_DIN0918_L18.0mm_D9.0mm_P25.40mm_Horizontal", "C511506", "AC05000003309JAC00", "THT", "JLC (Extended); leave 3 mm under the body"],
         ["AC1020", "T2", "CT_Talema_AC1020", "", "AC1020", "THT", "Global Sourcing (DigiKey); C5576130 had none on 2026-12-23. The live lead goes through its hole"],
         ["RC1206FR-07100RL", "R148,R149", "R_1206_3216Metric", "C137392", "RC1206FR-07100RL", "SMD", "JLC (Extended)"],
         ["RC0603FR-0741K2L", "R151", "R_0603_1608Metric", "C185330", "RC0603FR-0741K2L", "SMD", "JLC (Extended)"],
         ["CL21A106KAYNNNE", "C180,C181", "C_0805_2012Metric", "C15850", "CL21A106KAYNNNE", "SMD", "JLC (Basic)"],
         ["B2B-PH-K-S(LF)(SN)", "J16", "JST_PH_B2B-PH-K_1x02_P2.00mm_Vertical", "C131337", "B2B-PH-K-S(LF)(SN)", "THT", "JLC (Extended); JLC hand-solders"]]
hand = "JLC hand-solders: "
rows += [["GBJ2510-F", "BR1", "Diode_Bridge_GBJ2510", "", "GBJ2510-F", "THT", hand + "body upright; seat on the lead shoulders"],
         ["TMOV20RP175E", "RV1", "TMOV20RP_ReviewOnly", "", "TMOV20RP175E", "THT", hand + "leads fit the holes as delivered; seat upright"],
         ["Fuse clip 10 x 38 mm", "F1A,F1B", "one half of F1's land each", "C223911", "01250003H", "THT", hand + "two clips; no fuse fitted"]]
with (out / "bom-jlcpcb-order.csv").open("w", newline="") as f: csv.writer(f, lineterminator="\n").writerows(rows)

F = {f.GetReference(): f for f in p.LoadBoard(str(board)).GetFootprints()}
want = {r: q for q in rows[1:] for r in q[1].split(",")}
assert len(want) == sum(len(q[1].split(",")) for q in rows[1:]), "a part is on two lines"
cpl = {r["Designator"]: r for r in csv.DictReader((old / "cpl-jlcpcb-order.csv").open(newline=""))}
MOVED = ["J2", "J5", "R22", "R23", "R24", "R25", "R67", "R68", "R69", "R70", "U36", "C3", "C4", "J6", "R1"]
was = {f.GetReference(): f for f in p.LoadBoard(str(old.parent / "board/section.kicad_pcb")).GetFootprints()}
num = lambda s: float(s.removesuffix("mm"))
lines = []


def middle(f):
    q = [a.GetPosition() for a in f.Pads()]
    return (min(a.x for a in q) + max(a.x for a in q)) / 2e6, (min(a.y for a in q) + max(a.y for a in q)) / 2e6


for r in sorted(set(want) - {"F1A", "F1B"}):
    if r in cpl and r not in MOVED:
        c = cpl[r]; f, g = F.get(r), was.get(r)
        assert f is None or (f.GetPosition() == g.GetPosition() and f.GetOrientationDegrees() == g.GetOrientationDegrees()), f"{r} moved"
        lines.append([c[k] for k in ("Designator", "Mid X", "Mid Y", "Layer", "Rotation", "Mount")]); continue
    x, y = middle(F[r]); rot = F[r].GetOrientationDegrees()
    if r in cpl:                                                                                   # s58's pick point, carried along
        g, at = was[r], F[r].GetPosition(); d = math.radians(rot - g.GetOrientationDegrees())
        dx, dy = num(cpl[r]["Mid X"]) - g.GetPosition().x / 1e6, -num(cpl[r]["Mid Y"]) - g.GetPosition().y / 1e6
        x, y = at.x / 1e6 + dx * math.cos(d) + dy * math.sin(d), at.y / 1e6 - dx * math.sin(d) + dy * math.cos(d)
    if r in cpl: rot = float(cpl[r]["Rotation"]) + rot - was[r].GetOrientationDegrees()          # keep s58's checked offset
    elif r in ("D10", "J17", "R150", "C182"):                                                              # and that of the part it copies
        k = {"D10": "D6", "J17": "J6", "R150": "R134", "C182": "C27"}[r]; rot += float(cpl[k]["Rotation"]) - was[k].GetOrientationDegrees()
    elif r == "J16": rot += 180                                                                    # JLCPCB's part has pin 1 on the other side, as the controller's J14 already allows for
    lines.append([r, f"{x:.3f}mm", f"{-y:.3f}mm", "Top", f"{180 - (180 - rot) % 360:.0f}", want[r][5]])
lines += [["F1A", "230.870mm", "-7.250mm", "Top", "0", "THT"], ["F1B", "261.830mm", "-7.250mm", "Top", "180", "THT"]]   # each clip's two slots, centred
lines.sort(key=lambda q: (q[0].rstrip("0123456789"), int("".join(c for c in q[0] if c.isdigit()))))
with (out / "cpl-jlcpcb-order.csv").open("w", newline="") as f:
    csv.writer(f, lineterminator="\n").writerows([["Designator", "Mid X", "Mid Y", "Layer", "Rotation", "Mount"], *lines])
fit = {r for r, f in F.items() if not f.IsDNP() and not r.startswith(("H", "TP", "FID"))}
have = {q[0].rstrip("AB") for q in lines}
print("on the board but not placed:", sorted(fit - have), "| placed but not on the board:", sorted(have - fit), "|", len(lines), "placements,", len(rows) - 1, "BOM lines")
sys.exit(fit != have)
