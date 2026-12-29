#!/usr/bin/env python3
"""Fault injection in what the cooker tells the person (cook_notes.c, cook_menu.c and their places in state_handlers.c, the silent bench image).
KILLED = test_comforts.c, test_cook_notes.c, test_sounder.c or test_start_gate.c failed. Each mutant gets its own copy of firmware/ and its own
CMake build of those tests, four at a time; about 3 min.

    python3 firmware/test/mutants_comforts.py [-k part of a name]
"""
import argparse, os, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

FW = Path(__file__).resolve().parent.parent
SH, CN, CM, SM, UP = "main/state_handlers.c", "components/control/cook_notes.c", "components/control/cook_menu.c", "main/state_machine.c", "main/platform/ui_panel.c"
TESTS = ["test_comforts", "test_cook_notes", "test_sounder_setup", "test_sounder_cook", "test_start_gate_only", "test_ui_panel"]
MUTANTS = [
    ("chime_never", SH, "    if (chime_step(&s_chime, get_time_ms(), panel_touches())) buzzer_beep(BEEP_PAN_REMOVED_MS);", ""),
    ("chime_for_ever", CN, "|| (uint32_t)(now_ms - c->since_ms) >= CHIME_FOR_MS", ""),
    ("chime_ignores_a_touch", CN, "touches != c->touches || (uint32_t)(now_ms - c->since_ms) >= CHIME", "(uint32_t)(now_ms - c->since_ms) >= CHIME"),
    ("arrival_each_time", CN, "    a->said = true;\n", ""),
    ("arrival_when_turned_up", CN, "a->said = reading_c >= target_c - near_c;", "a->said = false;"),
    ("probe_cook_shows_the_pan", SH, "if (c->use_probe) (void)read_food_probe(&at);", ""),
    ("cut_not_kept", SH, "    cut_keep();\n", ""),
    ("cut_kept_from_ready", SH, "was != STATE_PREHEAT && was != STATE_HEATING && was != STATE_NO_PAN", "false"),
    ("cut_used_twice", SH, "    m->cut_save(0u);\n", ""),
    ("cut_time_forgotten", SH, "c->cooking_timer_enabled ? c->cooking_time_ms : 0u", "0u"),
    ("cut_starts_by_itself", SH, "s_start_asked = start && !stop && s_cut[0] == '\\0';", "s_start_asked = start && !stop;"),
    ("cut_target_not_set", SH, "    c->target_temperature = fminf(fmaxf(s.target_c, MIN_TEMP), COOK_MAX_TARGET_C);\n", ""),
    ("cooling_blind_silent", SH, "const bool blind = (uint32_t)(get_time_ms() - s_cool_read_ms) >= COOL_BLIND_MS;", "const bool blind = false;"),
    ("glass_not_in_ready", SH, 's_glass.hot ? "READY - HOT GLASS" : "READY"', '"READY"'),
    ("glass_not_at_the_prompt", SH, "s_cut : with_hot_glass(ARM_PROMPT)", "s_cut : ARM_PROMPT"),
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
    ("alone_ignores_a_touch", CN, "timer_ends_it || touches != a->touches", "timer_ends_it"),
    ("lock_does_not_lock", SH, "    if (cook_locked()) {", "    if (false) {"),
    ("lock_keeps_the_start", SH, "        s_start_asked = false;\n        cook_flush_knob();", "        cook_flush_knob();"),
    ("lock_keeps_the_knob", SH, "        cook_flush_knob();\n        const char *stuck", "        (void)cook_controls();\n        const char *stuck"),
    ("lock_not_kept", SH, "        cook_memory_store()->prefs_save(sm_get_context()->menu.prefs);\n", ""),
    ("lock_by_a_jammed_back", CN, "held >= LOCK_HOLD_MS && held < LOCK_JAM_MS", "held >= LOCK_HOLD_MS"),
    ("unit_not_kept", CM, "if (p != m->prefs) m->mem->prefs_save(p);", ""),
    ("unit_wrong_sum", CM, "c * 1.8f + 32.0f", "c * 1.8f"),
    ("setup_alarm", SM, "if (sm_ctx.fault_code == FAULT_SELF_TEST_FAILED && !power_stage_still_on()) return false;", ""),
    ("setup_hides_power", SM, "FAULT_SELF_TEST_FAILED && !power_stage_still_on()", "FAULT_SELF_TEST_FAILED"),
    ("touch_not_counted", UP, "            p->touches++;\n", ""),
    ("turn_not_counted", UP, "if (steps != 0) p->touches++;", ""),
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

        with ThreadPoolExecutor(4) as pool:
            ok = list(pool.map(one, [m for m in MUTANTS if k in m[0]]))
    print(f"{sum(ok)}/{len(ok)} mutants killed")
    return 0 if all(ok) else 1


if __name__ == "__main__":
    sys.exit(main())
