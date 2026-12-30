#!/usr/bin/env python3
"""Fault injection in the wall limit (n21_binding.c, cook_menu.c, pan_control.c, state_handlers.c). KILLED = one of TESTS failed; three at a time.

    python3 firmware/test/mutants_wall.py [-k part of a name]
"""
import argparse, shutil, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import mutants_comforts as mc

SH, CM, PC, NB = mc.SH, mc.CM, mc.PC, "components/power/n21_binding.c"
TESTS = ["test_wall_limit", "test_wall_menu"]
MUTANTS = [
    # the board's own hold
    ("not_held", NB, ", share), b->wall_cap_a);", ", share), INFINITY);"),
    ("it_raises", NB, "fminf(n21_line_limit(b->cfg.inlet_target_a, bridge_inlet_trip_a(b->cfg.inlet_target_a), share), b->wall_cap_a);", "isfinite(b->wall_cap_a) ? b->wall_cap_a : n21_line_limit(b->cfg.inlet_target_a, bridge_inlet_trip_a(b->cfg.inlet_target_a), share);"),
    ("a_bad_number_is_no_limit", NB, "a >= N21_WALL_CAP_MIN_A ? a : N21_WALL_CAP_MIN_A;", "a >= N21_WALL_CAP_MIN_A ? a : INFINITY;"),
    ("a_nan_passes", NB, "a >= N21_WALL_CAP_MIN_A ? a : N21_WALL_CAP_MIN_A;", "a < N21_WALL_CAP_MIN_A ? N21_WALL_CAP_MIN_A : a;"),
    ("the_limit_moves_the_trips", NB, "    b->wall_cap_a = a >=", "    if (a >= 8.0f && a < b->cfg.inlet_target_a) b->cfg.inlet_target_a = a;\n    b->wall_cap_a = a >="),
    ("a_new_start_keeps_the_last", NB, "    b->wall_cap_a = INFINITY;\n", ""),
    # the loop's own sum
    ("loop_knows_nothing", PC, ", s_wall_w);", ", INFINITY);"),
    ("loop_takes_it_for_the_speed", PC, "fminf(PAN_CONTROL_P_MAX_W * (float)level / 10.0f, s_wall_w)", "(isfinite(s_wall_w) ? s_wall_w : PAN_CONTROL_P_MAX_W * (float)level / 10.0f)"),
    # the panel
    ("not_given_to_the_board", SH, "    wall_limit_set((float)cook_wall_a(c->menu.prefs));", "    "),
    ("not_given_to_the_loop", SH, "    pan_control_set_wall_w(cook_wall_w(c->menu.prefs));\n", ""),
    ("not_said", SH, "ask != NULL ? ask : limited && ", "ask != NULL ? ask : false && limited && "),
    ("said_without_one", SH, "const bool limited = (sm_get_context()->menu.prefs & COOK_PREF_WALL) != 0u;", "const bool limited = true;"),
    ("offered_without_the_sensor", CM, "m->wall ? COOK_FIELD_COUNT : COOK_FIELD_WALL", "true ? COOK_FIELD_COUNT : COOK_FIELD_WALL"),
    ("cannot_be_undone_without_the_sensor", SH, "wall_limit_fitted() || (c->menu.prefs & COOK_PREF_WALL) != 0u;", "wall_limit_fitted();"),
    ("wrong_way_round", CM, "{15u, 12u, 10u, 8u}", "{8u, 10u, 12u, 15u}"),
    ("under_the_least", CM, "(at < COOK_PREF_WALL ? one : 0u)", "one"),
    ("over_the_most", CM, "(at > 0u ? one : 0u)", "one"),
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
