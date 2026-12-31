#!/usr/bin/env python3
"""Guided firmware for the bench cooker: keeps your meter readings, works out the settings, builds and flashes each image.

  bringup.py show                      what is recorded, what is missing, what comes next
  bringup.py set NAME VALUE            record one reading (names are in `show`)
  bringup.py step AMPS room= coil= coil_read= sink= br1= under= wall= cap= cap_air= c5c6= c5c6_air= films= films_air=
                       f1= k1= w17= u42= j1= [u41= r152= r5= w11= q3= w19=] evidence="photo or log, by name"
                                       temperatures (C) after five minutes at that coil limit, and the power meter's highest amps;
                                       coil: thermocouple on the INNER section's middle turns, coil_read: the coil sensor in `diag status` then;
                                       cap: hottest resonant capacitor, c5c6: hotter of C5 and C6, films: hottest of C38 to C41, each with the air beside it;
                                       f1 to w19: the places of BENCH-S57 G4 by name, j1: its screws. One that has no name here: stop and ask
  bringup.py cause CHECK "TEXT"        after a failed check: what was found and changed. Without it the check cannot pass again
  bringup.py build inhibited|bench|bench-q3|bench-edge|cook
  bringup.py flash inhibited|bench|bench-q3|bench-edge|cook PORT
                                       bench-q3: the bench image whose first pulse goes through Q3, for TRIP-TEST.md only
                                       bench-edge: single hard pulses into an air coil, for EDGE-TEST.md step 2 only; it cannot run the bridge
  bringup.py watch PORT                read `diag power` once a second and print it plainly

Readings live in bringup.json beside this file (not in git). Settings follow firmware/components/power/BENCH-S57.md.
Every image has the bench cooker's lower limits. The bench and cook images are refused until their readings exist and the
reviewer has agreed. Every attempt stays in the file's log. A failed one takes the reading before it away, with every release and
higher step that rested on it, until it has passed again. This tool never starts a power session: those commands stay typed by hand.
"""
import hashlib, json, math, os, re, shutil, subprocess, sys, time

here = os.path.dirname(os.path.abspath(__file__))
FW = os.path.join(here, "../../firmware")
FILE = os.environ.get("BRINGUP_FILE", os.path.join(here, "bringup.json"))
BUILD = os.environ.get("BRINGUP_BUILD", os.path.expanduser("~/.cache/temper-bringup"))
IDF = os.environ.get("IDF_PATH", os.path.expanduser("~/esp/esp-idf-v5.3.6"))
POINTS = (0, 50, 100, 170, 200)
ZERO_MV, MV_PER_V = 247.77, 4.1667
MAX_BOUND_UV = 20835
BOARD = r"s59-R(\d+)-\w+$"
ROOT_FILES = ("CMakeLists.txt", "config.c", "config.h", "config.yaml", "partitions.csv", "sdkconfig.defaults", "transition_table.yaml")
STEPS = (17.5, 20.0, 22.0, 24.0, 26.0, 28.0)                       # tank_a, MAINS-S57.md part 3
STEP_MAX = {"coil": 120, "coil_read": 120, "sink": 75, "br1": 123, "under": 45, "wall": 15.0,                                             # its item 2: C, and A on the power meter
            "cap": 100, "cap_air": 80, "c5c6": 100, "c5c6_air": 70, "films": 100, "films_air": 69, "f1": 100, "k1": 100, "w17": 100, "u42": 100, "j1": 100}
