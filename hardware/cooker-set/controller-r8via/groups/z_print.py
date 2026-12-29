# (z) print: the board's name, plug labels, and every reference that would lie on a pad, a line or another name moved to the nearest free spot
for d in list(b.GetDrawings()):
    if isinstance(d, p.PCB_TEXT) and d.GetText().startswith("zapote/controller"): d.SetText("R8-VIA  R2  2026-12-30"); d.SetPosition(V(163, 82))
    elif isinstance(d, p.PCB_TEXT) and d.GetLayer() == p.F_SilkS and d.GetText() == "TEMPER CONTROLLER": d.SetPosition(V(163, 79)); d.SetTextSize(V(1.5, 1.5)); d.SetTextThickness(MM(.22))
    elif isinstance(d, p.PCB_TEXT) and d.GetText().startswith("SELV  15 V"): d.SetPosition(V(167, 87.6)); d.SetTextSize(V(1.2, 1.2)); d.SetTextThickness(MM(.18))
text("R2  2026-12-30", 158, 90, 1.5, p.B_SilkS)
for d in b.GetDrawings():
    if isinstance(d, p.PCB_TEXT) and d.GetText() == "TEMPER CONTROLLER  SELV": d.SetPosition(V(158, 86))
WORDS = {}                                                                       # what each plug is for, beside it
for r, t in (("J1", "COIL"), ("J2", "HEATSINK 1-2   AIR 4-5"), ("J3", "PAN"), ("J4", "TO POWER BOARD J4"), ("J7", "TO PANEL"), ("J9", "PAN 2"), ("J10", "FAN 1"), ("J12", "RIM"), ("J13", "15V"), ("J14", "WALL + K2"), ("J15", "FAN 2"), ("J17", "SOUNDER"),
             ("J18", "EARTH"), ("J19", "EARTH"), ("D18", "15V"), ("D19", "3V3"), ("D20", "TRIPPED")):
    if r[0] == "J": part(r).Reference().SetVisible(False); t = f"{r} {t}"           # number and use in one, so that no number stands alone beside another plug's word
    q = p.PCB_TEXT(b); q.SetText(t); q.SetLayer(p.F_SilkS); b.Add(q); WORDS["w" + r] = (part(r), q)
text("+", 141.42, 22.2, .8); text("-", 150.65, 21.5, .9)                      # J13: + is pin 1
lab = lambda r: WORDS[r][1] if r in WORDS else names[r].Value() if r.startswith("TP") else names[r].Reference()
box = lambda q: (q.GetLeft() / 1e6, q.GetTop() / 1e6, q.GetRight() / 1e6, q.GetBottom() / 1e6)
apart = lambda a, c, m: a[2] + m <= c[0] or c[2] + m <= a[0] or a[3] + m <= c[1] or c[3] + m <= a[1]
hard, names = [], {}
for f in b.GetFootprints():
    for q in f.Pads():
        if q.IsOnLayer(p.F_Mask): hard.append(box(q.GetBoundingBox()))
    for q in f.GraphicalItems():
        if q.GetLayer() == p.F_SilkS: hard.append(box(q.GetBoundingBox()))
    if f.Reference().IsVisible() or f.GetReference().startswith("TP"): names[f.GetReference()] = f
ours = {q.m_Uuid.AsString() for _, q in WORDS.values()}
for r, (f, _) in WORDS.items(): names[r] = f
for d in b.GetDrawings():
    if d.m_Uuid.AsString() in ours: continue
    if d.GetLayer() == p.F_SilkS and isinstance(d, p.PCB_TEXT): hard.append(box(d.GetBoundingBox()))
    elif d.GetLayer() == p.F_SilkS and d.GetShape() == p.SHAPE_T_CIRCLE: hard.append(box(d.GetBoundingBox()))
