"""Block models of the parts KiCad's library has no model for: outline and height only. Run with a Python that has build123d: models.py OUT_FOLDER
x to the right, y up (the board file's y is down). Outlines are the lands' own part outlines. Heights are for looking at, not for a fit check: read for the fuse, the VH plugs,
U14 and the processor module; assumed for the tab, L2, J4 and U34."""
import sys
from pathlib import Path
from build123d import Box, Compound, Pos, export_step
out = Path(sys.argv[1]); out.mkdir(exist_ok=True)
b = lambda x0, x1, y0, y1, h, z=0: Pos((x0 + x1) / 2, (y0 + y1) / 2, z + h / 2) * Box(x1 - x0, y1 - y0, h)
PARTS = {
    "TE_63849-1": [b(-3.96, 3.96, -.42, .42, 1.5), b(-3.175, 3.175, -.4, .4, 7.95, 1.5)],                 # FASTON tab
    "Littelfuse_0454_NANO2": [b(-3.05, 3.05, -1.345, 1.345, 2.69)],
    "JST_B3P-VH": [b(-1.95, 9.87, -4.8, 2, 10.9), b(-.75, 8.67, 2, 3.7, 10.9)],                         # as the project's own B2P-VH block, one way longer
    "JST_B2P-VH": [b(-1.95, 5.91, -4.8, 2, 10.9), b(-.75, 4.71, 2, 3.7, 10.9)],
    "LFCSP-20_4x4": [b(-2, 2, -2, 2, .75)],
    "ESP32-S3-WROOM-1U": [b(-9, 9, -9.6, 9.6, 3.2)],
    "Molex_43045-1600": [b(-3.575, 24.575, -.99, 8.92, 9.91)],
    "Sunlord_SWRB1205S": [b(-6.25, 6.25, -6.25, 6.25, 5.5)],
    "WSON-6_1.5x1.5": [b(-.775, .775, -.775, .775, .8)]}
for n, s in PARTS.items(): export_step(Compound(children=s), str(out / f"{n}.step")); print(n)