STEP_MORE = {n: 100 for n in ("u41", "r152", "r5", "w11", "q3", "w19")}     # BENCH-S57 G4's places 5 to 10: as many as the meter takes
WARM, WARM_MAX, ROOM_MAX = 40, 105, 25                                     # part 3: a warm kitchen, the copper's limit there, the room of the runs
SAME, BY_WALL = ("u41", "u42", "r152"), ("f1", "k1", "j1")                 # how a place's rise grows to the next step: not at all, with the wall's current; the rest with the coil's
FAN_PA, FAN_LANE, FAN_K1 = 107.0, 9.0, 100.0           # Pa the table needs with 10 % in hand, m/s in the lane (OPEN.md H17), C of copper (MAINS-S57.md part 3)
WHOLE = ("fan_pct", "trips_ok", "ct_zc_inverted", "coil_max_c", "f_max_hz", "vsw_delay_ns", "ct_zc_delay_ns")
BENCH_BY = {
    "board": "the power board, by the marks on it: s59-R3- and its own number, as s59-R3-1",
    "coil_max_c": "coil sensor's stop, C: 105 until the first `step` is recorded; then what `step` prints, never over 115",
    "rms_true_a": "B4: tank current you injected, amps", "rms_read_a": "B4: tank current the board printed, amps",
    "ct_zero_mv": "C6: middle of ten CT_MON readings, mV",
    **{f"v{p}_meter": f"D1: meter, volts, at the {p} V point" for p in POINTS},
    **{f"v{p}_mv": f"D1: VBUS millivolts printed at the {p} V point" for p in POINTS},
    "meter_error_v": "D1: the meter's own error at 200 V, volts",
    "ct_zc_inverted": "C1: 0 if the current direction was right, 1 if R72 had to come off",
    "trips_ok": "D1: 1 once `bus over-range` latched at 217 to 245 V and BUS_FAULT at 272 to 288 V",
    "reviewer_bench": "the reviewer's name, once they agree to D1's numbers",
}
COOK_BY = {
    "mains_bound_uv": "the reviewer's bus error bound for mains, uV: at least D1's, with temperature and drift added",
    "vsw_delay_ns": "F1: PWM to switch-node delay, ns",
    "ct_zc_delay_ns": "F1: current zero to CT_ZC delay, ns",
    "trip_test_a": "TRIP-TEST.md: current each hardware trip alone was proved to stop, A, the lower of the two: 180 or more",
    "reviewer_mains": "the reviewer's name, once they release limited mains",
}
EXTRA = {"f_max_hz": "F1, bench image only: start frequency if the resonance map asks for another than 50000, Hz"}
RELEASE = """Once for each new controller, or after its memory was erased: the panel says STAGE NOT RELEASED (`diag stage` says it too) and relay
K2 keeps the 24 V away. After BENCH-S57 part A has passed, type `diag stage repaired` on the USB console, then switch off and on.
On the bench, supply P stands at zero whenever the controller starts, now included: relay K2 closes by itself (BENCH-S57, rule P).
POWER STAGE FAILED is another matter: the stage was found stuck on. Measure Q2, Q3, Q5 and Q6, replace the bad ones, then type
`diag stage repaired REPLACED`. Without the last word it is refused. STAGE NOT RELEASED on a cooker that has already cooked means its
memory was lost, and a failure with it: measure the four in that case too."""
EDGE_ASK = """This is NOT the cooker's program. It fires single hard pulses, EDGE-TEST.md step 2.
Mains plug pulled and in your hand, cooking coil off its terminals, the 20 uH air coil on them, the stand-in at J4.13 fitted,
bus from the laboratory supply only? Type EDGE: """
WALL_DRIFT_MAX = 1.010      # of the firmware's 2 %; the rest is for other pans' waveforms and the transformer (tank/wall_wave.txt part 4)
COOK_EXTRA = {
    # wall_true_a and wall_raw_a until 2026-12-24, when the firmware began to undo the sensor's input filter: a pair from before is no trim for it
    "wall_meter_a": "cook image: wall current as a true-rms wall meter shows it, nothing added, at 5 A or more",
    "wall_error_a": "cook image: that meter's own stated error at that current, amps",
    "wall_untrimmed_a": "cook image: the `before trim` amps the board printed then, never the first figure: that one already holds the last trim",
    "wall_drift": f"cook image: the highest of (meter plus its error) / (the board's trimmed amps), cold to hot, MAINS-S57.md part 3 item 1: {WALL_DRIFT_MAX:.3f} or less, or no 15 A",
    "tank_a": "cook image: coil limit, amps: 17.5, then 20, 22, 24, 26, 28, each after `step` for the one before and a new reviewer_mains",
    "reviewer_raised": "the reviewer's name, once they release 15 A from the wall, 30 degrees of lag and over 17.5 A in the coil (MAINS-S57.md, row 7)",
    "fan_pct": "quieter fans, % of the speed table: only with the three below, `step 28` and a new reviewer_mains. Leave it out for 100",
    "fan_pa": "pressure behind the right fan, both fans at full speed, lid on, Pa",
    "fan_lane_ms": "air speed in the lane under the transistors, both fans at full speed, m/s",
    **{n: "over 20 A: " + t for n, t in {
        "edge_step1_a": "EDGE-TEST.md step 1 passed up to this current, A: 40 or more",
        "edge_step2": "its short step 2 passed: name of the pictures",
        "driver_off_ns": "its step 3: the driver's disable delay, ns, 190 or less",
        "direction_trip": "the current-direction detector stopped the bridge: name of the record",
        "r29_yes": "the reviewer's written yes to OPEN.md R29: who, when, where it is",
        "h37_closed": "OPEN.md H37 closed: who, when, by which readings",
        "air_guide": "the printed top_guide is in: name of the picture",
        "edge_step5": "EDGE-TEST.md step 5 passed: name of the pictures"}.items()},
    "fan_k1_c": "copper beside relay K1 after five minutes at 28 A, before fan_pct is set, C",
}
OVER_20 = ("edge_step1_a", "edge_step2", "driver_off_ns", "direction_trip", "r29_yes", "h37_closed", "air_guide", "edge_step5")
TEXT = ("board", "edge_step2", "direction_trip", "r29_yes", "h37_closed", "air_guide", "edge_step5")
CHOSEN = ("tank_a", "coil_max_c", "f_max_hz", "fan_pct", "ct_zc_inverted")      # settings: a value out of range is a slip, not a failed check
WALL_PAIR = ("wall_meter_a", "wall_error_a", "wall_untrimmed_a")
RANGE = {"wall_error_a": (0.001, 1), "edge_step1_a": (40, 180), "driver_off_ns": (1, 190), "coil_max_c": (80, 130), "ct_zero_mv": (1550, 1750), "meter_error_v": (0.001, 5), "trips_ok": (1, 1), "f_max_hz": (35000, 60000), "mains_bound_uv": (1, MAX_BOUND_UV), "trip_test_a": (180, 400),
         "vsw_delay_ns": (0, 2000), "ct_zc_delay_ns": (-2000, 2000), "ct_zc_inverted": (0, 1),
         "wall_meter_a": (5, 16), "wall_untrimmed_a": (4, 18), "fan_pct": (75, 100), "fan_pa": (20, 400), "fan_lane_ms": (1, 40), "fan_k1_c": (20, 130), "wall_drift": (0.97, WALL_DRIFT_MAX), "tank_a": (10, 28), "rms_true_a": (5, 30), "rms_read_a": (5, 30)}
