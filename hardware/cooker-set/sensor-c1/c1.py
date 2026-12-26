#!/usr/bin/env python3
"""The sprung pan sensor C1, fitted to this box. ~/.local/share/temper/cadenv/bin/python c1.py [--check] [--break]      about 40 s
cartridge_r3.py is the sensor study's own model, unchanged. Here its lower end is changed: the body is 2 mm shorter and the six wires leave sideways, toward the front.
Checks it against the box's parts as cut and printed (enclosure/), then writes step/ (own frame: Z 0 = the rim that bears on the glass) and summary.txt. --check compares, --break lowers it 3 mm and must fail."""
import io, json, math, os, sys
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "../enclosure")]
CHECK, BREAK = "--check" in sys.argv or "--break" in sys.argv, "--break" in sys.argv
import build123d as bd
import cartridge_r3 as R
import box as M
import dims as D
import ezdxf

T = 106.0                                                # its study's glass underside
R.DIM.update(body_bot=76.0, splice_z=(77.0, 80.0))       # was 74 and (75, 80): the straight-down strain relief is gone
EXIT, SLOT_W, SLOT_Z = 330.0, 3.8, (76.8 + 0.2, 79.4)    # degrees in its own frame, 90 from both bayonet slots; for two layers of three wires
OWN = lambda s: bd.Pos(-R.SX, -R.SY, -T) * s
out, fails = io.StringIO(), 0


def say(t):
    print(t); out.write(t + "\n")


def check(ok, t):
    global fails
    fails += not ok
    say(("PASS " if ok else "FAIL ") + t)


def sensor(travel):
    """{name: solid} in its own frame."""
    q = {p["name"].replace("sensor_r3_", ""): p["shape"] for p in R.r3_cartridge(travel)}
    for n in ("cable_strain_relief_PEEK", "pigtail_6x_M22759_12_ALLOCATION"):
        q.pop(n)
    slot = R._radial_box(EXIT, 5.5, 9.0, SLOT_W, *SLOT_Z)
    wires = R._radial_box(EXIT, 3.0, 9.0, 3.4, SLOT_Z[0] + 0.1, SLOT_Z[1] - 0.1)
    # the key that keeps the wave spring's gap: 0.4 high, was 1.0 and met the plate when the body is held down for the turn
    key = lambda z0: bd.Pos(R.SX + 20.4, R.SY, (z0 + 94.0) / 2) * bd.Box(2.0, 1.2, 94.0 - z0)
    q["body_PI"] = q["body_PI"] - slot - key(93.0) + key(93.6)
    q["splice_potting"] = (q["splice_potting"] + R._radial_box(EXIT, 5.5, 8.0, SLOT_W, *SLOT_Z)) - wires
    q["bottom_plug_PEEK"] = R._cyl(6.1, 76.0, 77.0)
    q["wires_6x_AWG26"] = wires
    return {n: OWN(s) for n, s in q.items()}


SHARE = {("post_polyimide", "stop_collar_PI"): 0.5}
place = lambda s: bd.Pos(D.AY, D.AX, D.GZ - (3 if BREAK else 0)) * bd.Rot(0, 0, D.EYE_TURN) * s
vol = lambda a, b: sum(s.volume for w in ((lambda c: c if isinstance(c, list) else [c] if c else [])(a & b)) for s in w.solids())

rest, down = sensor(0.0), sensor(0.6)
say(f"C1 in the box: glass underside {D.GZ:.0f}, jet plate {D.PLATE - 3.2:.1f} to {D.PLATE:.0f}. Heights are above the base's top.")
bad = [n for n, s in rest.items() if len(s.solids()) != 1 or not all(q.is_valid for q in s.solids())]
check(not bad, "every part is one sound solid" + "".join(": " + n for n in bad))

# the box round it
c, p, b = M.custom(), M.printed(), M.bought()
drop = {"sensor_dish", "pan_sensor", "sensor_sponge", "glass", "silicone"}
near = {n: s for n, s in {**c, **p, **b}.items() if n not in drop}
glass = b["glass"] - M.C(D.AX, D.AY, 0, 200, 9)
near["drilled glass"] = glass
all_ = {n: place(s) for n, s in rest.items()}
q = bd.Compound([s for s in all_.values()]).bounding_box()
lo, hi = q.min.Z, q.max.Z
hits = []
for n, s in near.items():
    k = s.bounding_box()
    if min(k.max.X, q.max.X) - max(k.min.X, q.min.X) < 0.01 or min(k.max.Y, q.max.Y) - max(k.min.Y, q.min.Y) < 0.01 or min(k.max.Z, hi) - max(k.min.Z, lo) < 0.01:
        continue
    for m, t in all_.items():
        v = vol(t, s)
        if v > 0.05:
            hits.append(f"{m} in {n}: {v:.2f} mm3")
