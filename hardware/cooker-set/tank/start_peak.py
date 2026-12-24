#!/usr/bin/env python3
"""First cycles after START with an aluminium or copper pan on the s59 tank: how much current could flow, and how much the
transistors must switch off once a hardware trip has seen it. Bridge at 60 kHz, started at the crest of the line, constant bus.

The trips' delay is the shunt's 2.267 us (threshold to transistors off, native-21 band-terms study, not measured); the same is
assumed for the coil trip. Run: python3 -I start_peak.py > start_peak.txt
"""
import math
AL, RAL = 23.6 / 77, 0.13 / 77            # aluminium pan: share of the installed inductance left, and ohm per uH (coil-r1 field model)
FR = (60 / 40) ** 0.62
DELAY = 2.267e-6
CT, SHUNT = 79.3, 119.1                   # highest thresholds, A (the shunt's with every tolerance term, band-terms study)
PROOF = 180                               # A, the trip test's level; bringup.py asks for the same


def run(l_uh, c_uf, share, vac, trip=None):
    l, r, c, v = l_uh * share * 1e-6, l_uh * RAL * FR + 0.11 * l_uh / 77, c_uf * 1e-6, vac * math.sqrt(2)
    dt, i, vc, pk, off = 2e-8, 0.0, 0.0, 0.0, None
    half = round(0.5 / 60e3 / dt)
    for s in range(10000):
        i += dt * ((v if (s // half) % 2 == 0 else -v) - r * i - vc) / l
        vc += dt * i / c
        pk = max(pk, abs(i))
        if trip and off is None and abs(i) >= trip:
            off = s + round(DELAY / dt)
        if off == s:
            return pk
    return pk


print("Peak current in the first 200 us, 132 V line, nothing stopping it")
print("  coil in the box | 0.375 uF (before) | 0.350 uF | 0.350 uF +5 %")
for l in (82, 84.6, 88, 91):
    print(f"  {l:10.1f} uH   | {run(l, .375, AL, 132):12.0f} A    | {run(l, .35, AL, 132):6.0f} A | {run(l, .3675, AL, 132):6.0f} A")
grid = [(l, c, a, v) for l in (82, 84.6, 88, 91) for c in (.3325, .35, .3675) for a in (AL * .85, AL, AL * 1.15) for v in (108, 120, 132, 140)]
free = max((run(*g), g) for g in grid)
ct = max((run(*g, CT), g) for g in grid)
sh = max((run(*g, SHUNT), g) for g in grid)
say = lambda q: f"{q[0]:.0f} A (at {q[1][0]} uH, {q[1][1]:.3f} uF, pan share {q[1][2]:.2f}, {q[1][3]} V)"
print(f"Over 82 to 91 uH, capacitors +-5 %, pan share +-15 % (a guess), 108 to 140 V:")
print(f"  nothing stops it:                       {say(free)}")
print(f"  coil trip at its highest, {CT} A:        {say(ct)}")
print(f"  only the shunt trip, highest, {SHUNT:.0f} A:   {say(sh)}")
print("So a trip test must go past the largest current the transistors would really be asked to switch off with one trip dead,")
print(f"{sh[0]:.0f} A plus a tenth: {PROOF} A. Their pulse rating is 495 A; what must be proved is the shutdown, not the transistor's size.")
import os, re
asked = int(re.search(r'"trip_test_a": \((\d+),', open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../bringup.py")).read())[1])
ok = 1.1 * sh[0] <= PROOF == asked
print("PASS" if ok else f"FAIL: bringup.py asks for {asked} A")
raise SystemExit(not ok)
