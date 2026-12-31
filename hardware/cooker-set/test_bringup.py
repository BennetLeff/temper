#!/usr/bin/env python3
"""Checks bringup.py's arithmetic and refusals on made-up readings. Builds nothing."""
import os, re, sys, tempfile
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


r = dict(coil_max_c=105, rms_true_a=22, rms_read_a=21.8, ct_zero_mv=1648, meter_error_v=0.5, trips_ok=1, ct_zc_inverted=1, board="s59-R3-1")
for p in B.POINTS:
    r[f"v{p}_meter"], r[f"v{p}_mv"] = p, B.ZERO_MV + OFF + B.MV_PER_V * p / GAIN
off, gain, bound = B.calibration(r)
assert (off, gain) == (3000, 1020000) and abs(bound - 0.5 * 4166.7 / GAIN) < 2, (off, gain, bound)
B.settings("inhibited", {})
names = open(os.path.join(B.FW, "components/power/n21_binding.c")).read()
assert '"STAGE NOT RELEASED"' in names and '"POWER STAGE FAILED"' in names and "diag stage repaired" in B.RELEASE     # the panel's own words
refused(B.settings, "bench", r)                                    # no reviewer yet
for n, v in r.items():
    B.put(n, str(v))
B.put("reviewer_bench", "A")
bench = B.settings("bench", B.load())
assert "TEMPER_POWER_VBUS_GAIN_PPM=1020000" in bench and "TEMPER_POWER_CT_ZC_INVERTED=y" in bench
refused(B.settings, "bench", {**B.load(), "reviewer_bench_firmware": "old"})
refused(B.put, "ct_zc_inverted", "0.5")
refused(B.settings, "cook", B.load())
for n, v in dict(vsw_delay_ns=90, ct_zc_delay_ns=-20, mains_bound_uv=9000, trip_test_a=185, reviewer_mains="A").items():
    B.put(n, str(v))
refused(B.settings, "cook", {k: v for k, v in B.load().items() if k != "trip_test_a"})   # no trip test at 180 A or more, no mains heating
cook = B.settings("cook", B.load())
assert "TEMPER_POWER_VBUS_ERROR_BOUND_UV=9000" in cook
refused(B.settings, "cook", {**B.load(), "mains_bound_uv": 1000.0})
assert "TEMPER_POWER_F_MAX_HZ=60000" in cook and "TEMPER_POWER_F_MAX_HZ=50000" in bench
assert "TEMPER_POWER_F_MAX_HZ=60000" in B.settings("cook", {**B.load(), "f_max_hz": 45000})
assert "TEMPER_POWER_CALIBRATED=y" in cook and "TEMPER_BENCH_COOKER=y" in cook
# the finished settings: ours all there, and never a cook image without the stuck-stage check or with the line pause
text = "".join(f"CONFIG_{s}\n" for s in cook)
got = ["# " + s[:-2] + " is not set" if s.endswith("=n") else s for s in text.split()]
B.finished("cook", text, got)
refused(B.finished, "cook", text, got[1:])
for image in ("inhibited", "bench", "cook"):                       # settings that another file may have slipped in
    mine = "".join(f"CONFIG_{s}\n" for s in B.settings(image, B.load()))
    for s in ("BENCH_SPRUNG_MAX_C=240", "POWER_S59_RAISED=y") + tuple(f"POWER_MODE_{m}=y" for m in ("BENCH", "COMMISSIONED") if m not in mine):
        refused(B.finished, image, mine, mine.split() + ["CONFIG_TEMPER_" + s])
    B.finished(image, mine, mine.split() + ["CONFIG_TEMPER_BENCH_SPRUNG_MAX_C=0"])
for s in ("POWER_SHADOW_RMS=y", "POWER_PAN_Q_MAX_X10=200", "BENCH_PREHEAT_BY_PROGRESS=y"):
    refused(B.finished, "cook", text, got + ["CONFIG_TEMPER_" + s])
