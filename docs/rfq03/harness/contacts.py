"""Read PCB pads, quote pin sheet and the sensor-r3 interface table into a detached check plan."""

import csv
import io
import json
import re
import sys
import zipfile
from pathlib import Path

request, quote = map(Path, sys.argv[1:])
pcb = json.loads(Path("boards.json").read_text())["r8"]["refs"]
destinations = {}
for line in request.read_text().splitlines():
    match = re.fullmatch(
        r"\| ([1-6]|—) \| ([A-Z_]+)(?: \(foil\))? \| ([ABC—]) \| (J(?:3|12)\.[1-4]) \| .*", line
    )
    if match:
        cavity, signal, pair, dest = match.groups()
        assert dest not in destinations
        destinations[dest] = (cavity, signal, pair)
assert len(destinations) == 7 and destinations["J12.3"] == ("—", "DRAIN", "—")
with zipfile.ZipFile(quote) as z:
    rows = [
        r
        for r in csv.DictReader(io.StringIO(z.read("pins.tsv").decode()), delimiter="\t")
        if r["job"] == "r8"
    ]
quoted = {(r["connector"], r["pin"]): r for r in rows}
assert len(quoted) == len(rows)
roles = {
    "J1": ["Coil sense", "Coil return"],
    "J2": ["Sink sense", "Sink return"],
    "J3": ["Pan force +", "Pan sense +", "Pan sense -", "Pan force -"],
    "J9": ["Food force +", "Food sense +", "Food sense -", "Food force -"],
    "J10": ["Blower supply", "Blower return", "Blower tach"],
    "J12": ["Rim sense", "Rim return", "Foil drain"],
    "J14": ["Bay sense", "Bay return"],
    "J15": ["Fan return", "Fan supply", "Fan tach", "Fan PWM", "Fan GND 5"],
}
out = ["Header\tMPN\tPin\tWorld X\tWorld Y\tNet\tRole\tSensor cavity\tSignal\tPair\tQuote sheet"]
assert {
    ref
    for ref, fp in pcb.items()
    if ref.startswith("J") and re.search(r"^B[2-5]B-(XH|PH)", fp["value"])
} == set(roles)
for ref, names in roles.items():
    p = pcb[ref]
    assert p["face"] == "Top" and not (p["excluded"] or p["dnp"])
    assert p["angle"] == (180 if ref == "J9" else 0)
    assert len(p["pads"]) == len(names)
    for i, ((pin, net, x, y), desc) in enumerate(zip(p["pads"], names, strict=True), 1):
        assert pin == str(i)
        if i > 1:
            pitch = 2 if ref == "J14" else (-2.5 if ref == "J9" else 2.5)
            assert abs(x - p["pads"][i - 2][2] - pitch) < 1e-7
        rec = quoted.get((ref, pin))
        if rec is not None:
            assert rec["net"] == net and rec["insert_from"] == "Top"
            assert (
                abs(float(rec["X_mm"]) - x) <= 0.000501
                and abs(float(rec["Y_down_mm"]) - y) <= 0.000501
            )
        else:
            assert ref == "J14"
        end = destinations.pop(f"{ref}.{pin}", ("open", "—", "—"))
        out.append(
            "\t".join(
                [
                    ref,
                    p["value"],
                    pin,
                    f"{x - 58:.6f}",
                    f"{110 - y:.6f}",
                    net,
                    desc,
                    *end,
                    "yes" if rec else "absent",
                ]
            )
        )
assert not destinations
Path("contacts.tsv").write_text("\n".join(out) + "\n")
