#!/usr/bin/env python3
"""Fault injection for relays K1 and K2 (relay24.h, n21_binding.h "Relay K1"): each mutant takes away one wait or one order that
keeps heat off the soft start's fuse F3 or K2 from opening under load, or one stop; test_relay24.c, test_board_r2.c, test_k1_open.c,
test_power_watch.c or test_power_adapter.c must catch it. Same
method as mutants_diag_cmd.py: a copy, one exact replacement (it must match once), compile, run. KILLED = the test failed.

    python3 firmware/test/mutants_k1_k2.py          # about 3 min, four at a time
    python3 firmware/test/mutants_k1_k2.py -k pause
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

FW = Path(__file__).resolve().parent.parent
CFLAGS = ["-std=c99", "-UNDEBUG", "-O1"]
P = "components/power/"
BIND = P + "n21_binding.c"
K2 = P + "relay24.c"
WATCH = "main/platform/power_watch.c"
BINDH = P + "include/n21_binding.h"
POWER = [P + f + ".c" for f in ("wall_current", "n21_signal", "n21_binding", "power_service", "fullbridge_adapter", "burst_scheduler",
                                "input_limits", "blower_aux", "line_zc", "tank_freq", "off_check", "relay24")]
ADAPTER = [P + f + ".c" for f in ("power_service", "fullbridge_adapter", "burst_scheduler", "energy_supervisor", "energy_link")]
INC = [P + "include", "components/hal/include", "test"]

# test name -> (test source, other sources, include dirs, extra flags)
SUITES = {
    "relay24": ("test/test_relay24.c", [K2], INC, ["-lm"]),
    "board": ("test/test_board_r2.c", POWER, INC, ["-lm", "-DCONFIG_TEMPER_BENCH_COOKER=1"]),
    "k1open": ("test/test_k1_open.c", POWER, INC, ["-lm", "-O2", "-DCONFIG_TEMPER_BENCH_COOKER=1"]),
    "adapter": ("test/test_power_adapter.c", ADAPTER, INC, ["-lm"]),
    "watch": ("test/test_power_watch.c", ["main/platform/power_watch.c", "components/platform/platform_logic.c"] + POWER,
              INC + ["main/platform", "components/platform/include"], ["-lm", "-std=gnu99", "-DCONFIG_TEMPER_BENCH_COOKER=1"]),
    "pause": ("test/test_board_r2.c", POWER, INC, ["-lm", "-DCONFIG_TEMPER_BENCH_COOKER=1", "-DCONFIG_TEMPER_LINE_PAUSE=1"]),
    "pwm": ("test/test_pwm_release.c", [], INC, ["-lm"]),
}
READY = "return b->k2.state == RELAY24_ON && now - b->k1_from_us >= K1_AFTER_BUS_FAULT_US && now >= b->k1_line_us;"

MUTANTS = [
    ("proof_no_k1_wait", "relay24", K2, "r->clear_us + RELAY24_CLEAR_US", "r->clear_us + 50000u"),
    ("proof_blink_ignored", "relay24", K2, "else { r->from_us = now; r->clear_us = now + RELAY24_SETUP_US; }", ""),
    ("proof_retry_never_slows", "relay24", K2, "if (in->bench) r->pause_us", "r->pause_us"),
    ("proof_bench_slows", "relay24", K2, "if (in->bench) r->pause_us = RELAY24_RETRY_US;", ""),
    ("arm_ignores_line_gap", "board", BIND, READY, READY.replace(" && now >= b->k1_line_us", "")),
    ("arm_ignores_k1", "board", BIND, "bool may_arm = k1_shut(b, now);", "bool may_arm = true;"),
    ("arm_line_gap_too_short", "board", BIND, "b->k1_line_us = now + K1_AFTER_LINE_US;", "b->k1_line_us = now + 200000u;"),
    ("pin_fault_opens_k2_first", "board", BIND, """        pads_off(b);
        latch(b, N21_FAULT_HW);
        (void)b->ops.relay_24v(b->ops.ctx, false);""", """        (void)b->ops.relay_24v(b->ops.ctx, false);
        pads_off(b);
        latch(b, N21_FAULT_HW);"""),
    ("k2_opens_on_lost_mains", "board", K2, "case RELAY24_ON: return true;", "case RELAY24_ON: return in->mains || wait_from(r, now);"),
    ("k2_opens_on_bus_fault", "board", K2, "case RELAY24_ON: return true;", "case RELAY24_ON: return !in->bus_fault || wait_from(r, now);"),
    ("k2_opens_on_failed_checks", "board", K2, "case RELAY24_ON: return true;", "case RELAY24_ON: return in->checks || wait_from(r, now);"),
    ("k2_opens_at_once_when_stuck", "board", K2, "if (now - r->from_us < RELAY24_JUDGE_US) return true;", ""),
    ("bench_needs_mains", "board", BIND, ".mains = b->zc.locked || bench,", ".mains = b->zc.locked,"),
    ("bench_needs_quiet_halves", "board", BIND, "(b->quiet_n >= OFF_FAULT_HALVES || no_line)", "b->quiet_n >= OFF_FAULT_HALVES"),
    ("cook_without_mains", "board", BIND, "bench = b->mode != N21_MODE_COMMISSIONED", "bench = true"),
    # the read-backs' meaning (power_watch.c)
    ("watch_bus_fault_counts_with_k2_open", "watch", WATCH, "return pin && relay24_bus_fault_counts(t->k2);", "(void)t; return pin;"),
    ("watch_bus_fault_ignored", "watch", WATCH, "bus_fault_real(t, bus_fault_pin), permit_pin,", "false, permit_pin,"),
    ("watch_permit_ignored", "watch", WATCH, "permit_pin, t->pads_live && t->gate_on)", "true, t->pads_live && t->gate_on)"),
    ("watch_no_telemetry_is_fine", "watch", WATCH, "platform_power_bus_trip(false, false, false, false)", "false"),
    ("watch_24v_without_bus_fault", "watch", WATCH, "t->k2 == RELAY24_ON && bus_fault_pin &&", "t->k2 == RELAY24_ON &&"),
    ("watch_24v_with_a_bus_reading", "watch", WATCH, "isfinite(t->vbus_mv) && t->vbus_mv < N21_VBUS_INVALID_MV", "isfinite(t->vbus_mv)"),
    ("watch_24v_without_any_reading", "watch", WATCH, "isfinite(t->vbus_mv) && t->vbus_mv < N21_VBUS_INVALID_MV", "!(t->vbus_mv >= N21_VBUS_INVALID_MV)"),
    ("watch_24v_when_the_mains_went", "watch", WATCH, "return w->mains ? POWER_WATCH_24V_LOST : POWER_WATCH_NO_MAINS;", "return POWER_WATCH_24V_LOST;"),
    ("watch_24v_at_once", "watch", WATCH, "    if ((uint32_t)(now_ms - w->since_ms) < POWER_WATCH_HOLD_MS) return NULL;\n", ""),
    ("watch_k2_words_swapped", "watch", WATCH, "if (t->k2_why == RELAY24_NO_24V) return", "if (t->k2_why == RELAY24_BOARD) return"),
    # planted by the independent review of 2026-12-29; nothing noticed these before
    ("unreadable_inputs_keep_k1_wait", "board", BIND, ".sup_run_ok = false, .permit_rb = false};\n        b->k1_from_us = now_us(b);", ".sup_run_ok = false, .permit_rb = false};"),
    ("k1_wait_20_ms", "board", BINDH, "K1_AFTER_BUS_FAULT_US 200000u", "K1_AFTER_BUS_FAULT_US 20000u"),
    ("pads_before_run_en", "board", BIND, """    if (b->ops.run_gate && !gate_set(b, false)) ok = false;
    b->gate_on = false;
    if (!b->ops.pwm_outputs(b->ops.ctx, false)) ok = false;
    b->pads_live = false;
