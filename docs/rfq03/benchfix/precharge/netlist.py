#!/usr/bin/env python3
"""Check the facts the precharge model relies on against the archived netlist and inventory.

usage: netlist.py <default.net> <Full-inventory.csv>
"""
import collections
import csv
import re
import sys


def sexp(text):
    out = []
    stack = [out]
    for m in re.finditer(r'"((?:\\.|[^"\\])*)"|([()])|([^\s()]+)', text):
        if m.group(2) == "(":
            node = []
            stack[-1].append(node)
            stack.append(node)
        elif m.group(2) == ")":
            stack.pop()
        else:
            stack[-1].append(m.group(1) if m.group(1) is not None else m.group(3))
    return out


nets = collections.defaultdict(set)
pin = {}
for section in sexp(open(sys.argv[1]).read())[0]:
    if isinstance(section, list) and section[0] == "nets":
        for net in section[1:]:
            name = [x[1] for x in net[1:] if x[0] == "name"][0]
            for x in net[1:]:
                if x[0] == "node":
                    d = {y[0]: y[1] for y in x[1:]}
                    nets[name].add(f"{d['ref']}.{d['pin']}")
                    pin[f"{d['ref']}.{d['pin']}"] = name

part = {}
for row in csv.DictReader(open(sys.argv[2])):
    for ref in row["Designator"].split(","):
        part[ref.strip()] = (row["MPN"], row["Value"])

bad = []


def require(ok, text):
    print(("PASS " if ok else "FAIL ") + text)
    if not ok:
        bad.append(text)


def same(*pins):
    return len({pin.get(p, p + "?") for p in pins}) == 1


def exact(net, pins, text):
    require(nets[net] == set(pins.split()), f"{text}: {net} = {' '.join(sorted(nets[net]))}")


# Input path
exact("series_mid", "K1.2 K2.1", "K1 and K2 are in series in one conductor")
exact("bridge_feed", "K2.2 J13.1 BR1.2", "J13 is the only route from K2 into the bridge")
require(pin["K1.1"] == pin["J14.1"] == pin["C2.1"] == pin["L1.4"], "J14/K1.1 sit on the filtered line with C2")
require(pin["BR1.3"] == pin["C2.2"] == pin["L1.3"] == "n_filt", "neutral reaches BR1.3 with no contactor in it")
require(same("BR1.1", "J7.1") and same("J8.1", "C5.1", "C6.1", "C38.1"), "bridge + leaves at J7, bus enters at J8")
require(same("BR1.4", "J9.1") and same("J10.1", "C5.3", "C6.3", "C38.2"), "bridge - leaves at J9, bus enters at J10")

# Bus capacitance and bleed, OVP values
want = {"C5": "B32676G1905K000", "C6": "B32676G1905K000", "C38": "B32652A0104K000", "C39": "B32652A0104K000",
        "C40": "B32652A0104K000", "C41": "B32652A0104K000", "U5": "LM4040A25IDBZR", "U7": "TLV3201AIDBVR"}
for ref, mpn in want.items():
    require(part[ref][0] == mpn, f"{ref} is {mpn}")
values = {"R3": "220kohm", "R4": "220kohm", "R26": "470kohm", "R27": "470kohm", "R28": "470kohm",
          "R29": "470kohm", "R30": "15.8kohm", "R36": "10kohm", "R37": "140kohm", "R159": "220kohm",
          "R160": "220kohm", "R161": "220kohm", "R162": "220kohm", "R163": "10kohm", "R164": "10kohm",
          "C1": None, "C2": None, "C27": "1nF"}
for ref, v in values.items():
    if v:
        require(part[ref][1] == v, f"{ref} = {v}")
require(part["C1"][0] == part["C2"][0] == "R463N410050N1K", "C1 and C2 are the 1 uF X capacitors")
require(part["L1"][0] == "B82726S2203A020", "L1 is B82726S2203A020 (18 uH typical stray)")

# OVP chain down to both coils
require(same("R29.2", "R30.1", "C27.1", "U7.4"), "U7 inverting input is the filtered bus divider")
require(same("R36.2", "R37.1", "U7.3") and same("R36.1", "U5.1"), "U7 reference is 2.5 V x 140/150")
for a, b in (("U7.1", "U8.3"), ("U8.4", "U9.4"), ("U9.13", "U13.1"), ("U13.4", "U51.6"), ("U51.4", "U73.1"),
             ("U51.4", "U74.1"), ("U73.4", "U75.6"), ("U74.4", "U76.6"), ("U75.5", "R172.1"),
             ("R172.2", "U77.1"), ("U77.3", "Q10.1"), ("Q10.3", "K1.4"), ("U76.5", "R179.1"),
             ("R179.2", "U78.1"), ("U78.3", "Q11.1"), ("Q11.3", "K2.4")):
    require(same(a, b), f"{a} -> {b} ({pin.get(a)})")
require(pin["U73.6"] == "hold_a" and pin["U74.6"] == "hold_b" and pin["U75.1"] == "fire_a"
        and pin["U76.1"] == "fire_b", "K1 and K2 are commanded separately from J11 HOLD/FIRE")
require(pin["K1.3"] == pin["K2.3"] == pin["J12.1"] == "field_24", "both coils fed from FIELD_24 on J12")

# BUS_PRESENT threshold: U71 (gain 1, output common mode 1.44 V typical) into the U72 comparator.
for ref, v in {"R166": "10kohm", "R167": "220kohm", "R168": "10kohm", "R169": "220kohm", "R184": "1000kohm"}.items():
    require(part[ref][1] == v, f"{ref} = {v}")
lo, hi = 0.0, 2.0
for _ in range(60):
    d = (lo + hi) / 2
    plus = ((1.44 + d / 2) / 10e3) / (1 / 10e3 + 1 / 220e3 + 1 / 1e6)
    minus = ((1.44 - d / 2) / 10e3 + 3.3 / 220e3) / (1 / 10e3 + 1 / 220e3)
    lo, hi = (lo, d) if plus > minus else (d, hi)
present = d * (880e3 + 5e3) / 5e3
require(25 < present < 35, f"BUS_PRESENT rises at about {present:.1f} V of bus (ideal parts)")

sys.exit(1 if bad else 0)
