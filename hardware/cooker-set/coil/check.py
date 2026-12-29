#!/usr/bin/env python3
"""Checks the coil package against the coil study, the tank design and its own CAD. About 40 s.

Run: ~/.local/share/temper/cadenv/bin/python check.py [--break ring|platter|teeth|tail]     (--break plants one fault, which must fail; needs git branch study/coil-r1; prints PASS / FAIL / NOTE lines)
"""
import csv, hashlib, io, json, math, re, subprocess, sys
from pathlib import Path
sys.dont_write_bytecode = True
import numpy as np
import pyvista as pv
from scipy.special import ellipe, ellipk
from build123d import import_step
import cad as c

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tank"))
bad = 0


def check(name, ok, detail=""):
    global bad
    bad += not ok
    print(("PASS  " if ok else "FAIL  ") + name + (f": {detail}" if detail else ""))


note = lambda s: print("NOTE  " + s)
study = lambda p: subprocess.run(["git", "show", f"study/coil-r1:output/temper-coil-r1/{p}"], cwd=HERE, capture_output=True, check=True).stdout

# ---- 1. inductance and resistance of the kept turn, from the study's own results
free = json.loads(study("model/results/free_air.json"))["candidates"]
kept, r1 = free["R1_plus_spare"], free["R1"]
LF, LI = kept["L_free_uH"], kept["L_installed_uH"]
check("study models the kept turn itself", abs(LF - 89.9) < 0.1 and abs(LI - 84.6) < 0.1, f"{LF:.1f} uH free, {LI:.1f} uH installed (scaling R1 gives {r1['L_free_uH'] * LI / r1['L_installed_uH']:.1f}, 1 % low)")
check("same winding here", abs(c.turns(c.INNER) + c.turns(c.OUTER) - kept["turns"]) < 1e-6 and abs(c.OUTER[1] - kept["sections"][1]["r1"]) < 1e-6, f"{c.turns(c.INNER):.2f} + {c.turns(c.OUTER):.2f} = {kept['turns']:.2f} turns, last turn at r {c.OUTER[1]:.2f}")


def rings():
    out = []
    for s in (c.INNER, c.OUTER):
        n = int(c.turns(s))
        out += [(s[0] + c.pitch(s) * (j + 0.5), 1.0) for j in range(n)]
        f = c.turns(s) - n
        out.append((s[0] + c.pitch(s) * (n + f / 2), f))
    r, w = np.array(out).T
    return r / 1e3, w


def mutual(a, b, d):
    k2 = 4 * a * b / ((a + b) ** 2 + d * d)
    k = np.sqrt(k2)
    return 4e-7 * np.pi * np.sqrt(a * b) * ((2 / k - k) * ellipk(k2) - 2 / k * ellipe(k2))


r, w = rings()
R, S = np.meshgrid(r, r)
W = np.outer(w, w)
Lair = (W * mutual(R, S, np.where(R == S, 0.7788 * 1.2e-3, 0))).sum() * 1e6
cases = json.loads(study("model/results/free_air.json"))["cases"]
gain = cases["R43_free"]["L_uH"] / 58.66         # study: same bars, R43 winding; air-core filament sum 58.66 uH in TABLES.md
check("own filament sum times the study's ferrite gain", abs(Lair * gain / LF - 1) < 0.03, f"{Lair:.1f} uH without ferrite x {gain:.2f} = {Lair * gain:.1f} uH")
plate = [100 * (W * mutual(R, S, 2 * d / 1e3)).sum() * 1e6 / Lair for d in (100, 150, 300)]
check("a metal sheet 300 mm below shifts the reading by under 0.5 %", plate[2] < 0.5, "no-ferrite coil over a perfect sheet at 100 / 150 / 300 mm: -" + " / -".join(f"{p:.1f}" for p in plate) + " %")

