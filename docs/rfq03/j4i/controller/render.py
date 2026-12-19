"""Adapter between Atopile's resolved export and the R8-VIA parity sheet."""
from pathlib import Path
from xml.etree import ElementTree as ET
import json
import os
import re
import shutil
import subprocess
import sys
import uuid

owner, out = map(Path, sys.argv[1:3])
veto = Path(sys.argv[3]) if len(sys.argv) == 4 else None
r8 = owner / "evidence/c53-order/standard-vias/board"
sch = "controller.kicad_sch"
cli = os.environ.get("KICAD_CLI", "kicad-cli")
parts = {
    "J16": ("B2B-XH-A(LF)(SN)", "arm_status selv_gnd"),
    "R160": ("RC0603FR-0710KL", "arm_status selv_gnd"),
    "R161": ("RC0603FR-0710KL", "arm_status selv_gnd"),
    "U53": ("SN74LVC1G17DBVR", "u_status-nc1 arm_status selv_gnd arm_local v3v3"),
    "C144": ("CC0603KRX7R9BB104", "v3v3 selv_gnd"),
    "R162": ("RC0603FR-07390RL", "arm_local p03"),
    "R163": ("RC0603FR-076K8L", "p03 selv_gnd"),
}
if veto:
    for line in veto.read_text().splitlines():
        ref, mpn, *nets = line.split()
        assert ref not in parts
        parts[ref] = (mpn, " ".join(nets))
    assert len(parts) == 25
delta = {(r, str(i)): net for r, (_, pins) in parts.items()
         for i, net in enumerate(pins.split(), 1)}


def read_sheet(path, xml):
    subprocess.run([cli, "sch", "export", "netlist", "--format", "kicadxml",
                    "-o", str(xml), str(path)], check=True)
    root = ET.parse(xml)
    attrs = [(c.get("ref"), (c.findtext("value"), c.findtext("footprint")))
             for c in root.findall("./components/comp")]
    pins = [((n.get("ref"), n.get("pin")), net.get("name"))
            for net in root.findall("./nets/net") for n in net.findall("node")]
    assert len(dict(attrs)) == len(attrs) and len(dict(pins)) == len(pins)
    return dict(attrs), dict(pins)


# The parity sheet carries later manufacturing substitutions and R159,
# absent from the historical owner ATO. Never regenerate it wholesale.
for directory in ("base", "layout", "frozen", "pcb", "bom"):
    Path(directory).mkdir()
shutil.copy(r8 / sch, "base")
old, pins = read_sheet(Path("base") / sch, "base.xml")
assert len(old) == 344 and len(pins) == 1061
assert pins["U8", "7"] == "p03" and not parts.keys() & old.keys()
if veto:
    assert pins["U37", "4"] == "permit"
    pins["U37", "4"] = "permit_raw"
text = Path("build/default.net").read_text()
pairs = [((r, p), name) for name, body in re.findall(
    r'\(net \(code "?\d+"?\) \(name "([^"]*)"\)(.*?)(?=\n\s*\(net \(code|\Z)', text, re.S)
         for r, p in re.findall(r'\(node \(ref "([^"]+)"\) \(pin "([^"]+)"\)', body)]
assert len(dict(pairs)) == len(pairs)
assert dict(pairs) == {k: v for k, v in pins.items() if k[0] != "R159"} | delta
resolved = json.loads(Path("resolved.json").read_text())
attrs = {a["designator"]: a for c in resolved["components"] if "designator" in (a := c["attributes"])}
assert len(resolved["components"]) == 343 + len(parts) and parts.keys() <= attrs.keys()
for ref, (mpn, _) in parts.items():
    assert attrs[ref]["mpn"] == mpn
    lib, name = attrs[ref]["footprint"].split(":")
    assert (r8 / "libs" / (lib + ".pretty") / (name + ".kicad_mod")).is_file()

# Render only the additions using the controller owner's box-symbol renderer.
def keep_new(m):
    if m[1] not in parts:
        return ""
    # Atopile stamps depend on checkout location. Key additions to revision + ref.
    stamp = str(uuid.uuid5(uuid.NAMESPACE_URL, "temper/j16/" + m[1]))
    return re.sub(r'\(tstamps "[^"]+"\)', f'(tstamps "{stamp}")', m[0])


text = re.sub(r'\(comp \(ref "([^"]+)"\).*?\n      \(tstamps "[^"]+"\)\)', keep_new, text, flags=re.S)
Path("frozen/default.net").write_text(text)
shutil.copy("resolved.json", "frozen/resolved-components.json")
Path("bom/controller-parts.json").write_text('{"parts":{}}')
shutil.copy(owner / "layout/build_schematic.py", "layout")
subprocess.run([sys.executable, "-IB", "layout/build_schematic.py"], check=True,
               stdout=subprocess.DEVNULL)
addition = (Path("pcb") / sch).read_text()
lib, instances = addition.split(" (lib_symbols ")[1].split(")\n (", 1)
instances = "(" + instances.split("\n (sheet_instances", 1)[0]
instances = re.sub(r'\(at (\d+\.\d+) (\d+\.\d+) ',
                   lambda m: f'(at {m[1]} {float(m[2])+1422.4:.2f} ', instances)
sheet = (r8 / sch).read_text().replace('1700 1000)', '1700 1524)')
sheet = sheet.replace('(rev "L1")', '(rev "R8-VIA + J16 REVIEW ONLY")')
if veto:
    tag = '(global_label "permit" (shape bidirectional) (at 1193.80 1318.26 0)'
    assert sheet.count(tag) == 1
    sheet = sheet.replace(tag, tag.replace('"permit"', '"permit_raw"'))
    sheet = sheet.replace('1700 1524)', '1700 1750)')
    sheet = sheet.replace('R8-VIA + J16 REVIEW ONLY', 'J4-J CONTROLLER STUDY ONLY')
sheet = sheet.replace(' (lib_symbols ', ' (lib_symbols ' + lib + ' ', 1)
sheet = sheet.replace(' (sheet_instances', ' ' + instances + '\n (sheet_instances', 1)
ids = re.findall(r'uuid "([^"]+)"', sheet)
assert len(ids) == len(set(ids))
(out / sch).write_text(sheet)
new, nodes = read_sheet(out / sch, out / "controller.xml")
assert nodes == pins | delta
assert new == old | {r: (mpn, attrs[r]["footprint"]) for r, (mpn, _) in parts.items()}
print(f"J16 controller schematic: {len(new)} symbols, {len(nodes)} pins. "
      + (f"U37.4 moved. {len(pins)-1} original pin nets preserved, {len(delta)} added."
         if veto else f"All {len(pins)} original pin nets preserved, {len(delta)} added."))
