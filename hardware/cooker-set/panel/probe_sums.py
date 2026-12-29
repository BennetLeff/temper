"""Sums for the food-probe input on panel R2: accuracy from 0 to 200 C, what a fault reads as, and what the coil puts on the line. No KiCad, no measurement: maker's limits and one circuit solved.
Run: python3 probe_sums.py > probe_sums.txt
"""
import math
import cmath

RREF, FS, LOW, HIGH = 4300.0, 32768, 6554, 18022        # reference; full scale; the firmware's window (rtd_food.c)
A, B = 3.9083e-3, -5.775e-7
pt = lambda t, r0=1000.0: r0 * (1 + A * t + B * t * t)
temp = lambda r, r0=1000.0: (-A + math.sqrt(max(A * A - 4 * B * (1 - r / r0), 0))) / (2 * B)
slope = lambda t: (pt(t + .5) - pt(t - .5))              # ohm per degree


def solve(G, I):
    """Gauss, complex allowed."""
    n = len(I); M = [list(G[i]) + [I[i]] for i in range(n)]
    for i in range(n):
        k = max(range(i, n), key=lambda r: abs(M[r][i])); M[i], M[k] = M[k], M[i]
        for r in range(n):
            if r != i:
                f = M[r][i] / M[i][i]
                M[r] = [a - f * b for a, b in zip(M[r], M[i])]
    return [M[i][n] / M[i][i] for i in range(n)]


def code(rt, rref=RREF, m1=1e6, m2=1e6, rs=2000.0, ip=0.0, i_n=0.0, wire=(0.0, 0.0), leak=None, ground=None, opened=()):
    """ADC code. Nodes: 0 bias is the 2.00 V source; 1 REFIN-/FORCE+, 2 probe end +, 3 probe end -, 4 SENSE+ line, 5 SENSE- line, 6 RTDIN+, 7 RTDIN-. FORCE- is held at 0 V.
    Two-wire probe, so each sense line joins its force line at the socket. ip, i_n: leakage out of RTDIN+ and RTDIN-, ampere."""
    G = [[0.0] * 7 for _ in range(7)]; I = [0.0] * 7
    def r(a, b, ohm):                                    # node 0 = 2.0 V source, -1 = 0 V
        g = 1 / ohm
        for x, y in ((a, b), (b, a)):
            if x > 0:
                G[x - 1][x - 1] += g
                if y > 0: G[x - 1][y - 1] -= g
                elif y == 0: I[x - 1] += 2.0 * g
    far = 1e12
    r(0, 1, rref)
    r(1, 4, far if "F+" in opened else 0.02); r(4, 2, (far if "+" in opened else wire[0] + 1e-3)); r(2, 3, rt); r(3, 5, far if "-" in opened else wire[1] + 1e-3)
    r(5, -1, far if "F-" in opened else 0.02)
    r(4, 0, m1); r(5, 0, m2); r(4, 6, rs); r(5, 7, rs)
    if leak: r(2, 3, leak)
    if ground: r(2, -1, ground)
    for k in range(7): G[k][k] += 1e-12
    I[5] -= ip; I[6] -= i_n
    v = solve(G, I)
    return FS * (v[5] - v[6]) / (2.0 - v[0]) if 2.0 - v[0] > 1e-9 else FS


def firmware(c):
    """Resistance the program gets back: ratio, then the 1 M beside the probe taken out (rtd_food.c does the same in its own way)."""
    lo, hi = 1.0, 60000.0
    for _ in range(60):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if code(m) < c else (lo, m)
    return lo


print("1. Accuracy of the board and its socket, degrees, worst limits. The probe's own class comes on top.")
print("   T C   reference   its drift   converter   leakage   1M/1k parts   sockets  self-heat  noise(8)   sum   root-sum   probe AA  probe B   all, AA   all, B")
for t in (0, 25, 50, 100, 150, 200):
    r, s = pt(t), slope(t); c = code(r); back = lambda c: abs(firmware(c) - r) / s
    q = [back(code(r, RREF * 1.001)), back(code(r, RREF * (1 + 10e-6 * 35))),                      # 0.1 %; 10 ppm/K over 25 +- 35 C
         5 * RREF / FS / s,                                                                       # offset 3, full scale 1, linearity 1 LSB (data sheet)
         back(code(r, ip=14e-9, i_n=-14e-9)) + 10e-9 * 2 / (2.0 / (RREF + r)) / s,                  # 14 nA each way through 2 k, and U13's 10 nA
         back(code(r, m1=.99e6, m2=1.01e6, rs=2002.0)),
         0.1 / s,                                                                                 # two contacts of 50 mOhm
         (2.0 / (RREF + r)) ** 2 * r / 2e-3,                                                      # 2 mW/K: ASSUMED for a 3 mm tip in still food
         150e-6 / (2.0 / (RREF + r)) / s / math.sqrt(8)]                                          # 150 uV rms, eight readings
    su, rs = sum(q), math.sqrt(sum(v * v for v in q)); aa, bb = .10 + .0017 * t, .30 + .005 * t
    print(f"  {t:4d}   " + "   ".join(f"{v:7.3f}" for v in q) + f"   {su:6.2f}   {rs:6.2f}     {aa:6.2f}   {bb:6.2f}   {su + aa:6.2f}   {su + bb:6.2f}")
