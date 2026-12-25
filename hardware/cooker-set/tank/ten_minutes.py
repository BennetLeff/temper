#!/usr/bin/env python3
"""H1 for ten minutes and with the 15 V adapter on the cord: the firmware's own loop, 72,000 half cycles a pan, 88 uH, 7 + 7 capacitors.
The pan does not warm up in this model, and the line stays at 120 V. The average leaves out the first two minutes.
Run: python3 ten_minutes.py > ten_minutes.txt. Needs cc."""
import numpy as np
import loop_check as lc
t = lc.t
ADAPTER_W = 55.0                                                        # 48 W of load at 88 %, firmware/test/test_n21_binding.c; the firmware counts 0.65 A, because it draws in pulses (wall_wave.txt)
L, C = 88, 0.35
ref = {k: v[::10][50:100] for k, v in t.SETS["published"].items()}      # cast iron, 220 mm base, the 50 draws of values_1800.py
tab = lc.tables(ref, L, C)


def go(*flags):
    r = lc.run(lc.build("-DWALL_A=15.0f", "-DWALL_SENSOR=0.02", *flags), tab, 28, 30)
    return r, np.where(r[:, 0] == 0, r[:, 1] / t.ETA + t.AUX, 0)


bad = 0
print("reference pan, 50 draws                          | lowest tenth, median W | 1710 W or more | most A on the cord")
for name, flags, extra in (("20 s, power board only (values_1800.txt)", (), 0.0), ("10 min, power board only", ("-DHALVES=72000",), 0.0),
                           ("10 min, with the adapter on the cord", ("-DHALVES=72000", "-DOUTSIDE_A=0.65"), ADAPTER_W)):
    r, w = go(*flags)
    w = np.where(w > 0, w + extra, 0)
    print(f"{name:48s} | {np.percentile(w, 10):8.0f} {np.median(w):8.0f}      | {100 * np.mean(w >= 1710):8.0f} %     | {w.max() / 120:.2f}")
    bad += np.mean(w >= 1710) < 0.95 or w.max() / 120 > 15 or np.any(r[:, 0] > 0) and np.mean(r[:, 0] > 0) > 0.03
print("PASS" if not bad else "FAIL")
raise SystemExit(bool(bad))
