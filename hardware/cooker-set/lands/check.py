#!/usr/bin/env python3
"""Does every part fit its land? Run with KiCad's Python.

  check.py BOARD.kicad_pcb [--bom bom.csv] [--self-test] [--record]

lands.tsv holds one line per dimension, by manufacturer part number. Every
dimension is measured again on the board given; the s57_* columns are a record only.
Lines with limits (lo/hi/expect): outside = MISFIT.
Lines with a lead (nominal/largest diagonal): MISFIT if the nominal lead at the
nominal pitch does not enter the hole; MARGINAL if the largest lead, the pitch
tolerance and a hole 0.08 mm small (JLC) do not. A pitch of "formed" is a wire
lead bent to suit, so only its size counts.
A line whose drawing was not opened is UNVERIFIED at best, never MATCH.

Exit 0 all match; 2 only UNVERIFIED left; 1 any misfit, marginal or coverage gap.
"""
import argparse
import csv
import math
import os
import sys
import tempfile

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
BOM = os.path.join(HERE, "../power-s59/fab/bom-jlcpcb-order.csv")
HOLE_UNDER = 0.08
NOT_PARTS = ("NetTie_", "TestPoint_", "Fiducial_", "MountingHole_")
RANK = ["MATCH", "UNVERIFIED", "MARGINAL", "MISFIT"]


def load(path):
    """{ref: pads and drawn outline in the footprint's own frame, plus its placement}"""
    parts = {}
    for f in pcbnew.LoadBoard(path).GetFootprints():
        o, t = f.GetPosition(), math.radians(f.GetOrientationDegrees())

        def local(v):
            dx, dy = (v.x - o.x) / 1e6, (v.y - o.y) / 1e6
            return dx * math.cos(t) - dy * math.sin(t), dx * math.sin(t) + dy * math.cos(t)
        pads, xs, ys = [], [], []
        for p in f.Pads():
            x, y = local(p.GetPosition())
            s, d = p.GetSize(), p.GetDrillSize()
            if round(p.GetOrientationDegrees() - f.GetOrientationDegrees()) % 180 == 90:
                s, d = pcbnew.VECTOR2I(s.y, s.x), pcbnew.VECTOR2I(d.y, d.x)
            pads.append(dict(n=p.GetNumber(), net=p.GetNetname(), x=x, y=y, ex=s.x / 1e6,
                             ey=s.y / 1e6, dx=d.x / 1e6, dy=d.y / 1e6,
                             kind=p.GetAttribute()))
            xs += [x - s.x / 2e6, x + s.x / 2e6]
            ys += [y - s.y / 2e6, y + s.y / 2e6]
        outer = 0
        for g in f.GraphicalItems():
            if g.GetClass() != "PCB_SHAPE":
                continue
            b, w = g.GetBoundingBox(), g.GetWidth() / 2e6
            a, c = local(b.GetOrigin()), local(b.GetEnd())
            if g.GetLayer() == pcbnew.F_Fab:
                xs += [min(a[0], c[0]) + w, max(a[0], c[0]) - w]
                ys += [min(a[1], c[1]) + w, max(a[1], c[1]) - w]
        for p in f.Pads():  # copper drawn as one odd-shaped pad: its true width
            b = p.GetBoundingBox()
            outer = max(outer, b.GetWidth() / 1e6)
        parts[f.GetReference()] = dict(
            fp=str(f.GetFPID().GetLibItemName()), pads=pads, outer=outer,
            at=(o.x / 1e6, o.y / 1e6, t), side=f.GetLayer(), empty=f.IsDNP(),
            box=(min(xs), max(xs), min(ys), max(ys)) if xs else None)
    return parts


def pad(part, n):
    return next(p for p in part["pads"] if p["n"] == n)


