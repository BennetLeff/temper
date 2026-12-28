#!/usr/bin/env python3
"""The cast ring, the spring, tilt and drop. ~/.local/share/temper/cadenv/bin/python ring.py > ring.txt (1 min)
Ring: a sheet of revolution, 0.5 thick, true lengths and angles (no small-slope shortcut), least energy, followed step by step as the cap moves, so it stays in the bend it really gets into."""
import math, os, sys
sys.dont_write_bytecode = True
import numpy as np
from scipy.optimize import least_squares
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); import sensor as S
NU, AL, N = .49, 2.7e-4, 36
A0, B0, T0 = S.RC + .05, S.OUT, S.RT
TOP_IN, TOP_OUT = -(S.ROLL + S.T + .03), -S.BOND                       # ring's top at the cap's rim (cap level) and at the wall, under the glass's top


class Ring:
    def __init__(s, dip=S.DIP, roll=S.ROLL, up0=0., E=1.5, relaxed=False, t=T0):
        """glued with the cap up0 over the glass and the middle dip down. relaxed: has forgotten that it was cast flat"""
        s.t, s.E = t, E; x = np.linspace(0, 1, N + 1); s.din = -(roll + S.T + .03); h = s.din + up0 - TOP_OUT
        r = A0 + (B0 - A0) * x; z = h * (1 - x) - 4 * dip * x * (1 - x); d = np.hypot(np.diff(r), np.diff(z)); s.L = d.copy(); s.r0 = r.copy()
        s.ph = np.arctan2(np.diff(z), np.diff(r)); s.end = (-math.atan(roll / (S.RC - S.FLAT)), s.ph[-1]); s.x = np.stack([r, z]); s.up = up0
        s.ref = np.diff(np.r_[s.end[0], s.ph, s.end[1]]) if relaxed else np.zeros(N + 1); s.ref[0] = s.ref[-1] = 0. if not relaxed else s.ref[0]
        if relaxed: s.ref = np.diff(np.r_[s.end[0], s.ph, s.end[1]])
        s.rm = (r[1:] + r[:-1]) / 2; s.B = E * t / (1 - NU ** 2); s.D = E * t ** 3 / 12 / (1 - NU ** 2)
    def res(s, y, up, dT):
        r = np.r_[s.r0[0], y[:N - 1], s.r0[-1]]; z = np.r_[s.din + up - TOP_OUT, y[N - 1:], 0.]; dr, dz = np.diff(r), np.diff(z)
        er = np.hypot(dr, dz) / s.L - 1 - AL * dT; et = (r[1:] + r[:-1]) / 2 / s.rm - 1 - AL * dT; p = np.arctan2(dz, dr)
        ls = np.r_[s.L[0] / 2, (s.L[1:] + s.L[:-1]) / 2, s.L[-1] / 2]; k = (np.diff(np.r_[s.end[0], p, s.end[1]]) - s.ref) / ls
        w = np.sqrt(2 * math.pi * s.rm * s.L * s.B); wk = np.sqrt(2 * math.pi * s.r0 * ls * s.D); s.str = (er + AL * dT, k)
        return np.r_[w * (er + NU * et), w * math.sqrt(1 - NU ** 2) * et, wk * k]
    def go(s, up, dT=0., kick=0.):
        y0 = np.r_[s.x[0][1:-1], s.x[1][1:-1] + kick * np.sin(np.linspace(0, math.pi, N + 1))[1:-1] + (up - s.up) * np.linspace(1, 0, N + 1)[1:-1]]
        q = least_squares(s.res, y0, args=(up, dT), method="trf", xtol=1e-11, ftol=1e-13, gtol=1e-11, max_nfev=400); y = q.x; e = 1e-5
        s.x = np.stack([np.r_[s.r0[0], y[:N - 1], s.r0[-1]], np.r_[s.din + up - TOP_OUT, y[N - 1:], 0.]]); s.up = up
        f = -float(q.fun @ (s.res(y, up + e, dT) - s.res(y, up - e, dT)) / 2 / e); s.res(y, up, dT); a, k = s.str
        km = np.maximum(abs(k[1:]), abs(k[:-1])); s.strain = 100 * float(np.max(np.abs(a) + km * s.t / 2)); s.stretch = 100 * float(a.max())
        s.high = float(s.x[1].max() + TOP_OUT); s.energy = float(q.fun @ q.fun / 2); return f          # N on the cap, up is plus; MPa and mm make N
    def path(s, ups, dT=0.): return [s.go(u, dT) for u in ups]


