#!/usr/bin/env python3
"""Fault injection in the target's own files (test_target_files.c, test_panel_task.c, and test_box_fans.c for the fans' law): a wrong channel, a swapped sign, a line that is gone. KILLED = one of them failed.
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
FANS, KCONFIG = "components/control/box_fans.c", "components/power/Kconfig"
TESTS = ("test_target_files", "test_panel_task")
MUTANTS = [
    ("heatsink_takes_the_coils_channel", TIO, "in.sink = u.code[CTRL_U15_CH_SINK]", "in.sink = u.code[CTRL_U15_CH_COIL]"),
    ("15v_stop_dropped", TIO, "s_v15_stop = o->v15_stop;", "s_v15_stop = false;"),
    ("left_fan_always_good", TIO, "tach_ok && box_fans_rpm_ok(s_blower.tach.rpm, s_box_fans.judged)", "tach_ok"),
    # a slow fan, thermal_io.c, main.c and box_fans.c
    ("slow_left_unseen", TIO, "tach_ok && box_fans_rpm_well(s_blower.tach.rpm, s_box_fans.judged)", "tach_ok"),
    ("slow_right_unseen", MAIN, "fan_ok && box_fans_count_well(fan2.tach_count, thermal_box_fan_judged())", "fan_ok"),
    ("slow_right_not_noted", TIO, "    box_fan_note(&s_right_well, well, esp_timer_get_time() / 1000);\n", "    box_fan_note(&s_right_well, turning, esp_timer_get_time() / 1000);\n"),
    ("slow_changes_nothing", TIO, "coil_sensor_fault || slow, coil", "coil_sensor_fault, coil"),
    ("slow_lifts_the_coil_clamp", TIO, "coil_sensor_fault ? COIL_SENSOR_FAULT_TANK_MAX_A : BOX", "slow ? BOX_FAN_SLOW_COIL_A : coil_sensor_fault ? COIL_SENSOR_FAULT_TANK_MAX_A : BOX"),
    ("slow_over_with_one_bad_in_the_10_s", FANS, "held ? BOX_FAN_AGAIN_MS : BOX_FAN_SLOW_MS", "BOX_FAN_SLOW_MS"),
    ("slow_lowers_the_fans_order", TIO, "if (slow) tank_a *= 28.0f / BOX_FAN_SLOW_COIL_A;", ""),
    ("slow_raises_it_too_little", TIO, "tank_a *= 28.0f / BOX_FAN_SLOW_COIL_A;", "tank_a *= 1.01f;"),
    ("slow_told_as_for_less", TIO, "if (slow) tank_a *= 28.0f / BOX_FAN_SLOW_COIL_A;", "if (slow) tank_a *= BOX_FAN_SLOW_COIL_A / 28.0f;"),
    ("slow_from_power_up", TIO, "at > FANS_KNOWN_MS && box_fans_slow", "box_fans_slow"),
    ("slow_only_when_both", FANS, "within(left_well, now_ms, most) && within(right_well", "within(left_well, now_ms, most) || within(right_well"),
    ("slow_over_at_once", FANS, "now_ms - s->slow_ms < BOX_FAN_WELL_MS;", "now_ms - s->slow_ms < 1;"),
    ("slow_after_one_reading", FANS, "held ? BOX_FAN_AGAIN_MS : BOX_FAN_SLOW_MS", "BOX_FAN_AGAIN_MS"),
    ("slow_28_a", FANS.replace(".c", ".h"), "#define BOX_FAN_SLOW_COIL_A  26.5f", "#define BOX_FAN_SLOW_COIL_A  28.0f"),
    ("slow_from_85", FANS.replace(".c", ".h"), "#define BOX_FAN_SLOW         0.9f", "#define BOX_FAN_SLOW         0.85f"),
    ("slow_hides_a_stop", FANS, "return BOX_FAN_STOPPED * BOX_FAN_RPM *", "return 0.65f * BOX_FAN_RPM *"),
    ("pickup_is_well", FANS, "* BOX_FAN_SLOW && rpm <= BOX_FAN_RPM_MOST; }", "* BOX_FAN_SLOW; }"),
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
    # the fans before the first START: the latch alone is no trip, everything else still is (the table in test_target_files.c)
    ("latch_at_power_up_is_a_trip", TIO, "(in.latched_fault && counts)", "in.latched_fault"),
    ("latch_never_counts", TIO, "(in.latched_fault && counts)", "false"),
    ("later_latch_is_no_trip", TIO, "counts |= cleared || platform", "counts |= platform"),
    ("power_flows_and_fans_do_not_care", TIO, "alone || power_stage_still_on() ||", "alone ||"),
    ("a_stopped_fan_alone_does_not_care", TIO, "other || alone || power", "other || power"),
    ("readings_judged_late", TIO, "{2000u, 6000u, 10000u}", "{60000u, 6000u, 10000u}"),
    ("start_refusals_judged_late", TIO, "{2000u, 6000u, 10000u}", "{2000u, 60000u, 10000u}"),
    ("stage_judged_late", TIO, "{2000u, 6000u, 10000u}", "{2000u, 6000u, 60000u}"),
    ("sm_stop_not_heard", TIO, "cleared || platform_fan_full_speed_requested() ||", "cleared ||"),
    ("service_trip_not_heard", TIO, "platform_fan_full_speed_requested() || power_stage_tripped()", "platform_fan_full_speed_requested()"),
    ("start_refusals_not_heard", TIO, "{readings, thermal_blower_start_permitted() && ", "{readings, "),
    ("no_pan_reading_not_heard", TIO, "thermal_blower_start_permitted() && isfinite(read_pan_temperature())", "thermal_blower_start_permitted()"),
    ("stage_not_heard", TIO, "power_arm_reason() == NULL};", "true};"),
    ("rim_fault_not_heard", TIO, " && !s_rim_sensor_fault, now_ms)", ", now_ms)"),
    ("what_went_is_forgotten", TIO, "if (bad[k] >= 3u) counts = true;", "counts = bad[k] >= 3u || (k && counts);"),
    ("a_blink_counts", TIO, "if (bad[k] >= 3u)", "if (bad[k] >= 1u)"),
    ("no_time_for_relay_k2", TIO, "{2000u, 6000u, 10000u}", "{2000u, 6000u, 1000u}"),
    ("no_time_for_the_fans", TIO, "{2000u, 6000u, 10000u}", "{2000u, 200u, 10000u}"),
    ("never_judged", TIO, "judged[k] |= good[k] || now_ms > FIRST_MS[k];", "judged[k] |= good[k];"),
    ("expander_silent", TIO, "const bool other = !exp_ok || in", "const bool other = in"),
    ("sink_comparator", TIO, "in.hs_fault || in.coil_fault || sink_low", "in.coil_fault || sink_low"),
    ("coil_comparator", TIO, "in.hs_fault || in.coil_fault || sink_low", "in.hs_fault || sink_low"),
    ("sink_too_cold", TIO, "in.coil_fault || sink_low || coil_low", "in.coil_fault || coil_low"),
    ("coil_too_cold", TIO, "sink_low || coil_low || coil_sensor_fault;", "sink_low || coil_sensor_fault;"),
    ("coil_sensor_fault", TIO, "sink_low || coil_low || coil_sensor_fault;", "sink_low || coil_low;"),
    ("warm_board_air", TIO, "trip || s_air_warm", "trip"),
    ("fans_do_not_hear_of_the_pan", TIO, "    box_fans_pan(&s_box_fans, read_pan_temperature(), s_rim_glass_c);\n", ""),
    ("only_the_glass", TIO, "    box_fans_pan(&s_box_fans, read_pan_temperature(),", "    box_fans_pan(&s_box_fans, NAN,"),
    ("only_the_pan", TIO, "read_pan_temperature(), s_rim_glass_c);", "read_pan_temperature(), NAN);"),
    # the fans' law and its setting (test_box_fans.c at 100, 84 and 75 %)
    ("fan_table_84_for_everyone", KCONFIG, "    range 75 100\n    default 100", "    range 75 100\n    default 84"),
    ("stall_limit_unscaled", FANS, "BOX_FAN_STOPPED * BOX_FAN_RPM * fmaxf(speed, BOX_FAN_LEAST)", "BOX_FAN_STOPPED * BOX_FAN_RPM * fmaxf(speed, BOX_FAN_MIN)"),
    ("drive_unscaled", FANS, "(fmaxf(speed, BOX_FAN_LEAST) * BOX_FAN_RPM - ", "(fmaxf(speed, BOX_FAN_MIN) * BOX_FAN_RPM - "),
    ("pan_and_current_not_capped", FANS, "fminf(1.0f, share * share + f->pan)", "(share * share + f->pan)"),
    ("fault_scaled", FANS, "float want = 1.0f;", "float want = BOX_FAN_AIR;"),
    ("no_pan_is_a_cold_pan", FANS, "BOX_FAN_PAN_HI_C) : 1.0f", "BOX_FAN_PAN_HI_C) : 0.0f"),
    ("falls_from_an_untold_speed", FANS, "fminf(f->speed, fmaxf(f->order, BOX_FAN_LEAST));", "f->speed;"),
    ("no_calm_fall", FANS, "(told > BOX_FAN_CALM ? BOX_FAN_FALL_PER_S : BOX_FAN_FALL_CALM)", "BOX_FAN_FALL_PER_S"),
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


def fans(root: Path, pct: int) -> list[str]:
    inc = [root / d for d in ("components/control", "components/power/include", "components/sensors/include", "components/hal/include", ".")]
    return ["cc", "-std=c11", "-O1", "-w", "-UNDEBUG", "-DCONFIG_TEMPER_BENCH_COOKER=1", "-DCONFIG_TEMPER_BENCH_COIL_MAX_C=105", f"-DCONFIG_TEMPER_BENCH_FAN_PCT={pct}",
            f'-DKCONFIG_FILE="{root / KCONFIG}"', *[f"-I{i}" for i in inc], "-o", str(root / "x"), str(root / "test/test_box_fans.c"), str(root / FANS),
            str(root / "components/control/thermal_mgmt.c"), "-lm"]


def run(root: Path) -> tuple[str, str]:
    for test in (*TESTS, 100, 84, 75):
        c = subprocess.run(fans(root, test) if isinstance(test, int) else command(root, test), capture_output=True, text=True)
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
    for test in (*TESTS, "test_tmag5170", "test_box_fans"):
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

        with ThreadPoolExecutor(3) as pool:
            ok = list(pool.map(one, [m for m in MUTANTS if k in m[0]]))
    print(f"{sum(ok)}/{len(ok)} mutants killed")
    return 0 if all(ok) else 1


if __name__ == "__main__":
    sys.exit(main())
