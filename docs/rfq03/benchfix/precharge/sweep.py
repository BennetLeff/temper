#!/usr/bin/env python3
"""Simulate the sweeps, write TSV results and exit non-zero if a limit is missed.

usage: sweep.py [--full] [--rpre OHMS] [--out DIR]
Default is a worst-case subset (under a minute). --full runs the whole grid (tens of minutes).
"""
import argparse
import itertools
import math
import pathlib
import sys

from sim import CBUS, RBLEED, Case, replace, run, run_many, threshold, threshold_corners

# Design values. A limit applies to every delay in K3_DELAYS (K3 main make after K1/K2 main make):
# 55 ms is the bench pass minimum, 72 and 100 ms bracket the data-sheet K4 + K3 times.
RPRE = 680.0
K3_DELAYS = (55e-3, 72e-3, 100e-3)
# Reported, not limited: faster than a healthy K3 can act.
K3_SENSITIVITY = (15e-3, 40e-3)

LINES = (108.0, 120.0, 132.0)
SOURCES = {"stiff": (0.1, 20e-6), "house": (0.3, 100e-6), "long": (0.6, 300e-6), "variac": (1.5, 1e-3)}
CHOKES = (9e-6, 18e-6, 27e-6)
MARGIN = 40.0                                # V between the worst precharged peak and lowest OVP
# Spike when K3 makes: C2 (1 uF) dumps the voltage step into the bus through the harness, for microseconds.
# 60 A is under a quarter of BR1 surge (350 A) and LC1D18 making capacity (300 A), and under any
# unprecharged crest closing.
I_PEAK_MAX = 60.0
F1_MELT, BR1_I2T, BR1_SURGE = 200.5, 510.0, 350.0   # KLDR015.TXP, GBJ2510-F
K4_OPERATE, K4_RELEASE = 96.0, 24.0          # Finder 40.52.8.120.0000, V rms
K4_Z_MIN, K4_Z_NOM = 9000.0, 14.3e3          # DC resistance (lowest possible impedance), 120 V/8.4 mA
HS150_BARE = 45.0                            # W at 25 C with no heatsink; linear to zero at 200 C

ap = argparse.ArgumentParser()
ap.add_argument("--full", action="store_true")
ap.add_argument("--rpre", type=float, default=RPRE)
ap.add_argument("--out", default=str(pathlib.Path(__file__).parent / "results"))
args = ap.parse_args()
R, FULL = args.rpre, args.full
OUT = pathlib.Path(args.out)
OUT.mkdir(parents=True, exist_ok=True)
LOW, HIGH = threshold_corners()
NOM = threshold()
failures, summary = [], []


def say(text):
    print(text, flush=True)


def require(ok, text):
    say(("PASS " if ok else "FAIL ") + text)
    if not ok:
        failures.append(text)


def note(key, value):
    summary.append((key, value))


def table(name, head, rows):
    with open(OUT / name, "w") as fh:
        fh.write("\t".join(head) + "\n")
        for row in rows:
            fh.write("\t".join(f"{v:.6g}" if isinstance(v, float) else str(v) for v in row) + "\n")


say(f"{'full grid' if FULL else 'worst-case subset'}; R1 = {R:g} ohm; OVP trip at bus: nominal {NOM:.2f} V,"
    f" corners {LOW:.2f} .. {HIGH:.2f} V")

# 1. Today's circuit: no precharge.
base = []
if FULL:
    angles = [2.5 * i for i in range(72)]
    for v, (sname, (rs, ls)), lc in itertools.product(LINES, SOURCES.items(), CHOKES):
        base += [("base", sname, Case(vrms=v, angle=a, rs=rs, ls=ls, lchoke=lc)) for a in angles]
    for v, lh in itertools.product(LINES, (0.3e-6, 3e-6)):
        base += [(f"lh{lh * 1e6:g}", "house", Case(vrms=v, angle=a, lh=lh)) for a in angles]
    for v, b in itertools.product(LINES, (1, 2, 3)):
        base += [(f"bounce{b}", "house", Case(vrms=v, angle=a, bounce=b)) for a in angles]
else:
    angles = [60.0 + 5 * i for i in range(13)]
    for v, sname in itertools.product((120.0, 132.0), ("stiff", "house")):
        rs, ls = SOURCES[sname]
        base += [("base", sname, Case(vrms=v, angle=a, rs=rs, ls=ls)) for a in angles]
    base += [(f"lh{lh * 1e6:g}", "house", Case(vrms=132.0, angle=a, lh=lh)) for lh in (0.3e-6, 3e-6) for a in angles]
