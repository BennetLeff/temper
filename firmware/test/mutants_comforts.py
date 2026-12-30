#!/usr/bin/env python3
"""Fault injection in what the cooker tells the person (cook_notes.c, cook_menu.c and their places in state_handlers.c, the silent bench image).
(and in what surrounds it: a START that did nothing, writes to flash, the slow burst.) KILLED = one of TESTS failed. Each mutant gets its own copy of firmware/ and its own
CMake build of those tests, three at a time; about 8 min.

    python3 firmware/test/mutants_comforts.py [-k part of a name]
"""
import argparse, os, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

FW = Path(__file__).resolve().parent.parent
KN, PS, SB, PC = "components/sensors/knob.c", "components/control/pan_soak_store.c", "components/control/slow_burst.c", "main/pan_control.c"
SH, CN, CM, SM, UP = "main/state_handlers.c", "components/control/cook_notes.c", "components/control/cook_menu.c", "main/state_machine.c", "main/platform/ui_panel.c"
NV = "main/cook_memory_nvs.c"
TESTS = ["test_comforts", "test_cook_notes", "test_sounder_setup", "test_sounder_cook", "test_start_gate_only", "test_ui_panel", "test_c1_units_only", "test_slow_burst",
         "test_low_heat_sprung_cooker", "test_knob", "test_cook_live"]
