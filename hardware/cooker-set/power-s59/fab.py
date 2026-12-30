"""BOM and placement files for s59: s58's, less the parts that went, plus the new ones. Positions come from the board.
Run with KiCad's Python: fab.py S58_FAB_FOLDER BOARD OUT_FOLDER"""
import csv, math, sys
from pathlib import Path
import pcbnew as p
old, board, out = map(Path, sys.argv[1:4])
rows = list(csv.reader((old / "bom-jlcpcb-order.csv").open(newline="")))
row = lambda ref: next(r for r in rows if ref in r[1].split(","))
for r in ("F2", "R130", "R38"):                                                           # R38: NT1, plain copper, took its place
    if any(r in q[1].split(",") for q in rows):
        q = row(r); assert q[1] == r; rows.remove(q)
q = row("J3"); q[1], q[3], q[4], q[6] = "J3,J18,J19", "C160745", "B2P3-VH(LF)(SN)", "JLC (Extended); 21,770 in stock 2026-12-29; JLC hand-solders"
q = row("L1"); q[0] = q[4] = "B82726S2203A020"; q[3] = "C1534260"; q[6] = "JLC (Extended), Global Sourcing; none in stock 2026-12-29; JLC hand-solders"
q = row("C5"); assert q[1] == "C5,C6"; q[0], q[3], q[4] = "B32676G1106K", "C7079099", "B32676G1106K Z 1"
q[6] = "JLC (Extended), Global Sourcing: DigiKey 495-B32676G1106KZ1-ND, 18,689 there 2026-12-29, none at JLC; C3789525 is TDK's own number B32676G1106K000, none either; JLC hand-solders"
q = row("U47"); q[0] = q[4] = "74LVC1G17GV,125"; q[3] = "C6076"; q[6] = "JLC (Extended); Nexperia, 1,739 in stock 2026-12-29; no other maker: U40 sets the bias-loss trip time"
row("D4")[1] += ",D21"
q = row("C21"); q[1] = ",".join(f"C{n}" for n in (*range(201, 208), *range(211, 218))); q[2] = "Bank_Film_P22.5_Radial"
q[6] = "JLC (Extended), Global Sourcing; no public JLC number: select the private-library stock at the BOM step; JLC hand-solders. C208 and C218 stay empty"
q = row("R125"); assert q[1] == "R125"; rows.remove(q); row("R124")[1] += ",R125"      # 33 k to 10 k
q = row("C55"); assert q[1] == "C55,C56,C62,C63"; rows.remove(q)                        # not fitted, nothing else on that line; edit.py marks them on the board
q = row("D6"); assert q[1] == "D6,D7,D8,D9"; q[1] = "D10"                                # the 60 V diode stays at K1 only
rows.insert(rows.index(q), ["RB058LAM150TR", "D6,D7,D8,D9", q[2], "C509924", "RB058LAM150TR", "SMD", "JLC (Extended); ROHM, 150 V; 3,000 in stock 2026-12-30, one reel. The same part in ROHM's car grade is RB058LAM150TFTR, C3759613"])
row("J6")[1] = "J6,J17"; row("R134")[1] += ",R150"; row("C27")[1] += ",C182"
rows += [["HF105F-1/012D-1HSTF", "K1", "Relay_Hongfa_HF105F-1_1A", "C5312067", "HF105F-1/012D-1HSTF", "THT", "JLC (Extended); 365 in stock 2026-12-23; JLC hand-solders"],
         ["RC2512FK-7W120RL", "R152", "R_2512_6332Metric", "C7276687", "RC2512FK-7W120RL", "SMD", "JLC (Extended); the 2 W type (7W), not the 1 W one"],
         ["3403.0160.11", "F3", "Fuse_Schurter_UMT250", "C3156959", "3403.0160.11", "SMD", "JLC (Extended); 69 in stock 2026-12-23"],
         ["AC05000003309JAC00", "R147", "R_Axial_DIN0918_L18.0mm_D9.0mm_P25.40mm_Horizontal", "C511506", "AC05000003309JAC00", "THT", "JLC (Extended); leave 3 mm under the body"],
         ["AC1020", "T2", "CT_Talema_AC1020", "", "AC1020", "THT", "Global Sourcing (DigiKey); C5576130 had none on 2026-12-23. The live lead goes through its hole"],
         ["RC1206FR-07100RL", "R148,R149", "R_1206_3216Metric", "C137392", "RC1206FR-07100RL", "SMD", "JLC (Extended)"],
         ["RC0603FR-0741K2L", "R151", "R_0603_1608Metric", "C185330", "RC0603FR-0741K2L", "SMD", "JLC (Extended)"],
         ["CL21A106KAYNNNE", "C180,C181", "C_0805_2012Metric", "C15850", "CL21A106KAYNNNE", "SMD", "JLC (Basic)"],
         ["CL10C100JB8NNNC", "C183", "C_0603_1608Metric", "C1634", "CL10C100JB8NNNC", "SMD", "JLC (Basic); C0G, 10 pF"],
         ["B4B-PH-K-S(LF)(SN)", "J16", "JST_PH_B4B-PH-K_1x04_P2.00mm_Vertical", "C131334", "B4B-PH-K-S(LF)(SN)", "THT", "JLC (Extended); 71,422 in stock 2026-12-29; JLC hand-solders"],
         ["HF118F/012-1HS5", "K2", "Relay_Hongfa_HF118F_1HS5", "C5322261", "HF118F/012-1HS5", "THT", "JLC (Extended); 800 in stock 2026-12-29; JLC hand-solders. The 12 V one"],
         ["AC05000008209JAC00", "R153", "R_Axial_Vishay_AC05_P22.5", "C1364739", "AC05000008209JAC00", "THT", "JLC (Extended), Global Sourcing; 5 in stock 2026-12-29; leave 3 mm under the body"],
         ["PTF-77-B", "F4", "Fuseholder_XFCN_PTF-77-B", "C22465955", "PTF-77-B", "THT", "JLC (Extended); 8,000 in stock 2026-12-29; JLC hand-solders; holder only, no fuse fitted"]]
