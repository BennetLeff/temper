#!/usr/bin/env python3
"""Cuts the running bridge's read-back out of components/power/n21_hw_esp32.c, unchanged, for test_pad_watch.c: the register names, and all from
"captures" to the end of the part that the image "bench-edge" leaves out. Stops if the file no longer looks as expected.
    cut_captures.py n21_hw_esp32.c OUTDIR"""
import os
import sys

text = open(sys.argv[1]).read()
WANT = (("regs.inc", "/* pad_watch.h: the capture units' registers.", "CAP_COUNT };\n", ("PAD_WATCH_RAW(g)", '#include "pad_watch.h"', "C1_LB")),
        ("captures.inc", "/* ------------------------------------------------------------------ captures */", "#endif /* CONFIG_TEMPER_BENCH_EDGE */",
         ("static bool cap_create(void)", "static bool hw_pwm_capture(", "static bool hw_read_ct_zc(")))
os.makedirs(sys.argv[2], exist_ok=True)
for name, first, last, words in WANT:
    if text.count(first) != 1 or text.count(last) != 1:
        sys.exit(f"cut_captures: {name}: its first or last line is not there once")
    part = text[text.index(first):text.index(last) + (len(last) if name == "regs.inc" else 0)]
    for w in words:
        if w not in part:
            sys.exit("cut_captures: missing " + w)
    open(os.path.join(sys.argv[2], name), "w").write(part)
