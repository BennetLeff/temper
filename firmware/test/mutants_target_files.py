#!/usr/bin/env python3
"""Fault injection in the target's own files (test_target_files.c, test_panel_task.c): a wrong channel, a swapped sign, a line that is gone. KILLED = one of the two failed.
The first six are from the independent review of 2026-12-29, where nothing noticed them. Same method as mutants_k1_k2.py.

    python3 firmware/test/mutants_target_files.py [-k part of a name]        # about 1 min, four at a time
"""
import argparse, re, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

FW = Path(__file__).resolve().parent.parent
TIO, PLAT, BRD, MAIN = "main/thermal_io.c", "main/platform/platform_esp32.c", "components/hal/esp32/controller_board_esp32.c", "main/main.c"
PINS = "components/hal/include/controller_pins.h"
UI = "main/platform/ui_esp32.c"
TESTS = ("test_target_files", "test_panel_task")
MUTANTS = [
    ("heatsink_takes_the_coils_channel", TIO, "in.sink = u.code[CTRL_U15_CH_SINK]", "in.sink = u.code[CTRL_U15_CH_COIL]"),
    ("15v_stop_dropped", TIO, "s_v15_stop = o->v15_stop;", "s_v15_stop = false;"),
    ("left_fan_always_good", TIO, "tach_ok && box_fans_rpm_ok(s_blower.tach.rpm, s_box_fans.judged)", "tach_ok"),
    ("15v_word_lost", PLAT, "s->v15 = board_v15();", "s->v15 = NULL;"),
    ("fan_off_inverted", BRD, "bool off = !on;", "bool off = on;"),
    ("sounder_dead", MAIN, "(void)ctrl_board_sounder(state_machine_sounder());", ""),
    ("right_fan_ignored", MAIN, "fan_ok && box_fans_count_ok(fan2.tach_count, thermal_box_fan_judged())", "fan_ok"),
    ("coil_takes_the_sinks_channel", TIO, "in.coil = u.code[CTRL_U15_CH_COIL]", "in.coil = u.code[CTRL_U15_CH_SINK]"),
    ("air_takes_the_15v_channel", TIO, "in.air = u.code[CTRL_U15_CH_AIR]", "in.air = u.code[CTRL_U15_CH_V15]"),
    ("adc_pins_swapped", TIO, "in.sink_pin_mv = mv[N21_THERMAL_HS];", "in.sink_pin_mv = mv[N21_THERMAL_COIL];"),
    ("merge_swaps_the_beads", TIO, "u.code[coil ? CTRL_U15_CH_COIL : CTRL_U15_CH_SINK]", "u.code[coil ? CTRL_U15_CH_SINK : CTRL_U15_CH_COIL]"),
    ("air_stop_dropped", TIO, "s_board_stop = board_watch_stop(o);", "s_board_stop = NULL;"),
    ("air_cap_ignored", TIO, "return blower < air ? blower : air;", "(void)air; return blower;"),
    ("start_without_fans", TIO, "if (!both_fans(box_fan_may_start) || thermal_blower_diag() != BLOWER_DIAG_OK) return false;", ""),
    ("start_without_15v", TIO, "if (s_v15_word || !s_air_ready", "if (!s_air_ready"),
    ("one_fan_is_enough", TIO, "return ok(&s_right_fan, now) && ok(&s_left_fan, now);", "return ok(&s_right_fan, now) || ok(&s_left_fan, now);"),
    ("fans_swapped_in_words", TIO, "*right = box_fan_turning(&s_right_fan, now);", "*right = box_fan_turning(&s_left_fan, now);"),
    ("fans_not_ordered", MAIN, "fan_drive = box_fans_drive(fan_speed);", "fan_drive = box_fans_drive(0.35f);"),
    ("sounder_stuck_on", MAIN, "(void)ctrl_board_sounder(state_machine_sounder());", "(void)ctrl_board_sounder(true);"),
    ("en_24v_inverted", BRD, "gpio_set_level((gpio_num_t)CTRL_GPIO_EN_24V, on ? 1 : 0)", "gpio_set_level((gpio_num_t)CTRL_GPIO_EN_24V, on ? 0 : 1)"),
    ("run_en_after_kill", BRD, "bool ok = ctrl_run_en_kill(&s_run_en, &s_ops);", "bool ok = true;"),
    ("bus_fault_not_read", PLAT, "return power_watch_bus_tripped(&t, bus_fault,", "return power_watch_bus_tripped(&t, false,"),
    ("24v_word_never_asked", PLAT, "    s_24v_word = power_watch_24v_step(", "    (void)power_watch_24v_step("),
    ("relay_not_ticked", PLAT, "    n21_relay_tick(b);\n", ""),
    ("board_word_lost", PLAT, "s->board = board_stop();", "s->board = NULL;"),
    ("glass_without_the_rim", TIO, "s_rim_glass_c = in.fresh ? board_rim_read(in.rim_mean) : NAN;", ""),
    ("map_air_is_15v", PINS, "#define CTRL_U15_CH_AIR             2", "#define CTRL_U15_CH_AIR             3"),
    ("map_sink_is_coil", PINS, "#define CTRL_U15_CH_SINK            4", "#define CTRL_U15_CH_SINK            5"),
    # what the outside watchdog is told of the pan sensor (main.c's control task)
    ("watchdog_dead_sensor_is_fresh", MAIN, "&monitor_progress, false), fresh);", "&monitor_progress, false), true);"),
    ("watchdog_no_answer_is_fresh", MAIN, " && pan.spi_ok", ""),
    ("watchdog_fault_is_fresh", MAIN, " && !pan.fault_status", ""),
    ("watchdog_short_is_fresh", MAIN, " && pan.r_ohm > RTD_SHORT_FAULT_OHM", ""),
    ("watchdog_open_is_fresh", MAIN, "pan.r_ohm < RTD_OPEN_FAULT_OHM;", "true;"),
    ("watchdog_nan_is_fresh", MAIN, "isfinite(pan.t_c) && ", ""),
    ("watchdog_monitor_always_alive", MAIN, "atomic_exchange(&monitor_progress, false)", "(atomic_store(&monitor_progress, false), true)"),
    # the panel's task (test_panel_task.c)
    ("knob_steps_dropped", UI, "s_knob.state, s_knob.pushed, steps);", "s_knob.state, s_knob.pushed, 0);"),
    ("knob_steps_twice", UI, "s_knob.state, s_knob.pushed, steps);", "s_knob.state, s_knob.pushed, 2 * steps);"),
    ("probe_time_stamped_once", UI, "    s_ui.food_ms = now;\n", "    if (changed) s_ui.food_ms = now;\n"),
    ("panel_always_present", UI, "ui_panel_pass(&s_ui.panel, now, present, stable", "ui_panel_pass(&s_ui.panel, now, true, stable"),
    ("probe_never_read", UI, "        rtd_food_service_tick(&s_food, (uint64_t)esp_timer_get_time());\n", ""),
    ("buttons_not_passed_on", UI, "stable = platform_debounce_step(&s_deb, raw, UI_DEBOUNCE_POLLS);", "(void)platform_debounce_step(&s_deb, raw, UI_DEBOUNCE_POLLS);"),
]