for p in POINTS:
    RANGE[f"v{p}_meter"] = (p - 5, p + 5)
    RANGE[f"v{p}_mv"] = (ZERO_MV + MV_PER_V * p - 100, ZERO_MV + MV_PER_V * p + 100)


def firmware_id():
    """Hash of the firmware source, so an approval and an image belong to exactly this code."""
    h = hashlib.sha256()
    for top in ("components", "main", "tools"):
        for d, dirs, files in os.walk(os.path.join(FW, top)):
            dirs[:] = sorted(x for x in dirs if x != "__pycache__")
            for f in sorted(files):
                p = os.path.join(d, f)
                h.update(os.path.relpath(p, FW).encode() + b"\0" + open(p, "rb").read())
    for f in ROOT_FILES:
        h.update(open(os.path.join(FW, f), "rb").read())
    return h.hexdigest()[:16]


def stop(text):
    sys.exit("STOP: " + text)


def save(r):
    with open(FILE + ".new", "w") as f:
        json.dump(r, f, indent=1)
    os.replace(FILE + ".new", FILE)


def note(r, what, got, result, why=""):
    """One line in the log. Nothing here ever takes one out."""
    r.setdefault("log", []).append({"at": time.strftime("%Y-%m-%d %H:%M:%S"), "what": what, "got": got, "result": result, "why": why,
                                    "firmware": firmware_id(), "board": r.get("board"), "controller": r.get("controller")})


def clear(r, names, why):
    for n in names:
        if r.pop(n, None) is not None:
            r.pop(n + "_firmware", None)
            print(f"{n} cleared: {why}")


def fail(r, what, got, why):
    """A check that did not pass: its last good reading and all that rested on it go, the attempt stays."""
    note(r, what, got, "FAILED", why)
    r.setdefault("failed", {})[what] = {"why": why, "got": got}
    if what.startswith("step "):
        for a in [a for a in r.get("steps", {}) if float(a) >= float(what[5:])]:
            del r["steps"][a]
            print(f"step {a} cleared: {what} failed")
        clear(r, ("reviewer_mains", "reviewer_raised"), what + " failed")
    else:
        clear(r, (what,), "it failed")
        changed(r, what, what + " failed")
        if what in WALL_PAIR + ("wall_drift",):
            clear(r, ("reviewer_raised",), what + " failed")
    save(r)
    stop(f"{what} failed: {why}. Find out why, then `cause \"{what}\" \"what was found and changed\"` before it is tried again")


def ready(r, what):
    """A check that failed before may only pass again after its cause was written down."""
    if what in r.get("failed", {}) and not r["failed"][what].get("cause"):
        stop(f"{what} failed before ({r['failed'][what]['why']}): first `cause \"{what}\" \"what was found and changed\"`")


def cause(what, text):
    r = load()
    if what not in r.get("failed", {}):
        stop("no failed check of that name: " + (", ".join(r.get("failed", {})) or "none is open"))
    if not text.strip():
        stop("the cause is empty")
    r["failed"][what]["cause"] = text
    note(r, what, text, "cause")
    save(r)


def good_steps(r):
    """The recorded steps that count: made with this very firmware."""
    return {a: s for a, s in r.get("steps", {}).items() if s.get("firmware") == firmware_id()}


def project(s, a, b):
    """Each place's temperature at coil current b in a warm kitchen, from step s at a. MAINS-S57.md part 3. The wall's current is taken to grow with the coil's squared, to 15 A at most."""
    coil = (b / a) ** 2
    wall = (max(s["wall"], min(STEP_MAX["wall"], s["wall"] * coil)) / s["wall"]) ** 2
    return {n: WARM + (s[n] - s["room"]) * (1 if n in SAME else wall if n in BY_WALL else coil)
            for n in ("f1", "k1", "w17", "u42", "j1", *STEP_MORE) if n in s}


def too_warm(s, a, b):
    return [f"{n} would reach {t:.1f} C" for n, t in project(s, a, b).items() if t >= WARM_MAX]


def load():
    return json.load(open(FILE)) if os.path.exists(FILE) else {}


