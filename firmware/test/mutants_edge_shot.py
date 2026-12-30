#!/usr/bin/env python3
"""Planted faults for the image "bench-edge" (EDGE-TEST.md step 2): each must be caught by test_edge_shot.c, test_edge_fire.c,
test_edge_hw.c or test_edge_console.c. The last block is the reviewer's of 2026-12-30.
Works on a copy; one exact text for another, which must occur exactly once (or in `within`, once after that text). Survivors fail this script. Not planted: the pads' own
look at the plan, because edge_words() refuses the same plans.

    python3 firmware/test/mutants_edge_shot.py [-k NAME] [-j JOBS]
"""
import argparse, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

FW = Path(__file__).resolve().parent.parent
P = "components/power/"
SHOT, BIND, PADS, HEAD, CON = P + "edge_shot.c", P + "n21_binding.c", P + "edge_hw_esp32.inc", P + "include/edge_shot.h", "main/diag_console.c"
BOARD = [P + f + ".c" for f in ("wall_current n21_signal n21_binding power_service fullbridge_adapter burst_scheduler input_limits blower_aux line_zc "
                                "tank_freq off_check relay24").split()]
SUITES = {
    "shot": (["test/test_edge_shot.c", SHOT], []),
    "fire": (["test/test_edge_fire.c", SHOT, *BOARD], ["-Wno-unused-function", "-DCONFIG_TEMPER_BENCH_COOKER=1", "-DCONFIG_TEMPER_BENCH_EDGE=1",
                                                        "-DCONFIG_TEMPER_POWER_MODE_BENCH=1"]),
    "pads": (["test/test_edge_hw.c", SHOT], ["-Itest/edge_stub"]),
    "console": (["test/test_edge_console.c", SHOT, "components/platform/diag_cmd.c", "components/sensors/rtd_cal.c", "components/sensors/rtd_convert.c",
                 "components/control/thermal_mgmt.c"], ["-Wno-unused-function", "-Icut", "-Imain", "-Icomponents/platform/include", "-Icomponents/sensors/include",
                                                        "-Icomponents/control"]),
}
FIRE = "edge_result_t n21_edge_fire("
MUTANTS = [
    # the pulses
    ("partner_stays_on", SHOT, "[EDGE_HA] = EDGE_LB", "[EDGE_HA] = EDGE_LA"),
    ("across_wrong_leg", SHOT, "[EDGE_LA] = EDGE_HB", "[EDGE_LA] = EDGE_HA"),
    ("both_low_ones", SHOT, "[EDGE_HB] = EDGE_LA", "[EDGE_HB] = EDGE_HA"),
    ("ok_ignores_partner", SHOT, " && p->on == ACROSS[p->pad]", ""),
    ("first_ten_times", SHOT, "{0, 4500, 8500}", "{0, 45000, 8500}"),
    ("first_swapped_amps", SHOT, "{{0, 4500, 8500}", "{{0, 8500, 4500}"),
    ("first_max_gone", SHOT, " && p->first_ns <= EDGE_FIRST_MAX_NS", ""),
    ("first_min_gone", SHOT, "(p->first_ns >= EDGE_FIRST_MIN_NS && ", "("),
    ("second_max_gone", SHOT, " && p->second_ns <= EDGE_SECOND_MAX_NS", ""),
    ("second_max_doubled", HEAD, "EDGE_SECOND_MAX_NS  1500u", "EDGE_SECOND_MAX_NS  3000u"),
    ("total_gone", SHOT, " && edge_on_ns(p) <= EDGE_ON_MAX_NS", ""),
    ("pause_min_gone", SHOT, "p->pause_ns >= EDGE_PAUSE_MIN_NS && ", ""),
    ("lead_min_gone", SHOT, "p->lead_ns >= EDGE_LEAD_MIN_NS && ", ""),
    ("no_pause", SHOT, "            put(&w, false, p->pause_ns);\n", ""),
    ("two_not_together_at_end", SHOT, "put(&w, true, edge_on_ns(p));", "put(&w, true, edge_on_ns(p) - 1000u);"),
    ("ends_high", SHOT, "    put(&w, false, 1000u);\n    if", "    put(&w, true, 1000u);\n    if"),
    ("words_unchecked", SHOT, "if (!edge_plan_ok(p) || (pad", "if ((pad"),
    ("ticks_wrong", HEAD, "EDGE_TICKS_PER_US 80u", "EDGE_TICKS_PER_US 40u"),
    ("parse_no_confirm", SHOT, '" CONFIRM"}', '""}'),
    ("parse_prefix_enough", SHOT, " && *at == '\\0'", ""),
    ("parse_overflow_ok", SHOT, "if (!line || overflow)", "if (!line)"),
    ("parse_volt_amp_swapped", SHOT, "is = {q, v, a}", "is = {q, a, v}"),
    ("ladder_no_amps", SHOT, "(o->amp == 0u || (l->done & rung(o->volt, o->amp - 1u)))", "true"),
    ("ladder_no_volts", SHOT, " && (o->volt == 0u || (l->done & rung(o->volt - 1u, EDGE_AMPS - 1u)))", ""),
    ("ladder_volts_after_same_amps", SHOT, "rung(o->volt - 1u, EDGE_AMPS - 1u)", "rung(o->volt - 1u, o->amp)"),
    ("ladder_done_always", SHOT, "if (edge_ladder_allows(l, o)) l->done", "l->done"),
    # the read-back
    ("judge_others_ignored", SHOT, "(s->lines[k] & pads & ~(dut | on)) || ", ""),
    ("judge_permit_ignored", SHOT, " || (!live && (s->lines[k] & permit))", ""),
    ("judge_times_ignored", SHOT, "return (a > b ? a - b : b - a) <= EDGE_SEEN_TOL_NS;", "return a + b + 1u != 0u;"),
    ("judge_cut_ignored", SHOT, "return cut ? EDGE_CUT : EDGE_AS_ORDERED;", "(void)cut; return EDGE_AS_ORDERED;"),
    ("judge_short_ok", SHOT, "if (at != n) return EDGE_WRONG;", ""),
    ("judge_late_ok", SHOT, "if (s->full || s->slowest_ns > EDGE_LOOK_MAX_NS || (s->lines[0] & pads)) return EDGE_NOT_SEEN;", ""),
    ("judge_slow_look_ok", SHOT, "s->slowest_ns > EDGE_LOOK_MAX_NS || ", ""),
    ("look_limit_wide", HEAD, "EDGE_LOOK_MAX_NS 200u", "EDGE_LOOK_MAX_NS 450u"),
    ("tolerance_a_little_wider", HEAD, "EDGE_SEEN_TOL_NS 300u", "EDGE_SEEN_TOL_NS 400u"),
    # before a shot
    ("wait_gone", BIND, "return EDGE_NO_WAIT;", "(void)0;", FIRE),
    ("wait_not_after_start", BIND, "(b->edge_last_us ? b->edge_last_us : b->init_us) < EDGE_WAIT_US", "b->edge_last_us < EDGE_WAIT_US && b->edge_last_us", FIRE),
    ("ladder_unasked", BIND, "return EDGE_NO_LADDER;", "(void)0;", FIRE),
    ("ladder_never_climbed", BIND, "    edge_ladder_done(&b->edge_ladder, o);\n", "", FIRE),
    ("mains_unasked", BIND, "    if (r != EDGE_FIRED) return r;\n", "", FIRE),
    ("mains_only_when_locked", BIND, "b->zc.locked || (last && now - last < EDGE_LINE_QUIET_US)", "b->zc.locked"),
    ("mains_edges_not_kept", BIND, "    if (edges) b->line_edge_us = now ? now : 1u;\n", ""),
    ("mains_not_again", BIND, " && edge_no_mains(b) == EDGE_FIRED", "", FIRE),
    ("line_sense_unasked", BIND, "return b->ops.line_dark(b->ops.ctx) ? EDGE_FIRED : EDGE_NO_LINE_SENSE;", "return EDGE_FIRED;"),
    ("bus_unasked", BIND, "    if (!edge_bus_ok(b, o)) return EDGE_NO_BUS;\n", "", FIRE),
    ("bus_wide", HEAD, "EDGE_BUS_TOL        0.10f", "EDGE_BUS_TOL        0.25f"),
    ("bus_old_reading", BIND, "adc_ready(b, now_us(b)) && isfinite(bus) && bus <=", "isfinite(bus) && bus <="),
    ("bus_not_again", BIND, " && edge_bus_ok(b, o) && now_us(b)", " && now_us(b)", FIRE),
    ("ready_unasked", BIND, "    if (!bench_ready(b)) return EDGE_NO_INTERLOCK;\n", "", FIRE),
    ("ready_not_again", BIND, "              bench_ready(b) && edge_no", "              edge_no", FIRE),
    ("permit_stuck_ignored", BIND, "    if (s.permit_rb) { latch(b, N21_FAULT_HW); return EDGE_NO_INTERLOCK; }\n", "", FIRE),
    ("fault_ignored", BIND, "return EDGE_NO_FAULT;", "(void)0;", FIRE),
    ("trial_skipped", BIND, "    if (!edge_trial(b, &p)) return EDGE_NO_TRIAL;\n", "", FIRE),
    ("trial_wrong_no_latch", BIND, "{ pads_off(b); latch(b, N21_FAULT_PWM); return false; }", "return false;"),
    ("guard_unarmed", BIND, "b->ops.bench_guard(b->ops.ctx, EDGE_GUARD_MS) && gate_set", "gate_set", FIRE),
    ("no_settling", BIND, " && wait_since(b, b->gate_edge_us, b->cfg.start_check_us) &&\n              bench_ready", " &&\n              bench_ready", FIRE),
    ("left_enabled", BIND, "    n21_bench_stop(b); /* RUN_EN, then the pads, then the timer */\n", "", FIRE),
    ("cut_not_latched", BIND, "case EDGE_CUT: latch(b, N21_FAULT_HW);", "case EDGE_CUT:", FIRE),
    ("wrong_not_latched", BIND, "    default: latch(b, N21_FAULT_PWM); return EDGE_FIRED_WRONG;", "    default: return EDGE_FIRED_WRONG;", FIRE),
    ("unconfirmed", BIND, "return b && confirmed && b->initialized && b->mode == N21_MODE_BENCH && !b->bench_active", "return b && b->initialized && b->mode == N21_MODE_BENCH && !b->bench_active"),
    ("other_modes", BIND, "return b && confirmed && b->initialized && b->mode == N21_MODE_BENCH && !b->bench_active", "return b && confirmed && b->initialized && !b->bench_active"),
    ("trips_unverified", BIND, " || !n21_vbus_qualified(&b->cfg) || !edge_plan(o, &p)) return EDGE_NO_IMAGE_STATE;", " || !edge_plan(o, &p)) return EDGE_NO_IMAGE_STATE;", FIRE),
    ("bridge_runs_again", BIND, "    (void)b; (void)ms; (void)confirmed;\n    return false; /* this image has no running bridge */\n", "", None),
    ("bus_down_not_noted", BIND, "b->edge_bus_was_dead = true;", ";"),
    ("bus_down_ladder_kept", BIND, "    if (was_dead) b->edge_ladder = (edge_ladder_t){0};\n", "    (void)was_dead;\n"),
    ("bus_unread_not_noted", BIND, "if (!isfinite(bus) || bus < EDGE_BUS_DEAD_V", "if (bus < EDGE_BUS_DEAD_V"),
    ("bus_gap_not_noted", BIND, " || (b->have_sample && now - b->last_sample_us > EDGE_BUS_GAP_US)", ""),
    ("bus_down_noted_for_ever", BIND, "    b->edge_bus_was_dead = false;\n", ""),
    ("dead_at_60_v", HEAD, "EDGE_BUS_DEAD_V     25.0f", "EDGE_BUS_DEAD_V     60.0f"),
    ("dead_at_10_v", HEAD, "EDGE_BUS_DEAD_V     25.0f", "EDGE_BUS_DEAD_V     10.0f"),
    ("qualify_live_bus", BIND, "if (!dead || !k1_shut(b, now_us(b))) return false;", "(void)dead; if (!k1_shut(b, now_us(b))) return false;"),
    ("qualify_k1_unasked", BIND, "!dead || !k1_shut(b, now_us(b))", "!dead"),
    ("qualify_unproven_reading", BIND, "n21_vbus_qualified(&b->cfg) && adc_ready", "adc_ready"),
    ("qualify_old_reading", BIND, "adc_ready(b, now_us(b)) && isfinite(b->tm.bus_v) && fabsf", "isfinite(b->tm.bus_v) && fabsf"),
    # the pads
    ("port_of_the_wrong_processor", PADS, "    return edge_hw.core == (int)esp_cpu_get_core_id();", "    return true;"),
    ("port_made_in_a_shot", PADS, "(live && !edge_hw.in) || ", ""),
    ("port_not_masked", PADS, "dedic_gpio_cpu_ll_read_in() & mask", "dedic_gpio_cpu_ll_read_in() | (mask & 0u)"),
    ("port_shift_forgotten", PADS, "(r->in[k] >> edge_hw.in_shift)", "(r->in[k])"),
    ("slowest_not_kept", PADS, "if (t - before > slowest) slowest = t - before;", ""),
    ("lines_on_the_console", PADS, '    esp_log_level_set("gpio", ESP_LOG_WARN);\n', ""),
    ("route_without_guard", PADS, "if (live) ok = ok && bench_armed && esp_timer_is_active(hw.bench_timer);", ""),
    ("route_all_four", PADS, "for (unsigned k = 0; k < 2; k++) esp_rom_gpio_connect_out_signal(PWM_PIN[pad[k]], edge_hw.signal[pad[k]], false, false);",
     "for (unsigned k = 0; k < 4; k++) esp_rom_gpio_connect_out_signal(PWM_PIN[k], edge_hw.signal[k], false, false);"),
    ("route_crossed", PADS, "PWM_PIN[pad[k]], edge_hw.signal[pad[k]]", "PWM_PIN[pad[k]], edge_hw.signal[pad[1 - k]]"),
    ("trial_with_drivers_on", PADS, "    if (!live && (!ctrl_board_run_en_low() || gpio_get_level(N21_GPIO_PERMIT_RB))) return false;\n", ""),
    ("repeats", PADS, ".loop_count = 0", ".loop_count = 1"),
    ("rests_high", PADS, ".eot_level = 0", ".eot_level = 1"),
    ("pads_left_routed", PADS, "    const bool low = pads_gpio_low();\n", "    const bool low = true;\n"),
    ("channels_left_on", PADS, "    if (on0) (void)rmt_disable(pair[0]);\n", ""),
    ("not_together", PADS, "    if (sync) (void)rmt_del_sync_manager(sync);\n", ""),
    ("setup_left_routed", PADS, "return gpio_pulldown_en(N21_GPIO_LINE_ZC) == ESP_OK && pads_gpio_low();", "return gpio_pulldown_en(N21_GPIO_LINE_ZC) == ESP_OK;"),
    ("no_pulldown_at_line_sense", PADS, "return gpio_pulldown_en(N21_GPIO_LINE_ZC) == ESP_OK && pads_gpio_low();", "return pads_gpio_low();"),
    ("line_sense_inverted", PADS, "gpio_get_level(N21_GPIO_LINE_ZC) == 1", "gpio_get_level(N21_GPIO_LINE_ZC) == 0"),
    ("no_kill_if_stuck", PADS, "    if (!low) (void)ctrl_board_run_en_kill();\n", "    (void)low;\n"),
    ("outputs_say_live", PADS, "return pads_gpio_low() && !live;", "(void)live; return pads_gpio_low();"),
    ("look_too_short", PADS, "(p->idle_ns + edge_on_ns(p) + 5000u) / 1000u * mhz", "(p->idle_ns + edge_on_ns(p) - 2000u) / 1000u * mhz"),
    # the smaller set after gate check 3
    ("offers_100_v_10_a", SHOT, "AMPS_AT[EDGE_VOLTS] = {3, 1}", "AMPS_AT[EDGE_VOLTS] = {3, 2}"),
    ("offers_100_v_all", SHOT, "{0, 4500, 8500}, {0}};\nstatic const uint8_t AMPS_AT[EDGE_VOLTS] = {3, 1}", "{0, 4500, 8500}, {0, 2500, 4500}};\nstatic const uint8_t AMPS_AT[EDGE_VOLTS] = {3, 3}"),
    ("offers_170_v", SHOT, "{50, 100};", "{50, 170};"),
    ("plan_not_offered", SHOT, "    if (!edge_offered(o)) return false;\n    *p", "    if (o->pad > 3 || o->volt > 1 || o->amp > 2) return false;\n    *p"),
    ("parse_not_offered", SHOT, "if (!edge_offered(&is)) return false;", ""),
    ("ladder_not_offered", SHOT, "    if (!edge_offered(o)) return false;\n    return (o->amp", "    if (o->volt > 2 || o->amp > 2) return false;\n    return (o->amp"),
    ("high_bus_not_asked", BIND, "    if (high) return EDGE_NO_HIGH_BUS;\n", "    (void)high;\n"),
    ("high_bus_at_187", HEAD, "EDGE_BUS_MAX_V      110.0f", "EDGE_BUS_MAX_V      187.0f"),
    ("bus_at_the_shot_not_asked", BIND, " && edge_no_mains(b) == EDGE_FIRED && edge_bus_ok(b, o)", " && edge_no_mains(b) == EDGE_FIRED"),
    # the reviewer's 28
    ("r01_guard_5_s", HEAD, "EDGE_GUARD_MS       50u", "EDGE_GUARD_MS       5000u"),
    ("r02_mains_quiet_20_ms", HEAD, "EDGE_LINE_QUIET_US  2000000u", "EDGE_LINE_QUIET_US  20000u"),
    ("r03_tolerance_3_us", HEAD, "EDGE_SEEN_TOL_NS 300u", "EDGE_SEEN_TOL_NS 3000u"),
    ("r04_wait_after_good_shot_only", BIND, "    b->edge_last_us = now_us(b);\n    const uint64_t until = b->edge_last_us", "    const uint64_t until = now_us(b)"),
    ("r05_trial_ignores_permit", BIND, "!status(b, &s) || s.permit_rb) return false;\n    for (unsigned k = 0; k < 3u", "!status(b, &s)) return false;\n    for (unsigned k = 0; k < 3u"),
    ("r06_qualify_two_of_four", BIND, "for (uint8_t q = 0; q < EDGE_PADS; q++) {\n        edge_plan_t p;", "for (uint8_t q = 0; q < 2; q++) {\n        edge_plan_t p;"),
    ("r07_fault_in_shot_ignored", BIND, "    if (b->fault != N21_FAULT_NONE) return EDGE_FIRED_CUT; /*", "    /*"),
    ("r08_fault_and_unseen", BIND, "return b->fault == N21_FAULT_NONE ? EDGE_FIRED_UNSEEN : EDGE_FIRED_CUT;", "return EDGE_FIRED_UNSEEN;"),
    ("r09_shot_at_the_guards_end", BIND, " && now_us(b) + 1000u < until", ""),
    ("r10_no_start_no_latch", BIND, "if (!fired) { latch(b, N21_FAULT_HW); return EDGE_NO_START; }", "if (!fired) return EDGE_NO_START;"),
    ("r11_cut_time_from_the_look", SHOT, "*cut_ns = at ? s->ns[k] - t0 : 0;", "*cut_ns = s->ns[k];"),
    ("r12_pads_crossed", SHOT, "[EDGE_LB] = EDGE_HA", "[EDGE_LB] = EDGE_LA"),
    ("r13_top_volts_as_long_as_50", SHOT, "{0, 4500, 8500}, {0}}", "{0, 4500, 8500}, {8500}}"), # was 170 V, no longer offered
    ("r14_pause_2_us", SHOT, "#define PAUSE_NS  3000u", "#define PAUSE_NS  2000u"),
    ("r15_no_sync_group", PADS, "bool ok = on0 && on1 && rmt_new_sync_manager(&sc, &sync) == ESP_OK;", "bool ok = on0 && on1;"),
    ("r16_clock_xtal", PADS, "RMT_CLK_SRC_APB", "RMT_CLK_SRC_XTAL"),
    ("r17_connect_outside_the_mux", PADS, "    portENTER_CRITICAL(&bench_mux);\n    if (live)", "    if (live)"),
    ("r18_full_not_marked", PADS, " else full = 1;", ""),
    ("r19_permit_from_the_wrong_pin", PADS, "[EDGE_PERMIT] = N21_GPIO_PERMIT_RB", "[EDGE_PERMIT] = N21_GPIO_LINE_ZC"),
    ("r20_ha_la_swapped", PADS, "[EDGE_HA] = N21_GPIO_PWM_HA, [EDGE_LA] = N21_GPIO_PWM_LA", "[EDGE_HA] = N21_GPIO_PWM_LA, [EDGE_LA] = N21_GPIO_PWM_HA"),
    ("r21_unqualified_shot", CON, "ok = ok && s_qualified && st == STATE_IDLE", "ok = ok && st == STATE_IDLE"),
    ("r22_old_line_fires", CON, "now_ms() - issued <= 100u && ", ""),
    ("r23_second_line_overwrites", CON, "if (free_now) s_edge = o;", "s_edge = o;"),
    ("r24_overflow_ignored", CON, "edge_parse(line, overflow, &o)", "edge_parse(line, false, &o)"),
    ("r25_fault_keeps_readiness", CON, "if (b->fault) { s_qualified = false; ESP_LOGE", "if (b->fault) { ESP_LOGE"),
    ("r26_bench_start_not_refused", CON, 'if (strncmp(line, "bench start", 11) == 0)', 'if (strncmp(line, "bench sTart", 11) == 0)'),
    ("r27_fires_when_not_ok", CON, "if (ok) { edge_process(b, &o); return; }", "{ edge_process(b, &o); return; }"),
    ("r28_panel_words_gone", CON, "if (st == STATE_INIT || st == STATE_IDLE) display_show_message(why ? why : EDGE_WORDS_SCREEN);", "(void)why;"),
    ("why_not_said", CON, 'if (!ok) ESP_LOGW(TAG, "EDGE %s", edge_result_name(why));', ""),
    ("why_hidden_on_the_panel", CON, "display_show_message(why ? why : EDGE_WORDS_SCREEN)", "display_show_message(EDGE_WORDS_SCREEN)"),
]


