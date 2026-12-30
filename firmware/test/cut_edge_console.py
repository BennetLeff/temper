#!/usr/bin/env python3
"""Cuts the bench part and the bench lines of diag_console_line() out of main/diag_console.c, unchanged, for test_edge_console.c. The rest of that
file needs the whole cooker. Stops if the file no longer looks as expected, so the test cannot quietly test nothing.
    cut_edge_console.py diag_console.c OUTDIR"""
import os
import sys


def block(lines, start):
    """The lines from an #if to its #endif."""
    depth = 0
    for i in range(start, len(lines)):
        depth += lines[i].startswith("#if") - lines[i].startswith("#endif")
        if depth == 0:
            return lines[start:i + 1]
    sys.exit("cut_edge_console: no end")


def main():
    lines = open(sys.argv[1]).read().split("\n")
    bench = block(lines, lines.index("#if CONFIG_TEMPER_POWER_MODE_BENCH"))
    at = lines.index("bool diag_console_line(const char *line, bool overflow)")
    if lines[at + 1:at + 3] != ["{", "#if CONFIG_TEMPER_BENCH_EDGE"]:
        sys.exit("cut_edge_console: diag_console_line() no longer begins with the edge lines")
    edge = block(lines, at + 2)
    plain = block(lines, at + 2 + len(edge))
    for part, words in ((bench, ("static void bench_process(", "void bench_control_tick(void)", "static void submit_bench(", "static void edge_process(")),
                        (edge, ("edge_parse(",)), (plain, ("bench_parse(",))):
        for w in words:
            if not any(w in x for x in part):
                sys.exit("cut_edge_console: missing " + w)
    os.makedirs(sys.argv[2], exist_ok=True)
    open(os.path.join(sys.argv[2], "bench_part.inc"), "w").write("\n".join(bench) + "\n")
    open(os.path.join(sys.argv[2], "line_part.inc"), "w").write("\n".join(edge + plain) + "\n")


main()
