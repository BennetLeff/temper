#!/usr/bin/env python3
"""Check the bench cooker's wiring and parts list against the locked boards; print summary.txt.

Run with KiCad's Python from hardware/cooker-set: check_cooker.py [--break]
Coordinates are mm in the power board's frame: x right, y toward the user, z up from the top of the wooden base.
"""
import csv, math, os, re, sys
import pcbnew

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(1, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "enclosure"))
import dims as D

here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here)
BREAK = "--break" in sys.argv
MM = 1e6
BOARDS = {"power": "power-s59/board/section", "controller": "controller-r8via/board/controller",
          "panel": "panel/board/ui", "tab": "panel/board/tab"}
SLACK = 1.3          # a lead must be at least this times the straight distance
J4_SPARE = 80        # to plug and unplug it, and for the bundle's own bends
bad = []


def rows(name):
    with open(os.path.join(here, name), newline="") as f:
        return list(csv.DictReader(f))


# ---- where things stand: ../enclosure/layout.py checks the box itself
AXIS = (160.0, 141.0)                         # coil
STUD = (222, -52)                            # earth stud
# where each board's (0, 0) sits on the base
ORIGIN = {"power": (0, 0), "controller": (-25 - 20, 207 - 20)}
# the panel and the knob tab face the cook, who stands at low x: a quarter turn, their left edge at low y
TURNED = {"panel": (7, 22, 20, 20), "tab": (-38, 206, 204, 47)}          # rear edge x, left edge y; the board's own corner
if BREAK:
    ORIGIN["controller"] = (400, 400)
FAR = {("controller", "J1"): (160, 141 + 119), ("controller", "J2"): (78, -8), ("controller", "J3"): AXIS,
       ("controller", "J12"): AXIS, ("controller", "J15"): (-49, -22), ("controller", "J13"): (60, 290),   # the adapter's jack, in the right-hand wall
       ("controller", "J14"): ("power", "J16"), ("power", "J16"): ("controller", "J14"), ("controller", "J10"): (-49, 112), ("power", "J3"): (-1, 2), ("power", "J18"): (275, 45), ("power", "J19"): (217, -4),   # the thermostats: heatsink, jet plate, relay
       ("controller", "J18"): STUD, ("controller", "J19"): STUD, ("power", "J6"): STUD, ("power", "J17"): STUD, ("power", "J1"): (300, -37), ("controller", "J7"): ("panel", "J7"),
       ("panel", "J8"): ("tab", "J9"), ("panel", "J10"): (D.OUT[0] + D.PROBE["deep"] + 14.7, D.PROBE_YZ[0])}   # J10 to the probe's socket in the front wall. J2: the heatsink's sensor; its air bead, J11, J14, J16 and J17 by their drawn ways, below
COIL_LEADS = {"J2": 310.0, "J5": 300.0}        # developed lengths, ../enclosure/layout.py section 6

# ---- wiring against the boards
parts = {}
for p in rows("parts.csv"):
    if p["id"] in parts:
        bad.append(f"parts: {p['id']} twice")
    parts[p["id"]] = p
wires = {(w["board"], w["ref"]): w for w in rows("wiring.csv")}
if BREAK:
    wires["controller", "J13"]["nets"] = "1=selv_gnd 2=V15_IN"
    del wires["power", "J16"]
where, pins, REAL = {}, 0, {}
for name, path in BOARDS.items():
    board = pcbnew.LoadBoard(os.path.join(root, path + ".kicad_pcb"))
    need = set()
    for f in board.GetFootprints():
        ref = f.GetReference()
        if not re.fullmatch(r"J\d+|F1" if name == "power" else r"J\d+", ref):
            continue
        need.add(ref)
        px, py = f.GetPosition().x / MM, f.GetPosition().y / MM
        if name in TURNED:
            rear, left, cx, cy = TURNED[name]
            where[name, ref] = (rear - (py - cy), left + (px - cx))
        else:
            where[name, ref] = (px + ORIGIN[name][0], py + ORIGIN[name][1])
        real = {p.GetNumber(): p.GetNetname() for p in f.Pads() if p.GetNumber() not in ("", "MP")}
        REAL[name, ref] = real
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
# ---- both ends of each cable between two boards: contacts, housings, lengths, and each contact's signal
SAME = {"bay_node": "wall_sense", "wall_gnd": "gnd", "selv_gnd": "gnd"}      # one signal, two boards' names
signal = lambda n: SAME.get(n.lower(), n.lower())
if BREAK:
    wires["panel", "J7"]["mate"] = "XHP-10"
    REAL["tab", "J9"].update({"1": REAL["tab", "J9"]["2"], "2": REAL["tab", "J9"]["1"]})
CABLES = {(("controller", "J4"), ("power", "J4"))}
for a, b in FAR.items():
    if isinstance(b[0], str):
        CABLES.add(tuple(sorted((a, b))))
for a, b in sorted(CABLES):
    if a not in wires or b not in wires:
        continue
    said = f"cable: {' '.join(a)} to {' '.join(b)}"
    if len(REAL[a]) != len(REAL[b]):
        bad.append(f"{said}: {len(REAL[a])} contacts at one end, {len(REAL[b])} at the other")
    for n in sorted(REAL[a].keys() & REAL[b].keys(), key=int):
        if signal(REAL[a][n]) != signal(REAL[b][n]):
            bad.append(f"{said}: contact {n} is {REAL[a][n]} at one end, {REAL[b][n]} at the other")
    for what in ("mate", "length_mm"):
        u, v = (wires[q][what].split(";")[0].strip() for q in (a, b))
        if u != v:
            bad.append(f"{said}: {what} {u} at one end, {v} at the other")
