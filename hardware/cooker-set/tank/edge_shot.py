#!/usr/bin/env python3
"""Single soft pulses for firmware/components/power/EDGE-TEST.md: the board's own over-current trip, made to act early, ends the first pulse.

An air coil takes the place of the cooker's coil (C208.1 to C218.1, as in TRIP-TEST.md), the bench image starts the bridge, and a resistor from TP5 to
TP27 lowers the shunt trip's level. The two transistors that carry the current switch off together, once, and nothing starts again.
The trip's own offset is taken out first: R0 is the resistor at which BUS_FAULT just rises with no current (about 82 k, BENCH-S57 D3).
The delay from threshold to gates off is trip_shot.py's estimate, not a measurement.
Run: python3 -I edge_shot.py [--break] > edge_shot.txt
"""
import math, sys
C, SUPPLY = 20.4e-6 * 1.10, 10 / 11            # bus capacitors at + 10 %; 1 k and 10 k divide the supply
REST, TRIP, FALL, RTH = 1.0714, 1.0185, .5714e-3, 4286.0        # V, V, V per A at TP5; ohm seen there: BENCH-S57 limits, bench.py checks them against the board
DELAY = (0.9e-6, 1.28e-6, 2.267e-6)            # trip_shot.py
FIRST = 0.5 / 50e3                             # the bench image's first pulse
COILS = ((50, 10e-6), (100, 10e-6), (170, 20e-6))               # true bus V, coil H
WANT = (10, 20, 30, 40, 50, 56)
PULSE = 495.0                                  # A, IPW65R018CFD7 pulse rating at 25 C
if "--break" in sys.argv: COILS = ((170, 1e-6),)                # the trip test's coil at this test's bus
x = lambda r: r / (r + RTH)
R0 = RTH * TRIP / (REST - TRIP); bad = []
print(f"R0, the resistor at which the trip just acts with no current: {R0 / 1e3:.0f} k by the board's values; use the one measured")
print("true bus V | coil uH | A per us | most with every trip dead | level = wanted - rise in 1.28 us; TP5 resistor as a multiple of R0; break current with the quickest and the slowest trip")
for v, l in COILS:
    s = v / l; dead = v * math.sqrt(C / l)
    if dead > .5 * PULSE: bad.append(f"{l * 1e6:.0f} uH at {v} V: {dead:.0f} A with every trip dead, over half of the {PULSE:.0f} the transistors may take")
    row = []
    for i in WANT:
        lev = i - s * DELAY[1]
        if lev < 2: row.append(f"{i} A: no, the rise alone is {s * DELAY[1]:.0f}"); continue
        if lev / s > .8 * FIRST - DELAY[1]: row.append(f"{i} A: not in one pulse"); continue
        k = x(R0) / (1 - lev * FALL / REST); r = RTH * k / (1 - k)
        row.append(f"{i} A: {lev:.0f} A, {r / R0:.2f} ({r / 1e3:.0f} k), {lev + s * DELAY[0]:.0f} to {lev + s * DELAY[2]:.0f}")
    print(f"{v:5d} | {l * 1e6:.0f} | {s / 1e6:.1f} | {dead:.0f} A |\n      " + "\n      ".join(row))
print("supply for a true bus of " + ", ".join(f"{v} V: {v / SUPPLY:.0f} V" for v, _ in COILS))
print("\n".join("FAIL " + b for b in bad) or "PASS"); sys.exit(bool(bad))
