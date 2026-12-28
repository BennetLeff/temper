"""random search for the bank's five settings on seed 5 only. python3 tune.py"""
import numpy as np, json, sys
sys.path.insert(0, "base"); from learn import phases; from irm import Eyes; from bank import play, P0
d = dict(np.load("data/t.npz")); n = d["mid"].shape[1]; o = Eyes(55, n).all(d); lift = d["lifted"] > 0; he, ho = phases(d["mid"], d["set"]); g = np.random.default_rng(9); air = np.full(d["mid"].shape, 45.)
def cost(p, led): e = abs(play(o, "3.4-4.2", o["glass"], air, lift, led, **p)[:, :, 0] - d["mid"]); return [np.median(e[ho]), np.percentile(e[ho], 90), np.median(e[he]), np.percentile(e[he], 90)]
best = {}
for led in (False, True):
    r = []
    for i in range(30): p = dict(P0) if i == 0 else dict(sig=10 ** g.uniform(-.7, .5), tau=10 ** g.uniform(2, 3.7), obs=10 ** g.uniform(-2.5, -.7), hb=g.uniform(4, 12), rough=g.uniform(.1, .5)); c = cost(p, led); r.append((c[0] + .4 * c[1] + .5 * c[2] + .2 * c[3], p, c))
    r.sort(key=lambda x: x[0]); best[str(led)] = r[0][1]; print("LED" if led else "no LED", [(round(x[0], 2), {k: round(float(v), 3) for k, v in x[1].items()}, np.round(x[2], 1).tolist()) for x in r[:3]], flush=True)
json.dump(best, open("bank.json", "w"), indent=1)
