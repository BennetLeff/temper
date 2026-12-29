#!/usr/bin/env python3
"""C5 and C6 (TDK B32676G1106K, 10 uF) and the films C38 to C41 (B32652A0104K000, 0.1 uF) on power board s59: how they share the coil's
current, and how warm that makes them. Nothing measured.

The bridge takes the coil's current from the bus with its sign turned over each half period. All of its alternating part is taken to
come out of C5, C6 and C38 to C41 (L1 keeps the mains out of it), harmonic by harmonic, through the board's own copper:
bus_planes/planes.json, the inductance between those parts worked out from the filled copper of the board (copper.py with KiCad's python,
then peec.py; 2.5 mm grid, 3 and 4 mm give the same within 1.1 nH). The capacitors' bodies are not in it, so 5 nH more to either one is tried too.
Coil current, frequency and lag: the point that heats C5 or C6 most, of all those the firmware's limits allow (28 A, 30 degrees, 15 A from the
wall, 35 to 60 kHz), over the two pan sets of tank_design.py. --pans finds them again; it needs scipy and the old studies in zapote/.
TDK's sheet, 6/26, https://www.tdk-electronics.tdk.com/inf/20/20/db/fc_2009/MKP_B32674_678.pdf: 20.5 A at 70 C and 10 kHz, 4.7 mohm, 13 nH,
85 V/us; heating = resistance x I^2 / 0.1 W per K for this case; 20 K allowed in air up to 70 C, 0.7^2 of that at 85 C. Its current curve falls
to 0.977 at 90 kHz: resistance x 1.05. Its impedance curve (page 19) has its lowest point at about 430 kHz, 4.7 mohm: so the resistance is
level up to there. Above, TDK gives nothing: level, or growing with the root of frequency.
The films: TDK's sheet https://www.tdk-electronics.tdk.com/inf/20/20/db/fc_2009/MKP_B32651_658.pdf, 6/26: 14 mohm typical and 5.4 A for 20 K at
100 kHz (page 14); the curve on page 39 reads 7.9 V, so 5.0 A, at 1 MHz, where it ends; 110 C at most. So the resistance grows by 1.17 to 1 MHz, and the
same line is drawn on above it. Their inductance, 8 nH, is assumed; 5 to 12 is tried.
Two resonances: C5 against C6 through the copper between them; and C5, C6 and the copper against the four films. The second is the stronger.
Needs numpy.  bus_caps.py [--old | --break | --pans]   --old: the 9 uF type it replaces; --break: C6 left off, must fail"""
import json, math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
d = json.load(open(os.path.join(HERE, "bus_planes/planes.json")))
assert d["ports"] == ["bridge", "C5", "C6", "C38", "C39", "C40", "C41"]
LP, RP = np.array(d["L_nH"]) * 1e-9, np.array(d["R_mohm"]) * 1e-3
C, ESR, ESL, HF, SRF = (9e-6, 5.1e-3, 12e-9, 1.0, 480e3) if "--old" in sys.argv else (10e-6, 4.7e-3, 13e-9, 1.05, 430e3)
G, DVDT = 0.1, 85e6
SMALL, SMALL_ESL, SMALL_ESR = 0.1e-6, 8e-9, 14e-3                      # C38 to C41, each
SMALL_G = 5.4 ** 2 * SMALL_ESR / 20                                    # W per K, from TDK's 5.4 A
allowed = lambda f: 5.4 * np.exp(np.log(f / 1e5) / math.log(10) * math.log(4.96 / 5.4))    # A for 20 K in a film, straight on TDK's curve
DAMP = (0.44e-6, 1 / 3, 50e-9)                                         # ../power-s59/DAMPER.md: two of 0.22 uF, six of 2 ohm; the inductance of wires and parts is a guess, 30 to 80 tried
AIR = 70.0                                                             # C, the most MAINS-S57.md allows round C5 and C6
K = 40
POINTS = (("cast iron, 120 V", 27.9, 43.2, 59.1), ("the worst pan, 120 V", 28.0, 48.2, 67.5), ("the worst pan, 140 V", 27.7, 51.8, 69.4))    # coil A, kHz, degrees
SPLITS = (((0, 0), (0, 0), "equal, as drawn"), ((.1, -.1), (0, 0), "C5 +10 %, C6 -10 %"), ((-.1, .1), (0, 0), "C5 -10 %, C6 +10 %"), ((.1, -.1), (0, 5e-9), "C5 +10 %, C6 -10 %, C6 +5 nH"),
          ((-.1, .1), (5e-9, 0), "C5 -10 %, C6 +10 %, C5 +5 nH"))
