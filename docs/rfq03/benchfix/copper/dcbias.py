"""Effective capacitance of one 10 uF output capacitor at the RECOM span, from the Taiyo Yuden
TY-COMPAS DC-bias export. argv: csv. The data is for MSASU32MAB7106KPNA01, the maker's recommended
substitute for the BOM's UMK325AB7106KM-T, which has no curve of its own. Tolerance -10 % and X7R
temperature -15 % are stacked for the worst case; ageing is not included."""

import sys
from pathlib import Path

rows = {}
for line in Path(sys.argv[1]).read_text(encoding="utf-8-sig").splitlines():
    cells = line.split(",")
    try:
        rows[float(cells[0])] = float(cells[1])
    except (ValueError, IndexError):
        pass
for volts in (17.0, 18.0, 19.0):
    typical = 10.0 * (1 + rows[volts] / 100)
    print(f"{volts:g} V: typical {typical:.2f} uF, worst {typical * 0.90 * 0.85:.2f} uF")
