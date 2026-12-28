"""A physics estimator. Every pair of (emissivity, contact between pan and glass) is a hypothesis: the light then gives a pan temperature, that pan heats a 4-layer glass through that contact,
and the pair whose glass warms like the measured one wins. This is the 'compare with the contact sensor' remedy done at every second, not only when things are steady."""
import numpy as np
from numba import njit, prange
from irm import band
E = np.geomspace(.12, .98, 14); Hc = np.geomspace(40., 1500., 9)             # emissivities; W/m2K pan to glass (air gap 0.7 mm to nothing, with radiation)
P0 = dict(sig=.6, tau=700., obs=.03, hb=6., rough=.35)                         # innovation K, forgetting s, observer gain per s, loss under the glass W/m2K, spread of the emissivity prior given by the LED (log)
@njit(cache=True, fastmath=True)
def look(tab, x): j = min(max((x + 20) / 2, 0.), tab.size - 1.001); i = int(j); return tab[i] + (j - i) * (tab[i + 1] - tab[i])
@njit(cache=True, fastmath=True)
def inv(tab, v):
    lo, hi = 0, tab.size - 1
    if v <= tab[0]: return -20.
    if v >= tab[hi]: return 880.
    while hi - lo > 1:
        m = (lo + hi) // 2
        if tab[m] < v: lo = m
        else: hi = m
    return -20 + 2 * (lo + (v - tab[lo]) / (tab[hi] - tab[lo]))
@njit(cache=True, fastmath=True, parallel=False)
def step(S, gm, cav, lift, TB, H, G, LL, PR, sig, tau, obs, hb, Tp, out):
    """TB[k, c, T] tables; G[n, k, h, 4] glass; LL[n, k, h] log weight; Tp[n, k, h]; out[n, 4]: mean, sd, mean emissivity index, best"""
    n = S.size; nk = TB.shape[0]; nh = H.size; dz = 1e-3; kg = 1.6; cz = 2.08e6 * dz; sub = 4; dt = 1. / sub
    for i in range(n):
        if lift[i] or not np.isfinite(S[i]):
            for k in range(nk):
                for h in range(nh):
                    LL[i, k, h] += (PR[i, k] - LL[i, k, h]) * .05
                    for z in range(4): G[i, k, h, z] += .1 * (gm[i] - G[i, k, h, z])
            continue
        mx = -1e30
        for k in range(nk):
            for h in range(nh):
                g = G[i, k, h]; gl = look(TB[k, 5], cav[i])
                for z in range(4): gl += look(TB[k, 1 + z], g[z])
                t = inv(TB[k, 0], S[i] - gl); Tp[i, k, h] += .4 * (t - Tp[i, k, h]); t = Tp[i, k, h]
                for _ in range(sub):
                    a = (t - g[0]) / (1 / H[h] + .5 * dz / kg); b = (g[0] - g[1]) * kg / dz; c = (g[1] - g[2]) * kg / dz; e = (g[2] - g[3]) * kg / dz; f = (g[3] - cav[i]) / (1 / hb + .5 * dz / kg)
                    g[0] += dt * (a - b) / cz; g[1] += dt * (b - c) / cz; g[2] += dt * (c - e) / cz; g[3] += dt * (e - f) / cz
                v = gm[i] - g[3]
                for z in range(4): g[z] += obs * v
                LL[i, k, h] += (PR[i, k] - LL[i, k, h]) / tau - .5 * min((v / sig) ** 2, 25.) * .1
                if t > 600 or t < g[3] - 40: LL[i, k, h] -= .2
                if LL[i, k, h] > mx: mx = LL[i, k, h]
        sw = 0.; st = 0.; s2 = 0.; se = 0.
        for k in range(nk):
            for h in range(nh): w = np.exp(LL[i, k, h] - mx); sw += w; st += w * Tp[i, k, h]; s2 += w * Tp[i, k, h] ** 2; se += w * k
        out[i, 0] = st / sw; out[i, 1] = np.sqrt(max(s2 / sw - (st / sw) ** 2, 0.)); out[i, 2] = se / sw
class Bank:
    def __init__(s, n, nm="3.4-4.2", led=False, **p):
        s.p = {**P0, **p}; b = band(nm); s.led = led; s.TB = np.array([[[np.interp(e, b.e, b.tab[c][:, j]) for j in range(b.T.size)] for c in range(6)] for e in E]); s.TB[:, 0] += 1e-9 * np.arange(b.T.size)
        s.G = np.full((n, E.size, Hc.size, 4), 25.); s.LL = np.zeros((n, E.size, Hc.size)); s.Tp = np.full((n, E.size, Hc.size), 25.); s.out = np.zeros((n, 3)); s.PR = np.zeros((n, E.size)); s.first = True; s.last = None
    def step(s, S, gm, cav, lift, led=None):
        if s.first: s.G[:] = gm[:, None, None, None]; s.Tp[:] = gm[:, None, None]; s.first = False
        if s.led and (s.last is None or np.any(led != s.last)):
            rel = np.maximum(s.p["rough"] * (1 - led) / led, .06); s.PR = -.5 * (np.log(E)[None] - np.log(led)[:, None]) ** 2 / rel[:, None] ** 2; s.PR = np.maximum(s.PR, -12.); new = np.ones(len(S), bool) if s.last is None else led != s.last; s.LL[new] = s.PR[new][:, :, None]; s.last = led.copy()
        step(np.asarray(S, float), np.asarray(gm, float), np.asarray(cav, float), np.asarray(lift, bool), s.TB, Hc, s.G, s.LL, s.PR, s.p["sig"], s.p["tau"], s.p["obs"], s.p["hb"], s.Tp, s.out); return s.out
def play(o, nm, gm, cav, lift, led=False, **p):
    T, n = gm.shape; b = Bank(n, nm, led, **p); return np.array([b.step(o[nm][t], gm[t], cav[t], lift[t], o["led"][t]).copy() for t in range(T)])
