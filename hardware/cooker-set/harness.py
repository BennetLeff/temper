#!/usr/bin/env python3
"""Cross-board harness audit: s57 power board <-> C53 controller <-> UI board + sensor tab.

Run with KiCad's Python (pcbnew), e.g.
  /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 \
      cross_board_harness_audit.py --s57 S57.kicad_pcb --c53 controller.kicad_pcb --ui ui.kicad_pcb --tab tab.kicad_pcb \
      --out cross-board-harness-audit.json

Checks, each with a fault injection that must fail:
  1. J4 (s57, Molex 43045-1612 vertical) and J4 (C53, Molex 43045-1600 right angle): pad n is Molex circuit n, from the
     component-side PCB layouts of SD-43045-005 (vertical) and SD-43045-001 rev H1 (right angle), read 2026-11-28.
  2. Every harness joins equal nets position n to position n: J4-J4 (16-way Micro-Fit, crimped 43025-1600 both ends),
     J7-J7 (12-way XH jumper), J8-J9 (10-way SH jumper), controller J14 to power J16 (4-way PH: wall current and relay K2). Ground and 3V3 names are normalised across boards.
     Panel R2: J10 and J11 have the pins their leads expect, and no other header anywhere takes their plugs.
  3. Physical pin-1 coordinates, side and mouth/key direction of each harness header, recorded for the enclosure.
"""
import argparse, hashlib, json, math, re, sys
import pcbnew

MM = 1e6


def load(p):
    return pcbnew.LoadBoard(p)


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def pads(fp):
    out = {}
    pegs = []
    for p in fp.Pads():
        x, y = p.GetPosition().x / MM, p.GetPosition().y / MM
        if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
            pegs.append((x, y, p.GetDrillSize().x / MM))
        elif p.GetNumber() not in ("", "MP"):
            out[p.GetNumber()] = {"x": x, "y": y, "net": p.GetNetname()}
    return out, pegs


def top_view(v, flipped):
    """Board vector -> top-view screen vector (x right, y down). B-side parts are seen through the board."""
    return (v[0], v[1])  # KiCad stores absolute pad positions in the top view already


def rot_to(d, target):
    """Rotation angle that turns direction d onto target (both 2-vectors, screen frame)."""
    return math.atan2(target[1], target[0]) - math.atan2(d[1], d[0])


def rotate(v, a):
    c, s = math.cos(a), math.sin(a)
    return (v[0] * c - v[1] * s, v[0] * s + v[1] * c)


def unit(v):
    n = math.hypot(*v)
    return (v[0] / n, v[1] / n)


