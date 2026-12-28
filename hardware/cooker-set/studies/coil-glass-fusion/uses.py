"""Uses (iii) and (iv): the coil as an alarm. python3 uses.py TEST.npz"""
import sys, numpy as np
from learn import ema, lag, fill, phases
d = dict(np.load(sys.argv[1])); T, n = d["ts"].shape; r, l = ema(fill(d["coil"][:, :, 0]), 3), ema(fill(d["coil"][:, :, 1]), 3); q = r + .75 * l; el = np.arange(T)
hot = d["em"].astype(float); s = .375 * 1.41 * np.exp(d["coilA"]); per = s[None] / (1 + np.exp(d["coilA"])[None] * np.clip(hot - 25, 0, None))   # true slope of q per K at the present temperature
kind = d["kind"]; ok = np.ones((T, n), bool); ok[:40] = False
for i in range(n):
    for t in np.flatnonzero(d["lifted"][:, i]): ok[t:t + 30, i] = False
print("(iii) rise of the coil signal over a window, against what the ring really did. Largest false rise of each 45 min cook, as K of ring; windows touching a lift left out.")
sr = .375 * np.exp(d["coilA"]) / (1 + np.exp(d["coilA"])[None] * np.clip(hot - 25, 0, None)); sl = sr * np.maximum(d["coilK"], .1); oil0 = np.isin(np.arange(n), np.arange(n))
def okw(W): return ok & (lag(ok.astype(float), W) > 0)
for W in (5, 10, 20):
    dT = hot - lag(hot, W); a = (r - lag(r, W)) / sr; b = (l - lag(l, W)) / sl; g = okw(W)
    for nm, x in (("R alone", a), ("R and L must both rise", np.minimum(a, b))):
        m = np.where(g, x - dT, 0).max(0); top = np.where(g, dT, 0).max(0) / W; print(f"  window {W:2d} s, {nm:23s}: " + "; ".join(f"{k} middle cook {np.median(m[kind==k]):.0f} K, 90 % {np.percentile(m[kind==k],90):.0f}, 98 % {np.percentile(m[kind==k],98):.0f} (= {np.percentile(m[kind==k],98)/W:.1f} K/s; honest heating up to {np.percentile(top[kind==k],90):.1f})" for k in ("clad", "stainless", "iron", "steel")))
print("(iv) sprung sensor against the coil: the slope is learned during the heat-up from the sprung sensor itself, then watched. Difference in K, healthy sensor (true middle, 1 s late)")
sp = ema(d["mid"].astype(float), 1.5); res = np.full((T, n), np.nan); lrn = []
for i in range(n):
    a = np.flatnonzero(sp[:, i] > d["set"][i] - 3); a = a[0] if a.size else T; 
    if a > T - 400 or a < 60: continue
    x = np.log1p(np.exp(-6.3) * (sp[20:a, i] - 25)); g = ok[20:a, i] | (el[20:a] < 40); A = np.c_[x, np.ones(len(x))][g]; b, c = np.linalg.lstsq(A, q[20:a, i][g], rcond=None)[0]
    if b < .02: b = .02
    lrn.append(b); inv = 25 + np.expm1(np.clip((q[:, i] - c) / b, -1, 2.5)) / np.exp(-6.3); base = np.median((inv - sp[:, i])[a + 60:a + 180]); res[a + 180:, i] = (inv - sp[:, i] - base)[a + 180:]
use = np.isfinite(res).any(0); res = np.where(ok, res, np.nan)
for hi in (0, 1):
    s_ = use & (d["high"].astype(int) == hi); m = np.nanmax(np.abs(res[:, s_]), 0); print(f"  setting {'150-250' if hi else '60-95'} ({s_.sum()} cooks): largest false difference in a cook: middle {np.median(m):.0f} K, 90 % {np.percentile(m,90):.0f}, 99 % {np.percentile(m,99):.0f}; typical at any moment {np.nanmedian(np.abs(res[:, s_])):.1f} K")
# frozen or half-rate sensor during heat-up: coil rise expected from the sprung sensor's reported rise with the least slope a pan can have
print("  during heat-up, sprung sensor frozen at 40 C while the pan goes on: time and ring temperature when the coil shows a rise above the 98 % false rise in 60 s")
f60 = q - lag(q, 60) - per * (hot - lag(hot, 60)); th = np.percentile(np.where(okw(60), f60, -1).max(0), 98); o = []
for i in range(n):
    t0 = np.flatnonzero(sp[:, i] > 40); t0 = t0[0] if t0.size else T
    b = np.flatnonzero((q[t0:, i] - q[t0, i]) > th); o.append((b[0] if b.size and t0 < T else np.nan, hot[t0 + b[0], i] if b.size and t0 < T else np.nan))
o = np.array(o); 
for k in ("clad", "stainless", "iron", "steel"):
    for hi in (0, 1): z = (kind == k) & (d["high"].astype(int) == hi); print(f"      {k:10s} {'150-250' if hi else '60-95 '}: seen in {100*np.isfinite(o[z,0]).mean():.0f} % of cooks (threshold {100*th:.1f} %), after {np.nanmedian(o[z,0]) if np.isfinite(o[z,0]).any() else -1:.0f} s, ring then {np.nanmedian(o[z,1]) if np.isfinite(o[z,1]).any() else -1:.0f} C")
