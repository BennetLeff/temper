#!/usr/bin/env python3
"""Check the bench cooker's wiring, layout and parts list against the locked boards; print summary.txt.
With --svg FILE it also draws the plan view.

Run with KiCad's Python from hardware/cooker-set: check_cooker.py [--break] [--svg FILE]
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
BOARDS = {"power": "power-s57/board/section", "controller": "controller-r8via/board/controller",
          "panel": "panel/board/ui", "tab": "panel/board/tab"}
MIN_AXIS = 155.0     # coil-r1 fit/README.md section 4: nearest board point to the coil axis
AXIS = (202.0, 298.0)
SLACK = 1.3          # a lead must be at least this times the straight distance
bad = []


def rows(name):
    with open(os.path.join(here, name), newline="") as f:
        return list(csv.DictReader(f))


# ---- layout: name -> x0, x1, y0, y1, z0, z1
BOX = {
    "power board, main part": (0, 290, 0, 140, 15, 60),
    "power board, tongue": (0, 91, 140, 190, 15, 55),
    "heatsink": (-12, 120.3, -58, 1.6, 21, 98),
    "board fan": (-70, -45, 0, 120, 0, 120),
    "heatsink fan": (-6, 114, -123, -98, 0, 120),
    "controller": (-165, 41, 215, 291, 10, 40),
    "panel": (-165, 5, 330, 411, 30, 65),
    "knob tab": (-60, 4, 425, 457, 10, 30),
    "coil fan": (162, 242, 465, 490, 0, 80),
}
COIL_R, CARRIER_R = 120.0, 134.0
GLASS = (62, 342, 158, 438, 81.5, 85.5)       # donor glass assumed 280 x 280 x 4 until measured
TALL_COVER = (-85, 370, -145, 124, 0, 150)
STEP_COVER = (-85, 370, 124, 152, 0, 70)      # lower, so a wide pan clears it
LOW_COVER = (-5, 96, 152, 195, 0, 65)         # over the board's tongue, below the glass
COVERS = {"tall": TALL_COVER, "step": STEP_COVER, "low": LOW_COVER}
BASE = (-220, 400, -170, 580)
PAN_BASE, PAN_D = 260.0, 320.0                # largest pan base, and largest pan at its widest
STUD = (250, -155)                            # earth stud
# where each board's (0, 0) sits on the base
ORIGIN = {"power": (0, 0), "controller": (-165 - 20, 215 - 20), "panel": (-165 - 20, 330 - 20), "tab": (-60 - 204, 425 - 47)}
FAR = {("controller", "J1"): (AXIS[0] - COIL_R, AXIS[1]), ("controller", "J2"): (78, -8), ("controller", "J3"): AXIS,
       ("controller", "J12"): AXIS, ("controller", "J10"): (162, 480), ("controller", "J13"): (-200, 250),   # the adapter's jack, at the left edge
       ("controller", "J14"): (60, 145), ("controller", "J15"): (-57, 110), ("power", "J3"): (78, -8),
       ("power", "J6"): STUD, ("power", "J1"): (400, 0), ("controller", "J4"): ("power", "J4"), ("controller", "J7"): ("panel", "J7"),
       ("panel", "J8"): ("tab", "J9")}
COIL_LEADS = {"J2": COIL_R, "J5": 27.0}      # winding radius each lead starts from; lengths are coil-r1's developed ones
SWAPS = {("power", "J3"): ("power", "J11")}     # same plug, destructive in the wrong one
if BREAK:
    BOX["controller"] = (-65, 141, 215, 291, 10, 40)


def hit(a, b):
    return all(a[2 * i] < b[2 * i + 1] and b[2 * i] < a[2 * i + 1] for i in range(3))


def axis_distance(b):
    dx = max(b[0] - AXIS[0], 0, AXIS[0] - b[1])
    dy = max(b[2] - AXIS[1], 0, AXIS[1] - b[3])
    return math.hypot(dx, dy)


names = list(BOX)
for i, a in enumerate(names):
    for b in names[i + 1:]:
        if {a, b} != {"heatsink", "power board, main part"} and hit(BOX[a], BOX[b]):  # these two are clamped together
            bad.append(f"layout: {a} overlaps {b}")
    if not (BASE[0] <= BOX[a][0] and BOX[a][1] <= BASE[1] and BASE[2] <= BOX[a][2] and BOX[a][3] <= BASE[3]):
        bad.append(f"layout: {a} is off the base")
    if a != "knob tab" and axis_distance(BOX[a]) < MIN_AXIS - 0.5:
        bad.append(f"layout: {a} is {axis_distance(BOX[a]):.0f} mm from the coil axis, need {MIN_AXIS:.0f}")
    if hit(BOX[a], GLASS):
        bad.append(f"layout: {a} touches the glass")
for n in ("power board, main part", "power board, tongue", "heatsink", "board fan", "heatsink fan"):
    b = BOX[n]
    grid = [(x, y) for x in range(math.ceil(b[0]), math.floor(b[1]) + 1, 3) for y in range(math.ceil(b[2]), math.floor(b[3]) + 1, 3)]
    if not all(any(v[0] < x < v[1] and v[2] <= y <= v[3] and b[5] < v[5] for v in COVERS.values()) for x, y in grid):
        bad.append(f"layout: {n} is not under a cover")
for n, c in COVERS.items():
    for m in ("controller", "panel", "knob tab", "coil fan"):
        if hit(c, BOX[m]):
            bad.append(f"layout: {n} cover hits {m}")
    if hit(c, GLASS):
        bad.append(f"layout: {n} cover hits the glass")
    if c[5] > GLASS[5] and axis_distance(c) < PAN_D / 2 + 10:
        bad.append(f"layout: {n} cover is within 10 mm of a {PAN_D:.0f} mm pan")
    if axis_distance(c) < CARRIER_R + 10:
        bad.append(f"layout: {n} cover is within 10 mm of the coil carrier")
if BOX["heatsink"][2] - BOX["heatsink fan"][3] < 40:
    bad.append("layout: the heatsink fan needs 40 mm behind the fins")
if not (GLASS[0] <= AXIS[0] - PAN_BASE / 2 and AXIS[0] + PAN_BASE / 2 <= GLASS[1]):
    bad.append("layout: the pan base overhangs the glass")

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

for ref, radius in COIL_LEADS.items():
    if ("power", ref) in where and float(wires["power", ref]["length_mm"]) < math.dist(where["power", ref], AXIS) - radius:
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
out.append(f"Wiring: {len(wires)} connectors, {pins} contacts match the four boards.")
out.append(f"Layout: base {BASE[1]-BASE[0]} x {BASE[3]-BASE[2]} mm; controller {axis_distance(BOX['controller']):.0f} mm from the coil axis (limit {MIN_AXIS:.0f}).")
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
for label, gs in (("cooker with the donor coil: boards + cooker", ("boards", "cooker")),
                  ("cooker with a wound coil: add coil-b", ("boards", "cooker", "coil-b")),
                  ("everything, wound coil, all gear bought", tuple(total))):
    out.append(f"{label}: {sum(total[g][0] for g in gs):.0f} to {sum(total[g][1] for g in gs):.0f}, plus the lines with no price")
print("\n".join(out))
if "--svg" in sys.argv:
    def rect(b, style, label="", dy=0):
        x, y = b[0] - BASE[0], b[2] - BASE[2]
        t = f'<text x="{x + 6}" y="{y + 16 + dy}">{label}</text>' if label else ""
        return f'<rect x="{x}" y="{y}" width="{b[1] - b[0]}" height="{b[3] - b[2]}" {style}/>{t}'
    hot, safe = 'fill="#f6cfc4" stroke="#a33"', 'fill="#cfe3f3" stroke="#357"'
    cx, cy = AXIS[0] - BASE[0], AXIS[1] - BASE[2]
    dash = 'fill="none" stroke="#555" stroke-dasharray="6 4"'
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-10 -10 {BASE[1] - BASE[0] + 20} {BASE[3] - BASE[2] + 20}" '
           'font-family="Helvetica,Arial,sans-serif" font-size="12">', rect(BASE, 'fill="#f7f1e3" stroke="#777"')]
    svg += [rect(BOX[n], hot, "" if n == "power board, tongue" else n) for n in ("power board, main part", "power board, tongue")]
    svg.append(f'<circle cx="{cx}" cy="{cy}" r="{COIL_R}" {hot}/><text x="{cx - 14}" y="{cy + 40}">coil</text>')
    svg.append(f'<circle cx="{cx}" cy="{cy}" r="20" {safe}/><text x="{cx - 52}" y="{cy - 28}">pan and rim sensors</text>')
    svg += [rect(BOX[n], safe, n) for n in ("heatsink", "board fan", "heatsink fan", "controller", "panel", "knob tab", "coil fan")]
    svg += [rect(v, dash) for v in COVERS.values()] + [rect(GLASS, dash, "glass", 256),
            f'<text x="10" y="18">Red: mains potential when powered. Blue: low voltage or earthed. Dashed: covers and glass.</text>',
            f'<text x="10" y="34">Base {BASE[1] - BASE[0]} x {BASE[3] - BASE[2]} mm. You stand at the bottom edge.</text>', "</svg>"]
    open(sys.argv[sys.argv.index("--svg") + 1], "w").write("\n".join(svg) + "\n")
if bad:
    print("\n".join("FAIL " + b for b in bad), file=sys.stderr if not BREAK else sys.stdout)
    sys.exit(1)
