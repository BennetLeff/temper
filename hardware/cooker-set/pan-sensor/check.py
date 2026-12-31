#!/usr/bin/env python3
"""The sensor in the box: does it touch anything, can it be put in, how far is it from the coil's live parts. ~/.local/share/temper/cadenv/bin/python check.py [--check] [--break N]
Writes fit.txt (--check compares it). --break N, 1 to 18 or several as 1,7,8, puts faults in and must fail: 1 sits 2 mm low, 2 key left out, 3 stem 1 mm too long, 4 ring glued with the cap 0.9 up, 5 a hard collar near the hole's wall, 6 its lugs turned to the notches, 7 the head's drains blocked, 8 a bare joint against the metal cap, 9 the thin wires cut at 35, 10 a sense wire on the wrong end of the second chip, 11 head glued 14 degrees round, 12 its tongue left off, 13 crimps side by side as in the last issue, 14 rim bead set 0.1 short of the glass, 15 aerogel left out, 16 a tube too thick to go flat inside its drawn width, 17 the cap form's collar that ends over the disc, 18 a push guide that meets the ring."""
import csv, io, math, os, re, sys
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "../enclosure")]
import build123d as bd
import sensor as S
from sensor import cyl, ring, rbox
import box as M, dims as D
FAULT = {int(n) for n in sys.argv[sys.argv.index("--break") + 1].split(",")} if "--break" in sys.argv else set()
out, fails = io.StringIO(), 0
def say(t): print(t, flush=True); out.write(t + "\n")
def check(ok, t):
    global fails
    fails += not ok; say(("PASS " if ok else "FAIL ") + t)
def vol(a, b):
    for e in (0, 1e-3, -2e-3):                                       # the kernel fails on some faces that lie in each other: once more, a hair aside
        try: k = a & (bd.Pos(e, e, e) * b if e else b)
        except ValueError: continue
        return sum(s.volume for w in (k if isinstance(k, list) else [k] if k else []) for s in w.solids())
    raise ValueError("no intersection")


place = lambda s, dz=0, turn=0: bd.Pos(D.AY, D.AX, D.GZ + dz - (2 if 1 in FAULT else 0)) * bd.Rot(0, 0, D.EYE_TURN + turn + (60 if 6 in FAULT else 0)) * s
apart = lambda k, h: min(min(k.max.X, h.max.X) - max(k.min.X, h.min.X), min(k.max.Y, h.max.Y) - max(k.min.Y, h.min.Y), min(k.max.Z, h.max.Z) - max(k.min.Z, h.min.Z)) < .01


def parts(*a, **k):
    if 4 in FAULT: S.DIP, S.BOND = -.5, .6
    if 13 in FAULT: S.NEAR = S.FAR = .6
    if 14 in FAULT: S.NIP = -.1
    q = S.parts(*a, **k)
    assert len(q) == (28 if a and a[0] == 3.5 else 30), len(q)
    if 3 in FAULT: q["stem_PEEK"] = q["stem_PEEK"] + bd.Pos(0, 0, 1) * q["stem_PEEK"]
    if 5 in FAULT: q["head_PEEK"] = q["head_PEEK"] + ring(8.4, 8.0, -6, 1)
    if 7 in FAULT: q["head_PEEK"] = q["head_PEEK"] + bd.Pos(0, 0, (a[1] if len(a) > 1 else 4.) - 4) * ring(11, 7, -7, -6)
    if 12 in FAULT: q["head_PEEK"] = q["head_PEEK"] - (ring(16, 14.0, -14, -10.5 + 1) & rbox(S.KEYH, 12, 17, 6, -14, -10.5 + 1))
    if 11 in FAULT: q["head_PEEK"] = bd.Rot(0, 0, 14) * q["head_PEEK"]
    if 8 in FAULT: q["joints_Pt100"] = bd.Pos(0, 0, .19) * q["joints_Pt100"]
    return q


