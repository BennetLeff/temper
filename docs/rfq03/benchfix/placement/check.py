"""Each placement against JLCPCB's own land record, on the board's real pads. argv: pads.json bom.csv cpl.csv jlc-lands.json
JLC's pads are turned by the CPL angle and set at the CPL point, then compared pad number by pad number.
Fails if another right angle fits better, a pad is out by more than 0.35 mm RMS, the centre is out by more than 0.15 mm,
or the pad numbers differ. Parts without a record are listed and must be exactly those in NONE."""
import csv, json, math, sys
pads, rec = json.load(open(sys.argv[1])), json.load(open(sys.argv[4]))
cpl = {r["Designator"]: r for r in csv.DictReader(open(sys.argv[3]))}
part = {d: r for r in csv.DictReader(open(sys.argv[2])) for d in r["Designator"].split(",")}
assert set(part) == set(cpl), "BOM and CPL name different parts"
# WSK2512 shunt: JLC names the two sense pads the other way round. Copper positions are the same.
SWAP = {"C4248455": {"2": "3", "3": "2"}}
# Its pads also reach less far out than Vishay's drawing, which ours follow (../lands, R5 rows), so their centres sit 0.4 to 0.6 mm apart.
LIMIT = {"C4248455": 0.60}
NONE = {"T1", "U1", "U2", "U41", "U42", "R51", "R52", "R55", "R56", "R159"}


def group(v):
    g = {}
    for n, x, y in v: g.setdefault(n, []).append((x, y))
    return {n: (sum(x for x, _ in q) / len(q), sum(y for _, y in q) / len(q)) for n, q in g.items()}


bad, none, n = 0, set(), 0
for d, r in sorted(part.items()):
    c = r["LCSC Part #"]
    if c not in rec: none.add(d); continue
    n += 1; m = SWAP.get(c, {}); j = group([[m.get(a, a), x, y] for a, x, y in rec[c]["pads"]]); k = group(pads[d]); p = cpl[d]
    X, Y, R = float(p["Mid X"][:-2]), float(p["Mid Y"][:-2]), float(p["Rotation"]) % 360
    if set(j) != set(k): bad += 1; print("FAIL", d, "pad numbers", sorted(k), sorted(j)); continue
    fit = {}
    for a in (0, 90, 180, 270):
        s, t = math.sin(math.radians(a)), math.cos(math.radians(a))
        q = [(k[i][0] - x * t + y * s, k[i][1] - x * s - y * t) for i, (x, y) in j.items()]
        mx, my = sum(u for u, _ in q) / len(q), sum(v for _, v in q) / len(q)
        fit[a] = math.sqrt(sum((u - mx) ** 2 + (v - my) ** 2 for u, v in q) / len(q)), math.hypot(mx - X, my - Y)
    e, off = fit.get(R, (99, 99))
    if e > min(f for f, _ in fit.values()) + 1e-3 or e > LIMIT.get(c, 0.35) or off > 0.15:
        bad += 1; print(f"FAIL {d} {r['Comment']} at {R:g}: {e:.2f} mm out, centre {off:.2f} mm out, best angle {min(fit, key=lambda a: fit[a][0])}")
if none != NONE: bad += 1; print("FAIL parts without a record changed:", sorted(none ^ NONE))
print(f"{'FAIL' if bad else 'PASS'} {n} placements compared, {bad} wrong, {len(none)} without a JLC record: {' '.join(sorted(none))}")
sys.exit(bool(bad))
