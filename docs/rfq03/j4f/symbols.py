"""Native-21 schematic I/O shared by both experimental copies."""

def append_sheet(s, lib, sch, rows, root, uid, insert, offset=0, pin_types=None):
    defs, items = [], []
    for idx, (ref, value, fp, pins, nets) in enumerate(rows, offset):
        assert len(nets) == len(pins)
        cx, cy = 76.2 + idx % 9 * 215.9, 1397 + idx // 9 * 76.2

        def fields(a, c, values):
            return "".join(
                f'(property "{k}" "{v}" (at {a:.4f} {c + dy:.4f} 0) (effects (font (size 1.27 1.27)){hide}))\n'
                for k, v, dy, hide in zip(  # noqa: B905 - KiCad embeds Python 3.9
                    ("Reference", "Value", "Footprint", "Datasheet"),
                    values,
                    (-15.24, 15.24, 0, 0),
                    ("", "", " hide", " hide"),
                )
            )

        sym = f'(symbol "Part_{ref}" (pin_names (offset 0.508)) (in_bom yes) (on_board yes)\n'
        sym += fields(0, 0, [ref.rstrip("0123456789"), value, "", ""])
        sym += f'(symbol "Part_{ref}_0_1" (rectangle (start -12.7 -12.7) (end 12.7 12.7) (stroke (width 0.254) (type default)) (fill (type background))))\n(symbol "Part_{ref}_1_1"\n'
        inst = f'(symbol (lib_id "Native21:Part_{ref}") (at {cx:.4f} {cy:.4f} 0) (unit 1) (in_bom yes) (on_board yes) (dnp no) (uuid "{uid(ref)}")\n'
        inst += fields(cx, cy, [ref, value, fp, ""])
        for j, pin in enumerate(pins):
            n = nets[j]
            half = (len(pins) + 1) // 2
            left = j < half
            dx = -15.24 if left else 15.24
            dy = (1.27 if half > 4 else 2.54) * ((half if left else len(pins) - half) - 1 - 2 * (j % half))
            typ = (
                "power_out" if pin=="OUT" else
                "passive"
                if ref[0] != "U" or pin in ("NC", "Cext", "RCext")
                else "power_in"
                if pin in ("IN", "VDD", "VCC", "GND")
                else "output"
                if pin in ("Y", "Q", "~{Q}", "~{RESET}")
                else "input"
            )
            if value in ("ISO7710DWR", "TLV3201AIDBVR"):
                if pin.startswith("NC"):
                    typ = "no_connect"
                elif pin.startswith(("VCC", "GND")):
                    typ = "power_in"
                else:
                    typ = "output" if pin == "OUT" else "input"
            if pin_types and ref in pin_types:
                typ = pin_types[ref][j]
            sym += f'(pin {typ} line (at {dx:.4f} {dy:.4f} {0 if left else 180}) (length 2.54) (name "{pin}" (effects (font (size 1.016 1.016)))) (number "{j + 1}" (effects (font (size 1.016 1.016)))))\n'
            inst += f'(pin "{j + 1}" (uuid "{uid(ref + "/pin/" + str(j))}"))'
            if n.startswith(("h_", "i_")) and n.endswith(("_nc", "_float", "_spent", "_nc_a")):
                items.append(f'(no_connect (at {cx + dx:.4f} {cy - dy:.4f}) (uuid "{uid(ref + "/nc/" + str(j))}"))')
                continue
            items.append(
                f'(global_label "{n}" (shape bidirectional) (at {cx + dx:.4f} {cy - dy:.4f} {180 if left else 0}) (effects (font (size 1.016 1.016)) (justify left)) (uuid "{uid(ref + "/net/" + str(j))}"))'
            )
        defs.append(sym + "))")
        items.append(
            inst + f'(instances (project "section" (path "/{root}" (reference "{ref}") (unit 1)))))'
        )
    addition = "\n".join(defs)
    lib.write_text(lib.read_text().rstrip()[:-1] + "\n" + addition + ")\n")
    s = insert(
        s,
        "(lib_symbols ",
        "(lib_symbols "
        + addition.replace('(symbol "Part_', '(symbol "Native21:Part_', 1).replace(
            '\n(symbol "Part_', '\n(symbol "Native21:Part_'
        )
        + "\n",
    )
    # Only top-level symbol names are qualified in embedded libraries.
    for ref, *_ in rows:
        for suffix in ["_0_1", "_1_1"]:
            s = s.replace(f'"Native21:Part_{ref}{suffix}"', f'"Part_{ref}{suffix}"')
    sch.write_text(insert(s, "(sheet_instances ", "\n".join(items) + "\n(sheet_instances "))
