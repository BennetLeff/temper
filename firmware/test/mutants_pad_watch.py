#!/usr/bin/env python3
"""Planted faults for the running bridge's read-back (pad_watch.h, the captures in n21_hw_esp32.c), for `bench count` and for the settings gate.
Works on a copy; one exact text for another, which must occur exactly once. Survivors fail this script.

    python3 firmware/test/mutants_pad_watch.py [-k NAME] [-j JOBS]
"""
import argparse, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

FW = Path(__file__).resolve().parent.parent
P = "components/power/"
HEAD, HW, CON, CMD, GATE, CM, DEF = P + "include/pad_watch.h", P + "n21_hw_esp32.c", "main/diag_console.c", "components/platform/diag_cmd.c", "tools/check_sdkconfig.py", "CMakeLists.txt", "sdkconfig.defaults"
MUTANTS = [
    # the loop
    ("never_cleared", HEAD, "    PAD_WATCH_CLEAR(g, hit); /* before the values are read: an edge from here on sets its flag again */\n", ""),
    ("no_clear_at_start", HEAD, "    PAD_WATCH_CLEAR(0, m0); /* edges from before the watch */\n    PAD_WATCH_CLEAR(1, m1);\n", ""),
    ("no_clear_unit_1", HEAD, "    PAD_WATCH_CLEAR(1, m1);\n", ""),
    ("direction_turned", HEAD, "= !(PAD_WATCH_FELL(g) & 1u << c)", "= !!(PAD_WATCH_FELL(g) & 1u << c)"),
    ("direction_of_channel_0", HEAD, "& 1u << c);\n        if (l->n", "& 1u);\n        if (l->n"),
    ("value_of_channel_0", HEAD, "PAD_WATCH_VALUE(g, c);", "PAD_WATCH_VALUE(g, 0);"),
    ("log_of_unit_0", HEAD, "&log[g * CAP_GROUP + c]", "&log[c]"),
    ("log_overrun", HEAD, "if (l->n < CAP_EDGES) {", "if (l->n < CAP_EDGES - 5) {"),
    ("ends_an_edge_early", HEAD, "--l->left == 0", "--l->left <= 1"),
    ("counts_falls_before_the_rise", HEAD, "(rose || l->left < l->want)", "(l->left)"),
    ("never_ends_early", HEAD, "while (open && t < cycles)", "while (t < cycles)"),
    ("no_time_limit", HEAD, "while (open && t < cycles)", "while (open && t < 100u * cycles)"),
    ("ends_at_the_first", HEAD, "while (open && t < cycles)", "while (open == list && t < cycles)"),
    ("unit_1_not_watched", HEAD, "        if (h1) open &= ~pad_watch_group(log, 1, h1);\n", "        if (h1) open &= ~(list & 0x38u);\n"),
    ("slowest_not_kept", HEAD, "if (t - before > slowest) slowest = t - before;", ""),
    # the judgement of the record
    ("start_level_unused", HEAD, "    if (n && (s->known >> channel & 1u) && l->pos[0] == (s->levels >> pin & 1u)) return false;\n", ""),
    ("start_level_always_known", HEAD, "(s->known >> channel & 1u) && ", ""),
    ("start_level_known_unit_1", HEAD, " | (PAD_WATCH_RAW(1) & m1) >> (27u - CAP_GROUP)", ""),
    ("two_falls_first", HEAD, "    if (n && !l->pos[0]) i = 1; /* it was high at the start */\n", "    while (i < n && !l->pos[i]) i++;\n"),
    ("first_low_unjudged", HEAD, "    if (i && (low + 2 < after || low > after + 2)) return false;\n", "    (void)low; (void)after;\n"),
    ("first_low_too_long", HEAD, " || low > after + 2)", ")"),
    ("first_low_too_strict", HEAD, "low + 2 < after || low > after + 2", "low != after + 1"),
    ("second_edge_any", HEAD, " || l->pos[i + 1]", ""),
    ("fourth_edge_any", HEAD, " || l->pos[i + 3]) return", ") return"),
    ("second_pulse_unjudged", HEAD, "    if (again + 2 < *high || again > *high + 2) return false;\n", "    (void)again;\n"),
    ("second_pulse_too_long", HEAD, " || again > *high + 2)", ")"),
    ("second_pulse_too_strict", HEAD, "again + 2 < *high || again > *high + 2", "again != *high"),
    ("third_edge_any", HEAD, " || !l->pos[i + 2] ||", " ||"),
    ("period_is_high", HEAD, "*period = l->value[i + 2]", "*period = l->value[i + 1]"),
    # around it
    ("interrupts_on", HW, "    portENTER_CRITICAL(&look_mux);\n", ""),
    ("interrupts_stay_off", HW, "    portEXIT_CRITICAL(&look_mux);\n", ""),
    ("channel_left_on", HW, "        if (list & 1u << i) (void)mcpwm_capture_channel_disable(hw.cap[i]);", "        if (i && list & 1u << i) (void)mcpwm_capture_channel_disable(hw.cap[i]);"),
    ("old_record", HW, "        hw.log[i].n = 0;\n", ""),
    ("three_edges_enough", HW, "1u << C1_HB | 1u << C1_LB, 4, ", "1u << C1_HB | 1u << C1_LB, 3, "),
    ("one_period_only", HW, "n21_capture_window_us(P, 3)", "n21_capture_window_us(P, 1)"),
    ("lb_not_watched", HW, " | 1u << C1_LB, 4", ", 4"),
    ("la_judged_by_ha", HW, "edges(C0_LA, LA, &l0", "edges(C0_HA, HA, &l0"),
    ("mutex_kept", HW, "    if (!ok0 || !ok1) hw.looks.pads_lost++;\n    xSemaphoreGive(hw.cap_mutex);\n", "    if (!ok0 || !ok1) hw.looks.pads_lost++;\n"),
    ("a_failed_look_not_counted", HW, "    if (!ok0 || !ok1) hw.looks.pads_lost++;\n", ""),
    ("half_a_look_is_enough", HW, "    return ok0 && ok1;\n", "    return ok0 || ok1;\n"),
    ("channels_made_in_another_order", HW, "    for (unsigned i = 0; i < CAP_COUNT; i++) {\n        mcpwm_capture", "    for (unsigned i = CAP_COUNT; i-- > 0;) {\n        mcpwm_capture"),
    ("ct_not_counted", HW, "    if (!ok) hw.looks.ct_lost++;\n", ""),
    ("ct_with_the_pads_window", HW, "1u << C0_CTZC, 1, n21_capture_window_us(P, 2)", "1u << C0_CTZC, 3, n21_capture_window_us(P, 2)"),
    # bench count
    ("count_goes_on_after_a_failure", CON, "s_count_left = good ? left - 1u : 0u;", "s_count_left = left - 1u;"),
    ("count_without_run_en", CON, "ok && cmd == BENCH_NONE && ctrl_board_run_en_low()", "ok && cmd == BENCH_NONE"),
    ("count_whatever_the_state", CON, "count_step(b, ok && cmd", "count_step(b, cmd"),
    ("count_not_stopped", CON, "s_qualified = false; s_count_left = 0u; n21_bench_stop", "s_qualified = false; n21_bench_stop"),
    ("count_and_start", CON, "        s_qualified = false;\n        s_count_left = ok ?", "        s_count_left = ok ?"),
    ("count_not_busy", CON, " || s_qualified || s_count_left;", " || s_qualified;"),
    ("count_no_confirm", CMD, '"bench count CONFIRM"', '"bench count"'),
    # the settings
    ("gate_unknown_passes", GATE, "if got.get(k) != v]", "if k in got and got[k] != v]"),
    ("gate_first_wins", GATE, "        wanted.update(settings(text))", "        wanted = {**settings(text), **wanted}"),
    ("gate_always_0", GATE, "    return 1 if bad else 0", "    return 0"),
    ("gate_not_run", CM, "tools/check_sdkconfig.py", "tools/gen_config.py"),
    ("clock_as_before", DEF, "CONFIG_ESP_DEFAULT_CPU_FREQ_MHZ_240=y", "CONFIG_ESP_DEFAULT_CPU_FREQ_MHZ=240"),
]
CC = ["cc", "-std=c11", "-O2", "-UNDEBUG", "-Wall", "-Wextra", "-Wno-unused", f"-I{P}include", "-Icomponents/hal/include", "-Icomponents/platform/include", "-Imain"]


