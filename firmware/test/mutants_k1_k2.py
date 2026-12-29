#!/usr/bin/env python3
"""Fault injection for relays K1 and K2 (relay24.h, n21_binding.h "Relay K1"): each mutant takes away one wait or one order that
keeps heat off the soft start's fuse F3 or K2 from opening under load; test_relay24.c, test_board_r2.c must catch it. Same
method as mutants_diag_cmd.py: a copy, one exact replacement (it must match once), compile, run. KILLED = the test failed.

    python3 firmware/test/mutants_k1_k2.py          # about 2 min
    python3 firmware/test/mutants_k1_k2.py -k pause
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

FW = Path(__file__).resolve().parent.parent
CFLAGS = ["-std=c99", "-UNDEBUG", "-O1"]
P = "components/power/"
BIND = P + "n21_binding.c"
K2 = P + "relay24.c"
POWER = [P + f + ".c" for f in ("wall_current", "n21_signal", "n21_binding", "power_service", "fullbridge_adapter", "burst_scheduler",
                                "input_limits", "blower_aux", "line_zc", "tank_freq", "off_check", "relay24")]
INC = [P + "include", "components/hal/include", "test"]

# test name -> (test source, other sources, include dirs, extra flags)
SUITES = {
    "relay24": ("test/test_relay24.c", [K2], INC, ["-lm"]),
    "board": ("test/test_board_r2.c", POWER, INC, ["-lm", "-DCONFIG_TEMPER_BENCH_COOKER=1"]),
    "pause": ("test/test_board_r2.c", POWER, INC, ["-lm", "-DCONFIG_TEMPER_BENCH_COOKER=1", "-DCONFIG_TEMPER_LINE_PAUSE=1"]),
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
    ("pause_opens_k2", "pause", K2, "case RELAY24_ON: return true;", "case RELAY24_ON: return in->mains || wait_from(r, now);"),
    ("pause_forgets_k1", "pause", BIND, "    *ready &= b->tm.halves_ok", "    *ready = b->tm.halves_ok"),
]


def build_and_run(suite: str, mutated: dict[str, Path], work: Path) -> tuple[str, str]:
    test, others, incs, link = SUITES[suite]
    srcs = [str(mutated.get(f, FW / f)) for f in [test] + others]
    exe = work / f"m_{suite}"
    cmd = ["cc", *CFLAGS, *[f"-I{FW / i}" for i in incs], "-o", str(exe), *srcs, *link]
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
    bad = 0
    n = 0
    with tempfile.TemporaryDirectory() as td:
        work = Path(td)
        for suite in SUITES:  # the unmutated suite must pass first
            status, why = build_and_run(suite, {}, work)
            if status != "SURVIVED":
                print(f"BASELINE {suite}: {status} {why}")
                return 1
        for name, suite, f, old, new in MUTANTS:
            if args.k and args.k not in name:
                continue
            n += 1
            text = (FW / f).read_text()
            if text.count(old) != 1:
                print(f"NOT-APPLIED {name}: pattern found {text.count(old)} times")
                bad += 1
                continue
            mdir = work / name
            mdir.mkdir()
            shutil.copytree(FW / Path(f).parent, mdir / "src", dirs_exist_ok=True)
            mfile = mdir / "src" / Path(f).name
            mfile.write_text(text.replace(old, new))
            status, why = build_and_run(suite, {f: mfile}, work)
            print(f"{status:9s} {name:32s} {why[:100]}")
            if status != "KILLED":
                bad += 1
    print(f"{n - bad}/{n} mutants killed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