length = sum(2 * math.pi * a * b for a, b in zip(r, w)) + 0.0130
lead = c.interface()["lead_exits"]
leads = sum(lead["length_from_winding"][k] for k in ("outer", "centre")) / 1e3
cut = length + sum(lead["leave_when_winding"][k] for k in ("outer", "centre")) / 1e3
sheet = 0.00281 / 0.3048 * 1.0197                 # Remington 260/38: 0.00281 ohm/ft maximum at 20 C, taken to 25 C
area = 260 * math.pi / 4 * 0.1007 ** 2
nominal = 0.017241 / area * 1.0197
rdc = [1e3 * x * (length + leads) + 1 for x in (nominal, sheet)]
prox = [x for x in kept["rac"] if x["T_C"] == 25 and x["f_kHz"] == 40][0]
check("winding length", abs(length - 9.98) < 0.15, f"{length:.2f} m wound + {leads:.2f} m of leads = {length + leads:.2f} m finished; {cut:.2f} m used with the spare")
check("spare on both leads", lead["leave_when_winding"]["centre"] - 430 >= 100 and lead["leave_when_winding"]["outer"] - 300 >= 100)
note(f"DC resistance with 260/38 wire at 25 C: {rdc[0]:.0f} mOhm from copper area, {rdc[1]:.0f} at the maker's maximum; limit 100. AC at 40 kHz adds {prox['R_ac_mohm'] - prox['R_dc_mohm']:.0f}")
check("DC resistance as expected is inside 100 mOhm", rdc[0] < 100, f"{rdc[0]:.0f} mOhm; wire at the maker's maximum would not pass" if rdc[1] > 100 else "")
trim = {(x["state"], x["pan"]): x for x in json.loads(study("model/results/trim_heating.json"))["rows"]}
ci = trim["R1_plus_spare", "cast_iron"]
t = (HERE.parent / "tank/coil-r1-tables.md").read_text()
row = {int(m[1]): float(m[2]) for m in re.finditer(r"\| R1 \| cast_iron \| (\d+) \| 240 \| ([\d.]+)", t)}
span = [ci["L_loaded_uH"] * row[k] / row[100] for k in (50, 300)]
check("cast-iron pan reading", ci["L_loaded_uH"] >= 41.5, f"{ci['L_loaded_uH']:.1f} uH expected, {span[0]:.0f} to {span[1]:.0f} over the assumed iron; ratio {ci['L_loaded_uH'] / LF:.2f}")
floor = 1e6 / ((2 * math.pi * 60e3 / 1.45) ** 2 * 0.375 * 0.9e-6) * 1e0 / 0.792
note(f"the 41.5 uH floor was derived for 0.50 uF; the same rule at 0.375 uF gives {floor:.0f} uH, which this coil misses. The firmware-loop runs in tank/loop_check.txt are the evidence used instead")
half = (LF - r1["L_free_uH"]) / 2
fit = json.loads(study("model/results/free_air.json"))["L_fit_coef_uH"]
ni, no = c.turns(c.INNER), c.turns(c.OUTER)
miss = 2 * fit["a_in2"] * ni + fit["b_inout"] * no
note(f"half a turn off the outside: -{half:.1f} uH. One inner turn missed: about -{miss:.1f} uH")
inner_share = (fit["a_in2"] * ni ** 2 + fit["b_inout"] * ni * no / 2) / (fit["a_in2"] * ni ** 2 + fit["b_inout"] * ni * no + fit["c_out2"] * no ** 2)
note(f"the centre lead crosses the whole inner section: up to {inner_share * 850:.0f} V peak between lead and winding, and {850 / kept['turns']:.0f} V per turn on average")

# ---- 2. capacitor board count if the inductance is off
import tank_design as td
print("      installed uH | parts on the second board: median W published / simulated, worst coil V rms, no-start share, at 24 A")
for L in (76, 80, 84.6, 90, 95):
    s = ""
    for n in (20, 15, 12, 10):
        a = {k: td.solve(d, L, 0.05 * n / (0.5 + 0.1 * n), 24.0) for k, d in td.SETS.items()}
        s += f" | {n}: {np.median(a['published']['wall']):4.0f}/{np.median(a['simulated']['wall']):4.0f} W {max(x['vcoil'].max() for x in a.values()):3.0f} V {np.mean(a['simulated']['i'] == 0):.3f}"
    print(f"      {L:5.1f}{s}")