size = lambda r: box(lab(r).GetBoundingBox())
okay = lambda bb, r: bb[0] > 20.4 and bb[1] > 20.4 and bb[2] < 225.6 and bb[3] < 95.6 and all(apart(bb, h, .06) for h in hard) and all(apart(bb, w, .1) for k, w in placed.items() if k != r)
placed, late = {}, []
fresh_refs = {n["ref"] for n in NEW} | {"D6", "D9", "R15", "R16", "R104", "R105", "D8", "C87", "C88", "R107"}
# placed by hand, where the search finds no room or a place that could be read as another plug's: x, y, turn
for r, (x, y, rot) in {"wJ13": (143.9, 30.2, 0), "wJ14": (123.3, 21.0, 0), "wJ15": (168.95, 22.0, 0), "wJ12": (189.95, 24, 90), "wJ10": (191.7, 24, 90), "F1": (136.9, 27.0, 90), "TP4": (160.75, 39.3, 90)}.items():
    q = lab(r); q.SetVisible(True); q.SetTextSize(V(.8, .8)); q.SetTextThickness(MM(.13)); q.SetTextAngleDegrees(rot); q.SetPosition(V(x, y)); placed[r] = size(r)
    if r in ("wJ13", "wJ15"): q.SetText(q.GetText().replace(" ", chr(10), 1)); placed[r] = size(r)
for r, f in sorted(names.items(), key=lambda q: (q[0] in fresh_refs, q[0])):
    if r in placed: continue
    bb = size(r)
    if r[0] != "w" and okay(bb, r): placed[r] = bb
    else: late.append(r)
silent = []
def body(f): c = f.GetCourtyard(p.F_CrtYd); return box(c.BBox()) if c.OutlineCount() else box(next(iter(f.Pads())).GetBoundingBox())
bodies = {f.GetReference(): body(f) for f in b.GetFootprints() if len(f.Pads())}      # a moved name may not lie under a part, its own or another
clear = lambda q: all(apart(q, w, -.3 if k[0] in "JF" else -.12) for k, w in bodies.items())
for r in sorted(late, key=lambda r: (r[0] != "w", r[0] != "J", not r.startswith("TP"), r[0] not in "UFQDL")):
    f = names[r]; t = lab(r); c = box(f.GetCourtyard(p.F_CrtYd).BBox()) if f.GetCourtyard(p.F_CrtYd).OutlineCount() else box(next(iter(f.Pads())).GetBoundingBox()); found = None
    for s in ((1.2, 1, .8) if r[0] == "w" else (.8,)):
        if found: break
        t.SetTextSize(V(s, s)); t.SetTextThickness(MM(.15 if s > .8 else .13))
        for rot in (0, 90):
            t.SetTextAngleDegrees(rot); bb = size(r); w, h = bb[2] - bb[0], bb[3] - bb[1]; mx, my = at(t.GetPosition()); ox, oy = (bb[0] + bb[2]) / 2 - mx, (bb[1] + bb[3]) / 2 - my
            for k in range(0, 26 if r[0] == "w" else 16):
                g_ = .05 + .2 * k
                for i in range(-6, 7):
                    for x, y in ((c[0] - g_ - w / 2, (c[1] + c[3]) / 2 + i * (c[3] - c[1]) / 12), (c[2] + g_ + w / 2, (c[1] + c[3]) / 2 + i * (c[3] - c[1]) / 12), ((c[0] + c[2]) / 2 + i * (c[2] - c[0]) / 12, c[1] - g_ - h / 2), ((c[0] + c[2]) / 2 + i * (c[2] - c[0]) / 12, c[3] + g_ + h / 2)):
                        q = (x - w / 2, y - h / 2, x + w / 2, y + h / 2)
                        if (found is None or k + abs(i) / 10 < found[0]) and okay(q, r) and clear(q): found = (k + abs(i) / 10, x - ox, y - oy, rot, q)
    if found: t.SetTextAngleDegrees(found[3]); t.SetPosition(V(found[1], found[2])); placed[r] = found[4]
    else: t.SetVisible(False); silent.append(r)
print("references moved:", len(late) - len(silent), "| not printed, no room:", " ".join(silent) or "none")
