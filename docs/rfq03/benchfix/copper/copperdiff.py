"""Prove that nothing changed outside the intended boxes. argv: shipped.kicad_pcb candidate.kicad_pcb
(KiCad python). Compares tracks, vias, pads, footprints, drawings, zone outlines and zone fills."""

import sys
from collections import Counter

import pcbnew as p

mm = p.ToMM
LAYERS = [(p.F_Cu, "F.Cu"), (p.In1_Cu, "In1.Cu"), (p.In2_Cu, "In2.Cu"), (p.B_Cu, "B.Cu")]
BOXES = {  # name: (x0, y0, x1, y1) in board mm
    "U41 pins": (53.0, 70.0, 61.0, 82.0),
    "U42 pins": (5.0, 65.0, 14.0, 79.0),
    "old C104": (54.0, 86.0, 65.0, 101.0),
    "old C108": (9.0, 86.0, 20.0, 101.0),
    "old C75": (44.0, 111.0, 53.0, 121.0),
    "old C82": (-1.0, 111.0, 8.0, 121.0),
    "L1": (213.0, 26.0, 261.0, 62.0),
}
# The only zone outline edit: the n_filt pour's top edge beside L1 (old vertices -> new).
OUTLINE = {(226.0, 40.0): (226.0, 36.0), (246.0, 40.0): (246.0, 36.0)}
MOVED = {"C75", "C104", "C82", "C108"}
RENUMBERED = "U3 U37 U38 U39 C12 C13 C19 C20 C126 C127 C128 C129 R175 R182 R187 R10 R12 R18 R20".split()
# Lead-fit holes: (before, after). Nothing else about these pads may change.
DRILL = {"Q2": (1.5, 1.8), "Q3": (1.5, 1.8), "Q5": (1.5, 1.8), "Q6": (1.5, 1.8),
         "J1": (1.3, 1.4), "J6": (1.4, 1.5), "J12": (0.95, 1.0), "PS1": (1.5, 1.9), "U70": (1.0, 1.15)}
# Footprints that gain silkscreen items.
MARKS = {"PS2": 3, "U70": 2}
SILK = {"R92", "R94", "C82"}


def boxes_of(points):
    return [n for n, (x0, y0, x1, y1) in BOXES.items() if all(x0 <= x <= x1 and y0 <= y <= y1 for x, y in points)]


def xy(v):
    return (round(mm(v.x), 4), round(mm(v.y), 4))


def tracks(b):
    out = Counter()
    for t in b.GetTracks():
        if t.Type() == p.PCB_VIA_T:
            d = tuple(round(mm(t.GetWidth(layer)), 4) for layer, _ in LAYERS)
            out["via", t.GetNetname(), "F-B", xy(t.GetPosition()), xy(t.GetPosition()), d, round(mm(t.GetDrillValue()), 4)] += 1
        else:
            ends = sorted([xy(t.GetStart()), xy(t.GetEnd())])
            out["track", t.GetNetname(), b.GetLayerName(t.GetLayer()), ends[0], ends[1], round(mm(t.GetWidth()), 4), 0] += 1
    return out


def box(item):
    # Scalar accessors: the VECTOR2I getters of a temporary BOX2I dangle under SWIG.
    bb = item.GetBoundingBox()
    return tuple(round(mm(v), 4) for v in (bb.GetLeft(), bb.GetTop(), bb.GetRight(), bb.GetBottom()))


def text(t):
    return (xy(t.GetPosition()), t.GetTextAngle().AsDegrees(), t.GetLayer(), t.IsVisible(), t.GetShownText(True), xy(t.GetTextSize()), t.GetTextThickness())


def footprint(f):
    pads = sorted(
        (q.GetNumber(), q.GetNetname(), xy(q.GetPosition()), box(q), tuple(q.GetLayerSet().Seq()), xy(q.GetDrillSize()))
        for q in f.Pads()
    )
    fields = sorted((x.GetName(), x.GetText()) for x in f.GetFields() if x.GetName() != "Reference")
    return dict(
        pose=(xy(f.GetPosition()), f.GetOrientationDegrees(), f.IsFlipped()),
        fpid=str(f.GetFPID().GetLibItemName()),
        attributes=f.GetAttributes(),
        fields=fields,
        ref=text(f.Reference()),
        pads=pads,
        graphics=sorted(repr((g.GetClass(), g.GetLayer(), box(g))) for g in f.GraphicalItems()),
        description=f.GetLibDescription(),
        keywords=f.GetKeywords(),
        value_text=text(f.Value()),
    )


def zones(b):
    out = []
    for z in b.Zones():
        o = z.Outline()
        outline = tuple(xy(o.CVertex(i)) for i in range(o.TotalVertices()))
        out.append(((z.GetNetname(), tuple(z.GetLayerSet().Seq()), outline, z.GetIsRuleArea()), z))
    return sorted(out, key=lambda r: repr(r[0]))


def xor(a, b, cover):
    """a XOR b, ignoring what lies under the pads in cover (copper there is the pad itself)."""
    total = p.SHAPE_POLY_SET()
    for left, right in ((a, b), (b, a)):
        d = p.SHAPE_POLY_SET(left)
        d.BooleanSubtract(right)
        d.BooleanSubtract(cover)
        total.Append(d)
    return total