c, p_, b = M.custom(), M.printed(), M.bought()
near = {n: s for n, s in {**c, **p_, **b}.items() if n not in ("sensor_dish", "pan_sensor", "sensor_sponge", "glass", "silicone")}
rest = parts()
pairs = ("leads_", "joints_")
bad = [n for n, s in rest.items() if len(s.solids()) != (2 if n.startswith(pairs) else 1) or not all(x.is_valid and x.volume > 0 for x in s.solids())]
check(not bad, "every part is one sound solid" + "".join(f"; {n}: {len(rest[n].solids())}" for n in bad))
SCREW = ("shell_PA12", "key_screw")                                 # it cuts its own thread
SQUEEZE = {("cap_Ti2", "blanket"), ("ring_RTV106", "blanket")}       # far down the cap and ring dent the blanket: soft, allowed past 2 mm
glass0 = b["glass"]
for pr, tg, sink, hot in ((0, 4., 0, 0), (1, 4., 0, 0), (1, 4., 0, 1), (3.5, 4., 0, 0), (0, 3.8, 0, 0), (0, 4.3, 0, 0), (0, 5., 0, 0), (1, 5., 0, 1), (1.3, 4., .3, 1), (3., 4., 2., 0)):
    q = parts(pr, tg, sink, hot); hits = []; what = f"glass {tg}" + (f" sunk {sink}" if sink else "") + f", pressed {pr:.1f}" + (", hot" if hot else "")
    near["drilled glass"] = (bd.Pos(0, 0, -sink) * bd.extrude(glass0.faces().sort_by(bd.Axis.Z)[0], amount=tg, dir=(0, 0, 1))) - M.C(D.AX, D.AY, 0, 200, 9)
    N = list(q); bb = {n: s.bounding_box() for n, s in q.items()}
    for i, m in enumerate(N):
        for n in N[i + 1:]:
            if apart(bb[m], bb[n]) or (m, n) == SCREW or (n, m) == SCREW: continue
            v = vol(q[m], q[n])
            if v > .02 and not ((m, n) in SQUEEZE and (pr > 2 or hot)) and not (m in S.SOFT and n in S.SOFT): hits.append(f"{m} in {n} {v:.2f}")
    G = {n: place(s) for n, s in q.items()}
    for n, s in near.items():
        if sink > 1 and n in ("mica", "coil_former"): continue       # they go down with the glass
        k = s.bounding_box()
        for m, t in G.items():
            if apart(k, t.bounding_box()): continue
            v = vol(t, s)
            if v > .05: hits.append(f"{m} in {n} {v:.2f}")
    check(not hits, f"{what}: its parts clear each other and the box's" + "".join("; " + h for h in hits))
    hard = {n: x for n, x in q.items() if n not in S.SOFT}
    side = 9 - max([math.hypot(v.X, v.Y) for x in hard.values() for v in x.vertices() if v.Z > -sink - .01])
    wide = min(-sink - x.bounding_box().max.Z for x in hard.values() if x.bounding_box().size.X > 18)
    check(side >= 1 and wide >= 1, f"{what}: hard parts {side:.1f} from the hole's wall, need 1; {wide:.1f} under the glass, need 1")
    path, d, st = S.ring_path(tg + 1 - pr, tg - sink - S.BOND, 1 + 2.7e-4 * 210 if hot else 1.)
    if 4 in FAULT: path = [(r, y + 2 * abs(d) * 4 * i / 16 * (1 - i / 16)) for i, (r, y) in enumerate(path)]
    high = max(y + S.RT / 2 for r, y in path) - (tg - sink)
    if pr >= 1: check(high < -.15, f"{what}: the ring hangs {-high:.2f} under the glass's top" + (f", {d:.2f} deep in its middle" if d else f", stretched {100 * st:.0f} %"))
