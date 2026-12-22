"""Worst-case trip points and delays from the exported netlist. Usage: python3 -I limits.py netlist.xml"""
import itertools, math, sys
import xml.etree.ElementTree as ET

root = ET.parse(sys.argv[1]).getroot()
val = {c.get("ref"): (c.findtext("value"), next((f.text or f.get("value") for f in c.iter() if f.get("name") == "MPN"), "")) for c in root.iter("comp")}
ends = {}
for n in root.iter("net"):
    for p in n.findall("node"):
        ends.setdefault(p.get("ref"), []).append(n.get("name").lstrip("/"))


def num(v):
    if v[-1] in "kMR":
        return float(v[:-1]) * {"k": 1e3, "M": 1e6, "R": 1}[v[-1]]
    if "n" in v[:-1]:
        return float(v.replace("n", ".")) * 1e-9
    return float(v[:-1]) * {"p": 1e-12, "n": 1e-9, "u": 1e-6}[v[-1]]


def part(kind, a, b):
    hit = [r for r, e in ends.items() if r.rstrip("0123456789") == kind and set(e) == {a, b}]
    assert len(hit) == 1, (kind, a, b, hit)
    v, mpn = val[hit[0]]
    tol = 0.3 if kind == "C" else 0.0015 if mpn.startswith(("ERA-3AEB", "RT0603BRD")) else 0.015  # with temperature
    return num(v) * (1 - tol), num(v) * (1 + tol)


def span(f, *ranges):
    x = [f(*c) for c in itertools.product(*ranges)]
    return min(x), max(x)


REF = (2.048 * 0.9965, 2.048 * 1.0035)   # LM4040A: 0.1 % plus temperature
OFF = (-0.005, 0.005)                    # TLV3202
TL = (2.495 * 0.985, 2.495 * 1.015)      # TL431B: 0.5 % plus temperature
VCC = (3.3 * 0.95, 3.3 * 1.05)
rows = []


def limit(name, got, lo, hi, unit, why):
    rows.append(lo <= got[0] and got[1] <= hi)
    print(f"{'PASS' if rows[-1] else 'FAIL'} {name}: {got[0]:.3g} to {got[1]:.3g} {unit} (allowed {lo:g} to {hi:g}: {why})")


def trip(node):
    top, bot = part("R", "BOARD_3V3", node), part("R", node, "GND")
    return span(lambda v, o, t, b: (v + o) * (t + b) / b, REF, OFF, top, bot)


def field(node):
    top, bot = part("R", "FIELD+", node), part("R", node, "FIELD-")
    return span(lambda v, t, b: v * (t + b) / b, TL, top, bot)


def delay(a, b, scale):
    r, c = part("R", a, b), part("C", b, "GND")
    return span(lambda r, c, v, o, s: -r * c * math.log(1 - (v + o) / s) * scale, r, c, REF, OFF, VCC)


limit("3.3 V low trip", trip("V3_UV"), 2.989 + 0.03, 3.17, "V", "above U57's highest erase voltage, below a normal supply")
limit("3.3 V high trip", trip("V3_OV"), 3.40, 3.60, "V", "above a normal supply, inside the logic rating")
limit("FIELD low trip", field("UV_REF"), 20.4, 22.8, "V", "contactor coil 85 % of 24 V; supply 24 V -5 %")
limit("FIELD high trip", field("OV_REF"), 25.2, 28.0, "V", "supply 24 V +5 %; coil and relay limits")
limit("STOP to PERMIT off", delay("STOP", "T_STOP", 1e3), 0.15, 100, "ms", "current gone in 0.15 ms")
limit("CT watch after PWM", delay("PWM_Qn", "T_QUIET", 1e3), 0.15, 2, "ms", "current gone in 0.15 ms")
limit("mirror A allowed", delay("FIRED_A", "T_MIRA", 1e3), 150, 500, "ms", "contactor closes in at most 100 ms")
limit("mirror B allowed", delay("FIRED_B", "T_MIRB", 1e3), 150, 500, "ms", "contactor closes in at most 100 ms")
limit("precharge wait", delay("MAINS_IN", "T_MAINS", 1), 0.5, 2, "s", "0.5 s after mirror B")
limit("PERMIT to PWM", delay("PERMIT_Q", "T_ARM", 1e3), 50, 200, "ms", "bias settling")
r, p = part("R", "VBUS_N", "BUS_N"), part("R", "BUS_N", "3V3")
bus = span(lambda r, p, v, cm, o: 120 * ((v - cm) * r / (r + p) / (1 - r / (2 * (r + p))) + o), r, p, VCC, (1.39, 1.49), OFF)
limit("bus called live", bus, 6, 40, "V", "above sensor offset 0.05 V x 120, below the 48 V bench supply")
# Q1 lets go of the relay coil: its collector rises to the box supply plus the clamp across the coil.
vmax = {"MMBT5551": 160, "DMN10H220LQ-7": 100, "BSS138LT1G": 50, "BSS123LT1G": 100}  # datasheet VCEO or VDS
q = next(m for r, (_, m) in val.items() if r == "Q1")
assert any(m == "SMBJ36CA" and set(ends[r]) == {"RLY+", "RLY-"} for r, (_, m) in val.items())
pin = {p.get("pin"): n.get("name").lstrip("/") for n in root.iter("net") for p in n.findall("node") if p.get("ref") == "Q1"}
rows.append(pin == {"1": "RLY_G", "2": "GND", "3": "RLY-"})
print("PASS" if rows[-1] else "FAIL", "relay transistor pins: base or gate 1, emitter or source 2, collector or drain 3")
limit("relay transistor voltage at turn-off", (24 + 40.0, 25.2 + 44.2), 0, 0.8 * vmax[q], "V", f"80 % of {q}'s {vmax[q]} V rating")
# Q1 fully on: coil current over base current, against the gain guaranteed at a higher current. A MOSFET has no entry here,
# so it fails: none tried has an on-resistance specified at 3.1 V.
gain = {"MMBT5551": 50}  # hFE minimum at 50 mA, 5 V
ib = span(lambda r, p, voh, vbe: (voh - vbe) / r - vbe / p, part("R", "OK2", "RLY_G"), part("R", "RLY_G", "GND"), (2.4, 3.465), (0.6, 1.0))
coil = (22.8 / (1600 * 1.1), 25.2 / (1600 * 0.9))  # Panasonic SFS, 24 V: 1600 ohm, 10 %
limit("relay coil over base current", (coil[0] / ib[1], coil[1] / ib[0]), 0, gain.get(q, 0) / 2, "", f"half of {q}'s lowest gain")
leds = [r for r, e in ends.items() if r[0] == "R" and "OK2" in e and "RLY_G" not in e]
assert len(leds) == 1, leds
load = span(lambda r, p, l, voh, vbe: (voh - vbe) / r + (voh - 1.7) / l, part("R", "OK2", "RLY_G"), part("R", "RLY_G", "GND"), part("R", *ends[leds[0]]), (2.4, 3.465), (0.6, 1.0))
limit("latch output load", [1e3 * x for x in load], 0, 18, "mA", "2.4 V is guaranteed up to 18 mA")
on = span(lambda r, p, vbe, b: vbe + r * (vbe / p + b), part("R", "OK2", "RLY_G"), part("R", "RLY_G", "GND"), (0.65, 0.72), (11e-3 / 300, 11e-3 / 100))
limit("latch output that pulls the relay in", on, 1.15, 2.4, "V", "near the 1.2 V where 74LVC74A is specified; coil needs 11 mA, 25 C")
print(f"{rows.count(False)} limit(s) failed")
sys.exit(not all(rows))
