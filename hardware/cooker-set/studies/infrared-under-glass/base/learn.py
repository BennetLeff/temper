"""A learned estimator (boosted trees) with each set of signals: what is in the signals at all, whatever the filter. OMP_NUM_THREADS=3 python3 learn.py TRAIN.npz TEST.npz [label]
Trained on simulated cooks, tested on cooks with other seeds. 'other model' trains on the plate pans and tests on the ring pans, and the reverse: a pan world it has never seen."""
import sys, numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor as H
def ema(x, tau):
    y = np.empty_like(x); a = 1 / tau; s = x[0].copy()
    for t in range(len(x)): s = s + a * (x[t] - s); y[t] = s
    return y
def lag(x, k): return np.concatenate([np.repeat(x[:1], k, 0), x[:-k]])
def fill(x):
    x = x.copy()
    for t in range(1, len(x)): x[t] = np.where(np.isfinite(x[t]), x[t], x[t - 1])
    return x
def feats(d):
    T, n = d["ts"].shape; ts = ema(d["ts"].astype(float), 4); p = d["p"].astype(float); r, l = ema(fill(d["coil"][:, :, 0]), 4), ema(fill(d["coil"][:, :, 1]), 4); el = np.repeat(np.arange(T)[:, None], n, 1).astype(float); g = np.random.default_rng(7)
    F = dict(ts=[ts, ts - 25, el, np.repeat(d["ts0"][None], T, 0)] + [ts - lag(ts, k) for k in (15, 45, 120, 300, 900)], p=[ema(p, k) for k in (8, 40, 150, 600, 2000)])
    since = np.zeros((T, n)); c = np.full(n, 999.)
    for t in range(T): c = np.where(d["lifted"][t] > 0, 0, c + 1); since[t] = c
    F["ts"].append(np.minimum(since, 999))
    q = r + .75 * l                                                              # free of gap to first order
    F["r"] = [r] + [r - lag(r, k) for k in (5, 15, 45, 120, 300, 900)]; F["l"] = [l, q] + [l - lag(l, k) for k in (5, 15, 45, 120, 300, 900)] + [q - lag(q, k) for k in (15, 45, 120, 300, 900)]
    a = d["coilA"] + .1 * g.normal(0, 1, n); k = d["coilK"] * (1 + .1 * g.normal(0, 1, n)); rep = lambda v: np.repeat(v[None], T, 0); inv = lambda y, s: 25 + np.expm1(np.clip(y / .375 / s, -.5, 3)) / np.exp(a)
    F["known"] = [rep(a), rep(k), inv(r, 1), inv(l, np.maximum(k, .15)), inv(q, 1 + .75 * k)]; return {k: np.stack(v, -1) for k, v in F.items()}
SETS = {"a glass": ("ts",), "b glass+power": ("ts", "p"), "c glass+power+R": ("ts", "p", "r"), "d glass+power+R+L": ("ts", "p", "r", "l"), "e d, pan known": ("ts", "p", "r", "l", "known"), "f R+L+power, pan known, no glass": ("p", "r", "l", "known")}
def phases(Tm, s):
    T, n = Tm.shape; heat = np.zeros((T, n), bool); hold = heat.copy()
    for i in range(n):
        a = np.flatnonzero(Tm[:, i] > s[i] - 3); a = a[0] if a.size else T; heat[60:a, i] = True; hold[a + 180:, i] = True
    return heat, hold
def fit(d, F, sets, sel):
    X = np.concatenate([F[k] for k in sets], -1); T = len(X); rows = slice(60, T, 15); y = (d["mid"] - (d["ts"] if "ts" in sets else 0)); X, y = X[rows][:, sel].reshape(-1, X.shape[-1]), y[rows][:, sel].ravel(); kw = dict(max_iter=250, learning_rate=.06, max_leaf_nodes=24, min_samples_leaf=150, l2_regularization=1., early_stopping=False)
    return H(loss="absolute_error", **kw).fit(X, y), H(loss="quantile", quantile=.025, **kw).fit(X, y), H(loss="quantile", quantile=.975, **kw).fit(X, y)
def use(M, d, F, sets, step=5):
    X = np.concatenate([F[k] for k in sets], -1)[::step]; b = d["ts"][::step] if "ts" in sets else 0; s = X.shape; y = [m.predict(X.reshape(-1, s[-1])).reshape(s[:2]) + b for m in M]; return y[0], y[1], y[2]
def score(mid, e, lo, hi, mk):
    err = np.abs(e - mid); a = err[mk]; mx = np.array([err[mk[:, i], i].max() for i in range(mk.shape[1]) if mk[:, i].sum() > 12]); w = (hi - lo)[mk] / 2; ins = (mid >= lo) & (mid <= hi)
    return [np.median(a), np.percentile(a, 90), np.percentile(a, 99), np.median(mx), np.percentile(mx, 90), mx.max(), np.median(w), 100 * ins[mk].mean(), 100 * np.mean((a > 10) & (w < 10))]
HEAD = "  |error| K: half under, 90 %, 99 % | worst moment of a cook: middle, 90 %, worst | own +- band, share inside it, share over 10 K wrong with a band under 10"
def main(tr, te, step=5):
    Ftr, Fte = feats(tr), feats(te); mid = te["mid"][::step]; heat, hold = phases(te["mid"], te["set"]); heat, hold = heat[::step], hold[::step]; print(HEAD)
    worlds = [("same kind of pans", None)] + ([("other model", 1)] if len(set(tr["model"])) > 1 else []); out = {}
    for wn, w in worlds:
        for nm, sets in SETS.items():
            if w is None: est = use(fit(tr, Ftr, sets, np.ones(len(tr["set"]), bool)), te, Fte, sets, step)
            else:
                A = [use(fit(tr, Ftr, sets, tr["model"] == m), te, Fte, sets, step) for m in (0, 1)]; est = [np.where(te["model"][None] == 0, A[1][j], A[0][j]) for j in range(3)]
            out[wn, nm] = est[0]
            for hi in (0, 1):
                s = te["high"].astype(int) == hi
                for ph, mk in (("heating", heat), ("holding", hold)):
                    v = score(mid[:, s], *[x[:, s] for x in est], mk[:, s]); print(f"  {wn:18s} {'150-250' if hi else ' 60-95 '} {ph}  {nm:34s} {v[0]:5.1f} {v[1]:5.1f} {v[2]:5.1f} | {v[3]:5.1f} {v[4]:5.1f} {v[5]:5.1f} | {v[6]:5.1f} {v[7]:4.0f} % {v[8]:4.1f} %", flush=True)
    return out
if __name__ == "__main__":
    tr, te = (dict(np.load(f)) for f in sys.argv[1:3]); print(sys.argv[3] if len(sys.argv) > 3 else "", f"trained on {len(tr['set'])} cooks, tested on {len(te['set'])}"); main(tr, te)