B.finished("cook", text, got + ["CONFIG_TEMPER_POWER_PAN_Q_MAX_X10=100"])
kconfig = open(os.path.join(B.FW, "components/power/Kconfig")).read()
for s in ("TEMPER_POWER_NO_OFF_CHECK", "TEMPER_LINE_PAUSE"):
    assert f"config {s}\n" in kconfig, s                          # the name the build really uses
    refused(B.finished, "cook", text, got + [f"CONFIG_{s}=y"])
    B.finished("cook", text, got + [f"# CONFIG_{s} is not set"])
    B.finished("bench", text, got + [f"CONFIG_{s}=y"])
# the other direction for the trip test: a bench image, and no other image holds it
q3 = B.settings("bench-q3", B.load())
assert set(q3) - set(bench) == {"TEMPER_BENCH_FIRST_PULSE_Q3=y"} and not set(bench) - set(q3) and "TEMPER_POWER_MODE_BENCH=y" in q3
refused(B.settings, "bench-q3", {})
assert "config TEMPER_BENCH_FIRST_PULSE_Q3\n" in kconfig and not any("FIRST_PULSE" in s for s in bench + cook)
for image in ("inhibited", "bench", "cook"):
    refused(B.finished, image, text, got + ["CONFIG_TEMPER_BENCH_FIRST_PULSE_Q3=y"])
B.finished("bench-q3", text, got + ["CONFIG_TEMPER_BENCH_FIRST_PULSE_Q3=y"])
# the hard pulses of EDGE-TEST step 2: the bench image's settings and its own three, and no other image holds them
edge = B.settings("bench-edge", B.load())
assert set(edge) - set(bench) == {"TEMPER_BENCH_EDGE=y", "APP_PROJECT_VER_FROM_CONFIG=y", 'APP_PROJECT_VER="bench-edge"'} and not set(bench) - set(edge)
refused(B.settings, "bench-edge", {})
refused(B.settings, "bench-edge", {**B.load(), "reviewer_bench_firmware": "old"})
assert "config TEMPER_BENCH_EDGE\n" in kconfig and not any("EDGE" in s or "PROJECT_VER" in s for s in bench + cook + q3 + B.settings("inhibited", {}))
for image in ("inhibited", "bench", "bench-q3", "cook"):
    refused(B.finished, image, text, got + ["CONFIG_TEMPER_BENCH_EDGE=y"])
B.finished("bench-edge", text, got + ["CONFIG_TEMPER_BENCH_EDGE=y"])
refused(B.finished, "bench-edge", "".join(f"CONFIG_{s}\n" for s in edge), [f"CONFIG_{s}" for s in edge if s != "TEMPER_BENCH_EDGE=y"])
# flashing it asks, and only the whole word will do
class Port:
    said, sent = "", []
def flashed(answer, image="bench-edge"):
    Port.said, Port.sent = "", []
    mark = os.path.join(B.BUILD, image)
    os.makedirs(mark, exist_ok=True)
    open(os.path.join(mark, "built"), "w").write(B.firmware_id() + "\n" + "".join(f"CONFIG_{s}\n" for s in B.settings(image, B.load())))
    B.input = lambda words: (setattr(Port, "said", words), answer)[1]
    B.idf = lambda image, *a: Port.sent.append((image, a)) or 0
    B.flash(image, "PORT")
keep = B.BUILD, B.idf, B.same_board
B.BUILD, B.same_board = tempfile.mkdtemp(), lambda port: None
for answer in ("", "yes", "edge", "EDGE "):
    refused(flashed, answer)
    assert not Port.sent and "NOT the cooker's program" in Port.said and "air coil" in Port.said
flashed("EDGE")
assert Port.sent == [("bench-edge", ("-p", "PORT", "flash"))]
flashed("no", "bench")
assert not Port.said and len(Port.sent) == 1                       # the plain bench image asks nothing, as before
B.BUILD, B.idf, B.same_board = keep
del B.input
# quieter fans: never by a line somewhere in the settings, only by readings
slow = "CONFIG_TEMPER_BENCH_FAN_PCT="
assert "config TEMPER_BENCH_FAN_PCT\n" in kconfig and re.search(r"config TEMPER_BENCH_FAN_PCT\n(?:    (?!default).*\n)*    default 100\n", kconfig)
for image in ("inhibited", "bench", "bench-q3", "bench-edge", "cook"):
    refused(B.finished, image, text, got + [slow + "84"])
    B.finished(image, text, got + [slow + "100"])