def suite(name, root):
    src, flags = SUITES[name]
    if name == "console":
        r = subprocess.run([sys.executable, "test/cut_edge_console.py", CON, "cut"], cwd=root, capture_output=True, text=True)
        if r.returncode:
            return "COMPILE", r.stderr
    exe = root / ("t_" + name)
    c = subprocess.run(["cc", "-std=c11", "-O1", "-UNDEBUG", "-Wall", "-Wextra", *flags, f"-I{P}include", "-Icomponents/hal/include", *src, "-lm", "-o", str(exe)],
                       cwd=root, capture_output=True, text=True)
    if c.returncode:
        return "COMPILE", c.stderr.strip().splitlines()[0]
    r = subprocess.run([str(exe)], capture_output=True, text=True, timeout=300)
    return ("KILLED", (r.stderr.strip().splitlines() or ["?"])[-1]) if r.returncode else ("SURVIVED", "")


def copy(root):
    shutil.copytree(FW / P, root / P)
    for d in ("components/hal/include", "components/platform", "components/sensors", "components/control", "main"):
        shutil.copytree(FW / d, root / d)
    shutil.copy(FW / "config.h", root)
    (root / "test").mkdir()
    for f in ("test_edge_shot.c", "test_edge_fire.c", "test_edge_hw.c", "edge_play.h", "test_n21_binding.c", "test_edge_console.c", "cut_edge_console.py"):
        shutil.copy(FW / "test" / f, root / "test")
    shutil.copytree(FW / "test/edge_stub", root / "test/edge_stub")


