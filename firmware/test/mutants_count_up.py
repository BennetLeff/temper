#!/usr/bin/env python3
"""Fault injection in the time that counts up. KILLED = test_count_up failed; three at a time.

    python3 firmware/test/mutants_count_up.py [-k part of a name]
"""
import argparse, shutil, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import mutants_comforts as mc

SH, CM = mc.SH, mc.CM
TESTS = ["test_count_up"]
MUTANTS = [
    ("never", SH, ">= COOK_UP_FROM_MS) {", ">= 0xFFFFFFFFu) {"),
    ("at_once", SH, "#define COOK_UP_FROM_MS 60000u", "#define COOK_UP_FROM_MS 0u"),
    ("from_power_up", SH, "    if (!s_was_hot) s_heating_ms = get_time_ms();\n", ""),
    ("again_when_the_pan_is_back", SH, "if (!s_was_hot) s_heating_ms", "s_heating_ms"),
    ("on_from_the_last_cook", SH, "    s_was_hot = false;\n", ""),
    ("in_keep_warm", SH, "base == NULL && !c->keep_warm && !c->use_probe", "base == NULL && !c->use_probe"),
    ("in_a_probe_cook", SH, "!c->keep_warm && !c->use_probe && c->timer", "!c->keep_warm && c->timer"),
    ("the_timer_counted_too", SH, " && c->timer_set_ms == 0u && (uint32_t)", " && (uint32_t)"),
    ("over_the_timer", SH, "    } else if (base == NULL && c->cooking_timer_enabled) {", "    } else if (base == NULL && c->cooking_timer_enabled && false) {"),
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
