"""Compare the analytical peaks with the finite-switch SPICE deck."""
from pathlib import Path
import re
import sys


def verify(reference, log):
    ref = re.findall(r"^(\d+) us spacing, 921600 corners, peak (\S+) rail,", reference, re.M)
    got = re.findall(r"^peak(\d+)\s*=\s*(\S+)\s+at=", log, re.M)
    assert sorted(k for k,_ in got) == sorted(k for k,_ in ref) == ["20", "30", "40"]
    for k, ratio in ref:
        value = float(dict(got)[k])
        assert abs(value - 3 * float(ratio)) < 10e-6
        assert (value > 1.8) == (k == "20")


text = Path(sys.argv[1]).read_text()
record = Path(sys.argv[2]).read_text()
verify(text,record)
for key in ("20","30","40"):
    marker = "peak" + key
    for bad in (record.replace(marker,"missing"), record + "\n" + next(row for row in record.splitlines() if row.startswith(marker)),
                re.sub(r"^"+marker+r"\s*=\s*\S+",marker+" = 2.99",record,flags=re.M)):
        try:
            verify(text,bad)
        except AssertionError:
            continue
        raise RuntimeError("accepted altered peak")
