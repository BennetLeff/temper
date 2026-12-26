#!/usr/bin/env python3
"""Where spilled water goes: python3 spill.py [--break]. Geometry and weir formulas only; nothing here is a test or a rating.
1. On the deck: how much it holds when tilted, and over which edge the rest leaves. A pour of 0.5 l in 15 s, about what the kitchen-appliance standards pour (read second-hand, not from the standard).
2. In the tray under the coil, if water gets past the glass: how deep it stands at the coil's air inlet, the one low opening into the box's inside.
3. The louvres: from how flat an angle a drop gets straight through.
--break: the one drain and the lower sill of before 2026-12-26; must fail. Exit 1 on any FAIL."""
import math, os, sys
sys.dont_write_bytecode = True
import dims as D
from dims import F, OUT

BREAK = "--break" in sys.argv
fails = 0


def check(ok, text):
    global fails
    fails += not ok
    print(("PASS " if ok else "FAIL ") + text)


SIDES = {"level": (0, 0), "forward": (-1, 0), "back": (1, 0), "left": (0, -1), "right": (0, 1), "forward and left": (-1, -1), "forward and right": (-1, 1), "back and left": (1, -1), "back and right": (1, 1)}
slope = lambda way, deg: tuple(math.tan(math.radians(deg)) * k / (math.hypot(*way) or 1) for k in way)      # how much deeper per mm toward the rear, toward the right

print("1. On the deck")
RAIL, LOW, STEP = F["RAIL"], D.LOW, 2.0
IX = (OUT[0] + 5.5, OUT[1] - 5.5, OUT[2] + 5.5, OUT[3] - 3.0)
SINK = D.TOP - D.GZ - D.GT                                             # the glass lies this much lower
GLASS = (D.AX - D.GY / 2, D.AX + D.GY / 2, D.AY - D.GX / 2, D.AY + D.GX / 2)
a, b = D.NOTCH_RAIL
span = lambda p, q: [p + STEP * (i + 0.5) for i in range(int((q - p) / STEP))]
XS, YS = span(IX[0], IX[1]), span(IX[2], IX[3])
FLOOR = [(x, y, -SINK if GLASS[0] < x < GLASS[1] and GLASS[2] < y < GLASS[3] else 0.0) for x in XS for y in YS]
EDGE = ([("front", IX[0], y, RAIL) for y in YS] + [("rear", IX[1], y, RAIL) for y in YS] + [("left, ahead of its grilles", x, IX[2], LOW) if D.LOW_LEFT[0] < x < D.LOW_LEFT[1] and not BREAK else ("left", x, IX[2], RAIL) for x in XS]
        + [("notch" if a < x < b else "right", x, IX[3], 0.0 if a < x < b else LOW) for x in XS])


def pour(way, deg, litres=0.5, seconds=15.0):
    """Poured in the middle at an even rate: the litres that leave by each side, and what stays. Water is taken as level everywhere."""
    sx, sy = slope(way, deg)
    down = lambda x, y: sx * (x - D.AX) + sy * (y - D.AY)
    floor = [z - down(x, y) for x, y, z in FLOOR]
    edge = [(n, z - down(x, y)) for n, x, y, z in EDGE]
    lo, hi = min(floor), max(floor) + 12
    hs = [lo + (hi - lo) * i / 300 for i in range(301)]
    vol = [sum(h - z for z in floor if z < h) * STEP ** 2 * 1e-6 for h in hs]     # litres
    def level(v):
        i = next(i for i, q in enumerate(vol) if q >= v)
        return hs[i] if i == 0 else hs[i - 1] + (hs[i] - hs[i - 1]) * (v - vol[i - 1]) / (vol[i] - vol[i - 1])
    v, out, dt = 0.0, {}, 0.05
    for k in range(int((seconds + 45) / dt)):
        v += litres / seconds * dt if k * dt < seconds else 0.0
        h = level(v)
        flow = {}
        for n, z in edge:
            if h > z:
                flow[n] = flow.get(n, 0) + 1.7 * STEP * 1e-3 * ((h - z) * 1e-3) ** 1.5 * 1000 * dt
        for n, q in flow.items():
            q = min(q, max(v, 0) / len(flow)); v -= q; out[n] = out.get(n, 0) + q
    return out, v


for deg in (0, 0.5, 1.0, 2.0):
    for name, way in SIDES.items():
        if (deg == 0) != (name == "level"):
            continue
        out, stays = pour(way, deg)
        print(f"  -- {deg:.1f} deg {name:18}" + ", ".join(f"{1000 * q:.0f} ml over the {n}" for n, q in sorted(out.items()) if q > 0.0005) + f"; {1000 * stays:.0f} ml stays")
        if deg <= 1.0:
            check(out.get("front", 0) < 0.001, f"none of it runs over the front, where the fans draw, {deg:.1f} deg {name}")

print("2. In the tray")
import re
BOX = open(os.path.join(D.HERE, "box.py")).read()                     # box.py itself needs the CAD library
get = lambda name: re.search(rf"^{name} = (.+)$", BOX, re.M).group(1)
m0, m1, z0, _ = F["MOUTH"]
drains = D.DRAINS[:1] if BREAK else D.DRAINS
z0 = 70.0 if BREAK else z0
SILL, LIP = z0 - F["SHIELD"][5], 0.6                                    # above the shield; the drains' collars
XM = eval(get("SKIRT"))[0][0]


def deep(way, deg):
    """At the inlet's lowest place, once the water has reached the drain it finds first."""
    sx, sy = slope(way, deg)
    down = lambda x, y: sx * x + sy * y
    return min(LIP + max(down(XM, m0), down(XM, m1)) - down(*q) for q in drains)


most = {}
for name, way in SIDES.items():
    if name != "level":
        most[name] = next((d / 20 for d in range(1, 201) if deep(way, d / 20) >= SILL), 10.0)
worst = max((max(0.0, deep(w, 1.0)), n) for n, w in SIDES.items())
check(worst[0] <= SILL - 2, f"1 degree of tilt: {worst[0]:.1f} deep at most at the coil's air inlet ({worst[1]}), its sill is {SILL:.1f} up; 2 to spare wanted")
check(min(most.values()) >= 1.8, "it reaches the sill at " + ", ".join(f"{d:.1f} deg {n}" if d < 10 else f"over 10 {n}" for n, d in most.items()) + "; 1.8 wanted")

print("3. The louvres")
SLOT, SLAT, TILT = eval(get("SLOT, SLAT, TILT, POST, STEP"))[:3]; TILT = math.radians(TILT)
rise = (SLOT / math.cos(TILT) - D.W * math.tan(TILT)) / D.W            # a drop has to fall less than this per mm to pass between two slats without touching
flat = 90 - math.degrees(math.atan(rise))
check(flat >= 60, f"a drop falling steeper than {flat:.0f} degrees from upright hits a slat; IPX3 sprays up to 60. The fans' pull on drops and splashes is not in this")
print("RESULT: " + ("PASS" if not fails else f"{fails} FAIL"))
sys.exit(1 if fails else 0)
