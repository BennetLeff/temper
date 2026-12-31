#!/usr/bin/env python3
"""Made-up good and bad data for judge.py. python3 selftest.py [--keep DIR]    Every planted fault must be found, and only that one."""
import math, os, random, sys, tempfile
sys.dont_write_bytecode = True
import judge as J
PANS = dict(clad=.51, brushed=.60, enamel=.56, iron_rough=2.08); OFF = lambda T: .3 + .002 * T                 # the cap's thermocouple reads this much lower than the other
def log(d, name, test, sample, set_, cap, ref, n=6000, note="", noise=.05, dt=.2):
    with open(f"{d}/{name}.csv", "w") as g:
        g.write(f"# test={test}\n# sample={sample}\n# set={set_}\n# note={note}\nt_s,T_cap,T_ref,T_block,set,power,stop\n")
        for i in range(n):
            t = i * dt; a, b = cap(t), ref(t); g.write(f"{t:.2f},{'' if a is None else f'{a + random.gauss(0, noise):.3f}'},{b + random.gauss(0, noise):.3f},{b + 2:.3f},{set_},0.40,\n")
def make(d, pans=PANS, tau=.35, hand={}, strips=None, extra=0., drift=0., gap=0, cyc=.1, dirt=2.2, skip=(), swap=None, more="", law=lambda h: .97 ** h):
    random.seed(4); warm = lambda T, t: T - (T - 25) * math.exp(-t / 90)
    for s in (0, 100, 250): log(d, f"match{s}", "match", "both", s, lambda t: s - OFF(s), lambda t: s)
    for p, lo in pans.items():
        for s in (150, 200, 250, 250.0001):
            if (p, round(s)) in skip: continue
            k = 0 if s <= 250 else .15 + extra; low = lo * (s - 25) / 225 + k
            log(d, f"pan_{p}_{s}", "pan", p, round(s), lambda t: None if gap and t > 1100 and t % 1 < gap else warm(s, t) - low - OFF(s) + drift * t / 300, lambda t: warm(s, t) + drift * t / 300)
    for i in range(3): log(d, f"step{i}", "step", "block", 150, lambda t: 25 if t < 10.07 else 25 + 124 * (1 - math.exp(-(t - 10.07) / tau)), lambda t: 150, n=200)
    log(d, "dirt", "dirt", "clad", 250, lambda t: 250 - .51 - dirt - OFF(250), lambda t: 250)
    for n in (0, 25, 50): log(d, f"cycle{n}", "cycle", "clad", 250, lambda t: 250 - .5 - cyc * n / 50 - OFF(250), lambda t: 250, note=str(n))
    if more == "no ice": os.remove(d + "/match0.csv")
    if more == "stopped": open(d + "/pan_clad_250.csv", "a").write("1200.00,20.0,20.0,,0,0.00,BLOCK SENSOR\n")
    H = [("pan_gap_mm", "iron" if more == "one pan" else p, .2) for p in pans] + [("back_mm", "", .98), ("back_s", "", .4), ("force_g", "", 215), ("push_count", "", 100), ("push_off_mm", "", .15), ("push_torn", "", 0), ("push_drops", "", 0), ("leak_drops", "", 0), ("wear_count", "", 10000), ("wear_drops", "", 0), ("wear_back_mm", "", .95)] + [(k, "", v) for k, v in dict(joint_off=0, joint_back_mm=.95, joint_drops=0, pin_short_mm=.1, bead_loose=0, crimp_ohm=.1, crimp_loose=0).items()]
    H += [("sugar_free_mm", "", .95), ("sugar_count", "", 3), ("sugar_back_mm", 1, .97), ("sugar_back_mm", 2, .96), ("sugar_back_mm", 3, .94), ("sugar_back_s", "", .5), ("sugar_torn", "", 0), ("sugar_drops", "", 0)]
    H += [("push_load_mm", "", .4), ("push_back_mm", "", .96), ("push_back_s", "", .5)]
    if hand.get("one_height"): H = [h for h in H if h[:2] not in (("sugar_back_mm", 2), ("sugar_back_mm", 3))]
    open(d + "/hand.csv", "w").write("item,sample,value,when\n" + "".join(f"{a},{b},{hand.get(a, c)},\n" for a, b, c in H if hand.get(a, c) is not None))
    rows = [(300, h, 400 * law(h) * random.gauss(1, .04), 2 * law(h) ** .5, 0) for h in (0, 3, 8, 14, 24) for _ in range(3)] if strips is None else strips
    if swap: rows = [swap.get(i, r) for i, r in enumerate(rows)]
    open(d + "/strips.csv", "w").write("oven_C,hours,stretch_pct,long50_mm,crack,strip\n" + "".join("%g,%g,%s,%s,%s,%s\n" % (*r[:2], *("" if x is None else "%.2f" % x for x in r[2:4]), "" if r[4] is None else "%d" % r[4], r[5] if len(r) > 5 else i + 1) for i, r in enumerate(rows) if r))
