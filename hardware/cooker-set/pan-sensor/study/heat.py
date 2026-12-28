#!/usr/bin/env python3
"""Unchanged copy of the model that chose between the designs (gaps/drilled/judge/heat.py), used by warm.py.
One heat model: axisymmetric finite volumes on the parts' real cuts (raster.py). Same air, contact, glue, wire figures for every design.
z over the glass's underside; pan's underside at z = 4 (glass top) + up. Imported by run.py; run alone it does the checks."""
import os, math, json, functools
import numpy as np, scipy.sparse as sp
from scipy.sparse.linalg import splu
H = os.environ.get("HEAT_CUTS", os.path.dirname(os.path.abspath(__file__))); SB = 5.67e-8
kair = lambda T: 0.0241 * ((np.asarray(T, float) + 273.15) / 273.15) ** 0.81                    # W/mK, handbook
# k W/mK, rho c J/m3K at about 200 C; handbook unless the report names a sheet. (g) = guess, varied
K = dict(alumina=(16., 3.8e6), chip=(18., 3.9e6), si3n4=(60., 2.6e6), ti=(17., 2.57e6), cement=(2.2, 2.4e6), epoxy=(1.7, 2.2e6), rtv=(.21, 1.55e6), peek=(.27, 2.2e6), pi=(.35, 1.9e6), ffkm=(.2, 2.5e6),
         wool=(.035, .15e6), fibre=(.055, .25e6), mica=(.4, 2.3e6), pa=(.25, 2.0e6), fr4=(.3, 2.2e6), silica=(1.4, 2.2e6), pot=(4.3, 2.4e6), nickel=(75., 4.4e6), silver=(400., 2.5e6), spring=(.06, .4e6), glass=(1.6, 2.4e6), conwire=(4., 2.5e6), ti5=(8.5, 2.6e6), chipC1=(18., 2.7e6))      # chipC1: drawn as its lead-weld envelope, 1.1 high; its true mass is 0.7 of that
PANS = dict(clad=(.2, 2.5), brushed=(.6, 2.5), carbon=(1.2, 2.5), machined=(1.6, 2.0), rough=(6., 2.0), enamel=(.4, 5.))      # Ra um, H GPa: sensor-c1/study/contact-model.json
# part -> (material, 'm' moves with the tip, 'f' stands still, (r0, r1) stretches between). First named wins a cell
DES = dict(
    C1=dict(proud=.6, rc=3.8, F=1.2, Ra=.1, read="asm2", floor=-30., wires=(4, .5, 3.0, -7.7), parts=[("asm0", "si3n4", "m"), ("asm1", "epoxy", "m"), ("asm2", "chipC1", "m"), ("asm3", "pi", "m"), ("asm6", "silica", "m"), ("asm4", "fibre", "m"), ("asm5", "fibre", "m"), ("asm7", "pot", "m"),
        ("asm8", "peek", "m"), ("asm9", "pi", "f"), ("asm10", "pi", "f"), ("asm11", "ffkm", "f"), ("asm12", "peek", "f"), ("asm13", "spring", "f"), ("asm14", "ffkm", "f"), ("asm17", "pot", "f"), ("asm20", "peek", "f")]),
    A=dict(proud=.7, rc=5.5, F=2.0, Ra=.3, read="asm1", floor=-29.5, wires=(6, 1.9, 3.95, -25.8), glue=((-1.9, -.7, -.8, .8), (-.2, 1.8, -1.15, 1.15)), glue_z=(4.24, 4.32), parts=[("asm0", "alumina", "m"), ("asm1", "chip", "m"), ("asm2", "chip", "m"), ("GLUE", "cement", "m"), ("asm3", "rtv", "m"), ("asm4", "peek", "m"), ("asm5", "wool", "m"), ("asm6", "spring", "f"),
        ("asm7", "rtv", "f"), ("asm8", "rtv", "f"), ("asm9", "peek", "f"), ("asm10", "peek", "f"), ("asm11", "rtv", "f"), ("asm12", "rtv", "f"), ("asm13", "peek", "f"), ("asm14", "fr4", "f"), ("asm15", "fr4", "m"), ("asm16", "peek", "m"), ("asm17", "pa", "f")]),
    B=dict(proud=1.0, rc=4.5, F=2.0, Ra=.4, read="asm2", floor=-30., foil=True, wires=(6, None, 4.0, -19.), lip=(14., 15.8, -.45, 0.), parts=[("asm0", "ti", "m"), ("asm1", "cement", "m"), ("asm3", "cement", "m"), ("asm2", "chip", "m"), ("asm4", "chip", "m"), ("asm5", "mica", "m"), ("asm6", "peek", "m"), ("asm12", "rtv", "m"), ("asm10", "rtv", (4.55, 8.7)), ("asm11", "rtv", "f"),
        ("asm13", "wool", "f"), ("asm14", "rtv", "f"), ("asm15", "peek", "f"), ("asm16", "pa", "f"), ("asm7", "fr4", "f"), ("asm9", "fr4", "m"), ("asm18", "pa", "f"), ("asm19", "spring", "f")]),
    C=dict(proud=1.0, rc=4.8, F=2.2, Ra=.3, read="pt100_chip", floor=-29., wires=(6, 1.9, 3.4, -17.3), parts=[("disc_alumina", "alumina", "m"), ("cement", "cement", "m"), ("pt100_chip", "chip", "m"), ("pt1000_chip", "chip", "m"), ("chip_leads_nickel", "nickel", "m"), ("crimps_silver", "silver", "m"), ("glue_silicone", "rtv", "m"), ("post_PEEK", "peek", "m"), ("aerogel", "wool", "m"), ("wires_constantan", "conwire", "m"),
        ("hat_silicone", "rtv", (5.0, 8.0)), ("blanket_ring", "wool", "f"), ("cup_PEEK", "peek", "f"), ("nut_M6_PEEK", "peek", "m"), ("contact_shim_slit", "fr4", "m"), ("spring_main", "spring", "f"), ("plug_FR4", "fr4", "f"), ("potting_silicone", "rtv", "f")]))
