"""The fused filter: an extended Kalman filter, one second a step, Jacobian by differences. numba; many cooks side by side.
States: 0 heated ring, 1 middle, 2 food or liquid, 3 4 glass upper and lower half, 5 sensor | logs of: 6 ring heat capacity, 7 ring-to-middle time, 8 load film,
9 load heat capacity, 10 pan loss, 11 pan-to-glass conductance, 12 loss under the sensor | 13 air under it | 14 ln R at 25 C, 15 ln L at 25 C, 16 log of the temperature
coefficient, 17 how much L moves with temperature against R, 18 gap or displacement in mm of gap.
Priors are for a pan never seen; `prior` replaces them for a known pan. Tuned on seeds 1 and 2 only."""
import numpy as np
from numba import njit
NX = 19
KR = .75                                                                    # d ln R / d (half the log of resistivity): em.txt, 0.68 to 0.80
LO = np.array([0.] * 6 + [5.5, 1.5, -2., 5.5, -1.6, 3., -2.5, 15., -2., -2., -9.5, .05, -4.]); HI = np.array([700.] * 6 + [8.2, 4.8, 5.5, 10.2, 1.8, 7.5, 4., 120., 2., 2., -4.5, 1.6, 4.])
STEP = np.array([.1] * 6 + [.01] * 7 + [.1] + [1e-4, 1e-4, .01, .01, .01])
Q = np.array([.25, .12, .06, .05, .05, .05, .001, .002, .02, .01, .004, .004, .002, .05, 1e-4, 6e-5, .001, .0005, .004]) ** 2
P0 = dict(Ch=(np.log(900.), .45), tau=(np.log(25.), .5), hA=(np.log(25.), 1.2), Cb=(np.log(4000.), 1.1), Gl=(np.log(1.2), .5), U=(np.log(180.), .7), hd=(np.log(22.), .4),
          r0=(0., .002), l0=(0., .0015), a=(np.log(1.8e-3), .65), kl=(.55, .15), z=(0., .02)); ORDER = ["Ch", "tau", "hA", "Cb", "Gl", "U", "hd", None, "r0", "l0", "a", "kl", "z"]
BE = np.array([1.] * 6 + [.3, .05, .3, .3, .1, .03, 0., .1, .3, .3, .3, .1, 1.])   # share of each correction taken: what the signals cannot separate keeps its prior doubt (partial-update filter)
Q1 = np.array([.3, .1, .12, .05, .05, .05, 0., .002, .01, 0., 0., .006, .002, .05, 1e-4, 6e-5, .001, .0005, .004]) ** 2
BE1 = np.array([1.] * 6 + [0., .03, .05, 0., 0., .03, 0., .1, .3, .3, .1, .05, 1.])
RT, RR, RL = .5, .0020, .0012                                                # sensor K, ln R, ln L: noise plus what the model leaves out
@njit(cache=True)
def f(x, p, y, lifted=False, mode=0):
    for i in range(NX): y[i] = x[i]
    Ch = np.exp(x[6]); Cc = .12 * Ch; Ghc = Cc / max(np.exp(x[7]), 2.); hA = min(np.exp(x[8]), 250., .8 * Ch); Cb = max(np.exp(x[9]), 150.); Gl = np.exp(x[10]); U = np.exp(x[11]); hd = np.exp(x[12]); air = x[13]; gl = 1 / (1 / U + 1 / 1600.)
    if lifted: gl = 6.
    h, c, b, g1, g2, s = x[0], x[1], x[2], x[3], x[4], x[5]
    if mode == 1:                                                           # no balance of heat: the ring goes where the signals say (b is its rate, K/s), the middle follows it, lower by so many K per W
        tau = np.exp(x[7]); low = np.exp(x[8]) * p
        for _ in range(4):
            h += .25 * b; c += .25 * (h - low - c) / tau; qg = gl * (c - g1); q12 = 800. * (g1 - g2)
            g1 += .25 * (qg - q12) / 4160.; g2 += .25 * (q12 - hd * (g2 - air)) / 4160.; s += .25 * (g2 - s) / 3.
        y[0] = h; y[1] = c; y[2] = b * .95; y[3] = g1; y[4] = g2; y[5] = s
        return
    for _ in range(4):
        qg = gl * (c - g1); q12 = 800. * (g1 - g2)
        dh = (.87 * p - Ghc * (h - c) - hA * (h - b) - Gl * (h - 25)) / Ch; dc = (Ghc * (h - c) - .10 * hA * (c - b) - qg * .003) / Cc; db = (hA * (h - b) + .1 * hA * (c - b) - 1.0 * (b - 25)) / Cb
        d1 = (qg - q12) / 4160.; d2 = (q12 - hd * (g2 - air)) / 4160.; ds = (g2 - s) / 3.
        h += .25 * dh; c += .25 * dc; b += .25 * db; g1 += .25 * d1; g2 += .25 * d2; s += .25 * ds
    y[0] = h; y[1] = c; y[2] = b; y[3] = g1; y[4] = g2; y[5] = s
@njit(cache=True)
def coil(x, gr, gl):
    ph = .5 * np.log1p(np.exp(x[16]) * min(max(x[0] - 25, -20.), 700.)); return x[14] + KR * ph + gr * x[18], x[15] + KR * x[17] * ph + gl * x[18]
@njit(cache=True)
def upd(x, P, H, inn, r, be):
    PH = P @ H; S = 0.
    for i in range(NX): S += H[i] * PH[i]
    S += r
    for i in range(NX): x[i] += be[i] * PH[i] * inn / S
    for i in range(NX):
        for j in range(NX): P[i, j] -= (1 - (1 - be[i]) * (1 - be[j])) * PH[i] * PH[j] / S
