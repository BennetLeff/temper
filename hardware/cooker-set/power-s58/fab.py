"""BOM and placement files for s58: the s57 files with C126 to C129 changed. Usage: python3 -I fab.py S57_FAB_FOLDER OUT_FOLDER"""
import csv, sys
from pathlib import Path
old, out = map(Path, sys.argv[1:])
rows = list(csv.reader((old / "bom-jlcpcb-order.csv").open(newline="")))
hit = [r for r in rows if r[1] == "C126,C127,C128,C129"]
assert len(hit) == 1 and hit[0][3:5] == ["C128504", "6SVPC220MV"]
hit[0][0] = hit[0][4] = "16SVPK220M"
hit[0][3] = "C542293"
cpl = (old / "cpl-jlcpcb-order.csv").read_bytes().decode()
for was, now in (("L1,237.000mm,-43.500mm,Top,0,THT", "L1,237.000mm,-40.750mm,Top,0,THT"),          # middle of its four pins
                 ("RV1,276.500mm,-28.001mm,Top,-90,THT", "RV1,275.125mm,-28.001mm,Top,-90,THT")):   # middle of its two holes
    assert cpl.count(was) == 1
    cpl = cpl.replace(was, now)
with (out / "bom-jlcpcb-order.csv").open("w", newline="") as f:
    csv.writer(f, lineterminator="\n").writerows(rows)
(out / "cpl-jlcpcb-order.csv").write_bytes(cpl.encode())
