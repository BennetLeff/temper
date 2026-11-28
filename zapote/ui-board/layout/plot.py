#!/usr/bin/env python3
"""Plot a board's copper for review: per outer layer, pads, tracks, vias, outline, unconnected pairs.

    KIKIT_PY layout/plot.py dump pcb/ui.kicad_pcb OUT.json     (pcbnew: geometry to JSON)
    python3  layout/plot.py draw OUT.json OUT.png [x0 y0 x1 y1] (matplotlib)
"""
import json
import sys


def dump(pcb, out):
    import pcbnew
    b = pcbnew.LoadBoard(pcb)
    mm = pcbnew.ToMM
    d = {"pads": [], "tracks": [], "vias": [], "edges": [], "refs": []}
    for fp in b.GetFootprints():
        d["refs"].append([fp.GetReference(), mm(fp.GetPosition().x), mm(fp.GetPosition().y), "B" if fp.IsFlipped() else "F"])
        for p in fp.Pads():
            for L, nm in ((pcbnew.F_Cu, "F"), (pcbnew.B_Cu, "B")):
                if p.IsOnLayer(L):
                    sp = p.GetEffectivePolygon(L, pcbnew.ERROR_INSIDE)
                    for i in range(sp.OutlineCount()):
                        o = sp.Outline(i)
                        d["pads"].append([nm, p.GetNetname(), [[mm(o.CPoint(j).x), mm(o.CPoint(j).y)] for j in range(o.PointCount())]])
    for t in b.GetTracks():
        if t.Type() == pcbnew.PCB_VIA_T:
            d["vias"].append([mm(t.GetPosition().x), mm(t.GetPosition().y), t.GetNetname()])
        else:
            d["tracks"].append(["F" if t.GetLayer() == pcbnew.F_Cu else "B", mm(t.GetStart().x), mm(t.GetStart().y),
                                mm(t.GetEnd().x), mm(t.GetEnd().y), mm(t.GetWidth()), t.GetNetname()])
    for g in b.GetDrawings():
        if g.GetLayer() == pcbnew.Edge_Cuts:
            d["edges"].append([mm(g.GetStart().x), mm(g.GetStart().y), mm(g.GetEnd().x), mm(g.GetEnd().y)])
    json.dump(d, open(out, "w"))


def draw(js, png, win=None):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Polygon as MP, Circle
    d = json.load(open(js))
    fig, axs = plt.subplots(2, 1, figsize=(22, 22 if not win else 16))
    for ax, L in zip(axs, ("F", "B")):
        for e in d["edges"]:
            ax.plot([e[0], e[2]], [e[1], e[3]], "k-", lw=0.8)
        for lay, net, pts in d["pads"]:
            col = "#c33" if lay == L else "#ddd"
            ax.add_patch(MP(pts, closed=True, fc=col, ec="none", alpha=0.8 if lay == L else 0.5))
        for lay, x0, y0, x1, y1, w, net in d["tracks"]:
            if lay == L:
                ax.plot([x0, x1], [y0, y1], "-", color="#1060c0", lw=w * 8, solid_capstyle="round")
        for x, y, net in d["vias"]:
            ax.add_patch(Circle((x, y), 0.3, fc="#2a2", ec="k", lw=0.3))
        for r, x, y, s in d["refs"]:
            if s == L:
                ax.text(x, y, r, fontsize=6 if not win else 9, ha="center", va="center", color="k", clip_on=True)
        ax.set_aspect("equal")
        ax.invert_yaxis()
        ax.set_title(f"{L}.Cu (top view)")
        if win:
            ax.set_xlim(win[0], win[2])
            ax.set_ylim(win[3], win[1])
    fig.tight_layout()
    fig.savefig(png, dpi=110)


if __name__ == "__main__":
    if sys.argv[1] == "dump":
        dump(sys.argv[2], sys.argv[3])
    else:
        draw(sys.argv[2], sys.argv[3], [float(x) for x in sys.argv[4:8]] if len(sys.argv) > 4 else None)
