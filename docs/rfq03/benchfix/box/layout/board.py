"""KiCad's Python: builds box.kicad_pcb. argv: build xml boxdir stockdir place.tsv out.kicad_pcb out.srj.json
                                       or: finish in.kicad_pcb relaxed.txt out.kicad_pcb"""
import json, math, sys, pcbnew
import xml.etree.ElementTree as ET
mm = pcbnew.FromMM
V = lambda x, y: pcbnew.VECTOR2I(mm(x), mm(y))
W, H = 180, 120
EDGE = [(42.6, 0), (42.6, 28), (55, 28), (55, 37.1), (73, 37.1), (73, 46), (88, 46), (88, 41), (180, 41)]  # centre of the gap between box and field side
HOLES = ((4, 20), (176, 4), (4, 96), (176, 116), (97, 9), (91, 111))
PADDING = 0.05  # the router is told copper is this much wider than it is, which buys spacing
GAP = 1.0  # each side of that line
FCu, BCu, G, P = pcbnew.F_Cu, pcbnew.B_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu
PLANE = {"GND", "3V3", "FIELD+", "FIELD-"}
WIDE = {"24V", "24V_IN", "24V_F", "RLY+", "RLY-", "BOARD_3V3", "FIELD_IN", "COIL_A+", "COIL_B+", "SINK_A", "SINK_B", "K3_CHAIN"}