def measure(part, expr):
    name, _, args = expr.rstrip(")").partition("(")
    a = args.split(",") if args else []
    pads = part["pads"]
    pth = [p for p in pads if p["kind"] == pcbnew.PAD_ATTRIB_PTH]
    npth = [p for p in pads if p["kind"] == pcbnew.PAD_ATTRIB_NPTH]
    if name in ("dx", "dy"):
        return abs(pad(part, a[0])[name[1]] - pad(part, a[1])[name[1]])
    if name[:-1] in ("out", "in"):  # outer / inner span of two pads along x or y
        k, p, q = name[-1], pad(part, a[0]), pad(part, a[1])
        half = (p["e" + k] + q["e" + k]) / 2
        return abs(p[k] - q[k]) + (half if name[0] == "o" else -half)
    if name in ("ex", "ey"):
        return pad(part, a[0])[name]
    if name == "rel":  # offset from pad 1
        return pad(part, a[1])[a[0]] - pad(part, "1")[a[0]]
    if name == "mindrill":
        return min(min(p["dx"], p["dy"]) for p in pth)
    if name == "maxdrill":
        return max(min(p["dx"], p["dy"]) for p in pth)
    if name == "slot":
        return min(p["d" + a[0]] for p in pth)
    if name == "xs":
        return ",".join("%.3f" % p["x"] for p in sorted(pth, key=lambda p: p["x"]))
    if name == "npth":
        return ",".join("%.3f" % v for v in sorted(p[a[0]] - pad(part, "1")[a[0]] for p in npth))
    if name == "npthdrill":
        return min(p["dx"] for p in npth)
    if name == "outdia":
        return part["outer"]
    if name == "npads":
        return float(len({p["n"] for p in pads if p["n"]}))
    if name == "lattice":  # worst distance of a plated hole from a grid through pad 1
        return max(abs((p[k] - pad(part, "1")[k] + s / 2) % s - s / 2)
                   for p in pth for k, s in zip("xy", map(float, a)))
    if name == "grid":  # worst error of a lead pad: in its row, and on the pitch
        s, one = float(a[0]), pad(part, "1")

        def off(p, across, along):
            return max(abs(abs(p[across]) - abs(one["x"])),
                       abs((p[along] - pad(part, "1")["y"] * (along == "y") + s / 2) % s - s / 2))
        return max(min(off(p, "x", "y"), off(p, "y", "x")) for p in pads
                   if p["n"] and max(abs(p["x"]), abs(p["y"])) > 0.01)
    if name == "pins":
        nets = {}
        for p in pads:
            if p["n"]:
                nets.setdefault(p["n"], set()).add(p["net"])
        return ";".join("%s=%s" % (n, "|".join(sorted(nets[n])))
                        for n in sorted(nets, key=lambda n: (len(n), n)))
    raise ValueError("unknown measure " + expr)


def corners(part, box):
    x0, y0, t = part["at"]
    c, s = math.cos(t), math.sin(t)
    pts = [(x0 + x * c + y * s, y0 - x * s + y * c) for x in box[:2] for y in box[2:]]
    return (min(p[0] for p in pts), max(p[0] for p in pts),
            min(p[1] for p in pts), max(p[1] for p in pts))


def bodies(board, rows):
    """Largest body on the board, from the drawing if there is one, else as drawn."""
    out = {}
    for ref, part in board.items():
        box = part["box"]
        for r in rows.get(ref, []):
            if r["measure"].startswith("body("):
                v = [float(x) for x in r["measure"][5:-1].split(",")]
                one = pad(part, "1")
                box = (one["x"] + v[0], one["x"] + v[1], one["y"] + v[2], one["y"] + v[3])
        if box and not part["fp"].startswith(("TestPoint_", "Fiducial_")):
            out[ref] = corners(part, box) + (part["side"],)
    return out


def nearest(boxes, ref):
    a, best = boxes[ref], (99.0, "nothing near")
    for other, b in boxes.items():
        if other != ref and a[4] == b[4]:
            gx, gy = max(b[0] - a[1], a[0] - b[1]), max(b[2] - a[3], a[2] - b[3])
            gap = max(gx, gy) if min(gx, gy) < 0 else math.hypot(gx, gy)
            best = min(best, (gap, other))
    return best


def judge(part, r, boxes, ref):
    """(verdict, measured text)"""
    if r["measure"].startswith("body("):
        value, other = nearest(boxes, ref)
        text = "%.2f to %s" % (value, other)
    else:
        value = measure(part, r["measure"])
        text = value if isinstance(value, str) else ("%.3f" % value).rstrip("0").rstrip(".")
    if r["lead"]:
        nominal, largest = map(float, r["lead"].split("/"))
        err, tol = {"x": 0, "y": 0}, {"x": 0, "y": 0}
        for item in filter(None, r["pitch"].replace("formed", "").split(";")):
            expr, want, t = item.split(":")
            k = "y" if expr.startswith(("dy", "rel(y")) else "x"
            e = abs(abs(measure(part, expr)) - float(want))
            err[k], tol[k] = max(err[k], e), max(tol[k], e + float(t))
        need = largest + math.hypot(tol["x"], tol["y"]) + HOLE_UNDER
        if nominal + math.hypot(err["x"], err["y"]) > value + 1e-6:
            return "MISFIT", text + " (nominal pin does not go in)"
        if need > value + 1e-6:
            return "MARGINAL", text + " (needs %.2f)" % need
        good = True
    elif r["expect"]:
        good = text in r["expect"].split(" or ")          # one board or its successor
    else:
        good = (float(r["lo"] or -1e9) - 1e-3 <= value <= float(r["hi"] or 1e9) + 1e-3)
    if not good:
        return "MISFIT", text
    return ("MATCH" if r["opened"] == "yes" else "UNVERIFIED"), text