a = td.solve(td.SETS["simulated"], 84.6, 0.375, 24.0), td.solve(td.SETS["published"], 84.6, 0.375, 24.0)
check("tank limits still as used here", max(x["vcoil"].max() for x in a) < 394 and max(x["coil"].max() for x in a) < 106, f"{max(x['vcoil'].max() for x in a):.0f} V rms, {max(x['coil'].max() for x in a):.0f} W in the winding")

# ---- 3. the former with the kept turn
import tempfile
with tempfile.NamedTemporaryFile(suffix=".step") as f:
    f.write(study("cad/out/former_R1_cnc.step")); f.flush()
    theirs = import_step(f.name)
solid, mine = import_step(str(HERE / "step/former_g11.step")), c.former()
vol = lambda s: sum(x.volume for w in (s if isinstance(s, list) else [s]) for x in w.solids()) if s else 0.0
diff = abs(vol(solid) + vol(mine) - 2 * vol(solid.intersect(mine)))
check("former_g11.step is this model", diff < 1, f"difference {diff:.3f} mm3 of {solid.volume:.0f}")
rest = c.ring(0, 200, -1, 20) - c.radial(-41, 81, 93, 26, c.ROOF - 0.1, 20) - c.ring(24, 33.5, -1, 20) - c.radial(-95, 25, 63, 32, -1, 20) - c.radial(-77, 25, 45, 21, -1, 20) - c.ring(c.WEB[0] - 0.1, c.WEB[1] + 0.1, c.ROOF - c.WEB[2] - 0.1, c.ROOF + 0.01)
a, b = solid & rest, theirs & rest
diff = abs(vol(a) + vol(b) - 2 * vol(solid & theirs & rest))
check("away from the sensor's slot, the lead's way, the second turn's teeth and the web between the sections it is the study's former", diff < 1, f"difference {diff:.3f} mm3")
# can a cutter get to the slot? straight up from its floor nothing may be in the way; the study's bore, along its own axis, was blocked
from build123d import Plane, Solid, Vector
er, et, sl = Vector(*c.P(1, -41)), Vector(*c.P(1, 49)), math.radians(15)
q0 = er * (max(c.crossings(c.INNER, -41)) + 3.2 + c.SLOT / 2 + 2.5 * math.sin(sl)) + Vector(0, 0, c.ROOF + 0.05)
d = et * -math.cos(sl) + er * math.sin(sl)
way = [Solid.make_cylinder(c.SLOT / 2 - 0.02, 40, Plane(origin=q0 + d * s, z_dir=(0, 0, 1))) for s in np.linspace(-2.5 + c.SLOT / 2, 9.9, 9)]
check("a 2.5 mm end mill reaches the whole slot from above", max(vol(solid & w) for w in way) < 0.01)
sl = math.radians(20)
d = et * -math.cos(sl) + er * math.sin(sl)
old = Solid.make_cylinder(1.25, 100, Plane(origin=er * (max(c.crossings(c.INNER, -41)) + 4.1 + 2.5 * math.sin(sl)) + d * 12.4 + Vector(0, 0, 7.2), z_dir=d))
check("and this test sees that the study's bore could not be drilled", vol(theirs & old) > 5, f"{vol(theirs & old):.1f} mm3 of rim in the drill's way")
hot = 1.266 * c.AC_MAX + 16                      # copper at 100 C over 25 C and the box's share, coil-r1-tables.md and tank_design.py
kept_w = json.loads((HERE / "interface.json").read_text())["electrical"]["winding_heat_max_W"]
check("a coil at the AC limit makes no more heat than the cooling is worked out for", abs(hot * 29.4 ** 2 / 1000 - kept_w) < 1, f"{hot:.0f} mOhm when hot, {hot * 29.4 ** 2 / 1000:.0f} W at the 29.4 A trip, {kept_w} taken by ../enclosure/layout.py")
tab = [(float(q["spoke_deg"]), q["section"], float(q["r_mm"])) for q in csv.DictReader(io.StringIO(study("cad/out/notch_table_R1.csv").decode()))]
mineN = c.notches()
allN = [(p, n, x) for p in c.SPOKES for n, s in (("inner", c.INNER), ("outer", c.OUTER)) for x in c.crossings(s, p)]
check("every crossing matches the study's notch table", len(tab) == len(allN) and all(any(p == q[0] and n == q[1] and abs(x - q[2]) < 0.002 for q in tab) for p, n, x in allN), f"{len(tab)} crossings, {len(mineN)} with a comb notch (the first turn has none)")
v, f = solid.tessellate(0.02, 0.1)
body = pv.PolyData(np.array([tuple(q) for q in v]), np.hstack([[3, *q] for q in f])).clean()
inside = lambda p: pv.PolyData(np.array(p, float)).select_interior_points(body)["selected_points"].astype(bool)
probe = inside([c.P(x + e, p, c.ROOF + 1.2) for p, _, x in mineN for e in (-1.2, 0, 1.2)])
teeth = inside([c.P(x + c.pitch(s) / 2, p, c.ROOF + 1.2) for p in c.SPOKES for s in (c.INNER, c.OUTER) for x in c.crossings(s, p) if 32 < x < s[1] - c.pitch(s)])
check("every notch is open in the machined part, with a tooth between neighbours", not probe.any() and teeth.all(), f"{len(mineN)} notches, {len(teeth)} teeth")
edge = c.OUTER[1] + c.WIRE / 2
check("kept turn clears the rim", c.RIM[0] - edge > 0.5, f"{c.RIM[0] - edge:.2f} mm; still over the bars, which end at r {c.BAR['r'][1]}")
prev = c.OUTER[1] - c.pitch(c.OUTER) * (1 - 9 / 360) + c.WIRE / 2
x = 118.05
check("outer lead drops inside the rim", x - c.SLEEVE / 2 > prev + 0.1 and x + c.SLEEVE / 2 <= c.RIM[0], f"sleeve {c.SLEEVE} mm at r {x}: {x - c.SLEEVE / 2 - prev:.2f} mm from the turn beside it, {c.RIM[0] - x - c.SLEEVE / 2:.2f} mm from the rim")
run = math.radians(9) * c.OUTER[1]
check("room for a 12 mm bend into the drop", run > 12, f"{run:.1f} mm from the last wound point to the drop")
a = np.radians(np.linspace(67, 103, 2001))
u = (a - a[0]) / (a[-1] - a[0])
rr = (c.INNER[0] + c.pitch(c.INNER) * (np.degrees(a) + 14 * 360 - c.INNER[2]) / 360) * (1 - (u - np.sin(2 * np.pi * u) / 2 / np.pi)) + (c.OUTER[0] + c.pitch(c.OUTER) * (np.degrees(a) - 90) / 360) * (u - np.sin(2 * np.pi * u) / 2 / np.pi)
d1, d2 = np.gradient(rr, a), np.gradient(np.gradient(rr, a), a)
curv = np.abs(rr ** 2 + 2 * d1 ** 2 - rr * d2) / (rr ** 2 + d1 ** 2) ** 1.5
check("crossover bends gently from the 67 to the 103 degree spoke", 1 / curv[5:-5].max() > 12, f"tightest radius {1 / curv[5:-5].max():.0f} mm, rule 12; the drawn 75 to 90 degree corner is sharper")
Q = np.array(c.centre_lead())
tt = np.diff(Q, axis=0); ll = np.linalg.norm(tt, axis=1); tt = tt / ll[:, None]
bend = np.arccos(np.clip((tt[1:] * tt[:-1]).sum(1), -1, 1)); k = bend > 1e-3
tight = (((ll[1:] + ll[:-1]) / 2)[k] / bend[k]).min()
check("centre lead bends no tighter than 12 mm", tight > 11.95, f"{tight:.1f} mm")
line = np.concatenate([np.linspace(p, q, 20) for p, q in zip(Q, Q[1:])])
from build123d import Solid as _S, Plane as _P
fault = sys.argv[sys.argv.index("--break") + 1] if "--break" in sys.argv else ""
ball = lambda pts, d: [_S.make_sphere(d / 2, _P(origin=tuple(p))) for p in pts]
meets = lambda bs, body: max(vol(b.intersect(body)) for b in bs)
balls = ball([p for p in line if p[2] > -3][::12], c.SLEEVE)
check("centre lead lies free in its way", meets(balls, solid) < 0.01 and min(b.distance_to(c.bar(p)) for b in balls for p in (-113, -77, -41)) > 0.5, "3.6 sleeve against former and bars")
wind = lambda q: c.INNER[0] + c.pitch(c.INNER) * (q - c.INNER[2]) / 360
aa = np.arange(c.start_angle() + 200, c.INNER[3], 0.5); wr = wind(aa); aa = np.radians(aa)
apart = lambda xy: min(np.sqrt(((np.c_[xy, np.full(len(xy), c.ROOF + c.WIRE / 2)] - p) ** 2).sum(1)).min() for p in line) - (c.SLEEVE + c.WIRE) / 2
air = apart(np.c_[wr * np.cos(aa), wr * np.sin(aa)])
check("and under the turns it passes", air > 0.3 and line[:, 2].max() <= c.ROOF + c.WIRE / 2 + 1e-9, f"{air:.2f} mm of air besides the sleeve; nothing of it is above the winding")
# a taut wire runs straight from tooth to tooth: over the lead's slot there is no first turn inside it
at2 = (-149, -113, -77, -41, -5)
body2 = theirs if fault == "teeth" else solid                                               # the study's former has no such teeth
stand = [body2.is_inside(c.Vector(*c.P(wind(q + 360) - 1.45, q, c.ROOF + 1.2))) for q in at2[1:]]
pts = np.array([c.P(wind(q + 360) - 0.2, q)[:2] for q in at2])
taut = np.concatenate([np.linspace(a, b, 60) for a, b in zip(pts, pts[1:])])
check("second turn has a tooth inside it at the spokes beside the slot, and pulled tight it clears the lead", all(stand) and apart(taut) > 0.3, f"{sum(stand)} of 4 teeth stand; {apart(taut):.2f} mm of air to the sleeve")
bridge = inside([(u * math.cos(math.radians(-95)) - v * math.sin(math.radians(-95)), u * math.sin(math.radians(-95)) + v * math.cos(math.radians(-95)), z) for u, v, z in ((59.5, 3.4, 5.5), (59.5, 0.5, 2.0), (59.5, 6.5, 2.0), (59.5, 3.4, 2.0))])
check("the block near r 60 stands round the lead on three sides", list(bridge) == [True, True, True, False])
ring_, plat = c.first_turn_ring(-24 if fault == "ring" else 0), c.platter(fault != "platter")
check("the first-turn ring stays off the lead", meets(balls, ring_) < 0.01 and vol(ring_.intersect(solid)) < 0.01)
Y = np.array(c.tail()) - (0, 0, 4.0 if fault == "tail" else 0); tb = ball(Y, c.SLEEVE); Ly = np.linalg.norm(np.diff(Y, axis=0), axis=1).sum()
check("while winding the lead's tail lies free in the platter, below the winding", meets(tb, plat) < 0.01 and meets(tb, solid) < 0.01 and Ly > 520 and Y[:, 2].max() + c.SLEEVE / 2 < c.ROOF, f"room for {Ly:.0f} mm, 520 wanted")
low = Y[:, 2].min() - c.SLEEVE / 2 + c.PLATE
check("and stands clear of the board under the platter", low > 0.5, f"{low:.1f} mm")
check("glass clears the coil", c.GLASS_Z - c.COMB_TOP >= 4.3, f"comb top z {c.COMB_TOP}, glass z {c.GLASS_Z}: {c.GLASS_Z - c.COMB_TOP:.1f} mm")
for od in (2.29, 2.40, 2.45, 2.55):
    teeth = c.pitch(c.OUTER) - od - 0.2
    if od == 2.29:
        check("2.29 mm wire (0.090 in, 260/38) fits the former as drawn", od < 2.6, f"{2.6 - od:.2f} mm of play in the 2.6 mm notch, so up to {(2.6 - od) / 2:.2f} mm off radius")
