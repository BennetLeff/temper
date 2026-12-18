"""Run inside the rebuilt private CAD model. Every shape is a trial allocation."""

import itertools
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path("src").resolve()))
import r32_world as prev  # noqa: E402
import r41_world as wall  # noqa: E402
import r43_world as barrier  # noqa: E402
import scene as s  # noqa: E402
from build123d import Align, Cylinder, Pos, Rot  # noqa: E402
from electronics_r19 import abox, zcyl  # noqa: E402

M12 = "electronics_Binder_M12_probe_envelope"
CLIPS = "electronics_probe_P_clips"
TRUNK = "harness_pan_RTD_to_controller"
SINK = "harness_NTC_sink_to_thermal_sense"
PLATE = "electronics_J13_barrier"
PS3 = "electronics_PS3_IRM_60_15ST"
assert s.catalog[M12]["part_number"] == "Binder 76 4332 0011 00004-0500"
assert prev.PROBE_CLIPS == (-75, -135)
assert prev.ROUTES[TRUNK][1] == 2.3
assert barrier.TIE_SLOT == (1.6, 3.2) and barrier.RING == 1.1
assert barrier.PANEL_Y == (92.2, 93.775)
assert s.hot.isdisjoint({PS3, TRUNK, PLATE, CLIPS})
assert len(s.old) == 2 and len(s.env) == 556
# Do not infer body locations from CPL rotations. Use C53 world allowances.
# The 24.6 plane is the handoff datum, not the STEP slab top at 24.51.
plugs = {
    "J9": (43.5, 12.4, 5.75, 9.8),
    "J12": (126, 9.9, 5.75, 9.8),
    "J14": (66, 5.9, 4.5, 8),
    "J15": (104.5, 14.9, 5.75, 9.8),
}
exits = {k: (x, 86, round(24.6 + h, 2)) for k, (x, _, _, h) in plugs.items()}
panc, bend = s.path(prev.ROUTES[TRUNK][0], 2.3)
assert math.dist(panc[-6], (153.602079, 87.441871, 44.432088)) < 1e-5
# Proposed paths use the same R19 static fillets and chord sampling as R43.
direct = (exits["J9"], (43.5, 86, 57), (43.5, 94.5, 88), *wall.M12_ROUTE[3:])
routes = {
    "J9": (
        4.0,
        (
            exits["J9"],
            (43.5, 86, 57),
            (43.5, 94.5, 81),
            (19, 96, 81),
            (-44, 96, 81),
            (-62, 94.5, 88),
            wall.M12_ROUTE[3],
            (-171, 90, 76),
            (-168.5, 84, 64),
            wall.M12_ROUTE[-1],
        ),
    ),
    "J12": (3.0, (exits["J12"], (126, 86, 53), panc[-6])),
    "J14": (
        3.0,
        (exits["J14"], (66, 86, 54), (66, 76, 76), (-95, 76, 76), (-95, 200, 76), (-95, 200, 55)),
    ),
    "J15": (3.0, (exits["J15"], (104.5, 86, 67))),
}
assert routes["J9"][1][-1] == (-169.8, 72, 55)
assert routes["J14"][1][-1] == (-95, 200, 55)
records = []


def add(case, key, value, part):
    assert math.isfinite(value) and part
    records.append(f"{case}\t{key}\t{value:.5f}\t{part}")


def nearest(hits, domain):
    return min((d, n) for d, n in hits if n in domain)


def named(hits, name):
    return nearest(hits, {name})[0]


def record(case, label, hits, domain):
    d, n = nearest(hits, domain)
    add(case, label, d, n)


def curve_metrics(ref, od, pts, skip):
    curve, r = s.path(pts, od)
    assert all(math.dist(a, b) > 1e-8 for a, b in itertools.pairwise(curve))
    add(ref, "diameter", od, "trial")
    add(ref, "developed", sum(math.dist(a, b) for a, b in itertools.pairwise(curve)), "sampled")
    if len(pts) > 2:
        assert r >= 3 * od
        add(ref, "bend", r, "centerline")
    hits = s.closest(curve, od / 2, 15)
    record(ref, "classified", hits, s.hot)
    record(ref, "obstacle", hits, set(s.env) - skip - {"R8." + ref})
    for n in sorted(skip):
        add(ref, "interface." + n, named(hits, n), n)
    x, dx, dy, height = plugs[ref]
    plug = s.box(x, 86, 24.6, dx, dy, height)
    assert s.distance(plug, s.r8[ref]) < 1e-5
    around = s.check(plug, 0, 12)
    record(ref, "housing_to_classified", around, s.hot)
    record(ref, "housing_to_other", around, set(s.env) - {"R8." + ref, "R8.BOARD"})
    print(ref, hits[:4], flush=True)
    return curve, hits


# Reject the direct extension and preserve its nearest interference as a control.
base = s.closest(s.path(direct, 4)[0], 2, 15)
add("Direct", "sensor_lead", named(base, SINK), SINK)
assert named(base, SINK) < 0
curves = {}
for ref, (od, pts) in routes.items():
    skip = {"J9": {CLIPS, M12}, "J12": {TRUNK}}.get(ref, set())
    curves[ref], hits = curve_metrics(ref, od, pts, skip)
    if ref == "J9":
        add(ref, "case", named(hits, PS3), PS3)
        add(ref, "sensor_lead", named(hits, SINK), SINK)
        # Only the last part of the approach may enter the receptacle envelope.
        before = curves[ref][:-1]
        assert s.g["to_part"](s.wire(before), M12, 15) > od / 2 + 1
        add(ref, "before_entry", s.g["to_part"](s.wire(before), M12, 15) - od / 2, M12)
    if ref == "J12":
        assert s.g["to_part"](s.point(pts[-1]), TRUNK) < 1e-5
    if ref == "J14":
        for z in (54, 55, 60):
            moved = (*pts[:-1], (-95, 200, z))
            changed = s.closest(s.path(moved, od)[0], od / 2, 15)
            record(ref, f"bead_z{z}", changed, s.hot)
            record(ref, f"other_z{z}", changed, set(s.env) - {"R8.J14"})
