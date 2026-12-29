#!/usr/bin/env python3
"""The full-current trip test (firmware/components/power/TRIP-TEST.md): a small air coil in place of the cooker's coil and its
capacitors, fired by the board's own bridge from its own 20.4 uF of film capacitors.

Why it is safe to try: the bus is fed through 1 kohm, so only the energy in those capacitors can flow. Even with both trips dead
the current cannot pass V x sqrt(C / L), whatever the bridge does. That bound is kept under the transistors' pulse rating.
Trip delays are earlier calculations, not measurements: the test is there to measure them.
Run: python3 -I trip_shot.py [--break] > trip_shot.txt
"""
import math, os, re, sys
C, CTOL = 20.4e-6, 1.10                        # C5, C6: 10 uF each since 2026-12-29 (18.4 uF and 100 V before), and 4 x 0.1
R = 2 * 0.018 + 0.001 + 0.008                 # two transistors, R5, coil and leads
PULSE = 495.0                                 # A, IPW65R018CFD7 pulse rating at 25 C
SHUNT, CT = (67.0, 92.6, 119.1), (67.4, 73.2, 79.3)      # trip levels: least, nominal, most
DELAY = (0.9e-6, 1.28e-6, 2.267e-6)           # threshold to gates off: guess; sum of the study's parts; its worst
HALF = 0.5 / 50e3                             # bench image, 50 kHz
GOAL = 180.0
VTOP = 95                                     # V, highest bus asked for
VMAX = 106 * 10 / 11                          # supply set to 106 V at most, 1 k and 10 k: the true bus
LMIN = 0.9                                    # uH, least accepted, measured in place on the board
COILS = (("the coil", 1.0e-6, VTOP),)         # name, H in place, highest bus voltage
# only if a quick board stays under 180 A: the trip under test is moved up. 120 k from TP52 to TP5; 2 ohm across R39 (3 ohm)
th = lambda k: 1.4286 * 4286 / (4286 + k), lambda k: k / (4286 + k)
UP = (th[0](120e3) + 0.0529) / (0.5714e-3 * th[1](120e3))
SHUNT_UP, CT_UP = (UP - 27, UP, UP + 27), tuple(2.5 * x for x in CT)
if "--break" in sys.argv:
    COILS, LMIN = (("the coil", 0.4e-6, VTOP),), 0.36


def shot(v0, l, c, trip, td, first=HALF, dt=5e-9):
    """Highest current either way. first: what is left of the half cycle in which the outputs are released. trip None: nothing stops it."""
    i, v, pk, off, s, edge, t = 0.0, v0, 0.0, None, 1, first, 0.0
    while t < 6 * HALF:
        if t >= edge:
            s, edge = -s, edge + HALF
        i += dt * (s * v - R * i) / l
        v -= dt * s * i / c
        pk = max(pk, abs(i))
        if trip and off is None and abs(i) >= trip:
            off = t + td
        if off is not None and t >= off:
            return pk, t
        t += dt
    return pk, None


bad = []
print("Bus fed through 1 kohm; 50 kHz bench image; coil across the bridge, behind T1, in place of coil and capacitors")
for name, l, vmax in COILS:
    print(f"\n{name}: {l * 1e6:.1f} uH measured in place, never above {vmax} V")
    print("  bus V | both trips dead: calculated, bound | shunt trip alone: least, expected, most | coil trip alone: least, expected, most")
    for v in [x for x in (40, 55, 65, 75, 85, VTOP) if x <= vmax]:
        free = max(shot(v, l * k, C * CTOL, None, 0, f * HALF)[0] for k in (0.9, 1.0) for f in (0.15, 0.4, 0.7, 1.0))
        bound = v * math.sqrt(C * CTOL / (l * 0.9))
        cols = []
        for lv in (SHUNT, CT):
            a = (shot(v, l * 1.1, C / CTOL, lv[0], DELAY[0]), shot(v, l, C, lv[1], DELAY[1]), shot(v, l * 0.9, C * CTOL, lv[2], DELAY[2]))
            cols.append(a)
        f = lambda a: ", ".join(f"{q[0]:.0f}" if q[1] else "no trip" for q in a)
        print(f"  {v:5d} | {free:18.0f} A, {bound:4.0f} A          | {f(cols[0]):>22s} A              | {f(cols[1]):>22s} A")
        if free > bound * 1.02 or bound > 0.97 * PULSE:
            bad.append(f"{name} at {v} V could reach {bound:.0f} A; the transistors are rated {PULSE:.0f}")
        if v == 40 and bound > 0.6 * PULSE:
            bad.append(f"{name}: the first shot is not gentle")
    if any(a[1][0] < GOAL for a in cols):
        bad.append(f"{name}: {GOAL:.0f} A is not expected at {vmax} V")
cap = VMAX * math.sqrt(C * CTOL / (LMIN * 1e-6))
print(f"\nAt the limits (true bus {VMAX:.0f} V, {LMIN} uH in place, capacitors + 10 %): {cap:.0f} A at most, rated {PULSE:.0f}")
if cap > PULSE:
    bad.append("the limits allow more than the transistors' rating")
for n, lv in (("shunt trip, 120 kohm from TP52 to TP5", SHUNT_UP), ("coil trip, 2.0 ohm across R39", CT_UP)):
    a = [shot(VTOP, 1.1e-6, C / CTOL, lv[0], DELAY[0]), shot(VTOP, 1e-6, C, lv[1], DELAY[1]), shot(VTOP, 0.9e-6, C * CTOL, lv[2], DELAY[2])]
    print(f"Raised, for a quick board: {n}: trips at {lv[1]:.0f} A; at {VTOP} V switch-off {', '.join(f'{q[0]:.0f}' if q[1] else 'no trip' for q in a)} A (least, expected, most)")
    b = [shot(65, 1.1e-6, C / CTOL, lv[0], DELAY[0]), shot(65, 1e-6, C, lv[1], DELAY[1]), shot(65, 0.9e-6, C * CTOL, lv[2], DELAY[2])]
    print(f"    at 65 V: {', '.join(f'{q[0]:.0f}' if q[1] else 'no trip' for q in b)} A")
    if not all(q[1] for q in a) or a[0][0] < GOAL:
        bad.append(f"raised {n}: does not reach {GOAL:.0f} A")
rise = [1.4286 * 4286 / (4286 + 1e4), 1e4 / 14286]          # 10 kohm from TP52 (2.5 V) to TP5
level = (rise[0] + 1.0714 - 1.0185) / (0.5714e-3 * rise[1])
print(f"Shunt trip blinded by 10 kohm from TP52 to TP5: TP5 rests at {1.0714 + rise[0]:.2f} V and would need {level:.0f} A to trip")
if level < 2 * PULSE:
    bad.append("the shunt trip is not blind")
lag = 3.0 * 0.1                               # us, R39 with C42
print(f"R39 reads 15.0 mV per amp through a {lag:.1f} us filter: work back with i = (v + {lag:.1f} us x dv/dt) / 15.0 mV; with 2.0 ohm across it, {lag * 0.4:.2f} us and 6.0 mV")
goal = int(re.search(r'"trip_test_a": \((\d+),', open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../bringup.py")).read())[1])
if goal != GOAL:
    bad.append(f"bringup.py asks for {goal} A")
print("\n".join("FAIL " + b for b in bad) or "PASS")
sys.exit(bool(bad))