def suite(name, root):
    if name == "gate":
        r = subprocess.run([sys.executable, "tools/test_check_sdkconfig.py"], cwd=root, capture_output=True, text=True)
        return ("KILLED", (r.stderr.strip().splitlines() or ["?"])[-1]) if r.returncode else ("SURVIVED", "")
    cut, src = {"pads": (["test/cut_captures.py", HW], ["test/test_pad_watch.c", *(P + f for f in ("n21_signal.c", "fullbridge_adapter.c", "input_limits.c", "blower_aux.c"))]),
                "count": (["test/cut_edge_console.py", CON], ["test/test_bench_count.c", CMD])}[name]
    r = subprocess.run([sys.executable, *cut, "cut"], cwd=root, capture_output=True, text=True)
    if r.returncode:
        return "COMPILE", r.stderr
    c = subprocess.run([*CC, "-Icut", *src, "-lm", "-o", "t_" + name], cwd=root, capture_output=True, text=True)
    if c.returncode:
        return "COMPILE", c.stderr.strip().splitlines()[0]
    try:
        r = subprocess.run([str(root / ("t_" + name))], capture_output=True, text=True, timeout=600)
    except subprocess.TimeoutExpired:
        return "KILLED", "never ends"
    return ("KILLED", (r.stderr.strip().splitlines() or ["?"])[-1]) if r.returncode else ("SURVIVED", "")


def copy(root):
    for d in (P, "components/hal/include", "components/platform", "main", "tools"):
        shutil.copytree(FW / d, root / d, ignore=shutil.ignore_patterns("home-lab", "__pycache__"))
    for f in (CM, DEF, "test/test_pad_watch.c", "test/test_bench_count.c", "test/cut_captures.py", "test/cut_edge_console.py"):
        (root / f).parent.mkdir(exist_ok=True)
        shutil.copy(FW / f, root / f)


def one(m):
    name, path, old, new = m
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        copy(root)
        text = (root / path).read_text()
        if text.count(old) != 1:
            return name, "NOT-APPLIED", f"{text.count(old)} times"
        (root / path).write_text(text.replace(old, new))
        s = {HEAD: "pads", HW: "pads", CON: "count", CMD: "count"}.get(path, "gate")
        status, why = suite(s, root)
        return name, status, f"{s}: {why}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("-k", default="")
    ap.add_argument("-j", type=int, default=1)
    a = ap.parse_args()
    with tempfile.TemporaryDirectory() as td:
        copy(Path(td))
        for s in ("pads", "count", "gate"):
            status, why = suite(s, Path(td))
            if status != "SURVIVED":
                sys.exit(f"without a fault, {s}: {status} {why}")
    with ThreadPoolExecutor(a.j) as pool:
        got = list(pool.map(one, [m for m in MUTANTS if a.k in m[0]]))
    for name, status, why in got:
        print(f"{status:11s} {name:32s} {why[:150]}")
    bad = sum(s != "KILLED" for _, s, _ in got)
    print(f"{len(got) - bad}/{len(got)} planted faults caught")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
