#!/usr/bin/env python3
"""Checks bringup.py's arithmetic and refusals on made-up readings. Builds nothing."""
import os, sys, tempfile
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bringup as B

B.FILE = os.path.join(tempfile.mkdtemp(), "r.json")
OFF, GAIN = 3.0, 1.02       # a board that reads 3 mV high at zero and 2 % low in slope


def refused(f, *a):
    try:
        f(*a)
    except SystemExit as e:
        assert str(e).startswith("STOP"), e
        return
    raise AssertionError(f"accepted {f.__name__}{a}")


r = dict(coil_max_c=105, rms_true_a=22, rms_read_a=21.8, ct_zero_mv=1648, meter_error_v=0.5, trips_ok=1, ct_zc_inverted=1)
for p in B.POINTS:
    r[f"v{p}_meter"], r[f"v{p}_mv"] = p, B.ZERO_MV + OFF + B.MV_PER_V * p / GAIN
off, gain, bound = B.calibration(r)
assert (off, gain) == (3000, 1020000) and abs(bound - 0.5 * 4166.7 / GAIN) < 2, (off, gain, bound)
B.settings("inhibited", {})
refused(B.settings, "bench", r)                                    # no reviewer yet
for n, v in r.items():
    B.put(n, str(v))
B.put("reviewer_bench", "A")
bench = B.settings("bench", B.load())
assert "TEMPER_POWER_VBUS_GAIN_PPM=1020000" in bench and "TEMPER_POWER_CT_ZC_INVERTED=y" in bench
refused(B.settings, "bench", {**B.load(), "reviewer_bench_firmware": "old"})
refused(B.put, "ct_zc_inverted", "0.5")
refused(B.settings, "cook", B.load())
for n, v in dict(vsw_delay_ns=90, ct_zc_delay_ns=-20, mains_bound_uv=9000, reviewer_mains="A").items():
    B.put(n, str(v))
cook = B.settings("cook", B.load())
assert "TEMPER_POWER_VBUS_ERROR_BOUND_UV=9000" in cook
refused(B.settings, "cook", {**B.load(), "mains_bound_uv": 1000.0})
assert "TEMPER_POWER_F_MAX_HZ=60000" in cook and "TEMPER_POWER_F_MAX_HZ=50000" in bench
assert "TEMPER_POWER_F_MAX_HZ=60000" in B.settings("cook", {**B.load(), "f_max_hz": 45000})
assert "TEMPER_POWER_CALIBRATED=y" in cook and "TEMPER_BENCH_COOKER=y" in cook
# s59: the wall sensor is always on; the coil limit starts at 17.5 A and rises only with a new release
assert "TEMPER_POWER_WALL_SENSOR=y" in cook and "TEMPER_POWER_WALL_SENSOR=y" in B.settings("inhibited", {})
assert "TEMPER_POWER_TANK_CEILING_DA=175" in cook and "TEMPER_POWER_WALL_GAIN_PPM=0" in cook
r2 = {**B.load(), "tank_a": 28.0, "wall_true_a": 10.0, "wall_read_a": 9.8}
assert {"TEMPER_POWER_TANK_CEILING_DA=280", "TEMPER_POWER_WALL_GAIN_PPM=1020408"} <= set(B.settings("cook", r2))
assert "TEMPER_POWER_TANK_CEILING_DA=175" in B.settings("bench", r2)       # bench sessions stay low
refused(B.settings, "cook", {**r2, "wall_read_a": 8.0})
refused(B.settings, "cook", {k: v for k, v in r2.items() if k != "wall_read_a"})
refused(B.settings, "cook", {k: v for k, v in r2.items() if not k.startswith("wall")})  # over 17.5 A only on a checked sensor
refused(B.put, "tank_a", "28.1")
B.put("tank_a", "20")
assert "reviewer_bench" in B.load() and "reviewer_mains" not in B.load()
B.put("tank_a", "17.5"); B.put("reviewer_mains", "A")
B.put("vsw_delay_ns", "91")                                       # mains approval goes, bench approval stays
assert "reviewer_bench" in B.load() and "reviewer_mains" not in B.load()
# sprung sensor: over 100 C only with its lag measured, in the cook image, and with a new release
B.put("reviewer_mains", "A")
assert not any("SPRUNG" in s for s in B.settings("cook", B.load()))
refused(B.settings, "cook", {**B.load(), "sprung_max_c": 150.0})
assert "TEMPER_BENCH_SPRUNG_MAX_C=150" in B.settings("cook", {**B.load(), "sprung_max_c": 150.0, "sprung_lag_s": 0.8})
assert not any("SPRUNG" in s for s in B.settings("bench", {**B.load(), "sprung_max_c": 150.0, "sprung_lag_s": 0.8}))
refused(B.put, "sprung_lag_s", "1.3")
refused(B.put, "sprung_max_c", "251")
B.put("sprung_max_c", "150")
assert "reviewer_mains" not in B.load() and "reviewer_bench" in B.load()
B.put("v170_mv", str(r["v170_mv"]))
assert "reviewer_bench" not in B.load()
refused(B.put, "v170_mv", "nan")
refused(B.calibration, {**r, "v100_mv": r["v100_mv"] + 25})       # 6 V off the line
refused(B.calibration, {**r, "v0_mv": B.ZERO_MV + 60})
line = ("I (1) diag: power: BENCH, fault none, reading ok age 3 ms | VBUS 960.0 mV = 170.1 V | CT_MON 1648.0 mV = 0.00 A | tank "
        "0.10 A rms | v3v3 3.300 V")
assert B.plain(line).startswith("BENCH  fault: none  reading ok  bus 170.1 V")
assert "wall 13.90 A (ok)" in B.plain("diag: power: wall current 13.90 A rms (ok), own estimate at most 14.10 A")
assert "NO" not in B.plain("status fresh | PERMIT 1 BUS_FAULT 0 latch_ok 1 rail_ok 1") and "YES" in B.plain("PERMIT 1 BUS_FAULT 0 latch_ok 1 rail_ok 1")
print("PASS bring-up arithmetic and refusals")
