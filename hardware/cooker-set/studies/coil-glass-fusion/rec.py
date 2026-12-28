"""Record cooks once (loop closed on the true middle), then try filters on them. rec(seed, n, high, model) -> dict of arrays"""
import numpy as np
from cooks import *
from study import true_slope, phases, stats
def rec(seed, n, high, model, T=2700, zhf=None, quiet=1., events=True):
    R = Run(seed, n, high, model, zhf=zhf, quiet=quiet, events=events); true_slope(R); m = R.step(np.zeros(n)); D = dict(ts0=m["ts"], set=R.set, c=R.c, coilA=np.array([c.coilA for c in R.coil]), coilK=np.array([c.coilK for c in R.coil]))
    K = "ts coil p lifted mid em hot water bulk flat".split(); A = {k: [] for k in K}; integ = np.zeros(n); prev = R.o[:, MID].copy()
    for t in range(T):
        mid = R.o[:, MID]; pct = demand(R.set, mid, mid - prev, integ); prev = mid.copy(); m = R.step(pct); o = R.o
        for k, v in (("mid", o[:, MID]), ("em", o[:, EM]), ("hot", o[:, HOT]), ("water", o[:, WATER]), ("bulk", o[:, BULK]), ("flat", o[:, FLAT])): A[k].append(v.copy())
        for k in ("ts", "coil", "p", "lifted"): A[k].append(np.array(m[k]))
    D.update({k: np.array(v) for k, v in A.items()}); return D
def play(D, F, every=1):
    T, n = D["ts"].shape; E = np.zeros((T, n), np.float32); S = E.copy()
    for t in range(T): E[t] = F.step(dict(ts=D["ts"][t], coil=D["coil"][t], p=D["p"][t], lifted=D["lifted"][t])); S[t] = F.sd
    return E, S
def score(D, E, S=None):
    he, ho = phases(D["mid"], D["set"]); o = []
    for mk in (he, ho):
        s = stats(E - D["mid"], mk); r = [s["med"], s["p90"], s["p99"], s["bias"], s["worst_med"], s["worst90"], s["worst"]]
        if S is not None: e = np.abs(E - D["mid"])[mk]; sd = S[mk]; r += [np.median(sd), 100 * np.mean(e < 2 * sd), 100 * np.mean((e > 10) & (sd < 5))]
        o.append(r)
    return o
def line(nm, o): return f"{nm:44s} heat " + " ".join(f"{v:5.1f}" for v in o[0]) + " || hold " + " ".join(f"{v:5.1f}" for v in o[1])
