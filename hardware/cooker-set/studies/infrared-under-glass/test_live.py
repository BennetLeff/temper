"""The closed loop's one-second-at-a-time features must equal the table's. python3 test_live.py"""
import sys, numpy as np
import loop, run as Q; from irm import Eyes
d = dict(np.load("data/t.npz")); n = d["mid"].shape[1]; F, _, o = Q.build(d, 55); T = 1200
for how, S in loop.SETS.items():
    if how.startswith("heated"): continue
    L = loop.Live(n, S, False); X = np.concatenate([F[k] for k in S], -1); w = 0
    for t in range(T): f, _ = L.step(dict(ts=d["ts"][t], p=d["p"][t], lifted=d["lifted"][t] > 0), {k: v[t] for k, v in o.items()}, d["ts0"]); w = max(w, np.nanmax(abs(f - X[t]) / (1 + abs(X[t]))))
    print(f"{how:20s} largest relative difference {w:.1e}"); assert w < 1e-3
