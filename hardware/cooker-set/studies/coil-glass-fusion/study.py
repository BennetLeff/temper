"""Same cooks (the loop closed on the TRUE middle temperature, so all see the same pan), several estimates side by side.
python3 study.py SEED N OUT.json [plate|ring]    seeds 1-9 were used while writing the filter; the report's figures use seeds 101 on."""
import sys, json, time, numpy as np
from cooks import *; from ekf import EKF
def known(c, rng, what):
    """What a pan met before would bring: its own temperature slope +-10 %, L against R +-10 %, heat capacity and lag +-20 %"""
    pr = {}; n = len(c); base = EKF(n, np.full(n, 25.)).pr
    if "slope" in what:
        t = []
        for r in rng: t.append((r.coilA, r.coilK))
        t = np.array(t); pr["a"] = (t[:, 0] + what["slope"] * what["rng"].normal(0, 1, n), what["slope"]); pr["kl"] = (t[:, 1] * (1 + .1 * what["rng"].normal(0, 1, n)), .1)
    return pr
def true_slope(R):
    """the slope that a calibration of this pan at rest would find, in the filter's own terms"""
    for C in R.coil:
        d, w, p, C.d = C.d, C.warp, C.pop, 0.
        y = C.raw(225., 40.) - C.raw(25., 40.); kr = .75; C.coilA = np.log(max(np.expm1(max(2 * y[0] / kr, .02)) / 200, 1e-4)); C.coilK = float(np.clip(y[1] / max(y[0], .01), .1, 2.)); C.d = d
def run(seed, n, high, model, T=2700, zhf=None, quiet=1., only=None):
    R = Run(seed, n, high, model, zhf=zhf, quiet=quiet); true_slope(R); g = np.random.default_rng([seed, 99]); m0 = R.step(np.zeros(n)); ts0 = m0["ts"]; pr = known(R.c, R.coil, dict(slope=.10, rng=g)); z = bool(zhf)
    F = {"b: glass+power": EKF(n, ts0, use_r=False, use_l=False, zhf=z), "c: glass+power+R": EKF(n, ts0, use_l=False, zhf=z), "d: glass+power+R+L": EKF(n, ts0, zhf=z),
         "e: d, pan known": EKF(n, ts0, prior=pr, zhf=z), "f: R+L+power, no glass, pan known": EKF(n, ts0, use_ts=False, prior=pr, zhf=z)}
    if only: F = {k: v for k, v in F.items() if k[0] in only}
    Tm = np.zeros((T, n)); Te = np.zeros((T, n)); Th = np.zeros((T, n)); raw = np.zeros((T, n)); E = {k: np.zeros((T, n), np.float32) for k in F}; Sd = {k: np.zeros((T, n), np.float32) for k in F}; Pw = np.zeros((T, n)); integ = np.zeros(n); prev = R.o[:, MID].copy()
    for t in range(T):
        mid = R.o[:, MID]; pct = demand(R.set, mid, mid - prev, integ); prev = mid.copy(); m = R.step(pct)
        for k, f in F.items(): E[k][t] = f.step(m); Sd[k][t] = f.sd
        Tm[t], Te[t], Th[t], raw[t], Pw[t] = R.o[:, MID], R.o[:, EM], R.o[:, HOT], m["ts"], m["p"]
    return R, F, Tm, Te, Th, raw, E, Sd, Pw
def phases(Tm, set_):
    T, n = Tm.shape; heat = np.zeros((T, n), bool); hold = np.zeros((T, n), bool)
    for i in range(n):
        a = np.flatnonzero(Tm[:, i] > set_[i] - 3); a = a[0] if a.size else T; heat[60:a, i] = True; hold[a + 180:, i] = True
    return heat, hold
def stats(err, mask):
    per = [np.abs(err[mask[:, i], i]) for i in range(err.shape[1]) if mask[:, i].sum() > 60]; a = np.concatenate(per); mx = np.array([p.max() for p in per]); mean = np.array([err[mask[:, i], i].mean() for i in range(err.shape[1]) if mask[:, i].sum() > 60])
    return dict(med=float(np.median(a)), p90=float(np.percentile(a, 90)), p99=float(np.percentile(a, 99)), bias=float(mean.mean()), worst_med=float(np.median(mx)), worst90=float(np.percentile(mx, 90)), worst=float(mx.max()), cooks=len(per))
def table(res, kstat, out=None):
    R, F, Tm, Te, Th, raw, E, Sd, Pw = res; heat, hold = phases(Tm, R.set); est = {"raw glass": raw, "a: glass, best fixed correction": 25 + (raw - 25) * kstat, **E}; rows = {}
    for nm, e in est.items():
        for ph, mk in (("heating", heat), ("holding", hold)):
            s = stats(e - Tm, mk)
            if nm in Sd:
                z = np.abs(e - Tm)[mk] / Sd[nm][mk]; bad = np.abs(e - Tm)[mk] > 10; s["in2"] = float(np.mean(z < 2)); s["silent"] = float(np.mean(bad & (Sd[nm][mk] < 5))); s["sd"] = float(np.median(Sd[nm][mk]))
            rows[f"{nm} | {ph}"] = s
    return rows
def show(title, rows):
    print(f"\n{title}\n  {'estimate':38s} phase    | |error| K: half under, 90 %, 99 % | mean   | worst moment of a cook: middle, 90 %, worst | own sigma, true inside 2 sigma, over 10 K wrong with sigma under 5")
    for k, s in rows.items():
        a, b = k.split(" | "); print(f"  {a:38s} {b:8s} | {s['med']:5.1f} {s['p90']:6.1f} {s['p99']:6.1f} | {s['bias']:+6.1f} | {s['worst_med']:5.1f} {s['worst90']:6.1f} {s['worst']:6.1f}" + (f" | {s['sd']:5.1f} {100*s['in2']:4.0f} % {100*s['silent']:5.1f} %" if "sd" in s else ""))
if __name__ == "__main__":
    seed, n, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]; allr = {}
    for model, mn in ((0, "plate"), (1, "ring")):
        if len(sys.argv) > 4 and sys.argv[4] != mn: continue
        for high in (False, True):
            t0 = time.time(); r = run(seed, n, high, model); rows = table(r, 1.09 if not high else 1.10); nm = f"{mn}, setting {'150 to 250' if high else '60 to 95'}"
            show(f"== {nm} C, {n} cooks, seed {seed}", rows); allr[nm] = rows; print(f"  ({time.time()-t0:.0f} s)", flush=True)
    json.dump(allr, open(out, "w"), indent=1)
