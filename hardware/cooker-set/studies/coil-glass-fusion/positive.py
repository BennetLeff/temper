"""Positive control: how well must the pan be known before the coil helps? OMP_NUM_THREADS=1 python3 positive.py TRAIN TEST LABEL"""
import sys, numpy as np; import learn
tr, te = (dict(np.load(f)) for f in sys.argv[1:3]); print(sys.argv[3]); mid = te["mid"][::5]; he, ho = learn.phases(te["mid"], te["set"]); F0 = learn.feats
def feats(d, sd, g):
    F = F0(d); T, n = d["ts"].shape; a = d["coilA"] + sd * g.normal(0, 1, n); k = d["coilK"] * (1 + sd * g.normal(0, 1, n)); e = learn.ema; r, l = e(learn.fill(d["coil"][:, :, 0]), 4), e(learn.fill(d["coil"][:, :, 1]), 4); rep = lambda v: np.repeat(v[None], T, 0); inv = lambda y, s: 25 + np.expm1(np.clip(y / .375 / s, -.5, 3)) / np.exp(a); q = r + .75 * l
    J = [inv(r, 1), inv(q, 1 + .75 * k)]; F["known"] = np.stack([rep(a), rep(k)] + J + [x - F["ts"][..., 0] for x in J], -1); return F
for sd in (.10, .03, .01):
    g = np.random.default_rng(8); A, B = feats(tr, sd, g), feats(te, sd, g); s = learn.SETS["e d, pan known"]; est = learn.use(learn.fit(tr, A, s, np.ones(len(tr["set"]), bool)), te, B, s)
    for hi in (0, 1):
        z = te["high"].astype(int) == hi
        for ph, mk in (("heating", he), ("holding", ho)): v = learn.score(mid[:, z], *[x[:, z] for x in est], mk[::5][:, z]); print(f"  pan's slope known to {100*sd:3.0f} %  {'150-250' if hi else ' 60-95 '} {ph}: |error| half under {v[0]:.1f}, 90 % {v[1]:.1f}; worst moment, middle cook {v[3]:.1f}, 90 % {v[4]:.1f}; own band {v[6]:.1f}", flush=True)
