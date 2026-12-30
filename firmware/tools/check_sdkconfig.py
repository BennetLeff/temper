#!/usr/bin/env python3
"""Gate: every setting written in the defaults files is in the configuration that was really made.

Kconfig drops a line it does not know, or that names a value which follows from other settings, without failing. Found 2026-12-30:
CONFIG_ESP_DEFAULT_CPU_FREQ_MHZ=240 only follows from the choice CONFIG_ESP_DEFAULT_CPU_FREQ_MHZ_240, so every image ran at 160 MHz.

Usage: check_sdkconfig.py SDKCONFIG DEFAULTS...   (a later file wins, as in ESP-IDF; exit 1 and one line for each lost setting)
CMakeLists.txt runs it at every configuration, so no image is built without its settings.
"""
import re
import sys

LINE = re.compile(r"^(?:(CONFIG_\w+)=(.*)|# (CONFIG_\w+) is not set)$")


def settings(text):
    """name -> value; 'n' for "is not set" as for "=n"."""
    out = {}
    for raw in text.splitlines():
        line = raw.strip()
        m = LINE.match(line)
        if m:
            out[m[1] or m[3]] = m[2].strip() if m[1] else "n"
        elif line and not line.startswith("#"):
            raise ValueError(f"not a setting: {line!r}")
    return out


def lost(sdkconfig, defaults):
    """One line for each setting of the defaults (texts, in order) that the made configuration does not have as written."""
    wanted = {}
    for text in defaults:
        wanted.update(settings(text))
    got = settings(sdkconfig)
    return [f"{k}={v} was asked for, the configuration has " + (f"{k}={got[k]}" if k in got else "no such setting")
            for k, v in wanted.items() if got.get(k) != v]


def main(argv):
    if len(argv) < 3:
        print(__doc__)
        return 2
    texts = [open(p).read() for p in argv[1:]]
    bad = lost(texts[0], texts[1:])
    for line in bad:
        print("SETTING LOST: " + line)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
