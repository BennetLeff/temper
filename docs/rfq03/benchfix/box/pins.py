"""Box plugs against Bench 1's netlist, pin for pin. Usage: python3 -I pins.py box.xml board.net"""
import re, sys
import xml.etree.ElementTree as ET

root = ET.parse(sys.argv[1]).getroot()
name = {c.get("ref"): c.findtext("value") for c in root.iter("comp")}
box = {(name[p.get("ref")], p.get("pin")): n.get("name").lstrip("/") for n in root.iter("net") for p in n.findall("node")}
board = {}
for m in re.finditer(r'\(net\s+\(code[^)]*\)\s*\(name "?([^")]*)"?\)(.*?)(?=\(net\s|\Z)', open(sys.argv[2]).read(), re.S):
    for ref, pin in re.findall(r'\(node\s+\(ref "?([^")]*)"?\)\s*\(pin "?([^")]*)"?\)', m[2]):
        board[ref, pin] = m[1]
same = {"GND": "selv_gnd", "BOARD_3V3": "v3v3", "FIELD+": "field_24", "FIELD-": "field_ret"}
bad = n = 0
for j in ("J4", "J11", "J12"):
    for pin in [p for r, p in board if r == j]:
        b = box.get((f"to Bench 1 {j}", pin), "?"); w = board[j, pin]; n += 1
        if same.get(b, re.sub("_c$", "", b.lower())) != re.sub("^j11_", "", w):
            bad += 1; print("FAIL", j, pin, b, w)
print(f"{'PASS' if not bad and n == 36 else 'FAIL'} {n} connector pins match Bench 1, {bad} differ")
sys.exit(bool(bad) or n != 36)