def molex_43045(pd, pegs, vertical, mirror=False):
    """Pad n = Molex circuit n? Component-side layout of the drawing:
       right angle (SD-43045-001): pegs below the rows; circuits 1..8 in the row next to the pegs, 1 at the right, numbering
       to the left; 9 above 1 (far row), 16 = 'last circuit' at the upper left; pegs 4.32 below the near row, pitch C.
       vertical (SD-43045-005): pegs above the rows (0.94 above the near row, 3.00 beyond the end columns); circuits 1..8
       in the row away from the pegs, 1 at the right; 9..16 in the peg row, 16 = 'last circuit' at the upper left."""
    P = {k: (v["x"], v["y"]) for k, v in pd.items()}
    if mirror:  # fault injection: the footprint drawn mirror-image
        P = {k: (-x, y) for k, (x, y) in P.items()}
        pegs = [(-x, y, d) for x, y, d in pegs]
    pc = (sum(x for x, _ in P.values()) / len(P), sum(y for _, y in P.values()) / len(P))
    gc = (sum(x for x, _, _ in pegs) / len(pegs), sum(y for _, y, _ in pegs) / len(pegs))
    d = unit((gc[0] - pc[0], gc[1] - pc[1]))
    a = rot_to(d, (0, -1) if vertical else (0, 1))
    R = {k: rotate((x - pc[0], y - pc[1]), a) for k, (x, y) in P.items()}
    fails = []
    for n in range(1, 8):  # 1..8 run right to left in one row, 9..16 likewise, n+8 straight above n
        dx, dy = R[str(n + 1)][0] - R[str(n)][0], R[str(n + 1)][1] - R[str(n)][1]
        if not (abs(dx + 3.0) < 0.05 and abs(dy) < 0.05):
            fails.append(f"circuit {n + 1} is not 3.00 left of {n}")
    for n in range(1, 9):
        dx, dy = R[str(n + 8)][0] - R[str(n)][0], R[str(n + 8)][1] - R[str(n)][1]
        if not (abs(dx) < 0.05 and abs(dy + 3.0) < 0.05):
            fails.append(f"circuit {n + 8} is not 3.00 above {n}")
    # which row is next to the pegs
    g = rotate((gc[0] - pc[0], gc[1] - pc[1]), a)
    near_row_is_1_8 = abs(R["1"][1] - g[1]) < abs(R["9"][1] - g[1])
    peg_d = [round(math.hypot(x - P["1"][0], y - P["1"][1]), 2) for x, y, _ in pegs]
    return {"ok": not fails, "fails": fails[:4], "pegs": [{"x": round(x, 2), "y": round(y, 2), "drill": d} for x, y, d in pegs],
            "peg_pitch": round(math.hypot(pegs[0][0] - pegs[1][0], pegs[0][1] - pegs[1][1]), 2),
            "row_1_8_next_to_pegs": near_row_is_1_8, "pad1_to_pegs_mm": peg_d}


NORM = {"selv_gnd": "gnd", "gnd": "gnd", "v3v3": "v3v3", "wall_gnd": "gnd", "wall_sense": "bay_node"}


def norm(n):
    return NORM.get(n.lower(), n.lower())


def harness(a, b, ways):
    rows, bad = [], []
    for n in range(1, ways + 1):
        na, nb = (q.get(str(n), {"net": "no contact"})["net"] for q in (a, b))
        rows.append([n, na, nb])
        if norm(na) != norm(nb):
            bad.append(n)
    return rows, bad


def pose(fp, pd):
    p1 = pd["1"]
    return {"ref": fp.GetReference(), "side": "B" if fp.IsFlipped() else "F", "rot": fp.GetOrientationDegrees(),
            "pin1": [round(p1["x"], 3), round(p1["y"], 3)], "lib": str(fp.GetFPID().GetLibItemName())}