if "--break" in sys.argv: SPLITS = (((0, -.99), (0, 0), "C6 missing"),)


def harmonics(i, lag):
    """The bus current's parts at 2, 4, 6... times the bridge's frequency: i sqrt2 sin(wt - lag) x sign(sin wt)"""
    k = np.arange(1, K + 1)
    return i * math.sqrt(2) * (math.cos(lag) * -4 + 1j * math.sin(lag) * 8 * k) / (math.pi * (4 * k * k - 1))


def share(at, tol=(0, 0), extra=(0, 0), grow=True, esl=SMALL_ESL, lossy=1.0, damp=None):
    """Share of a current of frequency `at` that each part takes: C5, C6, C38 to C41, the damper across C39; and their resistance at it."""
    w = 2 * math.pi * at; r = ESR * HF * (max(1, at / SRF) ** .5 if grow else 1); rs = lossy * SMALL_ESR * (5.4 / allowed(max(at, 1e5))) ** 2
    zs = rs + 1j * w * esl + 1 / (1j * w * SMALL); z9, zd = zs, 1e12
    if damp: zd = damp[1] + 1j * w * damp[2] + 1 / (1j * w * damp[0]); z9 = zs * zd / (zs + zd)
    z = [r + 1j * w * (ESL + x) + 1 / (1j * w * C * (1 + t)) for t, x in zip(tol, extra)] + [zs, z9, zs, zs]
    Z = RP + 1j * w * LP; m = np.ones((7, 7), complex); m[6, 6] = 0; m[:6, :6] = Z[1:, 1:] + np.diag(z)      # all the capacitors together give what the bridge takes
    s = np.linalg.solve(m, np.append(Z[1:, 0], 1))[:6]; d = s[3] * z9 / zd; s[3] *= z9 / zs
    return np.append(s, d), np.array([r, r, rs, rs, rs, rs, damp[1] if damp else 0])


def work(i, f, lag, tol=(0, 0), extra=(0, 0), grow=True, **k):
    """A rms and warming in K of each; the damper's last figure is its resistors' heat in W"""
    s, r = map(np.array, zip(*(share(2 * n * f, tol, extra, grow, **k) for n in range(1, K + 1)))); p = abs(harmonics(i, lag)[:, None] * s) ** 2 / 2
    return np.sqrt(p.sum(0)), (p * r).sum(0) / np.array([G] * 2 + [SMALL_G] * 4 + [1])


def ring(**k):
    """The films' resonance: its frequency, the time in which it falls to 37 %, how many times the bridge's current a film takes there, and the volts across C39 after a step of 1 A"""
    f = np.arange(0.9e6, 2.5e6, 4e3); s = np.array([abs(share(x, **k)[0][2:6]).max() for x in f]); j = s.argmax(); h = f[s > s[j] / 2 ** .5]; w = h.max() - h.min()
    t = np.arange(0, 12e-6, 2e-8); q = np.arange(2e3, 40e6, 4e3); z = np.array([share(x, **k)[0][3] / (2j * math.pi * x * SMALL) for x in q])      # C39 against a step of the bridge's current, smoothed over 20 ns
    v = 4e3 * 2 * np.real(np.exp(2j * math.pi * np.outer(t, q)) @ (z * np.exp(-(2 * math.pi * q * 2e-8) ** 2 / 2) / (2j * math.pi * q))); near = (t > 0.1e-6) & (t < 1.5e-6)
    return f[j], 1 / (math.pi * w), s[j], (v[near].max() - v[near].min()) / 2


