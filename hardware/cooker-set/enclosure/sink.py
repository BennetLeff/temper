#!/usr/bin/env python3
"""Heatsink of the cooker box: spreading in the base, every fin, each channel's air. Needs numpy and scipy, about 20 s.
Run: ~/.local/share/temper/cadenv/bin/python sink.py > sink.txt     (layout.py reads the last lines)
Written by the independent reviewer of 2026-12-23, who showed that the lumped sum in layout.py missed the spreading; the fan is added here.
Wakefield 511 profile cut to 77 across the fins (z) and 133 along them (x), fins along the air. Its drawing gives a fin pitch of 0.312 in = 7.9 mm;
bench-sink-r1's 8.7 was a misread base dimension. Fin 2.0 mm thick, read off the drawing; fin 54.1, base 5.6. Heat at the real device positions, 28 A."""
import math, sys
import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spl
RHO, CP, KA, NU, PR, CFM = 1.09, 1005.0, 0.0285, 1.8e-5, 0.71, 4.719e-4
K_AL = 200.0
LU, LV, TB, PITCH, TF, HF = 133, 77, 5.6e-3, 7.9e-3, 2.0e-3, 54.1e-3
NF = 10
V0 = (LV - (NF - 1) * PITCH * 1e3) / 2          # first fin centre, mm
FIN_V = [V0 + n * PITCH * 1e3 for n in range(NF)]
GAP = PITCH - TF
A_FREE = (NF - 1) * GAP * HF
DH = 2 * GAP * HF / (GAP + HF)

FACE = np.zeros((LU, LV))                        # the last solution's face, for spot()


def spot(x0, x1, z0, z1):
    """Mean face temperature under a part at board x and height z (layout.py's frame: the heatsink starts at x -12, z 16)."""
    return float(FACE[round(x0 + 12):round(x1 + 12), round(z0 - 16):round(z1 - 16)].mean())


THERMOSTAT, CUTOFF = (-10, 8, 47, 56.2), (88.7, 99.7, 49.6, 53.6)   # layout.py checks that it uses the same places


def h_channel(q):
    v = q / A_FREE; re = v * DH / NU
    gz = re * PR * DH / 0.133
    lam = 7.54 + 0.03 * gz / (1 + 0.016 * gz ** (2 / 3))          # developing laminar, parallel plates
    def gni(r):
        f = (0.79 * math.log(r) - 1.64) ** -2
        return f / 8 * (r - 1000) * PR / (1 + 12.7 * math.sqrt(f / 8) * (PR ** (2 / 3) - 1)) * (1 + (DH / 0.133) ** (2 / 3))
    w = min(max((re - 2300) / 1700, 0), 1)                        # between laminar and turbulent: a straight blend from Re 2300 to 4000, no jump
    nu = lam if w == 0 else (1 - w) * lam + w * max(lam, gni(max(re, 4000)))
    return nu * KA / DH, v, re

