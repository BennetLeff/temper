"""Faults planted in copies of the makers' files, for wet.py --prove and box.py --check. Each must be found.
From the outside review of 2026-12-26: r1 to r10 are its ten; the swaps are finished parts replaced by a plain block, which both checks used to pass. The rest are our own.
The last block is from the second outside review of 2026-12-27: what wet.py passed until then, and faults of the parts that are new since.
name: (file, what is done to the part in it, the part of wet.py that must find it, words of the check that must fail)"""
import os
import build123d as bd
import ezdxf
import box as M
from box import B
from dims import DRAINS, DZ, HANG, LENS, OUT, PLATE, TOP, W, X0, X1, Y0, Y1, F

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


def slot(x0, x1, y0, y1):
    return lambda msp: msp.add_lwpolyline([(x0, -y0), (x0, -y1), (x1, -y1), (x1, -y0)], close=True, dxfattribs={"layer": "CUT"})


def short(msp):                                     # the rear strip ends 12 early
    for e in msp.query("LWPOLYLINE"):
        if e.dxf.layer == "CUT":
            e.set_points([(p[0], max(p[1], -F["EARTH"]["rear"][3] + 12)) for p in e.get_points("xy")], format="xy")


GONE = lambda s: bd.Pos(0, 0, -500) * s            # a bought part, "seal:" and its name in box.seals(): forgotten


def turned(k):                                      # the louvres of the k-th front grille slope the wrong way
    def f(s):
        v = M.VENTS["front"][k]; old = M.TILT
        s = s - B(X0 - W - 0.01, X0 + 0.01, v[0], v[1], v[2], v[3])
        M.TILT = -old
        try:
            return s.fuse(*M.grille("front", *v)[0])
        finally:
            M.TILT = old
    return f