def walk(s, a, dT=0., n=.1):
    m = max(1, round(abs(a - s.up) / n))
    for u in np.linspace(s.up, a, m + 1)[1:]: f = s.go(u, dT)
    return f


# checks
FL = TOP_OUT + S.T + .03
g = Ring(dip=0, roll=0, up0=FL, E=2.5); g.end = (g.ph[0], g.ph[-1]); g.ref[:] = 0; k = -g.go(g.up + .002) / .002
a, b = A0, B0; q = lambda r: r * r * math.log(r); dq = lambda r: 2 * r * math.log(r) + r
M = np.array([[1, math.log(b), b * b, q(b)], [0, 1 / b, 2 * b, dq(b)], [0, 1 / a, 2 * a, dq(a)], [1, math.log(a), a * a, q(a)]]); kp = abs(np.linalg.solve(M, [0, 0, 0, 1.])[3]) * 8 * math.pi * g.D
print(f"check, small push on a flat ring: {1e3 * k:.0f} N/m, handbook plate {1e3 * kp:.0f}, {100 * (k / kp - 1):+.0f} %"); assert abs(k / kp - 1) < .06
g = Ring(dip=0, roll=0, up0=FL, E=2.5, t=.02); F = -walk(g, 3.); c = (B0 - A0); h = 3. + g.din - TOP_OUT; l0 = g.L.sum(); l = math.hypot(c, h); cone = g.E * g.t * (l / l0 - 1) * 2 * math.pi * (a + b) / 2 * h / l
print(f"check, thin ring pulled 3 up: {F:.3f} N; free strip {cone:.3f}, strip held in its width {cone / (1 - NU ** 2):.3f}: must lie between"); assert cone * .85 < F < cone / (1 - NU ** 2)

print("\n1. Which way does it bend? Glued, let go (cap to 1.0 up), then pressed level with the glass 3 times, cold and 210 K hotter. Ring's highest point over the glass's top; the pan is 0.36 off at worst (its bow, SPEC), and touching it would heat the ring and hold the cap off")
bad = 0
for name, kw in ((f"as drawn: {S.DIP} down, rim rolled 0.3", {}), ("  the same, forgets it was cast flat", dict(relaxed=True)), ("  dent only 0.3", dict(dip=.3)), ("  aged, 4 times stiffer", dict(E=6.)), ("PLANTED: no dent, flat rim, cap level", dict(dip=0., roll=0.)), ("PLANTED: glued with the cap 0.9 up, flat rim, no dent", dict(dip=0., roll=0., up0=.9)), ("PLANTED: dent upward", dict(dip=-.5, roll=0.))):
    h = []; ff = []
    for dT in (0., 210.):
        s = Ring(**kw); walk(s, 1.0)
        for _ in range(3): walk(s, 1.0); f = walk(s, 0., dT if s.up <= .5 else 0.)
        h.append(s.high); ff.append(f)
        s2 = Ring(**kw); walk(s2, 1.0, dT); walk(s2, 0., dT); s2.go(0., dT, kick=1.2); h.append(s2.high)      # pushed up from below by 1.2, let go: does it stay up?
    ok = max(h) < 0; bad += ("PLANTED" in name) and ok; print(f"  {name:56s} cold {h[0]:+.2f}, hot {h[2]:+.2f}   after being pushed up by hand: {h[1]:+.2f}, {h[3]:+.2f}   " + ("one shape only, hangs clear" if ok else "CAN STAND UP"))
    if "PLANTED" not in name: assert ok, name
print("  planted faults found" if not bad else f"  {bad} planted faults NOT found")

print("\n2. Its force on the cap, N (minus: pulls down), by the cap's height over the glass"); ups = (1.4, 1.0, .5, 0., -.5, -1.0, -2.5); print("  " + " " * 34 + "".join(f"{u:8.1f}" for u in ups) + "   greatest strain % at 1.0 / -1.0 / -2.5"); RF = {}
for n, E, dT, rel in (("new, cold", 1.5, 0., False), ("new, 210 K hotter", 1.5, 210., True), ("2.5 MPa, cold", 2.5, 0., False), ("aged 4 times stiffer, cold", 6., 0., True), ("aged 4 times stiffer, hot", 6., 210., True)):
    v, st = [], []; s = Ring(E=E, relaxed=rel); walk(s, 1.0, dT); walk(s, 1.4, dT)
    for u in ups: v.append(walk(s, u, dT)); st.append(s.strain)
    RF[n] = v; print(f"  {n:34s}" + "".join(f"{x:8.2f}" for x in v) + f"   {st[1]:.0f} / {st[5]:.0f} / {st[6]:.0f}"); need = max(st) if "aged" in n else 0

