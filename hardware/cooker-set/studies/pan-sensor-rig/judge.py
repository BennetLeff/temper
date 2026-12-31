#!/usr/bin/env python3
"""Pass or fail from the logged runs and the hand sheets. Plain Python, nothing to install.
python3 judge.py FOLDER       FOLDER holds hand.csv, strips.csv and the runs saved by record.py (*.csv with "# test=" lines on top)
Answers: PASS, FAIL, AGAIN (measured badly or in between: repeat), MISSING. A thing not measured is never a pass.
Exit: 0 stage 1 passed, 1 a fail, 2 something missing or to be repeated."""
import csv, glob, math, os, sys
LIM = dict(spread_ok=2.0, spread_fail=3.0, repeat=0.5, steady_K=0.2, wait_s=900, tail_s=300,      # pans: SPEC 1 wanted, 2 allowed, 3 fails
           step_ok=1.0, step_fail=2.0,                                                           # s, for the thin thermocouple; the two chips add up to 0.8, so 1 here is about 2 on S1, whose limit is 3
           stretch=45., stiff=4., hot_h=14., go_h=24., dirt=3.0, drift=0.5)
HAND = dict(pan_gap_mm=("A", 0, .5, "each pan's middle over a straight edge"), back_mm=("B", .9, 1.1, "cap's height after 20 presses, worst"), back_s=("B", 0, 1, "time to come back"), force_g=("B", 100, 300, "force with the cap level with the plate"),
            push_count=("C", 100, 1e9, "pushes of a pan sideways"), push_load_mm=("C", 0, 1e9, "how far the cap went under the pan, no limit set"), push_off_mm=("C", 0, .3, "cap off its first place afterwards"), push_back_mm=("C", .9, 1.1, "height after 20 presses, after the pushes"), push_back_s=("C", 0, 1, "time to come back then"), push_torn=("C", 0, 0, "ring or glue torn, 0 no 1 yes"), push_drops=("D", 0, 0, "drops in 24 h after the pushes"), leak_drops=("D", 0, 0, "drops in 24 h, new ring"),
            sugar_count=("L", 3, 1e9, "times syrup burnt round the cap"), sugar_back_mm=("L", .9, 1.1, "height after a damp wipe and one press"), sugar_back_s=("L", 0, 1, "time to come back then"), sugar_torn=("L", 0, 0, "ring or glue torn, 0 no 1 yes"), sugar_drops=("L", 0, 0, "drops in 24 h afterwards"),
            wear_count=("J", 1e4, 1e9, "presses"), wear_drops=("J", 0, 0, "drops in 24 h after the presses"), wear_back_mm=("J", .9, 1.1, "height after the presses"))
NAMES = dict(A="Do the owner's pans reach the cap", B="Ring lets the cap come back", C="Ring survives a pan pushed sideways", D="No leak", E="Silicone at 300 C, 24 h", F="Pans read alike, 150 to 250 C", G="Fast enough", H="Burnt dirt on the cap", I="Heat cycles", J="10 000 presses", K="Silicone at 260 C, 1000 h", L="Burnt sugar lets go of the cap")
INFO = ("sugar_free_mm",)                                                                      # height before wiping: told, not judged
STAGE1 = "ABCDEFGL"


def f(x):
    try: v = float(x); return v if math.isfinite(v) else None
    except (TypeError, ValueError): return None
def table(p): return [{(k or "").strip(): (v or "").strip() for k, v in r.items() if isinstance(v, (str, type(None)))} for r in csv.DictReader(l for l in open(p, encoding="utf-8-sig") if l.strip() and not l.startswith("#"))] if os.path.exists(p) else []
def run(p):
    head = {}; rows = []
    for l in open(p, encoding="utf-8-sig"):
        if l.startswith("#"):
            k, _, v = l[1:].partition("="); head[k.strip()] = v.strip()
        elif l[:1].isdigit():
            c = l.strip().split(","); rows.append([f(x) for x in c[:4]])
    return dict(head, file=os.path.basename(p), rows=[r for r in rows if len(r) == 4 and r[0] is not None])


def fit(t, y):
    """mean, slope a second, scatter round the line"""
    n = len(t); a, b = sum(t) / n, sum(y) / n; s = sum((x - a) ** 2 for x in t); m = sum((x - a) * (z - b) for x, z in zip(t, y)) / s if s else 0.; return b, m, math.sqrt(sum((z - b - m * (x - a)) ** 2 for x, z in zip(t, y)) / n)