near["drilled glass"] = glass0 - M.C(D.AX, D.AY, 0, 200, 9)
G = {n: place(s) for n, s in rest.items()}
# water that gets past the ring: a 2.3 thick thread of it must fall free through every drain, from under the ring to the cover of the earthed shield
top_cover = near["cover"].bounding_box().max.Z - D.GZ
for a in (30, 150, 270):
    drop = cyl(1.15, top_cover + .05, -5.85, 10.5 * math.cos(math.radians(a)), 10.5 * math.sin(math.radians(a))); g = place(drop); k = g.bounding_box()
    inway = [f"{n} {v:.1f}" for n, s in {**G, **near}.items() if not apart(k, s.bounding_box()) for v in [vol(g, s)] if v > .02]
    below = vol(place(cyl(1.15, top_cover - .5, top_cover - .05, 10.5 * math.cos(math.radians(a)), 10.5 * math.sin(math.radians(a)))), near["cover"])
    check(not inway and below > 1.5, f"drain at {a} degrees: water falls free, 2.3 wide, onto the earthed shield's cover" + "".join("; in the way: " + n for n in inway) + ("" if below > 1.5 else "; NOTHING under it"))
    turned = place(bd.Rot(0, 0, 1.2) * rest["head_PEEK"]), place(bd.Rot(0, 0, -1.2) * rest["head_PEEK"])
    check(all(vol(g, t) < .02 for t in turned), f"drain at {a} degrees: the same with the head turned 1.2 either way, all that its tongue allows")
    look = bd.Plane(origin=(11.3, 0, -19), z_dir=(-.2, 0, 1)) * bd.Pos(0, 0, 10.5) * bd.Cylinder(.12, 21); look = bd.Rot(0, 0, a) * look       # a line of sight from below, slanting inward
    sees = 0 if 15 in FAULT else vol(look, rest["blanket"]); front = [n for n in ("shell_PA12", "head_PEEK", "ring_shims") if vol(look, rest[n]) > .001]
    check(sees > .02 and not front, f"drain at {a} degrees: whoever looks up through it with a lamp sees the grey aerogel" + "".join("; hidden by " + n for n in front) + ("" if sees > .02 else "; there is NONE"))
sh = rest["shell_PA12"]; loose = [a for a in (-3, 3, *range(15, 360, 15)) if vol(bd.Rot(0, 0, a) * rest["head_PEEK"], sh) < .1]
check(not loose, "head goes into the shell at one angle only: 3 degrees round either way, and every 15, its tongue stands on the shell" + (f"; it goes in at {loose}" if loose else ""))
# rim bead: the pillow is its spring. It must press after a setting error of 0.1 and with half its squeeze forgotten, and never meet the floor of its pocket
for tg, sink in ((3.8, 0.), (4., 0.), (4.3, 0.), (4., .3), (4., 2.)):
    q = parts(1., tg, sink); w = q["rim_bead_104GT2"].bounding_box(); gap = -sink - w.max.Z; ear = S.EAR + tg - 4; left = (S.NIP + sink - .1) / 2; long = 3. - S.BEAD; floor = w.min.Z - long - (S.POCKET + tg - 4)
    free = S.NIP - .5 - ear; part = 100 * (S.NIP + sink) / free
    check(gap < .005 and left > .05 and floor > .1, f"rim bead, glass {tg}" + (f" sunk {sink}" if sink else "") + f": {gap:.2f} from the glass, pillow squeezed {S.NIP + sink:.1f} ({part:.0f} %), {left:.2f} left when set 0.1 low and half forgotten; a 3.0 long one has {floor:.2f} under it")
# bare metal of the 24 V side against the cap that people touch: air, and film under all of it
film = rest["film_under_leads"].bounding_box()
for n in ("Pt100", "Pt1000"):
    j = rest["joints_" + n]; g = j.distance_to(rest["cap_Ti2"]); k = j.bounding_box(); over = min(k.min.X - film.min.X, film.max.X - k.max.X, k.min.Y - film.min.Y, film.max.Y - k.max.Y)
    round_ = S.FILM - max(math.hypot(v.X, v.Y) for v in j.vertices()); over = min(over, round_)
    check(g >= .15 and over >= .2, f"bare joints of the {n}: {g:.2f} from the metal cap, need 0.15; the film reaches {over:.2f} past them, need 0.2")