def pans():
    sys.path.insert(0, HERE)
    import tank_design as t
    from scipy.interpolate import RegularGridInterpolator as grid
    fs, lags = t.FG[:, 0], np.radians(np.arange(30, 91, 5))
    heat = [grid((fs, lags), np.array([[work(1, f, q, tol, ex, True)[1][:2].max() for q in lags] for f in fs])) for tol, ex, _ in SPLITS]
    names = list(t.M.B4.PANS); sets = {n: {k: v[1000 * q:1000 * q + 1000] for k, v in t.SETS["published"].items()} for q, n in enumerate(names)}; sets["simulated"] = t.SETS["simulated"]
    for V in (120, 140):
        for n, d0 in sets.items():
            best = (0,)
            for L in (82, 88, 91):
                k = L / t.L_R1; q = {**d0, "L0": d0["L0"] * k, "rac": d0["rac"] * k, "C": d0["C"] * .35e-6}
                Lq, R = t.F.lr(q, t.FG); lag = np.arctan2(2 * np.pi * t.FG * Lq - 1 / (2 * np.pi * t.FG * q["C"]), R); P, i = t.F.pi_at(q, V, t.FG, t.KP, t.KI)
                ok = (P <= (15 - .17) * V * t.ETA) & (i <= 28) & (np.degrees(lag) >= 30); ff = np.broadcast_to(t.FG, P.shape)
                h = np.max([g(np.stack([ff[ok], lag[ok].clip(lags[0], lags[-1])], 1)) for g in heat], 0) * i[ok] ** 2; m = h.argmax()
                if h[m] > best[0]: best = (h[m], i[ok][m], ff[ok][m] / 1e3, math.degrees(lag[ok][m]))
            print(f"{V} V {n:28s} {best[0]:5.1f} K at {best[1]:.1f} A, {best[2]:.1f} kHz, {best[3]:.1f} degrees")


