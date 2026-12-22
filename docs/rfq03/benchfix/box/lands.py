"""Every footprint against JLCPCB's own land record, pad by pad. Usage: python3 -I lands.py bom.csv jlc-lands.json footprint-dir [rotations.json]
Fits the pads by number, and locating pegs by position, over four rotations. Fails on a missing record, a missing pad
number, pegs on one side only, more than 0.30 mm RMS centre error, a peg more than 0.30 mm from its hole, or a hole
smaller than JLC's by more than 0.1 mm."""
# JLC numbers this 2-way part from the other end than KiCad does. The pegs only fit one way, so they decide its rotation.
# Molex's own drawing was not reachable: wire the plug by the board's + and GND marks, not by cavity number.
SWAP = {"0430450212": {"1": "2", "2": "1"}}
import csv, json, math, os, re, sys

here = os.path.dirname(os.path.abspath(sys.argv[1]))
rec = json.load(open(sys.argv[2]))
STOCK = sys.argv[3]


def pads(fp):
    lib, name = fp.split(":")
    path = os.path.join(here if lib == "temper_box" else STOCK, lib + ".pretty", name + ".kicad_mod")
    out = []
    for b in re.split(r'\n?\s*\(pad ', open(path).read())[1:]:
        num = re.match(r'"([^"]*)"', b)[1]
        x, y = map(float, re.search(r'\(at ([-\d.]+) ([-\d.]+)', b).groups())
        d = re.search(r'\(drill (?:oval )?([\d.]+)', b)
        if num or "np_thru_hole" in b[:40]:
            out.append((num, x, y, float(d[1]) if d else 0.0))
    return out


bad, rot = 0, {}
for r in csv.DictReader(open(sys.argv[1])):
    m = r["MPN"]
    if m not in rec:
        bad += 1; print("FAIL no JLC record", m); continue
    j = {}
    for num, x, y, w, h, hole, _ in rec[m]["pads"]:
        j.setdefault(SWAP.get(m, {}).get(num, num), []).append((x, y, hole))
    k = [(n, x, y, d) for n, x, y, d in pads(r["Footprint"])]
    miss = [n for n, *_ in k if n not in j]
    if miss or len({n for n, *_ in k}) != len(j):
        bad += 1; print("FAIL pad numbers", m, "ours", sorted({n for n, *_ in k}), "JLC", sorted(j)); continue
    best = None
    for a in (0, 90, 180, 270):
        c, s = round(math.cos(math.radians(a))), round(math.sin(math.radians(a)))
        turn = lambda x, y: (x * c + y * s, -x * s + y * c)
        q = [(*turn(x, y), *min(j[n], key=lambda p: 0)) for n, x, y, d in k if n]
        mx = sum(u - p for u, v, p, w, h in q) / len(q); my = sum(v - w for u, v, p, w, h in q) / len(q)
        e = math.sqrt(sum((u - p - mx) ** 2 + (v - w - my) ** 2 for u, v, p, w, h in q) / len(q))
        for n, x, y, d in k:  # a peg must meet its own hole
            if not n:
                u, v = turn(x, y); near = min(math.hypot(u - p[0] - mx, v - p[1] - my) for p in j[""])
                e = max(e, near)
        if best is None or e < best[0] - 1e-6:
            best = (e, a, mx, my)
    small = [n for n, x, y, d in k if d and d < min(j[n])[2] - 0.1]
    ok = best[0] <= 0.30 and not small
    bad += not ok
    rot[m] = [best[1], round(best[2], 4), round(best[3], 4)]  # turn, and JLC's origin in our turned frame
    print(f"{'PASS' if ok else 'FAIL'} {best[0]:.3f} mm rot {best[1]:3d} {m} {rec[m]['lcsc']} {rec[m]['title']}{' small holes ' + str(small) if small else ''}")
if len(sys.argv) > 4:
    json.dump(rot, open(sys.argv[4], "w"), indent=0, sort_keys=True)
print(f"{bad} footprint(s) differ from JLC")
sys.exit(bool(bad))