# M: the judge's merger: C's housing, hat and disc; the thin silver-lead Pt100 in place of the 2 x 2 x 0.65 one, silver leads lying cemented on the disc, no nickel
K.update(chipM=(18., 1.0e6), leadM=(60., 2.4e6))                # chipM: C's block with the thin chip's true heat store (0.83 of 3.2 mm3). leadM: silver in cement, smeared over the crimps' place
DES["M"] = dict(DES["C"], F=2.2, parts=[(n, {"pt100_chip": "chipM", "chip_leads_nickel": "leadM"}.get(n, m), mv) for n, m, mv in DES["C"]["parts"]])

def variant(new, old, swap={}, **kw): DES[new] = dict(DES[old], cut=DES[old].get("cut", old), parts=[(n, swap.get(n, m), mv) for n, m, mv in DES[old]["parts"]], **kw)
def yof(F, R, pan, Ra):
    s = 1.25e-6 * math.hypot(Ra, PANS[pan][0] if isinstance(pan, str) else pan[0]); Hh = (PANS[pan][1] if isinstance(pan, str) else pan[1]) * 1e9
    return s, Hh, s * 1.184 * (-math.log(3.132 * F / (math.pi * R * R) / Hh)) ** .547

def foil_gap(F, R, s, Hh, dish, t=.127e-3, E=105e9, r_push=1.1e-3, edge=.1):
    """round plate pushed at its middle, on a rough flat: plate bending against the pressure law. dish m: middle hangs back. edge: N the rubber pushes up at the rim. Returns r, gap"""
    n = 90; r = (np.arange(n) + .5) * R / n; dr = R / n; D = E * t ** 3 / 12 / (1 - .34 ** 2)
    # energy form: w at cell centres (gap), bending from second differences
    L = np.zeros((n, n)); Lr = np.zeros((n, n)); Lt = np.zeros((n, n))
    for i in range(n):
        a, b = max(i - 1, 0), min(i + 1, n - 1)
        if 0 < i < n - 1: Lr[i, i - 1] += 1 / dr ** 2; Lr[i, i] -= 2 / dr ** 2; Lr[i, i + 1] += 1 / dr ** 2
        if i == 0: Lr[0, 1] += 1 / dr ** 2; Lr[0, 0] -= 1 / dr ** 2
        Lt[i, b] += 1 / ((b - a) * dr) / r[i]; Lt[i, a] -= 1 / ((b - a) * dr) / r[i]
    W = np.diag(2 * np.pi * r * dr); nu = .34; Kb = D * (Lr.T @ W @ Lr + Lt.T @ W @ Lt + nu * (Lr.T @ W @ Lt + Lt.T @ W @ Lr))
    w0 = dish * (1 - (r / R) ** 2); q = np.where(r < r_push, 1., 0.); f = q / (q @ np.diag(W)) * (F - edge) * np.diag(W); f[-1] += edge
    stiff = np.diag(W) * np.where(r < r_push, 1., 0); P = lambda u: Hh / 3.132 * np.exp(-(np.maximum(u, s * .5) / 1.184 / s) ** (1 / .547)); dP = lambda u: -P(u) * (np.maximum(u, s * .5) / 1.184 / s) ** (1 / .547 - 1) / .547 / 1.184 / s
    u = np.full(n, 4 * s) + w0; e = 1e-3
    for it in range(4000):                                                     # damped Newton
        g = Kb @ (u - w0) + f - P(u) * np.diag(W); J = Kb - np.diag(dP(u) * np.diag(W)) ; d = np.linalg.solve(J + np.eye(n) * 1e-9, -g); m = abs(d).max(); d *= min(1, .4 * s / m); u = u + d
        if m < 1e-10: break
    return r, u, (P(u) * np.diag(W)).sum()

