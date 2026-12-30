#!/usr/bin/env python3
"""The new circuit on s59: is every pin on the net it should be, and do the values work? Values are read off the board.
Run with KiCad's Python: circuit.py BOARD [--break]"""
import csv, math, re, sys
from pathlib import Path
import pcbnew
F = {f.GetReference(): f for f in pcbnew.LoadBoard(sys.argv[1]).GetFootprints()}
N = {(r, q.GetNumber()): q.GetNetname() for r, f in F.items() for q in f.Pads()}
V = {r: f.GetValue() for r, f in F.items()}
if "--break" in sys.argv: N["K1", "4"] = "ac_l_in"; N["K2", "2"] = "tco_l"; N["W8", "2"] = "sw_a"; V["R149"] = "RC1206FR-071KL"; V["D9"] = "PMEG6030EP,115"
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
    if m: return float(f"{m[1]}.{m[2 + 1] or 0}") * (1e3 if m[2] == "K" else 1)
    m = re.search(r"^AC050*(\d{3})(\d)JAC00$", v)                                 # Vishay: three digits and a power of ten, 8 for 0.01, 9 for 0.1
    return float(m[1]) * 10.0 ** {8: -2, 9: -1}.get(int(m[2]), int(m[2]))


pins("soft start: fuse, then K1 bridging F3 and R147", F1="ac_l_in l_sw", F3="l_sw ss_mid", R147="l_f ss_mid", K1="k1_coil n_ls l_sw l_f", R152="v24_raw k1_coil", D10="k1_coil n_ls")
pins("24 V supply's feed: fuse, resistor, three thermostat plugs, K2, supply, one after the other", F4="l_filt ps_f", R153="ps_f ps_r", J3="tco_1 ps_r", J18="tco_1 tco_2", J19="k2_in tco_2", PS2="tco_l n_filt n_ls v24_raw")
pins("K2: coil from the controller through J16, contact in that feed", K2="k2_12v k2_in tco_l k2_low", D21="k2_12v k2_low")
CHAIN = ["l_filt", "ps_f", "ps_r", "tco_1", "tco_2", "k2_in", "tco_l"]
PARTS = {frozenset(CHAIN[i:i + 2]): r for i, r in enumerate(("F4", "R153", "J3", "J18", "J19", "K2"))}
on = lambda n: {r for (r, _), m in N.items() if m == n and not r.startswith(("TP", "W"))}              # W: copper bars, checked here
bars = [r for r in F if r[0] == "W"]
check(len(bars) == 31 and all(N[r, "1"] == N[r, "2"] and N[r, "1"] and V[r].startswith("HoT-1-") for r in bars), f"{len(bars)} copper bars, each with both its pads on one net")
wrong = [n for a, n, c in zip(CHAIN, CHAIN[1:], CHAIN[2:]) if on(n) != {PARTS[frozenset((a, n))], PARTS[frozenset((n, c))]}] + ([] if on("tco_l") == {"K2", "PS2"} else ["tco_l"])
check(not wrong, "nothing else touches any piece of that feed: whichever of the six opens, or is unplugged, PS2 has no live side" + "".join(" " + n for n in wrong))
other = sorted(on("v24_raw") - {"PS2"})
check(all(r[0] in "CRUDJ" for r in other) and {r for r in other if r[0] in "UDJ"} == {"U26", "U41", "U42"}, f"nothing but PS2 feeds v24_raw: {' '.join(r for r in other if r[0] in 'UDJ')} take from it")
pins("wall sensor", T2="wall_m wall_s1", R148="wall_s1 wall_m", R149="wall_s1 wall_m", R150="wall_s1 wall_sense", R151="wall_m wall_gnd", C180="wall_m wall_gnd", C181="wall_m wall_gnd", J16="wall_sense wall_gnd k2_12v k2_low")
A, B = [f"C{n}" for n in range(201, 209)], [f"C{n}" for n in range(211, 219)]
pins("coil current: leg A, T1, group A, coil, group B, leg B", T1="sw_a coil_feed", J2="coil_out", J5="coil_ret", **{c: "coil_feed coil_out" for c in A}, **{c: "sw_b coil_ret" for c in B})
pins("drain resistors across each group", R22="coil_feed crbleed_1", R23="crbleed_1 coil_out", R24="coil_ret crbleed_3", R25="crbleed_3 sw_b")
pins("coil current's signal: burden, 1 k beside the comparators, clamps, 10 pF", R39="ct_s1 ct_s2", R42="ct_s1 ct_sense_mon", D4="v3v3 ct_sense_mon", D5="ct_sense_mon selv_gnd", C183="ct_sense_mon ct_s2", U12="ct_zc selv_gnd ct_sense_mon ct_s2 v3v3")
pins("line sensor filter at U24", C182="line_zc_raw selv_gnd", U24="- line_zc_raw selv_gnd line_zc v3v3")
pins("filter capacitors to their own earth terminal", C3="l_filt pe_f", C4="n_filt pe_f", J17="pe_f pe_f", J6="pe pe")
pins("one earth tie, and only one", NT1="pe selv_gnd")
check({r for (r, _), m in N.items() if m == "pe"} == {"J6", "NT1"}, "earth reaches the low-voltage ground only through NT1, 8 mm of copper at J6")
fitted = [sum(not F[c].IsDNP() for c in g) for g in (A, B)]
check(fitted == [7, 7], f"{fitted[0]} and {fitted[1]} capacitors fitted, one empty place each")