def calibration(r):
    """D1's arithmetic. Returns offset uV, gain ppm, error bound uV."""
    offset = r["v0_mv"] - ZERO_MV
    if abs(offset) > 50:
        stop(f"the zero reading is {offset:.1f} mV off; the most the firmware accepts is 50")
    gain = MV_PER_V * (r["v170_meter"] - r["v0_meter"]) / (r["v170_mv"] - r["v0_mv"])
    if not 0.94 <= gain <= 1.06:
        stop(f"bus gain {gain:.3f} is outside 6 %: check the wiring and the meter")
    worst = max(abs((r[f"v{p}_mv"] - ZERO_MV - offset) / MV_PER_V * gain - r[f"v{p}_meter"]) for p in POINTS)
    bound = math.ceil((worst + r["meter_error_v"]) * 1000 * MV_PER_V / gain)
    if bound > MAX_BOUND_UV / max(gain, 1):
        stop(f"the bus reading can be {(worst + r['meter_error_v']):.1f} V wrong; the limit is 5 V")
    return round(offset * 1000), round(gain * 1e6), bound


def coil_stop_max(r, amps):
    """Highest stop for the coil's sensor at that coil limit, C. It sits between the two sections and reads less than the inner turns. Off the winding's 130 come the difference found at the highest step
    so far, grown with the current's square to the trip 5 % over the limit, and 10 more, because weaker cooling widens it at the same current (9 by enclosure/air.py); at least 15 in all."""
    most = lambda s, a: math.floor(130 - max(15.0, 10 + (s["coil"] - s["coil_read"]) * (1.05 * amps / a) ** 2))
    done = {float(a): s for a, s in good_steps(r).items() if float(a) <= amps and "coil_read" in s}
    bad = [most(x["got"], float(n[5:])) for n, x in r.get("failed", {}).items() if n.startswith("step ") and float(n[5:]) <= amps]      # a failed step counts here: it may have shown a larger difference
    return min([most(done[max(done)], max(done)) if done else 105] + bad)


def fan_setting(r):
    """The quieter speed table, or nothing for the full one. The readings are taken at full speed and brought down to the new one here."""
    pct = r.get("fan_pct", 100)
    if pct == 100:
        return []
    missing = [n for n in ("fan_pa", "fan_lane_ms", "fan_k1_c") if n not in r]
    if missing or "coil_read" not in good_steps(r).get("28", {}):
        stop(f"fans at {pct:g} % need: " + ", ".join(missing or ["`step 28`"]))
    least = math.ceil(100 * math.sqrt(FAN_PA / r["fan_pa"]))
    if pct < least:
        stop(f"{r['fan_pa']:g} Pa allows no slower fans than {least} %" if least < 100 else f"{r['fan_pa']:g} Pa allows no slower fans: over {FAN_PA:g} is needed")
    if r["fan_lane_ms"] * pct / 100 < FAN_LANE:
        stop(f"the air under the transistors would be {r['fan_lane_ms'] * pct / 100:.1f} m/s at {pct:g} %; {FAN_LANE:g} is needed")
    k1 = 25 + (r["fan_k1_c"] - 25) * (100 / pct) ** 0.8            # assumed: the rise goes with the air's speed to the power 0.8, as in a duct
    if k1 > FAN_K1:
        stop(f"the copper beside relay K1 would reach about {k1:.0f} C at {pct:g} %; {FAN_K1:g} is the most")
    return [f"TEMPER_BENCH_FAN_PCT={int(pct)}"]


