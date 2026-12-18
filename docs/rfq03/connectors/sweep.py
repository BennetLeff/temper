"""OpenCascade probes of the connector and cable boundaries in the R43 pose."""

import sys
from pathlib import Path

from build123d import Box, Pos, import_step

step = import_step(sys.argv[1])


def solid(xmin, ymin):
    parts = [
        s
        for s in step.solids()
        if abs(s.bounding_box().min.X - xmin) < 0.002
        and abs(-s.bounding_box().max.Y - ymin) < 0.002
    ]
    assert len(parts) == 1
    return Pos(-141, 236, 26) * parts[0]


ps2 = solid(160.300, 0.400)
assert abs(ps2.bounding_box().max.X - 71.700) < 0.001
# The nominal test also includes the 5.40 mm upper width on the F2 drawing.
f2 = Pos(128.35, 118.4, 30.2) * Box(15.4, 5.4, 5.4)
for projection in [3.700, 3.868, 3.950, 5.700]:
    # 30 mm travel extruded with the whole plug to catch intermediate obstructions.
    j3 = Pos(76.65 - projection + 5.25, 228.15, 50.75) * Box(10.5, 11.82, 46.5)
    j11 = Pos(125.5, 110.75 + projection - 5.25, 50.75) * Box(11.82, 10.5, 46.5)
    a, b = j3.distance(ps2), j11.distance(f2)
    print(f"Projection {projection:.3f}    J3 to PS2 {a:.3f}    J11 to F2 {b:.3f}")
    assert abs(a - max(0, 4.950 - projection)) < 0.002
    assert abs(b - max(0, 4.95 - projection)) < 0.002

# R43 reports PASS on its restraint logic even if an unsupported span touches a
# component. Exercise the prior span on the same two capacitor bodies.
sys.path.insert(0, str(Path.cwd() / "src"))
import r43_world as w  # noqa: E402
from harness_r11 import _tube  # noqa: E402

recipe = w.W42.AC_ROUTE
new = import_step("STEP/parts/harness_mains_J11_to_PS3_AC.step")
assert recipe[3:5] == ((52.0, 128.0, 65.0), (0.0, 128.0, 65.0))
w.W42.AC_ROUTE = recipe[:3] + recipe[5:]
original = _tube(w.centerline("ac")[0], w.OD_AC / 2)
w.W42.AC_ROUTE = recipe
for ref, ymin in [("C151", 90.95), ("C152", 105.95)]:
    cap = solid(161.0, ymin)
    before, after = cap.distance(original), cap.distance(new)
    print(f"Guide to {ref}    prior {before:.3f}    raised {after:.3f}")
    if ref == "C152":
        assert before < 0.001
    assert after > 3.0