@njit(cache=True)
def one(x, P, ts, yr, yl, p, lifted, t, sm, use, q, rt, rr, rl, gr, gz, airfin, jumps, be, mode, lo, hi):
    Y0 = np.empty(NX); Y1 = np.empty(NX); F = np.empty((NX, NX)); X = np.empty(NX); pp = p if use[0] else 0.
    f(x, pp, Y0, lifted, mode)
    for j in range(NX):
        for i in range(NX): X[i] = x[i]
        X[j] += STEP[j]; f(X, pp, Y1, lifted, mode)
        for i in range(NX): F[i, j] = (Y1[i] - Y0[i]) / STEP[j]
    for i in range(NX): x[i] = Y0[i]
    if use[0]: sm += (p - sm) / 60.
    x[13] += (25 + (airfin - 25) * np.sqrt(min(sm / 1800., 1.)) - x[13]) / 300.
    P[:, :] = F @ P @ F.T
    for i in range(NX): P[i, i] += q[i]
    if not use[0] and mode == 0: P[0, 0] += 1.; P[1, 1] += 1.
    if lifted:
        P[18, 18] += .09; P[11, 11] += .05; P[1, 1] += .2; P[0, 0] += .2
    if use[1]:
        H = np.zeros(NX); H[5] = 1.; upd(x, P, H, ts - x[5], rt * rt, be)
    if (use[2] or use[3]) and not lifted:
        if t == 0: x[14] = yr; x[15] = yl
        w = 1. if p > 0 else 2.
        for again in range(2):
            a, b = coil(x, gr, gz); Hr = np.empty(NX); Hl = np.empty(NX)
            for j in range(NX):
                for i in range(NX): X[i] = x[i]
                X[j] += STEP[j]; a1, b1 = coil(X, gr, gz); Hr[j] = (a1 - a) / STEP[j]; Hl[j] = (b1 - b) / STEP[j]
            PR = P @ Hr; PL = P @ Hl; Srr = Hr @ PR + rr * rr * w; Sll = Hl @ PL + rl * rl * w; Srl = Hr @ PL; ir = yr - a; il = yl - b
            if use[2] and use[3]: d2 = (Sll * ir * ir - 2 * Srl * ir * il + Srr * il * il) / (Srr * Sll - Srl * Srl)
            else: d2 = ir * ir / Srr
            if again == 0 and d2 > 25.:                                      # the pan was moved: open the position, and a little of the contact and the offsets
                jumps += 1; P[18, 18] += .25; P[14, 14] += .006 ** 2; P[15, 15] += .006 ** 2; P[11, 11] += .06; continue
            break
        if use[2]: upd(x, P, Hr, yr - a, rr * rr * w, be)
        if use[3]:
            b = coil(x, gr, gz)[1]
            upd(x, P, Hl, yl - b, rl * rl * w, be)
    for i in range(NX): x[i] = min(max(x[i], lo[i]), hi[i])
    return sm, jumps
@njit(cache=True)
def many(x, P, ts, yr, yl, p, lifted, t, sm, use, q, rt, rr, rl, gr, gz, airfin, jumps, be, mode, lo, hi):
    for i in range(x.shape[0]): sm[i], jumps[i] = one(x[i], P[i], ts[i], yr[i], yl[i], p[i], lifted[i], t, sm[i], use, q, rt, rr, rl, gr, gz, airfin, jumps[i], be, mode, lo, hi)
class EKF:
    def __init__(s, n, ts0, use_p=True, use_r=True, use_l=True, use_ts=True, prior=None, zhf=False, q=None, rt=RT, rr=RR, rl=RL, g=(-.030, .040), air=55., be=None, mode=0):
        pr = dict(P0); s.pr = pr
        if zhf: pr["hd"] = (np.log(.3), .8)
        s.mode = mode; s.lo, s.hi = LO.copy(), HI.copy()
        if mode == 1: pr['hA'] = (np.log(.012), .7); s.lo[2] = -15; s.hi[2] = 15; s.lo[8] = -8; s.hi[8] = -2.5; pr['tau'] = (np.log(18.), .5)
        pr.update(prior or {}); ts0 = np.asarray(ts0, float); s.use = np.array([use_p, use_ts, use_r, use_l]); s.x = np.zeros((n, NX)); sd = np.full((n, NX), .5); s.x[:, :6] = ts0[:, None]; s.x[:, 13] = ts0; sd[:, 13] = 4.
        for k, nm in enumerate(ORDER):
            if nm: s.x[:, 6 + k] = pr[nm][0]; sd[:, 6 + k] = pr[nm][1]
        s.mode0 = mode; (s.x[:, 2].fill(0), sd[:, 2].fill(.02)) if mode == 1 else None; s.P = np.einsum("ni,ij->nij", sd ** 2, np.eye(NX)); s.t = 0; s.sm = np.zeros(n); s.jumps = np.zeros(n); s.q = (Q if mode == 0 else Q1) if q is None else q; s.be = (BE if mode == 0 else BE1) if be is None else be; s.k = (rt, rr, rl, g[0], g[1], air)
    def step(s, m):
        many(s.x, s.P, np.ascontiguousarray(m["ts"], float), np.ascontiguousarray(m["coil"][:, 0], float), np.ascontiguousarray(m["coil"][:, 1], float), np.ascontiguousarray(m["p"], float), np.ascontiguousarray(m["lifted"]), s.t, s.sm, s.use, s.q, *s.k[:5], s.k[5], s.jumps, s.be, s.mode, s.lo, s.hi); s.t += 1; return s.x[:, 1].copy()
    @property
    def sd(s): return np.sqrt(np.maximum(s.P[:, 1, 1], 0))
