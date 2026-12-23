#!/usr/bin/env python3
"""Order files for the power board with JLCPCB also fitting BR1, RV1 and the two F1 clips.

Reads the locked fab files, never changes them, and writes bom.csv and cpl.csv into the folder named on the command line.
Run: python3 -I make_order.py FOLDER
"""
import csv, os, sys

here = os.path.dirname(os.path.abspath(__file__))
fab = os.path.join(here, "../power-s58/fab")
CLIP_X, F1_Y = (230.87, 261.83), -7.25          # each clip's two slots, centred; check_cooker.py compares them with the board
ADD = [
    ("GBJ2510-F", "BR1", "Diode_Bridge_GBJ2510", "", "GBJ2510-F", "body upright; seat on the lead shoulders"),
    ("TMOV20RP175E", "RV1", "TMOV20RP_ReviewOnly", "", "TMOV20RP175E", "leads fit the holes as delivered; seat upright"),
    ("Fuse clip 10 x 38 mm", "F1A,F1B", "one half of F1's land each", "C223911", "01250003H", "two clips; no fuse fitted"),
]


def read(name):
    with open(os.path.join(fab, name), newline="") as f:
        return list(csv.reader(f))


bom, cpl = read("bom-jlcpcb-order.csv"), read("cpl-jlcpcb-order.csv")
have = {d for r in bom[1:] for d in r[1].split(",")}
assert not have & {"BR1", "RV1", "F1", "F1A", "F1B"} and {"BR1", "RV1", "F1"} <= {r[0] for r in cpl}
bom += [[c, d, fp, lcsc, mpn, "THT", "JLC hand-solders: " + how] for c, d, fp, lcsc, mpn, how in ADD]
cpl = [r for r in cpl if r[0] != "F1"] + [[n, f"{x:.3f}mm", f"{F1_Y:.3f}mm", "Top", r, "THT"] for n, x, r in zip(("F1A", "F1B"), CLIP_X, ("0", "180"))]
if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    for name, table in (("bom.csv", bom), ("cpl.csv", cpl)):
        with open(os.path.join(out, name), "w", newline="") as f:
            csv.writer(f, lineterminator="\r\n").writerows(table)
