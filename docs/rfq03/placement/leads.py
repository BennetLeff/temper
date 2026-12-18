"""Repeat U80, U82 and U83 with the new end positions and moved R8 solids."""

import math
import runpy
import sys
from itertools import combinations, pairwise
from pathlib import Path

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here))
import mount as m  # noqa: E402

s = m.s
trunk = here.parent / "trunk"
study = runpy.run_path(str(trunk / "measure.py"))
for evidence in ("trial.tsv", "curves.json"):
    assert Path(evidence).read_bytes() == (trunk / evidence).read_bytes()
s.r8.update(m.new)
s.env.update({"R8." + name: b for name, b in m.boxes.items()})
# Probe distances against the relocated supports and new floor, not the old cuts.
extras = {m.floor: m.replacement}
for key in m.supports:
    extras[key] = m.translate(s.g["parts"](key)[0][0], 0, -m.dy, 0)
for key in extras:
    del s.env[key]
assert s.hot.isdisjoint(extras)
objects = study["objects"]
results = []


def row(ref, case, value, other):
    assert math.isfinite(value)
    results.append(f"{ref}\t{case}\t{value:.6f}\t{other}")


def check(ref, wire, radius, skip, label):
    hits = s.check(wire, radius, 32)
    for key, obj in extras.items():
        if s.gap(s.bounds(obj), s.bounds(wire)) <= radius + 32:
            hits.append((s.distance(obj, wire) - radius, key))
    for case, domain in (
        ("power", s.hot),
        ("other", (s.env.keys() | extras.keys()) - study["discard"] - skip),
    ):
        gap, key = min((d, n) for d, n in hits if n in domain)
        row(ref, label + "_" + case, gap, key)
        if label == "wire" and case == "other":
            other, part = min((d, n) for d, n in hits if n in domain and n != "R8." + ref)
            row(ref, "wire_nonmate", other, part)


plugs = {
    "J3": (152, 12.4, 5.75, 9.8),
    "J12": (126, 9.9, 5.75, 9.8),
    "J9": (43.5, 12.4, 5.75, 9.8),
    "J14": (66, 5.9, 4.5, 8),
    "J15": (104.5, 14.9, 5.75, 9.8),
}
changed = set()
for ref, (x, w, d, h) in plugs.items():
    plug = s.box(x, 86 - m.dy, 24.6, w, d, h)
    assert s.distance(plug, s.r8[ref]) < 1e-5
    check(ref, plug, 0, {"R8." + ref, "R8.BOARD"}, "plug")
    if ref == "J3":
        # Same deep rectangular reservation. Change only the datum to the
        # actual header bbox center. Neither envelope establishes latch fit.
        bb = m.boxes[ref]
        center = (bb[1] + bb[4]) / 2
        row(ref, "datum_delta", center - (86 - m.dy), "Y")
        check(ref, s.box(x, center, 24.6, w, d, h), 0, {"R8." + ref, "R8.BOARD"}, "centered")
    skip = set()
    if ref in ("J3", "J12"):
        data = study["layout"][ref]
        pts = [p.copy() for p in data["points"]]
        for p in pts:
            if p[1] == 86:
                p[1] -= m.dy
        wire, length, _ = study["route"](pts, data["radius"])
        radius = data["diameter"] / 2
        row(ref, "length", length, "analytic")
        row(ref, "bend", data["radius"], "centerline")
        end = pts[-1]
    else:
        data = study["previous"][ref]
        pts = [p.copy() for p in data["waypoints"]]
        for p in pts[:2]:
            assert p[1] == 86
            p[1] -= m.dy
        curve, r = s.path(pts, data["od"])
        wire = s.wire(curve)
        radius = data["od"] / 2
        row(ref, "length", sum(math.dist(a, b) for a, b in pairwise(curve)), "sampled")
        if len(pts) > 2:
            assert r >= 3 * data["od"]
            row(ref, "bend", r, "centerline")
        if ref == "J9":
            skip = {"electronics_Binder_M12_probe_envelope", "electronics_probe_P_clips"}
            assert (
                s.g["to_part"](s.wire(curve[:-1]), "electronics_Binder_M12_probe_envelope")
                > 1 + radius
            )
            for key in sorted(skip):
                row(ref, "interface", s.g["to_part"](wire, key) - radius, key)
        end = pts[0]
    assert math.dist(end, (x, 86 - m.dy, 24.6 + h)) < 1e-6
    assert s.distance(wire, plug) < 1e-5
    check(ref, wire, radius, skip, "wire")
    name = "Plug" + ref[1:]
    objects[ref] = (wire, radius)
    objects[name] = (plug, 0)
    changed.update([ref, name])
pairs = []
joints = {frozenset([ref, "Plug" + ref[1:]]) for ref in plugs} | {
    frozenset(["Split", ref]) for ref in ("J3", "J12")
}
for a, b in combinations(objects, 2):
    if a not in changed and b not in changed:
        continue
    gap = study["separation"](a, b)
    if frozenset([a, b]) in joints:
        assert gap <= 1e-5
    else:
        pairs.append((gap, a, b))
for ref in sorted(changed):
    gap, near = min((v, b if a == ref else a) for v, a, b in pairs if ref in (a, b))
    row(ref, "trial_neighbor", gap, near)
row("Pairs", "count", len(pairs), "excluding_joints")
Path("leads.tsv").write_text("\n".join(results) + "\n")
print("Checked shifted leads", len(pairs), "pairs plus", len(joints), "joints", flush=True)
