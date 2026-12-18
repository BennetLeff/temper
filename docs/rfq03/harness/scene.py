"""Exact distances to the private R8 and U61 overlay. No production assembly export."""

import math
import runpy
import sys
from functools import lru_cache
from pathlib import Path

from OCP.BRepBuilderAPI import BRepBuilderAPI_MakePolygon
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
from OCP.gp import gp_Pnt

here = Path(__file__).resolve().parent
assert Path(".scratch").is_file()
g = runpy.run_path(str(here.parent / "coverage/geometry.py"))
assert (
    Path("registered.json").read_bytes() == (here.parent / "coverage/registered.json").read_bytes()
)
sys.path.insert(0, str(Path("evidence/ps3").resolve()))
import check_ps3_clearances as rules  # noqa: E402
import harness_r19 as bends  # noqa: E402

catalog = g["catalog"]
r8 = g["r8"]
bounds, gap, distance, point = (g[name] for name in ("bounds", "gap", "distance", "point"))
old = {"harness_probe_M12_to_controller", "harness_rim_NTC_breakout_to_J12"}
env = {n: p["bbox"] for n, p in catalog.items() if g["groups"][n] == "screened" and n not in old}
env.update({"R8." + n: bounds(sh) for n, sh in r8.items()})
assert len(env) == 556
hot = {n for n in env if rules.cls(n) == "hot"}
assert len(hot) == 33
assert hot <= set(env) and "harness_mains_J11_to_PS3_AC" in hot


def wire(pts):
    mk = BRepBuilderAPI_MakePolygon()
    for p in pts:
        mk.Add(gp_Pnt(*p))
    assert mk.IsDone()
    return mk.Wire()


def box(x, y, z, dx, dy, dz):
    return BRepPrimAPI_MakeBox(gp_Pnt(x - dx / 2, y - dy / 2, z), dx, dy, dz).Shape()


@lru_cache(maxsize=4096)
def closest(pts, radius=0, limit=12.0):
    obj = wire(pts) if len(pts) > 1 else point(pts[0])
    return check(obj, radius, limit)


def check(obj, radius=0, limit=12.0):
    bb = bounds(obj)
    hits = []
    for n, other in env.items():
        if gap(bb, other) > limit + radius + 0.002:
            continue
        if n.startswith("R8."):
            d = distance(obj, r8[n[3:]])
        else:
            d = g["to_part"](obj, n, limit + radius + 0.002)
        if d - radius <= limit:
            hits.append((round(d - radius, 5), n))
    return sorted(hits)


def path(pts, od):
    if len(pts) == 2:
        return tuple(pts), math.inf
    return bends._fillet(pts, 3.2 * od)