hand = "JLC hand-solders: "
rows += [["GBJ2510-F", "BR1", "Diode_Bridge_GBJ2510", "C526644", "GBJ2510-F", "THT", hand + "body upright; seat on the lead shoulders"],
         ["TMOV20RP175E", "RV1", "TMOV20RP_ReviewOnly", "C1527834", "TMOV20RP175E", "THT", hand + "leads fit the holes as delivered; seat upright"],
         ["Fuse clip 10 x 38 mm", "F1A,F1B", "one half of F1's land each", "C223911", "01250003H", "THT", hand + "two clips; no fuse fitted"]]
F = {f.GetReference(): f for f in p.LoadBoard(str(board)).GetFootprints()}
BARS = {"HoT-1-3-6-I-N-D": ("C56124824", 3580), "HoT-1-3-30-I-W-D": ("C54291960", 8985), "HoT-1-4-11-I-W-D": ("C56124826", 5000), "HoT-1-4.5-14-I-W-D": ("C56124825", 2900),
        "HoT-1-5-16-I-W-D": ("C56124839", 4910), "HoT-1-5-21-I-W-D": ("C48642456", 1050), "HoT-1-5-40-I-W-D": ("C48686842", 2670),
        "HoT-1-6-11-I-W-D": ("C49353902", 4245), "HoT-1-6-18-I-W-D": ("C49353899", 3441), "HoT-1-6-25-I-W-D": ("C56124847", 1000)}      # Milliohm's solid copper bars, 1 mm; stock at JLC 2026-12-29
bars = sorted((r for r in F if r[0] == "W"), key=lambda r: int(r[1:]))
for v in sorted({F[r].GetValue() for r in bars}):
    of = [r for r in bars if F[r].GetValue() == v]
    rows.append([v, ",".join(of), str(F[of[0]].GetFPID().GetLibItemName()), BARS[v][0], v, "SMD", f"JLC (Extended); {BARS[v][1]:,} in stock 2026-12-29; copper bar on tape, machine-placed; see the CPL for the side"])
with (out / "bom-jlcpcb-order.csv").open("w", newline="") as f: csv.writer(f, lineterminator="\n").writerows(rows)