def main():
    ap = argparse.ArgumentParser()
    for k in ("s57", "c53", "ui", "tab"):
        ap.add_argument("--" + k, required=True)
    ap.add_argument("--out")
    a = ap.parse_args()
    B = {k: load(getattr(a, k)) for k in ("s57", "c53", "ui", "tab")}
    F = {k: B[k].FindFootprintByReference for k in B}
    res = {"boards": {k: {"path": getattr(a, k), "sha256": sha(getattr(a, k))} for k in B}, "checks": {}}
    ok_all = True

    s57_j4, c53_j4 = F["s57"]("J4"), F["c53"]("J4")
    (sp, sg), (cp, cg) = pads(s57_j4), pads(c53_j4)
    mv = molex_43045(sp, sg, vertical=True)
    mr = molex_43045(cp, cg, vertical=False)
    mv_f = molex_43045(sp, sg, vertical=True, mirror=True)
    mr_f = molex_43045(cp, cg, vertical=False, mirror=True)
    ok = mv["ok"] and mr["ok"] and not mv_f["ok"] and not mr_f["ok"] and abs(mv["peg_pitch"] - 27.00) < 0.05 \
        and abs(mr["peg_pitch"] - 16.70) < 0.05 and not mv["row_1_8_next_to_pegs"] and mr["row_1_8_next_to_pegs"]
    res["checks"]["J4_molex_numbering"] = {
        "ok": ok, "s57_J4_43045-1612_vertical": {**pose(s57_j4, sp), **mv}, "c53_J4_43045-1600_right_angle": {**pose(c53_j4, cp), **mr},
        "fault_injected_mirror": {"s57": mv_f["ok"], "c53": mr_f["ok"], "expected": False},
        "drawings": "SD-43045-005 (430451612_sd.pdf, vertical, peg pitch C = 27.00 for 16 ckt); SD-43045-001 rev H1 "
                    "(430451600_sd.pdf, right angle, EC 799654 2024-09-27, peg pitch C = 16.70, pegs 4.32 from the near row)"}
    ok_all &= ok

    for name, (ba, ra, bb, rb, ways) in {"J4-J4 16-way Micro-Fit": ("s57", "J4", "c53", "J4", 16),
                                          "J7-J7 12-way XH": ("c53", "J7", "ui", "J7", 12),
                                          "J8-J9 10-way SH": ("ui", "J8", "tab", "J9", 10),
                                          "J14-J16 4-way PH": ("c53", "J14", "s57", "J16", 4)}.items():
        fa, fb = F[ba](ra), F[bb](rb)
        pa, pb = pads(fa)[0], pads(fb)[0]
        rows, bad = harness(pa, pb, ways)
        # fault injection: a reversed cable (n -> ways+1-n) must show mismatches
        rev = {str(n): pb.get(str(ways + 1 - n), {"net": "no contact"}) for n in range(1, ways + 1)}
        _, bad_rev = harness(pa, rev, ways)
        ok = not bad and bool(bad_rev)
        res["checks"][name] = {"ok": ok, "cable": "position n to position n", "mismatch": bad,
                               "fault_injected_reversed_cable_mismatches": len(bad_rev),
                               ba + "." + ra: pose(fa, pa), bb + "." + rb: pose(fb, pb), "pins": rows}
        ok_all &= ok
    # panel R2: the food probe's lead (J10) and the lead to buttons in the case (J11). A lead put on the wrong way round must be noticed, and neither plug may fit any other header
    for name, ref, want in (("ui J10 6-way XH, food probe", "J10", "FOOD_FORCE_P FOOD_SENSE_P_EXT GND GND FOOD_SENSE_N_EXT FOOD_FORCE_N"),
                            ("ui J11 6-way PH, buttons in the case", "J11", "BTN_BACK_RAW GND BTN_START_RAW GND BTN_STOP_RAW GND")):
        fp = F["ui"](ref)
        if fp is None:
            continue                                            # a panel from before R2
        pd = pads(fp)[0]; want = {str(i + 1): {"net": n} for i, n in enumerate(want.split())}; ways = len(want)
        rows, bad = harness(pd, want, ways)
        _, bad_rev = harness(pd, {str(i): want[str(ways + 1 - i)] for i in range(1, ways + 1)}, ways)
        family = lambda f: re.sub(r"^JST_(\w\w)_.*", r"\1", str(f.GetFPID().GetLibItemName())) + "%d" % len(pads(f)[0])
        same = [f"{k} {f.GetReference()}" for k in B for f in B[k].GetFootprints() if f.GetReference().startswith("J") and f is not fp and (k, f.GetReference()) != ("ui", ref) and family(f) == family(fp)]
        ok = not bad and bool(bad_rev) and not same and len(pd) == ways
        res["checks"][name] = {"ok": ok, "plug": family(fp), "same plug elsewhere": same, "mismatch": bad, "fault_injected_reversed_cable_mismatches": len(bad_rev), "ui." + ref: pose(fp, pd), "pins": rows}
        ok_all &= ok

    res["ok"] = bool(ok_all)
    txt = json.dumps(res, indent=1)
    if a.out:
        open(a.out, "w").write(txt + "\n")
    for k, v in res["checks"].items():
        print(("PASS " if v["ok"] else "FAIL ") + k)
    print("ALL PASS" if ok_all else "FAILED")
    sys.exit(0 if ok_all else 1)


if __name__ == "__main__":
    main()
