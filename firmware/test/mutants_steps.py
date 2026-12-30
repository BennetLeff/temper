#!/usr/bin/env python3
"""Fault injection in the programs of steps (cook_menu.c and state_handlers.c). KILLED = one of TESTS failed; each mutant gets its own copy and
build, three at a time.

    python3 firmware/test/mutants_steps.py [-k part of a name]
"""
import argparse, shutil, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import mutants_comforts as mc

SH, CM, UP, PL = mc.SH, mc.CM, mc.UP, "components/control/probe_loop.c"
TESTS = ["test_steps", "test_steps_gate", "test_ui_panel", "test_cook_menu_only"]
MUTANTS = [
    # nothing gets hotter by itself
    ("up_by_itself", CM, "return !(next->target_c <= now->target_c) || next->by_probe != now->by_probe || next->speed > now->speed;", "(void)now;\n    return next->target_c != next->target_c;"),
    ("up_to_a_nan", CM, "!(next->target_c <= now->target_c)", "next->target_c > now->target_c"),
    ("probe_step_by_itself", CM, " || next->by_probe != now->by_probe ||", " ||"),
    ("faster_by_itself", CM, " || next->speed > now->speed;", ";"),
    ("slower_asks_too", CM, "next->speed > now->speed;", "next->speed != now->speed;"),
    ("speed_not_taken", SH, "    c->intensity_level = next->speed;\n", ""),
    ("speed_full", SH, "    c->intensity_level = next->speed;\n", "    c->intensity_level = 10;\n"),
    ("asks_only_when_much_hotter", CM, "!(next->target_c <= now->target_c)", "!(next->target_c <= now->target_c + 5.0f)"),
    ("over_the_builds_limit", CM, "    next->target_c = fminf(fmaxf(next->target_c, min_c), max_c);\n", "    (void)min_c;\n    (void)max_c;\n"),
    ("a_start_in_the_first_second", SH, "|| (uint32_t)(now - s_step_ask_ms) < STEP_ASK_MS ", ""),
    ("a_start_before_the_question", SH, "if (!s_step_ask || (uint32_t)(now", "if (!step_next(&next) || (uint32_t)(now"),
    ("a_start_over_a_menu", SH, " || cook_menu_showing(&c->menu) || !step_next", " || !step_next"),
    ("a_program_starts_without_start", SH, " || !button_is_pressed(BUTTON_START)) return false;\n    float probe_c;", ") return false;\n    float probe_c;"),
    ("no_step_by_hand", SH, "    if (step_update()) return;\n    if (cook_timer_ended()", "    if (cook_timer_ended()"),
    ("start_wins_over_stop", SH, "    if (!cook_pan_target(current_temp, &target)) return;\n\n#ifdef", "    if (!cook_pan_target(current_temp, &target)) return;\n    if (step_update()) return;\n\n#ifdef"),
    ("probe_step_without_a_probe", SH, "if (next.by_probe && !read_food_probe(&probe_c)) {", "if (false && !read_food_probe(&probe_c)) {"),
    # it ends by itself
    ("question_hides_the_program", SH, "    if (s_step_due && get_time_ms() / 6000u % 2u != 0u) return NULL;", "    if (s_step_due && !click_wet(&s_click) && get_time_ms() / 6000u % 2u != 0u) return NULL;"),
    ("waits_for_ever", SH, "|| c->profile.active) && step_ends();", "|| c->profile.active || !step_ends());"),
    ("round_and_round", SH, "return !s_step_wait && (s.end < COOK_END_M1 || cook_chain(s_slots, &s, &gap) != COOK_CHAIN_ROUND);", "(void)gap;\n    return !s_step_wait && s.target_c > 0.0f;"),
    ("a_loop_ends_they_say", CM, "    return COOK_CHAIN_ROUND; /*", "    return COOK_CHAIN_ENDS; /*"),
    ("repeat_at_the_end_ends", CM, "at.end == COOK_END_REPEAT ? COOK_CHAIN_ROUND : min", "min"),
    ("over_72_h", CM, "min > COOK_TIMER_MAX_MIN ? COOK_CHAIN_LONG : ", ""),
    ("starts_with_an_empty_step", SH, "chain == COOK_CHAIN_GAP || chain == COOK_CHAIN_LONG", "chain == COOK_CHAIN_LONG"),
    ("starts_with_too_long_a_program", SH, "if (chain == COOK_CHAIN_GAP || chain == COOK_CHAIN_LONG)", "if (chain == COOK_CHAIN_GAP)"),
    ("calls_nobody", SH, "        step_ask_due();\n        chime_start(&s_chime, get_time_ms(), panel_touches());", "        step_ask_due();"),
    # the times
    ("timer_runs_on_the_way", SH, "c->current_state == STATE_HEATING && !s_step_wait && ", "c->current_state == STATE_HEATING && "),
    ("waits_for_a_heat_that_never_comes", SH, "const bool late = (uint32_t)(now - s_step_ms) >= STEP_UP_MOST_MS;", "const bool late = false;"),
    ("not_reached_and_the_timer_runs", SH, "        if (late && !hot) {", "        if (false) {"),
    ("not_reached_and_not_said", SH, "            s_preheat_too_long = true;\n            watchdog_feed();", "            watchdog_feed();"),
    ("reached_from_30_k", SH, "#define STEP_UP_NEAR_K  10.0f", "#define STEP_UP_NEAR_K  30.0f"),
    ("not_reached_after_30_min", SH, "#define STEP_UP_MOST_MS COOK_MAX_PREHEAT_MS", "#define STEP_UP_MOST_MS 1800000u"),
    ("a_low_probe_ends_it", SH, "(late ? STEP_UP_NEAR_K : near_k)", "near_k"),
    ("probe_reached_from_10_k", SH, "c->use_probe ? PROBE_REACHED_C : STEP_UP_NEAR_K;", "STEP_UP_NEAR_K;"),
    ("cooled_down_unsaid", SH, "            if (!s_step_up) buzzer_beep(BEEP_ARRIVED_MS);", "            if (false) buzzer_beep(BEEP_ARRIVED_MS);"),
    ("cooled_down_too_soon", SH, "if (hot && at <= c->target_temperature + ARRIVAL_NEAR_C) {", "if (hot) {"),
    ("sunk_pan_waits", SH, "s_step_up = cook_step_asks(&was, next) && !(", "s_step_up = !("),
    ("probe_limit_of_one_step", SH, "c->probe.timer_ms = s_steps_timed_ms + c->timer_set_ms;", "c->probe.timer_ms = c->timer_set_ms;"),
    ("steps_time_from_the_last_cook", SH, "    s_step_wait = s_step_ask = s_step_due = false;\n    s_steps_timed_ms = 0u;", "    s_step_wait = s_step_ask = s_step_due = false;"),
    # not here: s_step_wait left from the last cook. It changes nothing that lasts: such a wait ends in the first tick of HEATING. And a step in a
    # stored profile: nothing calls the profiles
    # the probe's 4 h
    ("pan_steps_lend_the_probe_time", SH, "        c->probe.used_ms = used;\n        s_steps_timed_ms = 0u;", "        c->probe.used_ms = used;"),
    ("probe_steps_begin_anew", SH, "        c->probe.used_ms = used;\n", "        (void)used;\n"),
    ("used_time_not_counted", PL, "return p->used_ms + (ran", "return (ran"),
    ("timed_time_counted_as_used", PL, "(ran > p->timer_ms ? ran - p->timer_ms : 0u)", "ran"),
    ("used_kept_for_the_next_cook", PL, "void probe_loop_init(probe_loop_t *p) { memset(p, 0, sizeof *p); }", "void probe_loop_init(probe_loop_t *p) { const uint32_t u = p->used_ms; memset(p, 0, sizeof *p); p->used_ms = u; }"),
    # nobody answers
    ("never_falls", SH, "< STEP_DUE_MOST_MS) return;", "< 0xFFFFFFFFu) return;"),
    ("falls_after_an_hour", SH, "#define STEP_DUE_MOST_MS 600000u", "#define STEP_DUE_MOST_MS 3600000u"),
    ("falls_after_a_minute", SH, "#define STEP_DUE_MOST_MS 600000u", "#define STEP_DUE_MOST_MS 60000u"),
    ("goes_up_to_65", SH, "    c->warm_c = fminf(c->target_temperature, COOK_KEEP_WARM_C);\n    c->keep_warm = true;\n    buzzer", "    c->warm_c = COOK_KEEP_WARM_C;\n    c->keep_warm = true;\n    buzzer"),
    ("falls_unsaid", SH, "(1u + c->keep_warm + (stuck != NULL))", "(1u + (stuck != NULL))"),
    ("falls_without_a_beep", SH, "    c->keep_warm = true;\n    buzzer_beep(BEEP_PAN_REMOVED_MS);", "    c->keep_warm = true;"),
    ("no_question_after_the_fall", SH, "(c->keep_warm && !s_step_due)", "c->keep_warm"),
    ("stays_warm_after_the_answer", SH, "    c->keep_warm = false;\n    c->target_temperature = next->target_c;", "    c->target_temperature = next->target_c;"),
    ("a_menu_puts_it_off", SH, "    if (c->keep_warm || (uint32_t)(get_time_ms() - s_step_due_ms) < STEP_DUE_MOST_MS) return;", "    if (cook_menu_showing(&c->menu)) s_step_due_ms = get_time_ms();\n    if (c->keep_warm || (uint32_t)(get_time_ms() - s_step_due_ms) < STEP_DUE_MOST_MS) return;"),
    ("asked_anew_puts_it_off", SH, "    if (!s_step_due) s_step_due_ms = get_time_ms();", "    s_step_due_ms = get_time_ms();"),
    # another ending at the question
    ("another_ending_does_nothing", SH, "        c->cooking_timer_enabled = true;\n        c->cooking_time_ms = 0u; /* cook_timer_ended() does it */\n", ""),
    ("another_ending_while_it_is_turned", SH, "if (c->timer_end < COOK_END_M1 && !cook_menu_showing(&c->menu)) {", "if (c->timer_end < COOK_END_M1) {"),
    ("another_ending_before_the_question", SH, "    step_question();\n    cook_settings_t next;\n", "    if (c->timer_end >= COOK_END_M1) step_ask_due();\n    step_question();\n    cook_settings_t next;\n"),
    ("the_old_heat_again", SH, "if (c->timer_end != COOK_END_STOP && (c->keep_warm || ", "if (c->timer_end != COOK_END_STOP && ("),
    ("repeat_without_a_time_ends_it", SH, " || (c->timer_end == COOK_END_REPEAT && c->timer_set_ms == 0u))) return;", ")) return;"),
    ("a_timer_by_hand_is_no_answer", SH, "    if (c->cooking_timer_enabled) s_step_due = false; /*", "    /*"),
    ("only_a_shown_question_is_due", SH, "        step_ask_due();\n        chime_start(", "        chime_start("),
    # at the entry
    ("asks_unsaid", CM, "waits(s, &next) ? \"M%u ASKS", "false ? \"M%u ASKS"),
    ("no_time_unsaid", CM, "return s->timer_min == 0u || cook_step_asks(s, next);", "return cook_step_asks(s, next);"),
    ("waits_for_start_unsaid", SH, "if (cook_menu_asks(&c->menu, &s) && ", "if (false && "),
    ("waits_for_start_at_once", CM.replace(".c", ".h"), "#define COOK_ASKS_AFTER_MS 2000u", "#define COOK_ASKS_AFTER_MS 0u"),
    ("minutes_without_a_unit", CM, "\" %u MIN\", m);", "\" 0:%02u\", m);"),
    ("hours_without_a_unit", CM, "\" %u H\", h);", "\" %u:00\", h);"),
    # the click that frees START
    ("the_click_is_a_setting", UP, "                steps = 0;\n", ""),
    ("the_click_always_frees", UP, "p->told && (uint32_t)(now_ms - p->told_ms) <= UI_TOLD_MS", "p->told"),
    ("the_click_never_frees", UP, "                knob_gate_reuse(&p->gate);\n                steps = 0;", "                steps = 0;"),
    ("every_click_is_swallowed", UP, "            p->told = false;\n        }\n        int v", "            p->told = false;\n            steps = 0;\n        }\n        int v"),
    ("question_hidden_by_the_click", SH, "        if (turn == 0u) cook_ask_text(next.target_c, f, out, n);\n        else if (stuck != NULL && turn == 1u)", "        if (stuck == NULL && turn == 0u) cook_ask_text(next.target_c, f, out, n);\n        else if (stuck != NULL)"),
    ("why_start_does_nothing_unsaid", SH, "since >= STEP_TURN_MS ? panel_words() : NULL;", "NULL;"),
    # planted by the review of 2026-12-29 and not seen then
    ("question_left_from_the_last_cook", SH, "    s_step_wait = s_step_ask = s_step_due = false;\n", "    s_step_wait = false;\n"),
    ("wait_does_not_count_for_the_4_h", SH, "return !s_step_wait && (s.end", "return (s.end"),
    ("answer_under_a_notice", SH, "c->cooking_timer_enabled || s_notice || cook_menu_showing", "c->cooking_timer_enabled || cook_menu_showing"),
    ("a_step_in_keep_warm", SH, "    if (c->profile.active || (c->keep_warm && !s_step_due)) return false;", "    if (c->profile.active) return false;"),
    ("saved_and_the_timer_unsaid", CM, "s->timer_min > 0u ? \"SAVED, TIMER ON\"", "false ? \"SAVED, TIMER ON\""),
    ("timer_said_when_it_is_off", CM, "s->timer_min > 0u ? \"SAVED, TIMER ON\"", "true ? \"SAVED, TIMER ON\""),
    ("target_511", CM, "s->target_c <= 300.0f", "s->target_c <= 511.0f"),
    ("timer_any", CM, " && s->timer_min <= COOK_TIMER_MAX_MIN", ""),
    ("speed_any", CM, "           s->speed >= COOK_SPEED_MIN && s->speed <= COOK_SPEED_MAX;", "           true;"),
    ("slots_from_flash_in_the_cook", SH, "    const cook_settings_t s = cook_settings();\n    return cook_step_next(", "    const cook_settings_t s = cook_settings();\n    s_slots_read = 0u; slots_read(COOK_MEMORY_SLOTS);\n    return cook_step_next("),
    ("count_goes_on_over_a_step", SH, "            s_heating_ms = now;\n", ""),
    # memory
    ("old_words_moved", CM, "    if (s->end >= COOK_END_M1)\n", "    if (s->end >= COOK_END_STOP)\n"),
    ("bad_ending_taken", CM, "        if (s->end < COOK_END_M1 || s->end >= COOK_END_COUNT) return false;\n", ""),
    ("slots_never_read_again", SH, "    s_slots_read = 0u;\n    s_cut_touches", "    s_cut_touches"),
    ("a_save_is_not_seen", SH, "    if (ok && slot >= 1u && slot <= COOK_MEMORY_SLOTS) s_slots[slot - 1u] = w;\n", ""),
    ("a_failed_save_is_taken", SH, "if (ok && slot >= 1u", "if (slot >= 1u"),
    ("start_before_all_are_read", SH, "        slots_read(COOK_MEMORY_SLOTS);\n", ""),
]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("-k", default="")
    k = ap.parse_args().k
    mc.TESTS[:] = TESTS
    with tempfile.TemporaryDirectory() as td:
        def one(m: tuple[str, str, str, str]) -> bool:
            name, f, old, new = m
            root = Path(td) / name
            root.mkdir()
            p = mc.tree(root) / f
            text = p.read_text()
            n = text.count(old)
            p.write_text(text.replace(old, new))
            status, why = mc.run(root) if n == 1 else ("NOT-APPLIED", f"pattern found {n} times")
            shutil.rmtree(root)
            print(f"{status:11s} {name:34s} {why[-110:]}", flush=True)
            return status == ("SURVIVED" if name == "baseline" else "KILLED")

        if not one(("baseline", CM, "#define STEP_TAG 3u", "#define STEP_TAG 3u")):
            return 1
        with ThreadPoolExecutor(3) as pool:
            ok = list(pool.map(one, [m for m in MUTANTS if k in m[0]]))
    print(f"{sum(ok)}/{len(ok)} mutants killed")
    return 0 if all(ok) else 1


if __name__ == "__main__":
    sys.exit(main())