res = run_many([c for _, _, c in base])
table("direct.tsv", "group source vrms angle rs ls lchoke lh bounce vbus_peak vsense_peak i_contact i2t".split(),
      [(g, s, c.vrms, c.angle, c.rs, c.ls, c.lchoke, c.lh, c.bounce, r["vpk"], r["vsns"], r["ipk"], r["i2t"])
       for (g, s, c), r in zip(base, res)])
if FULL:
    groups = {}
    for (g, s, c), r in zip(base, res):
        groups.setdefault((g, s, c.vrms, c.lchoke), []).append((r["vpk"], r["ipk"]))
    rows = []
    for (g, s, v, lc), pts in groups.items():
        frac = [sum(p[0] > t for p in pts) / len(pts) for t in (LOW, NOM, HIGH)]
        rows.append((g, s, v, lc * 1e6, min(p[0] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts), *frac))
    table("direct-summary.tsv",
          "group source vrms lchoke_uH peak_min peak_max i_max trip_frac_low trip_frac_nom trip_frac_high".split(), rows)
    for v in LINES:
        sel = [r["vpk"] for (g, s, c), r in zip(base, res) if g == "base" and c.vrms == v]
        say(f"  {v:.0f} V: share of closing angles above nominal OVP = {sum(x > NOM for x in sel) / len(sel):.0%}"
            f" (low corner {sum(x > LOW for x in sel) / len(sel):.0%}, high {sum(x > HIGH for x in sel) / len(sel):.0%})")
worst = max(r["vpk"] for r in res)
i2, im = max(r["i2t"] for r in res), max(r["ipk"] for r in res)
say(f"direct closing: {len(res)} runs, peak up to {worst:.1f} V, contact current up to {im:.0f} A, I2t {i2:.2f} A2s")
note("direct_peak_V", worst)
require(worst > NOM, "finding reproduced: direct closing can exceed the OVP threshold")
require(i2 < 0.1 * F1_MELT and i2 < 0.1 * BR1_I2T and im < BR1_SURGE,
        "inrush without precharge (today, or K3 welded / R1 shorted) stays under F1 and BR1 ratings")

# 2. With precharge.
delays = tuple(K3_DELAYS) + tuple(K3_SENSITIVITY)
cases = []
if FULL:
    ang = [5.0 * i for i in range(36)]
    for v, (sname, (rs, ls)), lc, d in itertools.product(LINES, SOURCES.items(), CHOKES, delays):
        cases += [(sname, Case(vrms=v, angle=a, rs=rs, ls=ls, lchoke=lc, rpre=R, k3=d, tstop=d + 25e-3)) for a in ang]
    tol_lines, tol_angles, tol_delays = LINES, ang, K3_DELAYS[:2]
else:
    ang = [15.0 * i for i in range(12)]
    for v, sname, d in itertools.product((108.0, 132.0), ("stiff", "variac"), K3_DELAYS):
        rs, ls = SOURCES[sname]
        cases += [(sname, Case(vrms=v, angle=a, rs=rs, ls=ls, rpre=R, k3=d, tstop=d + 25e-3)) for a in ang]
    tol_lines, tol_angles, tol_delays = (108.0, 132.0), ang, K3_DELAYS[:1]
# resistor and capacitor tolerance, contact bounce, harness, resistor inductance, K4 coil at its lowest impedance
for v, a, d in itertools.product(tol_lines, tol_angles, tol_delays):
    c = Case(vrms=v, angle=a, rpre=R, k3=d, tstop=d + 25e-3)
    cases += [("tol", x) for x in (
        replace(c, rpre=R * 0.95), replace(c, rpre=R * 1.05), replace(c, bounce=2, k3bounce=2),
        replace(c, bounce=3, k3bounce=1), replace(c, lh=3e-6), replace(c, cbus=CBUS * 0.9),
        replace(c, cbus=CBUS * 1.1, rk4=K4_Z_MIN), replace(c, lpre=100e-6), replace(c, rk4=K4_Z_MIN))]