def build(xml, boxdir, stock, placed, out, srj):
    b = pcbnew.NewBoard(out)
    b.SetCopperLayerCount(4)
    ds = b.GetDesignSettings()
    ds.SetBoardThickness(mm(1.6)); ds.m_TrackMinWidth = mm(0.15); ds.m_MinClearance = mm(0.15); ds.m_ViasMinSize = mm(0.5); ds.m_MinThroughDrill = mm(0.3)
    ds.m_CopperEdgeClearance = mm(0.4); ds.m_HoleToHoleMin = mm(0.25); ds.m_HoleClearance = mm(0.2)
    root = ET.parse(xml).getroot()
    netof, nets = {}, {}
    for n in root.iter("net"):
        ni = pcbnew.NETINFO_ITEM(b, n.get("name")); b.Add(ni); nets[n.get("name").lstrip("/")] = ni
        for p in n.findall("node"): netof[p.get("ref"), p.get("pin")] = ni
    where = {l.split("\t")[0]: list(map(float, l.split("\t")[1:])) for l in open(placed)}
    for c in root.iter("comp"):
        ref = c.get("ref"); lib, name = c.findtext("footprint").split(":")
        fp = pcbnew.FootprintLoad((boxdir if lib == "temper_box" else stock) + f"/{lib}.pretty", name)
        fp.SetFPID(pcbnew.LIB_ID(lib, name)); fp.SetReference(ref); fp.SetValue(c.findtext("value"))
        x, y, a = where[ref]; fp.SetPosition(V(x, y)); fp.SetOrientationDegrees(a)
        fp.SetPath(pcbnew.KIID_PATH("/" + c.findtext("tstamps")))
        for f in c.iter("field"):
            if f.get("name") == "MPN": fp.SetField("MPN", f.text or ""); [q.SetVisible(False) for q in fp.GetFields() if q.GetName() == "MPN"]
        for p in fp.Pads():
            if (ref, p.GetNumber()) in netof: p.SetNet(netof[ref, p.GetNumber()])
        b.Add(fp)
    for i, (x, y) in enumerate(HOLES):
        fp = pcbnew.FootprintLoad(stock + "/MountingHole.pretty", "MountingHole_3.2mm_M3"); fp.SetReference(f"H{i + 1}"); fp.SetPosition(V(x, y))
        fp.SetAttributes(pcbnew.FP_BOARD_ONLY | pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_EXCLUDE_FROM_POS_FILES); fp.Reference().SetVisible(False); b.Add(fp)
    r = pcbnew.PCB_SHAPE(b); r.SetShape(pcbnew.SHAPE_T_RECT); r.SetStart(V(0, 0)); r.SetEnd(V(W, H)); r.SetLayer(pcbnew.Edge_Cuts); r.SetWidth(mm(0.1)); b.Add(r)
    # each surface-mount pad on a plane net gets its own via close by
    pads = [(p, p.GetBoundingBox()) for f in b.GetFootprints() for p in f.Pads()]
    boxes = [(q.GetLeft() / 1e6, q.GetTop() / 1e6, q.GetRight() / 1e6, q.GetBottom() / 1e6, p.GetNetname(), p.GetDrillSizeX() > 0) for p, q in pads]
    vias, stubs, miss = [], [], []
    d2 = lambda x, y, t: math.hypot(max(t[0] - x, 0, x - t[2]), max(t[1] - y, 0, y - t[3]))
    def seg(ax, ay, bx, by, t):  # smallest distance from a segment to a box, sampled
        n = max(2, int(math.hypot(bx - ax, by - ay) / 0.05)); return min(d2(ax + (bx - ax) * i / n, ay + (by - ay) * i / n, t) for i in range(n + 1))
    for p, q in pads:
        nm = p.GetNetname()
        if nm.lstrip("/") not in PLANE or p.GetDrillSizeX() > 0: continue
        x, y = p.GetPosition().x / 1e6, p.GetPosition().y / 1e6; c = p.GetParentFootprint().GetPosition(); cx, cy = c.x / 1e6, c.y / 1e6
        hw, hh = q.GetWidth() / 2e6, q.GetHeight() / 2e6; best = None
        near = [o for o in boxes if d2(x, y, o) < 5]; vn = [o for o in vias if math.hypot(o[0] - x, o[1] - y) < 6]; sn = [o for o in stubs if math.hypot(o[0] - x, o[1] - y) < 9]
        cand = []
        for k in range(48):
            t = 2 * math.pi * k / 48
            for r in (0.7, 0.85, 1.0, 1.2, 1.4, 1.7, 2.0, 2.4, 2.8, 3.3):
                vx, vy = x + r * math.cos(t) + math.copysign(max(0, hw - 0.4), math.cos(t)) * abs(math.cos(t)), y + r * math.sin(t) + math.copysign(max(0, hh - 0.4), math.sin(t)) * abs(math.sin(t))
                vx, vy = round(vx * 20) / 20, round(vy * 20) / 20
                if not (0.8 < vx < W - 0.8 and 0.8 < vy < H - 0.8): continue
                cand.append((math.hypot(vx - x, vy - y) - 0.25 * ((vx - x) * (x - cx) + (vy - y) * (y - cy)) / (1 + math.hypot(x - cx, y - cy)), vx, vy))
        for s, vx, vy in sorted(set(cand)):  # nearest first, away from the part's body preferred
            if any(d2(vx, vy, o) < (0.5 if (o[4] != nm or not o[5]) else 0.55) for o in near): continue
            if any(math.hypot(vx - u, vy - w) < 0.85 for u, w, _ in vn): continue
            if any(o[4] != nm and seg(x, y, vx, vy, o) < 0.32 for o in near): continue
            if any(n != nm and min(math.hypot(x + (vx - x) * i / 20 - u, y + (vy - y) * i / 20 - w) for i in range(21)) < 0.65 for u, w, n in vn): continue
            if any(n != nm and any(math.hypot(ax + (bx - ax) * i / 20 - vx, ay + (by - ay) * i / 20 - vy) < 0.65 for i in range(21)) for ax, ay, bx, by, n in sn): continue
            best = (s, vx, vy); break
        if best is None: miss.append(p.GetParentFootprint().GetReference() + "." + p.GetNumber()); continue
        _, vx, vy = best; vias.append((vx, vy, nm)); stubs.append((x, y, vx, vy, nm))
        v = pcbnew.PCB_VIA(b); v.SetPosition(V(vx, vy)); v.SetWidth(mm(0.6)); v.SetDrill(mm(0.3)); v.SetNet(p.GetNet()); b.Add(v)
        t = pcbnew.PCB_TRACK(b); t.SetStart(p.GetPosition()); t.SetEnd(V(vx, vy)); t.SetWidth(mm(0.3 if min(hw, hh) > 0.2 else 0.25)); t.SetLayer(FCu); t.SetNet(p.GetNet()); b.Add(t)
    print(len(vias), "plane vias, pads without one:", miss)
    b.Save(out)
    # router input: two signal layers, planes excluded
    ob, con = [], {}
    LN = {True: ["top", "bottom"], False: ["top"]}
    for (x0, y0, x1, y1, nm, th) in boxes:
        if th and not nm: x0, y0, x1, y1 = x0 - 0.1, y0 - 0.1, x1 + 0.1, y1 + 0.1  # unplated holes need 0.2 mm
        ob.append(dict(type="rect", layers=LN[th], center=dict(x=(x0 + x1) / 2, y=(y0 + y1) / 2), width=x1 - x0, height=y1 - y0, connectedTo=[nm] if nm else []))
    for x, y, nm in vias: ob.append(dict(type="rect", layers=LN[True], center=dict(x=x, y=y), width=0.6, height=0.6, connectedTo=[nm]))
    for ax, ay, bx, by, nm in stubs:
        n = max(1, int(math.hypot(bx - ax, by - ay) / 0.3)); 
        for i in range(n + 1): ob.append(dict(type="rect", layers=["top"], center=dict(x=ax + (bx - ax) * i / n, y=ay + (by - ay) * i / n), width=0.3, height=0.3, connectedTo=[nm]))
    for f in b.GetFootprints():
        if f.GetReference()[0] == "H":
            c = f.GetPosition(); ob.append(dict(type="rect", layers=LN[True], center=dict(x=c.x / 1e6, y=c.y / 1e6), width=7.4, height=7.4, connectedTo=[]))
    for (ax, ay), (bx, by) in zip(EDGE, EDGE[1:]):
        ob.append(dict(type="rect", layers=LN[True], center=dict(x=(ax + bx) / 2, y=(ay + by) / 2), width=abs(bx - ax) + 1.2, height=abs(by - ay) + 1.2, connectedTo=[]))
    for (p, q) in pads:
        nm = p.GetNetname()
        if nm and not nm.startswith("unconnected") and nm.lstrip("/") not in PLANE:
            c = p.GetPosition(); pt = dict(x=c.x / 1e6, y=c.y / 1e6)
            if p.GetDrillSizeX() > 0: pt["layers"] = LN[True]
            else: pt["layer"] = "top"
            con.setdefault(nm, []).append(pt)
    json.dump(dict(layerCount=2, minTraceWidth=0.2 + PADDING, nominalTraceWidth=0.2 + PADDING, minViaDiameter=0.6 + PADDING, minViaPadDiameter=0.6 + PADDING, minViaHoleDiameter=0.3, defaultObstacleMargin=0.17, minBoardEdgeClearance=0.5, minTraceToPadEdgeClearance=0.15, minViaEdgeToPadEdgeClearance=0.15, minViaHoleEdgeToViaHoleEdgeClearance=0.26,
                   bounds=dict(minX=0.5, maxX=W - 0.5, minY=0.5, maxY=H - 0.5), obstacles=ob,
                   connections=[dict(name=k, nominalTraceWidth=(0.8 if k.lstrip("/") in WIDE else 0.2) + PADDING, pointsToConnect=v) for k, v in con.items() if len(v) > 1]), open(srj, "w"))
    print(len(con), "signal nets,", sum(len(v) - 1 for v in con.values()), "links")


