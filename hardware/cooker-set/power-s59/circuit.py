#!/usr/bin/env python3
"""The new circuit on s59: is every pin on the net it should be, and do the values work? Values are read off the board.
Run with KiCad's Python: circuit.py BOARD [--break]"""
import math, re, sys
from pathlib import Path
import pcbnew
F = {f.GetReference(): f for f in pcbnew.LoadBoard(sys.argv[1]).GetFootprints()}
N = {(r, q.GetNumber()): q.GetNetname() for r, f in F.items() for q in f.Pads()}
V = {r: f.GetValue() for r, f in F.items()}
if "--break" in sys.argv: N["K1", "4"] = "ac_l_in"; V["R149"] = "RC1206FR-071KL"
bad = 0


def check(ok, text):
    global bad
    bad += not ok
    print(("PASS " if ok else "FAIL ") + text)


def pins(text, **want):
    wrong = [f"{r}.{i + 1} is {N.get((r, str(i + 1)))}, not {n}" for r, ns in want.items() for i, n in enumerate(ns.split()) if n != "-" and N.get((r, str(i + 1))) != n]
    check(not wrong, text + ("" if not wrong else ": " + "; ".join(wrong)))


def ohms(v):
    if (m := re.search(r"WAF(\d{3})(\d)T5E$", v)): return float(m[1]) * 10 ** int(m[2])
    m = re.search(r"-(?:07|7W)(\d+)([RK])(\d*)L$", v)
    return float(f"{m[1]}.{m[2 + 1] or 0}") * (1e3 if m[2] == "K" else 1)


pins("soft start: fuse, then K1 bridging F3 and R147", F1="ac_l_in l_sw", F3="l_sw ss_mid", R147="l_f ss_mid", K1="k1_coil n_ls l_sw l_f", R152="v24_raw k1_coil", D10="k1_coil n_ls")
pins("thermal cutoffs feed only the 24 V supply", J3="l_filt tco_l", PS2="tco_l n_filt n_ls v24_raw")
pins("wall sensor", T2="wall_m wall_s1", R148="wall_s1 wall_m", R149="wall_s1 wall_m", R150="wall_s1 wall_sense", R151="wall_m wall_gnd", C180="wall_m wall_gnd", C181="wall_m wall_gnd", J16="wall_sense wall_gnd")
A, B = [f"C{n}" for n in range(201, 209)], [f"C{n}" for n in range(211, 219)]
pins("coil current: leg A, T1, group A, coil, group B, leg B", T1="sw_a coil_feed", J2="coil_out", J5="coil_ret", **{c: "coil_feed coil_out" for c in A}, **{c: "sw_b coil_ret" for c in B})
pins("drain resistors across each group", R22="coil_feed crbleed_1", R23="crbleed_1 coil_out", R24="coil_ret crbleed_3", R25="crbleed_3 sw_b")
pins("line sensor filter at U24", C182="line_zc_raw selv_gnd", U24="- line_zc_raw selv_gnd line_zc v3v3")
pins("filter capacitors to their own earth terminal", C3="l_filt pe_f", C4="n_filt pe_f", J17="pe_f pe_f", J6="pe pe")
fitted = [sum(not F[c].IsDNP() for c in g) for g in (A, B)]
check(fitted == [7, 7], f"{fitted[0]} and {fitted[1]} capacitors fitted, one empty place each")

print("Soft start, 132 V line, bus 18.4 uF + 10 % and 47 uF (assumed) in the 24 V supply")
R, RF, C = 33.0, 0.8 / 0.25, 18.4e-6 * 1.1 + 47e-6       # F3: 800 mV at 0.25 A in its data sheet
worst = (0, 0, 0)
for deg in range(0, 180, 10):
    v = i2t = pk = 0.0
    for k in range(20000):
        i = max(abs(132 * 2 ** .5 * math.sin(377 * k * 5e-6 + math.radians(deg))) - 2 - v, 0) / (R + RF)
        v += i * 5e-6 / C; i2t += i * i * 5e-6; pk = max(pk, i)
    worst = max(worst, (i2t, pk, v))