note(f"outer teeth are {c.pitch(c.OUTER) - 2.6:.2f} mm thick machined, {c.pitch(c.OUTER) - 2.7:.2f} mm printed. Wire over 2.5 mm needs a re-cut")

# ---- 3b. the air jets under the former (enclosure/jet_plate.svg is drawn with the coil's (x, y) at (AX - y, AY - x), AX and AY from layout.py)
AX, AY = map(float, re.search(r"^AX, AY = ([\d.]+), ([\d.]+)", (HERE.parent / "enclosure/layout.py").read_text(), re.M).groups())
JETS = json.loads((HERE.parent / "enclosure/cut/frame.json").read_text())["jet"]; JR = JETS["d"] / 2
svg = HERE.parent / "enclosure/jet_plate.svg"
holes = [(AY - float(q[1]), AX - float(q[0])) for q in re.findall(rf'<circle cx="([-\d.]+)" cy="([-\d.]+)" r="{JR}"', svg.read_text())] if svg.exists() else []
ring3 = [(0, 0)] + [(q * math.cos(a), q * math.sin(a)) for q in (JR / 2, JR) for a in np.arange(12) * math.pi / 6]


def blocked(pts):
    """Which points lie under the machined former's body or a bar, anywhere from the plate up to the winding."""
    x, y = np.array([q[:2] for q in pts]).T
    hit = np.zeros(len(x), bool)
    for z in (0.1, 1, 3, 5.5):
        hit |= inside(np.c_[x, y, np.full_like(x, z)])
    for q in np.radians(c.SPOKES):
        along = x * np.cos(q) + y * np.sin(q)
        hit |= (along >= c.BAR["r"][0]) & (along <= c.BAR["r"][1]) & (abs(y * np.cos(q) - x * np.sin(q)) <= c.BAR["w"] / 2)
    return hit


