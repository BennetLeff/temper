"""Faults planted in copies of the makers' files, for wet.py --prove and box.py --check. Each must be found.
From the outside review of 2026-12-26: r1 to r10 are its ten; the swaps are finished parts replaced by a plain block, which both checks used to pass. The rest are our own.
name: (file, what is done to the part in it, the part of wet.py that must find it, words of the check that must fail)"""
import os
import build123d as bd
import ezdxf
from box import B
from dims import DRAINS, HANG, OUT, TOP, F

BLOCK = lambda s: B(0, 20, 0, 20, 0, 20)
less = lambda *q: lambda s: s - B(*q)
more = lambda *q: lambda s: s + B(*q)


def two(*jobs):                                     # several parts at once: [(file, change)]
    return list(jobs)


def dxf(path, change):
    doc = ezdxf.readfile(path); msp = doc.modelspace()
    change(msp); doc.saveas(path)


def hole(x, y, r):
    return lambda msp: msp.add_circle((x, -y), r, dxfattribs={"layer": "CUT"})


def short(msp):                                     # the rear strip ends 12 early
    for e in msp.query("LWPOLYLINE"):
        if e.dxf.layer == "CUT":
            e.set_points([(p[0], max(p[1], -F["EARTH"]["rear"][3] + 12)) for p in e.get_points("xy")], format="xy")


FAULTS = {
    "swap rear_sill": ([("rear_sill", BLOCK)], 2, "way out"), "swap drain_pipe_1": ([("drain_pipe_1", BLOCK)], 3, "pipes are open"), "swap wall_rear": ([("wall_rear", BLOCK)], 1, "walls reach up"),
    "r1 outlets walled up": ([("wall_rear", more(312, 316.7, 9, 191, 87, 97.4)), ("wall_left", more(139, 254, -72.7, -68, 87, 97.4))], 2, "way out"),
    "r2 lip across outlets": ([("wall_rear", more(312, 313, 9, 191, 87, 92.5)), ("wall_left", more(139, 254, -69, -68, 87, 92.5))], 2, "way out"),
    "r3 pipe plugged inside": ([("drain_pipe_1", more(24, 50, 193, 202, 25, 30))], 3, "pipes are open"), "r4 hole in a pipe's side": ([("drain_pipe_1", less(30, 40, 200, 204, 28, 34))], 3, "pipes are open"),
    "r5 air inlet's sill cut down": ([("skirt", less(14, 18, 24.5, 68, 66.5, 76.2)), ("coil_duct", less(-30, 15, 24.5, 68, 66.5, 76.2))], 3, "inlet's sill"), "r6 gap in the skirt": ([("skirt", less(100, 110, 18, 23, 65, 70))], 3, "skirt holds"),
    "r7 gutter filled": ([("rail_left_rear", more(312.9, 315.6, -60, -50, 103.7, 109.2))], 1, "gutter"), "r8 channel cut off": ([("rail_left_rear", less(316.75, 321, -70, 0, 94, 107))], 1, "channel over"),
    "r9 gap in the channel": ([("rail_left_rear", less(316.75, 321, -40, -30, 94, 107))], 1, "channel over"), "r10 wall's top cut away": ([("wall_rear", less(311, 317, -60, -20, 94.9, 97.5))], 1, "walls reach up"),
    "right rail high again": ([("rail_right_rear", more(200, 230, OUT[3] - 3, OUT[3], TOP, TOP + 7))], 1, "rail as high as"), "straight cut in a joint": ([("rail_left_front", less(OUT[0] - 1, OUT[0] + 7, 155.8, 160.1, TOP - 0.1, TOP + 9)), ("rail_right_front", less(OUT[0] - 1, OUT[0] + 7, 159.9, 164.2, TOP - 0.1, TOP + 9))], 1, "no straight way"),
    "short right bar": ([("bar_right", less(20, 33.5, 270, 290, 80, 100))], 2, "above the plate"), "short earth strip": ([("earth_strip_rear.dxf", short)], 2, "earthed strip"),
    "pipe plugged at its end": ([("drain_pipe_2", lambda s: s + bd.Pos(DRAINS[1][1], DRAINS[1][0], -1) * bd.Cylinder(6, 2))], 3, "pipes are open"),
    "gap in a fence": ([("post_fence_J5", less(205, 215, 104, 114, 60, 80))], 3, "fence"), "a hole in the lining's opening": ([("lining.dxf", hole(200, 140, 3))], 3, "fence"), "a jet over a live post": ([("jet_plate.dxf", hole(229.4, 102, 1.3))], 3, "fence"),
    "a hole more in the shield": ([("shield.dxf", hole(60, 60, 1.7))], 3, "closed nut"), "no step under the hem": ([("wall_right", more(OUT[0] + 30, OUT[1] - 20, OUT[3] - 1, OUT[3], 88, 92))], 4, "the hem hangs"),
}


def plant(name, root):
    """Spoil the files under root (its step/ and cut/)."""
    for f, change in FAULTS[name][0]:
        if f.endswith(".dxf"):
            dxf(os.path.join(root, "cut", f), change)
        else:
            p = os.path.join(root, "step", f + ".step")
            bd.export_step(change(bd.import_step(p)), p)