if __name__ == "__main__":
    if "--pans" in sys.argv: pans(); raise SystemExit
    q = math.radians(60); full = 28 * math.sqrt(1 - 8 / math.pi ** 2 * math.cos(q) ** 2)
    assert abs(math.sqrt((abs(harmonics(28, q)) ** 2).sum() / 2) / full - 1) < .02           # the series against the closed sum
    one, two, both = LP[1, 1], LP[2, 2], LP[1, 2]; now = ring()
    print(f"Copper: C5 and C6 share most of the way to the bridge; then {1e9 * (one - both):.1f} nH more to C5 and {1e9 * (two - both):.1f} to C6. Two resonances:")
    print(f"  {1 / (2 * math.pi * math.sqrt((one + two - 2 * both + 2 * ESL) * C / 2)) / 1e3:.0f} kHz, C5 against C6: weak")
    print(f"  {now[0] / 1e6:.2f} MHz, C5, C6 and the bus copper against the four films: a film takes up to {now[2]:.1f} times what the bridge takes at that frequency. The bridge's harmonics lie 70 to 110 kHz apart, so one is always near")
    low = lambda i, f, l: np.sqrt(sum(abs(harmonics(i, math.radians(l))[n - 1] * share(2 * n * f, )[0][:2]) ** 2 / 2 for n in range(1, K + 1) if 2 * n * f < 8e5)).max()
    print(f"  Cast iron, 28 A: the harder worked of C5 and C6 carries {low(27.9, 43.2e3, 59.1):.1f} A below 0.8 MHz and {work(27.9, 43.2e3, math.radians(59.1))[0][:2].max():.1f} with the second one\n")
    print("C5, C6: the harder worked of the two. Films: the hardest worked of the four. TDK's rule for both: 20 K, in air up to 70 C for C5 and C6, 85 for the films")
    print("   pan, line              coil                     | capacitors                      | C5, C6 | warm by: resistance level / growing above 430 kHz | film  | warms by")
    top = {}
    for n, i, f, lag in POINTS:
        for tol, ex, s in SPLITS:
            (a, h), (b, hg) = (work(i, f * 1e3, math.radians(lag), tol, ex, g) for g in (False, True))
            top[n, s] = a[:2].max(), h[:2].max(), hg[:2].max(), b[2:6].max(), hg[2:6].max()
            print(f"   {n:22s} {i:.1f} A {f:.1f} kHz {lag:.0f} deg | {s:31s} | {top[n, s][0]:5.1f} A | {top[n, s][1]:5.1f} / {top[n, s][2]:4.1f} K {'':35s} | {top[n, s][3]:3.1f} A | {top[n, s][4]:4.1f} K")
    usual = top[POINTS[0][0], SPLITS[0][2]]; most = [max(v[k] for v in top.values()) for k in range(5)]
    ok = usual[2] <= 20 and usual[4] <= 20, AIR + 1.05 ** 2 * most[2] <= 105
    print(f"\n{'PASS' if ok[0] else 'FAIL'} equal capacitors, cast iron, 120 V: C5, C6 {usual[0]:.1f} A, {usual[1]:.0f} to {usual[2]:.0f} K; a film {usual[3]:.1f} A, {usual[4]:.0f} K; 20 allowed")
    print(f"{'PASS' if ok[1] else 'FAIL'} C5, C6, the worst of everything, 29.4 A, air at {AIR:.0f} C: {AIR + 1.05 ** 2 * most[2]:.0f} C inside; 105 is the most the case may have")
    print(f"{'OPEN' if most[2] > 20 else 'PASS'} C5, C6, the worst of everything at 28 A: {most[0]:.1f} A, {most[1]:.0f} to {most[2]:.0f} K against 20. So MAINS-S57.md has a thermocouple on both cases at every step: 20 K over their air, and that air at most {AIR:.0f} C")

    print("\nHow sure. 28 A, lag 60, 36 to 55 kHz in steps of 0.5; where one figure is changed, the others stay")
    fs = np.arange(36e3, 55.1e3, 500); q = math.radians(60)
    def sweep(i=28, **k): a, h = zip(*(work(i, f, q, **k) for f in fs)); return np.array(a), np.array(h)
    hottest = 0
    for name, k in (("as above", {}), ("films with 5 nH", dict(esl=5e-9)), ("films with 12 nH", dict(esl=12e-9)), ("films of twice the resistance", dict(lossy=2)), ("films of two thirds", dict(lossy=.67)), ("C5, C6: resistance level", dict(grow=False))):
        (a, h), g = sweep(**k), ring(**k); film = a[:, 2:6].max(1); hottest = max(hottest, h[:, 2:6].max())
        print(f"   {name:31s} {g[0] / 1e6:.2f} MHz, falls to 37 % in {1e6 * g[1]:.1f} us | film {film.min():.1f} to {film.max():.1f} A, {h[:, 2:6].max(1).min():.0f} to {h[:, 2:6].max():.0f} K | C5, C6 {a[:, :2].max(1).min():.1f} to {a[:, :2].max():.1f} A, up to {h[:, :2].max():.0f} K")
    print("   The frequency is sure to a tenth: it hangs on the copper's shape and on 0.1 uF. The strength is not: TDK prints no resistance above 1 MHz for either type.\n"
          "   A second sum with its own copper model (independent review, 2026-12-29, 4000 draws) has 1.46 to 1.60 MHz, a film at 4.3 A and 17 K in the middle, 5.2 A and 27 K at 95 %, over 20 K in 30 %; 41 K was the worst")
    print(f"OPEN the films: {hottest:.0f} K here and 41 there, against 20. {110 - 41} C of air is then the most, for the 110 C inside that TDK allows. MAINS-S57.md has a thermocouple on each at every step; BENCH-S57.md F2a measures the resonance first")
    step = {i: sweep(i)[1][:, 2:6].max() for i in (17.5, 20, 24, 28)}; print("   by coil current: " + ", ".join(f"{i:g} A {h:.0f} K" for i, h in step.items()))

    print("\nOn the bench, across C39 (BENCH-S57.md F2a). Each switching of the bridge turns its current over: a step of 2.83 x coil A rms x sin(lag)")
    print(f"   after each step: {1e3 * now[3]:.0f} mV crest per amp of the step, at {now[0] / 1e6:.2f} MHz, falling to 37 % in {1e6 * now[1]:.1f} us. At 5 A and 60 degrees: {now[3] * 2 ** 1.5 * 5 * math.sin(q):.1f} V")
    figure, hard = 1e3 * now[3] * (1e6 * now[1]) ** .5, work(28, 43.2e3, math.radians(68))[0][2:6].max()      # a dying wave's rms goes with crest x root of the time it takes to die
    print(f"   Work out: (mV crest per amp of the step) x root of (us to 37 %). As drawn {figure:.0f}, and the hardest worked film then carries {hard:.1f} A at 28 A and 68 degrees; its current goes with this figure.")
    print(f"   {allowed(now[0]):.1f} A warm a film by 20 K: that is {figure * allowed(now[0]) / hard:.0f}. Over 350: fit the damper before going past 17.5 A. Under: go on, and the thermocouples decide")
    print("   At a small current the bridge turns it over more slowly, and the resonance is excited less than here: read it at the most current the step gives")
    print("\nThe damper, not fitted (../power-s59/DAMPER.md): 0.44 uF with 0.33 ohm across C39")
    for name, d in (("30 nH in its wires and parts", (DAMP[0], DAMP[1], 30e-9)), ("50 nH", DAMP), ("80 nH", (DAMP[0], DAMP[1], 80e-9)), ("50 nH, all 10 % and 5 % low", (DAMP[0] * .9, DAMP[1] * .95, 50e-9)), ("50 nH, two resistors open", (DAMP[0], .5, 50e-9))):
        a, h = sweep(29.4, damp=d); print(f"   {name:31s} at 29.4 A: film {a[:, 2:6].max():.1f} A, {h[:, 2:6].max():.0f} K | C5, C6 {a[:, :2].max():.1f} A, {h[:, :2].max():.0f} K | damper {a[:, 6].max():.1f} A, {h[:, 6].max():.1f} W in its resistors")
    w = 6.0 / 6; print(f"   Taken for the parts: 6 W, so {w:.1f} W in each of six resistors of 2 W; Vishay's 75 K/W puts their hottest point {75 * w:.0f} K over the air, 220 C allowed. In both films together at most {a[:, 6].max():.1f} A.\n"
          f"   Down two copper wires, 1.0 mm thick and 30 long, at 75 K: at most {2 * 390 * math.pi * 0.5e-3 ** 2 / 30e-3 * 75:.1f} W go into the board. The rest warms the air over it ({14 * 4.719e-4 * 1000:.1f} l/s) by {6 / (1.09 * 1005 * 14 * 4.719e-4):.1f} K")
    print(f"   it adds to the bus: TRIP-TEST.md's bound goes from 481 to {481 * math.sqrt(1 + DAMP[0] * 1.1 / 22.44e-6):.0f} A at 95 V, of 495")
    pk = DVDT * C
    print(f"\nSingle pulses, 10 % uneven, against {pk:.0f} A each: aluminium pan at START, 210 A: {105 * 1.1 / pk:.2f}; 633 A, nothing stopping it: {316.5 * 1.1 / pk:.2f}")
    print(f"From the mains itself, 132 V: {2 * math.pi * 60 * 132 * C * 1.1:.2f} A at 120 Hz: nothing. The bus swings from 0 to its crest: {132 * 2 ** .5 * 2 / math.pi:.0f} V from mean to zero at 132 V, {140 * 2 ** .5 * 2 / math.pi:.0f} at 140;"
          "\nTDK allows 0.2 x 750 V = 150, from the mean to the crest (its page 13)")
    raise SystemExit(not all(ok))