def long(half, last=1000): return [(300, h, 400 * .97 ** h, 2 * .97 ** (h / 2), 0) for h in (0, 8, 14, 24) for _ in range(3)] + [(260, h, 400 * .5 ** (h / half), 2 * .5 ** (h / half / 2), 0) for h in (24, 100, 250, 500, 1000) if h <= last for _ in range(3)]
CASES = [("good", {}, 0, dict(A="PASS", B="PASS", C="PASS", D="PASS", E="PASS", F="PASS", G="PASS", H="PASS", I="PASS", J="PASS", K="MISSING", L="PASS")),
    ("rough iron 4.0 low, as with thick copper wires", dict(pans=dict(PANS, iron_rough=4.0)), 1, dict(F="FAIL")), ("rough iron 2.9 low: in between", dict(pans=dict(PANS, iron_rough=2.9)), 2, dict(F="AGAIN")),
    ("second setting 0.9 lower: cocked cap", dict(extra=.9), 2, dict(F="AGAIN")), ("pan still warming 1.5 K in 5 minutes", dict(drift=1.5), 2, dict(F="MISSING")), ("a third of the readings lost", dict(gap=.35), 2, dict(F="MISSING")),
    ("no rough iron pan tried", dict(pans=dict(clad=.5, brushed=.6, enamel=.56, copper=.5)), 2, dict(F="MISSING")), ("only 3 pans at 200", dict(skip=(("enamel", 200),)), 2, dict(F="MISSING")), ("slow, 2.6 s", dict(tau=2.6), 1, dict(G="FAIL")), ("rather slow, 1.4 s", dict(tau=1.4), 2, dict(G="AGAIN")),
    ("cap stays down", dict(hand=dict(back_mm=-.4)), 1, dict(B="FAIL")), ("pan 0.8 hollow", dict(hand=dict(pan_gap_mm=.8)), 1, dict(A="FAIL")), ("one drop", dict(hand=dict(leak_drops=1)), 1, dict(D="FAIL")), ("ring torn by the pushes", dict(hand=dict(push_torn=1)), 1, dict(C="FAIL")), ("cap walked 0.6 off its pin", dict(hand=dict(push_off_mm=.6)), 1, dict(C="FAIL")), ("only 40 pushes", dict(hand=dict(push_count=40)), 2, dict(C="MISSING")),
    ("cap stays down after the pushes", dict(hand=dict(push_back_mm=.3)), 1, dict(C="FAIL")), ("way under load not written", dict(hand=dict(push_load_mm=None)), 2, dict(C="MISSING")),
    ("burnt sugar holds the cap down, wiped and pressed", dict(hand=dict(sugar_free_mm=0, sugar_back_mm=.05)), 1, dict(L="FAIL")), ("back, but in 6 s", dict(hand=dict(sugar_back_s=6)), 1, dict(L="FAIL")), ("sugar tore the ring", dict(hand=dict(sugar_torn=1)), 1, dict(L="FAIL")),
    ("sugar held it until it was wiped", dict(hand=dict(sugar_free_mm=0)), 0, dict(L="PASS")), ("sugar burnt on only once", dict(hand=dict(sugar_count=1)), 2, dict(L="MISSING")), ("three burns, one height", dict(hand=dict(one_height=1)), 2, dict(L="MISSING")), ("sugar test not done", dict(hand=dict(sugar_back_mm=None)), 2, dict(L="MISSING")),
    ("leak sheet left empty", dict(hand=dict(leak_drops=None)), 2, dict(D="MISSING")), ("rubber gone after 9 h at 300", dict(law=lambda h: .78 ** h), 1, dict(E="FAIL")), ("rubber gone after 18 h at 300", dict(law=lambda h: .885 ** h), 2, dict(E="AGAIN")), ("oven stopped at 8 h", dict(strips=[(300, h, 300, 1.8, 0) for h in (0, 3, 8) for _ in range(3)]), 2, dict(E="MISSING")),
    ("rubber keeps its stretch but is 5 times stiffer", dict(strips=[(300, h, 380 - 4 * h, 2 if h < 1 else .4, 0) for h in (0, 8, 14, 24) for _ in range(3)]), 1, dict(E="FAIL")), ("crack after 8 h", dict(strips=[(300, h, 300, 1.8, h >= 8) for h in (0, 3, 8, 14, 24) for _ in range(3)]), 1, dict(E="FAIL")),
    ("cement cracks in the cycles", dict(cyc=1.2), 1, dict(I="FAIL")), ("dirt costs 5 K", dict(dirt=5), 1, dict(H="FAIL")),
    ("1000 h at 260, rubber halves in 500", dict(strips=long(500)), 0, dict(K="PASS")), ("1000 h at 260, rubber halves in 250", dict(strips=long(250)), 1, dict(K="FAIL")), ("stopped at 500 h, all well", dict(strips=long(500, 500)), 0, dict(K="MISSING")),
    # long(500): lines 0 to 11 from 300 C, then three each at 24, 100, 250, 500, 1000 h
    ("one strip of three at 1000 h ruined, two like new", dict(strips=long(500), swap={26: (260, 1000, 10, .01, 0)}), 1, dict(K="FAIL")), ("one stiff strip, stretch well", dict(strips=long(500), swap={26: (260, 1000, 175, .4, 0)}), 1, dict(K="FAIL")), ("one bad strip at 250 h, all well later", dict(strips=long(500), swap={19: (260, 250, 30, 1.7, 0)}), 1, dict(K="FAIL")),
    ("cracked at 500 h, stretch not measured", dict(strips=long(500), swap={23: (260, 500, None, None, 1)}), 1, dict(K="FAIL")), ("cracked at 100 h, nothing later", dict(strips=long(500, 24) + [(260, 100, None, None, 1)]), 1, dict(K="FAIL")), ("cracked in the 300 oven, not measured", dict(strips=long(500), swap={3: (300, 8, None, None, 1)}), 1, dict(E="FAIL", K="PASS")),
    ("not cracked, stretch not measured", dict(strips=long(500), swap={26: (260, 1000, None, 1, 0)}), 0, dict(K="MISSING")), ("crack column left empty", dict(strips=long(500), swap={26: (260, 1000, 100, 1, None)}), 0, dict(K="MISSING")),
    ("no strips between 0 and 1000 h", dict(strips=long(500), swap={i: None for i in range(12, 24)}), 0, dict(K="MISSING")), ("only two at 250 h", dict(strips=long(500), swap={19: None}), 0, dict(K="MISSING")), ("the same strip written three times", dict(strips=long(500), swap={i: (260, 1000, 100, 1, 0, "x") for i in (24, 25, 26)}), 0, dict(K="MISSING")),
    ("one joint off", dict(strips=long(500), hand=dict(joint_off=1)), 1, dict(K="FAIL")), ("joints not tested", dict(strips=long(500), hand=dict(joint_drops=None)), 0, dict(K="MISSING")),
    ("no ice water comparison", dict(more="no ice"), 2, dict(F="MISSING")), ("one pan written four times", dict(more="one pan"), 2, dict(A="MISSING")), ("block's thermocouple broke at the end of a run", dict(more="stopped"), 2, dict(F="MISSING"))]