def settings(image, r):
    """The image's build settings, or stop with what is missing."""
    lines = ["TEMPER_POWER_HW_BINDING=y", "TEMPER_BENCH_COOKER=y", f"TEMPER_BENCH_COIL_MAX_C={int(r.get('coil_max_c', 105))}",
             "TEMPER_POWER_WALL_SENSOR=y"]                                  # power board s59
    amps = r.get("tank_a", 17.5) if image == "cook" else 17.5
    lines.append(f"TEMPER_POWER_TANK_CEILING_DA={round(amps * 10)}")
    most = coil_stop_max(r, amps)
    if r.get("coil_max_c", 105) > most:
        stop(f"coil_max_c {r['coil_max_c']:g} could let the coil's inner turns pass 130 C at {amps:g} A: {most} at most")
    if image == "inhibited":
        return lines
    need = list(BENCH_BY) + (list(COOK_BY) if image == "cook" else [])
    missing = [n for n in need if n not in r]
    if missing:
        stop(f"the {image} image needs: " + ", ".join(missing))
    for who in ("reviewer_bench", "reviewer_mains")[:2 if image == "cook" else 1]:
        if r.get(who + "_firmware") != firmware_id():
            stop(f"the firmware changed since {who} agreed; `set {who} NAME` again once they agree")
    offset, gain, bound = calibration(r)
    if image == "cook":
        if r["mains_bound_uv"] < bound:
            stop(f"the mains bound must be at least D1's own {bound} uV")
        bound = math.ceil(r["mains_bound_uv"])
        if bound > MAX_BOUND_UV / max(gain / 1e6, 1):
            stop("the mains bound is over the 5 V limit")
    rms = round(1e6 * r["rms_true_a"] / r["rms_read_a"])
    if not 900000 <= rms <= 1100000:
        stop("the tank current reading is more than 10 % off")
    lines += [f"TEMPER_POWER_MODE_{'COMMISSIONED' if image == 'cook' else 'BENCH'}=y", f"TEMPER_POWER_RMS_GAIN_PPM={rms}",
              f"TEMPER_POWER_CT_MON_ZERO_MV={round(r['ct_zero_mv'])}", f"TEMPER_POWER_VBUS_OFFSET_UV={offset}",
              f"TEMPER_POWER_VBUS_GAIN_PPM={gain}", f"TEMPER_POWER_VBUS_ERROR_BOUND_UV={bound}",
              "TEMPER_POWER_VBUS_TRIPS_VERIFIED=y", "TEMPER_POWER_CT_ZC_INVERTED=" + ("y" if r["ct_zc_inverted"] else "n"), "TEMPER_POWER_F_MAX_HZ=" + ("60000" if image == "cook" else str(int(r.get("f_max_hz", 50000))))]   # cook: every tank check starts at 60 kHz; from 50, 5 to 22 % of pans trip at 17.5 A (tank/noise_check.txt)
    if image == "bench-q3":
        lines.append("TEMPER_BENCH_FIRST_PULSE_Q3=y")                       # TRIP-TEST.md's other direction
    if image == "bench-edge":
        lines += ["TEMPER_BENCH_EDGE=y", "APP_PROJECT_VER_FROM_CONFIG=y", 'APP_PROJECT_VER="bench-edge"']      # its own name, also in the chip's boot lines
    if image == "cook":
        pair = [r.get(n) for n in WALL_PAIR]
        if (None in pair) != (pair == [None] * 3):
            stop("the wall sensor needs all of " + ", ".join(WALL_PAIR))
        if any(r.get(n + "_firmware") != firmware_id() for n in WALL_PAIR):
            pair = [None] * 3                                               # compared with another firmware: no trim for this one
        done = good_steps(r)
        for n, x in r.get("failed", {}).items():
            if n.startswith("step ") and float(n[5:]) <= amps and not x.get("cause"):
                stop(f"{n} failed ({x['why']}): lower tank_a, or `cause \"{n}\" \"what was found and changed\"` first")
        if amps > STEPS[0]:
            if amps not in STEPS:
                stop("tank_a goes up in steps: " + ", ".join(f"{a:g}" for a in STEPS))
            if None in pair:
                stop("check the wall sensor against a wall meter before a coil limit over 17.5 A")
            if None in (r.get("wall_drift"), *pair) or r.get("wall_drift_firmware") != firmware_id():
                stop("the wall sensor was not compared, cold and hot, with this firmware: wall_meter_a, wall_error_a, wall_untrimmed_a, then wall_drift (MAINS-S57.md part 3 item 1)")
            if not RANGE["wall_drift"][0] <= r.get("wall_drift", 0) <= WALL_DRIFT_MAX:
                stop("over 17.5 A allows 15 A from the wall: compare the wall sensor cold and hot first, `set wall_drift` (MAINS-S57.md part 3 item 1)")
            if r.get("reviewer_raised_firmware") != firmware_id() or "reviewer_raised" not in r:
                stop("over 17.5 A needs reviewer_raised, for this firmware")
            left = [f"{a:g}" for a in STEPS if a < amps and "coil_read" not in done.get(f"{a:g}", {})]
            if left:
                stop("no temperatures recorded with this firmware at " + ", ".join(left) + " A: `step`")
            for a, b in zip(STEPS, STEPS[1:]):
                if b <= amps and too_warm(done[f"{a:g}"], a, b):
                    stop(f"the step at {a:g} A allows no {b:g} A: in a {WARM} C kitchen " + ", ".join(too_warm(done[f'{a:g}'], a, b)) + f"; under {WARM_MAX} is needed")
            if amps > 20:
                left = [n for n in OVER_20 if n not in r]
                if left:
                    stop("over 20 A needs: " + ", ".join(left))
                if int(re.match(BOARD, r["board"])[1]) < 3:
                    stop("over 20 A needs board revision R3 or later, not " + r["board"])
            if pair[0] - pair[1] < 12 <= max(s["wall"] for s in done.values()):
                stop("the wall current has passed 12 A since the wall sensor was compared: compare it again at 12 A or more, the meter's error taken off")
            lines.append("TEMPER_POWER_S59_RAISED=y")
        wall = 0 if None in pair else round(1e6 * (pair[0] + pair[1]) / pair[2])
        if wall and not 900000 <= wall <= 1100000:
            stop("the wall sensor is more than 10 % off")
        lines += [f"TEMPER_POWER_WALL_TRIM_PPM={wall}", "TEMPER_POWER_CALIBRATED=y", f"TEMPER_POWER_VSW_DELAY_NS={int(r['vsw_delay_ns'])}",
                  f"TEMPER_POWER_CT_ZC_DELAY_NS={int(r['ct_zc_delay_ns'])}", *fan_setting(r)]
    return lines