def silk(b):
    """Names on the board: connectors, their pins, lamps, and each part's reference where one fits."""
    def bb(q): return (q.GetLeft() / 1e6, q.GetTop() / 1e6, q.GetRight() / 1e6, q.GetBottom() / 1e6)
    taken = [bb(p.GetBoundingBox()) for f in b.GetFootprints() for p in f.Pads()]
    for f in b.GetFootprints():
        for g in f.GraphicalItems():
            if g.GetLayer() == pcbnew.F_SilkS and f.GetReference()[0] != "H":
                q = bb(g.GetBoundingBox()); big = f.GetReference()[0] in "PK" and q[2] - q[0] > 1 and q[3] - q[1] > 1
                taken += [(q[0], q[1], q[2], q[1] + .1), (q[0], q[3] - .1, q[2], q[3]), (q[0], q[1], q[0] + .1, q[3]), (q[2] - .1, q[1], q[2], q[3])] if big else [q]
    taken += [(x - 3.6, y - 3.6, x + 3.6, y + 3.6) for x, y in HOLES]
    free = lambda q, m=0.16: q[0] > 0.6 and q[1] > 0.6 and q[2] < W - 0.6 and q[3] < H - 0.6 and not any(q[0] < t[2] + m and t[0] < q[2] + m and q[1] < t[3] + m and t[1] < q[3] + m for t in taken)
    def text(s, spots, h=1.0, w=0.15, wide=1.0):
        for x, y, a in spots:
            t = pcbnew.PCB_TEXT(b); t.SetText(s); t.SetTextSize(V(h * wide, h)); t.SetTextThickness(mm(w)); t.SetLayer(pcbnew.F_SilkS); t.SetPosition(V(x, y)); t.SetTextAngleDegrees(a)
            if free(bb(t.GetBoundingBox())): taken.append(bb(t.GetBoundingBox())); b.Add(t); return True
        return False
    for (ax, ay), (bx, by) in zip(EDGE, EDGE[1:]):
        n = max(1, round(math.hypot(bx - ax, by - ay) / 1.5))
        for i in range(n):  # dashed line along the gap between the box side and the field side
            p, q = ax + (bx - ax) * i / n, ay + (by - ay) * i / n; e, g = ax + (bx - ax) * (i + .55) / n, ay + (by - ay) * (i + .55) / n
            if free((min(p, e) - .1, min(q, g) - .1, max(p, e) + .1, max(q, g) + .1), .1):
                l = pcbnew.PCB_SHAPE(b); l.SetShape(pcbnew.SHAPE_T_SEGMENT); l.SetStart(V(p, q)); l.SetEnd(V(e, g)); l.SetWidth(mm(0.2)); l.SetLayer(pcbnew.F_SilkS); b.Add(l); taken.append((min(p, e) - .1, min(q, g) - .1, max(p, e) + .1, max(q, g) + .1))
    miss, titles = [], []
    for f in sorted(b.GetFootprints(), key=lambda f: ("PLUK".find(f.GetReference()[0]) < 0, f.GetReference())):
        r = f.GetReference()
        if r[0] == "H": continue
        q = bb(f.GetBoundingBox(False)); cx, cy = (q[0] + q[2]) / 2, (q[1] + q[3]) / 2; up = cy < 60
        if r[0] == "P" and r[1] != "S":
            pads = [p for p in f.Pads() if p.GetNumber()]; ys = {round(p.GetPosition().y / 1e6, 2) for p in pads}
            name = "P8 FIELD 24" if r == "P8" else "%s %s" % (r, f.GetValue()); spots = [(cx + dx, q[3] + d if up else q[1] - d, 0) for d in [1.2 + .5 * i for i in range(32)] for dx in (0, 2, -2, 4, -4, 6, -6, 8, -8, 10, -10, 13, -13, 16, -16, 20, -20)]
            if len(ys) == 1:
                for p in pads:
                    x = p.GetPosition().x / 1e6; s = p.GetNetname().lstrip("/") if p.GetNetname() and "unconnected" not in p.GetNetname() else "-"; n = len(s) * 0.45 + 0.6
                    if not text(s, [(x, (q[3] + n + k * .2) if up else (q[1] - n - k * .2), 90) for k in range(8)]) and not text(s, [(x + dx, (q[3] + n * .8 + k * .1) if up else (q[1] - n * .8 - k * .1), 90) for k in range(16) for dx in (0, .4, -.4)], wide=0.7): text(p.GetNumber(), [(x + dx, q[1] - .9, 0) for dx in (0, .5, -.5, 1, -1)]); miss.append(r + "." + p.GetNumber())
            else:
                p = min(pads, key=lambda p: int(p.GetNumber())); x, y = p.GetPosition().x / 1e6, p.GetPosition().y / 1e6
                text("1", [(x + dx, y + dy, 0) for dy in (-3.4, -2.6, -4.2, 3) for dx in (0, -1, 1)] + [(q[0] - 1, y, 0)])
            if r in ("P1", "P5"):  # supplies: polarity at the pins
                for p in pads:
                    if r == "P5" and p.GetPosition().y / 1e6 < 108.5: continue
                    x, y = p.GetPosition().x / 1e6, p.GetPosition().y / 1e6; s = "GND" if p.GetNetname() == "/GND" else "+"
                    if not text(s, [(q[2] + d, y, 0) for d in (.8, 1.2, 1.6, 2, 2.4)] if r == "P1" else [(x, q[3] + d, 0) for d in (.9, 1.2, 1.6)]): miss.append(r + "." + p.GetNumber())
            titles.append((name, spots)); f.Reference().SetVisible(False); continue
        while titles:  # after every pin name has its place
            name, spots = titles.pop(0)
            if not text(name, spots, 1.2, 0.2): miss.append(name)
        if r.startswith("LED"):
            s = next(p.GetNetname() for p in f.Pads() if p.GetNetname().startswith("/L_") or p.GetNetname().startswith("/LG_") or p.GetNetname().startswith("/LA_")).split("_", 1)[1]
            if not text(s, [(cx + dx, cy + dy, 0) for dy in (0, 1.9, -1.9) for dx in (3.2, 3.6, 4, 4.4, 0)] + [(cx - 8 - k, cy + 1.6, 0) for k in range(5)]): miss.append(r)
        t = f.Reference(); t.SetTextSize(V(1.0, 1.0)); t.SetTextThickness(mm(0.15)); t.SetKeepUpright(True); ok = False
        for d in (0.75, 1.0, 1.3, 1.7, 2.2):
            for x, y, a in ((cx, q[1] - d, 0), (cx, q[3] + d, 0), (q[0] - d, cy, 90), (q[2] + d, cy, 90), (q[2] + d + 1.2, cy, 0), (q[0] - d - 1.2, cy, 0), (cx + 1.2, q[1] - d, 0), (cx - 1.2, q[1] - d, 0), (cx + 1.2, q[3] + d, 0), (cx - 1.2, q[3] + d, 0)) + (((cx, cy, 0),) if r[0] in "UK" or r == "PS1" else ()):
                t.SetPosition(V(x, y)); t.SetTextAngleDegrees(a)
                if free(bb(t.GetBoundingBox())): ok = True; break
            if ok: taken.append(bb(t.GetBoundingBox())); break
        if not ok: t.SetVisible(False); miss.append(r)
    for s, xs, ys in (("FIELD SIDE", range(75, 165, 3), range(14, 38)), ("BOX SIDE", range(20, 60, 4), range(44, 60, 2)), ("BENCH 1 COMMAND BOX  REV A", range(20, 60, 4), range(60, 100, 2))):
        if not text(s, [(x, y, 0) for y in ys for x in xs], 1.6, 0.25): miss.append(s)
    print("names that found no room:", len(miss), " ".join(miss))


