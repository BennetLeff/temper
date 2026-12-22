"""Takes signal vias out of solder pads: an open hole drains solder from the joint.
python3 -I vias.py in.srj.json routes.txt out.txt RELAX    (RELAX is the program built from relax.rs)
One via at a time: tries places around its pad, lets relax make room, keeps the nearest place where every gap still holds."""
import json, math, os, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
d = json.load(open(sys.argv[1])); R = [l.split() for l in open(sys.argv[2])]
nets = {}; nid = lambda n: nets.setdefault(n, len(nets) + 1)
L = {"top": 1, "bottom": 2}; O = []
for o in d["obstacles"]:
    c = o["center"]; w, h = o["width"] / 2, o["height"] / 2
    O.append((c["x"] - w, c["y"] - h, c["x"] + w, c["y"] + h, sum(L[l] for l in o["layers"]), o["connectedTo"][0] if o["connectedTo"] else ""))
far = lambda x, y, p: math.hypot(max(p[0] - x, 0, x - p[2]), max(p[1] - y, 0, y - p[3]))
OPEN = 0.2  # hole radius 0.15 plus the mask opening's 0.05 beyond the pad
tmp = tempfile.mkdtemp()


def bad(R): return [(float(f[1]), float(f[2]), f[3], p) for f in R if f[0] == "V" for p in O if p[4] == 1 and p[5] == f[3] and far(float(f[1]), float(f[2]), p) < OPEN]


def moved(R, x, y, net, p, u, w):
    S = [list(f) for f in R]; cx, cy = min(max(u, p[0] + .1), p[2] - .1), min(max(w, p[1] + .1), p[3] - .1); on = far(x, y, p) == 0
    for f in S:
        if f[-1] != net: continue
        if f[0] == "V" and (f[1], f[2]) == (next(g[1] for g in R if g[0] == "V" and g[3] == net and math.hypot(float(g[1]) - x, float(g[2]) - y) < 2e-3), f[2]): f[1], f[2] = f"{u:.4f}", f"{w:.4f}"
        elif f[0] == "T" and (f[5] == "2" or not on):
            for i in (1, 3):
                if math.hypot(float(f[i]) - x, float(f[i + 1]) - y) < 2e-3: f[i], f[i + 1] = f"{u:.4f}", f"{w:.4f}"
    if on: S.append(["T", f"{x:.4f}", f"{y:.4f}", f"{cx:.4f}", f"{cy:.4f}", "1", "0.2", net]); S.append(["T", f"{cx:.4f}", f"{cy:.4f}", f"{u:.4f}", f"{w:.4f}", "1", "0.2", net])
    return S


def attempt(job):
    k, S = job; a, b = f"{tmp}/{k}.in", f"{tmp}/{k}.out"
    with open(a, "w") as f:
        for o in O: f.write(f"O {o[0]} {o[1]} {o[2]} {o[3]} {o[4]} {nid(o[5]) if o[5] else 0}\n")
        for r in S: f.write(" ".join(r[:-1] + [str(nid(r[-1]))]) + "\n")
        for n, i in list(nets.items()): f.write(f"N {i} {n}\n")
    t = subprocess.run([sys.argv[4], a, b, "0.15", "400"], stdout=subprocess.PIPE, text=True).stdout.split("\n")[-2].split()
    return int(t[0]), float(t[3]), [l.split() for l in open(b)]


for o in O: nid(o[5])
for r in R: nid(r[-1])
base = attempt((0, R))[:2]; print("tight spots to start with:", *base)
stuck = set(); todo = bad(R); print(len(todo), "vias open into pads")
with ThreadPoolExecutor(8) as pool:
    while True:
        todo = [t for t in bad(R) if (round(t[0], 1), round(t[1], 1), t[2]) not in stuck]
        if not todo: break
        x, y, net, p = todo[0]; m = 0.32; cand = []
        for i in range(5):
            s = i / 4; X, Y = p[0] + (p[2] - p[0]) * s, p[1] + (p[3] - p[1]) * s
            cand += [(X, p[1] - m), (X, p[3] + m), (p[0] - m, Y), (p[2] + m, Y)]
        cand += [(p[0] - .8, (p[1] + p[3]) / 2), (p[2] + .8, (p[1] + p[3]) / 2), ((p[0] + p[2]) / 2, p[1] - .8), ((p[0] + p[2]) / 2, p[3] + .8)]
        hard = lambda c: min(far(*c, q) for q in O if q[5] != net and math.hypot(q[0] - c[0], q[1] - c[1]) < 12) > 0.3
        cand = sorted({(round(a, 3), round(b, 3)) for a, b in cand if hard((a, b))}, key=lambda c: math.hypot(c[0] - x, c[1] - y)); best = None; before = len(bad(R))
        for i in range(0, len(cand), 8):
            got = [g for a, b, g in pool.map(attempt, [(k, moved(R, x, y, net, p, *c)) for k, c in enumerate(cand[i:i + 8])]) if a <= base[0] and b <= base[1] + 1e-3 and len(bad(g)) < before]
            if got: best = got[0]; break
        print(f"{net} {x:.2f} {y:.2f}:", "moved" if best else "no room"); sys.stdout.flush()
        if best: R = best
        else: stuck.add((round(x, 1), round(y, 1), net))
open(sys.argv[3], "w").write("".join(" ".join(f) + "\n" for f in R)); print(len(bad(R)), "left")