""", """    if (!b->ops.pwm_outputs(b->ops.ctx, false)) ok = false;
    b->pads_live = false;
    if (b->ops.run_gate && !gate_set(b, false)) ok = false;
    b->gate_on = false;
"""),
    ("k2_net_gone", "board", BIND, "    if (!close && (b->gate_on || b->pads_live)) { pads_off(b); latch(b, N21_FAULT_HW); }", ""),
    ("floor_60_v", "adapter", P + "fullbridge_adapter.c", "v < 100 ||", "v < 60 ||"),
    ("ceiling_150_v", "adapter", P + "fullbridge_adapter.c", "v > 140 ||", "v > 150 ||"),
    ("bench_ignores_k1", "board", BIND, " || !k1_shut(b, now_us(b))) return false;", ") return false;"),
    ("bad_half_forgotten", "board", BIND, "b->tm.halves_bad == b->k1_bad && ", ""),
    ("k1_line_floor_gone", "board", BIND, " && h->line_rms_v >= K1_LINE_V", ""),
    # K1 that never closes
    ("k1_open_not_latched", "k1open", BIND, "if (b->k1_low_n >= (r ? K1_SAG_HALVES : 1u)) {", "if (false) {"),
    ("k1_open_not_named_under_100_v", "k1open", BIND, "else if (!n21_half_low_line(&b->half, &b->cfg.limits, b->cfg.rectifier_drop_v, &line, &p)) return;", "else return;"),
    ("k1_open_asked_once", "k1open", BIND, "    b->k1_proven = false; /* whatever", "    /* whatever"),
    ("k1_open_asked_at_every_stop", "k1open", BIND, "b->pan_refusal = N21_PAN_OK;", "{ b->pan_refusal = N21_PAN_OK; b->k1_proven = false; }"),
    ("k1_open_never_locks", "k1open", BIND, "if (++b->k1_stops >= K1_STOPS) latch", "if (false) latch"),
    ("k1_open_locks_at_once", "k1open", BINDH, "K1_STOPS       3u ", "K1_STOPS       1u "),
    ("k1_open_locks_at_the_fifth", "k1open", BINDH, "K1_STOPS       3u ", "K1_STOPS       5u "),
    ("k1_open_stops_add_up_for_ever", "k1open", BIND, " b->k1_stops = 0; }", " }"),
    ("k1_open_not_named_when_the_line_locks", "k1open", BIND, "if (b->pan_refusal == N21_PAN_K1_OPEN) latch(b, N21_FAULT_K1_OPEN);", ""),
    ("k1_open_proof_by_guessed_lag", "k1open", BIND, "!low && sure_w >= K1_PROOF_W", "!low && p >= K1_PROOF_W"),
    ("k1_open_proof_at_20_w", "k1open", BINDH, "K1_PROOF_W     80.0f", "K1_PROOF_W     20.0f"),
    ("k1_open_never_proven", "k1open", BIND, "b->k1_proven = true;", "(void)0;"),
    ("k1_open_any_power", "k1open", BIND, "low && p < K1_MARGIN * line * (b->k1_idle_v - line) / K1_OPEN_OHM", "low"),
    ("k1_open_idle_from_a_loaded_half", "k1open", BIND, "if (b->half_idle) b->k1_idle_v = line;", "b->k1_idle_v = line;"),
    ("k1_open_sag_80", "k1open", BINDH, "K1_SAG         0.92f", "K1_SAG         0.80f"),
    ("k1_open_sag_98", "k1open", BINDH, "K1_SAG         0.92f", "K1_SAG         0.98f"),
    ("one_word_after_a_failure", "board", BIND, "    if (b->stuck_on_record && !replaced) return false;\n", ""),
    ("pause_opens_k2", "pause", K2, "case RELAY24_ON: return true;", "case RELAY24_ON: return in->mains || wait_from(r, now);"),
    ("pause_forgets_k1", "pause", BIND, "    *ready &= b->tm.halves_ok", "    *ready = b->tm.halves_ok"),
    # at rest for a write to flash (test_board_r2.c)
    ("rest_leaves_it_armed", "board", BIND, "    if (on) {\n        pads_off(b);\n        lock(b);", "    if (false) {\n        pads_off(b);\n        lock(b);"),
    ("rest_is_not_kept", "board", BIND, "    } else if (b->resting) {", "    } else if (false) {"),
    ("rest_never_ends", "board", BIND, "    b->resting = on;\n", "    b->resting = b->resting || on;\n"),
    # what the sounder goes off for
    ("alarm_not_for_k2", "board", "components/power/include/n21_binding.h", "f == N21_FAULT_STUCK_ON || f == N21_FAULT_K2_WELDED ||", "f == N21_FAULT_STUCK_ON ||"),
    ("alarm_not_for_the_stage", "board", "components/power/include/n21_binding.h", " || f == N21_FAULT_STAGE_FAILED;", ";"),
    ("first_pulse_both_ways_the_same", "pwm", "components/power/include/pwm_release.h", "return (leg == 0u) != q3;", "return leg == 0u;"),
    ("first_pulse_ignores_the_leg", "pwm", "components/power/include/pwm_release.h", "return (leg == 0u) != q3;", "return !q3;"),
]


def build_and_run(suite: str, mutated: dict[str, Path], work: Path) -> tuple[str, str]:
    test, others, incs, link = SUITES[suite]
    srcs = [str(mutated.get(f, FW / f)) for f in [test] + others]
    exe = (next(iter(mutated.values())).parent if mutated else work) / f"m_{suite}"
    cmd = ["cc", *CFLAGS, *[f"-I{m.parent}" for f, m in mutated.items() if f.endswith(".h")], *[f"-I{FW / i}" for i in incs], "-o", str(exe), *srcs, *link]
    cp = subprocess.run(cmd, capture_output=True, text=True, cwd=FW / "test")
    if cp.returncode != 0:
        return "COMPILE", cp.stderr.strip().splitlines()[0] if cp.stderr else ""
    try:
        rp = subprocess.run([str(exe)], capture_output=True, text=True, timeout=300)
    except subprocess.TimeoutExpired:
        return "KILLED", "timeout"
    if rp.returncode != 0:
        last = (rp.stderr.strip().splitlines() or rp.stdout.strip().splitlines() or [""])[-1]
        return "KILLED", last
    return "SURVIVED", ""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("-k", default="", help="only mutants whose name contains this")
    args = ap.parse_args()
    with tempfile.TemporaryDirectory() as td:
        work = Path(td)
        for suite in SUITES:  # the unmutated suite must pass first
            status, why = build_and_run(suite, {}, work)
            if status != "SURVIVED":
                print(f"BASELINE {suite}: {status} {why}")
                return 1

        def one(m: tuple[str, str, str, str, str]) -> bool:
            name, suite, f, old, new = m
            text = (FW / f).read_text()
            if text.count(old) != 1:
                print(f"NOT-APPLIED {name}: pattern found {text.count(old)} times", flush=True)
                return False
            mdir = work / name
            mdir.mkdir()
            shutil.copytree(FW / Path(f).parent, mdir / "src", dirs_exist_ok=True)
            mfile = mdir / "src" / Path(f).name
            mfile.write_text(text.replace(old, new))
            status, why = build_and_run(suite, {f: mfile}, work)
            print(f"{status:9s} {name:34s} {why[:110]}", flush=True)
            return status == "KILLED"

        todo = [m for m in MUTANTS if args.k in m[0]]
        with ThreadPoolExecutor(4) as pool:
            killed = list(pool.map(one, todo))
        n, bad = len(killed), killed.count(False)
    print(f"{n - bad}/{n} mutants killed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