def idf(image, *args):
    """Run idf.py on a private copy, so nothing in the repository changes."""
    d = os.path.join(BUILD, image)
    cmd = '. "$0/export.sh" >/dev/null && exec idf.py "$@"'
    env = dict(os.environ, IDF_COMPONENT_MANAGER="0", IDF_TARGET="esp32s3")
    return subprocess.run(["bash", "-c", cmd, IDF, f"-DSDKCONFIG={d}/sdkconfig",
                           f"-DSDKCONFIG_DEFAULTS=sdkconfig.defaults;{d}/extra", *args], cwd=d, env=env).returncode


def kconfig_defaults():
    """{name: default} of the power stage's build settings, as sdkconfig writes them."""
    parts = re.split(r"^config (\w+)\n", open(os.path.join(FW, "components/power/Kconfig")).read(), flags=re.M)
    return {n: m[1] for n, body in zip(parts[1::2], parts[2::2]) for m in [re.search(r"^    default (\S+)$", body, re.M)] if m}


def finished(image, text, got):
    """Refuse a build whose finished settings lack one of ours, or hold one that no cooking image may have."""
    lost = [s for s in text.split() if s not in got and not (s.endswith("=n") and f"# {s[:-2]} is not set" in got)]      # the build drops a setting it does not accept
    if lost:
        stop("the build dropped: " + ", ".join(lost))
    never = [s for s in ("CONFIG_TEMPER_POWER_NO_OFF_CHECK=y", "CONFIG_TEMPER_LINE_PAUSE=y") if s in got]
    if image == "cook" and never:
        stop("no cooking with " + ", ".join(never) + ": take it out of sdkconfig.defaults")
    slow = [s for s in got if s.startswith("CONFIG_TEMPER_BENCH_FAN_PCT=") and s != "CONFIG_TEMPER_BENCH_FAN_PCT=100" and s not in text.split()]
    if slow:
        stop("slower fans without their readings: take " + slow[0] + " out of sdkconfig.defaults and `set fan_pct`, fan_pa, fan_lane_ms and fan_k1_c")
    ours = text.split()
    for s in got:
        n, _, v = s.partition("=")
        if n == "CONFIG_TEMPER_BENCH_SPRUNG_MAX_C" and v != "0":
            stop("no image from here is for the sprung pan sensor: take " + s + " out of sdkconfig.defaults")
        if n in ("CONFIG_TEMPER_POWER_S59_RAISED", "CONFIG_TEMPER_POWER_MODE_BENCH", "CONFIG_TEMPER_POWER_MODE_COMMISSIONED") and v == "y" and s not in ours:
            stop(f"{s} is not this image's: take it out of sdkconfig.defaults")
        if image == "cook" and n.startswith("CONFIG_TEMPER_") and s not in ours and v != kconfig_defaults().get(n[7:], v if v != "y" else ""):
            stop(f"{s} was not asked for: a cook image holds the readings' settings and else only the defaults")
    if image != "bench-q3" and "CONFIG_TEMPER_BENCH_FIRST_PULSE_Q3=y" in got:
        stop("TEMPER_BENCH_FIRST_PULSE_Q3 is for the bench-q3 image only")
    if image != "bench-edge" and "CONFIG_TEMPER_BENCH_EDGE=y" in got:
        stop("TEMPER_BENCH_EDGE is for the bench-edge image only")


def build(image):
    firmware = firmware_id()
    text = "".join(f"CONFIG_{s}\n" for s in settings(image, load()))
    d = os.path.join(BUILD, image)
    os.makedirs(d, exist_ok=True)
    for f in ("sdkconfig", "extra", "built"):
        if os.path.exists(os.path.join(d, f)):
            os.remove(os.path.join(d, f))
    for f in ("components", "main", "tools"):
        shutil.rmtree(os.path.join(d, f), ignore_errors=True)
        shutil.copytree(os.path.join(FW, f), os.path.join(d, f))
    for f in ROOT_FILES:
        shutil.copy(os.path.join(FW, f), d)
    with open(os.path.join(d, "extra"), "w") as f:
        f.write(text)
    if idf(image, "build"):
        stop("the build failed; see above")
    got = open(os.path.join(d, "sdkconfig")).read().splitlines()
    finished(image, text, got)
    with open(os.path.join(d, "built"), "w") as f:
        f.write(firmware + "\n" + text)
    print(f"{image} image is ready.")


def same_board(port):
    """The readings belong to one controller: note its chip address the first time, refuse any other."""
    cmd = '. "$0/export.sh" >/dev/null 2>&1 && exec python -m esptool --chip esp32s3 -p "$1" read_mac'
    out = subprocess.run(["bash", "-c", cmd, IDF, port], capture_output=True, text=True).stdout
    m = re.search(r"MAC:\s*([0-9a-f:]{17})", out)
    if not m:
        stop("the controller's chip address could not be read; check the cable and port")
    r = load()
    if r.setdefault("controller", m[1]) != m[1]:
        stop(f"this is controller {m[1]}, but the readings are for {r['controller']}. Use another BRINGUP_FILE for it")
    save(r)


