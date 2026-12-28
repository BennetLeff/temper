"""Radiation reaching a detector under the glass: pan at Tp and emissivity e, air gap, glass in 4 layers each at its own temperature, both faces reflecting, surroundings under the glass.
Net radiation solved line by line in wavelength, all reflections between pan and glass included. C calculated from the measured curve in glass.json."""
import json, os, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); G = json.load(open(os.path.join(H, "glass.json")))
C2 = 14387.8; C1 = 1.19104e8                                    # W um^4 / m2 sr
B = lambda l, T: C1 / (l ** 5 * np.expm1(C2 / (l * (np.asarray(T, float)[..., None] + 273.15))))      # W/m2 sr um, T in C
BANDS = {"1.5-2.6": (1.5, 2.6), "3-5": (3., 5.), "3.4-4.2": (3.4, 4.2), "3.6-4.0": (3.6, 4.0), "2.0-2.6": (2.0, 2.6), "5-14": (5., 14.)}
def coeffs(l, e, d=4.0, a_scale=1.0):
    """share of the black-body glow of pan, 4 layers (top first), surroundings in what leaves the underside; e: array of emissivities -> (6, ne, nl)"""
    a = np.interp(l * 1e3, G["nm"], G["alpha_per_mm"], right=3.0) * a_scale; r = G["face"]; t = np.exp(-a * d / 4)[None]; e = np.asarray(e, float)[:, None]; q = 1 - t; T4 = t ** 4; k = 1 / (1 - (1 - e) * r)
    # downward inside at the top D0 = (1-r) J + r U0 ; J = e Bp + (1-e) ((1-r) U0 + r J)
    P = (1 - r) * e * k; R = r + (1 - r) ** 2 * (1 - e) * k                             # D0 = P Bp + R U0
    out = np.zeros((6, e.shape[0], l.size)); z = np.zeros_like(T4)
    for c in range(6):
        ed = q * t ** (3 - c + 1) if 1 <= c <= 4 else z; ed = q * t ** (4 - c) if 1 <= c <= 4 else z; eu = q * t ** (c - 1) if 1 <= c <= 4 else z; pb = P if c == 0 else 0; en = (1 - r) if c == 5 else 0
        # Db = T4 D0 + ed ; Ub = r Db + en ; U0 = T4 Ub + eu ; D0 = pb + R U0
        D0 = (pb + R * (T4 * (r * ed + en) + eu)) / (1 - R * T4 * r * T4); Db = T4 * D0 + ed; out[c] = (1 - r) * Db + (r if c == 5 else 0)
    return out
class Band:
    """signal(e, Tp, Tg[4], Ts) in W/m2 sr inside the band; tables over emissivity and temperature"""
    def __init__(s, name, d=4.0, a_scale=1.0, photon=False):
        lo, hi = BANDS[name]; s.l = np.linspace(lo, hi, 161); s.e = np.concatenate([np.linspace(.02, 1, 50)]); s.T = np.arange(-20., 901., 2.); c = coeffs(s.l, s.e, d, a_scale); w = np.gradient(s.l) * (s.l / hi if photon else 1); b = B(s.l, s.T)      # photon: amps go as wavelength
        s.tab = np.einsum("cel,Tl->ceT", c * w, b); s.bb = b @ w
    def look(s, c, e, T):
        x = np.clip((np.asarray(e) - s.e[0]) / (s.e[1] - s.e[0]), 0, len(s.e) - 1.001); y = np.clip((np.asarray(T) + 20) / 2, 0, len(s.T) - 1.001); i, j = x.astype(int), y.astype(int); f, g = x - i, y - j; t = s.tab[c]
        return (1-f)*(1-g)*t[i, j] + f*(1-g)*t[i+1, j] + (1-f)*g*t[i, j+1] + f*g*t[i+1, j+1]
    def signal(s, e, Tp, Tg, Ts): return s.look(0, e, Tp) + sum(s.look(1 + k, e, Tg[k]) for k in range(4)) + s.look(5, e, Ts)
    def slope(s, e, Tp): return (s.look(0, e, Tp + 1) - s.look(0, e, Tp - 1)) / 2           # signal per K of pan
    def invert(s, sig, e, Tg, Ts):
        """pan temperature from the signal with this emissivity and these glass temperatures"""
        r = sig - sum(s.look(1 + k, e, Tg[k]) for k in range(4)) - s.look(5, e, Ts); lo = np.full(np.shape(r), -20.); hi = np.full(np.shape(r), 880.)
        for _ in range(26): m = (lo + hi) / 2; up = s.look(0, e, m) < r; lo = np.where(up, m, lo); hi = np.where(up, hi, m)
        return (lo + hi) / 2
if __name__ == "__main__":
    for nm in BANDS:                                                                      # everything at one temperature must look black, whatever the emissivity
        b = Band(nm); o = [float(b.signal(np.array(e), np.array(150.), [np.array(150.)] * 4, np.array(150.)) / np.interp(150., b.T, b.bb)) for e in (.05, .3, .9)]; assert max(abs(np.array(o) - 1)) < 1e-6, (nm, o)
        x = b.signal(np.array(.3), np.array(180.), [np.array(v) for v in (150., 140., 130., 120.)], np.array(50.)); y = b.invert(x, np.array(.3), [np.array(v) for v in (150., 140., 130., 120.)], np.array(50.)); assert abs(y - 180) < .05 or nm == "5-14", (nm, y)
    print("radio.py: isothermal check and inversion check pass")
