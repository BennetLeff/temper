#!/usr/bin/env python3
"""Re-measure Bench 1 PCB pads against lands.tsv. Run with KiCad's Python (needs pcbnew).

  check.py --pcb BOARD --lands lands.tsv --expect expected-old.tsv [--inventory CSV]
      [--changed-ok] [--self-test WORKDIR --expect-final expected-final.tsv]

Every verdict is computed from the board being checked; none is read as a label.

Rows with limits (lo/hi or expect): outside them = MISFIT (pinout: WRONG PINOUT).
Rows with a lead size (insertion): lead = nominal/maximum size across the
diagonal; pitch = "measure:drawing value:tolerance;..." for rigid pins.
  MISFIT    nominal lead plus nominal pitch error exceeds the nominal hole
  MARGINAL  nominal fits, but the largest lead plus pitch error and tolerance
            exceeds the hole at its low limit (HOLE_UNDER)
  MATCH     both fit
A pitch text starting "formed" is for wire and lead-frame leads that are bent
to suit the holes: pitch is not counted, only lead size against hole.

Open items = MISFIT, WRONG PINOUT, MARGINAL and UNVERIFIED rows.
Exit 0 only if the open items are exactly those in --expect, every part
footprint is covered with the inventory MPN and, unless --changed-ok, board
values and verdicts equal those recorded in lands.tsv.
"""
import argparse
import csv
import math
import os
import sys

import pcbnew

NM = 1e6
BOARD_FEATURES = ("TestPoint_", "Fiducial_", "MountingHole_")
# JLC plated-hole tolerance is +0.13 / -0.08 mm (assumption: docs/rfq03/benchcam/Fabrication.md).
HOLE_UNDER = 0.08
RANK = {"MATCH": 0, "UNVERIFIED": 1, "MARGINAL": 2, "MISFIT": 3, "WRONG PINOUT": 4}


def load(path):
    board = pcbnew.LoadBoard(path)
    out = {}
    for f in board.GetFootprints():
        origin, angle = f.GetPosition(), f.GetOrientationDegrees()
        t = math.radians(angle)
        pads = []
        for p in f.Pads():
            q = p.GetPosition()
            dx, dy = (q.x - origin.x) / NM, (q.y - origin.y) / NM
            size, drill = p.GetSize(), p.GetDrillSize()
            turned = round(p.GetOrientationDegrees() - angle) % 180 == 90
            kind = {pcbnew.PAD_ATTRIB_PTH: "PTH", pcbnew.PAD_ATTRIB_SMD: "SMD",
                    pcbnew.PAD_ATTRIB_NPTH: "NPTH"}.get(p.GetAttribute(), "?")
            pads.append(dict(
                n=p.GetNumber(), kind=kind, net=p.GetNetname(),
                x=dx * math.cos(t) - dy * math.sin(t),
                y=dx * math.sin(t) + dy * math.cos(t),
                ex=(size.y if turned else size.x) / NM,
                ey=(size.x if turned else size.y) / NM,
                drill=drill.x / NM, drilly=drill.y / NM))
        out[f.GetReference()] = dict(fp=str(f.GetFPID().GetLibItemName()), pads=pads)
    return out


def pad(fp, number):
    hits = [p for p in fp["pads"] if p["n"] == number]
    if not hits:
        raise KeyError("no pad %r" % number)
    return hits[0]