def contact(d, pan, tilt=.0005, bow=5e-6, F=None, Ra=None, T=250., foil=None, film=0., kf=.2, wave=0.):
    """h(r) of the tip on the pan. rigid disc: wedge from its edge; foil: bends (foil_gap), wedge only over the stiff middle, 2 mm. film: m of dirt between"""
    D = DES[d]; F = F or D["F"]; Ra = Ra or D["Ra"]; R = D["rc"] * 1e-3; k = float(kair(T)); foil = D.get("foil", False) if foil is None else foil
    s, Hh, Y = yof(F, R, pan, Ra); th = np.linspace(0, 2 * math.pi, 73)[:-1]; hr = 4 * SB * .5 * (T + 273) ** 3
    if foil: rr, u, _ = foil_gap(F, R, s, Hh, bow)
    def h(r):
        r = np.asarray(r, float) * 1e-3
        if foil: base = np.interp(r, rr, u); rt = np.minimum(r, 2e-3); g = tilt * (2e-3 + np.outer(rt, np.cos(th)))
        else: base = Y + bow * (1 - np.minimum(1, r / R) ** 2); g = tilt * (R + np.outer(np.minimum(r, R), np.cos(th)))
        x = (k / (base[:, None] + .38e-6 + g + wave * .5)).mean(1) + hr
        return 1 / (1 / x + film / kf)
    return h
def hmean(d, h): r = (np.arange(200) + .5) / 200 * DES[d]["rc"]; return float((h(r) * r).sum() / r.sum())

def tri_mask(T3, R, Z):
    """which grid points lie in the triangles (n,3,2)"""
    m = np.zeros(R.shape, bool); r, z = R[:, 0], Z[0]
    for a, b, c in T3:
        i0, i1 = np.searchsorted(r, [min(a[0], b[0], c[0]), max(a[0], b[0], c[0])]); j = np.nonzero((z >= min(a[1], b[1], c[1])) & (z <= max(a[1], b[1], c[1])))[0]
        if i1 <= i0 or not len(j): continue
        x, y = R[i0:i1, j[0]:j[-1] + 1], Z[i0:i1, j[0]:j[-1] + 1]; s = lambda p, q: (q[0] - p[0]) * (y - p[1]) - (q[1] - p[1]) * (x - p[0])
        u, v, w = s(a, b), s(b, c), s(c, a); m[i0:i1, j[0]:j[-1] + 1] |= ((u >= -1e-9) & (v >= -1e-9) & (w >= -1e-9)) | ((u <= 1e-9) & (v <= 1e-9) & (w <= 1e-9))
    return m

