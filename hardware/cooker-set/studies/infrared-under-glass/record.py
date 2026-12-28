"""The study's own cooks (base/, copied from the repository, unchanged), recorded again with the glass's temperature through its thickness at the middle.
python3 record.py SEED N OUT.npz [zhf] [warped]   plate pans only: the ring pans have no glass to look through"""
import sys, os, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(H, "base"), os.path.join(H, "base", "thermal")]
from cooks import *; from plant import L; from study import true_slope
import ctypes
L.s_props.argtypes = [ctypes.c_int, ctypes.c_double, ctypes.c_double]; L.s_spot.argtypes = [ctypes.c_int]; L.s_spot.restype = ctypes.c_double; L.s_run2.argtypes = L.s_run.argtypes
Plants.run = lambda s, pct, sec=1.0: (L.s_run2(s.n, np.ascontiguousarray(pct, float), sec, s.o), s.o)[1]
def props(seed, n):          # G: glass 3.8 to 4.2 mm thick, heat capacity +-8 %, unknown to the estimator
    g = np.random.default_rng([seed, 4]); [L.s_props(i, g.uniform(3.8, 4.2), g.uniform(.92, 1.08)) for i in range(n)]
if "warped" in sys.argv:      # pans less flat than any the estimator was trained on: gaps 2.5 times wider, up to 1.5 mm
    import cooks; _draw = cooks.draw
    def draw2(rng, high, model): c = _draw(rng, high, model); c["gap"] = min(2.5 * c["gap"], 1.5); c["a"][4] = c["gap"]; return c
    cooks.draw = draw2
def spot(n): return np.array([L.s_spot(i) for i in range(n)])
def glass(n, j=0): return np.array([[L.s_glass(i, z, j) for i in range(n)] for z in range(4)])
def rec(seed, n, high, zhf=None, T=2700):
    props(seed + high, n); R = Run(seed, n, high, 0, zhf=zhf); m = R.step(np.zeros(n)); D = dict(ts0=m["ts"], set=R.set, kind=np.array([c["kind"] for c in R.c]), gap=np.array([c["gap"] for c in R.c])); K = ("ts", "p", "lifted", "mid", "hot", "cav", "spot", "g"); A = {k: [] for k in K}; integ = np.zeros(n); prev = R.o[:, MID].copy()
    for t in range(T):
        mid = R.o[:, MID]; pct = demand(R.set, mid, mid - prev, integ); prev = mid.copy(); m = R.step(pct)
        for k, v in (("ts", m["ts"]), ("p", m["p"]), ("lifted", m["lifted"]), ("mid", R.o[:, MID]), ("hot", R.o[:, HOT]), ("cav", R.o[:, CAV]), ("spot", spot(n)), ("g", glass(n))): A[k].append(np.array(v, np.float32))
    D.update({k: np.array(v) for k, v in A.items()}); return D
if __name__ == "__main__":
    seed, n, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]; z = "rand" if "zhf" in sys.argv else None; D = []
    for h in (False, True):
        for k in range(0, n, 100): d = rec(seed + 1000 * (k // 100), min(100, n - k), h, z); d["high"] = np.full(len(d["set"]), h); D.append(d)
    o = {k: np.concatenate([d[k] for d in D], {"g": 2}.get(k, 1)) for k in ("ts", "p", "lifted", "mid", "hot", "cav", "spot", "g")}; o.update({k: np.concatenate([d[k] for d in D]) for k in ("ts0", "set", "kind", "gap", "high")}); np.savez(out, **o)