# The gate network, and the places that are ordered EMPTY. Two gate reviews, 2026-12-30: zapote/power-stage-120v/DECISIONS.md 95.
# A change of the 1 ohm or of the diodes is one line here, ON or OFF.
ON, OFF, HOLD = "PS122WF680JT4E", ("1206W4F100KT5E", "RB058LAM150TR"), "0603WAF1002T5E"               # 68 ohm; 1 ohm and 150 V diode; 10 k
LEGS = (("leg_a", "h", "sw_a", "Q2 R10 R53 D6 R11 C55"), ("leg_a", "l", "leg_ret", "Q3 R12 R54 D7 R13 C56"), ("leg_b", "h", "sw_b", "Q5 R18 R57 D8 R19 C62"), ("leg_b", "l", "leg_ret", "Q6 R20 R58 D9 R21 C63"))
for leg, side, src, refs in LEGS:
    q, on_, off_, d, hold, c = refs.split(); g, o, m = (f"{leg}-{n}_{side}" for n in ("gate", "out", "off"))
    pins(f"gate of {q}", **{q: f"{g} - {src}", on_: f"{o} {g}", off_: f"{m} {o}", d: f"{m} {g}", hold: f"{g} {src}", c: f"{g} {src}"})
    check([V[r] for r in (on_, off_, d, hold)] == [ON, *OFF, HOLD], f"{q}: on through {V[on_]}, off through {V[off_]} and {V[d]}, held by {V[hold]}")
EMPTY = {"C55", "C56", "C62", "C63", "C208", "C218"}
here = Path(sys.argv[1]).resolve().parents[1]
marked = {r for r, f in F.items() if f.IsDNP()}
bom = {r for q in csv.reader((here / "fab/bom-jlcpcb-order.csv").open(newline="")) for r in q[1].split(",")}
cpl = {q["Designator"] for q in csv.DictReader((here / "fab/cpl-jlcpcb-order.csv").open(newline=""))}
drawn = set(re.findall(r'\(dnp yes\).*?"Reference" "([^"]+)"', (Path(sys.argv[1]).with_suffix(".kicad_sch")).read_text(), re.S))
if "--break" in sys.argv: bom.add("C55"); cpl.add("C56"); marked.discard("C62"); drawn.discard("C63")
wrong = [f"{r} {t}" for t, s in (("is in the BOM", EMPTY & bom), ("is in the CPL", EMPTY & cpl), ("is not marked on the board", EMPTY - marked), ("is not marked in the schematic", EMPTY - drawn), ("is marked empty and should be fitted", (marked | drawn) - EMPTY),
                                 ("may still go into KiCad's own BOM", {r for r in EMPTY if not F[r].IsExcludedFromBOM()})) for r in sorted(s)]
check(not wrong, "ordered empty: " + " ".join(sorted(EMPTY, key=lambda r: int(r[1:]))) + "; none in BOM or CPL, all marked on the board and in the schematic" + ("" if not wrong else ": " + "; ".join(wrong)))

