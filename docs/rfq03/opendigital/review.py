"""Trace the requested isolated labels from the unmodified build to the board."""
import csv
import json
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

import pcbnew as k

HERE = Path(__file__).resolve().parent
frozen, pcb, firmware = map(Path, sys.argv[1:])
source = frozen.parent / "elec/src"
assert k.GetBuildVersion() == "10.0.4"


def table(path, delimiter=","):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream, delimiter=delimiter))


def inventory(entries):
    expected = (HERE.parent / "sourceboard/singletons.tsv").read_text().splitlines()
    assert len(entries) == 28
    labels = {}
    for v in entries:
        assert v["type"] == "isolated_pin_label" and v["severity"] == "warning"
        item, = v["items"]
        text = item["description"]
        label = re.fullmatch(r"Global Label '(.+)'", text)[1]
        assert label not in labels and text + "\t" + item["uuid"] in expected
        labels[label] = item["uuid"]
    return labels


report = next(pcb / name for name in ("local.json", "lib.json") if (pcb / name).exists())
erc = json.loads(report.read_text())
assert erc["kicad_version"] == "10.0.4" and erc["source"] == "controller.kicad_sch"
assert set(erc["included_severities"]) == {"error", "warning", "exclusion"}
entries = [v for sheet in erc["sheets"] for v in sheet["violations"]]
labels = inventory(entries)
sheet = (pcb / "controller.kicad_sch").read_text()
xml = ET.parse(pcb.parent / "guarded.xml")
xml_parts = {node.get("ref"): node for node in xml.findall("components/comp")}
xml_nets = {net.get("name"): [node.get("ref") + "." + node.get("pin") for node in net]
            for net in xml.findall("nets/net")}
raw = (frozen / "default.net").read_text()
net_blocks = re.findall(r'\(net \(code "\d+"\) \(name "([^"]+)"\)(.*?)(?=\n    \(net |\Z)', raw, re.S)
nets = {name: [r + "." + p for r, p in re.findall(r'\(node \(ref "([^"]+)"\) \(pin "(\d+)"', body)]
        for name, body in net_blocks}
assert len(nets) == len(net_blocks)
resolved = {part["attributes"]["designator"]: part for part in
            json.loads((frozen / "resolved-components.json").read_text())["components"] if "designator" in part["attributes"]}
bom = {ref: row for row in table(frozen / "default.csv") for ref in row["Designator"].split(",")}
pins = table(HERE / "pins.tsv", "\t")
assert len({row["label"] for row in pins}) == len({row["pin"] for row in pins}) == len(pins) == 16
board = k.LoadBoard(str((pcb / "controller.kicad_pcb").resolve()))
pads = {}
for pad in board.GetPads():
    name = pad.GetNetname()
    pads.setdefault(name, []).append(pad.GetParentFootprint().GetReference() + "." + pad.GetNumber())
routed = {o.GetNetname() for o in board.GetTracks()} | {z.GetNetname() for z in board.Zones()}


def check_endpoint(name, endpoint, copper):
    assert name in labels and nets[name] == xml_nets[name] == pads[name] == [endpoint]
    assert name not in copper
    pattern = r'\(global_label "' + re.escape(name) + r'" [^\n]*?\(uuid "([^"]+)"\)'
    assert re.findall(pattern, sheet) == [labels[name]]


