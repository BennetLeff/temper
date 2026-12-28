"""Question 4. Estimators on the recorded cooks with infrared through solid glass. python3 run.py [name=value ...] [only=base]   e.g. can=3 led=.3   (GUESS in irm.py)
Training: seeds 211 (flat sensor), 212 (heated head). Test: 301, 302, never used before. Same table and scoring as the coil study (base/learn.py)."""
import sys, json, numpy as np
sys.path.insert(0, "base"); import learn; from learn import ema, lag, fill, phases, score, HEAD
from irm import Eyes, band; from bank import play
arg = dict(a.split("=") for a in sys.argv[1:]); shift = arg.pop("test_only", None); quick = arg.pop("quick", None); tests = arg.pop("test", None); kw = {k: float(v) for k, v in arg.items()}; BK = json.load(open("bank.json"))
def lags(x, K=(5, 15, 45, 120, 300, 900)): return [x - lag(x, k) for k in K]
def base_feats(d):
    T, n = d["ts"].shape; ts = ema(d["ts"].astype(float), 4); p = d["p"].astype(float); el = np.repeat(np.arange(T)[:, None], n, 1).astype(float); since = np.zeros((T, n)); c = np.full(n, 999.)
    for t in range(T): c = np.where(d["lifted"][t] > 0, 0, c + 1); since[t] = c
    return dict(ts=[ts, ts - 25, np.repeat(d["ts0"][None], T, 0)] + lags(ts, (15, 45, 120, 300, 900)), p=[ema(p, k) for k in (8, 40, 150, 600, 2000)] + [el, np.minimum(since, 999)])
def eye_feats(o, nm, gm, e=None):
    """the light as an equivalent black temperature, against the glass, and turned into a pan temperature with the emissivity e (0.5 where unknown)"""
    b = band(nm); s = ema(fill(o[nm]), 3); black = np.interp(s, b.bb, b.T); Tg = [gm + (black - gm) * .15] * 4; e = np.full(s.shape, .5) if e is None else e; t = np.clip(b.invert(s, e, Tg, np.full(s.shape, 45.)), -20, 500); return [black, black - gm, t, t - gm] + lags(black) + lags(t, (15, 45, 300))
def build(d, seed, zhf=False, o=None, **k):
    o = o or Eyes(seed, d["mid"].shape[1], bands=("3.4-4.2", "1.5-2.6"), **k).all(d); lift = d["lifted"] > 0; gp = ema(o["glass"], 4); fl = 25 + (ema(d["ts"].astype(float), 4) - 25) * (1.0 if zhf else 1.09); air = np.full(gp.shape, 45.); F = base_feats(d); F["gp"] = [gp] + lags(gp, (15, 45, 120, 300, 900)); F["led"] = [o["led"]]; F["e"] = [o["e"]]
    a = "3.4-4.2"; F["eye|gp"] = eye_feats(o, a, gp); F["eye|ts"] = eye_feats(o, a, fl); F["eyeL|gp"] = eye_feats(o, a, gp, o["led"]); F["eyeL|ts"] = eye_feats(o, a, fl, o["led"]); F["eyeE|gp"] = eye_feats(o, a, gp, o["e"]); F["nir|gp"] = eye_feats(o, "1.5-2.6", gp); F["nir|ts"] = eye_feats(o, "1.5-2.6", fl); F["eye|none"] = eye_feats(o, a, np.full(gp.shape, 45.))[:1] + lags(eye_feats(o, a, np.full(gp.shape, 45.))[0]); P = {}
    if not zhf:
        for q, nm, g, L in (("bank|gp", a, gp, False), ("bankL|gp", a, gp, True), ("bank|ts", a, fl, False), ("nbank|gp", "1.5-2.6", gp, False)): x = play(o, nm, g, air, lift, L, **BK[str(L)]); P[q] = x; F[q] = [x[:, :, 0], x[:, :, 1], x[:, :, 2]]
    return {k: np.stack(v, -1).astype(np.float32) for k, v in F.items()}, P, o
