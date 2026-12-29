#!/usr/bin/env python3
"""Fault injection in the programs of steps (cook_menu.c and state_handlers.c). KILLED = one of TESTS failed; each mutant gets its own copy and
build, three at a time.

    python3 firmware/test/mutants_steps.py [-k part of a name]
"""
import argparse, shutil, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import mutants_comforts as mc

SH, CM = mc.SH, mc.CM
TESTS = ["test_steps", "test_steps_gate"]
MUTANTS = [
    # nothing gets hotter by itself
    ("up_by_itself", CM, "return !(next->target_c <= now->target_c) || next->by_probe != now->by_probe;", "(void)now;\n    return next->target_c != next->target_c;"),
    ("up_to_a_nan", CM, "!(next->target_c <= now->target_c)", "next->target_c > now->target_c"),
    ("probe_step_by_itself", CM, " || next->by_probe != now->by_probe;", ";"),
    ("asks_only_when_much_hotter", CM, "!(next->target_c <= now->target_c)", "!(next->target_c <= now->target_c + 5.0f)"),
    ("over_the_builds_limit", CM, "    next->target_c = fminf(fmaxf(next->target_c, min_c), max_c);\n", "    (void)min_c;\n    (void)max_c;\n"),
    ("a_start_in_the_first_second", SH, "|| (uint32_t)(now - s_step_ask_ms) < STEP_ASK_MS ", ""),
    ("a_start_before_the_question", SH, "if (!s_step_ask || (uint32_t)(now", "if (!step_next(&next) || (uint32_t)(now"),
    ("a_start_over_a_menu", SH, " || cook_menu_showing(&c->menu) || !step_next", " || !step_next"),
    ("a_program_starts_without_start", SH, " || !button_is_pressed(BUTTON_START)) return;\n    float probe_c;", ") return;\n    float probe_c;"),
    ("no_step_by_hand", SH, "    step_update();\n    if (cook_timer_ended()", "    if (cook_timer_ended()"),
    ("start_wins_over_stop", SH, "    if (!cook_pan_target(current_temp, &target)) return;\n\n#ifdef", "    if (!cook_pan_target(current_temp, &target)) return;\n    step_update();\n\n#ifdef"),
    ("probe_step_without_a_probe", SH, "if (next.by_probe && !read_food_probe(&probe_c)) {", "if (false && !read_food_probe(&probe_c)) {"),
    # it ends by itself
    ("waits_for_ever", SH, "|| c->profile.active) && step_ends())) return false;", "|| c->profile.active || !step_ends()))) return false;"),
    ("round_and_round", SH, "return !s_step_wait && (s.end < COOK_END_M1 || cook_chain(s_slots, &s, &gap) != COOK_CHAIN_ROUND);", "(void)gap;\n    return !s_step_wait && s.target_c > 0.0f;"),
    ("a_loop_ends_they_say", CM, "    return COOK_CHAIN_ROUND; /*", "    return COOK_CHAIN_ENDS; /*"),
    ("repeat_at_the_end_ends", CM, "at.end == COOK_END_REPEAT ? COOK_CHAIN_ROUND : min", "min"),
    ("over_72_h", CM, "min > COOK_TIMER_MAX_MIN ? COOK_CHAIN_LONG : ", ""),
    ("starts_with_an_empty_step", SH, "chain == COOK_CHAIN_GAP || chain == COOK_CHAIN_LONG", "chain == COOK_CHAIN_LONG"),
    ("starts_with_too_long_a_program", SH, "if (chain == COOK_CHAIN_GAP || chain == COOK_CHAIN_LONG)", "if (chain == COOK_CHAIN_GAP)"),
    ("calls_nobody", SH, "        c->cooking_timer_enabled = false; /* the present target goes on, for 4 h at most (cook_left_alone); step_update() asks */\n        chime_start(&s_chime, get_time_ms(), panel_touches());", "        c->cooking_timer_enabled = false;"),
    # the times
    ("timer_runs_on_the_way", SH, "c->current_state == STATE_HEATING && !s_step_wait && ", "c->current_state == STATE_HEATING && "),
    ("waits_for_a_heat_that_never_comes", SH, " || (uint32_t)(now - s_step_ms) >= STEP_UP_MOST_MS;", ";"),
    ("cooled_down_unsaid", SH, "            if (!s_step_up) buzzer_beep(BEEP_ARRIVED_MS);", "            if (false) buzzer_beep(BEEP_ARRIVED_MS);"),
    ("cooled_down_too_soon", SH, "if (hot && at <= c->target_temperature + ARRIVAL_NEAR_C) {", "if (hot) {"),
    ("sunk_pan_waits", SH, "s_step_up = cook_step_asks(&was, next) && !(", "s_step_up = !("),
    ("probe_limit_of_one_step", SH, "c->probe.timer_ms = s_steps_timed_ms + c->timer_set_ms;", "c->probe.timer_ms = c->timer_set_ms;"),
    ("steps_time_from_the_last_cook", SH, "    s_step_wait = s_step_ask = false;\n    s_steps_timed_ms = 0u;", "    s_step_wait = s_step_ask = false;"),
    # not here: s_step_wait left from the last cook. It changes nothing that lasts: such a wait ends in the first tick of HEATING
    # memory
    ("old_words_moved", CM, "    if (s->end >= COOK_END_M1)\n", "    if (s->end >= COOK_END_STOP)\n"),
    ("bad_ending_taken", CM, "        if (s->end < COOK_END_M1 || s->end >= COOK_END_COUNT) return false;\n", ""),
    ("slots_never_read_again", SH, "    s_slots_read = 0u;\n    s_cut_touches", "    s_cut_touches"),
    ("a_save_is_not_seen", SH, "    if (ok && slot >= 1u && slot <= COOK_MEMORY_SLOTS) s_slots[slot - 1u] = w;\n", ""),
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