def one(m):
    name, path, old, new, *within = m
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        copy(root)
        text = (root / path).read_text()
        start = text.index(within[0]) if within and within[0] else 0
        if text.count(old, start) != 1:
            return name, "NOT-APPLIED", f"{text.count(old, start)} times"
        (root / path).write_text(text[:start] + text[start:].replace(old, new))
        for s in {SHOT: ("shot", "fire", "pads"), HEAD: ("shot", "fire", "pads"), BIND: ("fire",), PADS: ("pads",), CON: ("console",)}[path]:
            status, why = suite(s, root)
            if status != "SURVIVED":
                return name, status, f"{s}: {why}"
        return name, "SURVIVED", ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("-k", default="")
    ap.add_argument("-j", type=int, default=1)
    a = ap.parse_args()
    with tempfile.TemporaryDirectory() as td:
        copy(Path(td))
        for s in SUITES:
            status, why = suite(s, Path(td))
            if status != "SURVIVED":
                sys.exit(f"without a fault, {s}: {status} {why}")
    todo = [m for m in MUTANTS if a.k in m[0]]
    with ThreadPoolExecutor(a.j) as pool:
        got = list(pool.map(one, todo))
    for name, status, why in got:
        print(f"{status:11s} {name:26s} {why[:150]}")
    bad = sum(s != "KILLED" for _, s, _ in got)
    print(f"{len(got) - bad}/{len(got)} planted faults caught")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
