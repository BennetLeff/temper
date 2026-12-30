"""Is any print on solder? Every visible text on the two silkscreens, the board's own and the parts' names, against every opening in the solder mask on its side: the board house cuts print off there, or a part covers it.
Print over the board's edge counts too. KiCad's Python: print_check.py BOARD [--break]. One line for each such text; fails on any. No cap, unlike KiCad's own check, which stops at 199.
--break puts the two texts back where R3 had them at first, under the copper bars W28 and W21 with W22: it must fail."""
import sys
import pcbnew as p
b = p.LoadBoard(sys.argv[1]); mm = p.ToMM
SIDES = ((p.F_SilkS, p.F_Mask, "top"), (p.B_SilkS, p.B_Mask, "bottom"))


def texts(b):
    """(what it is, the text object, its footprint or None)"""
    for d in b.GetDrawings():
        if isinstance(d, (p.PCB_TEXT, p.PCB_TEXTBOX)): yield "board", d, None
    for f in b.GetFootprints():
        for d in list(f.GetFields()) + [g for g in f.GraphicalItems() if isinstance(g, p.PCB_TEXT)]:
            if d.IsVisible(): yield f.GetReference(), d, f


def strokes(d):
    s = p.SHAPE_POLY_SET(); d.TransformTextToPolySet(s, 0, 5000, p.ERROR_INSIDE); s.Simplify(); return s


def openings(b, mask):
    out = []
    for q in b.GetPads():
        if q.IsOnLayer(mask):
            s = p.SHAPE_POLY_SET(); q.TransformShapeToPolygon(s, mask, q.GetSolderMaskExpansion(mask) if hasattr(q, "GetSolderMaskExpansion") else 0, 5000, p.ERROR_OUTSIDE); out.append((q, s, s.BBox()))
    return out


def over(s, holes):
    """mm2 of print s in the openings, and whose they are"""
    box, area, who = s.BBox(), 0.0, []
    for q, o, k in holes:
        if box.Intersects(k):
            t = p.SHAPE_POLY_SET(s); t.BooleanIntersection(o); a = t.Area() / 1e12
            if a > 1e-4: area += a; who.append(q.GetParentFootprint().GetReference())
    return area, sorted(set(who))


if __name__ == "__main__":
    n = bad = 0
    if "--break" in sys.argv:
        for of, d, f in texts(b):
            for start, x, y in (("TEMPER POWER S59", 178.6, -33.4), ("DANGER: MAINS, 400", 138.0, 46.0)):
                if d.GetText().startswith(start): d.SetPosition(p.VECTOR2I(p.FromMM(x), p.FromMM(y)))
    edge = p.SHAPE_POLY_SET(); b.GetBoardPolygonOutlines(edge, False)
    for silk, mask, side in SIDES:
        holes = openings(b, mask)
        for of, d, f in texts(b):
            if d.GetLayer() != silk: continue
            n += 1; s = strokes(d); a, who = over(s, holes); q = p.SHAPE_POLY_SET(s); q.BooleanSubtract(edge)
            if q.Area() > 1e8: bad += 1; print(f"FAIL {side}: {d.GetShownText(False)!r} ({of}) goes over the board's edge")
            if who:
                bad += 1; c = d.GetPosition(); print(f"FAIL {side}: {d.GetShownText(False)!r} ({of}) at ({mm(c.x):.1f}, {mm(c.y):.1f}): {100 * a * 1e12 / max(1, s.Area()):.0f} % of it on the openings of {', '.join(who)}")
    print(f"{n} texts, {bad} faults" if bad else f"PASS print: none of the {n} texts on both sides touches an opening in the solder mask or the board's edge")
    sys.exit(bad > 0)