def finish(src, routes, out):
    b = pcbnew.LoadBoard(src); by = {n.GetNetname(): n for n in b.GetNetInfo().NetsByNetcode().values()}
    L = {1: FCu, 2: BCu}; n = 0
    for l in open(routes):
        f = l.split()
        if f[0] == "T": k = pcbnew.PCB_TRACK(b); k.SetStart(V(float(f[1]), float(f[2]))); k.SetEnd(V(float(f[3]), float(f[4]))); k.SetLayer(L[int(f[5])]); k.SetWidth(mm(float(f[6])))
        else: k = pcbnew.PCB_VIA(b); k.SetPosition(V(float(f[1]), float(f[2]))); k.SetWidth(mm(0.6)); k.SetDrill(mm(0.3))
        k.SetNet(by[f[-1]]); b.Add(k); n += 1
    def off(sign):  # the boundary moved by GAP toward one side; the line only turns by right angles
        pts = []
        for i, (x, y) in enumerate(EDGE):
            dx = dy = 0
            for (ax, ay), (bx, by_) in ([(EDGE[i - 1], EDGE[i])] if i else []) + ([(EDGE[i], EDGE[i + 1])] if i + 1 < len(EDGE) else []):
                ux, uy = (bx > ax) - (bx < ax), (by_ > ay) - (by_ < ay); dx, dy = dx - uy * sign, dy + ux * sign
            pts.append((x + dx * GAP, y + dy * GAP))
        return pts
    boxside = off(1) + [(W, H), (0, H), (0, 0)]; field = off(-1) + [(W, 0)]
    def zone(net, layer, pts, prio=0):
        z = pcbnew.ZONE(b); z.SetLayer(layer); z.SetNet(by["/" + net]); o = z.Outline(); o.NewOutline()
        for x, y in pts: o.Append(mm(min(max(x, 0.5), W - 0.5)), mm(min(max(y, 0.5), H - 0.5)))
        z.SetLocalClearance(mm(0.2)); z.SetMinThickness(mm(0.3)); z.SetThermalReliefGap(mm(0.25)); z.SetThermalReliefSpokeWidth(mm(0.4)); z.SetAssignedPriority(prio)
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS); b.Add(z)
    for l in (G, FCu, BCu): zone("GND", l, boxside)
    zone("3V3", P, boxside); zone("FIELD-", G, field); zone("FIELD+", P, field)
    for x, y in HOLES:  # no copper under a screw head or washer
        z = pcbnew.ZONE(b); z.SetIsRuleArea(True); z.SetLayerSet(pcbnew.LSET.AllCuMask(4)); z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True); z.SetDoNotAllowZoneFills(True); z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
        o = z.Outline(); o.NewOutline(); [o.Append(mm(x + 3.6 * math.cos(math.pi * k / 24)), mm(y + 3.6 * math.sin(math.pi * k / 24))) for k in range(48)]; b.Add(z)
    silk(b)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(out); print(n, "tracks and vias")


{"build": build, "finish": finish}[sys.argv[1]](*sys.argv[2:])