for a, b in itertools.combinations(routes, 2):
    add(
        a,
        "to_" + b,
        s.distance(s.wire(curves[a]), s.wire(curves[b])) - (routes[a][0] + routes[b][0]) / 2,
        b,
    )

# Use the original mounting axes. Increase the upper bound by 1 mm to
# retain at least 1.2 mm above the proposed bore. Include the mounting stem.
for x in prev.PROBE_CLIPS:
    block = abox(x - 4, x + 4, 90.5, 98.5, 84.5, 91.5)
    stem = zcyl(x, 94.5, 90.5, 98.82 - 90.5, 3.0)
    hole = (
        Pos(x - 5, 94.5, 88)
        * Rot(0, 90, 0)
        * Cylinder(2.3, 10, align=(Align.CENTER, Align.CENTER, Align.MIN))
    )
    clip = (block + stem) - hole
    assert len(clip.solids()) == 1
    obj = clip.solids()[0].wrapped
    clearance = s.distance(s.wire(curves["J9"]), obj) - 2
    assert abs(clearance - 0.3) < 1e-5
    name = f"Clip{int(x)}"
    add(name, "radial", clearance, "J9")
    # Unchanged stem has intended contact. Check the entire new block volume.
    record(name, "block", s.check(block.wrapped, 0, 6), set(s.env) - {CLIPS})
    for ref in ["J12", "J14", "J15"]:
        assert s.distance(s.wire(curves[ref]), obj) > routes[ref][0] / 2 + 1

# Quantify the reservation that cannot accommodate the sensor specification.
# Keep the old path exactly fixed. Measure the larger jacket against the slots.
add("Trunk", "bend", bend, "R43")
assert all(s.g["to_part"](s.point(p), TRUNK) < 0.01 for p in panc)
for tag, diam in (("nominal", 0.222 * 25.4), ("max", 0.235 * 25.4)):
    # Even changing the fillet request at every vertex leaves the short turns.
    _, limited = s.bends._fillet(prev.ROUTES[TRUNK][0], 10 * diam)
    add("Trunk", tag + "_limited", limited, "same waypoints")
    hits = s.closest(panc, diam / 2, 12)
    add("Trunk", tag + "_od", diam, "55493")
    add("Trunk", tag + "_radius", 10 * diam, "55493")
    for n in [
        "electronics_SELV_crossing_posts",
        *(f"electronics_harness_lane_bracket_{i}" for i in (165, 235, 250)),
    ]:
        add("Trunk", tag + "_" + n.split("_")[-1], named(hits, n), n)
    record("Trunk", tag + "_classified", hits, s.hot)
    add("Trunk", tag + "_coax", named(hits, "harness_WiFi_coax"), "harness_WiFi_coax")

# Straight-line sphere with no barrier credit. Slot placement is a study,
# independent of the earlier J13 path-around-the-panel evidence.
panel = barrier.barrier_shape()
original_volume = panel.volume
for ref in ("J14", "J15"):
    x, y, z = exits[ref]
    radius = routes[ref][0] / 2
    reach = 1.8
    tie = (x, y, z + reach)
    assert s.distance(s.point(tie), s.wire(curves[ref])) < 1e-5
    d, n = nearest(s.closest((tie,), 0, 15), s.hot)
    add(ref, "tie_point", d, n)
    add(ref, "free_end", d - reach - radius, n)
    add(ref, "extra_2mm", d - reach - radius - 2, n)
    w, h = barrier.TIE_SLOT
    offset = radius + barrier.RING + w / 2
    for sign in (-1, 1):
        cx = x + sign * offset
        assert barrier.PANEL_X[0] < cx - w / 2 < cx + w / 2 < barrier.PANEL_X[1]
        panel = panel - abox(cx - w / 2, cx + w / 2, 91, 95, tie[2] - h / 2, tie[2] + h / 2)
    add(
        ref,
        "edge_web",
        min(x - barrier.PANEL_X[0], barrier.PANEL_X[1] - x) - offset - w / 2,
        "panel",
    )
    # Strap only. Head, crimp pull-out length and routing slack remain open.
    belt = s.box(x, (83.6 + 94.675) / 2, z + reach - 1.25, 2 * offset + w, 94.675 - 83.6, 2.5)
    record(ref, "strap_bound", s.check(belt, 0, 8), set(s.env) - {PLATE})
assert len(panel.solids()) == 1
assert abs(original_volume - panel.volume - 4 * w * h * barrier.SHEET) < 1e-4
for x0, x1, z0, z1 in barrier.slot_boxes():
    assert (
        s.distance(
            s.point(((x0 + x1) / 2, barrier._ymid(), (z0 + z1) / 2)), panel.solids()[0].wrapped
        )
        > 0.79
    )
Path("measurements.tsv").write_text("Case\tMetric\tmm\tObject\n" + "\n".join(records) + "\n")
Path("paths.json").write_text(
    json.dumps(
        {
            n: {
                "od": routes[n][0],
                "waypoints": routes[n][1],
                "sampled": [[round(x, 6) for x in p] for p in curves[n]],
            }
            for n in routes
        },
        indent=1,
        sort_keys=True,
    )
    + "\n"
)
print("Recorded", len(records), "geometry measurements.", flush=True)
