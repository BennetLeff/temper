#!/usr/bin/env python3
"""The hard pulses of firmware/components/power/EDGE-TEST.md step 2, on paper. The pulses are not typed in here: edge_shot.c is compiled and asked, so
this page is about the table that the image "bench-edge" really fires.

 1 which transistor is on in each phase, who carries the coil's current, and that no leg can be shorted, also with the commands shifted against each other
 2 the current broken, the current switched into and the highest one, for coil and bus 10 % off and the gates' delay 0.3 us either way
 3 the wrong coil fitted by mistake, with the board's trips and with every trip dead
 4 the stand-in at J4.13
 5 a restart of the chip in the middle of a pulse
Assumed, not measured: the gate comes up 0.5 us later than it goes down (the transistor's model, empty gate places), the trips' levels and delays (trip_shot.py).
Run: python3 -I edge_pulse.py [--break] > edge_pulse.txt
"""
import math, os, subprocess, sys, tempfile
FW = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../firmware/components/power")
DUMP = r'''#include "edge_shot.h"
#include <stdio.h>
int main(void) {
    printf("LIMIT %u %u %u %u\n", EDGE_FIRST_MAX_NS, EDGE_SECOND_MAX_NS, EDGE_ON_MAX_NS, EDGE_FIRST_MIN_NS);
    for (uint8_t q = 0; q < 4; q++) for (uint8_t v = 0; v < EDGE_VOLTS; v++) for (uint8_t a = 0; a < EDGE_AMPS; a++) {
        const edge_order_t o = {q, v, a};
        edge_plan_t p;
        if (!edge_offered(&o)) continue;
        if (!edge_plan(&o, &p)) return 1;
        printf("PLAN %u %u %u %u %u %u %u %u", q, EDGE_VOLT[v], EDGE_AMP[a], p.on, p.lead_ns, p.first_ns, p.pause_ns, p.second_ns);
        for (uint8_t pad = 0; pad < 4; pad++) {
            uint32_t w[EDGE_WORDS_MAX];
            const size_t n = edge_words(&p, pad, w);
            printf(" |");
            for (size_t k = 0; k < 2 * n; k++) { const uint32_t h = k & 1 ? w[k / 2] >> 16 : w[k / 2] & 0xFFFF; printf(" %u:%u", (unsigned)(h >> 15), (unsigned)(h & 0x7FFF)); }
        }
        printf("\n");
    }
}'''
Q = ("Q2", "Q3", "Q5", "Q6"); PARTNER = (1, 0, 3, 2)
C, CMAX, BUS, PULSE = 20.4e-6, 22.44e-6, 1.10, 495.0     # F, bus capacitors, and + 10 %; the program lets the bus be 10 % off; A, IPW65R018CFD7 pulse rating at 25 C
GATE, SPREAD = 500, 300                         # ns
TRIP, DELAY = (69.0, 92.6, 115.0), 2.267e-6     # A at the shunt trip, s: trip_shot.py; the coil's own trip, 67 to 79 A, is not counted
bad = []
def need(ok, what):
    if not ok: bad.append(what)
with tempfile.TemporaryDirectory() as d:
    open(d + "/d.c", "w").write(DUMP)
    subprocess.run(["cc", "-std=c11", "-I", FW + "/include", d + "/d.c", FW + "/edge_shot.c", "-o", d + "/d"], check=True)
    lines = subprocess.run([d + "/d"], capture_output=True, text=True, check=True).stdout.splitlines()
FIRST_MAX, SECOND_MAX, ON_MAX, FIRST_MIN = map(int, lines[0].split()[1:])
plans = []
for l in lines[1:]:
    head, *pads = l.split("|")
    pads = [[tuple(map(int, x.split(":"))) for x in p.split()] for p in pads]
    plans.append(([int(x) for x in head.split()[1:]], pads))
if "--break" in sys.argv: plans = [(h, [p[1], p[0], p[2], p[3]] if h[0] == 0 else p) for h, p in plans]       # Q2's pulses to Q3
def high(words):
    """When a pad is high, ns from the start."""
    t, out = 0, []
    for lev, n in words:
        if lev: out.append((t * 12.5, (t + n) * 12.5))
        t += n
    return out
def who(on, sign):
    """Ideal bridge. on: set of pads; sign: the coil's current, + from node A to node B. (coil voltage in bus volts, diodes that carry)."""
    node, dio = [], []
    for leg in (0, 1):
        h, l, out = 2 * leg in on, 2 * leg + 1 in on, -sign if leg else sign
        if h and l: return None, []
        if h or l: node.append(1 if h else 0)
        elif out: node.append(0 if out > 0 else 1); dio.append(2 * leg + 1 if out > 0 else 2 * leg)
        else: return 0, []
    return node[0] - node[1], dio
