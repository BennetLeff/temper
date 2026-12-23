#!/usr/bin/env python3
"""Check the bench cooker's wiring and parts list against the locked boards; print summary.txt.

Run with KiCad's Python from hardware/cooker-set: check_cooker.py [--break]
Coordinates are mm in the power board's frame: x right, y toward the user, z up from the top of the wooden base.
"""
import csv, math, os, re, sys
import pcbnew

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here)
BREAK = "--break" in sys.argv
MM = 1e6
BOARDS = {"power": "power-s58/board/section", "controller": "controller-r8via/board/controller",
          "panel": "panel/board/ui", "tab": "panel/board/tab", "capacitor": "capacitor-board/board/capacitor"}
SLACK = 1.3          # a lead must be at least this times the straight distance
bad = []


def rows(name):
    with open(os.path.join(here, name), newline="") as f:
        return list(csv.DictReader(f))


# ---- where things stand: ../enclosure/layout.py checks the box itself
AXIS = (270.0, 320.0)                         # coil
STUD = (250, -150)                            # earth stud
CAP = (305, 80)                               # capacitor board's near edge
# where each board's (0, 0) sits on the base
ORIGIN = {"power": (0, 0), "capacitor": (305, 26), "controller": (-108 - 20, 212 - 20), "panel": (-85 - 20, 345 - 20), "tab": (15 - 204, 432 - 47)}
if BREAK:
    ORIGIN["controller"] = (400, 400)
FAR = {("controller", "J1"): (AXIS[0] - 119, AXIS[1]), ("controller", "J2"): (78, -8), ("controller", "J3"): AXIS,
       ("controller", "J12"): AXIS, ("controller", "J10"): (AXIS[0] - 40, 490), ("controller", "J13"): (-118, 250),   # the adapter's jack, at the left edge
       ("controller", "J14"): (60, 140), ("controller", "J15"): (-57, 110), ("power", "J3"): (78, -8), ("power", "J2"): CAP,
       ("power", "J6"): STUD, ("power", "J1"): (305, -60), ("controller", "J4"): ("power", "J4"), ("controller", "J7"): ("panel", "J7"),
       ("panel", "J8"): ("tab", "J9")}
COIL_LEADS = {"J5": 480.0}                    # developed length, ../enclosure/layout.py section 6
SWAPS = {("power", "J3"): ("power", "J11")}   # same plug, destructive in the wrong one

# ---- wiring against the boards
parts = {}
for p in rows("parts.csv"):
    if p["id"] in parts:
        bad.append(f"parts: {p['id']} twice")
    parts[p["id"]] = p
wires = {(w["board"], w["ref"]): w for w in rows("wiring.csv")}
if BREAK:
    wires["controller", "J13"]["nets"] = "1=selv_gnd 2=V15_BLW"
    del wires["power", "J11"]
where, pins = {}, 0
for name, path in BOARDS.items():
    board = pcbnew.LoadBoard(os.path.join(root, path + ".kicad_pcb"))
    need = set()
    for f in board.GetFootprints():
        ref = f.GetReference()
        if not re.fullmatch(r"J\d+|F1", ref):
            continue
        need.add(ref)
        o = ORIGIN[name]
        where[name, ref] = (f.GetPosition().x / MM + o[0], f.GetPosition().y / MM + o[1])
        real = {p.GetNumber(): p.GetNetname() for p in f.Pads() if p.GetNumber() not in ("", "MP")}
        w = wires.get((name, ref))
        if not w:
            bad.append(f"wiring: {name} {ref} has no row")
            continue
        want = dict(x.split("=", 1) for x in w["nets"].split())
        if want != real:
            bad.append(f"wiring: {name} {ref} is {real}, table says {want}")
        pins += len(real)
        for i in w["parts"].split():
            if i not in parts:
                bad.append(f"wiring: {name} {ref} uses unknown part {i}")
    for b, ref in wires:
        if b == name and ref not in need:
            bad.append(f"wiring: {name} has no {ref}")