def fitted(board, bom):
    """{board ref: MPN}, and the BOM references the board does not have."""
    mpn, lost = {}, []
    with open(bom, newline="", encoding="utf-8-sig") as fh:
        for line in csv.DictReader(fh):
            for ref in line["Designator"].replace(" ", "").split(","):
                on = ref if ref in board else ref[:-1]  # F1A and F1B are the clips of F1
                if on in board:
                    mpn[on] = line["Manufacturer Part Number"].strip()
                else:
                    lost.append(ref)
    return mpn, lost


def check(board, lands, bom):
    """(results [(verdict, ref, row, text)], coverage gaps, number of parts)"""
    mpn, lost = fitted(board, bom)
    parts = {r for r, f in board.items() if not f["fp"].startswith(NOT_PARTS) and not f["empty"]}
    gaps = ["%s: in the BOM, not on the board" % r for r in lost]
    has_pins = {r["mpn"] for r in lands if r["measure"] == "pins()"}
    rows = {ref: [r for r in lands if r["mpn"] == mpn.get(ref) and r["ref"] in ("", ref)]
            for ref in parts}
    boxes, results = bodies(board, rows), []
    for ref in sorted(parts):
        part, mine = board[ref], rows[ref]
        kinds = {r["measure"].split("(")[0] for r in mine}
        if ref not in mpn:
            gaps.append("%s: not in the BOM" % ref)
        elif not kinds - {"pins", "body"}:
            gaps.append("%s: no dimensions for %s" % (ref, mpn[ref]))
        elif mpn[ref] in has_pins and "pins" not in kinds:
            gaps.append("%s: pins of %s not reviewed at this place" % (ref, mpn[ref]))
        if any(p["kind"] == pcbnew.PAD_ATTRIB_PTH for p in part["pads"]) and ref in mpn:
            if not any(r["lead"] or r["item"].startswith("maker's hole") for r in mine) or "body" not in kinds:
                gaps.append("%s: through-hole part needs a lead line and a body line" % ref)
        for r in mine:
            if r["opened"] == "yes" and not (r["page"] and r["url"] and len(r["sha256"]) == 64):
                gaps.append("%s: %s has no page, source or hash" % (ref, r["item"]))
            try:
                verdict, text = judge(part, r, boxes, ref)
            except (StopIteration, ValueError) as e:
                verdict, text = "MISFIT", "cannot measure: %r" % e
            results.append((verdict, ref, r, text))
    return results, gaps, len(parts)


def report(results, gaps, nparts, lands):
    groups = {}
    for verdict, ref, r, text in results:
        if verdict != "MATCH":
            groups.setdefault((-RANK.index(verdict), r["mpn"], r["item"], text), []).append((ref, r))
    for (rank, mpn, item, text), hits in sorted(groups.items()):
        print("%-10s %s %s, %s: %s; drawing %s" % (
            RANK[-rank], ",".join(h[0] for h in hits), mpn, item, text, hits[0][1]["drawing"]))
    for g in gaps:
        print("COVERAGE   " + g)
    worst = {}
    for verdict, ref, _, _ in results:
        worst[ref] = max(worst.get(ref, 0), RANK.index(verdict))
    used = {id(r) for _, _, r, _ in results}
    print("parts %d, with lines %d; lines used %d of %d; measurements %d" % (
        nparts, len(worst), len(used), len(lands), len(results)))
    print("parts by worst line: " + ", ".join(
        "%s %d" % (v, sum(w == i for w in worst.values())) for i, v in enumerate(RANK))
        + "; coverage gaps %d" % len(gaps))
    bad = max(worst.values(), default=0)
    return 1 if gaps or bad > 1 or not worst else 2 if bad else 0


# --- self-test: change a copy with pcbnew, save, reload, check again

def edit(b, ref, number, dx=0, dy=0, hole=None):
    """Move pads in the footprint's own frame, and change their holes."""
    f = b.FindFootprintByReference(ref)
    t = math.radians(f.GetOrientationDegrees())
    for p in f.Pads():
        if number not in ("*", p.GetNumber()):
            continue
        q = p.GetPosition()
        p.SetPosition(pcbnew.VECTOR2I(
            q.x + round((dx * math.cos(t) + dy * math.sin(t)) * 1e6),
            q.y + round((-dx * math.sin(t) + dy * math.cos(t)) * 1e6)))
        if hole:
            p.SetDrillSize(pcbnew.VECTOR2I(round(hole * 1e6), round(hole * 1e6)))


def turn(b, ref):
    one, two = (b.FindFootprintByReference(ref).FindPadByNumber(n) for n in "12")
    a, c = one.GetNet(), two.GetNet()
    one.SetNet(c)
    two.SetNet(a)


def move(b, ref, to):
    b.FindFootprintByReference(ref).SetPosition(b.FindFootprintByReference(to).GetPosition())