print("1. Who is on (the 20 A row; the other rows differ in the first pulse's length only)\nunder test | lead | first pulse | pause: the current's way | second pulse: switched on into | after: the coil empties through | never commanded")
for (q, v, a, on, lead, first, pause, second), pads in plans:
    h = [high(p) for p in pads]; other = PARTNER[on]; sign = 1 if q in (0, 3) else -1
    need(not h[PARTNER[q]] and not h[other], f"{Q[q]}: {Q[PARTNER[q]]} or {Q[other]} has a pulse")
    need(all(any(x <= s and e <= y for x, y in h[on]) for s, e in h[q]) and len(h[q]) == (2 if first else 1) and len(h[on]) == 1, f"{Q[q]} {v} V {a} A: not under {Q[on]}'s pulse")
    need(first <= FIRST_MAX and second <= SECOND_MAX and lead + first + pause + second <= ON_MAX, "over a limit")
    ph = [who({q, on}, sign), who({on}, sign), who(set(), sign)]
    need(ph[0] == (sign, []) and ph[1] == (0, [PARTNER[q]]) and ph[2][0] == -sign and set(ph[2][1]) == {PARTNER[q], other}, f"{Q[q]}: the current does not go as said")
    if (v, a) == (50, 20):
        print(f"{Q[q]} | {Q[on]} on, no current | {Q[q]} + {Q[on]} | {Q[on]} on, body diode of {Q[PARTNER[q]]}, coil at 0 V | {Q[PARTNER[q]]}'s conducting diode | diodes of {Q[PARTNER[q]]} and {Q[other]} into the bus | {Q[PARTNER[q]]}, {Q[other]}")
    # overlap: whatever the four commands do against each other in time, the set of transistors ever on holds no whole leg
    ever = {i for i in range(4) if h[i]}
    need(not ({0, 1} <= ever or {2, 3} <= ever), f"{Q[q]}: both transistors of a leg get a pulse")
need(len(plans) == 16 and {(h[1], h[2]) for h, _ in plans} == {(50, 0), (50, 10), (50, 20), (100, 0)}, "the image offers something else than this page says")
soft = who({1, 2}, 1)
print(f"No leg has both its transistors in one shot, so no shift between the commands, however large, can short a leg.\nThe page's soft pulse for comparison (Q2 + Q6 off together, then the other two on): the coil then stands at {soft[0]:+d} times the bus against its current and empties; nothing is left for the diode to carry.")
def pulse(v, l, first, second, trip=None, C=C):
    """Broken, switched into, highest current; the bus at the second edge. The capacitors feed it alone. trip: level in A, or None."""
    i = 0.0; u = v; peak = 0.0; broke = None; dt = 5e-9; at = None
    for part, ns in enumerate((first, second)):
        t = 0.0
        if part and not first: broke, bus2 = 0.0, u
        elif part: bus2 = u
        while t < ns * 1e-9:
            i += u / l * dt; u -= i / C * dt; t += dt
            if u < 0: u = 0.0
            peak = max(peak, i)
            if trip and at is None and i >= trip: at = 0.0
            if at is not None:
                at += dt
                if at >= DELAY: return i, i, peak, u, True
        if part == 0: broke = i
    return broke, broke, peak, bus2, False
print("\n2. The pulses, 20 uH air coil. Current broken and switched into: as wanted, then lowest and highest (coil and bus 10 % off, gate delay +/- 0.3 us)\nbus | wanted | first pulse, us | pause | second | broken and switched into | highest, end of the second pulse | bus at the hard edge")
for (q, v, a, on, lead, first, pause, second), _ in plans:
    if q: continue
    f = lambda x: max(0, first - GATE + x) if first else 0
    s = lambda x: second - GATE + x
    mid = pulse(v, 20e-6, f(0), s(0)); low = pulse(v * .9, 22e-6, f(-SPREAD), s(-SPREAD)); top = pulse(v * BUS, 18e-6, f(SPREAD), s(SPREAD))
    print(f"{v:3d} V | {a:2d} A | {first / 1000:.3f} | {pause / 1000:.1f} | {second / 1000:.1f} | {mid[0]:.1f} A, {low[0]:.1f} to {top[0]:.1f} | {mid[2]:.0f} A, at most {top[2]:.0f} | {mid[3]:.0f} V")
    need(abs(mid[0] - a) < 1.0 and top[2] < 69, f"{v} V {a} A: {mid[0]:.1f} A, at most {top[2]:.0f}")