print("   The reference and the converter's offset are steady: one reading in ice water takes most of them out.")
print("\n2. The probe's cable, two wires inside. Copper: 0.0175 ohm mm2/m, and 0.4 % per degree")
for mm2 in (0.22, 0.14, 0.08):
    for m in (1, 2):
        w = 2 * m * .0175 / mm2
        print(f"   {mm2:.2f} mm2, {m} m: {w:.2f} ohm there and back = reads {w / slope(100):.2f} C high; {w * .004 * 40 / slope(100):.3f} C more if the whole cable is 40 C warmer")
print("   The program takes off one fixed value for the probe it is sold with.")
print("\n3. What each fault reads as (window: code %d to %d, that is %.0f to %.0f C)" % (LOW, HIGH, temp(firmware(LOW)), temp(firmware(HIGH))))
P = pt(100)
ntc = lambda t: 1e5 * math.exp(3950 * (1 / (t + 273.15) - 1 / 298.15))
rows = [("good probe at 100 C", dict(rt=P)), ("no probe, or a broken probe wire", dict(rt=1e12)), ("short in plug or probe", dict(rt=.1)), ("Pt100 at 20 C", dict(rt=pt(20, 100))), ("Pt100 at 200 C", dict(rt=pt(200, 100))),
        ("thermocouple", dict(rt=5.0)), ("NTC 100 k grill probe at 25 C", dict(rt=ntc(25))), ("NTC 100 k at 100 C", dict(rt=ntc(100))), ("NTC 100 k at 140 C", dict(rt=ntc(140))), ("NTC 100 k at 200 C", dict(rt=ntc(200))),
        ("board lead: FORCE+ broken", dict(rt=P, opened=("F+",))), ("board lead: FORCE- broken", dict(rt=P, opened=("F-",))),
        ("wet plug, 1 M across, probe at 100 C", dict(rt=P, leak=1e6)), ("wet plug, 100 k", dict(rt=P, leak=1e5)), ("wet plug, 10 k", dict(rt=P, leak=1e4)), ("wet plug, 1 k", dict(rt=P, leak=1e3)),
        ("sheath leaks: 100 k from + to earth", dict(rt=P, ground=1e5))]
for n, k in rows:
    c = min(max(code(**k), 0), FS); inside = LOW <= c <= HIGH
    print(f"   {n:42s} code {c:6.0f}  " + (f"taken as {temp(firmware(c)):6.1f} C" if inside else "refused"))
print("   A broken SENSE wire of the board's own lead: its 1 M pulls the line to bias, past the force end; the chip's fault test sees it. An NTC is refused below about 135 C and then reads far too hot, which stops heating.")

print("\n4. The coil through the pan and the probe's sheath. Pan to coil 40 pF: ESTIMATE. Everything the pan picks up is taken to enter the element (a sheath that touches it), the pan otherwise not earthed.")
for f, volt in ((35e3, 200), (50e3, 200), (60e3, 600)):
    w = 2j * math.pi * f; i = abs(w) * 40e-12 * volt
    c = [100e-9 * k for k in (1.1, 1.1, .9, .9)]                                                  # X7R 10 %: + lines high, - lines low
    # nodes: line+, line-, mid+, mid-, in+, in-
    G = [[0j] * 6 for _ in range(6)]
    def y(a, b, g):
        G[a][a] += g
        if b is not None: G[b][b] += g; G[a][b] -= g; G[b][a] -= g
    y(0, None, w * (c[0] + c[1])); y(1, None, w * (c[2] + c[3])); y(0, 1, 1 / P); y(0, 2, 1e-3); y(1, 3, 1e-3); y(2, 3, w * 100e-9); y(2, 4, 1e-3); y(3, 5, 1e-3); y(4, 5, w * 100e-9); y(4, None, w * 1.05e-9); y(5, None, w * .95e-9)
    v = solve(G, [i / 2, i / 2, 0, 0, 0, 0])
    print(f"   {f / 1e3:.0f} kHz, {volt} V rms mean on the winding: {i * 1e3:.1f} mA into the input, {abs(v[0]) * 1e3:.0f} mV on the line, {abs(v[4] - v[5]) * 1e6:.2f} uV between the converter's pins (one step is {2.0 / (RREF + P) * RREF / FS * 1e6:.0f} uV)")
print("\n5. A converter that hangs or dies, seen from the shared serial bus (3.3 V)")
for n, near, far in (("expander, through nothing", 0, 2200), ("tab's sensor, 390 ohm in its line", 390, 2200)):
    for drv in (40,):
        lowv = 3.3 * (near + drv) / (near + drv + far)
        print(f"   U11 holds its data line at 3.3 V: {n} still pulls the bus to {lowv:.2f} V (input low limit 0.25 x 3.3 = 0.83 V); held at 0 V: the bus still reaches {3.3 - lowv:.2f} V (high limit 0.75 x 3.3 = 2.48 V)")
print(f"   U11 shorted: {3.3 / 22 * 1e3:.0f} mA through R40, {3.3 ** 2 / 22:.2f} W in a 0.5 W part; working: at most 3.9 mA, {3.9 * 22 / 1e3 * 1.01:.3f} V lost")