g = min(x.distance_to(y) for x in rest["joints_Pt100"].solids() for y in rest["joints_Pt1000"].solids()); L = rest["joints_Pt100"].solids(); g = min(g, L[0].distance_to(L[1]))
check(g >= .1, f"bare joints {g:.2f} from each other, need 0.1")
g = min(j.distance_to(l) for m in ("Pt100", "Pt1000") for j in rest["joints_" + m].solids() for n in ("Pt100", "Pt1000") for l in rest["leads_" + n].solids() if vol(bd.Box(.7, S.CW, S.CT).locate(bd.Location(j.center())), l) < .001)
check(g >= .1, f"bare joints {g:.2f} from every lead that is not their own, need 0.1")
od = .8 if 16 in FAULT else .6; flat = .30 + math.pi * (od - .30) / 2      # its outside keeps its length: two flats and two half circles
check(S.CW >= flat - .005, f"crimps drawn {S.CW:.2f} wide; a {od} tube pressed to 0.30 is {flat:.2f}")
way_out, cut = S.wire()[1:]; cut = 35. if 9 in FAULT else cut
check(cut >= way_out + S.SPLICE + S.SLACK, f"thin wires {cut:.0f} long: the way out of the spring takes {way_out:.0f}, the splice {S.SPLICE:.0f}, so {cut - way_out - S.SPLICE:.0f} to spare; need {S.SLACK:.0f} for the lid and new splices")
rows = lambda f: {(w["board"], w["ref"]): w for w in csv.DictReader(open(os.path.join(HERE, f)))}
mine, board = rows("wiring.csv"), rows("../bench-cooker/wiring.csv")    # that table is checked against the boards themselves by bench-cooker/check_cooker.py
if 10 in FAULT: mine["controller", "J9"]["far_end"] = mine["controller", "J9"]["far_end"].replace("2=A 3=B", "2=B 3=A")
for k, w in mine.items():
    e = dict(re.findall(r"(\d)=([AB])", w["far_end"])); same = w["nets"] == board[k]["nets"]; ok = e == ({"1": "A", "2": "A", "3": "B", "4": "B"} if k[1] != "J12" else {"1": "A", "2": "B"})
    size = int(w["mate"].split("-")[1]) == len(w["nets"].split())        # the plug has as many ways as the board's connector
    check(same and ok and size, f"wires to {k[1]}: contacts as on the controller, one end of the part on {', '.join(p for p in e if e[p] == 'A')}, the other on {', '.join(p for p in e if e[p] == 'B')}")
hub = rest["wires_slack"].distance_to(rest["spring"]); check(hub >= 1, f"the spare wire lies {hub:.1f} from the spring, need 1")
top = G["cap_Ti2"].bounding_box().max.Z - D.GZ - D.GT
check(abs(top - S.PROUD) < .02, f"cap {top:.2f} over 4.0 glass at rest, pressed all the way {top - S.STROKE:.2f}")
low, under = min(G[n].bounding_box().min.Z for n in ("lid_PA12", "shell_PA12", "key_screw")), near["cover"].bounding_box().max.Z
check(low - under >= 2, f"lowest point {low - under:.1f} over the cover on the shield, need 2")
jet, hub, gl = c["jet_plate"], b["coil_former"], near["drilled glass"]
fixed = rest["shell_PA12"] + rest["head_PEEK"]
way = [(f"up {h}", h, 60) for h in (-14, -10, -6, -3, -1, .35)] + [(f"turn {a}", .35, a) for a in (45, 30, 15, 0)] + [("down", 0, 0)]
odd = [f"{n}: {v:.2f}" for n, h, a in way for v in [sum(vol(place(fixed, h, a), q) for q in (jet, hub, gl))] if v > .05]
check(not odd, "goes in from below through the jet plate's notches, 0.35 up, 60 degrees round, down" + "".join("; " + q for q in odd))
check(vol(place(rest["shell_PA12"], -.8), jet) > 1, "its lugs hold: pulled 0.8 down it meets the plate")
key = rest["key_PA12"] if 2 not in FAULT else cyl(1, -40, -39)
kv = vol(place(key, 0, 8), jet)
kin = [h for h in (-6, -4, -2, 0) if vol(place(key, h), jet) + vol(place(key, h), place(rest["shell_PA12"])) > .05]
check(kv > .05 and not kin, f"its key holds: turned 8 degrees it meets the plate ({kv:.1f} mm3); it goes in straight from below")
lid = rest["lid_PA12"]
plug, eye = S.jigs()["centre_plug"], bd.Pos(0, 0, -14.6) * bd.Box(60, 60, 3.2) - cyl(19.2, -20, -10)
bad = [n for n, t in (("jet plate", eye), ("glass", bd.Pos(0, 0, 2) * bd.Box(60, 60, 4) - cyl(9, -1, 5)), *((n, rest[n]) for n in ("cap_Ti2", "ring_RTV106", "bead_at_glass", "chip_Pt100", "joints_Pt100", "joints_Pt1000"))) if vol(plug, t) > .02]
check(not bad, "centring plug fills the plate's eye and the glass's hole from below, clear of cap, ring and chips" + "".join("; meets " + n for n in bad))
lw = [(h, a) for h, a in ((-4, -40), (-2, -40), (.3, -40), (.3, -20), (.3, 0), (0, 0)) if vol(bd.Pos(0, 0, h) * bd.Rot(0, 0, a) * lid, sh) > .05]
check(not lw and vol(bd.Pos(0, 0, -.4) * lid, sh) > .1, "its lid goes up, 40 degrees round, and is then held by two tabs" + (f" {lw}" if lw else ""))
tank = {n: b[n] for n in ("winding", "lug_J2", "lug_J5", "post_J2", "post_J5")}
tank["ferrite, as a full ring"] = bd.Pos(D.AY, D.AX, D.PLATE) * (bd.Pos(0, 0, 2.5) * bd.Cylinder(119.5, 5) - bd.Pos(0, 0, 2.5) * bd.Cylinder(29.5, 6))
try:                                                                 # the centre lead under the winding, once coil/cad.py has it
    sys.path.insert(0, os.path.join(HERE, "../coil")); import cad as K
    line = K.centre_lead(); print("  (the centre lead under the winding is in the model)")
    tank["centre lead's copper"] = bd.Pos(D.AY, D.AX, D.PLATE) * bd.Rot(0, 0, 180) * bd.Compound(children=[bd.Pos(*q) * bd.Sphere(K.WIRE / 2) for q in line])
