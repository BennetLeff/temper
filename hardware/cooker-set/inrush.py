"""s57 plug-in surge: peak current, I2t, bus peak, and how long the bus stays above the firmware limit.
Standard library only; about 10 s. Calculated from part values, not measured.

Line at phase theta -> source L and R -> BR1 (2 x 1.0 V) -> 20.4 uF +10 % film bus, D3 + D17 clamp, 357 k bleed.
The bus is discharged at plug-in. The choke's leakage (about 8 uH) is left out, which overstates the current. The X
capacitors (2 x 1.0 uF) are left out too; they add some I2t in F1, up to about 25 % in the damped cases.
"""
import math

C = 20.4e-6 * 1.1                              # C5, C6: 10 uF each since 2026-12-29
C_LOW = 20.4e-6 * 0.9
BLEED = 1 / (1 / 440e3 + 1 / 1895.8e3)        # R3 + R4, R26..R30
VBR, RCL = 335.2, (466.8 - 335.2) / 129.8      # 2 x 30KPA150CA: min breakdown, slope to 233.4 V at 129.8 A each
VBR_MAX = 370.6                                # above the 2 x 184.36 V maximum breakdown: overstates peak and bleed
LIMITS = [("F1 KLDR025 melting", 226.0), ("F1 CCMR020 melting, lowest estimate", 56.0)]
BR1_I2T, BR1_T = 510.0, 8.3e-3                 # GBJ2510 at 8.3 ms; a short pulse is scaled as I2 x sqrt(t)
CAP_PEAK = 2 * 850.0                           # C5 + C6 pulse rating: 85 V/us x 10 uF
FW_LOW, FW_HIGH = 217.1, 244.8                 # 1210 mV over-range limit with D-11's 6 %
OVP_LOW = 271.85
PS2_START = 1.5                                # MPM-20-24 set-up, typical at 115 VAC full load: bus sensing appears


def surge(vrms, theta, L, R, dt=2e-8, vbr=VBR, C=C):
    w = 2 * math.pi * 60
    i = v = t = pk = i2t = vpk = e = 0.0
    while t < 9e-3:
        src = vrms * math.sqrt(2) * math.sin(theta + w * t) - 2.0
        i += (src - v - R * i) / L * dt
        if i <= 0:
            i = 0.0
            if t > 0 and src < v and theta + w * t > math.pi / 2:
                break
        ic = max(0.0, (v - vbr) / RCL)
        v += (i - ic) / C * dt
        e += v * ic * dt
        i2t += i * i * dt
        pk, vpk, t = max(pk, i), max(vpk, v), t + dt
        if pk and i == 0:
            dt = 1e-6
    if v > vbr:                                 # what the clamp takes after the rectifier stops conducting
        e += C * (v * v - vbr * vbr) / 2
    return pk, i2t, vpk, e


def above(vpk, limit):
    return max(0.0, C * BLEED * math.log(vpk / limit)) if vpk > limit else 0.0


CASES = [("2 uH, no resistance (bound)", 2e-6, 0.0), ("2 uH, 60 mOhm", 2e-6, 0.06), ("10 uH, 60 mOhm", 10e-6, 0.06),
         ("100 uH inlet filter, 60 mOhm", 100e-6, 0.06), ("50 uH, 300 mOhm (ordinary outlet)", 50e-6, 0.3)]
print("Plugged in at the line crest")
print(f"{'source':36s} {'V rms':>5s} {'A peak':>7s} {'A2s':>6s} {'bus V':>6s} {'clamp J':>8s} {'s > limit':>9s}")
worst = (0, 0)
for name, L, R in CASES:
    for vrms in (120, 132, 140):
        pk, i2t, _, e = surge(vrms, math.pi / 2, L, R)
        vpk = surge(vrms, math.pi / 2, L, R, vbr=VBR_MAX)[2]
        worst = max(worst[0], pk), max(worst[1], i2t)
        print(f"{name:36s} {vrms:5d} {pk:7.0f} {i2t:6.2f} {vpk:6.0f} {e:8.3f} {above(vpk, FW_LOW):9.1f}")
print(f"\nWorst peak {worst[0]:.0f} A = {worst[0] / CAP_PEAK:.0%} of C5 + C6's pulse rating")
for name, lim in LIMITS:
    print(f"Worst I2t {worst[1]:.2f} A2s = {worst[1] / lim:.1%} of {name} ({lim:.0f} A2s)")
low = [surge(140, math.pi / 2, L, R, vbr=VBR_MAX, C=C_LOW) for _, L, R in CASES]
print(f"Capacitors 10 % low instead, 140 V: at most {max(q[0] for q in low):.0f} A, bus {max(q[2] for q in low):.0f} V")
br1 = 2 * worst[1] / worst[0] ** 2             # half-sine of the same peak and I2t
print(f"BR1 GBJ2510: {br1 * 1e6:.0f} us pulse, {worst[1] / (BR1_I2T * math.sqrt(br1 / BR1_T)):.0%} of its I2t rating scaled to that length")
assert worst[0] < 0.5 * CAP_PEAK and worst[1] < 0.1 * min(l for _, l in LIMITS)

print("\nShare of random plug-ins with the bus still over the firmware limit when sensing appears "
      f"({PS2_START} s)")
n = 60
for name, L, R in CASES[1:]:
    for vrms in (120, 140):
        out = []
        for lim in (FW_HIGH, FW_LOW):
            hit = sum(above(surge(vrms, math.pi * (k + 0.5) / n, L, R, 1e-7)[2], lim) > PS2_START for k in range(n))
            out.append(hit / n)
        print(f"  {name:36s} {vrms:5d} V  {out[0]:.0%} to {out[1]:.0%}")
