#!/usr/bin/env python3
"""wiring.png from wiring.csv: which wire goes where. ~/.local/share/temper/cadenv/bin/python wiring.py"""
import csv, os, re, sys
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import sensor as S
rows = list(csv.DictReader(open(HERE + "/wiring.csv"))); thin = S.wire()[2]; ohm = thin * .0975
def ends(w): return {int(a): b for a, b in re.findall(r"(\d)=([AB])", w["far_end"])}
if __name__ == "__main__":
    f, a = plt.subplots(figsize=(15, 9)); a.set_xlim(0, 150); a.set_ylim(0, 90); a.axis("off"); F = dict(fontsize=11, va="center")
    a.text(2, 87, "Sensor S1: wires", fontsize=16, weight="bold", va="center"); a.text(2, 83, f"left: in the tip, under the cap. Thin wire: constantan 0.08, {thin:.0f} mm, {ohm:.1f} ohm each. Right of the splice: copper 28 AWG in PTFE", **F)
    for w, y, what, two in zip(rows, (62, 36, 12), ("Pt100\n100 ohm at 0 C", "Pt1000\n1000 ohm at 0 C", "rim bead\n100 kohm at 25 C"), (0, 1, 1)):
        e = ends(w); n = len(e); ys = {p: y + 7.5 - 5 * (p - 1) for p in e}; A = [ys[p] for p in e if e[p] == "A"]; B = [ys[p] for p in e if e[p] == "B"]; ya, yb = sum(A) / len(A), sum(B) / len(B)
        a.add_patch(plt.Rectangle((22, min(ya, yb) - 1), 5, abs(ya - yb) + 2, fc="#f4e3b0" if w["ref"] != "J12" else "#444", ec="k")); a.text(3, (ya + yb) / 2, what, weight="bold", **F)
        bead = w["ref"] == "J12"
        for p, yy in ys.items():
            end = ya if e[p] == "A" else yb; c = "#b03a2e" if e[p] == "A" else "#1f5f99"; x0 = 27
            if bead: a.plot([x0, 108], [yy, yy], c=c, lw=2)
            elif two: a.plot([x0, 60], [end, end], c=c, lw=1); a.plot([60, 66, 108], [end, yy, yy], c=c, lw=2)
            else: a.plot([x0, 33, 108], [end, yy, yy], c=c, lw=1); a.plot([63, 108], [yy, yy], c=c, lw=2)
            if not (two and not bead and p in (2, 4)): a.plot([63 if not two else 60], [yy if not two or bead else end], "ks", ms=7) if not bead else a.plot([60], [yy], "ks", ms=7)
            net = dict(x.split("=") for x in w["nets"].split())[str(p)]; a.add_patch(plt.Rectangle((108, yy - 1.8), 5, 3.6, fc="white", ec="k")); a.text(110.5, yy, p, ha="center", **F); a.text(115, yy, net, **F)
        if n == 4: a.text(84, ys[1] + 2.2, "1 twisted with 4, 2 with 3", ha="center", fontsize=9)
        a.text(108, max(ys.values()) + 5.2, f"{w['ref']}, plug {w['mate']}, label: {w['label']}", weight="bold", color="#a00" if w["ref"] == "J9" else "k", **F)
    a.text(60, 77.5, "splices, crimped\nor common solder", ha="center", fontsize=9); a.text(30, 74, "crimp tubes\n0.6 / 0.4", ha="center", fontsize=9)
    a.text(2, 2.2, f"The two plugs differ: J9 is 2.0 mm pitch with 5 ways, the last one empty, and does not fit J3. Two thin wires in series make the Pt1000 read {2 * ohm / 3.85:.1f} C high, always: the software takes off the figure measured in ice.", fontsize=10, va="center")
    f.savefig(HERE + "/wiring.png", dpi=100, bbox_inches="tight")