check(not hits, "nothing of it touches the box's parts, glass drilled 18" + "".join("; " + h for h in hits))
low = place(rest["body_PI"]).bounding_box().min.Z
under = max(s.bounding_box().max.Z for n, s in near.items() if n in ("shield", "cover"))
check(low - under >= 2.0, f"its lowest point is {low - under:.1f} over the sheet on the shield; need 2 for the heights to come out wrong")
flange = D.GZ + 94 - T - D.PLATE
check(0.8 <= flange <= 1.2, f"its flange floats {flange:.2f} over the jet plate: the wave spring was made for 1.0")
lug = D.PLATE - 3.2 - (D.GZ + 89.5 - T)
check(0.2 <= lug <= 0.6, f"its three lugs sit {lug:.2f} under the jet plate; the locking bump is 0.5 high and stands in the plate's dimple")

# in through the notches, then the turn; the glass goes on afterwards
jet, body = c["jet_plate"], rest["body_PI"]
hub = b["coil_former"]
way = []
for h in (12, 8, 4, 2, 0):
    s = bd.Pos(D.AY, D.AX, D.GZ + h) * bd.Rot(0, 0, D.EYE_TURN + 60) * body
    v = vol(s, jet) + vol(s, hub)
    way.append((f"drop {h}", v))
for a in (45, 30, 15, 0):
    s = bd.Pos(D.AY, D.AX, D.GZ - 0.5) * bd.Rot(0, 0, D.EYE_TURN + a) * body
    way.append((f"turn {a}", vol(s, jet) + vol(s, hub)))
odd = [f"{n}: {v:.2f}" for n, v in way if v > 0.05]
check(not odd, "from above, held 0.5 down, it drops through the notches and turns 60 degrees free of plate and former" + "".join("; " + q for q in odd))

# wires to the front, under the jet plate
a = math.radians(EXIT + D.EYE_TURN)
check(abs(math.sin(a) + 1) < 1e-6, "its wires leave straight to the front")
zw = D.GZ + sum(SLOT_Z) / 2 - T
g0, g1, gd = D.WIRE_GAP
ztop = D.PLATE - 6.7
run = M.fuse([M.B(24, D.AX - 8.5, D.AY - 2.5, D.AY + 2.5, zw - 1.5, zw + 1.5), M.B(24, 28, D.AY - 2.5, (g0 + g1) / 2 + 2.5, zw - 1.5, zw + 1.5), M.B(24, 28, (g0 + g1) / 2 - 2.5, (g0 + g1) / 2 + 2.5, zw - 1.5, ztop), M.B(D.F["SHIELD"][0] - 2, 28, g0 + 2, g1 - 2, ztop - 2.5, ztop)])
stop = [n for n, s in near.items() if vol(run, s) > 0.05]
check(not stop, f"a clear way {run.bounding_box().size.Y:.0f} long to the front edge at height {zw:.1f}, {(g0 + g1) / 2 - D.AY:.0f} to the right along it, then up and out through the skirt's notch" + "".join("; " + n for n in stop))
tank = {n: b[n] for n in ("winding", "lug_J2", "lug_J5", "post_J2", "post_J5")}
ferrite = bd.Pos(D.AY, D.AX, D.PLATE) * (bd.Pos(0, 0, 2.5) * bd.Cylinder(119.5, 5) - bd.Pos(0, 0, 2.5) * bd.Cylinder(29.5, 6))
tank["ferrite, as a full ring"] = ferrite
cold = {n: all_[n] for n in ("rim_NTC_Semitec_104GT2", "wires_6x_AWG26", "ntc_lead_ALLOCATION", "Pt100_chip_IST_P0K1202", "lead_sleeve_PTFE_ALLOCATION")}
cold["wires to the front"] = run
g = min((s.distance_to(t), n, m) for n, s in cold.items() for m, t in tank.items())
check(g[0] >= 8, f"straight distance from its wires to the coil's live parts: {g[0]:.1f} ({g[1]} to {g[2]}), need 8; solid plastic is not counted")
g = min((all_[n].distance_to(t), n, m) for n in ("wave_spring_A286", "spring_A286") for m, t in tank.items())
say(f"  -- nearest loose metal: {g[1]} {g[0]:.1f} from {g[2]}. It touches no wire; its study adds the second gap (13 in all). For the reviewer")