types = {
    "MAX31865AAP+T": ("components", "MAX31865"),
    "74HC30PW,118": ("interlock_block", "InterlockNand"),
    "SN74LVC14ADR": ("interlock_block", "InterlockSchmitt"),
    "SN74LVC1G14DBVR": ("controller_parts", "Lvc1g14"),
    "TCA9555PWR": ("controller_parts", "Tca9555"),
    "SRV05-4": ("controller_parts", "Srv05_4"),
    "TC2050-IDC-NL-LAND": ("controller_parts", "TagConnectPads10"),
}
controller = (source / "controller.ato").read_text()
for row in pins:
    ref, pin = row["pin"].split(".")
    mpn = row["part"]
    check_endpoint(row["label"], row["pin"], routed)
    part = resolved[ref]
    component = xml_parts[ref]
    fields = {field.get("name"): field.text for field in component.findall("fields/field")}
    assert mpn == part["attributes"]["mpn"] == bom[ref]["Comment"] == fields["MPN"] == component.findtext("value")
    assert part["attributes"]["footprint"] == bom[ref]["Footprint"] == component.findtext("footprint")
    assert fields["SourceInstance"] == part["address"].split("::")[1]
    item = raw.split('(comp (ref "' + ref + '")', 1)[1].split('\n    (comp ', 1)[0]
    assert part["address"] in item and component.findtext("tstamps") in item
    raw_part = re.search(r'\(libsource .*?\(part "([^"]+)"', item)[1]
    if ref in {"U45", "U46", "U12"}:
        assert raw_part == "TLV3201AIDBVR"
        assert fields["SourceInstance"] + " = new Lvc1g14" in controller
    else:
        assert raw_part == mpn
    filename, kind = types[mpn]
    definition = (source / (filename + ".ato")).read_text().split("component " + kind + ":", 1)[1]
    definition = re.split(r"\n(?:component|module|interface) ", definition, 1)[0]
    assert re.search(r"(?m)^    signal " + row["signal"] + " ~ pin " + pin + r"\b", definition)
    print(row["pin"], row["label"], mpn, row["review"], sep="\t")
assert resolved["U22"]["attributes"]["manufacturer"] == "Texas Instruments"
assert resolved["U39"]["attributes"]["manufacturer"] == "MSKSEMI"
assert xml_parts["J11"].find("property[@name='exclude_from_bom']") is not None
assert "gnd ~ control_inv.A6" in (source / "interlock_block.ato").read_text()
for name, related in {
    "selv_gnd": ["U24.13", "U8.2", "U8.3", "U8.21", "U39.2", "J11.5", "J11.8"],
    "v3v3": ["U8.24", "U39.5", "J11.1"], "I2C_SCL_BOOT": ["U8.22", "J11.3"],
    "I2C_SDA": ["U8.23"], "UART0_TX": ["J11.4"], "J7_DC": ["U39.1"], "J7_CS_EXP_N": ["U39.3"],
    "RTD2_CS_N": ["U8.10"], "RTD2_DRDY": ["U8.9"],
}.items():
    assert all(set(related) <= set(data[name]) for data in (nets, xml_nets, pads))
print("U577 matched 16 ERC UUIDs to the component declarations, compiled nets, KiCad pins and isolated pads.")

hal = firmware / "components/hal"
definitions = (hal / "include/controller_pins.h").read_text()
logic = (hal / "controller_board.c").read_text()
esp = (hal / "esp32/controller_board_esp32.c").read_text()
bits = dict(re.findall(r"(?m)^#define (CTRL_EXP_\w+)\s+(\d+)\s", definitions))
assert set(map(int, bits.values())) == set(range(16)) - {3, 4}
assert re.search(r"#define CTRL_TCA9555_ADDR\s+0x20\b", definitions)
assert re.search(r"#define CTRL_GPIO_UART_TX\s+43\b.*J11\.3", definitions)
assert "uint8_t reg = TCA9555_REG_INPUT0, rx[2]" in esp
assert "ctrl_board_poll_expander()" in (firmware / "main/main.c").read_text()
assert "return food_cs_selected ? (uint8_t)(0xFFu & ~(1u << CTRL_EXP_RTD_FOOD_CS_N)) : (uint8_t)0xFFu;" in logic
assert re.findall(r"TCA9555_REG_CONFIG0, ctrl_exp_config0\((\w+)\)", logic) == ["false"] * 3 + ["selected"]


def directions(select):
    values = (0xff, 0xff & ~(1 << select))
    assert values == (0xff, 0xbf) and all((v & 0x18) == 0x18 for v in values)


directions(int(bits["CTRL_EXP_RTD_FOOD_CS_N"]))
print("U578 traced polled U8 at 0x20. P03 and P04 remain inputs at CONFIG0 0xff and 0xbf.")


def reject(check, *args):
    try:
        check(*args)
    except AssertionError:
        return
    raise AssertionError("inactive negative control")


reject(inventory, entries[:-1])
reject(inventory, entries[:-1] + entries[:1])
reject(check_endpoint, "p03", "U8.8", routed)
reject(check_endpoint, "io4", "U39.6", routed | {"io4"})
reject(directions, 3)
reject(directions, 4)
print("Rejected missing and duplicated warnings, swapped pad, added route and two direction changes.")