def measure(fp, expr):
    """Evaluate one measure expression on one footprint. Returns float or str."""
    name, _, rest = expr.partition("(")
    args = rest.rstrip(")").split(",") if rest.rstrip(")") else []
    pth = [p for p in fp["pads"] if p["kind"] == "PTH"]
    npth = [p for p in fp["pads"] if p["kind"] == "NPTH"]
    if name in ("dx", "dy"):
        k = name[1]
        return abs(pad(fp, args[1])[k] - pad(fp, args[0])[k])
    if name in ("outx", "outy", "inx", "iny"):
        k = name[-1]
        a, b = pad(fp, args[0]), pad(fp, args[1])
        length = (a["e" + k] + b["e" + k]) / 2
        span = abs(b[k] - a[k])
        return span + length if name.startswith("out") else span - length
    if name in ("ex", "ey"):
        return pad(fp, args[0])[name]
    if name == "gap":  # sense-pad to main-pad gap, edge to edge in y
        a, b = pad(fp, args[0]), pad(fp, args[1])
        return abs(a["y"] - b["y"]) - (a["ey"] + b["ey"]) / 2
    if name == "drill":
        return min(p["drill"] for p in fp["pads"] if p["n"] == args[0] and p["kind"] == "PTH")
    if name == "mindrill":  # smallest drill dimension over all plated pads
        return min(min(p["drill"], p["drilly"]) for p in pth)
    if name == "slot":  # slot(x|y): smallest slot dimension over all plated pads
        return min(p["drill" if args[0] == "x" else "drilly"] for p in pth)
    if name == "span":  # span(x|y): outer plated hole centres
        k = args[0]
        return max(p[k] for p in pth) - min(p[k] for p in pth)
    if name == "xs":  # all plated hole x positions
        return ",".join("%.3f" % x for x in sorted({round(p["x"], 3) for p in pth}))
    if name == "npth":  # npth(x|y): NPTH centre relative to pad 1
        k = args[0]
        ref = pad(fp, "1")[k]
        return ",".join("%.3f" % (p[k] - ref) for p in sorted(npth, key=lambda p: (p["x"], p["y"])))
    if name == "npthdrill":
        return min(p["drill"] for p in npth)
    if name == "rel":  # rel(x|y,pad): signed offset from pad 1
        return pad(fp, args[1])[args[0]] - pad(fp, "1")[args[0]]
    if name == "npads":
        return float(len({p["n"] for p in fp["pads"] if p["n"]}))
    if name == "pins":
        seen = {}
        for p in fp["pads"]:
            if p["n"]:
                seen.setdefault(p["n"], set()).add(p["net"])
        key = lambda n: (len(n), n)
        return ";".join("%s=%s" % (n, "|".join(sorted(seen[n]))) for n in sorted(seen, key=key))
    raise ValueError("unknown measure " + expr)


def fmt(v):
    return v if isinstance(v, str) else ("%.3f" % v).rstrip("0").rstrip(".")


def read_tsv(path):
    with open(path, newline="") as fh:
        return list(csv.DictReader(fh, delimiter="\t", quoting=csv.QUOTE_NONE))


def recorded(row, ref):
    """Board value recorded for ref. Per-ref values are written 'R1:v / R2:v'."""
    text = row["board"]
    if " / " in text or text.startswith(ref + ":"):
        for part in text.split(" / "):
            key, _, val = part.partition(":")
            if key == ref:
                return val
        return None
    return text


def passes(row, value):
    if row["expect"]:
        return fmt(value) == row["expect"]
    if isinstance(value, str):
        return False
    lo = float(row["lo"]) if row["lo"] else -math.inf
    hi = float(row["hi"]) if row["hi"] else math.inf
    return lo - 1e-3 <= value <= hi + 1e-3


def pitch_entries(text):
    """"[formed] measure:nominal:tol;..." -> (formed, [(measure, axis, nominal, tol)])."""
    formed = text.startswith("formed")
    body = text[len("formed"):].strip() if formed else text
    out = []
    for item in filter(None, body.split(";")):
        expr, nom, tol = item.split(":")
        axis = "y" if expr.startswith(("dy", "rel(y", "span(y")) else "x"
        out.append((expr, axis, float(nom), float(tol)))
    return formed, out


def fit(fp, row, count_formed=False):
    """(verdict, hole, smallest nominal hole that would give MATCH)."""
    hole = measure(fp, row["measure"])
    lead_nom, lead_max = (float(x) for x in row["lead"].split("/"))
    formed, entries = pitch_entries(row["pitch"])
    nominal, worst = {"x": 0.0, "y": 0.0}, {"x": 0.0, "y": 0.0}
    if count_formed or not formed:
        for expr, axis, want, tol in entries:
            error = abs(abs(measure(fp, expr)) - abs(want))
            nominal[axis] = max(nominal[axis], error)
            worst[axis] = max(worst[axis], error + tol)
    need = lead_max + math.hypot(worst["x"], worst["y"]) + HOLE_UNDER
    if lead_nom + math.hypot(nominal["x"], nominal["y"]) > hole + 1e-6:
        return "MISFIT", hole, need
    return ("MARGINAL" if need > hole + 1e-6 else "MATCH"), hole, need


