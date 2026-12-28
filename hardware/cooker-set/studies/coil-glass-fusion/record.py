"""Record cooks to data/. python3 record.py SEED N OUT.npz [zhf|quiet] : N cooks for each of low/high setting and plate/ring model (zhf: plate only, head with random contact, field heating 0 to 0.3 W, guard error 0.3 K; quiet: no events, no warp, no drift)"""
import sys, numpy as np
from rec import rec
seed, n, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]; z = "rand" if "zhf" in sys.argv else None; Q = "quiet" in sys.argv; D = []
for m in (0,) if z else (0, 1):
    for h in (False, True):
        for k in range(0, n, 100): d = rec(seed + 1000 * (k // 100), min(100, n - k), h, m, zhf=z, quiet=0. if Q else 1., events=not Q); d.update(model=np.full(len(d["set"]), m), high=np.full(len(d["set"]), h)); D.append(d)
K1 = ("ts", "p", "lifted", "mid", "em", "hot"); o = {k: np.concatenate([d[k] for d in D], 1).astype(np.float32) for k in K1}; o["coil"] = np.concatenate([d["coil"] for d in D], 1)
for k in ("ts0", "set", "coilA", "coilK", "model", "high"): o[k] = np.concatenate([d[k] for d in D])
o["gap"] = np.array([c["gap"] for d in D for c in d["c"]]); o["kind"] = np.array([c["kind"] for d in D for c in d["c"]]); np.savez(out, **o)