def pad_cover(board, layer):
    """Pads whose holes grew (shape and position verified unchanged above). The fill's thermal
    spokes end differently under the pad when the hole grows; the union with the pad does not."""
    out = p.SHAPE_POLY_SET()
    for ref in DRILL:
        for q in board.FindFootprintByReference(ref).Pads():
            if q.IsOnLayer(layer):
                q.TransformShapeToPolygon(out, layer, 0, 1000, p.ERROR_INSIDE)
    return out


old, new = p.LoadBoard(sys.argv[1]), p.LoadBoard(sys.argv[2])
errors = []

removed, added = tracks(old) - tracks(new), tracks(new) - tracks(old)
for label, items in (("removed", removed), ("added", added)):
    for item in items.elements():
        where = boxes_of([item[3], item[4]])
        print(label, item[0], item[1], item[2], item[3], item[4] if item[0] == "track" else "", where[0] if where else "OUTSIDE")
        if not where:
            errors.append(f"{label} {item} is outside every box")

fo = {f.GetReference(): footprint(f) for f in old.GetFootprints()}
fn = {f.GetReference(): footprint(f) for f in new.GetFootprints()}
assert fo.keys() == fn.keys(), set(fo) ^ set(fn)
changed = {}
for ref in fo:
    keys = {k for k in fo[ref] if fo[ref][k] != fn[ref][k]}
    if keys:
        changed[ref] = keys
allowed = {r: {"pose", "pads", "graphics", "ref", "value_text"} for r in MOVED}
allowed.update({r: {"fields", "value_text"} for r in RENUMBERED})
allowed["L1"] = {"pads", "graphics", "description", "value_text"}
allowed.update({r: {"pads", "description", "keywords"} for r in DRILL})
for r in MARKS:
    allowed[r] = allowed.get(r, set()) | {"graphics"}
for r in SILK:
    allowed[r] = allowed.get(r, set()) | {"ref"}
for ref, keys in sorted(changed.items()):
    if not keys <= allowed.get(ref, set()):
        errors.append(f"unexpected footprint change {ref} {sorted(keys)}")
for ref, (before, after) in DRILL.items():
    a, b_ = fo[ref]["pads"], fn[ref]["pads"]
    if [q[:5] for q in a] != [q[:5] for q in b_]:
        errors.append(f"{ref} pads changed beyond the hole size")
    elif {q[5] for q in a} != {(before, before)} or {q[5] for q in b_} != {(after, after)}:
        errors.append(f"{ref} holes are not {before} -> {after}")
for ref, count in MARKS.items():
    a, b_ = Counter(fo[ref]["graphics"]), Counter(fn[ref]["graphics"])
    gained = list((b_ - a).elements())
    if a - b_ or len(gained) != count or any(f", {p.F_SilkS}, " not in g for g in gained):
        errors.append(f"{ref} graphics changed beyond {count} added silk items")
for ref in MOVED:
    a, b_ = fo[ref], fn[ref]
    if not (boxes_of([a["pose"][0]]) and boxes_of([b_["pose"][0]])):
        errors.append(f"{ref} moved outside the boxes")
    if [(q[0], q[1]) for q in a["pads"]] != [(q[0], q[1]) for q in b_["pads"]]:
        errors.append(f"{ref} pad nets changed")
    print("moved", ref, a["pose"][:2], "->", b_["pose"][:2])
print("footprints changed:", len(changed), "of", len(fo))

drawings = lambda b: sorted(repr((d.GetClass(), d.GetLayer(), box(d))) for d in b.GetDrawings())
if drawings(old) != drawings(new):
    errors.append("board drawings changed")

zo, zn = zones(old), zones(new)
def expected(key):
    net, layers, outline, rule = key
    if net == "n_filt" and not rule:
        outline = tuple(OUTLINE.get(v, v) for v in outline)
    return net, layers, outline, rule


if Counter(repr(expected(k)) for k, _ in zo) != Counter(repr(k) for k, _ in zn):
    errors.append("zone nets, layers or outlines differ beyond the n_filt edit")
elif sum(expected(k) != k for k, _ in zo) != 1:
    errors.append("the n_filt outline edit was not found")
else:
    slivers = []
    for key, a in zo:
        if key[3]:
            continue
        (match,) = [c for k, c in zn if k == expected(key)]
        for layer, name in LAYERS:
            if not a.IsOnLayer(layer):
                continue
            d = xor(a.GetFilledPolysList(layer), match.GetFilledPolysList(layer), pad_cover(old, layer))
            for i in range(d.OutlineCount()):
                line = d.Outline(i)
                pts = [xy(line.CPoint(k)) for k in range(line.PointCount())]
                area = abs(sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]))) / 2
                where = boxes_of(pts)
                if area < 0.002 and not where:  # polygon rounding at outline corners
                    slivers.append(area)
                    continue
                if area < 1e-4:
                    continue
                bb = (min(x for x, _ in pts), min(y for _, y in pts), max(x for x, _ in pts), max(y for _, y in pts))
                print("fill", key[0], name, "area %.3f" % area, "bbox %.2f %.2f %.2f %.2f" % bb, where[0] if where else "OUTSIDE")
                if not where:
                    errors.append(f"zone fill {key[0]} {name} changed outside the boxes: {bb}")
    print("ignored fill slivers under 0.002 mm2:", len(slivers), "largest %.4f mm2" % max(slivers, default=0))

for e in errors:
    print("FAIL:", e)
print("copper diff:", "FAIL" if errors else "PASS", f"({sum(removed.values())} removed, {sum(added.values())} added)")
sys.exit(1 if errors else 0)
