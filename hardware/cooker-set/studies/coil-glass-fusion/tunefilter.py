"""The same random search of the filter's own settings for each set of signals. python3 tunefilter.py TRIALS OUT.json WHICH(b|d|e)   uses data/tune.npz (seed 3) only"""
import sys, json, numpy as np
from ekf import *; import ekf
from learn import phases
def play(d, F):
    T, n = d["ts"].shape; E = np.zeros((T, n), np.float32); S = E.copy()
    for t in range(T): E[t] = F.step(dict(ts=d["ts"][t], coil=d["coil"][t], p=d["p"][t], lifted=d["lifted"][t] > 0)); S[t] = F.sd
    return E, S
def make(n, ts0, which, g, d):
    """g: the filter's settings. which: b glass+power, c +R, d +R+L, e pan known, f no glass, pan known"""
    m = g["mode"]; q = (Q if m == 0 else Q1).copy(); q[:6] *= g["qT"] ** 2; q[6:13] *= g["qh"] ** 2; q[14:19] *= g["qc"] ** 2; be = (BE if m == 0 else BE1).copy(); be[6:13] = np.minimum(be[6:13] * g["bh"], 1); be[14:18] = np.minimum(be[14:18] * g["bc"], 1); r = np.random.default_rng(7)
    pr = {"r0": (0., .002), "z": (0., g["z0"])}
    if which in "ef": pr.update(a=(d["coilA"] + .1 * r.normal(0, 1, n), .1), kl=(d["coilK"] * (1 + .1 * r.normal(0, 1, n)), .1))
    return EKF(n, ts0, use_r=which != "b", use_l=which not in "bc", use_ts=which != "f", prior=pr, q=q, be=be, rt=g["rt"], rr=g["rr"], rl=g["rl"], mode=m)
def sample(r, which):
    lu = lambda a, b: float(np.exp(r.uniform(np.log(a), np.log(b)))); return dict(mode=int(r.random() < .5), qT=lu(.5, 6), qh=lu(.2, 5), qc=lu(.3, 8), bh=lu(.05, 5), bc=lu(.05, 5), z0=lu(.01, .1), rt=lu(.3, 4), rr=lu(.001, .02), rl=lu(.0007, .01))
def cost(d, E, S):
    he, ho = phases(d["mid"], d["set"]); c = 0
    for hi, sc in ((0, 6.), (1, 20.)):
        s = d["high"].astype(int) == hi
        for mk in (he, ho): e = np.abs(E - d["mid"])[:, s][mk[:, s]]; w = S[:, s][mk[:, s]]; c += (np.median(e) * 2 + np.percentile(e, 90) + .3 * np.percentile(e, 99)) / sc + 10 * np.mean((e > 10) & (w < 5))
    return float(c) if np.isfinite(c) else 1e9
if __name__ == "__main__":
    N, out, which = int(sys.argv[1]), sys.argv[2], sys.argv[3]; d = dict(np.load("data/tune.npz")); r = np.random.default_rng([5, ord(which)]); n = len(d["set"]); best = []
    for k in range(N):
        g = sample(r, which); c = cost(d, *play(d, make(n, d["ts0"], which, g, d))); best.append((c, g)); best.sort(key=lambda x: x[0]); print(k, round(c, 2), "best", round(best[0][0], 2), flush=True)
        json.dump(best[:10], open(out, "w"), indent=1)