def command(root: Path, test: str) -> list[str]:
    cm = (FW / "test/CMakeLists.txt").read_text()
    t = root / "test"
    src = re.search(rf"add_executable\({test} {test}\.c (.*?)\)", cm, re.S)[1]
    src = src.replace("${TARGET_FILES}", re.search(r"set\(TARGET_FILES (.*?)\)", cm, re.S)[1]).split()
    defs = re.search(rf"target_compile_definitions\({test} PRIVATE (.*?)\)", cm, re.S)[1].split()
    inc = re.search(rf"target_include_directories\({test} BEFORE PRIVATE (.*?)\)", cm, re.S)[1].split()
    return ["cc", "-std=gnu11", "-O1", "-w", "-UNDEBUG", *[f"-D{d}" for d in defs], *[f"-I{t / i}" for i in inc], "-o", str(root / "x"),
            str(t / f"{test}.c"), *[str(t / s) for s in src], "-lm"]


def run(root: Path) -> tuple[str, str]:
    for test in TESTS:
        c = subprocess.run(command(root, test), capture_output=True, text=True)
        if c.returncode:
            return "COMPILE", c.stderr.strip().splitlines()[0]
        try:
            r = subprocess.run([str(root / "x")], capture_output=True, text=True, timeout=60)
        except subprocess.TimeoutExpired:
            return "KILLED", f"{test}: timeout"
        if r.returncode:
            return "KILLED", (r.stderr.strip().splitlines() or ["?"])[-1]
    return "SURVIVED", ""


def tree(root: Path) -> Path:
    for d in ("main", "components"):
        shutil.copytree(FW / d, root / d)
    (root / "test").mkdir()
    shutil.copytree(FW / "test/esp_stub", root / "test/esp_stub")
    for test in (*TESTS, "test_tmag5170"):
        shutil.copy(FW / f"test/{test}.c", root / "test")
    shutil.copy(FW / "config.h", root)
    return root


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("-k", default="")
    k = ap.parse_args().k
    with tempfile.TemporaryDirectory() as td:
        status, why = run(tree(Path(td) / "base"))
        if status != "SURVIVED":
            print(f"BASELINE: {status} {why}")
            return 1

        def one(m: tuple[str, str, str, str]) -> bool:
            name, f, old, new = m
            root = tree(Path(td) / name)
            text = (root / f).read_text()
            n = text.count(old)
            (root / f).write_text(text.replace(old, new))
            status, why = run(root) if n == 1 else ("NOT-APPLIED", f"pattern found {n} times")
            shutil.rmtree(root)
            print(f"{status:9s} {name:34s} {why[:120]}", flush=True)
            return status == "KILLED"

        with ThreadPoolExecutor(4) as pool:
            ok = list(pool.map(one, [m for m in MUTANTS if k in m[0]]))
    print(f"{sum(ok)}/{len(ok)} mutants killed")
    return 0 if all(ok) else 1


if __name__ == "__main__":
    sys.exit(main())