def solve(q, t_in=40.0, plate=False, uneven=1.0, src_scale=1.0, verbose=True):
    h, v, re = h_channel(q)
    h *= uneven
    n_p = LU * LV
    n_a = LU * (NF - 1)
    N = n_p + n_a
    idx = lambda i, k: i * LV + k
    aidx = lambda i, j: n_p + i * (NF - 1) + j
    rows, cols, vals = [], [], []
    b = np.zeros(N)
    def add(r, c, val):
        rows.append(r); cols.append(c); vals.append(val)
    d = 1e-3
    fin_row = {int(round(fv - 0.5)): n for n, fv in enumerate(FIN_V)}          # cell row k of each fin (1 mm cell holding its centre)
    # sheet conductances
    for i in range(LU):
        for k in range(LV):
            tb = TB + (2e-3 if plate is True and 12.5 <= i <= 92 and k <= 26 else 0) + (plate if isinstance(plate, float) else 0)
            p = idx(i, k)
            gu = K_AL * tb * d / d
            gv = K_AL * tb * d / d
            if k in fin_row:
                gu += K_AL * TF * HF * 0.8 / d                                 # the fin carries heat along x too
            if i + 1 < LU:
                q2 = idx(i + 1, k); add(p, p, gu); add(q2, q2, gu); add(p, q2, -gu); add(q2, p, -gu)
            if k + 1 < LV:
                q2 = idx(i, k + 1); add(p, p, gv); add(q2, q2, gv); add(p, q2, -gv); add(q2, p, -gv)
    mdot = RHO * q / (NF - 1) * CP                                             # per channel, W/K
    m2 = math.sqrt(2 * h / (K_AL * TF)); g_two = math.sqrt(2 * h * K_AL * TF) * math.tanh(m2 * HF)     # W/m/K, both faces wet
    m1 = math.sqrt(h / (K_AL * TF)); g_one = math.sqrt(h * K_AL * TF) * math.tanh(m1 * HF)             # one face wet (end fins)
    for i in range(LU):
        for j in range(NF - 1):
            a = aidx(i, j)
            # upwind advection
            add(a, a, mdot)
            if i == 0: b[a] += mdot * t_in
            else: add(a, aidx(i - 1, j), -mdot)
            # the two fins beside channel j
            for n in (j, j + 1):
                g = (g_one if n in (0, NF - 1) else g_two / 2) * d
                k = int(round(FIN_V[n] - 0.5)); p = idx(i, k)
                add(p, p, g); add(p, a, -g); add(a, a, g); add(a, p, -g)
            # bare base between them
            k0, k1 = int(round(FIN_V[j] - 0.5)) + 1, int(round(FIN_V[j + 1] - 0.5))
            for k in range(k0 + 1, k1 - 1):
                g = h * d * d; p = idx(i, k)
                add(p, p, g); add(p, a, -g); add(a, a, g); add(a, p, -g)
    src = [("Q5", 20.95, 15.0), ("Q6", 38.95, 15.0), ("Q3", 61.05, 15.0), ("Q2", 79.05, 15.0)]
    cells = {}
    for name, uc, w in src:
        c = [idx(i, k) for i in range(int(uc - 8), int(uc + 8)) for k in range(1, 22)]
        cells[name] = c
        for p in c: b[p] += w * src_scale / len(c)
    c = [idx(i, k) for i in range(92, 120) for k in range(0, 17)]
    cells["BR1"] = c
    for p in c: b[p] += 28.35 * src_scale / len(c)
    A = sp.csr_matrix((vals, (rows, cols)), shape=(N, N))
    T = spl.spsolve(A, b)
    tot = 60 * src_scale + 28.35 * src_scale
    out = {n: float(np.mean(T[c])) for n, c in cells.items()}
    FACE[:] = T[:n_p].reshape(LU, LV)
    ntc = float(T[idx(90, 35)]); tmax = float(T[:n_p].max()); tmean = float(T[:n_p].mean())
    t_out = float(np.mean([T[aidx(LU - 1, j)] for j in range(NF - 1)]))
    if verbose:
        print(f"  {q / CFM:4.1f} CFM v {v:.1f} m/s Re {re:.0f} h {h:4.1f}{' plate' if plate else '      '}: under " + " ".join(f"{n} {t:5.1f}" for n, t in out.items()) +
              f" | NTC {ntc:5.1f} | face mean {tmean:5.1f} max {tmax:5.1f} | air out {t_out:4.1f} | R hottest FET {(max(out[n] for n in ('Q5','Q6','Q3','Q2')) - t_in) / tot:.3f}, BR1 {(out['BR1'] - t_in) / tot:.3f}, mean {(tmean - t_in) / tot:.3f} C/W")
    return out, ntc, tmean

def flow(pa, cfm, derate=0.7, grille=0.65):
    """The fan as a straight line between its two catalogue figures times derate, against grille, sink and outlet."""
    lo, hi = 1e-4, cfm * derate * CFM
    for _ in range(60):
        q = (lo + hi) / 2
        h, v, re = h_channel(q)
        f = (0.79 * math.log(max(re, 3000)) - 1.64) ** -2 if re > 2300 else 96 / re
        dp = RHO / 2 * (2.5 * (q / (0.65 * grille / 0.65 * 0.080 * 0.080)) ** 2 + (f * 0.133 / DH + 1.5) * v ** 2 + 2.5 * (q / (0.65 * 0.075 * 0.076)) ** 2)
        if pa * derate * (1 - q / (cfm * derate * CFM)) > dp: lo = q
        else: hi = q
    return lo


if __name__ == "__main__":
    print(f"{NF} fins at {PITCH * 1e3:.1f}, free area {A_FREE * 1e4:.1f} cm2, air in 40 C, 88 W. h times 0.8 for uneven flow out of a short hood.")
    R = {}
    for name, pa, cfm in (("60 mm PFB0612EHE", 299.7, 50.4), ("80 mm FFB0812EHE", 202.3, 80.2)):
        for plate in (0.0, 0.006):
            for grille in (0.65, 0.45):
                q = flow(pa, cfm, grille=grille)
                print(f"{name}, +{plate * 1e3:.0f} mm plate, grille {grille * 100:.0f} % open")
                out, ntc, mean = solve(q, plate=plate or False, uneven=0.8)
                R[name[:2], plate, grille] = (q / CFM, (max(out.values()) - 40) / 88.35, max(out.values()) - ntc)
    a, b = R["80", 0.006, 0.65], R["80", 0.006, 0.45]
    print("80 mm, +6 mm plate, grille 65 % open, a tenth less air")
    weak, *_ = solve(0.9 * a[0] * CFM, plate=0.006, uneven=0.8)
    use = max(spot(*THERMOSTAT), spot(*CUTOFF))
    print("80 mm, +6 mm plate, half the air: a failing fan")
    bad, *_ = solve(0.5 * a[0] * CFM, plate=0.006, uneven=0.8)
    print(f"  thermostat's place {spot(*THERMOSTAT):.1f}, cutoff's {spot(*CUTOFF):.1f}")
    print(f"\ncfm = {a[0]:.0f}\nrth = {a[1]:.3f}\nrth_closed = {b[1]:.3f}\nrth_weak = {(max(weak.values()) - 40) / 88.35:.3f}\nntc_below = {b[2]:.1f}\ncut_use = {use:.1f}\ncut_below = {max(bad.values()) - min(spot(*THERMOSTAT), spot(*CUTOFF)):.1f}")
