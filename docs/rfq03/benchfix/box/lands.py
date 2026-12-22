"""Every footprint against JLCPCB's own land record, pad by pad. Usage: python3 -I lands.py bom.csv jlc-lands.json footprint-dir [rotations.json]
Fits the pads by number over four rotations. Fails on a missing record, a missing pad number, more than
0.30 mm RMS centre error, or a hole smaller than JLC's by more than 0.1 mm."""
import csv, json, math, os, re, sys

here = os.path.dirname(os.path.abspath(sys.argv[1]))
rec = json.load(open(sys.argv[2]))
STOCK = sys.argv[3]
ALIAS = {"LED": {"1": "2", "2": "1"}}  # JLC numbers these LEDs anode first; ours is cathode first


def pads(fp):
    lib, name = fp.split(":")
    path = os.path.join(here if lib == "temper_box" else STOCK, lib + ".pretty", name + ".kicad_mod")
    out = []
    for b in re.split(r'\n?\s*\(pad ', open(path).read())[1:]:
        num = re.match(r'"([^"]*)"', b)[1]
        x, y = map(float, re.search(r'\(at ([-\d.]+) ([-\d.]+)', b).groups())
        d = re.search(r'\(drill (?:oval )?([\d.]+)', b)
        if num:
            out.append((num, x, y, float(d[1]) if d else 0.0))
    return out


bad, rot = 0, {}
for r in csv.DictReader(open(sys.argv[1])):
    m = r["MPN"]
    if m not in rec:
        bad += 1; print("FAIL no JLC record", m); continue
    j = {}
    for num, x, y, w, h, hole, _ in rec[m]["pads"]:
        if num:
            j.setdefault(num, []).append((x, y, hole))
    alias = ALIAS.get(r["References"].rstrip("0123456789").split(" ")[0].rstrip("0123456789"), {})
    k = [(alias.get(n, n), x, y, d) for n, x, y, d in pads(r["Footprint"])]
    miss = [n for n, *_ in k if n not in j]
    if miss or len({n for n, *_ in k}) != len(j):
        bad += 1; print("FAIL pad numbers", m, "ours", sorted({n for n, *_ in k}), "JLC", sorted(j)); continue
    best = None
    for a in (0, 90, 180, 270):
        c, s = round(math.cos(math.radians(a))), round(math.sin(math.radians(a)))
        q = [(x * c + y * s, -x * s + y * c, *min(j[n], key=lambda p: 0)) for n, x, y, d in k]
        mx = sum(u - p for u, v, p, w, h in q) / len(q); my = sum(v - w for u, v, p, w, h in q) / len(q)
        e = math.sqrt(sum((u - p - mx) ** 2 + (v - w - my) ** 2 for u, v, p, w, h in q) / len(q))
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
