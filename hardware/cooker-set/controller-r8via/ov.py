"""Trip and release of the 15 V cut-off (U53, LTC4365), every tolerance at both ends. python3 ov.py > ov.txt
From the maker's sheet: OV threshold 0.4925 to 0.5075 V, hysteresis 20 to 32 mV. Resistors 1 %, and 100 ppm/K over 60 K, each against the other."""
from itertools import product
LOW, R = (0.4925, 0.5, 0.5075), 0.01 + 100e-6 * 60
for name, top in (("before, 330 k", 330e3), ("now, 348 k", 348e3)):
    k = [1 + top * (1 + s * R) / (10e3 * (1 - s * R)) for s in (-1, 0, 1)]
    trip = LOW[0] * k[0], LOW[1] * k[1], LOW[2] * k[2]; free = (LOW[0] - .032) * k[0], (LOW[1] - .025) * k[1], (LOW[2] - .020) * k[2]
    print(f"{name}: trips at {trip[1]:.1f} V ({trip[0]:.1f} to {trip[2]:.1f}), lets go below {free[1]:.1f} V ({free[0]:.2f} to {free[2]:.1f}); a 15 V +-3 % adapter gives up to 15.45: {'always lets go' if free[0] > 15.45 else 'may stay off until unplugged'}")
top = trip[2]
print(f"What stands behind it at {top:.1f} V:")
for part, limit in (("C9, C1 UCD1E101MCL6GS", 25), ("C13, C15, C122, C4 CL31A106KAHNNNE", 25), ("C14, C123, C5, C85 0603 X7R", 50), ("C86 CL10A105KB8NNNC", 50), ("U1, U2, U51 TPS62933, in use", 30), ("Q3, Q4 AO3400A", 30), ("U14 AD8436", 36),
                    ("D9 SS14", 40), ("U16 TLV76050, in use", 30), ("sounder CPI-2825", 24)):
    print(f"  {part}: {limit} V, {limit - top:.1f} to spare")
for what, v, limit in (("EN of the three converters, 100 k over 12.1 k", top * 1.02 * 12.1 / 112.1, 5.5), ("U8's input BLW_PG, 20 k over 4.7 k, on a part for 5.5 V inputs", top * 1.02 * 4.7 / 24.7, 5.5), ("U15's input 3, 100 k over 12.1 k, supply 3.2 at least", top * 1.02 * 12.1 / 112.1, 3.2)):
    print(f"  {what}: {v:.2f} V, {limit} allowed")