def flash(image, port):
    text = "".join(f"CONFIG_{s}\n" for s in settings(image, load()))
    mark = os.path.join(BUILD, image, "built")
    if not os.path.exists(mark) or open(mark).read() != firmware_id() + "\n" + text:
        stop(f"build the {image} image first: the readings or the firmware changed, or it was never built")
    same_board(port)
    if image == "cook" and input("Mains unplugged, and the pan off the glass? Type yes: ") != "yes":
        stop("nothing was flashed")
    if image == "bench-edge" and input(EDGE_ASK) != "EDGE":
        stop("nothing was flashed")
    if idf(image, "-p", port, "flash"):
        stop("flashing failed; see above")
    if image == "bench-edge":
        print("This controller now holds the EDGE TEST, not the cooker's program. Afterwards flash the image you need next, and look at its first words.")
    print(RELEASE)


def plain(line):
    """One `diag power` line to a short sentence, or None."""
    m = re.search(r"power: (\w+), fault (.+?), reading (\S+) .*VBUS (\S+) mV = (\S+) V \| CT_MON (\S+) mV.*tank\s+(\S+) A rms", line)
    if m:
        return (f"{m[1]}  fault: {m[2]}  reading {m[3]}  bus {m[5]} V ({m[4]} mV)  current sensor {m[6]} mV  tank {m[7]} A")
    if "current-direction trips" in line and "YES" in line:
        return "    " + line[line.index("current-direction"):].strip()
    m = re.search(r"wall current (\S+) A rms \((.+?)\)(?:, before trim (\S+) A)?", line)
    if m:
        return f"    wall {m[1]} A ({m[2]})" + (f", before trim {m[3]} A" if m[3] else "")
    m = re.search(r"PERMIT (\d) BUS_FAULT (\d) latch_ok (\d) rail_ok (\d)", line)
    if m:
        return f"    power allowed: {'YES' if m[1] == '1' else 'no'}  bus fault {m[2]}  latch ok {m[3]}  rail ok {m[4]}"
    return None


def watch(port):
    try:
        import serial
    except ImportError:
        stop(f"run this with ESP-IDF's Python (it has pyserial): . {IDF}/export.sh, then python bringup.py watch {port}")
    with serial.Serial(port, 115200, timeout=0.2) as s:
        due = 0
        while True:
            if time.time() >= due:
                s.write(b"diag power\n")
                due = time.time() + 1
            t = plain(s.readline().decode(errors="replace"))
            if t:
                print(t)


def step(amps, got):
    """Record one step's temperatures. Refuses a step that is not the present one, is incomplete, or passed a limit."""
    r = load()
    if float(amps) != r.get("tank_a", STEPS[0]) or float(amps) not in STEPS:
        stop(f"the cook image is set to {r.get('tank_a', STEPS[0]):g} A, not {amps}")
    evidence = got.get("evidence", "").strip()
    got = {k: x for k, x in got.items() if k != "evidence"}
    missing, extra = [k for k in ("room", *STEP_MAX) if k not in got], [k for k in got if k not in ("room", *STEP_MAX, *STEP_MORE)]
    if missing or extra or not evidence:
        stop("; ".join(filter(None, [missing and "missing: " + ", ".join(missing), extra and "no such place: " + ", ".join(extra), not evidence and "evidence= names the photo or log"])))
    try:
        v = {k: float(x) for k, x in got.items()}
    except ValueError:
        stop("those are not numbers")
    if not all(math.isfinite(x) and x > 0 for x in v.values()):
        stop("those are not numbers over 0")
    name = f"step {float(amps):g}"
    over = [f"{k} {x:g} (most {({**STEP_MAX, **STEP_MORE})[k]})" for k, x in v.items() if k != "room" and x > {**STEP_MAX, **STEP_MORE}[k]]
    over += [f"{k} is over 20 C above its air" for k in ("cap", "c5c6", "films") if v[k] - v[k + "_air"] > 20]
    if v["coil"] < v["coil_read"]:
        over.append("the inner turns cannot be cooler than the coil's sensor: swapped, or the thermocouple has come off")
    cold = [k for k in v if k not in ("room", "wall", "under") and not k.endswith("_air") and v[k] <= v["room"]]
    if cold:
        over.append("no warmer than the room, so the thermocouple has come off: " + ", ".join(cold))
    if over:
        fail(r, name, {**v, "evidence": evidence}, "go no higher; lower tank_a: " + ", ".join(over))
    if v["room"] > ROOM_MAX:
        note(r, name, {**v, "evidence": evidence}, "not taken", "room too warm")
        save(r)
        stop(f"the room was {v['room']:g} C: runs for the record are made at {ROOM_MAX} or less (MAINS-S57.md part 3)")
    ready(r, name)
    r.get("failed", {}).pop(name, None)
    note(r, name, {**v, "evidence": evidence}, "passed")
    r.setdefault("steps", {})[f"{float(amps):g}"] = {**v, "evidence": evidence, "firmware": firmware_id()}
    save(r)
    print(f"{amps} A recorded")
    up = [a for a in STEPS if a > float(amps)][:1] or [float(amps)]
    print(f"coil_max_c for {up[0]:g} A: {coil_stop_max(r, up[0])} at most")
    print(f"at {up[0]:g} A in a {WARM} C kitchen: " + ", ".join(f"{n} {t:.0f}" for n, t in project(v, float(amps), up[0]).items()))
    if up[0] > float(amps) and too_warm(v, float(amps), up[0]):
        print("GO NO HIGHER: " + ", ".join(too_warm(v, float(amps), up[0])) + f"; under {WARM_MAX} is needed. Find out why")