wrong = 0; good = CASES[0][3]
for name, kw, code, want in CASES:
    with tempfile.TemporaryDirectory() as d:
        make(d, **kw); A, note, c = J.judge(d); exp = dict(good, **want); w = {q: (A[q][0], exp[q]) for q in exp if A[q][0] != exp[q]}
        if "no rough" in name or "readings lost" in name or "still warming" in name or "broke at the end" in name: w.pop("H", None)                     # the dirty run is compared with the clean one, which is unusable there
        if ("until it was wiped" in name) != any("held the cap down before wiping" in x for x in note) and "wiped and pressed" not in name: w["note"] = "sugar note"
        bad = bool(w) or c != code; wrong += bad; print(("WRONG " if bad else "ok    ") + f"{name}: " + "; ".join(f"{q} {A[q][0]}: {A[q][1][:120]}" for q in want if len(want) < 5), w or "", "" if c == code else f"exit {c}, want {code}")
with tempfile.TemporaryDirectory() as d: _, _, c = J.judge(d); wrong += c != 2; print("ok     empty folder is not a pass" if c == 2 else "WRONG empty folder")
if len(sys.argv) == 3 and sys.argv[1] == "--keep": os.makedirs(sys.argv[2], exist_ok=True); make(sys.argv[2])
print(f"{len(CASES) + 1} cases, {wrong} wrong"); sys.exit(bool(wrong))