assert not any("FAN_PCT" in s for s in cook + bench)
B.finished("cook", text + slow + "84\n", got + [slow + "84"])
refused(B.finished, "cook", text + slow + "84\n", got + [slow + "75"])
# s59: the wall sensor is always on; the coil limit starts at 17.5 A and rises only with a new release
assert "TEMPER_POWER_WALL_SENSOR=y" in cook and "TEMPER_POWER_WALL_SENSOR=y" in B.settings("inhibited", {})
assert "TEMPER_POWER_TANK_CEILING_DA=175" in cook and "TEMPER_POWER_WALL_TRIM_PPM=0" in cook
assert not any("S59_RAISED" in s for s in cook + bench)                     # 13.5 A and 45 degrees until the second release
FWID = B.firmware_id()
temps = dict(room=22, coil=100, coil_read=90, sink=70, br1=100, under=40, wall=13.0, cap=80, cap_air=65, c5c6=70, c5c6_air=60, films=70, films_air=60, f1=60, k1=62, w17=65, u42=80, j1=50)
good = {**temps, "firmware": FWID}
steps = {f"{a:g}": good for a in B.STEPS[:-1]}
mark = lambda d: {**d, **{n + "_firmware": FWID for n in d}}
over20 = dict(edge_step1_a=40.0, edge_step2="p", driver_off_ns=150.0, direction_trip="p", r29_yes="A", h37_closed="A", air_guide="p", edge_step5="p")
r2 = {**B.load(), "tank_a": 28.0, **mark(dict(wall_meter_a=12.44, wall_error_a=0.06, wall_untrimmed_a=12.25, wall_drift=1.004, reviewer_raised="A")), "steps": steps, **over20}
assert "TEMPER_POWER_S59_RAISED=y" in B.settings("cook", r2)
refused(B.settings, "cook", {**r2, "steps": {k: v for k, v in steps.items() if k != "24"}})     # a step skipped
# the coil's sensor reads less than the inner turns: its stop comes down by that much, grown to the next current
assert B.coil_stop_max({}, 17.5) == 105 and B.coil_stop_max(r2, 24.0) == 108 and B.coil_stop_max({"steps": {"20": good}}, 28.0) == 98
assert B.coil_stop_max({"steps": {"20": {**good, "firmware": "old"}}}, 28.0) == 105
even = {"steps": {"26": {**good, "coil_read": 100}}}
assert B.coil_stop_max(even, 28.0) == 115                          # never over 115, however alike they read
B.settings("cook", {**r2, "coil_max_c": 107})
refused(B.settings, "cook", {**r2, "coil_max_c": 108})             # 10 over at 26 A is 12.8 at 29.4
for image in ("inhibited", "bench", "cook"):
    refused(B.settings, image, {**B.load(), "coil_max_c": 106})    # nothing measured yet, in any image
refused(B.settings, "cook", {**r2, "steps": {**steps, "24": {k: v for k, v in good.items() if k != "coil_read"}}})      # a step without the sensor's reading
refused(B.settings, "cook", {k: v for k, v in r2.items() if k != "reviewer_raised"})
refused(B.settings, "cook", {**r2, "wall_meter_a": 9.94, "wall_untrimmed_a": 9.8})                     # trimmed below 12 A, and more has flowed since
refused(B.settings, "cook", {**r2, "tank_a": 21.0})
fan = {**r2, "steps": {**steps, "28": good}, "fan_pct": 84.0, "fan_pa": 154.0, "fan_lane_ms": 11.0, "fan_k1_c": 88.0}
assert "TEMPER_BENCH_FAN_PCT=84" in B.settings("cook", fan) and not any("FAN_PCT" in s for s in B.settings("bench", fan) + B.settings("cook", {**fan, "fan_pct": 100.0}))
for n in ("fan_pa", "fan_lane_ms", "fan_k1_c"):
    refused(B.settings, "cook", {k: v for k, v in fan.items() if k != n})
