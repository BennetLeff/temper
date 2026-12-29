"""KiCad python: filled bus_p and hv_ret copper of a board, on a grid -> copper.json.  copper.py BOARD PITCH_MM OUT"""
import json, sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); h = float(sys.argv[2]); X0, Y0, NX, NY = 0.0, 0.0, int(292 / h), int(116 / h); S = 4
cov = {}
for z in b.Zones():
    n = z.GetNetname()
    if n not in ("bus_p", "hv_ret") or z.GetIsRuleArea(): continue
    for l in z.GetLayerSet().Seq():
        a = z.GetFilledPolysList(l); lay = b.GetLayerName(l)
        for i in range(NX):
            for j in range(NY):
                k = sum(a.Collide(pcbnew.VECTOR2I_MM(X0 + (i + (p + .5) / S) * h, Y0 + (j + (q + .5) / S) * h)) for p in range(S) for q in range(S)) / S ** 2
                if k > .2: cov[f"{n}|{lay}|{i}|{j}"] = k
via = {}
P = lambda v: (int(v.x / 1e6 / h), int(v.y / 1e6 / h))
for t in b.GetTracks():
    if t.Type() == pcbnew.PCB_VIA_T and t.GetNetname() in ("bus_p", "hv_ret"): k = f"{t.GetNetname()}|{P(t.GetPosition())[0]}|{P(t.GetPosition())[1]}"; via[k] = via.get(k, 0) + 1
for f in b.GetFootprints():
    for p in f.Pads():
        if p.GetNetname() in ("bus_p", "hv_ret") and p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH: k = f"{p.GetNetname()}|{P(p.GetPosition())[0]}|{P(p.GetPosition())[1]}"; via[k] = via.get(k, 0) + 1
pads = {}
for r, n in (("C5", "12"), ("C5", "34"), ("C6", "12"), ("C6", "34"), ("Q2", "2"), ("Q5", "2"), ("R5", "4")) + tuple((f"C{c}", s) for c in (38, 39, 40, 41) for s in "12"):
    pads[r + "." + n] = [P(p.GetPosition()) for p in b.FindFootprintByReference(r).Pads() if p.GetNumber() in n]
json.dump(dict(h=h, cov=cov, via=via, pads=pads), open(sys.argv[3], "w"))
print(len(cov), "cells", len(via), "vias")
