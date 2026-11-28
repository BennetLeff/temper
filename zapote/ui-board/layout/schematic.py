#!/usr/bin/env python3
"""Schematic-parity references for KiCad's DRC, rendered from the frozen netlist (method of
zapote/controller/layout/build_schematic.py): one box symbol per component, one pin per connected pad, a global label with
the net name on every pin. The design source stays elec/src (atopile); these sheets are mechanical renderings.

    python3 layout/schematic.py                       -> pcb/ui.kicad_sch, pcb/tab.kicad_sch (each board's parts only)
    python3 layout/schematic.py panel INSTANCES.json  -> panel/panel.kicad_sch from the panel's instance list
Each board sheet holds only the parts that board carries (world.P), so DRC parity compares each board with its share of
the netlist; layout/gates.py separately checks that the two shares plus the 1:1 J8-J9 harness are the whole netlist.
The panel sheet repeats a board's share once per panel instance with KiKit's net and reference renames
(INSTANCES.json: [{"board": "ui"|"tab", "net_prefix": "...", "ref_suffix": "..."}]).
"""
from __future__ import annotations

import json
import re
import sys
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
UNIT = HERE.parent
sys.path.insert(0, str(HERE))
import world as W  # noqa: E402


def uid(v: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "temper-ui-sch/" + v))


def q(v: str) -> str:
    return json.dumps(v)


def pin_key(p: str):
    return (0, int(p)) if p.isdigit() else (1, p)


def netlist():
    text = (UNIT / "frozen/default.net").read_text()
    comps = {}
    for m in re.finditer(r'\(comp \(ref "([^"]+)"\).*?\(sheetpath \(names "[^"]*::([^"]+)"\) \(tstamps "([^"]+)"\)', text, re.S):
        comps[m.group(1)] = {"path": m.group(2), "tstamp": m.group(3)}
    attrs = {c["address"].split("::", 1)[1]: c["attributes"]
             for c in json.loads((UNIT / "frozen/resolved-components.json").read_text())["components"]}
    _, _, nets_text = text.partition("(nets")
    pin_net = {}
    for m in re.finditer(r'\(net \(code "?\d+"?\) \(name "([^"]*)"\)(.*?)(?=\n\s*\(net \(code|\Z)', nets_text, re.S):
        for r, p in re.findall(r'\(node \(ref "([^"]+)"\) \(pin "([^"]+)"\)', m.group(2)):
            pin_net[(r, p)] = m.group(1)
    return comps, attrs, pin_net