def steady(r):
    """(ref - cap, ref) over the last 5 minutes, or a reason why not"""
    w = r["rows"]
    if not w or w[-1][0] - w[0][0] < LIM["wait_s"]: return None, "shorter than 15 minutes"
    w = [x for x in w if x[0] >= w[-1][0] - LIM["tail_s"]]; g = [x for x in w if x[1] is not None and x[2] is not None]
    if len(g) < 100 or len(g) < .95 * len(w): return None, "readings missing in the last 5 minutes"
    out = []
    for i in (1, 2):
        b, m, s = fit([x[0] for x in g], [x[i] for x in g])
        if abs(m) * LIM["tail_s"] > LIM["steady_K"] or s > .3: return None, f"not steady: {'cap' if i == 1 else 'ref'} drifts {m * LIM['tail_s']:+.2f} K in 5 minutes, scatter {s:.2f}"
        out.append(b)
    if abs(out[1] - (f(r.get("set")) or 0)) > 15: return None, f"pan at {out[1]:.0f}, wanted {r.get('set')}"
    return (out[1] - out[0], out[1]), ""


def offsets(runs, note):
    """difference of the two thermocouples side by side, before gluing: {heat: ref - cap}"""
    o = {}
    for r in runs:
        v, why = steady(r)
        if v is None: note.append(f"{r['file']}: {why}"); continue
        o[v[1]] = v[0]
    return sorted(o.items())
def at(o, T):
    if T <= o[0][0]: return o[0][1]
    for (a, x), (b, y) in zip(o, o[1:]):
        if T <= b: return x + (y - x) * (T - a) / (b - a)
    return o[-1][1]


def pans(R, o, note):
    if len(o) < 2 or o[-1][0] < 235: return "MISSING", "thermocouples not compared side by side at about 0, 100 and 250"
    if max(abs(x) for _, x in o) > 4: return "FAIL", "the two thermocouples differ by over 4 K: another one"
    D = {}; bad = 0
    for r in R:
        v, why = steady(r)
        if v is None: note.append(f"{r['file']}: {why}"); bad += 1; continue
        D.setdefault(int(round(float(r["set"]))), {}).setdefault(r["sample"], []).append(v[0] - at(o, v[1]))
    if not D: return "MISSING", "no usable run"
    txt, worst, res = [], 0, "PASS"
    for s in (150, 200, 250):
        d = D.get(s, {})
        if len(d) < 4: res = "MISSING" if res != "AGAIN" else res; txt.append(f"{s}: {len(d)} pans of 4"); continue
        m = {p: sum(v) / len(v) for p, v in d.items()}; sp = max(m.values()) - min(m.values()); worst = max(worst, sp); txt.append(f"{s}: {sp:.2f} K apart ({min(m, key=m.get)} {min(m.values()):.2f} low, {max(m, key=m.get)} {max(m.values()):.2f})")
        if s == 250:
            once = [p for p, v in d.items() if len(v) < 2]; far = [p for p, v in d.items() if max(v) - min(v) > LIM["repeat"]]
            if once: res = "MISSING"; txt.append("set down only once: " + ", ".join(once))
            if far: res = "AGAIN"; txt.append("two settings differ by over 0.5: " + ", ".join(far))
            if not any("rough" in p.lower() or "iron" in p.lower() for p in d): res = "MISSING"; txt.append("no rough iron pan (name it iron...)")
            if min(m.values()) < -.8: res = "AGAIN"; txt.append("a cap cannot be hotter than its pan: check the pan's thermocouple")
    if worst > LIM["spread_fail"]: return "FAIL", "; ".join(txt)
    if worst > LIM["spread_ok"] and res == "PASS": res = "AGAIN"; txt.append("between 2 and 3: clean, set down again; still over 2 = fail")
    return res, "; ".join(txt)


def t63(r):
    w = [x for x in r["rows"] if x[1] is not None and x[2] is not None]
    if len(w) < 50: return None, "too few readings"
    T0 = sum(x[1] for x in w[:10]) / 10; k = next((i for i, x in enumerate(w) if x[1] > T0 + 3), None)
    if k is None or k < 5: return None, "no jump, or it was set down before the log began"
    t0 = w[k - 1][0]; Tp = w[k][2]; end = T0 + .632 * (Tp - T0)
    if Tp - T0 < 60: return None, "block not 60 K hotter than the cap"
    j = next((i for i in range(k, len(w)) if w[i][1] >= end), None)
    if j is None: return 99., "never got to 63 %"
    if max(b[0] - a[0] for a, b in zip(w[k - 1:j + 1], w[k:j + 1])) > .4: return None, "readings over 0.4 s apart"
    a, b = w[j - 1], w[j]; return a[0] + (b[0] - a[0]) * (end - a[1]) / (b[1] - a[1]) - t0, ""