except AttributeError: pass
g0, g1, gd = D.WIRE_GAP
zw, zt = D.GZ - 27.4, D.PLATE - 6.7
run = M.fuse([M.B(24, D.AX - 14, D.AY - 2.5, D.AY + 2.5, zw - 1.3, zw + 1.3), M.B(24, 28, D.AY - 2.5, (g0 + g1) / 2 + 2.5, zw - 1.3, zw + 1.3), M.B(24, 28, (g0 + g1) / 2 - 2.5, (g0 + g1) / 2 + 2.5, zw - 1.3, zt), M.B(D.F["SHIELD"][0] - 2, 28, g0 + 2, g1 - 2, zt - 2.5, zt)])
stop = [n for n, s in near.items() if vol(run, s) > .05]
check(not stop, f"a clear way {run.bounding_box().size.Y:.0f} long for its cable to the front edge, under the jet plate, out through the skirt's notch" + "".join("; " + n for n in stop))
G["cable to the front"] = run
for names, what in ((("chip_Pt100", "chip_Pt1000", "rim_bead_104GT2", "wires_slack", "cable", "splices", "cable to the front"), "sensor circuit"), (("cap_Ti2",), "titanium cap"), (("spring",), "spring")):
    g = min((G[n].distance_to(t), n, m) for n in names for m, t in tank.items())
    check(g[0] >= 8, f"{what} to the coil's live parts, straight, plastic not counted: {g[0]:.1f} ({g[1]} to {g[2]}), need 8")