V0, V1 = M.VENTS["front"]
FAULTS = {
    "swap rear_sill": ([("rear_sill", BLOCK)], 2, "way out"), "swap drain_pipe_1": ([("drain_pipe_1", BLOCK)], 3, "pipes are open"), "swap wall_rear": ([("wall_rear", BLOCK)], 1, "walls reach up"),
    "r1 outlets walled up": ([("wall_rear", more(312, 316.7, 9, 191, 87, 97.4)), ("wall_left", more(139, 254, -72.7, -68, 87, 97.4))], 2, "way out"),
    "r2 lip across outlets": ([("wall_rear", more(312, 313, 9, 191, 87, 92.5)), ("wall_left", more(139, 254, -69, -68, 87, 92.5))], 2, "way out"),
    "r3 pipe plugged inside": ([("drain_pipe_1", more(24, 50, 193, 202, 25, 30))], 3, "pipes are open"), "r4 hole in a pipe's side": ([("drain_pipe_1", less(30, 40, 200, 204, 28, 34))], 3, "pipes are open"),
    "r5 air inlet's sill cut down": ([("skirt", less(14, 18, 24.5, 68, 66.5, 76.2)), ("coil_duct", less(-30, 15, 24.5, 68, 66.5, 76.2))], 3, "inlet's sill"), "r6 gap in the skirt": ([("skirt", less(100, 110, 18, 23, 65, 70))], 3, "skirt holds"),
    "r7 trough filled": ([("rail_left_rear", more(312.9, 315.6, -60, -50, 103.7, 109.2))], 1, "trough over"), "r8 trough's outside cut off": ([("rail_left_rear", less(316.75, 321, -70, 0, 94, 112))], 1, "trough over"),
    "r9 gap in the trough": ([("rail_left_rear", less(316.75, 321, -40, -30, 94, 112))], 1, "trough over"), "r10 wall's top cut away": ([("wall_rear", less(311, 317, -60, -20, 94.9, 97.5))], 1, "walls reach up"),
    "right rail high again": ([("rail_right_rear", more(200, 230, OUT[3] - 3, OUT[3], TOP, TOP + 7))], 1, "rail as high as"), "straight cut in a joint": ([("rail_left_front", less(OUT[0] - 1, OUT[0] + 7, 155.8, 160.1, TOP - 0.1, TOP + 9)), ("rail_right_front", less(OUT[0] - 1, OUT[0] + 7, 159.9, 164.2, TOP - 0.1, TOP + 9))], 1, "no straight way"),
    "short right bar": ([("bar_right", less(20, 33.5, 270, 290, 80, 100))], 2, "above the plate"), "short earth strip": ([("earth_strip_rear.dxf", short)], 2, "earthed strip"),
    "pipe plugged at its end": ([("drain_pipe_2", lambda s: s + bd.Pos(DRAINS[1][1], DRAINS[1][0], -1) * bd.Cylinder(6, 2))], 3, "pipes are open"),
    "gap in a fence": ([("post_fence_J5", less(205, 215, 104, 114, 60, 80))], 3, "fence"), "a hole in the lining's opening": ([("lining.dxf", hole(200, 140, 3))], 3, "fence"), "a jet over a live post": ([("jet_plate.dxf", hole(229.4, 102, 1.3))], 3, "fence"),
    "a hole more in the shield": ([("shield.dxf", hole(60, 60, 1.7))], 3, "closed nut"), "no step under the hem": ([("wall_right", more(OUT[0] + 30, OUT[1] - 20, OUT[3] - 1, OUT[3], 88, 92))], 4, "the hem hangs"),

    "no foam at the rear outlet": ([("seal:rear_foam", GONE)], 2, "foam fills"), "no foam at the left outlet": ([("seal:side_foam", GONE)], 2, "foam fills"), "no foam under the deck": ([("seal:deck_foam", GONE)], 1, "step for the foam"),
    "a gap in the deck's foam": ([("seal:deck_foam", less(100, 110, OUT[2], OUT[2] + 5, 97, 101))], 1, "step for the foam"),
    "left fan's louvres reversed": ([("wall_front", turned(1))], 5, "slats stop"), "left fan's louvres gone": ([("wall_front", less(X0 - W - 1, X0 + 1, *V1))], 5, "slats stop"), "right fan's vanes gone": ([("wall_front", less(X0 - W - 1, X0 + 2.5, *V0))], 5, "vanes before"),
    "louvres in place of the vanes, reversed": ([("wall_front", lambda s: turned(0)(s - B(X0 - W - 1, X0 + 2.5, *V0)))], 5, "vanes before"), "one vane broken out": ([("wall_front", less(X0 - W - 1, X0 + 2.5, 76, 82, 20, 40))], 5, "vanes before"),
    "a slat across the vanes gone": ([("wall_front", less(X0 - W - 1, X0 + 0.1, V0[0] + 5, V0[0] + 25, 40, 46))], 5, "slats across"), "no dam behind the vanes": ([("wall_front", less(X0 + 0.85, X0 + 2.5, V0[0], V0[1], 5.4, 10.3))], 5, "floor falls"),
    "a notch in the dam": ([("wall_front", less(X0 + 0.85, X0 + 2.5, 60, 63, 5.4, 10.3))], 5, "floor falls"),
    "rail 4 lower round the front left corner": ([("rail_left_front", less(OUT[0] - 1, OUT[0] + 8.5, OUT[2] - 1, OUT[2] + 8.5, TOP + 3, TOP + 9))], 1, "four corners"), "rail cut to the deck at the rear right corner": ([("rail_right_rear", less(OUT[1] - 8.5, OUT[1] + 1, OUT[3] - 8.5, OUT[3] + 1, TOP, TOP + 9))], 1, "four corners"),
    "a slot through the wall over the inlet": ([("wall_rear", less(311, 318, -50, -20, 94.8, 96.4))], 1, "hole in the four walls"), "a 3 x 3 hole in the right wall": ([("wall_right", less(148, 151, OUT[3] - 9, OUT[3] + 1, 69, 72))], 1, "hole in the four walls"),
    "a hole in the deck": ([("deck", less(-20, -10, -40, -30, 90, 110))], 1, "no hole in the deck"), "a 2 x 2 hole in the deck": ([("deck", less(200, 202, -62, -60, 90, 110))], 1, "no hole in the deck"),
    "no skin along the front": ([("rail_left_front", less(OUT[0] - 1, OUT[0] + 1.6, -60, 150, 90, DZ)), ("rail_right_front", less(OUT[0] - 1, OUT[0] + 1.6, 170, 280, 90, DZ))], 1, "skin hangs"),
    "the deck stands 0.6 off": ([("deck", less(-90, 330, -80, 300, DZ - 1, DZ + 0.6))], 1, "underside lies"), "no step in the deck for the foam": ([("deck", lambda s: s + M.seal_ring(1.7, DZ, DZ + 2.1))], 1, "step for the foam"),
    "a 0.4 mm slit in the skirt": ([("skirt", less(100, 100.4, 18, 23, 65, 80))], 3, "skirt holds"), "the trough's left end shut": ([("rail_left_rear", more(OUT[1] - 0.5, OUT[1] + 3, -69, -68, 99, 109))], 1, "trough over"), "no apron before the seam": ([("rail_left_rear", less(OUT[1] + 0.2, OUT[1] + 3, -70, -3, 96, 98.9))], 1, "trough over"),
    "a groove across the trough's outer wall": ([("rail_left_rear", less(OUT[1] + 1.6, OUT[1] + 4, -40, -36, TOP + 1, TOP + 8))], 1, "trough over"),

    # what a fourth review found that wet.py did not, 2026-12-27; all by the general checks of parts 6 and 7
    "a window through the trough's outer wall": ([("rail_left_rear", less(OUT[1] + 1.5, OUT[1] + 4, -40, -30, TOP - 1, TOP + 2))], 6, "out of the trough"),
    "a 0.5 slit in the trough's floor": ([("rail_left_rear", less(OUT[1] + 0.15, OUT[1] + 0.45, -60, -20, TOP - 6, TOP + 1))], 6, "out of the trough"),
    "a hole through the rear left corner": ([("wall_rear", lambda s: s - bd.Pos(-70, 314, 60) * bd.Rot(0, 0, -45) * bd.Box(16, 3, 3))], 6, "four walls"),
    "a pocket in the rear left corner that leaves 1.3": ([("wall_rear", lambda s: s - bd.Pos(-70, 314, 60) * bd.Rot(0, 0, 45) * bd.Box(16, 3, 3))], 6, "under 2 mm of wall"),
    "a window in the shield": ([("shield.dxf", slot(60, 70, 220, 240))], 7, "drawings are cut.py's"), "a slot in the jet plate outside the skirt": ([("jet_plate.dxf", slot(296, 302, 220, 240))], 7, "no opening but those"), "a slot in the jet plate beside the left bar": ([("jet_plate.dxf", slot(60, 90, 14.8, 17.8))], 7, "no opening but those"),
    "a window in the lining": ([("lining.dxf", slot(60, 70, 100, 110))], 7, "no opening but those"), "a hole in the coil duct's floor": ([("coil_duct", less(-5, -1, 90, 94, 60, 70))], 6, "air duct is closed"),
    "a gap of 0.25 under the rail": ([("rail_left_front", less(OUT[0] + 1.7, OUT[0] + 6, -50, 150, TOP - 0.1, TOP + 0.25))], 6, "in under the rail"),
    # and our own
    "a hole through the front right corner": ([("wall_front", lambda s: s - bd.Pos(292, -80, 40) * bd.Rot(0, 0, 45) * bd.Box(3, 20, 2))], 6, "four walls"), "a slanting hole through the right wall": ([("wall_right", lambda s: s - bd.Pos(292, 230, 30) * bd.Rot(0, 40, 0) * bd.Box(30, 1.5, 1.5))], 6, "from outside into the box"),
    "a hole in the trough's right end": ([("rail_left_rear", less(OUT[1] + 0.2, OUT[1] + 1.4, -6, -3, TOP, TOP + 1.2))], 6, "trough's end"), "a hole through the rail's foot at the rear right corner": ([("rail_right_rear", lambda s: s - bd.Pos(290.5, 312.5, TOP + 1) * bd.Rot(0, 0, -45) * bd.Box(2, 20, 1.2))], 6, "under or through the rail"),
    "a groove across the wall's top under the foam": ([("wall_left", less(80, 83, OUT[2] - 1, Y0 + 4, DZ - 1.5, DZ + 1))], 6, "from outside into the box"), "a hole in the side of the coil duct": ([("coil_duct", less(-6, -3, 32, 44, 68, 71))], 6, "air duct is closed"),
    "the wall's ledge missing on the right": ([("wall_right", less(-50, 290, Y1 - 5, Y1, DZ - 5, DZ + 1))], 1, "foam lies on"), "a slot in the cover": ([("cover.dxf", slot(140, 160, 70, 74))], 7, "no opening but those"), "a slot in the base": ([("base.dxf", slot(150, 170, 100, 104))], 7, "drawings are cut.py's"),

    # what a fifth review found that wet.py did not, 2026-12-27: its nine misses, then our own
    "a window in a post's fence between two old heights": ([("post_fence_J2", lambda s: s - B(F["PILLARS"]["J2"][0] - 3, F["PILLARS"]["J2"][0] + 3, F["PILLARS"]["J2"][1], F["PILLARS"]["J2"][1] + 40, 67.2, 68.7))], 3, "whole fence"),
    "a level slit in the skirt": ([("skirt", less(100, 130, 18, 23, 68.2, 69.2))], 3, "skirt holds"), "a low window in the rear bar": ([("bar_rear", less(298, 308, 230, 240, PLATE + 1.4, PLATE + 2.4))], 2, "above the plate"),
    "a hole down through the rear sill": ([("rear_sill", less(303, 309.5, 40, 46, PLATE - 0.5, PLATE + 3))], 6, "no way down"), "a hole down through the air duct's floor": ([("air_duct", less(200, 203, -50, -47, PLATE - 0.5, PLATE + 3))], 6, "no way down"),
    "a low window in the air duct's cheek": ([("air_duct", less(137, 140, -40, -35, PLATE + 2.6, PLATE + 3.8))], 2, "above the plate"), "a gap in the drip rim": ([("drip_rim", less(50, 70, 5, 20, 60, 70))], 3, "drip rim"),
    "a hole in the coil duct's ramp": ([("coil_duct", less(11.4, 14.4, 90, 94, 60, 79))], 6, "air duct is closed"), "a pinhole in a drain pipe": ([("drain_pipe_1", less(30, 32, 200, 204, 20.05, 20.75))], 6, "do not leak"),
    "a hole in the display pocket's floor": ([("deck", less(LENS[0] + 0.5, LENS[0] + 3.5, LENS[2] + 0.5, LENS[2] + 3.5, DZ - 1, TOP + 1))], 1, "no hole in the deck"),
    "a hole in the knob's pocket": ([("deck", less(-50, -47, 230, 233, DZ - 1, TOP + 1))], 1, "no hole in the deck"),
    "the rear left corner's top not filled": ([("wall_rear", lambda s: s - (B(X1 - 3.3, X1, Y0, Y0 + 3.3, DZ - 4, DZ + 1) - M.C(X1 - 3.3, Y0 + 3.3, DZ - 9, DZ + 2, 3.3)))], 1, "foam lies on"),
    "foam missing at the rear outlet": ([("seal:rear_foam", less(300, 320, 100, 110, 70, 100))], 6, "no way down"),
}


def plant(name, root):
    """Spoil the files under root (its step/ and cut/)."""
    for f, change in FAULTS[name][0]:
        if f.startswith("seal:"):                   # wet.py spoils those itself
            continue
        if f.endswith(".dxf"):
            dxf(os.path.join(root, "cut", f), change)
        else:
            p = os.path.join(root, "step", f + ".step")
            bd.export_step(change(bd.import_step(p)), p)