for worse in ({"fan_pct": 83.0}, {"fan_pa": 151.0}, {"fan_pa": 97.0}, {"fan_lane_ms": 10.6}, {"fan_k1_c": 91.0}, {"steps": steps}):
    refused(B.settings, "cook", {**fan, **worse})
refused(B.put, "fan_pct", "74")
refused(B.put, "fan_pct", "84.5")
assert {"TEMPER_POWER_TANK_CEILING_DA=280", "TEMPER_POWER_WALL_TRIM_PPM=1020408"} <= set(B.settings("cook", r2))
assert "TEMPER_POWER_TANK_CEILING_DA=175" in B.settings("bench", r2)       # bench sessions stay low
refused(B.settings, "cook", {**r2, "wall_untrimmed_a": 8.0})
refused(B.settings, "cook", {k: v for k, v in r2.items() if k != "wall_untrimmed_a"})
refused(B.settings, "cook", {k: v for k, v in r2.items() if not k.startswith("wall")})  # over 17.5 A only on a checked sensor
refused(B.settings, "cook", {k: v for k, v in r2.items() if k != "wall_drift"})                 # 15 A only after the cold and hot comparison
refused(B.settings, "cook", {**r2, "wall_meter_a": 11.95, "wall_untrimmed_a": 11.95})           # 12 A only with the meter's error added: proves nothing
for n in ("wall_meter_a", "wall_error_a", "wall_untrimmed_a", "wall_drift", "reviewer_raised"):
    refused(B.settings, "cook", {**r2, n + "_firmware": "old"})
refused(B.settings, "cook", {**r2, "steps": {**steps, "24": {**good, "firmware": "old"}}})
for n in over20:
    refused(B.settings, "cook", {k: v for k, v in r2.items() if k != n})
    B.settings("cook", {**{k: v for k, v in r2.items() if k != n}, "tank_a": 20.0})
refused(B.settings, "cook", {**r2, "board": "s59-R2-1"})
# the place decides (the review's 83 C at 17.5 A): bar W17's rise grows with the current, supply U42's does not
hot = lambda **k: {**r2, "tank_a": 20.0, "steps": {"17.5": {**good, "room": 25, **k}}}
assert abs(B.project({**good, "room": 25, "w17": 83}, 17.5, 20.0)["w17"] - 115.755) < 0.01 and B.project({**good, "room": 25, "u42": 83}, 17.5, 20.0)["u42"] == 98
B.settings("cook", hot(u42=83))
refused(B.settings, "cook", hot(w17=83))
refused(B.settings, "cook", {**hot(w17=83), "tank_a": 28.0, "steps": {**steps, "17.5": {**good, "room": 25, "w17": 83}}})        # nor any step above that one
assert B.project({**good, "wall": 13.0}, 26.0, 28.0)["f1"] == 40 + 38 * (min(15, 13 * (28 / 26) ** 2) / 13) ** 2
table = {m[1].lower(): [float(x) for x in m[2].split()] for m in re.finditer(r"^  .*?\b(W17|F1|K1|U42|U41|R152|R5|W11|W19)\b.*?\)((?: +\d+){6})", open(os.path.join(B.here, "heat-1800/places.txt")).read(), re.M)}
assert len(table) == 9 and all(len(t) == 6 for t in table.values()), table
for i, (a, b) in enumerate(zip(B.STEPS, B.STEPS[1:])):                                             # the expected figures themselves stop no step
    assert not B.too_warm({"room": 25, "wall": 15 * (a / 28) ** 2, "j1": 30, **{n: t[i] for n, t in table.items()}}, a, b), a