check("jet plate read", len(holes) == len(JETS["holes"]) > 100, f"{len(holes)} holes of {JETS['d']} mm")
check("the blocking test itself works", list(blocked([c.P(60, -113), c.P(121.5, -95 + 5), c.P(130, 45), c.P(60, -59)])) == [True, True, True, False], "bar, rim and lug seen; open gap seen as open")
under = [h for h in holes if np.hypot(*(np.array(c.centre_lead())[:, :2] - h).T).min() < 3 or np.hypot(*(np.concatenate([np.linspace(p, q, 20) for p, q in zip(c.centre_lead(), c.centre_lead()[1:])])[:, :2] - h).T).min() < c.SLEEVE / 2 + JR]
check("no jet lies under the centre lead", not under)
shut = [h for h, s in zip(holes, blocked([(h[0] + dx, h[1] + dy) for h in holes for dx, dy in ring3]).reshape(len(holes), -1)) if s.any()]
check("former, bars and lugs leave every jet open", holes and not shut, f"{len(holes) - len(shut)} of {len(holes)} clear over their whole width")
rr = [math.hypot(*h) for h in holes]
aim = [r for r in rr if c.INNER[0] < r < c.INNER[1] or c.OUTER[0] < r < c.OUTER[1]]
check("every jet is aimed at the winding", len(aim) == len(holes), f"{sum(r < 84 for r in rr)} under the inner section, {sum(r > 92 for r in rr)} under the outer")
# each pocket between two spokes is closed by the hub, rim and spokes standing on the plate: the air leaves up between the turns
X, Y = np.meshgrid(np.arange(-120, 120.1, 0.5), np.arange(-120, 120.1, 0.5))
rad2 = np.hypot(X, Y)
opened = (rad2 > 26.2) & (rad2 < 120)
for q in np.radians(c.SPOKES):                                           # spokes are 19.2 wide
    opened &= ~((X * np.cos(q) + Y * np.sin(q) > 0) & (np.abs(Y * np.cos(q) - X * np.sin(q)) < 9.6))