class Model:
    def __init__(s, d, up=0., n=1., mat={}, drop=(), wire_d=.08, wire_k=23., extra=None):
        """up: pan's height over the glass, mm (warped pan). n: grid factor. mat: other materials. drop: parts left out"""
        D = DES[d]; s.d, s.D, s.up = d, D, up; s.M = {k: list(v) for k, v in K.items()}; s.M.update({k: list(v) for k, v in mat.items()}); C = np.load(H + f"/out/cut_{D.get('cut', 'C' if d == 'M' else d)}.npz")
        s.top = 4. + min(up, D["proud"]); shift = s.top - 4. - D["proud"]; zp = s.top
        br = {round(zp, 4)}                                                    # thin layers at the top: their faces must be cell faces
        for nme, m, mv in D["parts"]:
            if nme == "GLUE": br |= {round(z + shift, 4) for z in D["glue_z"]}; continue
            zz = np.concatenate([C[f"{nme}|{j}"].reshape(-1, 2) for j in range(24)]); 
            if mv == "m": br |= {round(float(v) + shift, 4) for v in (zz[:, 1].min(), zz[:, 1].max()) if v > 1.5}
        br |= {4., 0.}; br = sorted(b for b in br if b <= zp); br = [b for i, b in enumerate(br) if i == 0 or b - br[i - 1] > .015]
        ze = [-38.]
        for a, b in zip([-38., -20., -8., -3., 0., 2.] , [-20., -8., -3., 0., 2., None]):
            if b is None: break
            hh = {-20.: .8, -8.: .4, -3.: .25, 0.: .15, 2.: .1}[b] / n; k_ = max(1, round((b - a) / hh)); ze += list(a + (b - a) * np.arange(1, k_ + 1) / k_)
        for a, b in zip([2.] + [q for q in br if q > 2.], [q for q in br if q > 2.]): k_ = max(2 if n < 2 else 4, math.ceil((b - a) / (.08 / n))); ze += list(a + (b - a) * np.arange(1, k_ + 1) / k_)
        ze = np.array(ze); re = [0.]; 
        for a, b, hh in ((0, 6, .1), (6, 10, .2), (10, 16, .35), (16, 24, .8), (24, 40, 2.)): k_ = round((b - a) / hh * n); re += list(a + (b - a) * np.arange(1, k_ + 1) / k_)
        s.re, s.ze = np.array(re), ze; s.r, s.z = (s.re[1:] + s.re[:-1]) / 2, (ze[1:] + ze[:-1]) / 2; s.R, s.Z = np.meshgrid(s.r, s.z, indexing="ij")
        left = np.ones(s.R.shape + (24,)); s.occ = {}; s.mat_of = {}
        for nme, m, mv in D["parts"]:
            if nme in drop: continue
            o = np.zeros(left.shape)
            if nme == "GLUE":
                for x0, x1, y0, y1 in D["glue"]:
                    for j in range(24):
                        a = math.radians(15 * (j + .5) + .37); x, y = s.R * math.cos(a), s.R * math.sin(a); o[..., j] = np.maximum(o[..., j], (x > x0) & (x < x1) & (y > y0) & (y < y1) & (s.Z > D["glue_z"][0] + shift) & (s.Z < D["glue_z"][1] + shift))
            else:
                sh = shift if mv == "m" else 0. if mv == "f" else shift * (1 - np.clip((s.R - mv[0]) / (mv[1] - mv[0]), 0, 1))
                for j in range(24):
                    T3 = C[f"{nme}|{j}"]
                    if not len(T3): continue
                    if isinstance(mv, tuple): T3 = T3.copy(); T3[..., 1] += shift * (1 - np.clip((T3[..., 0] - mv[0]) / (mv[1] - mv[0]), 0, 1)); sh = 0.
                    T4 = T3 + [0, float(sh) if not isinstance(sh, np.ndarray) else 0.]; o[..., j] = tri_mask(T4, s.R, s.Z)
            for c_ in D.get('cutaway', {}).get(nme, ()): o *= ~((s.R >= c_[0]) & (s.R < c_[1]) & (s.Z >= c_[2]))[..., None]      # (r0, r1, z): metal taken away above z between the radii
            o *= left; left -= o; s.occ[nme] = o.mean(2); s.mat_of[nme] = m
        if "coat" in D:                                                        # (r, z0, z1): silicone in the air cells under the disc, over chips and leads
            r1, z0, z1 = D["coat"]; q = (s.R < r1) & (s.Z > z0 + shift) & (s.Z < z1 + shift); s.occ["coat"] = q * left.mean(2); s.mat_of["coat"] = "rtv"; left[q] = 0
        g = (s.R > 9.) & (s.Z < 4) & (s.Z > 0); s.occ["glass"] = g * left.mean(2); s.mat_of["glass"] = "glass"; left[g] = 0
        if "lip" in D: l = (s.R > D["lip"][0]) & (s.R < D["lip"][1]) & (s.Z > D["lip"][2]) & (s.Z < D["lip"][3]); s.occ["lip"] = l * left.mean(2); s.mat_of["lip"] = "rtv"; left[l] = 0
        s.air = left.mean(2)
        # outside: below the glass, beyond the outermost solid at that height; below the lowest solid
        sol = (s.air < .7) & (s.Z < 0); far = np.where(sol.any(0), s.R.shape[0] - 1 - np.argmax(sol[::-1], 0), -1); lab = (np.arange(s.R.shape[0])[:, None] > far[None]) & (s.Z < 0)
        s.out = lab; s.act = ~lab; s.id = np.full(lab.shape, -1); s.id[s.act] = np.arange(s.act.sum()); s.n = int(s.act.sum())
        # length of the air gap round every air cell, for its radiation
        a_ = s.air > .5; run = np.zeros(a_.shape); rr = np.zeros(a_.shape); dz, dr = np.diff(s.ze), np.diff(s.re)
        for i in range(a_.shape[0]):
            j = 0
            while j < a_.shape[1]:
                if a_[i, j]:
                    k_ = j
                    while k_ < a_.shape[1] and a_[i, k_]: k_ += 1
                    run[i, j:k_] = dz[j:k_].sum(); j = k_
                else: j += 1
        for j in range(a_.shape[1]):
            i = 0
            while i < a_.shape[0]:
                if a_[i, j]:
                    k_ = i
                    while k_ < a_.shape[0] and a_[k_, j]: k_ += 1
                    rr[i:k_, j] = dr[i:k_].sum(); i = k_
                else: i += 1
        s.gap = np.minimum(np.minimum(np.where(run > 0, run, 9), np.where(rr > 0, rr, 9)), 4.)
        s.wires = (D["wires"], wire_d, wire_k); s.shift = shift

    def build(s, h, Tp, T_up, T_low, h_up=15., h_low=15., Tf=200., eps=.8, crack=0.):
        """crack: m of air between glue and chip"""
        D = s.D; kr = kair(Tf) + 4 * SB * eps * (np.asarray(Tf) + 273.15) ** 3 * s.gap * 1e-3; k = s.air * kr; c = s.air * 700.
        for nme, o in s.occ.items(): kk, cc = s.M[s.mat_of[nme]]; k = k + o * kk; c = c + o * cc
        k = np.maximum(k, 1e-3); kz = k.copy(); (nw, rw, z0, z1), wd, wk = s.wires; z0, z1 = z0 + s.shift, z1 + s.shift
        cond = nw * (wk * math.pi / 4 * (wd * 1e-3) ** 2 + .3 * .1e-6)                      # wire and its sleeve
        if rw is None: q = (s.R > 1.3) & (s.R < 2.3) & (s.Z < z0) & (s.Z > z0 - 4.5) | (s.R < 1.3) & (s.Z <= z0 - 4.5) & (s.Z > z1); a1 = math.pi * (2.3 ** 2 - 1.3 ** 2) * 1e-6; kz = kz + np.where(q, np.where(s.R > 1.3, cond / a1, cond / (math.pi * 1.69e-6)), 0)   # B: beside the pin, then in the stem
        else: kz = kz + ((s.R < rw) & (s.Z < z0) & (s.Z > z1)) * cond / (math.pi * rw * rw * 1e-6)
        re, ze = s.re * 1e-3, s.ze * 1e-3; dr, dz = np.diff(re), np.diff(ze); A = np.pi * (re[1:] ** 2 - re[:-1] ** 2); I, J, V = [], [], []; dg = np.zeros(s.n); b = np.zeros(s.n)
        def link(a, e, g): I.extend((a, e)); J.extend((e, a)); V.extend((-g, -g)); np.add.at(dg, a, g); np.add.at(dg, e, g)
        rm = (re[1:] + re[:-1]) / 2; q = s.act[:-1] & s.act[1:]; g = 2 * np.pi * dz[None] / (np.log(re[1:-1] / rm[:-1])[:, None] / k[:-1] + np.log(rm[1:] / re[1:-1])[:, None] / k[1:]); link(s.id[:-1][q], s.id[1:][q], g[q])
        Rz = dz[None, :-1] / 2 / kz[:, :-1] + dz[None, 1:] / 2 / kz[:, 1:]
        if crack:
            gl = sum(s.occ[n] for n in s.occ if s.mat_of[n] in ("cement", "epoxy")); jt = np.nonzero(gl[2] > .1)[0].min() - 1; f = gl[:, jt + 1]; Rz[:, jt] += np.where(f > 0, crack / kair(Tf if np.ndim(Tf) == 0 else 200.), 0)
        q = s.act[:, :-1] & s.act[:, 1:]; g = A[:, None] / Rz; link(s.id[:, :-1][q], s.id[:, 1:][q], g[q])
        # pan: contact over the tip; elsewhere the still air above the glass (pan up by s.up) or 20 um when flat
        i = np.arange(len(s.r)); tip = s.r < D["rc"]; a = s.id[:, -1]; gp = max(s.up - (s.top - 4.), 0.) * 1e-3
        hh = np.where(tip, h(s.r), 1 / (gp / float(kair(Tp)) + (2e-5 / float(kair(Tp)))) + 4 * SB * .6 * (Tp + 273) ** 3 * (gp > 0)); g = A / (1 / hh + dz[-1] / 2 / kz[:, -1]); dg[a] += g; b[a] += g * Tp; s.gpan = (a, g)
        bu = np.zeros(s.n)                                                     # outside air
        def ext(q, ii, jj, ar, half):
            up = s.Z[ii, jj] > -14.5; hx = np.where(up, h_up, h_low); g = ar / (1 / hx + half); n_ = s.id[ii, jj]; np.add.at(dg, n_, g); np.add.at(bu, n_, g * np.where(up, T_up, T_low))
        for sgn in (1, -1):
            nb = np.zeros_like(s.out); 
            if sgn == 1: nb[:-1] = s.out[1:]
            else: nb[1:] = s.out[:-1]
            ii, jj = np.nonzero(s.act & nb); ext(0, ii, jj, 2 * np.pi * (re[ii + 1] if sgn == 1 else re[ii]) * dz[jj], dr[ii] / 2 / k[ii, jj])
            nb = np.zeros_like(s.out)
            if sgn == 1: nb[:, :-1] = s.out[:, 1:]
            else: nb[:, 1:] = s.out[:, :-1]
            ii, jj = np.nonzero(s.act & nb); ext(0, ii, jj, A[ii], dz[jj] / 2 / kz[ii, jj])
        M = sp.csc_matrix((np.concatenate(V + [dg]), (np.concatenate(I + [np.arange(s.n)]), np.concatenate(J + [np.arange(s.n)]))), (s.n, s.n)); s.vol = (A[:, None] * dz[None])
        return M, b, bu, (c * s.vol)[s.act]

    def w(s, part): o = (s.occ[part] * s.vol)[s.act]; return o / o.sum()
    def field(s, T): f = np.full(s.act.shape, np.nan); f[s.act] = T; return f
    def steady(s, h, Tp=250., T_up=80., T_low=45., q=None, **kw):
        """q: {part: W}. returns temperatures; air's k follows the solved field (3 passes)"""
        Tf = 200.
        for _ in range(3):
            M, b, bu, c = s.build(h, Tp, T_up, T_low, Tf=Tf, **kw); rhs = b + bu
            for p, W in (q or {}).items(): rhs = rhs + s.w(p) * W
            T = splu(M).solve(rhs); f = s.field(T); Tf = np.where(np.isnan(f), 100., f)
        s.Tf = Tf; return T
    def read(s, T): return float(s.w(s.D["read"]) @ T)
    def step(s, h, Tp=200., T0=25., tmax=20., dt=.02, **kw):
        s.steady(h, Tp, T0, T0, **kw); M, b, bu, c = s.build(h, Tp, T0, T0, Tf=110., **kw); lu = splu((sp.diags(c / dt) + M).tocsc()); T = np.full(s.n, T0); y = [T0]; w = s.w(s.D["read"]); goal = T0 + .632 * (Tp - T0)
        while y[-1] < goal and len(y) * dt < tmax: T = lu.solve(c / dt * T + b + bu); y.append(float(w @ T))
        return (len(y) - 2 + (goal - y[-2]) / (y[-1] - y[-2])) * dt if y[-1] >= goal else float("nan")
    def ramp(s, h, rate=2., Tend=250., T0=25., T_up=80., T_low=45., at=(10, 60, 300, 1200), **kw):
        """pan rises at rate from cold, then stays; low by at these times after arriving"""
        M, b, bu, c = s.build(h, 1., T_up, T_low, Tf=180., **kw); w = s.w(s.D["read"]); T = np.full(s.n, T0); t0 = (Tend - T0) / rate; t = 0; res = []; lu = splu((sp.diags(c / .25) + M).tocsc()); lu2 = splu((sp.diags(c / 5.) + M).tocsc()); worst = 0
        while t < t0 + at[-1]:
            big = t >= t0 + 60; d = 5. if big else .25; t += d; Tp = min(T0 + rate * t, Tend); f = min(1, t / 100); amb = T0 + 0 * f
            T = (lu2 if big else lu).solve(c / d * T + b * Tp + bu * (f if True else 1) + (1 - f) * bu * T0 / 60.); res.append((t - t0, Tp - float(w @ T)))
        r = np.array(res); return [float(np.interp(x, r[:, 0], r[:, 1])) for x in at]