def life(rows, oven):
    """[(h, stretch %, longer than new, cracked)], mean of the strips at each time; hours until it is used up (45 % stretch left, 4 times stiffer, or cracked), or None"""
    d = {}
    for r in rows:
        c, h, s, l = (f(r.get(k)) for k in ("oven_C", "hours", "stretch_pct", "long50_mm"))
        if h is None or s is None or not (h == 0 or c == oven): continue
        d.setdefault(h, []).append((s, l, r.get("crack", "") not in ("", "0")))
    if 0 not in d: return None, None, {}
    m = [(h, sum(x[0] for x in v) / len(v), [x[1] for x in v if x[1]], any(x[2] for x in v)) for h, v in sorted(d.items())]; n = {h: len(v) for h, v in d.items()}
    k = lambda r: (sum(m[0][2]) / len(m[0][2])) / (sum(r[2]) / len(r[2])) if m[0][2] and r[2] else 1.
    for a, b in zip(m, m[1:]):
        if k(b) > LIM["stiff"] and not b[3] and b[1] >= LIM["stretch"]: return m, a[0] + (b[0] - a[0]) * math.log(4 / k(a)) / math.log(k(b) / k(a)), n
        if b[1] < LIM["stretch"] or b[3]: return m, a[0] if b[3] else a[0] + (b[0] - a[0]) * math.log(a[1] / 45) / math.log(a[1] / max(b[1], .5)), n
    return m, None, n
def stiffer(m): a, b = m[0][2], m[-1][2]; return (sum(a) / len(a)) / (sum(b) / len(b)) if a and b else None
def worth(h, T, E): return h * math.exp(E * 1e3 / 8.314 * (1 / 533.15 - 1 / (T + 273.15)))