# stroke
top = place(rest["disc_Si3N4"]).bounding_box().max.Z - (D.GZ + D.GT)
flush = place(down["disc_Si3N4"]).bounding_box().max.Z - (D.GZ + D.GT)
check(abs(top - 0.6) < 0.02 and abs(flush) < 0.02, f"its disc stands {top:.2f} above 4.0 glass and is level with it when pressed {0.6}; it can go 2.2 down")
say(f"  -- the glass must be 4.00 +-0.03 round the hole; Vollrath's is taken at 3.8 to 4.3. For other glass: shim or remake the post by the difference")

# field: eddy heat from eye.txt, this coil over this shield
B = {}
for ln in open(os.path.join(HERE, "eye.txt")):
    if ln.startswith(("no pan", "pan")):
        k, v = ln.rsplit("|", 1)
        B[k.strip()] = dict((x.split("=")[0], float(x.split("=")[1])) for x in v.split())
import re
w, rho = 2 * math.pi * 60e3, 9.1e-7
helix = lambda mt: w ** 2 * (mt * 1e-3) ** 2 * math.pi * (0.25e-3) ** 4 / 8 / rho * 7 * math.pi * 8e-3
wave = lambda mt: w ** 2 * (mt * 1e-3) ** 2 * 0.2e-3 * (2e-3) ** 3 / 24 / rho * 2 * math.pi * 20.35e-3
gsp = 15 * math.pi * 0.5e-3 * 7 * math.pi * 8e-3
for k in ("no pan", "pan"):
    s, r = max(v["spring_top"] for n, v in B.items() if n.startswith(k)), max(v["wave_spring"] for n, v in B.items() if n.startswith(k))
    check(helix(s) / gsp < 5, f"{k}, 28 A, 60 kHz: {s:.1f} mT at its spring, {1e3 * helix(s):.1f} mW, {helix(s) / gsp:.1f} K warmer; wave spring {r:.1f} mT, {1e3 * wave(r):.0f} mW")

# error from heat lost to the cooler air below: G_cold and h_c from the study
S = json.load(open(os.path.join(HERE, "study/thermal-axisym.json")))
G = max(v["G_cold_mW_K"] for v in S["leak_split_G4"].values()) * 1e-3
for h, what in ((888, "rough cast iron"), (3542, "brushed steel")):
    gc = h * math.pi / 4 * (7.6e-3) ** 2
    for t in (100, 250):
        say(f"  -- {what}, pan {t} C, air under the plate 40 C: reads {G * (t - 40) / (gc + G):.1f} K low before the firmware's correction")
say("  -- parts' temperatures under a 260 C pan were worked out for hotter air (130 to 140 C) in its study, so they are on the safe side here. Hottest: " + ", ".join(f"{n} {S['worst_by_part'][k]['max']:.0f}" for n, k in (("chip bond", "chip_bond"), ("body's collar", "body_PI"), ("seal ring", "static_gasket_FFKM"), ("wiper", "wiper_FFKM"))))

MADE = {"disc": "disc_Si3N4", "post": "post_polyimide", "body": "body_PI", "stop_collar": "stop_collar_PI", "wiper": "wiper_FFKM", "seat_cup": "seat_cup_PEEK", "spring_washer": "spring_washer_bayonet_PEEK", "bottom_plug": "bottom_plug_PEEK"}
vols = {n: round(rest[k].volume, 2) for n, k in MADE.items()}
say("volumes, mm3: " + ", ".join(f"{n} {v}" for n, v in vols.items()))
say("RESULT: " + ("PASS" if not fails else f"{fails} FAIL"))
if CHECK:
    same = open(os.path.join(HERE, "summary.txt")).read() == out.getvalue()
    if not BREAK:
        print("PASS summary.txt is this run" if same else "FAIL summary.txt is out of date")
    sys.exit(1 if fails or not same else 0)
open(os.path.join(HERE, "summary.txt"), "w").write(out.getvalue())
if not fails:
    for n, k in MADE.items():
        s = rest[k]
        bd.export_step(s.solids()[0], os.path.join(HERE, "step", n + ".step"))
    bd.export_step(bd.Compound(children=[s for s in rest.values()]), os.path.join(HERE, "step/assembly.step"))
    k = bd.Pos(D.AY, D.AX, 0)
    bd.export_step((bd.Pos(-D.AY, -D.AX, -D.GZ) * glass).solids()[0], os.path.join(HERE, "step/glass_drilled.step"))
sys.exit(1 if fails else 0)