# a trim from before the firmware undid the sensor's input filter is under the old names: it must count for nothing
old = {**B.load(), "wall_true_a": 12.5, "wall_raw_a": 12.25}
assert "TEMPER_POWER_WALL_TRIM_PPM=0" in B.settings("cook", old) and not any("WALL_GAIN" in x for x in B.settings("cook", r2))
refused(B.settings, "cook", {**{k: v for k, v in r2.items() if not k.startswith("wall")}, "wall_true_a": 12.5, "wall_raw_a": 12.25})
refused(B.put, "wall_true_a", "12.5")
refused(B.put, "tank_a", "28.1")
B.put("tank_a", "20")
assert "reviewer_bench" in B.load() and "reviewer_mains" not in B.load()
refused(B.step, "17.5", {k: str(v) for k, v in good.items()})     # not the step the image runs at
B.put("tank_a", "17.5"); B.put("reviewer_mains", "A")
refused(B.put, "reviewer_raised", "A")                             # before the first step and the wall meter
given = {**{k: str(v) for k, v in temps.items()}, "evidence": "photo 1"}
failed = lambda: set(B.load().get("failed", {}))
for slip in ({"br1": None}, {"evidence": None}, {"room": None}, {"other": "83"}, {"coil": "hot"}, {"w17": "nan"}, {"room": "26"}):       # typed wrong, or a run in too warm a room: nothing recorded, nothing lost
    refused(B.step, "17.5", {k: v for k, v in {**given, **slip}.items() if v is not None})
    assert not failed() and "reviewer_mains" in B.load()
for bad in ({"coil": "121"}, {"coil": "89"}, {"cap": "90"}, {"c5c6_air": "71"}, {"c5c6": "81"}, {"films_air": "70"}, {"films": "81"}, {"w17": "101"}, {"u41": "101"}, {"f1": "22"}, {"wall": "15.1"}):
    refused(B.step, "17.5", {**given, **bad})
    assert failed() == {"step 17.5"} and "steps" not in B.load() and "reviewer_mains" not in B.load()
    refused(B.step, "17.5", given)                                 # not again before the cause is written down
    B.put("reviewer_mains", "A")
    refused(B.settings, "cook", B.load())
    B.cause("step 17.5", "x")
B.settings("cook", B.load())                                       # the retest's image
refused(B.cause, "step 20", "x")
B.step("17.5", given)
assert not failed() and sum(x["result"] == "FAILED" for x in B.load()["log"]) == 11
B.put("wall_meter_a", "9.95"); B.put("wall_error_a", "0.05"); B.put("wall_untrimmed_a", "9.8")
assert "TEMPER_POWER_WALL_TRIM_PPM=1020408" in B.settings("cook", {**B.load(), "reviewer_mains": "A", "reviewer_mains_firmware": FWID})
assert "TEMPER_POWER_WALL_TRIM_PPM=0" in B.settings("cook", {**B.load(), "wall_meter_a_firmware": "old", "reviewer_mains": "A", "reviewer_mains_firmware": FWID})
refused(B.put, "reviewer_raised", "A")                             # no cold and hot comparison yet
refused(B.put, "wall_drift", "1.011")                              # and one that fails is not a reading, but it stays in the log
assert "wall_drift" not in B.load() and B.load()["log"][-1]["got"] == 1.011
refused(B.put, "wall_drift", "1.010")
B.cause("wall_drift", "C72 changed")
B.put("wall_drift", "1.010"); B.put("reviewer_raised", "A")
B.put("tank_a", "20")
assert "reviewer_raised" in B.load() and "reviewer_mains" not in B.load()                    # each step still needs its own release
B.put("reviewer_mains", "A")
refused(B.settings, "cook", B.load())                              # that step passed 12 A on the wall: trim again
B.put("wall_meter_a", "12.45"); B.put("wall_untrimmed_a", "12.25"); B.put("reviewer_mains", "A")
assert "wall_drift" not in B.load()                                # it belonged to the trim before
refused(B.settings, "cook", B.load())
B.put("wall_drift", "0.998"); B.put("reviewer_mains", "A")
assert "TEMPER_POWER_TANK_CEILING_DA=200" in B.settings("cook", B.load())
# the review's case: 20 A passed, then its repeat or the drift check fails; no name typed again brings 22 A back
B.step("20", given)
for n, v in over20.items():
    B.put(n, str(v))
B.put("tank_a", "22"); B.put("reviewer_mains", "A")
assert "TEMPER_POWER_TANK_CEILING_DA=220" in B.settings("cook", B.load())
passed = B.load()
def again():
    """All releases typed in anew, as far as the program takes them."""
    for n in ("reviewer_raised", "reviewer_mains"):
        try:
            B.put(n, "B")
        except SystemExit:
            pass