steps = min(G["spring"].distance_to(t) for t in tank.values()) + G["spring"].distance_to(G["cap_Ti2"])
check(steps >= 8, f"coil to the cap in steps through the spring: {steps:.1f} in all, need 8")
J, q, ring_ = S.jigs(), parts(1.0), bd.Pos(0, 0, 2) * bd.Box(80, 80, 4) - cyl(9, -1, 5)
up = lambda s: bd.Pos(0, 0, 4) * s
bad = [f"{m} in {n} {v:.2f}" for m, s in (("glue_jig", up(J["glue_jig"])), ("ring_keeper", bd.Pos(0, 0, 4 - S.BOND - S.RT) * bd.Rot(180, 0, 0) * J["ring_keeper"]), ("locator", up(J["locator"]))) for n, t in ((("glass", ring_), ("cap_Ti2", q["cap_Ti2"]), ("ring_RTV106", q["ring_RTV106"]), ("bead_at_glass", q["bead_at_glass"])) if m != "locator" else (("glass", ring_),)) for v in [vol(s, t)] if v > (.6 if n == "ring_RTV106" else .1) and (m, n) != ("ring_keeper", "bead_at_glass")]
check(not bad, "gluing jig and keeper: cap level with the glass, they touch the ring only where they hold it" + "".join("; " + b for b in bad))
flip = bd.Pos(0, 0, 4) * bd.Rot(180, 0, 0) * bd.Pos(0, 0, 0) * q["cap_Ti2"]
flip = bd.Pos(0, 0, -flip.bounding_box().min.Z) * flip
check(vol(flip, J["lap_jig"]) < .02 and vol(flip, J["lap_presser"]) < .02, "lap jig takes the cap face down, its presser clears it")
ring_low = 4. - S.T - S.ROLL - .03 - S.RT
v = sum(vol(bd.Pos(0, 0, 8.4 - ring_low) * q[n], J["fillet_stand"]) for n in ("cap_Ti2", "mica_bar", "chip_Pt100", "leads_Pt100", "joints_Pt100", "leads_Pt1000", "joints_Pt1000")); check(v < .02, "fillet stand: face up, cap, chips and wires hang free, only the ring rests on it")
# the cap form as put together: disc on the pin, collar in the form's cone round it
form, collar, disc = J["cap_form"], J["cap_collar"] if 17 not in FAULT else ring(8, 4.55, 12, 16), cyl(4.5, S.PINTOP, S.PINTOP + S.T)
low = min(z for z in (e.Z for e in collar.vertices()) if any(abs(math.hypot(e.X, e.Y) - 4.55) < .01 and abs(e.Z - z) < .001 for e in collar.vertices()))
slip = next(i / 100 for i in range(1, 400) if vol(bd.Pos(i / 100, 0, 0) * disc, collar) > .0005 or i == 399)
check(low <= S.PINTOP - .15 and slip <= .07 and vol(disc, collar) < .001, f"cap form: collar's bore ends {S.PINTOP - low:.2f} below the disc on its pin (need 0.15), which can slip {slip:.2f} (0.07 at most)")
check(vol(collar, form) < .01 and vol(bd.Pos(0, 0, -.05) * collar, form) > .1 and vol(bd.Pos(.05, 0, 0) * collar, form) > .1 and vol(bd.Pos(0, 0, -.1) * collar, cyl(4.933, 9, 9.93) & form) < .02, "cap form: the collar sits in the cone and nowhere else, without play sideways")
gauge, pin = J["pin_gauge"], cyl(4, -10, S.PINTOP)
check(vol(gauge, form) < .01 and vol(gauge, pin) < .01 and vol(bd.Pos(0, 0, .05) * pin, gauge) > .5, f"pin gauge: on the form's top, its boss stops the pin at {S.PINTOP:g}, {S.PINTOP - 9.66:.2f} over the cone at the cap's edge")
done = bd.Pos(0, 0, S.PINTOP + S.T) * rest["cap_Ti2"]; done = bd.Pos(0, 0, S.PINTOP + S.T - done.bounding_box().max.Z) * done
press = bd.Pos(0, 0, S.PINTOP + S.T) * J["cap_presser"]
check(vol(done, form) < .02 and vol(done, pin) < .02 and vol(press, collar) < .01 and vol(press, bd.Pos(0, 0, 10) * collar) < .01, "cap form: the rolled rim lies on the cone; the presser goes through the collar, which lifts 10 clear of the rim")
# the push guide under the rig's 4.76 plate
guide = J["push_guide"] + (ring(8.9, 5, 0, 3.2) if 18 in FAULT else bd.Solid.make_box(1, 1, 1).move(bd.Location((0, 0, -200))))
plate = bd.Pos(0, 0, 2.38) * bd.Box(80, 80, 4.76) - cyl(9, -1, 6); dowel = cyl(4, -30, 3.9)
bad = [n for n in ("cap_Ti2", "ring_RTV106", "bead_at_glass") for p in (0, 1.0, 1.3) if n in (q := S.parts(p, 4.76)) and vol(guide, q[n]) > .01]
check(not bad and vol(guide, plate) < .01 and vol(guide, dowel) < .01 and vol(bd.Pos(.15, 0, 0) * guide, plate) > .05 and vol(bd.Pos(.15, 0, 0) * dowel, guide) > .05, "push guide: held by the plate's hole, holds the dowel on its axis, clear of cap and ring pressed 1.3 down" + "".join("; meets " + n for n in bad))
say("volumes mm3: " + ", ".join(f"{k} {rest[k].volume:.1f}" for k in ("stem_PEEK", "head_PEEK", "shell_PA12", "key_PA12", "lid_PA12")))
say("RESULT: " + ("PASS" if not fails else f"{fails} FAIL"))
f = os.path.join(HERE, "fit.txt")
if FAULT: sys.exit(1 if fails else 0)
if "--check" in sys.argv:
    same = open(f).read() == out.getvalue(); print("PASS fit.txt is this run" if same else "FAIL fit.txt is out of date"); sys.exit(1 if fails or not same else 0)
open(f, "w").write(out.getvalue()); sys.exit(1 if fails else 0)