free_pts = rad2[opened]
gapf = lambda r: (1 - c.WIRE / c.pitch(c.INNER)) if r < 83.8 else 0.0 if r < 92.2 else 1 - c.WIRE / c.pitch(c.OUTER)
out_area, jet_area = sum(map(gapf, free_pts)) * 0.25, len(holes) * math.pi * JR ** 2
ringed = np.c_[X[opened], Y[opened]][(free_pts > 83.8) & (free_pts < 92.2)]
through = (~inside(np.c_[ringed, np.full(len(ringed), c.ROOF - c.WEB[2] / 2)])).sum() * 0.25          # what the web leaves open: its edges, the lead's way
check("the web closes the ring between the sections", through < 0.2 * out_area, f"{through / 100:.1f} cm2 left open of 30, {100 * through / (through + out_area):.0f} % of all ways up; the cooling sum lets 20 % of the air miss the turns")
check("the air has room to leave between the turns", out_area > 5 * jet_area, f"{out_area / 100:.0f} cm2 of gaps between the turns, against {jet_area / 100:.1f} cm2 of jets")

# ---- 4. interface.json says what the CAD says
j = json.loads((HERE / "interface.json").read_text())
check("interface.json is current", j == json.loads(json.dumps(c.interface())))
bb = solid.bounding_box()
check("its sizes match the machined former", abs(bb.max.Z - j["height_stack_z"]["comb_top"]) < 1e-3 and abs(bb.size.X - j["outer_diameter"]["former_rim"]) < 0.01 and abs(bb.min.Z) < 1e-6, f"{bb.size.X:.1f} x {bb.size.Y:.1f} x {bb.size.Z:.1f} mm")
hole = [solid.is_inside(c.Vector(*c.P(c.LUG_R + e, p, 1))) for p in c.LUGS for e in (0, 1.6, 1.8)]
check("its mounting holes are there", hole == [False, False, True] * 4, "4 x 3.4 mm at r 127")

