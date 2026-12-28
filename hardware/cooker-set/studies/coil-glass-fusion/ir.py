"""Infrared through the solid glass, 1.5 to 2.6 um, added to the recorded cooks: alone, with the flat sensor, with the zero heat flux head. OMP_NUM_THREADS=1 python3 ir.py
Guesses (G): emissivity of the pan's underside 0.15 to 0.95 per pan, changes by 5 % (one sigma) at a lift and drifts 3 % an hour; the glass itself glows with 3 % of a black body at the
sensor's temperature; stray light and offset equal to 3 K at 60 C for emissivity 0.5; noise 0.5 K there. The spot seen is the pan's middle."""
import numpy as np, learn
lam = np.linspace(1.5e-6, 2.6e-6, 60); W = lambda T: np.trapezoid(1 / (lam ** 5 * (np.exp(.0143878 / (lam * (np.asarray(T, float)[..., None] + 273.15))) - 1)), lam, axis=-1)
tab = np.linspace(-20, 700, 721); lw = np.log(W(tab)); w = lambda T: np.exp(np.interp(T, tab, lw)); inv = lambda s: np.interp(np.log(np.maximum(s, w(5.))), lw, tab)
def add(d, seed):
    g = np.random.default_rng(seed); T, n = d["mid"].shape; e = g.uniform(.15, .95, n); lf = d["lifted"] > 0; ed = np.diff(lf.astype(int), axis=0, prepend=0) < 0; le = np.log(e) + np.cumsum(ed * g.normal(0, .05, (T, n)), 0) + g.normal(0, .03, n) * np.arange(T)[:, None] / 3600
    u = .5 * (w(61.) - w(60.)); s = np.exp(le) * w(d["mid"]) + .03 * w(d["ts"]) + 3 * u * g.normal(0, 1, n) + .5 * u * g.normal(0, 1, (T, n)); s = np.where(lf, np.nan, s); s = learn.ema(learn.fill(s), 2)
    t = inv(s / .5); return np.stack([t, inv(s / .5 - .06 * w(d["ts"]))] + [t - learn.lag(t, k) for k in (5, 15, 45, 120, 300, 900)] + [t - d["ts"], np.log(np.maximum(s, 1e-3 * u) / w(d["ts"]))], -1), e
for lab, a, b in (("flat sensor (seed 101)", "train", "test"), ("zero heat flux head (seed 102)", "train_z", "test_z")):
    tr, te = dict(np.load(f"data/{a}.npz")), dict(np.load(f"data/{b}.npz"))
    if a == "train": tr, te = ({k: (v[:, d["model"] == 0] if v.ndim > 1 else v[d["model"] == 0]) for k, v in d.items()} for d in (tr, te))      # plate pans only, to compare like with like
    A, B = learn.feats(tr), learn.feats(te); A["ir"], _ = add(tr, 31); B["ir"], _ = add(te, 32); mid = te["mid"][::5]; he, ho = learn.phases(te["mid"], te["set"]); print(lab); print(learn.HEAD)
    for nm, sets in (("sensor+power", ("ts", "p")), ("sensor+power+R+L, pan known", ("ts", "p", "r", "l", "known")), ("sensor+power+infrared", ("ts", "p", "ir")), ("all", ("ts", "p", "ir", "r", "l", "known"))) + ((("infrared+power alone", ("p", "ir")),) if a == "train" else ()):
        est = learn.use(learn.fit(tr, A, sets, np.ones(len(tr["set"]), bool)), te, B, sets)
        for hi in (0, 1):
            z = te["high"].astype(int) == hi
            for ph, mk in (("heating", he), ("holding", ho)): v = learn.score(mid[:, z], *[x[:, z] for x in est], mk[::5][:, z]); print(f"  {'150-250' if hi else ' 60-95 '} {ph}  {nm:30s} {v[0]:5.1f} {v[1]:5.1f} {v[2]:5.1f} | {v[3]:5.1f} {v[4]:5.1f} {v[5]:5.1f} | {v[6]:5.1f} {v[7]:4.0f} % {v[8]:4.1f} %", flush=True)