def evaluate(board, rows):
    """Return ({row id: {ref: (verdict, text)}} for open items, {row id: [changes]})."""
    found, drift = {}, {}
    for row in rows:
        if not row["measure"]:
            continue
        for ref in row["refs"].split(","):
            try:
                value = measure(board[ref], row["measure"])
                if row["lead"]:
                    verdict, _, need = fit(board[ref], row)
                    text = fmt(value) + (" (needs %.3f)" % need if verdict == "MARGINAL" else
                                         " (nominal does not fit)" if verdict == "MISFIT" else "")
                elif row["verdict"] == "UNVERIFIED":
                    verdict, text = "UNVERIFIED", fmt(value)
                else:
                    bad = "WRONG PINOUT" if row["measure"] == "pins()" else "MISFIT"
                    verdict = "MATCH" if passes(row, value) else bad
                    text = fmt(value)
            except (KeyError, ValueError) as exc:
                found.setdefault(row["id"], {})[ref] = ("MISFIT", str(exc))
                continue
            if verdict != "MATCH":
                found.setdefault(row["id"], {})[ref] = (verdict, text)
            if fmt(value) != recorded(row, ref):
                drift.setdefault(row["id"], []).append(
                    "%s now %s was %s" % (ref, fmt(value), recorded(row, ref)))
    return found, drift


def worst_verdict(hits):
    return max((v for v, _ in hits.values()), key=RANK.get)


def open_items(found):
    return {rid: worst_verdict(hits) for rid, hits in found.items()}


def read_expected(path):
    with open(path) as fh:
        return dict(line.rstrip("\n").split("\t")[:2] for line in fh
                    if line.strip() and not line.startswith("#"))


def coverage(board, rows, inventory):
    gaps = []
    measured = {}
    for row in rows:
        for ref in row["refs"].split(","):
            if row["measure"]:
                measured.setdefault(ref, set()).add(row["mpn"])
    parts = {r for r, f in board.items() if not f["fp"].startswith(BOARD_FEATURES)}
    for ref in sorted(parts - set(measured)):
        gaps.append("%s: no measured row" % ref)
    if inventory:
        bom = {}
        with open(inventory, newline="") as fh:
            for line in csv.DictReader(fh):
                for ref in line["Designator"].split(","):
                    bom[ref.strip()] = line["MPN"]
        for ref in sorted(parts & set(measured)):
            # F1 is a cartridge in two clips; its clip rows carry the clip MPN.
            # A ref may carry rows for an alternate part; one must be the inventory's.
            if ref != "F1" and bom.get(ref) not in measured[ref]:
                gaps.append("%s: rows for %s, inventory %s" % (
                    ref, "/".join(sorted(measured[ref])), bom.get(ref)))
    return gaps


def report(board, rows, expected, inventory, changed_ok):
    found, drift = evaluate(board, rows)
    got = open_items(found)
    gaps = coverage(board, rows, inventory)
    by_id = {r["id"]: r for r in rows}
    for rid in sorted(got, key=lambda r: (-RANK[got[r]], r)):
        row = by_id[rid]
        tag = "open (expected)" if expected.get(rid) == got[rid] else "OPEN UNEXPECTED"
        print("%s %s %s %s: %s; drawing %s" % (
            tag, got[rid], rid, row["mpn"],
            ", ".join("%s=%s" % (k, t) for k, (_, t) in list(found[rid].items())[:6]),
            row["drawing"]))
    absent = sorted(r for r in expected if got.get(r) != expected[r])
    for rid in absent:
        print("EXPECTED %s %s but got %s" % (expected[rid], rid, got.get(rid, "MATCH")))
    for rid, hits in sorted(drift.items()):
        print("%s %s: %s" % ("changed" if changed_ok else "DRIFT", rid, ", ".join(hits[:6])))
    stale = []
    if not changed_ok:  # the verdict column must be what this board computes
        stale = [r["id"] for r in rows if r["verdict"] != got.get(r["id"], "MATCH")]
        for rid in stale:
            print("STALE verdict column %s: %s, computed %s" % (
                rid, by_id[rid]["verdict"], got.get(rid, "MATCH")))
    for gap in gaps:
        print("COVERAGE " + gap)
    relies = sorted(
        "%s %s" % (r["id"], r["refs"]) for r in rows
        if r["pitch"].startswith("formed") and r["id"] not in got
        and any(ref in board and fit(board[ref], r, True)[0] != "MATCH"
                for ref in r["refs"].split(",")))
    if relies:
        print("note: MATCH only because leads are formed: " + "; ".join(relies))
    count = {v: sum(1 for x in got.values() if x == v) for v in RANK if v != "MATCH"}
    ok = got == expected and not gaps and not stale and (changed_ok or not drift)
    print("rows=%d measured=%d open: MISFIT=%d WRONG_PINOUT=%d MARGINAL=%d UNVERIFIED=%d; "
          "drift=%d coverage_gaps=%d -> %s" % (
              len(rows), sum(bool(r["measure"]) for r in rows), count["MISFIT"],
              count["WRONG PINOUT"], count["MARGINAL"], count["UNVERIFIED"],
              len(drift), len(gaps), "PASS" if ok else "FAIL"))
    return ok