# ---- 5. printed parts and the jig
parts = c.print_parts()
check("printed files present", {p.stem for p in (HERE / "print").glob("*.stl")} == set(parts), f"{len(parts)} files")
for k, s in parts.items():
    m = pv.read(HERE / f"print/{k}.stl").clean()
    x0, x1, y0, y1, z0, z1 = m.bounds
    b = s.bounding_box()
    down = m.compute_normals(cell_normals=True, point_normals=False)
    onbed = down.compute_cell_sizes()
    flat = onbed["Area"][(down["Normals"][:, 2] < -0.99) & (m.cell_centers().points[:, 2] < 0.01)].sum()
    ok = m.n_open_edges == 0 and m.is_manifold and abs(m.volume / s.volume - 1) < 0.01 and max(x1 - x0, y1 - y0, z1 - z0) <= 256 and abs(z0) < 1e-3 and flat > 150
    check(f"{k}.stl", ok, f"watertight, {x1 - x0:.0f} x {y1 - y0:.0f} x {z1 - z0:.0f} mm, {m.volume / 1e3:.0f} cm3, {flat / 100:.0f} cm2 on the bed")
J, B = c.jig(), c.bought()
J["former_practice"] = c.former(clearance=0.3)
everything = {**J, **B}
clash, names = [], list(everything)
for i, p in enumerate(names):
    for q in names[i + 1:]:
        A, D = everything[p].bounding_box(), everything[q].bounding_box()
        if all(getattr(A.min, e) < getattr(D.max, e) - 1e-3 and getattr(D.min, e) < getattr(A.max, e) - 1e-3 for e in "XYZ"):
            v = vol(everything[p].intersect(everything[q]))
            if v > 0.5:
                clash.append(f"{p}/{q} {v:.1f} mm3")
check("nothing overlaps in the assembled jig", not clash, ", ".join(clash) or f"{len(names)} parts")
turned = [q for q in ("gate_post_1", "gate_post_2") if J[q].bounding_box().min.Y < 142.5]
check("the platter turns freely", not turned, "corner sweep r 142, first fixed part at y %.0f" % min(J[q].bounding_box().min.Y for q in ("gate_post_1", "gate_post_2")))
wrong = [q for q in (90, 180, 270) if vol(J["platter"].intersect(c.Rot(0, 0, q) * J["former_practice"])) < 1]
check("the former seats only one way round", not wrong)
steel = c.GATE_Y - 29 - c.OUTER[1]
check("nearest steel to the winding is 150 mm or more", steel >= 150, f"{steel:.0f} mm, the gate screws")
rad = c.BAR_D / 2
check("gate bar respects the 12 mm bend rule", rad >= 12, f"r {rad:.1f}")
print("all checks pass" if not bad else f"{bad} FAILED")
sys.exit(bool(bad))