i2t, pk, v = worst
check(i2t < 0.2 / 3, f"plug-in: {pk:.1f} A peak, {i2t:.3f} A2s through F3 (melts at 0.2), {i2t * R:.1f} J in R147, bus {v:.0f} V after 0.1 s; the 24 V comes up at about 1.5 s")
check((1.25 * 0.25) ** 2 * R < 5, f"relay never closes: F3 can carry 1.25 x 0.25 A for long, so R147 gets at most {(1.25 * .25) ** 2 * R:.1f} W of its 5 W")
check(132 / (R + RF) > 10 * 0.25, f"shorted bus: {132 / (R + RF):.1f} A, {132 / (R + RF) / .25:.0f} times F3's rating")
r = ohms(V["R152"]); hot = lambda c: (234.5 + c) / (234.5 + 23)           # copper; data sheet values are at 23 C
print(f"     a 24 V coil would need {18 * hot(50 + 55):.1f} V at 50 C air after running at 15 A; the supply may give {24 * .95:.1f}")
need = max(9 / c * (c * hot(50 + 75) + r * 1.01) for c in (155 * .9, 155, 155 * 1.1))      # 75 C rise: 60 for this coil's power, 12 to 15 from 15 A in the contact
check(V["K1"] == "HF105F-1/012D-1HSTF" and need < 24 * .95 * .92, f"K1 (12 V, 155 ohm) with R152 {r:.0f} ohm pulls in at {need:.1f} V at worst, coil at 125 C in 50 C air; the supply gives at least {24 * .95:.1f} V")
cold = max(25.2 * c / (c + r) for c in (155 * .9, 155, 155 * 1.1))
check(cold < 15.6, f"most the coil sees, cold and for a short time: {cold:.1f} V of its 15.6 V")
worst = 125                                                # C; its data sheet's curve gives about 125 at 1.14 W and 15 A in 50 C air: 66 K per W
for _ in range(50):
    rc = 155 * 1.1 * hot(worst); watts = (25.2 / (rc + r * .99)) ** 2 * rc; worst = 50 + 66 * watts
check(worst < 155 - 15, f"K1's coil settles at {worst:.0f} C and {watts:.2f} W at worst (25.2 V, + 10 % coil), over its rated 0.93 W but under its 155 C class. Its pins sit on warm copper: measure it")
check(25.2 ** 2 / (155 * .9 + r) ** 2 * r < 2 * .6, f"R152 takes at most {25.2 ** 2 / (155 * .9 + r) ** 2 * r:.1f} W of its 2 W; the two draw {24 / (155 + r) * 1e3:.0f} mA cold")

print("Wall sensor into the controller's J14 (47 k to 3.3 V, 10 k and 100 nF)")
rb = 1 / (1 / ohms(V["R148"]) + 1 / ohms(V["R149"])); idle = 3.3 - 3.3 * 47e3 / (ohms(V["R151"]) + 48e3)


def scale(c):
    """V per amp at the controller's pin: T2 into the burden, then R150, the 47 k pull-up as a load, and 10 k with c; back through C180 and C181."""
    w = 2j * math.pi * 60; zc = 1 / (w * c); node = 1 / (1 / 47e3 + 1 / (10e3 + zc)); mid = 1 / (1 / ohms(V["R151"]) + w * 20e-6)
    return rb / 1000 * abs(node / (rb + 1e3 + mid + node) * zc / (10e3 + zc))


per, g = scale(100e-9), scale(100e-9) / rb * 1000
check(48 < rb < 52, f"burden {rb:.0f} ohm: {per * 1e3:.1f} mV per amp at the input after the filter ({g:.2f} at 60 Hz); {scale(110e-9) * 1e3:.1f} to {scale(90e-9) * 1e3:.1f} with a 10 % capacitor, which the one-point trim takes out")
h = re.search(r"WALL_MV_PER_A\s+([\d.]+)f", (Path(__file__).resolve().parents[3] / "firmware/components/power/include/wall_current.h").read_text())
check(abs(float(h[1]) / per / 1e3 - 1) < .002, f"the firmware divides by {h[1]} mV per amp")
check(idle - 15 * 1.1 * 2 ** .5 * per > .3 and idle + 15 * 1.1 * 2 ** .5 * per < 3.0, f"idle {idle:.2f} V; 16.5 A swings {idle - 16.5 * 2 ** .5 * per:.2f} to {idle + 16.5 * 2 ** .5 * per:.2f} V; it clips at {min(idle, 3.1 - idle) / per:.0f} A peak")
check(idle < 2.5, "unplugged reads 3.3 V, shorted reads 0 V: both far from idle, so firmware can stop on either")

