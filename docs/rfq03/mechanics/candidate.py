"""E6 trial CAD in fascia u,v,w. Use only with the pinned R43 parts as geometry donors."""
import math
from pathlib import Path
import sys

import build123d as b
from OCP.BRepExtrema import BRepExtrema_DistShapeShape

source = Path(sys.argv[1]) / "output/temper-manufacturing-r43/STEP/parts"
local = b.Rot(-35, 0, 0) * b.Pos(0, 0, -105 + 82 * math.tan(math.radians(35)))


def read(name):
    return local * b.import_step(source / (name + ".step"))


def save(name, shape):
    b.export_step(shape, name + ".step")
    new = b.import_step(name + ".step")
    print(name, len(new.solids()), int(new.is_valid), f"{new.volume:.5f}")
    return new


def gap(name, a, b):
    d = BRepExtrema_DistShapeShape(a.wrapped, b.wrapped)
    print(name, f"{d.Value():.5f}")


def cylinder(r, h, z):
    return b.Pos(0, 0, z + h / 2) * b.Cylinder(r, h)


# A tap pilot, no thread model. The same stud without its flange at the other corners.
post = cylinder(2.1, 5, 0)
pilot = cylinder(0.8, 7, -1)
foot = save("corner", (post + cylinder(9.5, 1.6, 0)) - pilot)
save("stud", post - pilot)
original = read("controls_open_OLED_carrier")
carrier = original
for u in [-76.6, 6.6]:
    for v in [45, 83]:
        # Remove the original boss and M2 blind pilot. Open relief into lens window.
        slot = b.extrude(b.RectangleRounded(8.0, 11.0, 1.5), amount=6)
        carrier -= b.Pos(u, v + (1.5 if v == 45 else -1.5), -10.5) * slot
carrier -= b.Pos(-35, 83, -10.5) * b.extrude(b.RectangleRounded(56, 8, 1.5), amount=6)
carrier = save("carrier", carrier)
module = b.Pos(0, 0, 1.5) * read("controls_Newhaven_OLED_module")
glass = b.Pos(0, 0, 1.5) * read("controls_Newhaven_OLED_bezel_envelope")
gap("module", module, carrier)
gap("glass", glass, carrier)
gap("lens", glass, read("controls_flush_front_lens"))
# Expanded rectangular plug of the complete trimmed J3 envelope including registration.
gap("trim", b.Pos(-35, 83.5, -7.15) * b.Box(52, 4, 1.7), carrier)
for u in [-76.6, 6.6]:
    for v in [45, 83]:
        head = b.Pos(u, v, 0) * cylinder(2.5, 1.7, -8)
        gap("screw", head, carrier)
        gap("glass_edge", head, glass)
# Whole drift envelope, including flange thickness tolerance.
gap("J4", b.Pos(-76.6, 45, -13.15) * b.Box(20.2, 20.2, 1.7), read("harness_SELV_J4_to_controller"))