MUTANTS = [
    ("chime_never", SH, "    if (chime_step(&s_chime, get_time_ms(), panel_touches())) buzzer_beep(BEEP_PAN_REMOVED_MS);", ""),
    ("chime_for_ever", CN, "|| (uint32_t)(now_ms - c->since_ms) >= CHIME_FOR_MS", ""),
    ("chime_ignores_a_touch", CN, "touches != c->touches || (uint32_t)(now_ms - c->since_ms) >= CHIME", "(uint32_t)(now_ms - c->since_ms) >= CHIME"),
    ("arrival_each_time", CN, "    a->said = true;\n", ""),
    ("arrival_when_turned_up", CN, "a->said = reading_c >= target_c - near_c;", "a->said = false;"),
    ("probe_cook_shows_the_pan", SH, "if (c->use_probe) (void)read_food_probe(&at);", ""),
    ("cut_not_kept", SH, "    cut_keep();\n", ""),
    ("cut_kept_from_ready", SH, "was != STATE_PREHEAT && was != STATE_HEATING && was != STATE_NO_PAN", "false"),
    ("cut_used_twice", SH, "    if (kept) m->cut_save(0u);\n", ""),
    ("cut_time_forgotten", SH, "c->cooking_timer_enabled ? c->cooking_time_ms : 0u", "0u"),
    ("cut_starts_by_itself", SH, "s_start_asked = start && !stop && s_cut[0] == '\\0';", "s_start_asked = start && !stop;"),
    ("cut_target_comes_back", SH, "    cook_cut_left_text(left, s_cut_left", "    c->target_temperature = s.target_c;\n    cook_cut_left_text(left, s_cut_left"),
    ("cleared_fault_keeps_the_target", SH, "    c->target_temperature = COOK_FIRST_TARGET_C;\n", ""),
    ("cleared_fault_keeps_the_timer", SH, "    state_machine_set_timer(false, 0u);\n    c->timer_end = COOK_END_STOP;\n", ""),
    ("cut_not_heating_unsaid", SH, "s_cut, \"NOT HEATING\"}", "s_cut, s_cut}"),
    ("cut_timer_unsaid", SH, "    if (s_cut_left[0] != '\\0') say[n++] = s_cut_left;\n", ""),
    ("cut_hides_hot_glass", SH, "    if (s_glass.hot) say[n++] = \"HOT GLASS\";\n", ""),
    ("cooling_shows_the_heatsink", SH, "    display_update_temperature(read_pan_temperature());\n", "    display_update_temperature(current_temp);\n"),
    ("glass_cold_at_a_start", CN, "        g->hot = true;\n    }\n    if (warm)", "    }\n    if (warm)"),
    ("glass_start_is_long_ago", CN, "        g->heat_ms = g->warm_ms = now_ms;\n        g->hot = true;\n    }", "        g->heat_ms = g->warm_ms = now_ms - GLASS_HOLD_MS;\n        g->hot = true;\n    }"),
    ("max_in_the_wrong_unit", CN, "\"SLOW SENSOR: MAX %d%c\", cook_shown(max_c, f)", "\"SLOW SENSOR: MAX %d%c\", (int)max_c"),
    ("max_in_c_all_the_same", SH, "cook_max_text(COOK_FLAT_TARGET_C, (c->menu.prefs & COOK_PREF_F) != 0u,", "cook_max_text(COOK_FLAT_TARGET_C, false,"),
    ("max_covered_by_heating", SH, "if (!s_notice || (uint32_t)(get_time_ms() - s_notice_ms) >= NOTICE_MS) display_show_message(\"HEATING\");", "display_show_message(\"HEATING\");"),
    ("cleared_fault_keeps_the_probe", SH, "    cook_use_probe(false);\n    display_update", "    display_update"),
    ("cleared_fault_keeps_the_speed", SH, "    c->intensity_level = 10;\n    cook_use_probe(false);", "    cook_use_probe(false);"),
    # a processor reset in a cook
    ("live_not_kept", SH, "    cook_live_set(cut_word(st));\n", ""),
    ("live_not_told", SH, "    if (!kept) w = cook_live();", "    if (false) w = cook_live();"),
    ("live_after_stop", SH, "    cook_live_set(cut_word(st));\n", "    if (cut_word(st) != 0u) cook_live_set(cut_word(st));\n"),
    ("live_writes_flash", SH, "    if (kept) m->cut_save(0u);", "    m->cut_save(0u);"),
    # a START that did nothing blocks the next
    ("unused_never", KN, "        g->unused = true; /* until", "        g->unused = false; /* until"),
    ("unused_heats_all_the_same", KN, "g->armed && g->first && !g->unused", "g->armed && g->first"),
    ("unused_only_with_the_knob", KN, "if (went_down && g->begun)", "if (went_down && g->begun && seated)"),
    ("unused_when_held_at_power_up", KN, "if (went_down && g->begun)", "if (went_down)"),
    ("unused_though_it_started", KN, "    g->press = false;\n    g->unused = false;\n", "    g->press = false;\n"),
    ("first_at_once", KN, "g->armed && g->first && !g->unused", "g->armed && !g->unused"),
    ("first_counts_from_the_switch_on", KN, "(uint32_t)(now_ms - g->down_ms) >= KNOB_FIRST_MS", "(uint32_t)(now_ms - g->begin_ms) >= KNOB_FIRST_MS"),
    ("first_not_after_a_click", KN, "    g->shut = 0u;\n    g->first = true;\n", "    g->shut = 0u;\n"),
    ("first_unsaid", UP, 'return "WAIT, THEN START";', "return NULL;"),
    ("first_hides_what_is_missing", SH, "        if (words == NULL) s_arm_why = NULL; /*", "        ; /*"),
    ("what_is_missing_covers_the_words", SH, "        if (words == NULL) s_arm_why = NULL; /*", "        s_arm_why = NULL; /*"),
    ("wet_click_counts_at_once", KN, "if (g->start_down || knob_gate_wet(g)) return;", "if (g->start_down) return;"),
    ("wet_after_two", KN, "g->shut >= KNOB_WET_SHUT &&", "g->shut >= 2u &&"),
    ("wet_for_10_s_only", KN, "< KNOB_WET_QUIET_MS;", "< 10000u;"),
    ("wet_for_ever", KN, "g->shut >= KNOB_WET_SHUT && (uint32_t)(g->last_sample_ms - g->down_ms) < KNOB_WET_QUIET_MS", "g->shut >= KNOB_WET_SHUT"),
    ("wet_count_never_ends", KN, "    g->unused = false;\n    g->shut = 0u;\n    return true;", "    g->unused = false;\n    return true;"),
    ("wet_unsaid", UP, 'return "START IS WET: WIPE IT"; /* no', "(void)0; /* no"),
    ("silent_sensor_unsaid", UP, "if (p->sensor_silent && p->present)", "if (false)"),
    ("reuse_never", KN, "    if (g->start_down || knob_gate_wet(g)) return;", "    return;"),
    ("reuse_while_start_is_down", KN, "if (g->start_down || knob_gate_wet(g)) return;", "if (knob_gate_wet(g)) return;"),
    ("reuse_by_a_click_in_the_cook", UP, "if (p->told && (uint32_t)(now_ms - p->told_ms) <= UI_TOLD_MS) {", "if (true) {"),
    ("reuse_asked_once_for_all", UP, "            p->told = false;\n", ""),
    ("reuse_by_back", UP, "    if (now_down[HELD_START] && p->knob", "    if (now_down[HELD_BACK]) knob_gate_reuse(&p->gate);\n    if (now_down[HELD_START] && p->knob"),
    ("unused_unsaid", UP, 'return "TURN KNOB, THEN START";', "return NULL;"),
    ("unused_says_turn_without_a_knob", UP, "p->no_knob || (unused && p->knob != KNOB_PRESENT)", "p->no_knob"),
    ("unused_hides_the_cut_off_cook", SH, "(words == NULL || s_cut[0] != '\\0')", "words == NULL"),
    ("cut_off_cook_hides_the_words_in_ready", SH, "cook_screen(s_cut[0] != '\\0' ? cut_words(words)", "cook_screen(s_cut[0] != '\\0' ? cut_words(NULL)"),
    ("live_pair_not_checked", NV, "return s_live == ~s_live_not ? s_live : 0u;", "return s_live;"),
    ("live_not_in_rtc_memory", NV, "static RTC_NOINIT_ATTR uint64_t", "static uint64_t"),
    ("cut_leaves_start_free", SH, "    panel_hold_start();", "    ;"),
    # flash: only with the stage at rest
    ("flash_prefs_while_armed", SH, "    if (power_stage_rest(true)) cook_memory_store()->prefs_save(w);", "    cook_memory_store()->prefs_save(w);"),
    ("flash_memory_while_armed", SH, "power_stage_rest(true) && cook_memory_store()->save(slot, w);", "cook_memory_store()->save(slot, w);"),
    ("flash_fault_log_while_armed", SH, "static void fault_keep(void) {\n    (void)power_stage_rest(true);", "static void fault_keep(void) {"),
    ("flash_runaway_log_while_armed", SH, "    /* Log to EEPROM */\n    (void)power_stage_rest(true);", "    /* Log to EEPROM */"),
    ("flash_token_while_armed", PS, "    if (armed || s->disabled", "    if (s->disabled"),
    ("flash_revoke_while_armed", PS, "        if (armed) {", "        if (false) {"),
    ("flash_failed_erase_again", PS, "    if (s->disabled) {\n        return false; /*", "    if (false) {\n        return false; /*"),
    # less heat than the stage can give steadily
    ("burst_not_used", PC, "    if (check) slow_burst_follow", "    if (true) slow_burst_follow"),
    ("burst_no_off_time", SB, "b->off_s >= SLOW_BURST_OFF_S - 1e-3f && ", ""),
    ("burst_over_the_limit", SB, "fmaxf(ask_w, fminf(SLOW_BURST_LEAST_W, most_w))", "fmaxf(ask_w, SLOW_BURST_LEAST_W)"),
    ("burst_waits_at_a_limit", SB, "    if (!(most_w > 0.0f)) { /* a NAN too */", "    if (most_w < 0.0f) {"),
    ("burst_dead_reading_heats", SB, "fmaxf(drew_w, SLOW_BURST_READ_W)", "drew_w"),
    ("burst_debt_without_end", SB, "    b->owed_j = fminf(b->owed_j + dt_s * ask_w, SLOW_BURST_J);", "    b->owed_j = b->owed_j + dt_s * ask_w;"),
    ("burst_follow_waits", SB, "    if (ask_w > 0.0f) *b = (slow_burst_t){.on = true};\n    else slow_burst_cut(b);", "    (void)ask_w;\n    slow_burst_cut(b);"),
    ("cooling_blind_silent", SH, "const bool blind = (uint32_t)(get_time_ms() - s_cool_read_ms) >= COOL_BLIND_MS;", "const bool blind = false;"),
    ("glass_not_in_ready", SH, 's_glass.hot ? "READY - HOT GLASS" : "READY"', '"READY"'),
    ("glass_not_at_the_prompt", SH, ": with_hot_glass(ARM_PROMPT);", ": ARM_PROMPT;"),
    ("glass_not_in_a_fault", SH, "with_hot_glass(why ? why : fault_name())", "why ? why : fault_name()"),
    ("glass_not_while_cooling", SH, 's_glass.hot ? "COOLING - HOT GLASS" : "COOLING"', '"COOLING"'),
    ("glass_pan_ignored", CN, "heating || pan_c >= GLASS_COOL_C || rim_c", "heating || rim_c"),
    ("glass_rim_ignored", CN, "|| rim_c >= GLASS_COOL_C;", ";"),
    ("glass_heat_ignored", CN, "const bool warm = heating || ", "const bool warm = "),
    ("glass_no_hold", CN, "(uint32_t)(now_ms - g->warm_ms) >= GLASS_HOLD_MS) g->hot", "true) g->hot"),
    ("glass_blind_is_cool", CN, "isfinite(pan_c) && (isfinite(rim_c) || pan_c < GLASS_COLD_C)", "true"),
    ("glass_hot_for_ever", CN, "if (g->hot && (uint32_t)(now_ms - g->heat_ms) >= GLASS_BLIND_MS)", "if (false)"),
    ("alone_for_ever", SH, "cook_timer_ended() || cook_left_alone()", "cook_timer_ended()"),
    ("alone_ends_timed_cooks", SH, "(c->cooking_timer_enabled && c->timer_end != COOK_END_REPEAT) || c->profile.active", "false"),
    ("alone_repeat_is_endless", SH, "c->cooking_timer_enabled && c->timer_end != COOK_END_REPEAT", "c->cooking_timer_enabled"),
    ("alone_ignores_the_answer", CN, "if (person && (uint32_t)", "if (false && (uint32_t)"),
    ("alone_any_time_answers", CN, "if (person && (uint32_t)(now_ms - a->since_ms) >= asks_at)", "if (person)"),
    ("alone_a_touch_answers", SH, "alone_step(&s_alone, get_time_ms(), s_person, ends)", "alone_step(&s_alone, get_time_ms(), button_is_pressed(BUTTON_BACK), ends)"),
    ("alone_does_not_ask", SH, "    s_asking = nearly || e != ASK_NO;", "    s_asking = false;"),
    ("alone_silent_on_the_way_up", SH, "    (void)ask_before_the_end(); /* a pan", "    /* a pan"),
    ("alone_no_beep", SH, "if (e == ASK_BEEP || (e == ASK_NO && nearly", "if ((e == ASK_NO && nearly"),
    ("alone_the_answer_opens_the_menu", SH, "    if (wants_answer()) return false;", "    if (false) return false;"),
    ("probe_end_is_not_said", SH, ">= PROBE_COOK_MAX_MS - COOK_ALONE_ASK_MS", "> PROBE_COOK_MAX_MS"),
    ("probe_end_keeps_back", SH, "return s_asking && !s_set_timer && ", "return s_asking && "),
    ("alone_the_click_sets_too", SH, "    if (look_for_a_person(up || down)) up = down = false;", "    (void)look_for_a_person(up || down);"),
    ("alone_old_clicks_answer", SH, "turned, wants_answer());", "turned, true);"),
    ("alone_old_answer_kept", SH, "    s_person = e == CLICK_PERSON;", "    s_person = s_person || e == CLICK_PERSON;"),
    ("alone_asks_on_the_way_up_with_a_timer", SH, "ends && c->current_state == STATE_PREHEAT ? ASK_NO : ", ""),
    ("alone_beeps_once_a_minute_to_the_end", CN, "    if (ms < COOK_ALONE_ASK_MS - 120000u) return", "    if (true) return"),
    ("alone_one_beep_at_the_start", CN, "    if (ms < 3000u) return ms / 1000u + 1u;\n", ""),
    ("lock_does_not_lock", SH, "    if (cook_locked()) {", "    if (false) {"),
    ("lock_keeps_the_start", SH, "        s_start_asked = false;\n        cook_flush_knob();", "        cook_flush_knob();"),
    ("lock_keeps_the_knob", SH, "        cook_flush_knob();\n        const char *stuck", "        (void)cook_controls();\n        const char *stuck"),
    ("lock_not_kept", SH, "        prefs_save_resting(sm_get_context()->menu.prefs);\n", ""),
    ("lock_by_a_jammed_back", CN, "held >= LOCK_HOLD_MS && held < LOCK_JAM_MS", "held >= LOCK_HOLD_MS"),
    ("unit_not_kept", CM, "if (p != m->prefs) m->mem->prefs_save(p);", ""),
    ("unit_wrong_sum", CM, "c * 1.8f + 32.0f", "c * 1.8f"),
    ("setup_alarm", SM, "if (sm_ctx.fault_code == FAULT_SELF_TEST_FAILED && !power_stage_alarm()) return false;", ""),
    ("setup_hides_power", SM, "FAULT_SELF_TEST_FAILED && !power_stage_alarm()", "FAULT_SELF_TEST_FAILED"),
    ("touch_not_counted", UP, "            p->since_ms[k] = now_ms;\n            p->touches++;\n", "            p->since_ms[k] = now_ms;\n"),
    ("turn_not_counted", UP, "            p->touches++;\n            if (p->told &&", "            if (p->told &&"),
]