LIFT = 100                                     # the top, with the panel, is raised this far before its cable is unplugged
for key, far in FAR.items():
    end = where.get(far) if isinstance(far[0], str) else far
    if key not in wires or key not in where:
        continue
    d = math.dist(where[key], end)
    if key == ("controller", "J7"):
        d = math.hypot(d, LIFT + 56)           # plus controller up to panel, z 10 to 66
    if float(wires[key]["length_mm"]) < SLACK * d:
        bad.append(f"wiring: {key[0]} {key[1]} lead {wires[key]['length_mm']} mm is short, straight distance {d:.0f} mm")

# the 16-way cable goes by the path that ../enclosure/box.py lays it, through the cradle's notch: a straight line would cross the cradle's wall
if not BREAK and (math.dist(D.J4_PATH[0][:2], where["power", "J4"]) > 12 or math.dist(D.J4_PATH[-1][:2], (D.F["BOX"]["controller"][0], where["controller", "J4"][1])) > 20):
    bad.append("wiring: the J4 cable's path does not end at the two J4")
J4_NEED = D.J4_LONG * (3 if BREAK else 1) + J4_SPARE
for b in ("power", "controller"):
    if float(wires[b, "J4"]["length_mm"]) < J4_NEED:
        bad.append(f"wiring: {b} J4 lead {wires[b, 'J4']['length_mm']} mm is short, its path with {J4_SPARE} to spare is {J4_NEED:.0f} mm")

# and so do these: the air bead's lead (the longer of J2's two), J14 to J16, the programming lead, the sounder's
TO = {("controller", "J2"): (D.BEAD_PATH, None, 40), ("controller", "J14"): (D.J14_PATH, ("power", "J16"), 60), ("power", "J16"): (D.J14_PATH[::-1], ("controller", "J14"), 60), ("controller", "J11"): (D.PROG_PATH, None, 10), ("controller", "J17"): (D.SOUND_PATH, None, 20)}
for key, (path, far, spare) in TO.items():
    if key not in wires or key not in where:
        continue
    need = D.long(path) * (3 if BREAK else 1) + spare
    if not BREAK and (math.dist(path[0][:2], where[key]) > 9.5 or far and math.dist(path[-1][:2], where[far]) > 9.5):
        bad.append(f"wiring: the drawn way of {key[0]} {key[1]} does not end at its plug")
    if float(wires[key]["length_mm"]) < need:
        bad.append(f"wiring: {key[0]} {key[1]} lead {wires[key]['length_mm']} mm is short, its path with {spare} to spare is {need:.0f} mm")
for key, long_ in ((("controller", "J11"), D.PROG_LONG), (("controller", "J17"), D.SOUND_LONG)):       # these two must not be longer either: ../enclosure/boxcheck.py works out what they could reach
    if key in wires and float(wires[key]["length_mm"]) != long_:
        bad.append(f"wiring: {key[0]} {key[1]} lead is {wires[key]['length_mm']} mm, ../enclosure/dims.py says {long_:.0f}")

for ref, need in COIL_LEADS.items():
    if ("power", ref) in where and float(wires["power", ref]["length_mm"]) < need:
        bad.append(f"wiring: coil lead to {ref} is short")

# ---- the order files' added parts sit on the board's pads
with open(os.path.join(root, "power-s59/fab/cpl-jlcpcb-order.csv"), newline="") as f:
    placed = {r[0]: (float(r[1][:-2]), -float(r[2][:-2])) for r in list(csv.reader(f))[1:]}
f1 = [p.GetPosition() for p in pcbnew.LoadBoard(os.path.join(root, BOARDS["power"] + ".kicad_pcb")).FindFootprintByReference("F1").Pads()]
for ref, side in (("F1A", min), ("F1B", max)):
    edge = side(p.x for p in f1)
    clip = [p for p in f1 if abs(p.x / MM - edge / MM) < 15]
    want = (sum(p.x for p in clip) / len(clip) / MM + (1 if BREAK else 0), sum(p.y for p in clip) / len(clip) / MM)
    if len(clip) != 2 or math.dist(placed[ref], want) > 0.02:
        bad.append(f"order: {ref} is placed at {placed[ref]}, the pads are at {want}")
if not {"BR1", "RV1"} <= set(placed):
    bad.append("order: BR1 or RV1 has no position")

# ---- what the order files ask for is what the budget counts
for pid, folder, key in (("W07", "3-laminate-g10-g11", "former_g11.step"), ("B01", "4-metal", "`post`")):
    row = [ln for ln in open(os.path.join(root, "SEND", folder, "ORDER.md")) if ln.startswith("|") and key in ln]
    n = re.match(r"\s*(\d+)", row[0].split("|")[2]) if len(row) == 1 else None
    if not n or int(n[1]) != int(parts[pid]["qty"]) + (1 if BREAK else 0):
        bad.append(f"parts: {pid} budgets {parts[pid]['qty']}, SEND/{folder} asks for {n[1] if n else '?'}")

# ---- adapter load, 12 V loads through 85 % efficient converters
load = 0.26 * 15 + 2 * 1.2 * 12 / 0.85

out = ["Bench cooker check. Prices are dated reads and estimates in USD, before tax and shipping.", ""]
out.append(f"Wiring: {len(wires)} connectors, {pins} contacts match the four boards. {len(CABLES)} cables between boards: both ends have the same contacts, housing and length, and each contact the same signal.")
out.append(f"15 V adapter: worst load {load:.0f} W of 60 W, with the left fan at 1.2 A on J10 and the right one at 1.2 A on J15, both at full speed.")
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
