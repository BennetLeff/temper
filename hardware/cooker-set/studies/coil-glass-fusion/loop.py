"""Uses (i) and (ii): the loop closed on the estimate instead of the truth. OMP_NUM_THREADS=1 python3 loop.py SEED N"""
import sys, numpy as np
from cooks import *; from rec import true_slope; from kf import CFG, make, KS
from learn import phases
def one(seed, n, high, model, how, zhf=None, T=2700):
    R = Run(seed, n, high, model, zhf=zhf); true_slope(R); m = R.step(np.zeros(n)); d = dict(coilA=np.array([c.coilA for c in R.coil]), coilK=np.array([c.coilK for c in R.coil])); F = make(n, m["ts"], how, CFG[how], d) if how in ("b", "d", "e") else None
    integ = np.zeros(n); prev = R.o[:, MID].copy(); M = np.zeros((T, n)); X = M.copy()
    for t in range(T):
        x = {"true": R.o[:, MID], "zhf": m["ts"]}.get(how) if F is None and how != "fix" else (25 + (m["ts"] - 25) * KS[int(high)] if how == "fix" else F.x[:, 1]); x = x.copy()
        if how in ("zhf", "fix"): x = prev + (x - prev) / 4
        m = R.step(demand(R.set, x, x - prev, integ)); prev = x
        if F is not None: F.step(m)
        M[t] = R.o[:, MID]; X[t] = R.o[:, HOT]
    return M - R.set, X
if __name__ == "__main__":
    seed, n = int(sys.argv[1]), int(sys.argv[2]); print("pan's middle minus the setting. Last 20 min: |error| half under, 90 % | overshoot above the setting in the whole cook: middle, 90 %, worst")
    for high in (False, True):
        for model in (0, 1):
            for how in ("true", "fix", "b", "d", "e") + (("zhf",) if model == 0 else ()):
                e, X = one(seed, n, high, model, how, zhf="rand" if how == "zhf" else None); a = np.abs(e[-1200:]); o = e.max(0); print(f"  {'150-250' if high else '60-95  '} {'ring ' if model else 'plate'} {how:5s} {np.median(a):5.1f} {np.percentile(a,90):5.1f} | {np.median(o):5.1f} {np.percentile(o,90):5.1f} {o.max():5.1f}", flush=True)