hdr = (Path(__file__).resolve().parents[3] / "firmware/components/power/include/wall_current.h").read_text()
tau = 22e-6 / (1 / 48e3 + 1 / ohms(V["R151"])); low = 3.3 * 1e3 / 48e3                       # C180 and C181 at + 10 % charge through 48 k
settle = tau * math.log((idle - low) / (float(re.search(r"WALL_IDLE_TOL_MV\s+([\d.]+)f", hdr)[1]) / 1e3 - (1.54 - idle)))
wait = int(re.search(r"WALL_SETTLE_US\s+(\d+)u", hdr)[1]) / 1e6
check(2 * settle < wait, f"after switch-on the reading is believable in {settle:.1f} s; the firmware waits up to {wait:.0f} s for it")


def pulse(ctr, line, miller):
    """Width in us of the line sensor's pulse round each zero, at U24's output: LED chain, transistor against R125 and C182, U24 switching at
    1.75 V up and 1.0 V down. ctr: at 1 mA, falling with current ^ 0.6 below it. miller: extra F at the collector (guessed, 0 to 6 nF)."""
    chain = sum(ohms(V[r]) for r in ("R67", "R68", "R69", "R70")); pull = ohms(V["R125"])
    x, v, out, rise, w, dt = 0.0, 0.1, False, 0.0, 0.0, 2e-6
    for n in range(int(3 / 120 / dt)):
        i = max(0.0, (abs(line * 2 ** .5 * math.sin(2 * math.pi * 60 * n * dt)) - 1.05) / chain)
        x += (ctr * i * min(1.0, i / 1e-3) ** .6 - x) * dt / 45e-6
        v = min(3.3, max(0.1, v + ((3.3 - v) / pull - x) * dt / (1e-9 + miller)))
        if not out and v > 1.75: out, rise = True, n * dt
        elif out and v < 1.0: out, w = False, n * dt - rise
    return w * 1e6


W = [pulse(c, l, m) for c in (0.63, 1.25) for l in (100, 140) for m in (0, 6e-9)] + [pulse(0.63 / 2, 100, 0)]   # last: a part worn to half
lim = re.search(r"min_width_us = (\d+), .max_width_us = (\d+)", (Path(__file__).resolve().parents[3] / "firmware/components/power/n21_binding.c").read_text())
check(min(W) > 2 * int(lim[1]) and 2 * max(W) < int(lim[2]), f"line sensor pulse {min(W):.0f} to {max(W):.0f} us at 100 to 140 V, any part of its grade; the firmware takes {lim[1]} to {lim[2]}")
print("Coil circuit at 29.4 A (28 A trip + 5 %), 35 kHz, 132 V line; levels are over the whole line cycle")
f, I, Cg = 35e3, 29.4, 7 * 100e-9; X = 1 / (2 * math.pi * f * Cg); sw = 132 * .45; lag = math.radians(30)
node = math.hypot(math.hypot(sw + I * X * math.sin(lag), I * X * math.cos(lag)), 66)
check(node < 250, f"coil terminals {node:.0f} V rms to the mains side's reference: 8 mm to low voltage is enough, and the board keeps 12.6")
cap = I * X * 2
check(cap < 800 * .6, f"each group {I * X:.0f} V rms, {cap:.0f} V peak at the top of the line; the capacitors are 800 V DC types")
print(f"     coil terminals to each other: up to about {2 * cap + 187:.0f} V peak if everything adds; 8 mm on the board")
check(I / 7 < 5.2, f"{I / 7:.1f} A in each capacitor; the house limit is 5.2 A")
tau = 2 * 470e3 * Cg
check(tau * math.log(cap / 60) < 2, f"after power-off each group falls under 60 V in {tau * math.log(cap / 60):.1f} s; each drain resistor sees {cap / 2:.0f} V peak of its 200 V")
print("FAIL" if bad else "ALL PASS"); sys.exit(bool(bad))
