"""What the s59 board and its firmware can resolve of the pan's R and L. python3 meas.py > meas.txt  (1 min, one process, seed 11)
Follows n21_binding.c / n21_signal.c / input_limits.c: 625 us slots against a free-running 60 Hz line; VBUS from the ESP32's own converter;
tank current from the AD8436 through a 12-bit converter; lag from one captured edge a slot; R = 0.9 Vline/Irms cos(lag) (r_lag_ohm).
Tags: C from the code or the parts' sheets as quoted in the repository; G guess."""
import numpy as np
rng = np.random.default_rng(11)
C = 0.35e-6; K = 0.900316
def tank(f, L, R):
    w = 2*np.pi*f; X = w*L - 1/(w*C); return np.hypot(R, X), np.arctan2(X, R)
def halves(n, f, L, R, Vrms=120., off_a=0.0, gI=1., gV=1., v0=0., dly=0., harm=True, noise=True):
    """n half cycles -> firmware's R and X from each"""
    Z, ph = tank(f, L, R); T = 1/120.; out = np.empty((n, 2)); t = rng.uniform(0, 625e-6)
    w = 2*np.pi*f
    if harm:                                            # third harmonic of the square wave: adds to the rms and shifts the zero
        Z3, p3 = tank(3*f, L, R); h3 = Z/(3*Z3)
        th = np.linspace(-.5, .5, 4001); i = np.sin(th) + h3*np.sin(3*(th+ph) - p3); hz = np.interp(0., i, th); rmsx = np.sqrt(1 + h3**2)
    else: hz, rmsx = 0., 1.
    for k in range(n):
        ts = np.arange(t, T, 625e-6); t = ts[-1] + 625e-6 - T
        env = np.sin(np.pi*ts/T); v = Vrms*2**.5*env; I = K*v/Z*rmsx                         # rms of the carrier in each slot
        pk = np.maximum(I*2**.5, 1e-3)
        zc = np.arcsin(np.clip(off_a/pk, -1, 1))                                              # comparator offset over the slope
        tick = 2*np.pi*f*12.5e-9
        lag = ph - hz + zc + dly*w
        if noise:
            v = v + rng.normal(0, .35, ts.size); I = I + rng.normal(0, .010, ts.size)          # 1.5 mV on the frame mean (G); AD8436 noise (G)
            I = np.round(I/ .01343)*.01343                                                     # 1 count of 4096 over 3.3 V at 60 mV/A (C)
            lag = np.round((lag + rng.normal(0, .3*tick, ts.size))/tick)*tick
        v = v*gV + v0; I = I*gI
        ed = np.concatenate([[0], .5*(ts[1:]+ts[:-1]), [T]]); wt = np.diff(ed)/T
        ok = I >= 2.0
        if ok.sum() < 4: out[k] = np.nan; continue
        Ir = np.sqrt(np.sum(wt*I**2)); Vl = v.max()*2**-.5; phm = lag[ok].mean()
        zm = K*Vl/Ir; out[k] = zm*np.cos(phm), zm*np.sin(phm)
    return out
pans = {"clad 430, 220": (50e-6, 4.1), "carbon steel, 220": (40e-6, 2.8), "cast iron, 220": (48e-6, 3.9), "clad 430, 160": (60e-6, 2.6)}
print("== 1. Random part. One sigma of R and X as the firmware forms them (r_lag_ohm), after averaging 1 s (120 halves)")
for n, (L, R) in pans.items():
    for f in (42e3, 50e3, 60e3):
        Z, ph = tank(f, L, R)
        if np.degrees(ph) < 30: continue
        o = halves(6000, f, L, R); s1 = o.std(0)/R*100; m = o.reshape(-1, 120, 2).mean(1).std(0)/R*100
        print(f"  {n:18s} {f/1e3:.0f} kHz: lag {np.degrees(ph):4.1f} deg, {K*120/Z:4.1f} A | per half cycle R {s1[0]:.2f} %, X {s1[1]:.2f} % of R | 1 s mean R {m[0]:.3f} %, X {m[1]:.3f} %")
print("\n== 2. Fixed part: shift of R (and of L) against the ideal sine, noise off")
L, R = pans["clad 430, 220"]
def shift(f, **k):
    a = halves(400, f, L, R, harm=False, noise=False).mean(0); b = halves(400, f, L, R, noise=False, **k).mean(0); w = 2*np.pi*f
    return 100*(b[0]/a[0]-1), 100*(b[1]-a[1])/(w*L)
for lab, k in (("third harmonic of the bridge, not corrected", {}), ("+ zero-crossing comparator 6.2 mV off = 0.41 A (its limit)", dict(off_a=.41)), ("+ 20 ns of delay not known", dict(dly=20e-9)),
               ("+ bus reading 1 % high in gain", dict(gV=1.01)), ("+ bus reading 1 V high", dict(v0=1.)), ("+ current reading 0.5 % high", dict(gI=1.005))):
    print(f"  {lab:62s}: " + "; ".join("%.0f kHz R %+5.2f %%, L %+5.2f %%" % ((f/1e3,)+shift(f, **k)) for f in (45e3, 60e3)))
print("\n== 3. The same offset at different line voltages and frequencies: does a one-time trim hold? R read / true, 0.41 A of offset, harmonic in")
for V in (108, 120, 126):
    print(f"  {V} V: " + ", ".join(f"{f/1e3:.0f} kHz {halves(400, f, L, R, Vrms=V, off_a=.41, noise=False).mean(0)[0]/R:.4f}" for f in (42e3, 45e3, 50e3, 60e3)))
print("\n== 4. What one degree of lag, or 1 % of the resonant capacitors, is worth")
for f in (42e3, 45e3, 50e3, 60e3):
    Z, ph = tank(f, L, R); print(f"  {f/1e3:.0f} kHz, lag {np.degrees(ph):.0f}: 1 deg = {100*np.tan(ph)*np.radians(1):.2f} % of R; capacitors 1 % = {1/((2*np.pi*f)**2*L*C):.2f} % of L")
print("\n== 5. R from power and current instead (wall watts x efficiency / I^2): no lag in it. Wall sensor and current each to 0.3 % (G):", f"{np.hypot(.3, .6):.2f} % of R, fixed or slow")
print("\n== 6. Slow drift over an hour as the boards warm by 30 K (G unless marked)")
d = {"bus divider and isolation amplifier, 60 ppm/K": .18, "ESP32 converter gain (its accuracy is only stated as +/-50 mV [C])": .5, "AD8436 and burden, 60 ppm/K": .18, "LM4040 reference, 50 ppm/K": .15, "comparator delay and offset, 5 ns and 0.05 A": .35}
for k, v in d.items(): print(f"  {k}: {v:.2f} % of R")
t = np.sqrt(sum(v*v for v in d.values())); print(f"  together {t:.2f} % of R = {t/.06:.0f} K on clad 430, {t/.075:.0f} K on iron, {t/.25:.0f} K on carbon steel at the slopes of em.txt; capacitors at -200 to -300 ppm/K and 30 K: {.75:.2f} % of 1/(wC)")