def show():
    r = load()
    for title, names in (("For the bench image", BENCH_BY), ("For the cook image, as well", COOK_BY), ("Optional", {**EXTRA, **COOK_EXTRA})):
        print(title)
        for n, what in names.items():
            print(f"  {n:<16} {str(r.get(n, '-')):<12} {what}")
    for image, names in (("inhibited", {}), ("bench", BENCH_BY), ("cook", {**BENCH_BY, **COOK_BY})):
        left = [n for n in names if n not in r]
        print(f"{image}: " + ("ready to build" if not left else f"{len(left)} readings missing"))
    for n, x in r.get("failed", {}).items():
        print(f"FAILED, not passed again yet: {n}: {x['why']}. Cause: {x.get('cause', 'not written down')}")
    print(RELEASE)


def changed(r, name, why):
    """Releases and readings that rested on this one."""
    clear(r, ("reviewer_mains",) if name in {**COOK_BY, **COOK_EXTRA} else ("reviewer_bench",) if name in EXTRA else ("reviewer_bench", "reviewer_mains"), why)      # approved for those numbers only
    if name in WALL_PAIR:
        clear(r, ("wall_drift",), "it belonged to the trim before")
    if name in ("rms_true_a", "rms_read_a"):
        clear(r, ("steps",), "the coil's current was measured anew")
    if name not in COOK_EXTRA and name not in EXTRA:
        clear(r, ("reviewer_raised",), why)


def put(name, value):
    if name not in {**BENCH_BY, **COOK_BY, **EXTRA, **COOK_EXTRA}:
        stop("unknown name; see `show`")
    r = load()
    if name.startswith("reviewer"):
        if not value.strip():
            stop("the reviewer's name is empty")
        if name == "reviewer_raised" and not ({*WALL_PAIR, "wall_drift"} <= set(r) and "17.5" in good_steps(r)):
            stop("that release needs MAINS-S57.md part 2's readings first, made with this firmware: the wall meter's three and `step 17.5`, and part 3 item 1's wall_drift")
        r[name + "_firmware"] = firmware_id()
    elif name in TEXT:
        value = value.strip()
        if not value:
            stop(f"{name} is empty")
        if name == "board":
            if not re.match(BOARD, value):
                stop("the board's name is like s59-R3-1: type, revision, its own number")
            if r.get("board", value) != value:
                stop(f"these readings are for {r['board']}. Use another BRINGUP_FILE for {value}")
        changed(r, name, "a reading changed")
    else:
        try:
            value = float(value)
        except ValueError:
            stop("that is not a number")
        lo, hi = RANGE[name]
        if not math.isfinite(value) or name in WHOLE and value != int(value):
            stop(f"{name} must be a whole number" if math.isfinite(value) else "that is not a number")
        if not lo <= value <= hi:
            if name in CHOSEN:
                stop(f"{name} must be {lo:g} to {hi:g}")
            why = f"{value:g}, and {lo:g} to {hi:g} is needed"
            if name == "wall_drift" and value > hi:
                why = f"the wall sensor reads {100 * (value - 1):.1f} % low at one temperature; {100 * (hi - 1):.1f} is the most. No 15 A with this board: see OPEN.md H20"
            fail(r, name, value, why)
        ready(r, name)
        r.get("failed", {}).pop(name, None)
        changed(r, name, "a reading changed")
        if name in (*WALL_PAIR, "wall_drift"):
            r[name + "_firmware"] = firmware_id()
    r[name] = value
    note(r, name, value, "recorded")
    save(r)


if __name__ == "__main__":
    a = sys.argv[1:]
    images = ("inhibited", "bench", "bench-q3", "bench-edge", "cook")
    if a == ["show"]:
        show()
    elif len(a) == 3 and a[0] == "set":
        put(a[1], a[2])
    elif len(a) > 2 and a[0] == "step" and all("=" in x for x in a[2:]):
        step(a[1], dict(x.split("=", 1) for x in a[2:]))
    elif len(a) == 3 and a[0] == "cause":
        cause(a[1], a[2])
    elif len(a) == 2 and a[0] == "build" and a[1] in images:
        build(a[1])
    elif len(a) == 3 and a[0] == "flash" and a[1] in images:
        flash(a[1], a[2])
    elif len(a) == 2 and a[0] == "watch":
        watch(a[1])
    else:
        sys.exit(__doc__)
