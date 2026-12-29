#!/usr/bin/env python3
"""Fault injection for the bench bring-up console's pure part (components/platform/diag_cmd.c): each
mutant is a deliberate parser or safety-gate bug that test_diag_cmd.c must catch. Same method as
mutants_ui_rev2.py: the source is copied to a temporary directory, one exact text replacement is applied
(it must match exactly once), the test is compiled against the mutated copy with the system C compiler and
run. KILLED = the test failed. A mutant that survives, does not apply or does not compile fails this script.

    python3 firmware/test/mutants_diag_cmd.py           # all mutants
    python3 firmware/test/mutants_diag_cmd.py -k gate   # names containing "gate"
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

FW = Path(__file__).resolve().parent.parent
CFLAGS = ["-std=c99", "-UNDEBUG", "-Wall", "-Wextra", "-Werror", "-O0"]
SRC = "components/platform/diag_cmd.c"

# test name -> (test source, other sources, include dirs, extra link flags)
SUITES = {
    "diag_cmd": ("test/test_diag_cmd.c",
                 [SRC, "components/sensors/rtd_cal.c", "components/sensors/rtd_convert.c",
                  "components/control/thermal_mgmt.c"],
                 ["components/platform/include", "main", "components/sensors/include", "components/control"],
                 ["-lm"]),
}

# (name, suite, file, old, new)
MUTANTS = [
    # --- bench gate: RUN_EN low AND IDLE / FAULT / RUNAWAY_FAULT
    ("gate_ignores_run_en", "diag_cmd", SRC,
     "    if (!run_en_low) return DIAG_GATE_RUN_EN;\n", "    (void)run_en_low;\n"),
    ("gate_allows_preheat", "diag_cmd", SRC,
     "return s == STATE_IDLE || s == STATE_FAULT || s == STATE_RUNAWAY_FAULT;",
     "return s == STATE_IDLE || s == STATE_FAULT || s == STATE_RUNAWAY_FAULT || s == STATE_PREHEAT;"),
    ("gate_allows_heating", "diag_cmd", SRC,
     "return s == STATE_IDLE || s == STATE_FAULT || s == STATE_RUNAWAY_FAULT;",
     "return s == STATE_IDLE || s == STATE_FAULT || s == STATE_RUNAWAY_FAULT || s == STATE_HEATING;"),
    ("gate_allows_pan_det", "diag_cmd", SRC,
     "return s == STATE_IDLE || s == STATE_FAULT || s == STATE_RUNAWAY_FAULT;",
     "return s == STATE_IDLE || s == STATE_FAULT || s == STATE_RUNAWAY_FAULT || s == STATE_PAN_DET;"),
    ("gate_allows_cooldown", "diag_cmd", SRC,
     "return s == STATE_IDLE || s == STATE_FAULT || s == STATE_RUNAWAY_FAULT;",
     "return s == STATE_IDLE || s == STATE_FAULT || s == STATE_RUNAWAY_FAULT || s == STATE_COOLDOWN;"),
    ("gate_deny_list", "diag_cmd", SRC,
     "return s == STATE_IDLE || s == STATE_FAULT || s == STATE_RUNAWAY_FAULT;",
     "return s != STATE_PREHEAT && s != STATE_HEATING && s != STATE_PAN_DET && s != STATE_COOLDOWN;"),
    ("gate_refuses_fault", "diag_cmd", SRC,
     "return s == STATE_IDLE || s == STATE_FAULT || s == STATE_RUNAWAY_FAULT;",
     "return s == STATE_IDLE || s == STATE_RUNAWAY_FAULT;"),
    ("gate_state_checked_first", "diag_cmd", SRC,
     "    if (!run_en_low) return DIAG_GATE_RUN_EN;\n    if (!diag_state_non_heating(s)) return DIAG_GATE_STATE;",
     "    if (!diag_state_non_heating(s)) return DIAG_GATE_STATE;\n    if (!run_en_low) return DIAG_GATE_RUN_EN;"),
    # --- override start
    ("start_ignores_gate", "diag_cmd", SRC,
     "    if (g != DIAG_GATE_OK) return g;\n    o->active = true;", "    (void)g;\n    o->active = true;"),
    ("start_no_clamp", "diag_cmd", SRC,
     "o->pct = pct > DIAG_PCT_MAX ? (uint8_t)DIAG_PCT_MAX : pct;", "o->pct = pct;"),
    ("start_keeps_old_time", "diag_cmd", SRC, "    o->since_ms = now_ms;\n", "    (void)now_ms;\n"),
    # --- override expiry (every tick, every use)
    ("check_ignores_run_en", "diag_cmd", SRC,
     "if (g == DIAG_GATE_RUN_EN) end = DIAG_OVR_END_RUN_EN;\n    else if (g == DIAG_GATE_STATE)",
     "if (g == DIAG_GATE_STATE)"),
    ("check_ignores_state", "diag_cmd", SRC,
     "    else if (g == DIAG_GATE_STATE) end = DIAG_OVR_END_STATE;\n", ""),
    ("check_no_timeout", "diag_cmd", SRC,
     "    else if ((uint32_t)(now_ms - o->since_ms) >= o->limit_ms) end = DIAG_OVR_END_TIMEOUT;\n",
     "    (void)now_ms;\n"),
    ("check_timeout_off_by_one", "diag_cmd", SRC,
     "(uint32_t)(now_ms - o->since_ms) >= o->limit_ms) end", "(uint32_t)(now_ms - o->since_ms) > o->limit_ms) end"),
    ("check_timeout_not_wrap_safe", "diag_cmd", SRC,
     "(uint32_t)(now_ms - o->since_ms) >= o->limit_ms) end", "now_ms >= o->since_ms + o->limit_ms) end"),
    ("check_does_not_clear", "diag_cmd", SRC,
     "    if (end != DIAG_OVR_HELD) diag_ovr_release(o);\n", ""),
    ("release_keeps_active", "diag_cmd", SRC,
     "void diag_ovr_release(diag_ovr_t *o)\n{\n    diag_ovr_init(o);\n}",
     "void diag_ovr_release(diag_ovr_t *o)\n{\n    o->pct = 0;\n}"),
    # --- which commands are gated
    ("gated_release_gated", "diag_cmd", SRC, "        return !c->release;", "        return true;"),
    ("gated_fans_ungated", "diag_cmd", SRC, "        return !c->release;", "        return false;"),
    ("gated_i2c_ungated", "diag_cmd", SRC,
     "    case DIAG_CMD_I2C:\n    case DIAG_CMD_I2C_SCAN:\n    case DIAG_CMD_UI_TEST:\n",
     "    case DIAG_CMD_I2C:\n        return false;\n    case DIAG_CMD_I2C_SCAN:\n    case DIAG_CMD_UI_TEST:\n"),
    ("gated_stage_repaired_ungated", "diag_cmd", SRC,
     "    case DIAG_CMD_STAGE_REPAIRED:\n        return true;", "        return true;\n    case DIAG_CMD_STAGE_REPAIRED:\n        return false;"),
    ("parse_replaced_always", "diag_cmd", SRC, "c.replaced = n == 4u;", "c.replaced = true;"),
    ("parse_replaced_any_word", "diag_cmd", SRC, '(n == 3u || strcmp(tok[3], "REPLACED") == 0)', "true"),
    ("parse_four_words_everywhere", "diag_cmd", SRC, 'strcmp(tok[1], "stage") == 0 ? 4u : 3u', "4u"),
    ("gated_ui_test_ungated", "diag_cmd", SRC,
     "    case DIAG_CMD_I2C:\n    case DIAG_CMD_I2C_SCAN:\n    case DIAG_CMD_UI_TEST:\n",
     "    case DIAG_CMD_UI_TEST:\n        return false;\n    case DIAG_CMD_I2C:\n    case DIAG_CMD_I2C_SCAN:\n"),
    # --- parser
    ("parse_pct_allows_101", "diag_cmd", SRC, "if (v > DIAG_PCT_MAX) return false;", "if (v > 255u) return false;"),
    ("parse_pct_no_bound", "diag_cmd", SRC, "        if (v > DIAG_PCT_MAX) return false;\n", ""),
    ("parse_pct_stops_at_junk", "diag_cmd", SRC,
     "if (*t < '0' || *t > '9') return false;", "if (*t < '0' || *t > '9') break;"),
    ("parse_pct_skips_sign", "diag_cmd", SRC,
     "if (*t < '0' || *t > '9') return false;", "if (*t == '-' || *t == '+') continue;\n        if (*t < '0' || *t > '9') return false;"),
    ("parse_extra_tokens_ok", "diag_cmd", SRC, "if (too_long || n > (strcmp(tok[1], \"stage\") == 0 ? 4u : 3u)) goto done;", "if (too_long) goto done;"),
    ("parse_too_long_truncated", "diag_cmd", SRC, "if (too_long || n > (strcmp(tok[1], \"stage\") == 0 ? 4u : 3u)) goto done;", "if (n > (strcmp(tok[1], \"stage\") == 0 ? 4u : 3u)) goto done;"),
    ("parse_prefix_diag", "diag_cmd", SRC,
     'strcmp(tok[0], "diag") != 0) goto done;', 'strncmp(tok[0], "diag", 4) != 0) goto done;'),
    ("parse_claims_every_line", "diag_cmd", SRC,
     'if (n == 0u || strcmp(tok[0], "diag") != 0) goto done;', 'if (n == 0u) goto done;'),
    ("parse_auto_prefix", "diag_cmd", SRC, 'if (strcmp(tok[2], "auto") == 0) {', 'if (strncmp(tok[2], "auto", 4) == 0) {'),
    ("parse_scan_extra_ok", "diag_cmd", SRC,
     '        if (n == 2u) c.kind = DIAG_CMD_STATUS;', '        c.kind = DIAG_CMD_STATUS;'),
    ("parse_blower_facefan_swapped", "diag_cmd", SRC,
     "tok[1][0] == 'b' ? DIAG_CMD_BLOWER : DIAG_CMD_FACEFAN", "tok[1][0] == 'b' ? DIAG_CMD_FACEFAN : DIAG_CMD_BLOWER"),
    ("parse_release_set_on_invalid", "diag_cmd", SRC,
     '        if (n != 3u) goto done;', '        c.release = true;\n        if (n != 3u) goto done;'),
    # --- actuator mapping
    ("facefan_scale_256", "diag_cmd", SRC, "return (uint8_t)(p * 255u / 100u);", "return (uint8_t)(p * 256u / 100u);"),
    ("facefan_no_clamp", "diag_cmd", SRC,
     "    unsigned p = pct > DIAG_PCT_MAX ? DIAG_PCT_MAX : pct;\n    return", "    unsigned p = pct;\n    return"),
    ("blower_zero_is_on", "diag_cmd", SRC, "return pct > 0u;", "return pct >= 0u || pct;"),
    ("blower_one_is_off", "diag_cmd", SRC, "return pct > 0u;", "return pct > 1u;"),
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
        rp = subprocess.run([str(exe)], capture_output=True, text=True, timeout=60)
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