want = {r: q for q in rows[1:] for r in q[1].split(",")}
assert len(want) == sum(len(q[1].split(",")) for q in rows[1:]), "a part is on two lines"
cpl = {r["Designator"]: r for r in csv.DictReader((old / "cpl-jlcpcb-order.csv").open(newline=""))}
MOVED = ["J2", "J5", "R22", "R23", "R24", "R25", "R67", "R68", "R69", "R70", "U36", "C3", "C4", "J6", "R1", "J3", "R42", "D4", "D5", "R13"]
# s58's lines that JLCPCB's own footprints do not agree with (read 2026-12-29). Pin 1 of theirs: J4 right (ours left); PS2's -V top left (ours bottom right).
# T1: theirs is centred on the four pads, 1.1 mm below the body's centre
FIX = {"J4": {"Mid Y": "-181.500mm", "Rotation": "180"}, "PS2": {"Rotation": "180"}, "T1": {"Mid Y": "-111.100mm"}}
was = {f.GetReference(): f for f in p.LoadBoard(str(old.parent / "board/section.kicad_pcb")).GetFootprints()}
num = lambda s: float(s.removesuffix("mm"))
lines = []


def middle(f):
    q = [a.GetPosition() for a in f.Pads()]
    return (min(a.x for a in q) + max(a.x for a in q)) / 2e6, (min(a.y for a in q) + max(a.y for a in q)) / 2e6


for r in sorted(set(want) - {"F1A", "F1B"}):
    if r in cpl and r not in MOVED:
        c = {**cpl[r], **FIX.get(r, {})}; f, g = F.get(r), was.get(r)
        assert f is None or (f.GetPosition() == g.GetPosition() and f.GetOrientationDegrees() == g.GetOrientationDegrees()), f"{r} moved"
        lines.append([c[k] for k in ("Designator", "Mid X", "Mid Y", "Layer", "Rotation", "Mount")]); continue
    x, y = middle(F[r]); rot = F[r].GetOrientationDegrees()
    if r in cpl:                                                                                   # s58's pick point, carried along
        g, at = was[r], F[r].GetPosition(); d = math.radians(rot - g.GetOrientationDegrees())
        dx, dy = num(cpl[r]["Mid X"]) - g.GetPosition().x / 1e6, -num(cpl[r]["Mid Y"]) - g.GetPosition().y / 1e6
        x, y = at.x / 1e6 + dx * math.cos(d) + dy * math.sin(d), at.y / 1e6 - dx * math.sin(d) + dy * math.cos(d)
    if r in cpl: rot = float(cpl[r]["Rotation"]) + rot - was[r].GetOrientationDegrees()          # keep s58's checked offset
    elif r in ("D10", "J17", "R150", "C182", "C183", "J18", "J19", "D21"):                                                              # and that of the part it copies
        k = {"D10": "D6", "J17": "J6", "R150": "R134", "C182": "C27", "C183": "C167", "J18": "J3", "J19": "J3", "D21": "D4"}[r]; rot += float(cpl[k]["Rotation"]) - was[k].GetOrientationDegrees()
    elif r == "J16": rot += 180                                                                    # JLCPCB's part has pin 1 on the other side, as the controller's J14 already allows for
    lines.append([r, f"{x:.3f}mm", f"{-y:.3f}mm", "Bottom" if F[r].IsFlipped() else "Top", f"{180 - (180 - rot) % 360:.0f}", want[r][5]])
lines += [["F1A", "230.870mm", "-7.250mm", "Top", "0", "THT"], ["F1B", "261.830mm", "-7.250mm", "Top", "180", "THT"]]   # each clip's two slots, centred
lines.sort(key=lambda q: (q[0].rstrip("0123456789"), int("".join(c for c in q[0] if c.isdigit()))))
with (out / "cpl-jlcpcb-order.csv").open("w", newline="") as f:
    csv.writer(f, lineterminator="\n").writerows([["Designator", "Mid X", "Mid Y", "Layer", "Rotation", "Mount"], *lines])
fit = {r for r, f in F.items() if not f.IsDNP() and not r.startswith(("H", "TP", "FID", "NT"))}
have = {q[0].rstrip("AB") for q in lines}
print("on the board but not placed:", sorted(fit - have), "| placed but not on the board:", sorted(have - fit), "|", len(lines), "placements,", len(rows) - 1, "BOM lines")
sys.exit(fit != have)