def tree(root: Path) -> Path:
    fw = root / "firmware"
    shutil.copytree(FW, fw, ignore=shutil.ignore_patterns("build*", "__pycache__", "managed_components"))
    for other in ("zapote", "hardware"):
        if (FW.parent / other).exists():
            os.symlink(FW.parent / other, root / other)
    return fw


def run(root: Path) -> tuple[str, str]:
    b = root / "b"
    c = subprocess.run(["cmake", "-S", str(root / "firmware/test"), "-B", str(b)], capture_output=True, text=True)
    m = subprocess.run(["make", "-C", str(b), *TESTS], capture_output=True, text=True) if c.returncode == 0 else c
    if m.returncode:
        return "COMPILE", next((x for x in m.stderr.splitlines() if "error" in x), "?")
    for t in TESTS:
        r = subprocess.run([str(b / t)], capture_output=True, text=True)
        if r.returncode:
            return "KILLED", next((x for x in (r.stdout + r.stderr).splitlines() if "FAIL" in x or "Assert" in x), t)
    return "SURVIVED", ""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("-k", default="")
    k = ap.parse_args().k
    with tempfile.TemporaryDirectory() as td:
        (Path(td) / "base").mkdir()
        tree(Path(td) / "base")
        status, why = run(Path(td) / "base")
        if status != "SURVIVED":
            print(f"BASELINE: {status} {why}")
            return 1

        def one(m: tuple[str, str, str, str]) -> bool:
            name, f, old, new = m
            root = Path(td) / name
            root.mkdir()
            p = tree(root) / f
            text = p.read_text()
            n = text.count(old)
            p.write_text(text.replace(old, new))
            status, why = run(root) if n == 1 else ("NOT-APPLIED", f"pattern found {n} times")
            shutil.rmtree(root)
            print(f"{status:9s} {name:28s} {why[-120:]}", flush=True)
            return status == "KILLED"

        with ThreadPoolExecutor(3) as pool:
            ok = list(pool.map(one, [m for m in MUTANTS if k in m[0]]))
    print(f"{sum(ok)}/{len(ok)} mutants killed")
    return 0 if all(ok) else 1


if __name__ == "__main__":
    sys.exit(main())
