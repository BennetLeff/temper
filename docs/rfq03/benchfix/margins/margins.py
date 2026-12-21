#!/usr/bin/env python3
"""Items 2, 3, 5 and the split-rail fault cases. Constants are datasheet / netlist values (README lists them)."""
import itertools, numpy as np

print("== bias faults (item 1)")
VREF431 = 1.24
src_nom = VREF431 * (1 + 6.2 / 10)
ls_hi = 17.0 * 1.025; hs_hi = 16.91 * 1.015
par = lambda *r: 1 / sum(1 / x for x in r)
up = 2.495e3                                        # R72 || R75, p -> source node
dn = par(16.2e3, 14.42e3, 17.68e3)                  # source node -> n
for name, iload in (("no HOT5 load", 0.0), ("U3 load 13.75 mA", 13.75e-3)):
    # U16 open: node voltage above n; U3 draws from p into source node until it drops out
    vsrc = dn * (ls_hi / up + iload) / (1 + dn / up)
    vsrc = min(vsrc, ls_hi - (2.0 if iload else 0.0))
    print(f"U16 open, {name}: VGS off = {-vsrc:.1f} V, on = {ls_hi - vsrc:.1f} V (static limit +/-20 V)")
    assert vsrc < 20
print(f"U16 short: VGS on = +{ls_hi:.2f} V (<= +20), off = 0 V; U14 VDD {ls_hi:.2f} V (rec 18, abs 20); U3 VIN {ls_hi:.2f} V (36)")
print(f"nominal split: +{17.0 - src_nom:.2f} / -{src_nom:.2f} V; high side +{16.91 - src_nom:.2f} V, max +{hs_hi - src_nom:.2f} V")
assert ls_hi <= 18.0

print("\n== snubbers C12/13/19/20 (item 2): 1 nF C0G, no series resistor")
for i_sw in (20, 40):
    print(f"ZVS turn-off at {i_sw} A: dv/dt <= {0.42 * i_sw / 1e-9 / 1e9:.0f} V/ns per snubber share")
for name, irms in (("ZVS", 0.6), ("hard switched", 1.4)):
    p = irms ** 2 * 0.1
    print(f"{name}: {irms} A rms, ESR 0.1 ohm -> {p*1e3:.0f} mW, rise {p*60:.0f}-{p*100:.0f} K at 60-100 K/W (assumed)")
    assert p * 100 <= 25

print("\n== R5 1 mOhm WSK2512 (item 3): 1 W to 70 C, linear to 0 at 170 C")
for it in (13, 15, 17, 19, 28):
    p = it ** 2 * 1.02e-3
    print(f"tank {it} A: {p:.2f} W; element ambient must stay below {170 - 100 * p:.0f} C")
    assert p < 1.0
R5 = 1e-3; VOS = 6e-3
def trip(sr1, sr2, st, sb, vos, r5):
    a = 10 * sr2 / (10 * sr1 + 10 * sr2)          # share of the 2.5 V ref at OCP_NODE
    b = 11.7 * sb / (12.6 * st + 11.7 * sb)
    return (2.5 * (a - b) + vos) / (r5 * (1 - a))
nom = trip(1, 1, 1, 1, 0, R5)
res = [trip(*[1 + s * 0.0015 for s in c[:4]], 0, R5) for c in itertools.product((-1, 1), repeat=4)]   # 0.1 % + 25 ppm x 20 K
allc = [trip(*[1 + s * 0.0015 for s in c[:4]], c[4] * VOS, R5 * (1 + c[5] * 0.03)) for c in itertools.product((-1, 1), repeat=6)]
kelvin = 14e-3 * 0.116 / R5
print(f"trip nominal {nom:.1f} A; resistors only {min(res):.1f}..{max(res):.1f} A; all corners {min(allc):.1f}..{max(allc):.1f} A "
      f"(Vos +/-{VOS*1e3:.0f} mV, R5 +/-3 %); Kelvin IR lowers trip by ~{kelvin:.1f} A")
print(f"zero-current check: V(OCP_NODE) - V(OCP_THRESH) = {2.5*(0.5-11.7/24.3)*1e3:.1f} mV nominal")
assert 85 < nom < 100

print("\n== regulators (item 5): MIC5233 SOT-23-5, theta-JA 235 K/W, TJ 125 C")
def reg(name, vin, vout, iload, ig):
    p = (vin - vout) * iload + vin * ig
    print(f"{name:22s} VIN {vin:.2f} V, {iload*1e3:.2f} mA: {p*1e3:.0f} mW, +{p*235:.0f} K, board <= {125 - p*235:.0f} C")
    return p
assert reg("U3 nominal", 14.99, 5.0, 13.75e-3, 0.30e-3) * 235 < 40
assert reg("U3 worst", 15.46, 4.9, 13.75e-3, 0.30e-3) * 235 < 40
assert reg("U3 with U16 short", 17.43, 4.9, 13.75e-3, 0.30e-3) * 235 < 45
assert reg("U37-U39 worst", 17.43, 3.3, 2.92e-3, 0.10e-3) * 235 < 15

print("\n== F1 KLDR015 clearing I2t against line copper (2.64 mm x 70 um neck, from sourcing/README.md; adiabatic)")
A = 2.64e-3 * 70e-6                                   # m2
k = 3.45e6 / (1.72e-8 * 0.0039)                        # c_v / (rho20 * alpha)
for name, i2t in (("melting", 200.5), ("total clearing", 2248.0)):
    T1 = 40.0
    T2 = 20 + ((1 + 0.0039 * (T1 - 20)) * np.exp(i2t / A ** 2 / k) - 1) / 0.0039
    print(f"{name} {i2t:.0f} A2s: neck {T1:.0f} -> {T2:.0f} C   (BR1 rating 510 A2s: {'within' if i2t < 510 else 'EXCEEDED'})")