FLAT = [("flat+power (study's row)", ("ts", "p")), ("glass pyrometer+power, no light from the pan", ("gp", "p")), ("IR 3.4-4.2+power, nothing on the glass", ("eye|none", "p")), ("IR+flat", ("ts", "p", "eye|ts", "bank|ts")), ("IR+glass pyrometer", ("gp", "p", "eye|gp", "bank|gp")), ("IR+glass pyrometer+flat", ("ts", "gp", "p", "eye|gp", "bank|gp")), ("IR+glass pyrometer+LED", ("gp", "p", "eyeL|gp", "led", "bankL|gp")), ("IR+pyrometer+flat+LED", ("ts", "gp", "p", "eyeL|gp", "led", "bankL|gp")), ("same, emissivity known exactly", ("ts", "gp", "p", "eyeE|gp", "e")), ("NIR 1.5-2.6+flat", ("ts", "p", "nir|ts")), ("NIR+pyrometer+flat", ("ts", "gp", "p", "nir|gp", "nbank|gp")), ("both bands+pyrometer+flat+LED", ("ts", "gp", "p", "eyeL|gp", "led", "bankL|gp", "nir|gp", "nbank|gp"))]
HEATED = [("heated head+power (study's row)", ("ts", "p")), ("heated+IR", ("ts", "p", "eye|ts")), ("heated+IR+LED", ("ts", "p", "eyeL|ts", "led"))]
def fit(d, F, sets):                                                                                  # as learn.fit, but the glass pyrometer may stand in for the flat sensor
    X = np.concatenate([F[k] for k in sets], -1); b = F["ts"][..., 0] if "ts" in sets else F["gp"][..., 0] if "gp" in sets else 0; r = slice(60, len(X), 15); kw = dict(max_iter=250, learning_rate=.06, max_leaf_nodes=24, min_samples_leaf=150, l2_regularization=1., early_stopping=False); y = (d["mid"] - b)[r].ravel(); X = X[r].reshape(-1, X.shape[-1])
    return learn.H(loss="absolute_error", **kw).fit(X, y), learn.H(loss="quantile", quantile=.025, **kw).fit(X, y), learn.H(loss="quantile", quantile=.975, **kw).fit(X, y)
def use(M, F, sets, step=5):
    X = np.concatenate([F[k] for k in sets], -1)[::step]; b = F["ts"][::step, :, 0] if "ts" in sets else F["gp"][::step, :, 0] if "gp" in sets else 0; s = X.shape; return [m.predict(X.reshape(-1, s[-1])).reshape(s[:2]) + b for m in M]
def show(d, est, nm, step=5, keep=None):
    mid = d["mid"][::step]; he, ho = phases(d["mid"], d["set"]); c = np.full(mid.shape[1], 99.); ok = np.zeros(d["mid"].shape, bool)
    for t in range(len(ok)): c = np.where(d["lifted"][t] > 0, 0, c + 1); ok[t] = c > 15                       # with the pan on the glass, and not in the first 15 s after it comes back
    for hi in (0, 1):
        z = d["high"].astype(int) == hi
        if keep is not None: z = z & keep
        for ph, mk in (("heating", he), ("holding", ho)): v = score(mid[:, z], *[x[:, z] for x in est], mk[::step][:, z]); print(f"  {'150-250' if hi else ' 60-95 '} {ph}  {nm:46s} {v[0]:5.1f} {v[1]:5.1f} {v[2]:5.1f} | {v[3]:5.1f} {v[4]:5.1f} {v[5]:5.1f} | {v[6]:5.1f} {v[7]:4.0f} % {v[8]:4.1f} % | {on_glass(mid[:, z], est[0][:, z], (mk & ok)[::step][:, z])}", flush=True)
def on_glass(mid, x, mk): e = abs(x - mid); w = np.array([e[mk[:, i], i].max() for i in range(mid.shape[1]) if mk[:, i].sum() > 12]); return f"{np.percentile(e[mk], 90):5.1f} {np.median(w):5.1f} {np.percentile(w, 90):5.1f} {w.max():5.1f}"
if __name__ == "__main__":
    print("guesses changed:", kw or "none", "(only in the test cooks: the estimator was trained on the unchanged ones)" if shift else ""); print(HEAD + " | pan on the glass: 90 % under, worst moment middle, 90 %, worst")
    for zh, a, b, S in ((False, "train", tests or "test", FLAT), (True, "train_z", "test_z", HEATED))[:1 if tests else 2]:
        tr, te = dict(np.load(f"data/{a}.npz")), dict(np.load(f"data/{b}.npz")); A, _, _ = build(tr, 431, zh, **({} if shift else kw)); B, P, o = build(te, 432, zh, **kw); e0 = o["e"][0]
        for q in (P if not quick else ()): show(te, [P[q][::5, :, 0], P[q][::5, :, 0] - 2 * P[q][::5, :, 1], P[q][::5, :, 0] + 2 * P[q][::5, :, 1]], "physics alone: " + q)
        for nm, sets in S:
            if quick and nm not in ("glass pyrometer+power, no light from the pan", "IR+flat", "IR+glass pyrometer", "IR+glass pyrometer+LED", "heated+IR+LED"): continue
            est = use(fit(tr, A, sets), B, sets); show(te, est, nm)
            if not quick and "LED" in nm or nm == "IR+glass pyrometer": show(te, est, "   of these, pans with emissivity under 0.35", keep=e0 < .35)
