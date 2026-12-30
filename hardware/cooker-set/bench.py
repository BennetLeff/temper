"""Access points and limits used by firmware/components/power/BENCH-S57.md, read from the power board (s59).
Run with KiCad's Python. usage: bench.py section.kicad_pcb BENCH-S57.md [--break]"""
import re, sys
import pcbnew

board, doc = sys.argv[1:3]
text = open(doc).read()
if "--break" in sys.argv:
    text = text.replace("| C6.1 | bus_p |", "| C6.1 | hv_ret |", 1)
pads, val = {}, {}
for f in pcbnew.LoadBoard(board).GetFootprints():
    val[f.GetReference()] = f.GetValue()
    for p in f.Pads():
        if p.GetNumber():
            side = "through" if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH else ("bottom" if p.IsOnLayer(pcbnew.B_Cu) else "top")
            pads[f"{f.GetReference()}.{p.GetNumber()}"] = (p.GetNetname(), side)
rows = re.findall(r"^\| ([A-Z]+\d+\.\d+) \| ([\w.-]+) \| (top|bottom|through) \|", text, re.M)
assert len(rows) >= 40, len(rows)
bad = [f"{r}: document {n} {s}, board {pads.get(r)}" for r, n, s in rows if pads.get(r) != (n, s)]

# With J1.1, F1 and F4 or one of J3, J18, J19 empty, l_filt must have no source but the 66 k LINE_ZC chain and X / Y capacitors.
# A copper bar with both ends on one net (W1 to W31 of R3) is only thicker copper there; one between two nets still counts as a part.
bars = {k[:-2] for k, (n, _) in pads.items() if re.fullmatch(r"W\d+\.1", k) and pads[k[:-1] + "2"][0] == n}
on = lambda net: {k.split(".")[0] for k, (n, _) in pads.items() if n == net} - bars
if on("tco_l") != {"PS2", "K2"} or on("l_filt") != {"C2", "F4", "BR1", "C3", "R67", "L1"} or on("ac_l_in") != {"J1", "F1"}:
    bad.append("auxiliary feed: tco_l, l_filt or ac_l_in has other parts on it")


def r(ref):
    m = re.search(r"07(\d+)([RKM])(\d*)L", val[ref])
    return float(f"{m[1]}.{m[3] or 0}") * {"R": 1, "K": 1e3, "M": 1e6}[m[2]]


assert val["R5"] == "CSS2H-2512R-1L00F" and val["T1"] == "CST3015-200ED" and val["U5"].startswith("LM4050AEM3-2.5")
node, th = 2.5 * r("R33") / (r("R32") + r("R33")), 2.5 * r("R35") / (r("R34") + r("R35"))
per_a = 1e-3 * r("R32") / (r("R32") + r("R33"))      # ocp_node volts per amp through R5
ref = 3.3 * r("R44") / (r("R43") + r("R44")) - 1.65
got = {"ocp rest": node, "ocp threshold": th, "ocp mV per A": per_a * 1e3, "ocp trip A": (node - th) / per_a,
       "ocp low mV": 69.13 * per_a * 1e3, "ocp high mV": 114.57 * per_a * 1e3,
       "ct trip V": ref, "ct trip A": ref / r("R39") * 200, "ct low V": 67.36 * r("R39") / 200, "ct high V": 79.32 * r("R39") / 200,
       "ovp V": 2.5 * r("R37") / (r("R36") + r("R37")) * (4 * r("R26") + r("R30")) / r("R30")}
want = dict((k, float(v)) for k, v in re.findall(r"^\| ([a-z]+ [\w ]+?) \| ([\d.]+) \|", text, re.M))
for k, v in got.items():
    if k not in want or abs(want[k] - v) > 0.006 * v:
        bad.append(f"{k}: document {want.get(k)}, board {v:.4g}")
# EDGE-TEST.md: its points. TRIP-TEST.md: its points, its two empty capacitor places, and that T1 and R5 are in the coil's path
trip = open(doc.replace("BENCH-S57", "TRIP-TEST")).read()
more = re.findall(r"^\| ([A-Z]+\d+\.\d+) \| ([\w.-]+) \| (top|bottom|through) \|", trip, re.M)
edge = open(doc.replace("BENCH-S57", "EDGE-TEST")).read()
if "--break" in sys.argv: edge = edge.replace("| D9.1 | leg_b-off_l |", "| D9.1 | leg_a-off_l |", 1)
pulse = re.findall(r"^ *\| ([A-Z]+\d+\.\d+) \| ([\w.-]+) \| (top|bottom|through) \|", edge, re.M)
bad += [f"edge test, {q}: document {n} {s}, board {pads.get(q)}" for q, n, s in pulse if pads.get(q) != (n, s)] + ([] if len(pulse) == 20 else [f"edge test: {len(pulse)} points, not 20"])
bad += [f"trip test, {q}: document {n} {s}, board {pads.get(q)}" for q, n, s in more if pads.get(q) != (n, s)]
fp = {f.GetReference(): f for f in pcbnew.LoadBoard(board).GetFootprints()}
if len(more) != 7 or not (fp["C208"].IsDNP() and fp["C218"].IsDNP()) or {pads["T1.1"][0], pads["T1.2"][0]} != {"sw_a", "coil_feed"} \
        or {pads["R5.1"][0], pads["R5.4"][0]} != {"leg_ret", "hv_ret"} or {pads["Q3.3"][0], pads["Q6.3"][0]} != {"leg_ret"}:
    bad.append("trip test: the air coil's path is not as written")
print("\n".join(bad) or f"PASS bench method: {len(rows)} + {len(more)} + {len(pulse)} access points and {len(got)} limits match s59")
sys.exit(bool(bad))