pre = run_many([c for _, c in cases], step=5e-6)
table("precharge.tsv",
      "source vrms angle rs ls lchoke rpre k3_delay bounce cbus rk4 vbus_peak vsense_peak i_peak vbus_at_k3 i_k3 r_joules t29 t95 i2t".split(),
      [(s, c.vrms, c.angle, c.rs, c.ls, c.lchoke, c.rpre, c.k3, c.bounce, c.cbus, c.rk4, r["vpk"], r["vsns"], r["ipk"],
        r.get("vk3", -1.0), r.get("i3", 0.0), r["er"], r.get("t29", -1.0), r.get("t95", -1.0), r["i2t"])
       for (s, c), r in zip(cases, pre)])
say(f"precharged: {len(pre)} runs")
per_delay = []
for d in sorted({c.k3 for _, c in cases}):
    sel = [(c, r) for (_, c), r in zip(cases, pre) if c.k3 == d]
    pk = max(r["vpk"] for _, r in sel)
    ik = max(r["ipk"] for _, r in sel)
    frac = min(r["vk3"] / (c.vrms * math.sqrt(2)) for c, r in sel)
    per_delay.append((d * 1e3, len(sel), pk, ik, frac, max(r["er"] for _, r in sel)))
    say(f"  K3 at {d * 1e3:.0f} ms: peak {pk:.1f} V, peak current {ik:.1f} A, lowest bus/line-peak at K3 make {frac:.3f}")
    note(f"peak_V_k3_{d * 1e3:.0f}ms", pk)
    note(f"peak_A_k3_{d * 1e3:.0f}ms", ik)
    note(f"bus_ratio_k3_{d * 1e3:.0f}ms", frac)
table("delay.tsv", "k3_delay_ms runs vbus_peak i_peak bus_ratio_at_k3 r_joules".split(), per_delay)
lim = [(c, r) for (_, c), r in zip(cases, pre) if c.k3 in K3_DELAYS]
pk, ik = max(r["vpk"] for _, r in lim), max(r["ipk"] for _, r in lim)
names = "/".join(f"{d * 1e3:g}" for d in K3_DELAYS)
require(pk < LOW - MARGIN, f"K3 at {names} ms: peak {pk:.1f} V at least {MARGIN:.0f} V below low-corner OVP {LOW:.1f} V")
require(ik < I_PEAK_MAX, f"K3 at {names} ms: peak current {ik:.1f} A below {I_PEAK_MAX:.0f} A")
i2 = max(r["i2t"] for _, r in lim)
require(i2 < 0.01 * F1_MELT, f"precharged inrush I2t {i2:.3f} A2s under 1 % of F1 melting")
require(max(r["er"] for _, r in lim) < 2.0, "resistor energy per start below 2 J")
t29 = [r.get("t29") for r in pre]
require(all(t is not None and t < 20e-3 for t in t29),
        "BUS_PRESENT threshold (29 V) passed within 20 ms of closing, in every precharged run")

# 3. Charge already on the bus (restart, short line loss with all contacts held): K3 closed, worst angle.
rows = []
fracs = (0.0, 0.3, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 0.98) if FULL else (0.5, 0.8)
for v, frac in itertools.product(LINES if FULL else (132.0,), fracs):
    peaks = [r["vpk"] for r in run_many([Case(vrms=v, angle=a, vbus0=frac * v * math.sqrt(2)) for a in angles])]
    rows.append((v, frac, max(peaks), sum(p > LOW for p in peaks) / len(peaks)))
table("retained.tsv", "vrms vbus0_over_linepeak vbus_peak_max trip_frac_low".split(), rows)
for v, frac, p, t in rows:
    if v == 132.0:
        say(f"  no resistor in circuit, 132 V, bus retained at {frac:.0%} of peak: worst {p:.1f} V")
require(all(p < LOW for v, f, p, t in rows if f >= 0.8), "bypass closed: a bus retaining 80 % or more does not trip")
for gap in (0.05, 0.1, 0.5):
    say(f"  unloaded bus after {gap * 1e3:.0f} ms without line: {math.exp(-gap / (RBLEED * CBUS)):.1%} of peak")

# 4. Fault dissipation (bypass never closes, bus shorted) against the bare HS150 rating.
rows = []
for v in LINES:
    r = run(Case(vrms=v, angle=0, rpre=R, rload=0.01, tstop=100e-3), step=5e-6)
    rows.append((v, r["er"] / 100e-3, v * v / R, v * v / (R * 0.95)))
