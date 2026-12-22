"""JLCPCB's assembly files from the board. KiCad's Python. argv: box.kicad_pcb bom.csv jlc-lands.json turns.json outdir"""
import csv, json, math, os, sys, pcbnew
board, bom, lands, turns, out = sys.argv[1:]
b = pcbnew.LoadBoard(board); lands = json.load(open(lands)); turns = json.load(open(turns)); mpn, rows, seen = {}, [], set()
with open(os.path.join(out, "bom-jlcpcb.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
    for r in csv.DictReader(open(bom)):
        refs = r["References"].split(); mpn.update((x, r["MPN"]) for x in refs); w.writerow([r["MPN"], ",".join(refs), r["Footprint"].split(":")[1], lands[r["MPN"]]["lcsc"]])
with open(os.path.join(out, "cpl-jlcpcb.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
    for p in sorted(b.GetFootprints(), key=lambda p: p.GetReference()):
        ref = p.GetReference()
        if ref not in mpn: assert ref[0] == "H", ref; continue
        a, mx, my = turns[mpn[ref]]; t = math.radians(p.GetOrientationDegrees() - a)
        x, y = p.GetPosition().x / 1e6 + mx * math.cos(t) + my * math.sin(t), p.GetPosition().y / 1e6 - mx * math.sin(t) + my * math.cos(t)
        w.writerow([ref, f"{x:.4f}mm", f"{-y:.4f}mm", "Top", f"{(p.GetOrientationDegrees() - a) % 360:g}"]); seen.add(ref)
assert seen == set(mpn), set(mpn) ^ seen
print(len(seen), "parts placed,", len(turns), "BOM lines")