# --- self-test: edit a real board copy with pcbnew, save, reload, re-measure ---

def _fp(board, ref):
    return next(f for f in board.GetFootprints() if f.GetReference() == ref)


def _pads(board, ref, number):
    return [p for p in _fp(board, ref).Pads() if p.GetNumber() == number]


def move(ref, number, dx, dy):
    """Move pads by (dx, dy) mm in the footprint's own frame."""
    def edit(board):
        t = math.radians(_fp(board, ref).GetOrientationDegrees())
        bx = dx * math.cos(t) + dy * math.sin(t)
        by = -dx * math.sin(t) + dy * math.cos(t)
        for p in _pads(board, ref, number):
            q = p.GetPosition()
            p.SetPosition(pcbnew.VECTOR2I(q.x + round(bx * NM), q.y + round(by * NM)))
    return edit


def drill(ref, number, d):
    def edit(board):
        for p in _pads(board, ref, number):
            p.SetDrillSize(pcbnew.VECTOR2I(round(d * NM), round(d * NM)))
    return edit


def swap_nets(ref, a, b):
    def edit(board):
        pa, pb = _pads(board, ref, a)[0], _pads(board, ref, b)[0]
        na, nb = pa.GetNet(), pb.GetNet()
        pa.SetNet(nb)
        pb.SetNet(na)
    return edit


def renumber(ref, a, b):
    def edit(board):
        pa, pb = _pads(board, ref, a)[0], _pads(board, ref, b)[0]
        pa.SetNumber(b)
        pb.SetNumber(a)
    return edit


def chain(*edits):
    def edit(board):
        for e in edits:
            e(board)
    return edit


# (name, edit, measure prefix and ref that must newly FLAG)
INJECTIONS = [
    ("J1 pitch +0.5", move("J1", "2", 0.5, 0), "J1", "dx("),
    ("Q2 drill 1.2 -> MISFIT", drill("Q2", "2", 1.2), "Q2", "mindrill("),
    ("J3 drill 1.65 -> MARGINAL", drill("J3", "1", 1.65), "J3", "mindrill("),
    ("D3 drill 1.35 -> MARGINAL", drill("D3", "1", 1.35), "D3", "mindrill("),
    ("BR1 pin4 moved 2.5", move("BR1", "4", -2.5, 0), "BR1", "dx("),
    ("C5 width pitch 10.2", chain(move("C5", "2", 0, -10.1), move("C5", "4", 0, -10.1)), "C5", "dy("),
    ("PS1 +V moved 2", move("PS1", "4", 0, 2.0), "PS1", "rel("),
    ("U57 pinout swapped", swap_nets("U57", "1", "2"), "U57", "pins("),
    ("U18 ref/cathode swapped", swap_nets("U18", "1", "2"), "U18", "pins("),
    ("D4 reversed", swap_nets("D4", "1", "2"), "D4", "pins("),
    ("T1 secondary numbers swapped", renumber("T1", "3", "4"), "T1", "rel("),
    ("U60 row spacing +1.6", chain(move("U60", "5", 0.8, 0), move("U60", "1", -0.8, 0)), "U60", "inx("),
    ("C117 0402 pads apart", move("C117", "2", 0.6, 0), "C117", "inx("),
    ("U36 pitch 1.27", move("U36", "2", 0, -1.27), "U36", "dy("),
]