table("fault.tsv", "vrms sim_W_shorted_bus v2_over_r_W worst_W_r_minus5".split(), rows)
w = max(r[3] for r in rows)
note("fault_W_132V", w)
say(f"shorted bus, bypass open: {w:.1f} W in the resistor at 132 V and R -5 %")
derate = []
for part, bare in (("HS100", 30.0), ("HS150", HS150_BARE), ("HS200", 50.0)):
    for t in (25, 40, 50, 70):
        allowed = bare * (200 - t) / 175
        derate.append((part, t, allowed, w / allowed))
table("derating.tsv", "part ambient_C bare_rating_W fault_W_over_rating".split(), derate)
for part, t, allowed, use in derate:
    if t == 40:
        say(f"  {part} bare at 40 C: {allowed:.1f} W allowed, fault uses {use:.0%}")
require(all(abs(r[1] - r[2]) / r[2] < 0.05 for r in rows), "simulated short-circuit power matches V^2/R")
require(w <= 0.8 * HS150_BARE * 160 / 175, "fault power at most 80 % of the bare HS150 rating at 40 C")
require(w <= HS150_BARE * 130 / 175, "fault power within the bare HS150 rating at 70 C local air")

# 5. K4 sense relay: J13-to-neutral voltage with the bypass open, against what hangs on the bus.
rows = []
loads = (0.01, 10.0, 100.0, 330.0, 1e3, 3e3, 10e3, 0.0) if FULL else (0.01, 10.0, 330.0, 0.0)
for v, load, z in itertools.product(LINES, loads, (K4_Z_MIN, K4_Z_NOM)):
    r = run(Case(vrms=v, angle=40, rpre=R * 1.05 if load == 0 else R * 0.95, rload=load, rk4=z, tstop=120e-3),
            step=5e-6)
    rows.append((v, load if load else "none", z, r["vj13"]))
table("sense.tsv", "vrms bus_load_ohm k4_ohm vj13_rms".split(), rows)
healthy = [x for x in rows if x[1] == "none"]
low = min(x[3] for x in healthy)
note("k4_V_healthy_min", low)
require(low >= K4_OPERATE, f"K4 operates on a healthy unloaded bus from 108 V (lowest {low:.1f} V at J13)")
vmin = 108.0 * K4_OPERATE / min(x[3] for x in healthy if x[0] == 108.0 and x[2] == K4_Z_MIN)
note("k4_min_line_V", vmin)
say(f"  lowest line voltage at which K4 is sure to operate: {vmin:.1f} V")
require(all(x[3] < K4_RELEASE for x in rows if x[1] != "none" and x[1] <= 10),
        "K4 stays out with a shorted bus or a load of 10 ohm or less")
require(all(x[3] < K4_OPERATE for x in rows if x[1] != "none" and x[1] <= 330),
        "K4 cannot operate with 330 ohm or less on the bus")

# 6. NTC alternative: cold 10 ohm, hot 0.2 ohm, no bypass.
rows = []
for name, rn in (("cold", 10.0), ("hot", 0.2)):
    out = run_many([Case(vrms=132.0, angle=a, rpre=rn, lpre=1e-9) for a in angles], step=2e-6)
    rows.append((name, rn, max(r["vpk"] for r in out), max(r["ipk"] for r in out),
                 sum(r["vpk"] > NOM for r in out) / len(out)))
table("ntc.tsv", "state ohm vbus_peak_max i_max trip_frac_nom".split(), rows)
require(rows[1][2] > NOM, f"NTC alternative rejected: a hot NTC reaches {rows[1][2]:.0f} V")

# 7. Time-step check on the worst direct case and the worst precharged case.
i = max(range(len(res)), key=lambda k: res[k]["vpk"])
fine = run(base[i][2], step=0.25e-6)
require(abs(fine["vpk"] - res[i]["vpk"]) < 1.5,
        f"time step, direct: {res[i]['vpk']:.2f} V at 1 us, {fine['vpk']:.2f} V at 0.25 us")
j = max((k for k in range(len(pre)) if cases[k][1].k3 in K3_DELAYS), key=lambda k: pre[k]["vpk"])
fine = run(cases[j][1], step=0.5e-6)
require(abs(fine["vpk"] - pre[j]["vpk"]) < 2.0,
        f"time step, precharged: {pre[j]['vpk']:.2f} V at 5 us, {fine['vpk']:.2f} V at 0.5 us")

table("summary.tsv", "key value".split(), summary)
say(f"{len(failures)} limit(s) failed")
sys.exit(1 if failures else 0)
