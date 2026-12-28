"""What the infrared parts would read during the recorded cooks. Pan and glass temperatures: thermal model. Light: radio.py on the measured glass curve (C). Everything in GUESS is a guess (G) and is varied in run.py."""
import numpy as np
from radio import Band
GUESS = dict(e_lo=.15, e_hi=.95, lift=.05, drift=.03,       # emissivity: spread over pans, change at a lift, change per hour
             grey=.10, led=.15,                             # scatter between the two bands' emissivities; error of the reflected-light share, per pan
             can=1.0, dirt=0., gain=.02, glass=.03,                  # detector: gradient in its can, K; light lost to dirt on the lens, share; calibration, share; glass's absorption against the one assumed, share
             pyro=1.0, pyro_gain=.01, D=.6e8, area=.5e-6)   # second pyrometer on the glass (5 to 14 um): offset K, gain; detector noise as in the 2025 paper's Table 3
SOLID = np.pi * np.sin(np.radians(17.5)) ** 2
_B = {}
def band(nm, s=1.0, photon=False):
    k = (nm, round(s, 3), photon)
    if k not in _B: _B[k] = Band(nm, a_scale=s, photon=photon)
    return _B[k]
class Eyes:
    """per cook constants drawn once; read(t) for one second, or all() for a whole recording"""
    def __init__(s, seed, n, bands=("3.4-4.2",), **kw):
        s.k = k = {**GUESS, **kw}; g = s.g = np.random.default_rng(seed); s.n = n; s.bands = bands; s.le = np.log(g.uniform(k["e_lo"], k["e_hi"], n)); s.rate = g.normal(0, k["drift"], n) / 3600; s.grey = g.normal(0, k["grey"], n) if k["grey"] else np.zeros(n)
        s.led = g.normal(0, 1, n) * k["led"]; s.gain = {b: (1 - k["dirt"]) * (1 + g.normal(0, k["gain"], n)) for b in bands}; s.can = {b: g.normal(0, k["can"], n) for b in bands}; s.pof = g.normal(0, k["pyro"], n); s.pg = 1 + g.normal(0, k["pyro_gain"], n); s.gs = np.clip(1 + g.normal(0, k["glass"], n), .8, 1.2); s.was = np.zeros(n, bool); s.e_led = s.reflect()
        s.hi = {b: (band(b, .9), band(b, 1.1)) for b in bands}
    def eps(s, b): return np.clip(np.exp(s.le + (s.grey if b == "1.5-2.6" else 0)), .03, .99)
    def reflect(s): return np.clip(1 - (1 - s.eps("3.4-4.2")) * (1 + s.led), .05, .98)
    def read(s, mid, Tg, cav, lifted):
        up = s.was & ~lifted; s.le = np.clip(s.le + s.rate + up * s.g.normal(0, s.k["lift"], s.n), np.log(.05), np.log(.99)); s.e_led = np.where(up, s.reflect(), s.e_led); s.was = lifted.copy(); o = {}
        for b in s.bands:
            e = s.eps(b); lo, hi = s.hi[b]; w = (s.gs - .9) / .2; x = (1 - w) * lo.signal(e, mid, Tg, cav) + w * hi.signal(e, mid, Tg, cav); bb = lo.bb; bs = lambda T: np.interp(T, lo.T, bb)
            nz = np.sqrt(s.k["area"] * 1e4) / s.k["D"] / SOLID / s.k["area"] if b == "3.4-4.2" else .5 * (bs(61.) - bs(60.)) * .5       # the InGaAs figure is the older study's own: 0.5 K at 60 C and emissivity 0.5
            off = s.can[b] * (bs(cav + 1) - bs(cav)) if b == "3.4-4.2" else 3 * .5 * (bs(61.) - bs(60.)) * s.can[b] / max(s.k["can"], 1e-9); x = x * s.gain[b] + off + nz * s.g.normal(0, 1, s.n); o[b] = np.where(lifted, np.nan, np.maximum(x, bs(-15.)))
        o["glass"] = 25 + (Tg[3] - 25) * s.pg + s.pof + s.g.normal(0, .15, s.n); o["led"] = s.e_led.copy(); o["e"] = s.eps("3.4-4.2"); return o
    def all(s, d):
        T = len(d["mid"]); O = [s.read(d["spot"][t].astype(float), d["g"][t].astype(float), d["cav"][t].astype(float), d["lifted"][t] > 0) for t in range(T)]; return {k: np.array([o[k] for o in O]) for k in O[0]}