B.put("tank_a", "20")
refused(B.step, "20", {**given, "cap": "110"})
assert set(B.load()["steps"]) == {"17.5"} and not {"reviewer_mains", "reviewer_raised"} & set(B.load()) and B.load()["log"][-1]["got"]["cap"] == 110
again(); refused(B.settings, "cook", B.load())
B.put("tank_a", "22"); again(); refused(B.settings, "cook", B.load())
B.cause("step 20", "x"); again(); refused(B.settings, "cook", B.load())                      # a cause alone is no pass
B.put("tank_a", "20"); again(); B.settings("cook", B.load()); B.step("20", given)
B.put("tank_a", "22"); again(); B.settings("cook", B.load())
B.save(passed)
refused(B.put, "wall_drift", "1.011")
again(); refused(B.settings, "cook", B.load())
B.save(passed)
B.put("tank_a", "17.5"); refused(B.step, "17.5", {**given, "coil": "121", "coil_read": "91"})
assert "steps" not in B.load() or not B.load()["steps"]           # a lower step's failure takes the higher ones with it
assert B.coil_stop_max(B.load(), 17.5) == 86                       # and the larger difference it showed counts
for n, v in (("driver_off_ns", "195"), ("trips_ok", "0"), ("trip_test_a", "165"), ("edge_step1_a", "35")):
    B.save(passed); refused(B.put, n, v)
    assert n not in B.load() and "reviewer_mains" not in B.load() and n in failed()
    again(); refused(B.settings, "cook", B.load())
B.save(passed); B.put("rms_read_a", "21.7")
assert "steps" not in B.load()                                     # another current scale: the steps were not at the currents they say
B.save(passed)
for n, v in (("board", "s59-R3-2"), ("board", "mine"), ("r29_yes", " "), ("tank_a", "28.1"), ("v170_mv", "nan"), ("ct_zc_inverted", "0.5")):
    refused(B.put, n, v)
    assert B.load() == passed                                      # another board, or a slip: nothing changes
B.put("tank_a", "17.5"); B.put("reviewer_mains", "A")
B.put("fan_pa", "154")
assert "reviewer_mains" not in B.load()                            # the fans' readings are the reviewer's to see, too
B.put("reviewer_mains", "A")
B.put("vsw_delay_ns", "91")                                       # mains approval goes, bench approval stays
assert "reviewer_bench" in B.load() and "reviewer_mains" not in B.load()
# over 100 C is locked out: the firmware cannot tell which pan sensor is fitted (sensor-c1/README.md)
refused(B.put, "sprung_max_c", "150")
assert not any("SPRUNG" in x for x in B.settings("cook", {**B.load(), "reviewer_mains": "A", "reviewer_mains_firmware": FWID, "sprung_max_c": 250.0}))
B.put("v170_mv", str(r["v170_mv"]))
assert "reviewer_bench" not in B.load()
refused(B.put, "v170_mv", "nan")
refused(B.calibration, {**r, "v100_mv": r["v100_mv"] + 25})       # 6 V off the line
refused(B.calibration, {**r, "v0_mv": B.ZERO_MV + 60})
line = ("I (1) diag: power: BENCH, fault none, reading ok age 3 ms | VBUS 960.0 mV = 170.1 V | CT_MON 1648.0 mV = 0.00 A | tank "
        "0.10 A rms | v3v3 3.300 V")
assert B.plain(line).startswith("BENCH  fault: none  reading ok  bus 170.1 V")
assert "wall 13.90 A (ok), before trim 13.50 A" in B.plain("diag: power: wall current 13.90 A rms (ok), before trim 13.50 A, own estimate at most 14.10 A")
assert "NO" not in B.plain("status fresh | PERMIT 1 BUS_FAULT 0 latch_ok 1 rail_ok 1") and "YES" in B.plain("PERMIT 1 BUS_FAULT 0 latch_ok 1 rail_ok 1")
print("PASS bring-up arithmetic and refusals")