def drills(ref, d):
    def edit(board):
        for p in _fp(board, ref).Pads():
            if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH:
                p.SetDrillSize(pcbnew.VECTOR2I(round(d * NM), round(d * NM)))
    return edit


L1_ROWS = chain(move("L1", "3", 0, -5.5), move("L1", "4", 0, -5.5))
# The hole and pitch changes of the final board (PS2 keeps 1.6): must leave the final set.
ALL_FIXES = chain(
    L1_ROWS, drills("L1", 3.0), drills("J1", 1.4), drills("J6", 1.5),
    drills("J12", 1.0), drills("U70", 1.15), drills("PS1", 1.9),
    *[drills(q, 1.8) for q in ("Q2", "Q3", "Q5", "Q6")])
# (name, edit, row ids that must no longer be open)
CONTROLS = [
    ("L1 rows 19.5, holes 3.0", chain(L1_ROWS, drills("L1", 3.0)), ["L1-py", "L1-drill"]),
    ("RV1 pad 2 offset 2.5", move("RV1", "2", 0, 2.5), ["RV1-offset"]),
    ("TO-247 holes 1.8", chain(*[drills(q, 1.8) for q in ("Q2", "Q3", "Q5", "Q6")]), ["Q-drill"]),
    ("PS2 holes 2.55", drills("PS2", 2.55), ["PS2-drill"]),
]


def self_test(pcb, rows, work, expected_final):
    os.makedirs(work, exist_ok=True)

    def state(path):
        found, _ = evaluate(load(path), rows)
        return found

    def run(edit, tag):
        board = pcbnew.LoadBoard(pcb)
        edit(board)
        path = os.path.join(work, tag + ".kicad_pcb")
        pcbnew.SaveBoard(path, board)
        return state(path)

    def keys(found):
        return {(rid, ref, v) for rid, hits in found.items() for ref, (v, _) in hits.items()}

    base_found = state(pcb)
    base = keys(base_found)
    by_id = {r["id"]: r for r in rows}
    failed = 0
    for i, (name, edit, ref, prefix) in enumerate(INJECTIONS):
        new = keys(run(edit, "inj%02d" % i)) - base
        caught = sorted("%s %s" % (rid, v) for rid, r, v in new
                        if r == ref and by_id[rid]["measure"].startswith(prefix))
        if "->" in name:
            want = name.split("-> ")[1]
            caught = [c for c in caught if c.endswith(want)]
        failed += not caught
        print("inject %-30s %s %s" % (name, "CAUGHT" if caught else "MISSED", ",".join(caught)))
    for i, (name, edit, ids) in enumerate(CONTROLS):
        left = run(edit, "ctl%02d" % i)
        ok = all(rid in base_found and rid not in left for rid in ids)
        failed += not ok
        print("control %-29s %s" % (name, "CLEARED" if ok else "NOT CLEARED"))
    got = open_items(run(ALL_FIXES, "allfix"))
    ok = got == expected_final
    failed += not ok
    print("control all fixes -> final set    %s" % ("MATCHES" if ok else "DIFFERS %s" % got))
    return failed == 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pcb", required=True)
    ap.add_argument("--lands", required=True)
    ap.add_argument("--expect", required=True)
    ap.add_argument("--inventory")
    ap.add_argument("--changed-ok", action="store_true")
    ap.add_argument("--self-test", metavar="WORKDIR")
    ap.add_argument("--self-test-pcb", help="board the self-test edits (default --pcb)")
    ap.add_argument("--expect-final")
    args = ap.parse_args()
    rows = read_tsv(args.lands)
    ok = report(load(args.pcb), rows, read_expected(args.expect), args.inventory,
                args.changed_ok)
    if args.self_test:
        ok = self_test(args.self_test_pcb or args.pcb, rows, args.self_test,
                       read_expected(args.expect_final)) and ok
        print("self-test and audit: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