BUS = sum({"B32676G1106K": 10e-6, "B32652A0104K000": 100e-9}[V[r]] for r in ("C5", "C6", "C38", "C39", "C40", "C41"))
print(f"Soft start, 132 V line, bus {BUS * 1e6:.1f} uF + 10 % and 47 uF (assumed) in the 24 V supply")
R, RF, C = 33.0, 0.8 / 0.25, BUS * 1.1 + 47e-6           # F3: 800 mV at 0.25 A in its data sheet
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

print("24 V supply's feed: 315 mA slow fuse in F4, R153, three thermostats, K2, PS2")
LOAD = (7.08 + 24 * 24 / (155 + r)) / .85                    # gate supplies at 60 kHz (zapote DECISIONS 65), K1 with R152, PS2's 85 %
rl = ohms(V["R153"]); C2 = 47e-6                             # PS2's input capacitor is not in its data sheet: 47 uF assumed, 38 to 68 tried


def feed(vac, watts, c, start=False):
    """Heat and peak in R153 with a rectifier and capacitor behind it: settled, or the first 100 ms from empty at the worst moment."""
    v, i2, n, pk, dt = (0.0 if start else vac * 1.3), 0.0, 0, 0.0, 1e-5
    for k in range(int((.1 if start else .5) / dt)):
        i = max(0.0, abs(vac * 2 ** .5 * math.cos(377 * k * dt)) - 1.4 - v) / (rl * (.95 if start else 1))
        v += (i - (0 if start else watts / max(v, 40))) * dt / c
        if start or k * dt > .25: i2 += i * i * dt; n += 1; pk = max(pk, i)
    return (i2 if start else i2 / (n * dt)), pk


run = {v: feed(v, LOAD, C2) for v in (100, 120, 132)}
check(rl == 82 and run[100][0] * rl < 5 * .6, f"PS2 takes {LOAD:.1f} W at the most: {run[120][0] ** .5:.2f} A and {run[120][0] * rl:.1f} W in R153 at 120 V, {run[100][0] ** .5:.2f} A and {run[100][0] * rl:.1f} W at 100 V, of its 5 W")
check(run[100][0] ** .5 < .75 * .315, f"the fuse carries {run[100][0] ** .5 / .315 * 100:.0f} % of its rating at worst")
first = [feed(140, 0, c, True) for c in (38e-6, 47e-6, 68e-6)]
check(max(i for i, _ in first) < .975 / 10 and max(q for _, q in first) < 2.55, f"plug-in at 140 V: {max(q for _, q in first):.2f} A peak (the thermostats' limit 2.55), {max(i for i, _ in first):.3f} A2s of the fuse's 0.975, {max(i for i, _ in first) * rl:.1f} J in R153")
short = 120 / (rl + .88)
check(short > 4 * .315 and 140 / rl < 1500, f"PS2 shorted: {short:.1f} A, {short / .315:.1f} times the fuse's rating: open within 5 s by its curve at 4 times. A 500 mA one would take up to 80 s with {short ** 2 * rl:.0f} W in R153")
print("K2, Hongfa HF118F/012: 620 ohm, 12 V coil, pulls in at 8.4 V at 23 C")
lowest = 8.4 * hot(23 + 60)
check(lowest < 12 * .9 - .1, f"with its coil at 83 C it needs {lowest:.1f} V; a 12 V supply 10 % low gives {12 * .9 - .1:.1f} after the switch")
check(12 * 1.1 / (620 * .9) < .05, f"coil at most {12 * 1.1 / (620 * .9) * 1e3:.0f} mA, {(12 * 1.1) ** 2 / (620 * .9):.2f} W; D21 takes that current when it opens")

print("Wall sensor into the controller's J14 (R2: 47 k to 3.3 V, then R94 100 k and C72 10 nF)")
rb = 1 / (1 / ohms(V["R148"]) + 1 / ohms(V["R149"])); idle = 3.3 - 3.3 * 47e3 / (ohms(V["R151"]) + 48e3)


def scale(c):
    """V per amp at the controller's pin: T2 into the burden, then R150, the 47 k pull-up as a load, and 100 k with c; back through C180 and C181."""
    w = 2j * math.pi * 60; zc = 1 / (w * c); node = 1 / (1 / 47e3 + 1 / (100e3 + zc)); mid = 1 / (1 / ohms(V["R151"]) + w * 20e-6)
    return rb / 1000 * abs(node / (rb + 1e3 + mid + node) * zc / (100e3 + zc))