print("\n3. With the spring, 213 N/m, 25.4 free, 16.0 at rest")
SP = lambda up: 213e-3 * (25.4 - 16.0 + 1.0 - up)
lo = min(.9 * SP(.5) + v[2] for v in RF.values()); hi = max(1.1 * SP(0) + v[3] for v in RF.values()); lo2 = min(.9 * SP(0) + v[3] for v in RF.values()); back = min(.9 * SP(1.) + v[1] for v in RF.values()) - .03
print(f"  on the pan, spring +-10 %, all ages and heats: level {lo2:.2f} to {hi:.2f} N, pan 0.5 up in its middle from {lo:.2f}. Need 1 to 3: {'PASS' if lo >= 1 and hi <= 3 else 'FAIL'}")
print(f"  comes back up by itself: at 1.0 up at least {back:.2f} N left over ring and weight: {'PASS' if back > .3 else 'FAIL'}. The stop at 1.0 is the head's web, so more only presses it there")
f5 = [.9 * (213e-3 * 9.4) + 5 * v[1] for v in RF.values()]; print(f"  planted, a ring 5 times as stiff: {min(f5) - .03:.2f} N left: {'found' if min(f5) < .33 else 'NOT found'}")

print("\n4. Tilt, pan or cap out of true by a whole degree"); F = SP(0); th = .0175
kax = max(abs(RF['aged 4 times stiffer, cold'][3] - RF['aged 4 times stiffer, cold'][2]) / .5, abs(RF['aged 4 times stiffer, cold'][4] - RF['aged 4 times stiffer, cold'][3]) / .5); mr = kax * 4.5 ** 2 / 2 * th * 2
for n, E, Y in (("new, cold", 3600., 118.), ("250 C", 300., 12.)):
    e = E / (1 - .4 ** 2); a = (3 * F * 1.5 / 4 / e) ** (1 / 3); p = 1.5 * F / math.pi / a ** 2; a2 = max(a, math.sqrt(F / math.pi / Y)); m = F * (1.5 * th + a2) + mr
    print(f"  dome {n}: touches over {a2:.2f} radius ({p:.0f} MPa peak by Hertz, holds about {Y:.0f}): to turn it {m:.2f} N mm with the aged ring's {mr:.2f}; the pan has {F * .8:.2f}: {F * .8 / m:.1f} times")
for off in (0., .2, .3, .4):
    m = F * (2.5 * th + a2 + off) + mr; print(f"  filed by hand, dome radius 2.5 in place of 1.5, {off:.1f} off the axis, 250 C: to turn it {m:.2f}, the pan has {F * .8:.2f}: {F * .8 / m:.2f} times" + ("" if F * .8 / m > 1.05 else ": NOT enough")); assert (F * .8 / m > 1.05) == (off < .35)
print(f"  dome crept quite flat, 0.6 radius: {F * .8 / (.3 * F * .7 + mr):.1f} times (rubs instead of rolls)")

print("\n5. One kg from 150 mm, on the cap"); v = math.sqrt(2 * 9.81 * .15); m = (S.parts()["stem_PEEK"].volume * 1.3e-3 + 8.23 * 4.5e-3 + .6 + 122.4 * 7.9e-3 / 3 + .1) * 1e-3; W = .5 * m * v * v
for n, e, y in (("cold", 3.6e9, 118e6), ("250 C", .3e9, 12e6)):
    ar = math.pi * .6e-3 ** 2; f = v * math.sqrt(e * ar / 4e-3 * m); print(f"  {n}: moving parts {1e3 * m:.2f} g at {v:.2f} m/s: {f:.0f} N, {f / ar / 1e6:.0f} MPa in the pin, holds {y / 1e6:.0f}: " + ("holds" if f / ar < y else f"it squashes, {1e3 * W / (y * ar):.2f} mm shorter; the spring takes that up"))
print(f"  then the stem flies on {1e3 * W / SP(-1.5):.1f} mm down, it has {S.STROKE:.1f} from rest and about 4 to the lid's spigot; the glass, sinking 2, meets only rubber: check.py")
print(f"\n6. Ring's pull on the bond at the wall: {max(abs(x) for v in RF.values() for x in v[:4]):.2f} N over {2 * math.pi * 8.99 * .9:.0f} mm2 = {max(abs(x) for v in RF.values() for x in v[:4]) / (2 * math.pi * 8.99 * .9) * 1e3:.0f} kPa; its cure shrinkage, 1 % on 1.5 MPa rubber, 0.02 MPa on the glass")
