"""Schematic text of R2, from R1's. Plain text work, no KiCad needed; called by edit.py. After power-s59/schematic.py."""
import re, uuid

ROOT = "8abc35cd-b10b-596d-a0d5-db8e35e9b0ef"
uid = lambda t: str(uuid.uuid5(uuid.UUID(ROOT), "R2 " + t))
FONT = "(effects (font (size 1.27 1.27)))"
SMALL = "(effects (font (size 1.016 1.016)))"
HIDE = "(effects (font (size 1.27 1.27)) hide)"
prop = lambda k, v, x, y, f: f'(property "{k}" "{v}" (at {x:.2f} {y:.2f} 0) {f})'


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


def offset(n, i):
    """Pin i of n: odd ones down the left, even ones down the right, as the rest of the library does. Symbol axes: y up."""
    return (12.70 if i % 2 else -12.70), 5.08 * ((n + 1) // 2 - 1) / 2 - 5.08 * (i // 2)


half = lambda n: 2.54 * ((n + 1) // 2) + 2.54


def lib_symbol(q):
    n, r = len(q["pins"]), q["ref"]
    h = half(n)
    pins = "\n".join(f'(pin passive line (at {x:.2f} {y:.2f} {180 if x > 0 else 0}) (length 2.54) (name "{name}" {SMALL}) (number "{num}" {SMALL}))'
                     for i, (num, name, _) in enumerate(q["pins"]) for x, y in [offset(n, i)])
    return (f'(symbol "Ctl:Part_{r}" (pin_names (offset 0.508)) (in_bom {"yes" if q["bom"] else "no"}) (on_board yes)\n'
            + "\n".join((prop("Reference", "".join(c for c in r if c.isalpha()), 0, h + 2.54, FONT), prop("Value", q["value"], 0, -h - 2.54, FONT), prop("Footprint", "", 0, 0, HIDE), prop("Datasheet", "", 0, 0, HIDE)))
            + f'\n(symbol "Part_{r}_0_1" (rectangle (start -10.16 {-h:.2f}) (end 10.16 {h:.2f}) (stroke (width 0.254) (type default)) (fill (type background))))\n(symbol "Part_{r}_1_1"\n{pins}\n))')


def instance(q, x, y):
    n, r, o = len(q["pins"]), q["ref"], []
    for i, (num, _, net) in enumerate(q["pins"]):
        dx, dy = offset(n, i)
        if net: o.append(f'(global_label "{net}" (shape bidirectional) (at {x + dx:.2f} {y - dy:.2f} {0 if dx > 0 else 180}) (effects (font (size 1.016 1.016)) (justify {"left" if dx > 0 else "right"})) (uuid "{uid(r + num + "label")}"))')
        else: o.append(f'(no_connect (at {x + dx:.2f} {y - dy:.2f}) (uuid "{uid(r + num + "nc")}"))')
    h = half(n)
    o.append(f'(symbol (lib_id "Ctl:Part_{r}") (at {x:.2f} {y:.2f} 0) (unit 1) (in_bom {"yes" if q["bom"] else "no"}) (on_board yes) (dnp no) (uuid "{uid(r)}")\n '
             + "\n ".join((prop("Reference", r, x, y - h - 2.54, FONT), prop("Value", q["value"], x, y + h + 2.54, SMALL), prop("Footprint", q["fp"], x, y, HIDE), prop("Datasheet", "", x, y, HIDE), prop("MPN", q["value"], x, y, HIDE), prop("SourceInstance", q["what"], x, y, HIDE)))
             + "\n " + " ".join(f'(pin "{num}" (uuid "{uid(r + num)}"))' for num, *_ in q["pins"])
             + f'\n (instances (project "controller" (path "/{ROOT}" (reference "{r}") (unit 1)))))')
    return " ".join(o)


def schematic(s, drop, renet, revalue, new):
    """drop: refs to take out. renet: {(ref, pin number): net}. revalue: {ref: part number}. new: parts. Returns the new text."""
    top = spans(s, s.index("(") + 1, s.rindex(")"))
    items = [s[a:b] for a, b in top]
    libs = next(i for i in items if i.startswith("(lib_symbols"))
    where, keep = {}, []
    name = lambda t: re.match(r'\(symbol "Ctl:Part_([^"]+)"', t)[1]
    for a, b in spans(libs, len("(lib_symbols"), len(libs) - 1):
        t = libs[a:b]
        where[name(t)] = {n: (float(x), -float(y)) for x, y, n in re.findall(r'\(pin \w+ \w+ \(at ([-\d.]+) ([-\d.]+) \d+\).*?\(number "([^"]+)"', t, re.S)}
        if name(t) in revalue: t = re.sub(r'\(property "Value" "[^"]*"', f'(property "Value" "{revalue[name(t)]}"', t, count=1)
        if name(t) not in drop: keep.append(t)
    key = lambda x, y: (round(float(x), 2), round(float(y), 2))
    refof = lambda i: re.search(r'"Reference" "([^"]+)"', i)[1]
    at, gone, done = {}, set(), set()
    for i in items:
        if not i.startswith("(symbol"): continue
        ref = refof(i)
        x, y = map(float, re.search(r"\(at ([-\d.]+) ([-\d.]+) 0\)", i).groups())
        for n, (dx, dy) in where[ref].items():
            if ref in drop: gone.add(key(x + dx, y + dy))
            if (ref, n) in renet: at[key(x + dx, y + dy)] = (ref, n)
    out = []
    for i in items:
        if i.startswith("(symbol"):
            ref = refof(i)
            if ref in drop: done.add(ref); continue
            if ref in revalue:
                done.add(("value", ref))
                for k in ("Value", "MPN"): i, n = re.subn(rf'\(property "{k}" "[^"]*"', f'(property "{k}" "{revalue[ref]}"', i); assert n == 1, (ref, k)
        elif i.startswith(("(global_label", "(no_connect")):
            k = key(*re.search(r"\(at ([-\d.]+) ([-\d.]+)", i).groups())
            if k in gone: continue
            if k in at: done.add(at[k]); i = re.sub(r'^\(global_label "[^"]+"', f'(global_label "{renet[at[k]]}"', i)
        out.append(i)
    want = set(drop) | set(renet) | {("value", r) for r in revalue}
    assert done == want, want - done
    out[out.index(libs)] = "(lib_symbols " + " ".join(keep + [lib_symbol(q) for q in new]) + ")"
    y, row, spot = 1422.4, 0, []
    for k, q in enumerate(new):                                                                  # rows of fifteen under the old sheet's last row
        if k and k % 15 == 0: y += 2 * row + 20.32; row = 0
        spot.append((k % 15, y)); row = max(row, half(len(q["pins"])))
    tail = next(k for k, i in enumerate(out) if i.startswith("(sheet_instances"))
    out[tail:tail] = [instance(q, 63.5 + 101.6 * c, 2.54 * round((yy + 20.32) / 2.54)) for q, (c, yy) in zip(new, spot)]
    return s[:top[0][0]] + "\n".join(out) + "\n)\n"