for key, far in FAR.items():
    end = where.get(far) if isinstance(far[0], str) else far
    if key not in wires or key not in where:
        continue
    d = math.dist(where[key], end)
    if float(wires[key]["length_mm"]) < SLACK * d:
        bad.append(f"wiring: {key[0]} {key[1]} lead {wires[key]['length_mm']} mm is short, straight distance {d:.0f} mm")

for ref, need in COIL_LEADS.items():
    if ("power", ref) in where and float(wires["power", ref]["length_mm"]) < need:
        bad.append(f"wiring: coil lead to {ref} is short")
for key, other in SWAPS.items():
    if key in wires and other in where and float(wires[key]["length_mm"]) >= math.dist(FAR[key], where[other]):
        bad.append(f"wiring: the {key[1]} lead is long enough to reach {other[1]}, where it would do damage")

# ---- the order files' added parts sit on the board's pads
import make_order as MO
placed = {r[0]: (float(r[1][:-2]), -float(r[2][:-2])) for r in MO.cpl[1:]}
f1 = [p.GetPosition() for p in pcbnew.LoadBoard(os.path.join(root, BOARDS["power"] + ".kicad_pcb")).FindFootprintByReference("F1").Pads()]
for ref, side in (("F1A", min), ("F1B", max)):
    edge = side(p.x for p in f1)
    clip = [p for p in f1 if abs(p.x / MM - edge / MM) < 15]
    want = (sum(p.x for p in clip) / len(clip) / MM + (1 if BREAK else 0), sum(p.y for p in clip) / len(clip) / MM)
    if len(clip) != 2 or math.dist(placed[ref], want) > 0.02:
        bad.append(f"order: {ref} is placed at {placed[ref]}, the pads are at {want}")
if not {"BR1", "RV1"} <= set(placed):
    bad.append("order: BR1 or RV1 has no position")

# ---- adapter load, 12 V loads through 85 % efficient converters
load = 0.26 * 15 + 0.19 * 12 / 0.85 + 0.5 * 12 / 0.85

out = ["Bench cooker check. Prices are dated reads and estimates in USD, before tax and shipping.", ""]
out.append(f"Wiring: {len(wires)} connectors, {pins} contacts match the five boards.")
out.append(f"15 V adapter: worst load {load:.0f} W of 60 W, with the coil fan at 0.19 A and the other two at 0.5 A together.")
out.append("")
total = {}
for p in parts.values():
    if p["basis"] not in ("quote", "read", "estimate", "none"):
        bad.append(f"parts: {p['id']} basis {p['basis']!r}")
    if (p["basis"] == "none") != (p["unit_low"] == ""):
        bad.append(f"parts: {p['id']} price and basis disagree")
    if p["basis"] in ("quote", "read") and not (p["date"] and p["source"]):
        bad.append(f"parts: {p['id']} has a price with no date or source")
    t = total.setdefault(p["group"], [0.0, 0.0, 0.0, []])
    if p["basis"] == "none":
        t[3].append(p["id"])
        continue
    lo, hi, q = float(p["unit_low"]), float(p["unit_high"]), int(p["qty"])
    if lo > hi:
        bad.append(f"parts: {p['id']} low is above high")
    t[0] += lo * q
    t[1] += hi * q
    if p["basis"] == "estimate":
        t[2] += hi * q
out.append(f"{'group':<10} {'low':>7} {'high':>7}  of high, estimated  no price yet")
for g, t in total.items():
    out.append(f"{g:<10} {t[0]:7.0f} {t[1]:7.0f} {t[2]:19.0f}  {' '.join(t[3]) or '-'}")
for label, gs in (("cooker: boards + cooker + box + coil", ("boards", "cooker", "box", "coil")),
                  ("everything, all tools and test gear bought", tuple(total))):
    out.append(f"{label}: {sum(total[g][0] for g in gs):.0f} to {sum(total[g][1] for g in gs):.0f}, plus the lines with no price")
print("\n".join(out))
if bad:
    print("\n".join("FAIL " + b for b in bad), file=sys.stderr if not BREAK else sys.stdout)
    sys.exit(1)
