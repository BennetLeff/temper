"""Convert the archived order CSVs to rows for the Rust checker."""

import csv
import sys

out = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_NONE)
with open("power-bom.csv", encoding="utf-8-sig", newline="") as handle:
    for row in csv.DictReader(handle):
        for ref in row["Designator"].split(","):
            out.writerow(("section", "bom", ref, "-", row["Comment"], row["LCSC Part #"], "-", "-"))
for side, path in (("section", "power-cpl.csv"), ("controller", "cpl.csv")):
    with open(path, encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            out.writerow((side, "cpl", row["Designator"], "-", row["Layer"], row["Mount"], "-", "-"))