per, g = scale(10e-9), scale(10e-9) / rb * 1000
check(48 < rb < 52, f"burden {rb:.0f} ohm: {per * 1e3:.1f} mV per amp at the input after the filter ({g:.2f} at 60 Hz); {scale(10.5e-9) * 1e3:.1f} to {scale(9.5e-9) * 1e3:.1f} with a 5 % capacitor, which the one-point trim takes out")
h = re.search(r"WALL_MV_PER_A\s+([\d.]+)f", (Path(__file__).resolve().parents[3] / "firmware/components/power/include/wall_current.h").read_text())
check(abs(float(h[1]) / per / 1e3 - 1) < .002, f"the firmware divides by {h[1]} mV per amp")
check(idle - 15 * 1.1 * 2 ** .5 * per > .3 and idle + 15 * 1.1 * 2 ** .5 * per < 3.0, f"idle {idle:.2f} V; 16.5 A swings {idle - 16.5 * 2 ** .5 * per:.2f} to {idle + 16.5 * 2 ** .5 * per:.2f} V; it clips at {min(idle, 3.1 - idle) / per:.0f} A peak")
check(idle < 2.5, "unplugged reads 3.3 V, shorted reads 0 V: both far from idle, so firmware can stop on either")

hdr = (Path(__file__).resolve().parents[3] / "firmware/components/power/include/wall_current.h").read_text()
tau = 22e-6 / (1 / 48e3 + 1 / ohms(V["R151"])); low = 3.3 * 1e3 / 48e3                       # C180 and C181 at + 10 % charge through 48 k
settle = tau * math.log((idle - low) / (float(re.search(r"WALL_IDLE_TOL_MV\s+([\d.]+)f", hdr)[1]) / 1e3 - (1.54 - idle)))
wait = int(re.search(r"WALL_SETTLE_US\s+(\d+)u", hdr)[1]) / 1e6
check(2 * settle < wait, f"after switch-on the reading is believable in {settle:.1f} s; the firmware waits up to {wait:.0f} s for it")


def pulse(ctr, line, miller, up=1.75, down=1.0):
    """Width in us of the line sensor's pulse round each zero, at U24's output: LED chain, transistor against R125 and C182, U24 switching at
    up and down. ctr: at 1 mA, falling with current ^ 0.6 below it. miller: extra F at the collector (guessed, 0 to 6 nF)."""
    chain = sum(ohms(V[r]) for r in ("R67", "R68", "R69", "R70")); pull = ohms(V["R125"])
    x, v, out, rise, w, dt = 0.0, 0.1, False, 0.0, 0.0, 2e-6
    for n in range(int(3 / 120 / dt)):
        i = max(0.0, (abs(line * 2 ** .5 * math.sin(2 * math.pi * 60 * n * dt)) - 1.05) / chain)
        x += (ctr * i * min(1.0, i / 1e-3) ** .6 - x) * dt / 45e-6
        v = min(3.3, max(0.1, v + ((3.3 - v) / pull - x) * dt / (1e-9 + miller)))
        if not out and v > up: out, rise = True, n * dt
        elif out and v < down: out, w = False, n * dt - rise
    return w * 1e6


U24 = ((1.38, .97), (1.84, 1.39))                            # 74LVC1G17GV at 3.3 V, -40 to 125 C: lowest and highest of both levels, widest and narrowest pulse
W = [pulse(c, l, m, *u) for c in (0.63, 1.25) for l in (100, 140) for m in (0, 6e-9) for u in U24] + [pulse(0.63 / 2, 100, 0, *U24[0])]   # last: a part worn to half
lim = re.search(r"min_width_us = (\d+), .max_width_us = (\d+)", (Path(__file__).resolve().parents[3] / "firmware/components/power/n21_binding.c").read_text())
check(min(W) > 2 * int(lim[1]) and 2 * max(W[:-1]) < int(lim[2]) and W[-1] < .6 * int(lim[2]), f"line sensor pulse {min(W):.0f} to {max(W):.0f} us at 100 to 140 V, any part of its grade; the firmware takes {lim[1]} to {lim[2]}. Factors: the narrowest is {min(W) / int(lim[1]):.1f} times the lower limit, 2 wanted; the upper limit is {int(lim[2]) / max(W[:-1]):.1f} times the widest of a new part, 2 wanted, and {int(lim[2]) / W[-1]:.2f} times that of a part worn to half ({W[-1]:.0f} us), 1.67 wanted")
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