print("\n3. The wrong coil by mistake, 10 % low; bus and capacitors 10 % high. Highest current with the shunt trip at its highest level and slowest | with every trip dead")
COILS = ((10e-6, "10 uH, step 1's"), (1e-6, "1 uH, the trip test's"), (80e-6, "about 80 uH, a cooking coil without its capacitor"))
worst = 0
for l, name in COILS:
    row = []
    for (q, v, a, on, lead, first, pause, second), _ in plans:
        if q: continue
        ff, ss = max(0, first - GATE + SPREAD) if first else 0, second - GATE + SPREAD
        x, y = pulse(v * BUS, .9 * l, ff, ss, TRIP[2], CMAX), pulse(v * BUS, .9 * l, ff, ss, None, CMAX)
        row.append(f"{v} V {a} A: {x[2]:.0f}{' tripped' if x[4] else ''} | {y[2]:.0f}")
        worst = max(worst, y[2]); need(y[2] < .6 * PULSE, f"{name}, {v} V {a} A: {y[2]:.0f} A with every trip dead")
        if l > 5e-6: need(y[2] < .5 * PULSE, f"{name}: {y[2]:.0f} A with every trip dead")
    print(f"{name}\n   " + "\n   ".join(row))
one = [pulse(50 * b, 1e-6 * (2 - b), 0, second - GATE + x)[2] for x, b in ((-SPREAD, .9), (SPREAD, BUS))]
ten = pulse(50 * .9, 1.1e-6, 4500 - GATE - SPREAD, 0)[0]; need(ten > TRIP[2], "the 10 A shot would not find the 1 uH coil")
print(f"The order is 50 V at 0, 10, 20 A, then 100 V at 0 A, and starts again once the bus was under 25 V. The 1 uH coil gives {one[0]:.0f} to {one[1]:.0f} A already in the first shot. The next,\n"
      f"50 V and 10 A, would pass {ten:.0f} A even with a coil of 1.1 uH, a bus of 45 V and the quickest gate: over the trip's highest level, {TRIP[2]:.0f} A. So the board trips there and the program locks.\n"
      f"Every row above, with every trip dead and in any order, also for a coil changed with the bus up, stays at or under {worst:.0f} A: {100 * worst / PULSE:.0f} % of the {PULSE:.0f} A the transistors may take.\n"
      f"The program sees a trip, not a current below it: whoever tests must read the current after each shot.")
r = lambda t: 3.3 * (1 - math.exp(-t / 1.1))
print(f"\n4. The stand-in at J4.13 (1 kohm, 1 nF, 1.1 us with the leads) after the shortest pulse {FIRST_MIN / 1000:.1f} us: {r(FIRST_MIN / 1000):.2f} V, 2.0 wanted. So the direction detector sees a right direction in every shot, whatever the coil does.")
need(r(FIRST_MIN / 1000) > 2.2, "stand-in too slow")
print("\n5. A restart of the chip in the middle of a pulse. Only a restart by the program itself, after a crash, leaves the pulse unit running, on a clock set back from 80 to 40 MHz: what is left takes twice\n"
      "as long. (That restart first prints for milliseconds, so it should come long after the shot; any other reset lets the pads go and the board pulls them low: shorter.) Highest current, bus 10 % high,\n"
      "every trip dead: all pulses twice as long | pulses without end, V x root(C / L), capacitors 10 % high")
over = []
for l, name in ((18e-6, "right coil, 10 % low"), (9e-6, "10 uH, 10 % low"), (.9e-6, "1 uH, 10 % low")):
    row = []
    for (q, v, a, on, lead, first, pause, second), _ in plans:
        if q: continue
        two = pulse(v * BUS, l, max(0, 2 * first - GATE + SPREAD) if first else 0, 2 * second - GATE + SPREAD, None, CMAX)[2]; ever = v * BUS * math.sqrt(CMAX / l)
        row.append(f"{v} V {a} A: {two:.0f} | {ever:.0f}"); need(two < PULSE, f"restart, {name}, {v} V {a} A: {two:.0f} A")
        if ever >= PULSE: over.append(f"{name}, {v} V, {a} A")
    print(f"{name}\n   " + "\n   ".join(row))
print(f"Pulses twice as long, the worst a restart can do, pass {PULSE:.0f} A in no case, so nothing is added against it. Pulses without end, which nothing here can cause, would in: {'; '.join(over) or 'none'}.")
print("\n".join("FAIL " + b for b in dict.fromkeys(bad)) or "PASS"); sys.exit(bool(bad))
