"""The loop closed on the estimate: overshoot. python3 loop.py [N=60] ; seed 304 (flat), 305 (heated head), never used elsewhere.
The learned estimators are trained on the recordings and then once more on cooks run on their own estimate (seeds 221, 222), so they know what their own mistakes lead to."""
import sys, numpy as np
NN = int(sys.argv[1]) if len(sys.argv) > 1 and __name__ == "__main__" else 60; sys.argv = sys.argv[:1]
sys.path[:0] = ["base", "base/thermal"]
import record; from record import *; from learn import phases, ema, lag
from irm import Eyes, band; from bank import Bank; import run as Q, json
SETS = {"flat+power": ("ts", "p"), "pyro+power": ("gp", "p"), "IR+pyro+flat+LED": ("ts", "gp", "p", "eyeL|gp", "led", "bankL|gp"), "IR+pyro+flat": ("ts", "gp", "p", "eye|gp", "bank|gp"), "heated+power": ("ts", "p"), "heated+IR+LED": ("ts", "p", "eyeL|ts", "led")}
class Live:
    """run.py's features, one second at a time"""
    def __init__(s, n, sets, zhf): s.n, s.sets, s.z, s.b = n, sets, zhf, {}; s.t = -1; s.e = {}; s.bk = {k: Bank(n, "3.4-4.2", "L" in k, **Q.BK[str("L" in k)]) for k in sets if k.startswith("bank")}; s.since = np.full(n, 999.); s.last = None
    def ema(s, k, x, tau): s.e[k] = x.astype(float).copy() if k not in s.e else s.e[k] + (x - s.e[k]) / tau; return s.e[k]
    def lags(s, k, x, K): h = s.b.setdefault(k, []); h.append(x.copy()); return [x - h[max(s.t - q, 0)] for q in K]
    def step(s, m, o, ts0):
        s.t += 1; lift = m["lifted"]; s.since = np.where(lift, 0, s.since + 1); ts = s.ema("ts", m["ts"], 4); gp = s.ema("gp", o["glass"], 4); fl = 25 + (ts - 25) * (1.0 if s.z else 1.09); F = []
        x = o["3.4-4.2"] if s.last is None else np.where(np.isfinite(o["3.4-4.2"]), o["3.4-4.2"], s.last); s.last = x; S = s.ema("ir", x, 3); b = band("3.4-4.2")
        def eye(tag, g, e): bl = np.interp(S, b.bb, b.T); t = np.clip(b.invert(S, e, [g + (bl - g) * .15] * 4, np.full(s.n, 45.)), -20, 500); return [bl, bl - g, t, t - g] + s.lags(tag + "b", bl, (5, 15, 45, 120, 300, 900)) + s.lags(tag + "t", t, (15, 45, 300))
        for k in s.sets:
            if k == "ts": F += [ts, ts - 25, ts0] + s.lags("ts", ts, (15, 45, 120, 300, 900))
            elif k == "p": F += [s.ema(f"p{q}", m["p"], q) for q in (8, 40, 150, 600, 2000)] + [np.full(s.n, float(s.t)), np.minimum(s.since, 999)]
            elif k == "gp": F += [gp] + s.lags("gp", gp, (15, 45, 120, 300, 900))
            elif k == "led": F += [o["led"]]
            elif k.startswith("eye"): F += eye(k, gp if k.endswith("gp") else fl, o["led"] if "L" in k else np.full(s.n, .5))
            elif k.startswith("bank"): F += list(s.bk[k].step(o["3.4-4.2"], gp, np.full(s.n, 45.), lift, o["led"]).T.copy())
        return np.stack(F, -1).astype(np.float32), (ts if "ts" in s.sets else gp)
def roll(seed, n, high, how, M=None, zhf=False, T=2700, eyes=None, **kw):
    props(seed + high, n); R = Run(seed, n, high, 0, zhf="rand" if zhf else None); E = Eyes(eyes or seed + 9000 + high, n, bands=("3.4-4.2", "1.5-2.6"), **kw); m = R.step(np.zeros(n)); ts0 = m["ts"]; LV = Live(n, SETS[how] if how in SETS else ("bankL|gp",) if how == "physics alone, LED" else ("bank|gp",), zhf); integ = np.zeros(n); prev = None; A = {k: [] for k in ("mid", "g", "ts", "p", "lifted", "x")}; X = []; O = []
    for t in range(T):
        o = E.read(spot(n), glass(n), R.o[:, CAV].copy(), m["lifted"]); O.append(o); F, b0 = LV.step(m, o, ts0)
        raw = R.o[:, MID].copy() if how == "true" else F[:, 0].astype(float) if M is None else M.predict(F) + b0
        x = raw if prev is None or how == "true" else prev + (raw - prev) / 4; r = x - (x if prev is None else prev); prev = x.copy(); m = R.step(demand(R.set, x, r, integ))
        for k, v in (("mid", R.o[:, MID]), ("x", x)): A[k].append(v.copy())
        if t % 15 == 0: X.append(F); A["ts"].append(b0.copy())
    A = {k: np.array(v) for k, v in A.items() if v}; return A["mid"], R.set, np.array(X), A["ts"], A["x"]
def train(how, zhf):
    d = dict(np.load(f"data/{'train_z' if zhf else 'train'}.npz")); F, _, _ = Q.build(d, 431, zhf); S = SETS[how]; X = np.concatenate([F[k] for k in S], -1)[60::15].copy(); y = (d["mid"] - (F["ts"] if "ts" in S else F["gp"])[..., 0])[60::15]; X = X.reshape(-1, X.shape[-1]); y = y.ravel(); kw = dict(max_iter=250, learning_rate=.06, max_leaf_nodes=24, min_samples_leaf=150, l2_regularization=1., early_stopping=False, loss="absolute_error"); M = Q.learn.H(**kw).fit(X, y); del F, d
    for h in (False, True): mid, _, x, b, _ = roll(221 + zhf, 150, h, how, M, zhf); X = np.concatenate([X, x[4:].reshape(-1, x.shape[-1])]); y = np.concatenate([y, (mid[60::15] - b[4:]).ravel()])
    return Q.learn.H(**kw).fit(X, y)
if __name__ == "__main__":
    n = NN; print("pan's middle minus the setting, K. Last 20 min |error|: half under, 90 % | overshoot of the whole cook: middle, 90 %, worst | cooks over by more than 10 K")
    for how in ("true", "physics alone", "physics alone, LED", *SETS):
        z = how.startswith("heated"); M = train(how, z) if how in SETS else None
        for h in (False, True): mid, s, *_ = roll(304 + z, n, h, how, M, z); e = mid - s; a = abs(e[-1200:]); o = e.max(0); print(f"  {'150-250' if h else ' 60-95 '} {how:20s} {np.median(a):5.1f} {np.percentile(a,90):5.1f} | {np.median(o):5.1f} {np.percentile(o,90):5.1f} {o.max():5.1f} | {100*np.mean(o>10):3.0f} %", flush=True)