def self_test(path, lands, bom):
    def bad(board, rows=lands):
        res, gaps, _ = check(board, rows, bom)
        return ({(ref, r["item"], v) for v, ref, r, _ in res if v != "MATCH"}
                | {(g.split(":")[0], g, "COVERAGE") for g in gaps})
    parts = load(path)
    base = bad(parts)
    tests = [  # each on its own part, so all go into one changed copy
        ("Q2 pad 3 moved 1 mm", "Q2", lambda b: edit(b, "Q2", "3", dx=1)),
        ("Q3 holes shrunk to 1.5", "Q3", lambda b: edit(b, "Q3", "*", hole=1.5)),
        ("C38 hole shrunk to 0.85", "C38", lambda b: edit(b, "C38", "1", hole=.85)),
        ("J4 pin 11 moved 0.3 mm", "J4", lambda b: edit(b, "J4", "11", dx=.3)),
        ("U41 pin 20 moved 0.2 mm", "U41", lambda b: edit(b, "U41", "20", dy=.2)),
        ("T1 pad 4 moved 0.5 mm", "T1", lambda b: edit(b, "T1", "4", dx=.5)),
        ("R1 pad 2 moved 1 mm", "R1", lambda b: edit(b, "R1", "2", dx=1)),
        ("C126 turned round", "C126", lambda b: turn(b, "C126")),
        ("C5 placed on C6", "C6", lambda b: move(b, "C5", "C6")),
    ]
    ok = True
    with tempfile.TemporaryDirectory() as tmp:
        copy = os.path.join(tmp, "changed.kicad_pcb")
        b = pcbnew.LoadBoard(path)
        for _, _, change in tests:
            change(b)
        pcbnew.SaveBoard(copy, b)
        new = bad(load(copy)) - base
    for name, ref, _ in tests:
        hits = sorted(x[1:] for x in new if x[0] == ref)
        ok &= bool(hits)
        print("%-6s %s: %s" % ("caught" if hits else "MISSED", name, hits[:2]))
    ok &= not {x[0] for x in new} - {t[1] for t in tests} - {"C5"}  # nothing else flagged
    below = pad(parts["L1"], "4")["y"] >= pad(parts["L1"], "1")["y"]
    # L1 as the drawing has it must pass; as first drawn (25.0 mm, 2.5 holes) it must not.
    for gap, hole, want in ((25.0, 2.5, False), (19.5, 3.0, True)):
        for p in parts["L1"]["pads"]:
            p["dx"] = p["dy"] = hole
            if p["n"] in "34":
                p["y"] = pad(parts["L1"], "1")["y"] + gap * (1 if below else -1)
        res, _, _ = check(parts, lands, bom)
        fits = all(v == "MATCH" for v, ref, r, _ in res if ref == "L1" and "body" not in r["item"])
        ok &= fits == want
        print("%-6s L1 at %.1f mm with %.1f holes %s" % (
            "right" if fits == want else "WRONG", gap, hole, "fits" if fits else "does not fit"))
    gone = [r for r in lands if r["mpn"] != "GBJ2510-F"]
    unread = [dict(r, opened="no") if r["mpn"] == "GBJ2510-F" else r for r in lands]
    for name, rows in (("lines of BR1 removed", gone), ("drawing of BR1 not opened", unread)):
        new = [x for x in bad(load(path), rows) - base if x[0] == "BR1"]
        ok &= bool(new)
        print("%-6s %s" % ("caught" if new else "MISSED", name))
    print("self-test " + ("PASS" if ok else "FAIL"))
    return ok


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("board")
    ap.add_argument("--bom", default=BOM)
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--record", action="store_true", help="write the s57_* columns of lands.tsv")
    args = ap.parse_args()
    tsv = os.path.join(HERE, "lands.tsv")
    with open(tsv, newline="") as fh:
        reader = csv.DictReader(fh, delimiter="\t", quoting=csv.QUOTE_NONE)
        lands, columns = list(reader), reader.fieldnames
    if args.self_test:
        return 0 if self_test(args.board, lands, args.bom) else 1
    results, gaps, nparts = check(load(args.board), lands, args.bom)
    if args.record:
        for r in lands:
            mine = [(v, ref, t) for v, ref, x, t in results if x is r]
            texts = sorted({t for _, _, t in mine})
            r["s57_value"] = texts[0] if len(texts) == 1 else "; ".join(
                "%s %s" % (ref, t) for _, ref, t in mine) or "not on s57"
            r["s57_verdict"] = max((v for v, _, _ in mine), key=RANK.index, default="")
        with open(tsv, "w", newline="") as fh:
            w = csv.DictWriter(fh, columns, delimiter="\t", quoting=csv.QUOTE_NONE,
                               quotechar=None, lineterminator="\n")
            w.writeheader()
            w.writerows(lands)
    return report(results, gaps, nparts, lands)


if __name__ == "__main__":
    sys.exit(main())