def judge(folder):
    A, note = {}, []; runs = {}
    for p in sorted(glob.glob(os.path.join(folder, "*.csv"))):
        if os.path.basename(p) in ("hand.csv", "strips.csv"): continue
        r = run(p); runs.setdefault(r.get("test", "?"), []).append(r)
        if r.get("test") not in ("match", "pan", "step", "dirt", "push", "cycle", "oven", "ring"): note.append(f"{r['file']}: no '# test=' line, ignored")
    H = table(os.path.join(folder, "hand.csv")); got = {}
    for r in H:
        v = f(r.get("value"))
        if r.get("item") not in HAND and r.get("item") not in INFO: note.append(f"hand.csv: item {r.get('item')} unknown") if r.get("item") else None
        elif v is not None: got.setdefault(r["item"], []).append((v, r.get("sample", "")))
    for q in "ABCDJL":
        items = [k for k, v in HAND.items() if v[0] == q]; miss = [k for k in items if k not in got]; bad = [f"{k} {v:g} ({s or 'no name'}; want {HAND[k][1]:g} to {HAND[k][2]:g})" if HAND[k][2] < 1e8 else f"{k} {v:g}, want {HAND[k][1]:g}" for k in items for v, s in got.get(k, []) if not HAND[k][1] <= v <= HAND[k][2]]
        few = q == "A" and "pan_gap_mm" in got and len(got["pan_gap_mm"]) < 4
        short = [b for b in bad if "_count" in b]; hard = [b for b in bad if "_count" not in b]
        A[q] = ("FAIL", "; ".join(hard)) if hard else ("MISSING", "; ".join(miss + short + (["fewer than 4 pans"] if few else []))) if miss or short or few else ("PASS", "; ".join(f"{k} " + ", ".join(f"{v:g}" for v, _ in got[k]) for k in items))
    s = [v for v, _ in got.get("sugar_free_mm", [])]
    if any(v < .9 for v in s): note.append(f"burnt sugar held the cap down before wiping, {sum(v < .9 for v in s)} of {len(s)} times (lowest {min(s):g}): the sentence for the person is needed")
    n = got.get("sugar_count"); n = n[0][0] if n else 0
    if A["L"][0] == "PASS" and len(got["sugar_back_mm"]) < n: A["L"] = ("MISSING", f"{len(got['sugar_back_mm'])} heights for {n:g} burns: one line each")
    o = offsets(runs.get("match", []), note); A["F"] = pans(runs.get("pan", []), o, note) if runs.get("pan") else ("MISSING", "no pan runs")
    S = []
    for r in runs.get("step", []):
        t, why = t63(r); S.append(t) if t is not None else note.append(f"{r['file']}: {why}")
    A["G"] = ("MISSING", f"{len(S)} good steps of 3") if len(S) < 3 else ("FAIL" if max(S) > LIM["step_fail"] else "AGAIN" if max(S) > LIM["step_ok"] else "PASS", "63 % after " + ", ".join(f"{x:.2f}" for x in S) + " s")
    # dirt: same pan, clean and dirty, at 250
    d = [steady(r)[0] for r in runs.get("dirt", [])]; cl = [steady(r)[0] for r in runs.get("pan", []) if runs.get("dirt") and r.get("sample") == runs["dirt"][0].get("sample") and f(r.get("set")) == f(runs["dirt"][0].get("set"))]; d = [x[0] for x in d if x]; cl = [x[0] for x in cl if x]
    A["H"] = ("MISSING", "no dirty run, or no clean run of the same pan") if not d or not cl else ("PASS" if max(d) - sum(cl) / len(cl) <= LIM["dirt"] else "FAIL", f"dirt makes it read {max(d) - sum(cl) / len(cl):.1f} K lower; 2 to 3 is expected and must be wiped off")
    c = sorted(((r.get("note", ""), steady(r)[0]) for r in runs.get("cycle", [])), key=lambda x: f(x[0]) if f(x[0]) is not None else -1); c = [(f(n), v[0]) for n, v in c if v and f(n) is not None]
    A["I"] = ("MISSING", "write the number of cycles as the note; first and at least 50") if len(c) < 2 or c[0][0] > 1 or c[-1][0] < 50 else ("PASS" if max(abs(v - c[0][1]) for _, v in c) <= LIM["drift"] else "FAIL", f"after {c[-1][0]:.0f} cycles the reading has moved {c[-1][1] - c[0][1]:+.2f} K" + ("" if c[-1][0] >= 1000 else " (the specification wants 1000)"))
    st = table(os.path.join(folder, "strips.csv")); m, t, n = life(st, 300.)
    if not m or len(m) < 2: A["E"] = ("MISSING", "no strips at 300 C, or no new ones (hours 0)")
    else:
        hi = m[-1][0]; k = stiffer(m); thin = [h for h in n if (h == 0 or h >= 14) and n[h] < 3]
        if t is not None and t < LIM["hot_h"]: A["E"] = ("FAIL", f"used up after about {t:.0f} h at 300 ({m[-1][1]:.0f} % stretch, {k or 0:.1f} times stiffer at the end): no published law brings that to 1000 h at 260. Another rubber, or the ceramic post")
        elif t is not None: A["E"] = ("AGAIN", f"used up after about {t:.0f} h at 300: undecided; only ovens at 280 and 260 can tell")
        elif hi < LIM["go_h"]: A["E"] = ("MISSING", f"only {hi:g} h of 24")
        elif thin or k is None: A["E"] = ("MISSING", "3 strips each at 0 and from 14 h on, with the 50 g reading")
        else: A["E"] = ("PASS", f"{m[-1][1]:.0f} % stretch left after {hi:g} h, {k:.1f} times stiffer. Worth between {worth(hi, 300, 70):.0f} and {worth(hi, 300, 268):.0f} h at 260: NOT an approval, only leave to go on")
    m, t, n = life(st, 260.)
    if not m or len(m) < 2: A["K"] = ("MISSING", "only this one approves the ring")
    elif t is not None: A["K"] = ("FAIL", f"used up after about {t:.0f} h: under 45 % stretch, over 4 times stiffer, or cracked")
    elif m[-1][0] < 1000 or n[m[-1][0]] < 3 or n[0] < 3 or stiffer(m) is None: A["K"] = ("MISSING", f"{m[-1][0]:g} h of 1000, {n[m[-1][0]]} strips of 3")
    else: A["K"] = ("PASS", f"{m[-1][1]:.0f} % left after {m[-1][0]:g} h, {stiffer(m):.1f} times stiffer")
    for r in runs.get("ring", []):                                               # T_ref: pan's middle, T_block: its hottest ring. For information
        w = [x for x in r["rows"] if x[2] is not None and x[3] is not None]
        if w: b = max(w, key=lambda x: x[3] - x[2]); note.append(f"{r['file']}: hottest ring at most {b[3] - b[2]:.0f} K over the middle (middle {b[2]:.0f}); the software's model has 39 at 230, 48 at 250. Another coil or flame than ours: for information only")
    s = [A[q][0] for q in STAGE1]; code = 1 if "FAIL" in s else 0 if all(x == "PASS" for x in s) else 2
    return A, note, code


def main():
    if len(sys.argv) != 2 or not os.path.isdir(sys.argv[1]): print(__doc__); return 2
    A, note, code = judge(sys.argv[1])
    for q in "ABCDEFGHIJKL": print(f"{q}  {A[q][0]:8s}{NAMES[q]}: {A[q][1]}")
    for n in note: print("   note:", n)
    print("\nSTAGE 1:", ("PASSED: buy the real glass and build one whole S1", "FAILED: stop, spend nothing more on this design until the failed point is solved", "NOT FINISHED")[code]); print("THE RING:", "approved for 1000 h at 260" if A["K"][0] == "PASS" else "not approved"); return code


if __name__ == "__main__": sys.exit(main())
