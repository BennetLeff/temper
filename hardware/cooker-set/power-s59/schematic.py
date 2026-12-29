"""Schematic and design-rule text of s59, from s58's. Plain text work, no KiCad needed; called by edit.py."""
import re, uuid

ROOT = "333dfbd3-34f7-529a-9e72-7310ff2d001b"
uid = lambda t: str(uuid.uuid5(uuid.UUID(ROOT), "s59 " + t))
FONT = "(effects (font (size 1.27 1.27)))"
HIDE = "(effects (font (size 1.27 1.27)) hide)"


def spans(s, start, end):
    """(start, stop) of every bracketed item directly inside s[start:end]."""
    out, d, q, i = [], 0, False, start
    while i < end:
        c = s[i]
        if q:
            if c == "\\": i += 1
            elif c == '"': q = False
        elif c == '"': q = True
        elif c == "(":
            if d == 0: a = i
            d += 1
        elif c == ")":
            d -= 1
            if d == 0: out.append((a, i + 1))
        i += 1
    return out


def lib_symbol(name, letter, value, pins, prefix=""):
    """pins: [(number, name)], odd ones on the left, even ones on the right, as the rest of the library does."""
    rows = (len(pins) + 1) // 2
    h = 2.54 * rows + 2.54
    p = []
    for i, (n, t) in enumerate(pins):
        y, right = 2.54 * (rows - 1) - 5.08 * (i // 2), i % 2
        p.append(f'(pin passive line (at {15.24 if right else -15.24:.4f} {y:.4f} {180 if right else 0}) (length 2.54) (name "{t}" (effects (font (size 1.016 1.016)))) (number "{n}" (effects (font (size 1.016 1.016)))))')
    props = "\n".join(f'(property "{k}" "{v}" (at 0 {y:.4f} 0) {f})' for k, v, y, f in
                      (("Reference", letter, h + 2.54, FONT), ("Value", value, -h - 2.54, FONT), ("Footprint", "", 0, HIDE), ("Datasheet", "", 0, HIDE)))
    return (f'(symbol "{prefix}{name}" (pin_names (offset 0.508)) (in_bom yes) (on_board yes)\n{props}\n'
            f'(symbol "{name}_0_1" (rectangle (start -12.7 {-h:.4f}) (end 12.7 {h:.4f}) (stroke (width 0.254) (type default)) (fill (type background))))\n'
            f'(symbol "{name}_1_1"\n' + "\n".join(p) + "\n))")


def offset(rows, i):
    return (15.24 if i % 2 else -15.24), -(2.54 * (rows - 1) - 5.08 * (i // 2))


def instance(part, x, y):
    """part: ref, value, footprint, dnp, pins [(number, name, net)]"""
    ref, rows, o = part["ref"], (len(part["pins"]) + 1) // 2, []
    for i, (n, _, net) in enumerate(part["pins"]):
        dx, dy = offset(rows, i)
        if net:
            o.append(f'(global_label "{net}" (shape bidirectional) (at {x + dx:.4f} {y + dy:.4f} {0 if i % 2 else 180}) (effects (font (size 1.016 1.016)) (justify left)) (uuid "{uid(ref + n + "label")}"))')
        else:
            o.append(f'(no_connect (at {x + dx:.4f} {y + dy:.4f}) (uuid "{uid(ref + n + "nc")}"))')
    h = 2.54 * rows + 2.54
    o.append(f'(symbol (lib_id "Native21:Part_{ref}") (at {x:.4f} {y:.4f} 0) (unit 1)\n (in_bom {"yes" if part["bom"] and not part["dnp"] else "no"}) (on_board yes) (dnp {"yes" if part["dnp"] else "no"}) (uuid "{uid(ref)}")\n'
             f' (property "Reference" "{ref}" (at {x:.4f} {y - h - 2.54:.4f} 0) {FONT})\n (property "Value" "{part["value"]}" (at {x:.4f} {y + h + 2.54:.4f} 0) {FONT})\n'
             f' (property "Footprint" "{part["fp"]}" (at {x:.4f} {y:.4f} 0) {HIDE})\n (property "Datasheet" "" (at {x:.4f} {y:.4f} 0) {HIDE})\n '
             + " ".join(f'(pin "{n}" (uuid "{uid(ref + n)}"))' for n, *_ in part["pins"])
             + f'\n (instances (project "section" (path "/{ROOT}" (reference "{ref}") (unit 1)))))')
    return " ".join(o)


def schematic(s, lib, drop, renet, new):
    """drop: refs to remove. renet: {(ref, pin number): net}. new: list of parts. Returns the new schematic and symbol library."""
    top = spans(s, s.index("(") + 1, s.rindex(")"))
    items = [s[a:b] for a, b in top]
    libs = next(i for i in items if i.startswith("(lib_symbols"))
    where = {}   # library symbol -> {pin number: (dx, dy)}
    for a, b in spans(libs, len("(lib_symbols"), len(libs) - 1):
        t = libs[a:b]
        where[re.match(r'\(symbol "Native21:([^"]+)"', t)[1]] = {n: (float(x), -float(y)) for x, y, n in re.findall(r'\(pin \w+ \w+ \(at ([-\d.]+) ([-\d.]+) \d+\).*?\(number "([^"]+)"', t, re.S)}
    key = lambda x, y: (round(float(x), 2), round(float(y), 2))
    at, gone, done = {}, set(), set()
    for i in items:
        if not i.startswith("(symbol"): continue
        ref = re.search(r'"Reference" "([^"]+)"', i)[1]
        x, y = map(float, re.search(r"\(at ([-\d.]+) ([-\d.]+) 0\)", i).groups())
        for n, (dx, dy) in where[re.search(r'lib_id "Native21:([^"]+)"', i)[1]].items():
            k = key(x + dx, y + dy)
            if ref in drop: gone.add(k)
            if (ref, n) in renet: at[k] = (ref, n)
    out = []
    for i in items:
        if i.startswith("(symbol") and re.search(r'"Reference" "([^"]+)"', i)[1] in drop: done.add(re.search(r'"Reference" "([^"]+)"', i)[1]); continue
        if i.startswith("(global_label") or i.startswith("(no_connect"):
            k = key(*re.search(r"\(at ([-\d.]+) ([-\d.]+)", i).groups())
            if k in gone: continue
            if k in at:
                done.add(at[k]); i = re.sub(r'^\(global_label "[^"]+"', f'(global_label "{renet[at[k]]}"', i)
        out.append(i)
    assert done == set(drop) | set(renet), (set(drop) | set(renet)) - done
    defs = [(p["ref"], "".join(c for c in p["ref"] if c.isalpha()), p["value"], [(n, t) for n, t, _ in p["pins"]]) for p in new]
    ix = out.index(libs)
    out[ix] = libs[:-1] + " " + " ".join(lib_symbol("Part_" + r, l, v, q, "Native21:") for r, l, v, q in defs) + ")"
    tail = next(k for k, i in enumerate(out) if i.startswith("(sheet_instances")) if any(i.startswith("(sheet_instances") for i in out) else len(out)
    out[tail:tail] = [instance(p, 63.5 + 114.3 * (k % 18), 1422.4 + 35.56 * (k // 18)) for k, p in enumerate(new)]
    text = s[:top[0][0]] + "\n".join(out) + "\n)\n"
    lib = lib[:lib.rindex(")")] + "\n".join(lib_symbol("Part_" + r, l, v, q) for r, l, v, q in defs) + "\n)\n"
    return text, lib


def rules(t):
    """The s58 rules with the new nets. No distance is loosened: both ends of the coil keep every limit the old coil node had."""
    q = lambda side, n: f"{side}.NetName == '{n}'"
    FEED = ("ps_f", "ps_r", "tco_1", "tco_2", "k2_in")                                              # the 24 V supply's mains feed, piece by piece: full mains spacing between them
    # the resistors that changed nets keep their own 1.8 mm rule, inside the small areas edit.py draws at their new places
    for r, old, now in (("R22", "res_a", "coil_feed"), ("R23", "crbleed_2", "coil_out"), ("R24", "crbleed_2", "coil_ret")):
        m = re.search(r'\(rule "%s bounded.*?\n\n' % r, t, re.S)
        new = m[0].replace("'" + old + "'", "'" + now + "'"); assert new != m[0], r
        t = t.replace(m[0], new)
    for side in "AB":
        t = t.replace(q(side, "res_a"), q(side, "coil_out") + " || " + q(side, "coil_ret"))
        t = t.replace(" || " + q(side, "crbleed_2"), "")
        t = t.replace(q(side, "v24_raw"), q(side, "v24_raw") + " || " + q(side, "k1_coil"))         # the 24 V supply's own circuit
        t = t.replace(q(side, "l_filt") + " || " + q(side, "ldo_nr"), q(side, "l_filt") + " || " + "".join(q(side, n) + " || " for n in ("l_sw", "ss_mid", *FEED)) + q(side, "ldo_nr"))   # lists of every live net
        t = t.replace(q(side, "blw_l") + " || " + q(side, "blw_lr") + " || " + q(side, "bus_fault_hot"), q(side, "bus_fault_hot"))
        t = t.replace(q(side, "vbus_p"), q(side, "vbus_p") + "".join(" || " + q(side, n) for n in ("wall_s1", "wall_m", "wall_sense", "wall_gnd", "k2_12v", "k2_low")))
        t = t.replace(q(side, "pe") + " || " + q(side, "permit"), q(side, "pe") + " || " + q(side, "pe_f") + " || " + q(side, "permit"))
    t = t.replace("(A.NetName == 'pe')", "(A.NetName == 'pe' || A.NetName == 'pe_f')")
    t = t.replace(" || ((A.NetName == 'crbleed_2') && (B.NetName == 'crbleed_2'))", "")
    t = t.replace("((A.NetName == 'blw_l' || A.NetName == 'blw_lr') && (B.NetName == 'blw_l' || B.NetName == 'blw_lr'))", " || ".join(f"((A.NetName == '{n}') && (B.NetName == '{n}'))" for n in ("l_sw", "ss_mid", *FEED)))
    pair = lambda r: f"(A.memberOfFootprint('{r}') && B.memberOfFootprint('{r}'))"
    for old, now in (("C21", [f"C{n}" for n in (*range(201, 209), *range(211, 219))]), ("F2", ["F3"]), ("J11", ["K1"])):
        assert t.count(pair(old)) == 1, old
        t = t.replace(pair(old), " || ".join(map(pair, now)))
    for old in ("C22", "C23", "C151", "C152"): assert " || " + pair(old) in t, old; t = t.replace(" || " + pair(old), "")
    assert "blw" not in t and "res_a" not in t and "crbleed_2" not in t, re.findall(r".{60}(?:blw|res_a|crbleed_2).{40}", t)[:3]
    return t.rstrip() + """
(rule "Coil ends to each other: about 850 V peak"
  (condition "A.NetName == 'coil_out' && B.NetName == 'coil_ret'")
  (constraint clearance (min 8.0mm))
  (constraint creepage (min 8.0mm)))
"""