def sheet(project: str, instances: list[dict], title: str) -> str:
    comps, attrs, pin_net = netlist()
    root = str(uuid.uuid5(uuid.NAMESPACE_URL, f"temper-ui-board/{project}/root"))   # = build.py's sheet uuid
    defs, inst = {}, []
    k_ = 0
    for ins in instances:
        refs = sorted((r for r in comps if W.board_of(r) == ins["board"]),
                      key=lambda r: (r.rstrip("0123456789"), int(r[len(r.rstrip("0123456789")):])))
        for ref in refs:
            c = comps[ref]
            a = attrs[c["path"]]
            pins = sorted({p for (r, p) in pin_net if r == ref}, key=pin_key)
            sym = f"Part_{ref}"
            split = (len(pins) + 1) // 2
            h = max(5.08, (split - 1) * 2.54 + 2.54)
            if sym not in defs:
                d = [f'(symbol "Ui:{sym}" (pin_names (offset 0.508)) (in_bom yes) (on_board yes)',
                     f'(property "Reference" "{ref.rstrip("0123456789")}" (at 0 {h + 2.54:.2f} 0) (effects (font (size 1.27 1.27))))',
                     f'(property "Value" {q(a["mpn"])} (at 0 {-h - 2.54:.2f} 0) (effects (font (size 1.27 1.27))))',
                     '(property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))',
                     '(property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))',
                     f'(symbol "{sym}_0_1" (rectangle (start -10.16 {-h:.2f}) (end 10.16 {h:.2f}) (stroke (width 0.254) (type default)) (fill (type background))))',
                     f'(symbol "{sym}_1_1"']
                for kk, num in enumerate(pins):
                    left = kk < split
                    cnt = split if left else len(pins) - split
                    li = kk if left else kk - split
                    d.append(f'(pin passive line (at {-12.7 if left else 12.7:.2f} {(cnt - 1) * 2.54 - li * 5.08:.2f} {0 if left else 180}) '
                             f'(length 2.54) (name {q(num)} (effects (font (size 1.016 1.016)))) (number {q(num)} (effects (font (size 1.016 1.016)))))')
                d.append("))")
                defs[sym] = "\n".join(d)
            x, y = 63.5 + (k_ % 16) * 101.6, 50.8 + (k_ // 16) * 63.5
            k_ += 1
            pref = ref + ins.get("ref_suffix", "")
            tag = ins.get("tag", "") + pref
            pin_inst = []
            for kk, num in enumerate(pins):
                left = kk < split
                cnt = split if left else len(pins) - split
                li = kk if left else kk - split
                px, py = (-12.7 if left else 12.7), (cnt - 1) * 2.54 - li * 5.08
                net = ins.get("net_prefix", "") + pin_net[(ref, num)]
                inst.append(f'(global_label {q(net)} (shape bidirectional) (at {x + px:.2f} {y - py:.2f} {180 if left else 0}) '
                            f'(effects (font (size 1.016 1.016)) (justify {"right" if left else "left"})) (uuid "{uid(project + "/" + tag + "/l/" + num)}"))')
                pin_inst.append(f'(pin {q(num)} (uuid "{uid(project + "/" + tag + "/p/" + num)}"))')
            sym_uuid = c["tstamp"] if not ins.get("ref_suffix") and not ins.get("tag") else uid(project + "/" + tag)
            inst.append(f'''(symbol (lib_id "Ui:{sym}") (at {x:.2f} {y:.2f} 0) (unit 1) (in_bom yes) (on_board yes) (dnp no) (uuid "{sym_uuid}")
 (property "Reference" {q(pref)} (at {x:.2f} {y - h - 3.81:.2f} 0) (effects (font (size 1.27 1.27))))
 (property "Value" {q(a["mpn"])} (at {x:.2f} {y + h + 3.81:.2f} 0) (effects (font (size 1.016 1.016))))
 (property "Footprint" {q(a["footprint"])} (at {x:.2f} {y:.2f} 0) (effects (font (size 1.27 1.27)) hide))
 (property "Datasheet" "" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.27 1.27)) hide))
 (property "MPN" {q(a["mpn"])} (at {x:.2f} {y:.2f} 0) (effects (font (size 1.27 1.27)) hide))
 (property "SourceInstance" {q(c["path"])} (at {x:.2f} {y:.2f} 0) (effects (font (size 1.27 1.27)) hide))
 {" ".join(pin_inst)}
 (instances (project {q(project)} (path "/{root}" (reference {q(pref)}) (unit 1)))))''')
    s = f'''(kicad_sch (version 20231120) (generator "temper_ui") (uuid "{root}") (paper "User" 1700 1000)
 (title_block (title {q(title)}) (rev "L1") (company "Temper")
  (comment 1 "Generated by layout/schematic.py from frozen/default.net; the design source is elec/src (atopile)"))
 (lib_symbols {" ".join(defs.values())})
 {" ".join(inst)}
 (sheet_instances (path "/" (page "1"))))
'''
    ids = re.findall(r'uuid "([^"]+)"', s)
    if len(ids) != len(set(ids)):
        raise SystemExit("duplicate uuid")
    return s


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "panel":
        inst = json.loads(Path(sys.argv[2]).read_text())
        out = UNIT / "panel/panel.kicad_sch"
        out.write_text(sheet("panel", inst, "Temper UI board + 2 sensor tabs, JLC panel - netlist rendering for parity"))
        print(out)
        return
    for name, title in (("ui", "Temper UI board - netlist rendering for layout parity"),
                        ("tab", "Temper sensor tab - netlist rendering for layout parity")):
        (UNIT / "pcb" / f"{name}.kicad_sch").write_text(sheet(name, [{"board": name}], title))
    print("pcb/ui.kicad_sch pcb/tab.kicad_sch")


if __name__ == "__main__":
    main()
