"""Checks for box.py: every pair of parts, exact solids. Then the files."""
import itertools, json, math, os, shutil, sys, tempfile, zipfile
import build123d as bd
import dims as D
from dims import F, X0, X1, Y0, Y1, OUT, DZ, TOP

fails = 0
SOL = {}
# pairs that touch or go into each other on purpose, with the most they may share (mm3)
MEANT = {
    ("board_power", "back_plate"): 100,             # four tabs 0.09 into it as modelled: the soft insulating strip and the leads' play take that up
    ("board_power", "sink_plate"): 1e9,             # the transistors' tabs lie on the plate; board and plate edges were checked in layout.py
    ("board_power", "board_standoffs"): 200, ("board_power", "tray_stacks"): 200, ("board_power", "post_J2"): 1e9, ("board_power", "post_J5"): 1e9,
    ("board_panel", "display"): 1e9,                # its pin row goes through the display's board
    ("knob", "knob_plug"): 5, ("coil_former", "winding"): 1e9, ("sink_plate", "thermo_sink"): 5, ("tray_stacks", "earth_stud"): 5,
    ("cable_J14_J16", "lead_air_bead"): 1e9, ("cable_J14_J16", "board_power"): 1e9, ("cable_J14_J16", "board_controller"): 1e9, ("lead_air_bead", "board_controller"): 1e9, ("lead_air_bead", "air_bead"): 1e9,      # leads that lie on each other and end in the boards' plugs
    ("prog_plug", "prog_lead"): 1e9, ("prog_plug", "prog_pins"): 1e9, ("prog_socket", "prog_lead"): 1e9, ("sounder", "sound_lead"): 1e9, ("board_controller", "sound_lead"): 1e9, ("board_controller", "prog_pins"): 5,
    ("board_power", "thermo_sink"): 1e9, ("base", "board_power"): 40,   # the transistors' leads, before they are cut off 3 under the board
}


def least(a, b):
    """What two parts may share unmeant. A board's pin or peg on a printed part is under 0.5 mm3 and still keeps the board from going in."""
    return 0.05 if "board" in a + b else 0.5


def check(ok, text):
    global fails
    fails += not ok
    print(("PASS " if ok else "FAIL ") + text)


BOX6 = {}


def six(q):
    """Bounding box of a solid, kept: asking twice is slow."""
    k = id(q)
    if k not in BOX6:
        b = q.bounding_box()
        BOX6[k] = (q, (b.min.X, b.max.X, b.min.Y, b.max.Y, b.min.Z, b.max.Z))
    return BOX6[k][1]


def shared(a, b, lift=0.0):
    """Volume two parts share, the first one raised by lift."""
    v = 0.0
    for p in SOL[a]:
        i = six(p)
        for q in SOL[b]:
            j = six(q)
            if any(min(i[k + 1] + (lift if k == 4 else 0), j[k + 1]) - max(i[k] + (lift if k == 4 else 0), j[k]) < 0.02 for k in (0, 2, 4)):
                continue
            c = (bd.Pos(0, 0, lift) * p if lift else p) & q
            if c is not None:
                v += sum(s.volume for w in (c if isinstance(c, list) else [c]) for s in w.solids())
    return v


def shared_slab(slab, p):
    c = slab & p
    return 0.0 if c is None else sum(s.volume for w in (c if isinstance(c, list) else [c]) for s in w.solids())


def measured(s):
    """Volume, surface, bounding box and centre of a solid."""
    b, c = s.bounding_box(), s.center(bd.CenterOf.MASS)
    return [s.volume, s.area, b.min.X, b.max.X, b.min.Y, b.max.Y, b.min.Z, b.max.Z, c.X, c.Y, c.Z]


def measured_stl(path):
    """The same from a binary STL's triangles."""
    import numpy as np
    raw = open(path, "rb").read()
    n = int.from_bytes(raw[80:84], "little")
    assert len(raw) == 84 + 50 * n and n, "not a whole binary STL"
    v = np.frombuffer(raw[84:], np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]))["v"].astype(float)
    six_ = np.einsum("ij,ij->i", v[:, 0], np.cross(v[:, 1], v[:, 2]))
    lo, hi = v.min((0, 1)), v.max((0, 1))
    return [six_.sum() / 6, np.linalg.norm(np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]), axis=1).sum() / 2, lo[0], hi[0], lo[1], hi[1], lo[2], hi[2], *((v.sum(1) * six_[:, None]).sum(0) / 4 / six_.sum())]


def differs(got, want, stl):
    """What a file has that the part has not; an STL's flats cut its curves a little short."""
    out = []
    for name, i, tol in (("volume", 0, (4e-3 if stl else 1e-5) * abs(want[0]) + 0.5), ("surface", 1, (1e-2 if stl else 1e-4) * want[1] + 0.5)):
        if abs(got[i] - want[i]) > tol:
            out.append(f"{name} {got[i]:.0f}, the part has {want[i]:.0f}")
    if max(abs(a - b) for a, b in zip(got[2:8], want[2:8])) > 0.06:
        out.append("bounding box")
    if max(abs(a - b) for a, b in zip(got[8:], want[8:])) > (0.15 if stl else 0.02):
        out.append("centre")
    return out


def on_disk(parts, root, stl=True):
    """Opens each file and measures it against the part."""
    bad = []
    for n, s in parts.items():
        want = measured(s)
        for f in [f"step/{n}.step"] + ([f"print/{n}.stl"] if stl and n != "deck" else []):
            try:
                q = os.path.join(root, f)
                d = differs(measured_stl(q) if f.endswith("stl") else measured(bd.import_step(q)), want, f.endswith("stl"))
            except Exception as e:
                d = [f"cannot be read ({type(e).__name__})"]
            if d:
                bad.append(f"{f}: {', '.join(d)}")
    return bad


SENT = ("2-printed-parts-mjf", "3-laminate-g10-g11", "4-metal", "5-plastic-mica-film")


def in_send(send, parts, here):
    """How many part files the makers' folders hold, zip files included, and which differ from ours, or are missing."""
    n, bad, seen = 0, [], set()
    for d in SENT:
        for f in sorted(os.listdir(os.path.join(send, d))):
            p = os.path.join(send, d, f)
            if f.endswith(".zip"):
                with zipfile.ZipFile(p) as z:
                    inside = {k: z.read(k) for k in z.namelist()}
            else:
                inside = {f: open(p, "rb").read()}
            for k, data in inside.items():
                if k.endswith((".step", ".dxf", ".stl")):
                    src = [q for q in (os.path.join(here, "step", k), os.path.join(here, "cut", k), os.path.join(here, "../coil/step", k)) if os.path.exists(q)]
                    n += 1; seen.add(k)
                    if len(src) != 1 or open(src[0], "rb").read() != data:
                        bad.append(f"{d}/{k}")
    bad += [f"{k}.step is not in SEND" for k in parts if f"{k}.step" not in seen]
    return n, bad + [f"{f} is not in SEND" for f in sorted(os.listdir(os.path.join(here, "cut"))) if f.endswith(".dxf") and f not in seen]


def files(parts, here):
    """Every STEP and STL on disk, every copy of them and of the DXF files in ../SEND; then planted faults, which must be found."""
    import faults
    bad = on_disk(parts, here)
    made = json.load(open(os.path.join(here, "step/machined.json")))              # machined.py --check opens those
    odd = [f for f in os.listdir(os.path.join(here, "step")) if f.endswith(".step") and f[:-5] not in parts and f[:-5] not in made] + [f for f in os.listdir(os.path.join(here, "print")) if f.endswith(".stl") and f[:-4] not in parts]
    check(not bad and not odd, f"every STEP and STL file on disk, opened and measured (volume, surface, bounding box, centre), is the part drawn here: {len(parts)} parts" + "".join("; " + b for b in bad[:6]) + "".join(f"; {f} belongs to no part" for f in odd))
    n, bad = in_send(os.path.join(here, "../SEND"), parts, here)
    check(not bad, f"every STEP and DXF file in SEND/ for those makers, {n} of them, is byte for byte the measured one here" + "".join("; " + b for b in bad[:6]) + (" (run send.py)" if bad else ""))
    missed = []
    for name, (jobs, _, _) in faults.FAULTS.items():
        jobs = [j for j in jobs if not j[0].endswith(".dxf") and not j[0].startswith("seal:")]                 # cut.py --check compares the DXF files; bought foam has none
        with tempfile.TemporaryDirectory() as t:
            os.makedirs(t + "/step"); os.makedirs(t + "/print")
            for f, change in jobs:
                bd.export_step(change(parts[f]), f"{t}/step/{f}.step")
                got = on_disk({f: parts[f]}, t, stl=False)
                print(f"  planted, {name}: " + (got[0][:150] if got else "NOT FOUND"))
                missed += [] if got else [name]
    with tempfile.TemporaryDirectory() as t:
        os.makedirs(t + "/step"); os.makedirs(t + "/print")
        shutil.copy(os.path.join(here, "step/rear_sill.step"), t + "/step")
        bd.export_stl(faults.BLOCK(None), t + "/print/rear_sill.stl")
        got = on_disk({"rear_sill": parts["rear_sill"]}, t)
        print("  planted, swap rear_sill.stl: " + (got[0][:150] if got else "NOT FOUND")); missed += [] if got else ["swap rear_sill.stl"]
        os.remove(t + "/print/rear_sill.stl")
        got = on_disk({"rear_sill": parts["rear_sill"]}, t)
        print("  planted, rear_sill.stl missing: " + (got[0][:150] if got else "NOT FOUND")); missed += [] if got else ["missing file"]
    with tempfile.TemporaryDirectory() as t:
        for d in SENT:
            shutil.copytree(os.path.join(here, "../SEND", d), os.path.join(t, d))
        for zf, k, new in (("2-printed-parts-mjf/printed-parts.zip", "drain_pipe_1.step", "rear_sill.step"), ("4-metal/metal-parts.zip", "shield.dxf", None)):
            z = os.path.join(t, zf)
            with zipfile.ZipFile(z) as q:
                data = {m: q.read(m) for m in q.namelist()}
            data[k] = data[new] if new else data[k].replace(b"CIRCLE", b"POINT", 1)
            with zipfile.ZipFile(z, "w") as q:
                for m, raw in data.items():
                    q.writestr(m, raw)
        got = in_send(t, parts, here)[1]
        print("  planted, swapped and spoiled in copies of SEND's zip files: " + ("; ".join(got) or "NOT FOUND")); missed += [] if len(got) == 2 else ["SEND"]
    check(not missed, "each spoiled, swapped or missing file is found" + "".join("; missed: " + m for m in missed))


LIVE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cut/live.json")          # bare or varnished live metal of the power board: (x, y, radius), written by layout.py


def leads():
    """The air bead and its leads, and the other two leads whose far ends hang in the box, against the power board's live metal, taken as reaching from the base to 10 over the board."""
    metal = json.load(open(LIVE))
    def away(q):
        up = max(0.0, 8.0 - q[2], q[2] - 22.0)                                     # the solder side ends 2 under the board
        return min(math.hypot(max(0.0, math.dist(q[:2], m[:2]) - m[2]), up) for m in metal)
    along = lambda p: [tuple(a[i] + (b[i] - a[i]) * k / 20 for i in range(3)) for a, b in zip(p, p[1:]) for k in range(21)]
    tip, eyes, r = D.AIR_BEAD["tip"], D.AIR_BEAD["eyes"], D.AIR_BEAD["r"]
    near = min(away(q) for q in along(D.BEAD_PATH[-4:])) - r
    check(near >= 8, f"the air bead and its lead at the board's left edge: {near:.1f} mm from live metal, outside of the sleeve, through air and so along any surface; 8 wanted")
    for k, name in enumerate(("the eye nearest to it", "the other eye")):          # one eye gone: what the other still holds
        e = eyes[1 - k]
        loose = math.dist(e, eyes[0]) + math.dist(eyes[0], tip[:2]) + 2 if k == 0 else 0
        left = away((*e, 3.0)) - loose - r if k == 0 else near
        check(left >= 8, f"with {name} broken the end is still {left:.1f} mm or more from live metal" + (f": the other holds it, {loose:.0f} of it loose" if k == 0 else ""))
    whole = min(min(away(q) for q in along(D.BEAD_PATH)) - D.BEAD_R, min(away(q) for q in along(D.J14_PATH[:-2])) - D.J14_R)
    check(whole >= 8, f"all the way round, that lead and the J14 to J16 cable stay {whole:.1f} mm or more from the board's live metal, as far as J16's own plug; 8 wanted")
    for name, path, ex in (("programming lead", D.PROG_PATH, D.EYES_P["programming"]), ("sounder's lead", D.SOUND_PATH, D.EYES_P["sounder"])):
        long_ = {"programming lead": D.PROG_LONG, "sounder's lead": D.SOUND_LONG}[name]
        k = min(range(len(path)), key=lambda i: abs(path[i][0] - ex)); a, b = D.long(path[:k + 1]), D.long(path[k:])
        spare = long_ - a - b; check(spare >= 0, f"{name}: {long_:.0f} long, {a + b:.0f} as drawn")
        e = (ex, 285.0, 32.0); wall = (ex, 205.0, 61.5)                              # shortest way to the power board: over the cradle's wall
        need = math.dist(e, wall) + min(math.hypot(wall[2] - 22.0, max(0.0, math.hypot(m[0] - ex, m[1] - 205.0) - m[2])) for m in metal)
        end = max(a, b) + spare
        check(need - end >= 8, f"either end pulled off, the {name} is held by its eye and reaches {end:.0f} mm; the power board's live metal is {need:.0f} away over the cradle's wall")


def run(custom, printed, bought, CHECK, BREAK, here):
    import box as M
    print("1. Each part")
    parts = {**custom, **printed, **bought}
    odd = [n for n, s in {**custom, **printed}.items() if len(s.solids()) != 1]
    check(not odd, "every cut or printed part is one piece" + "".join(": " + n for n in odd))
    bad = [n for n, s in {**custom, **printed}.items() if not all(q.is_valid for q in s.solids())]
    check(not bad, "every one is a sound solid" + "".join(": " + n for n in bad))
    big = {n: sorted((s.bounding_box().size.X, s.bounding_box().size.Y, s.bounding_box().size.Z)) for n, s in printed.items()}
    over = [n for n, q in big.items() if any(a > b for a, b in zip(q, (276, 360, 370)))]
    check(not over, f"every printed part fits a 370 x 276 x 360 powder printer; longest {max(q[2] for q in big.values()):.0f}" + "".join(": " + n for n in over))

    old, unknown = M.board_copies()
    check(not old and "controller.brep" not in unknown, "the 3D copies of the boards are from the boards on file" + "".join("; " + q for q in old) + (" (run board3d.py)" if old else ""))
    if unknown:
        print("  -- no note of the board they were made from, so not proven: " + ", ".join(unknown))

    print("2. No two parts in the same place")
    for n, s in parts.items():
        SOL[n] = [q for q in s.solids()]
    names = list(parts)
    bbs = {n: parts[n].bounding_box() for n in names}
    near = [(a, b) for a, b in itertools.combinations(names, 2)
            if all(min(getattr(bbs[a].max, k), getattr(bbs[b].max, k)) - max(getattr(bbs[a].min, k), getattr(bbs[b].min, k)) > 0.02 for k in "XYZ")]
    near.sort(key=lambda q: -len(SOL[q[0]]) * len(SOL[q[1]]))
    res = [(a, b, shared(a, b)) for a, b in near]
    hits = []
    for a, b, v in res:
        lim = max(MEANT.get((a, b), 0), MEANT.get((b, a), 0), least(a, b))
        if v > lim:
            hits.append((v, a, b))
    for v, a, b in sorted(hits, reverse=True):
        print(f"  {a} and {b} share {v:.1f} mm3")
    check(not hits, f"{len(parts)} parts, {len(near)} pairs near enough to touch, {len(near) - len(hits)} clear")

    if not BREAK:                                                                 # planted: the cradle of before 2026-12-29, without its two notches, and a board changed after its 3D copy was made
        SOL["cradle"], keep = list(M.cradle(pegs=()).solids()), SOL["cradle"]
        v = shared("cradle", "board_controller"); SOL["cradle"] = keep
        with tempfile.TemporaryDirectory() as t:
            shutil.copytree(os.path.join(here, "board3d"), t + "/board3d")
            f = t + "/board3d/from.json"; q = json.load(open(f)); q["controller.brep"]["board_sha256"] = "0" * 64; json.dump(q, open(f, "w"))
            late = M.board_copies(t)[0]
        check(v > least("cradle", "board_controller") and any("controller.brep" in q for q in late), f"planted faults are found: a cradle without notches meets the fan headers' pegs, {v:.2f} mm3, and a 3D copy older than its board")

    print("2b. What is kept free, and the leads that must not reach live metal")
    free = M.B(*F["FILTER"])
    inside = [n for n in names if any(shared_slab(free, p) > 0.5 for p in SOL[n] if all(min(six(p)[k + 1], six(free)[k + 1]) - max(six(p)[k], six(free)[k]) > 0.02 for k in (0, 2, 4)))]
    f = F["FILTER"]
    check(not inside, f"the space kept for a mains filter board, x {f[0]} to {f[1]}, y {f[2]} to {f[3]}, z {f[4]} to {f[5]}, is free" + "".join("; " + n for n in inside))
    if not BREAK:
        v = M.B(*F["FILTER"][:2], F["FILTER"][2] - 6, *F["FILTER"][3:])
        check(any(shared_slab(v, p) > 0.5 for n in ("cable_J14_J16", "cradle") for p in SOL[n]), "planted: 6 mm wider towards the board it is not")
    leads()

    print("3. Grilles, screws and lifting")
    for side, vents in M.VENTS.items():
        for v in vents:
            wall = printed["wall_" + side]
            # look straight along the slats: share of the opening that is not solid, on a slice in the wall's middle
            a0, a1, z0, z1 = v
            n = sum(q.volume for q in wall.solids())
            c = {"front": X0 - 2.35, "rear": X1 + 2.35, "left": Y0 - 2.35, "right": Y1 + 2.35}[side]
            slab = M.B(c - 0.05, c + 0.05, a0, a1, z0, z1) if side in ("front", "rear") else M.B(a0, a1, c - 0.05, c + 0.05, z0, z1)
            cut = wall & slab
            solid = sum(s.volume for w in (cut if isinstance(cut, list) else [cut]) for s in w.solids())
            face = 1 - solid / slab.volume                                       # along the wall's face
            open_ = face - (1 - math.cos(math.radians(M.TILT))) * (face + 0.05)   # square to the slats
            if side == "front" and v is vents[0]:                                # upright vanes: what is open above their dam, square to the passages, against what air.py takes
                up_ = M.B(c - 0.05, c + 0.05, a0, a1, F["VANES"]["dam"][0], z1); cut = wall & up_
                way_ = (up_.volume - sum(s.volume for w in (cut if isinstance(cut, list) else [cut]) for s in w.solids())) / 0.1 * math.cos(math.radians(F["VANES"]["turn"])) * 1e-6
                check(way_ >= F["AIR"]["A_IN"], f"front grille before the right fan {a1 - a0:.0f} x {z1 - z0:.0f}, with vanes: {1e4 * way_:.1f} cm2 open square to them, air.py takes {1e4 * F['AIR']['A_IN']:.1f}")
                continue
            check(open_ >= 0.65, f"{side} grille {a1 - a0:.0f} x {z1 - z0:.0f}: {100 * open_:.0f} % open square to its slats, slots {M.SLOT:.1f}")
    from shapely.geometry import Point, box as sbox
    deck_under = [(x, y) for x, y in D.DECK_SCREWS]
    check(all(math.dist(q, (D.AX, D.AY)) >= 158 for q in deck_under) and all(math.dist((*q, 8), (D.AX, D.AY, D.PLATE)) >= 158 for q in D.WALL_FEET), "every brass insert is 158 or more from the coil's middle; those in the feet are under the shield too")
    live = [F["BOX"]["power board"], F["BOX"]["board back"]]
    d = min((max(b[0] - x, 0, x - b[1]) ** 2 + max(b[2] - y, 0, y - b[3]) ** 2) ** 0.5 - 2.8 for x, y in D.WALL_FEET for b in live)
    check(d >= 8, f"inserts in the walls' feet are {d:.0f} or more from the live board's edge, need 8")
    f = [(x, y, w) for x, y, w in D.FLOOR if w in ("duct", "cradle")]
    d = min((max(b[0] - x, 0, x - b[1]) ** 2 + max(b[2] - y, 0, y - b[3]) ** 2) ** 0.5 - 2 for x, y, w in f for b in live)
    check(d >= 8, f"so are the M3 inserts of duct and cradle: {d:.0f}. Those of dam, lane rail and baffle are nylon screws in plain holes")
    import air
    zone = lambda y0, y1, z0, z1: M.B(-11.05, -10.95, y0, y1, z0, z1)                 # a slice through the baffle's middle
    for name, q, want in (("over the board, top_guide's mouth included", (0.0, 204.6, 10.4, 62.0), air.SLOTS + (air.GUIDE_Y[1] - air.GUIDE_Y[0]) * (D.TOP_CU + 1e3 * air.GUIDE_H - 12.4) * 1e-6), ("under it", (24.6, 204.6, 0.0, 10.4), air.LOW_SLOTS)):
        slab = zone(*q)
        solid = sum(shared_slab(slab, p) for n in names for p in SOL[n] if six(p)[0] <= 204.6 and six(p)[2] < -10.95 and six(p)[3] > -11.05)
        open_ = (slab.volume - solid) / 0.1 * 1e-6
        check(abs(open_ / want - 1) <= 0.06, f"the baffle's plane is {1e4 * open_:.1f} cm2 open {name}, air.py takes {1e4 * want:.1f}")
    # the printed parts beside the power board: what the print (0.3), the transistors' leads and the board's stand may take away
    big = lambda s: max(six(s)[1] - six(s)[0], six(s)[3] - six(s)[2]) > 150                                      # the bare board: guide and rail stand on it or 0.6 under it
    parts = [s for s in SOL["board_power"] if not big(s)]; bars = [s for s in parts if abs(six(s)[5] - six(s)[4] - 1.0) < 0.02 and max(six(s)[1] - six(s)[0], six(s)[3] - six(s)[2]) > 5.5]
    gap = lambda n, those: min(p.distance_to(q) for p in SOL[n] for q in those)
    check(len(bars) == 31, f"{len(bars)} copper bars on the power board's model")
    for n, those, what, want in (("top_guide", parts, "the parts on the board, copper bars and transistors included", 0.5), ("top_guide", SOL["clamp_bar"], "the clamp bar", 0.5), ("top_guide", SOL["baffle"], "the baffle", 0.35), ("lane_rail", bars, "the copper bars under the board", 0.9)):
        g = gap(n, those); check(g >= want - 0.001, f"{n} keeps {g:.2f} from {what}, {want} wanted")
    c, lid, z = six(SOL["clamp_bar"][0]), [six(s) for s in SOL["top_guide"]], D.TOP_CU + 1.0
    under = [s for s in bars if six(s)[4] > 11 and min(six(s)[1], c[1]) > max(six(s)[0], c[0]) and min(six(s)[3], c[3]) > max(six(s)[2], c[2])]
    bare = [s for s in under if not any(q[0] <= max(six(s)[0], c[0]) - 1 and q[1] >= min(six(s)[1], c[1]) + 1 and q[2] <= max(six(s)[2], c[2]) - 1 and q[3] >= min(six(s)[3], c[3]) + 1 for q in lid)]
    check(len(under) == 4 and not bare, f"{len(under)} bare copper bars lie under the earthed clamp bar, {c[4] - max(six(s)[5] for s in under):.2f} below it, and top_guide's lid reaches 1 or more past the edges of each overlap" + "".join(f"; not over the one at {six(s)[2]:.0f}, {six(s)[0]:.0f}" for s in bare))
    # what comes up with the top: straight up, nothing may be in its way
    top = ["deck", "glass", "silicone", "mica", "lens", "thermo_coil", "jet_plate", "bar_shims", "hang_screws", "sensor_dish", "sensor_sponge", "pan_sensor", "air_duct", "coil_former", "winding", "display", "board_panel", "board_tab", "tab_bracket", "button_seal", "lug_J2", "lug_J5", "earth_screws", "rear_sill", "rear_foam", "side_foam", "deck_foam"] + [n for n in custom if n.startswith(("seat_", "earth_strip_"))] + [n for n in printed if n.startswith(("bar_", "spacer_", "panel_post", "button_", "rail_"))]
    rest = [n for n in names if n not in top and not n.startswith(("rail", "knob", "magnet"))]
    up = []
    for a in top:
        sw = bbs[a]
        for b in rest:
            q = bbs[b]
            if min(sw.max.X, q.max.X) - max(sw.min.X, q.min.X) > 0.02 and min(sw.max.Y, q.max.Y) - max(sw.min.Y, q.min.Y) > 0.02 and q.max.Z > sw.min.Z + 0.02:
                up.append((a, b))
    late = []
    for a, b in up:                                                              # boxes overlap seen from above: look closer in steps
        for h in (3, 8, 15, 25, 40):
            v = shared(a, b, h)
            if v > max(0.5, MEANT.get((a, b), 0), MEANT.get((b, a), 0)):
                late.append(f"{a} against {b} at {h}")
                break
    check(not late, "the top lifts straight off" + "".join("; " + q for q in late))
    lo = ["lining", "shield", "cover", "skirt", "coil_duct", "earth_stud", "drip_rim"] + [n for n in printed if n.startswith(("drain_pipe", "post_fence"))]
    stay = [n for n in names if n not in top and n not in lo and not n.startswith("rail") and n not in ("knob", "knob_ring", "knob_plug", "magnet", "tray_stacks", "tray_posts", "post_block_J2", "post_block_J5", "post_pads", "post_J2", "post_J5")]
    late = []
    for a in lo:
        for b in stay:
            p, q = bbs[a], bbs[b]
            if min(p.max.X, q.max.X) - max(p.min.X, q.min.X) > 0.02 and min(p.max.Y, q.max.Y) - max(p.min.Y, q.min.Y) > 0.02 and q.max.Z > p.min.Z + 0.02:
                for h in (4, 12, 24, 34, 50, 68):
                    if shared(a, b, h) > 0.5:
                        late.append(f"{a} against {b} at {h}")
                        break
    check(not late, "then the tray lifts straight out" + "".join("; " + q for q in late))
    x0, x1, y0, y1 = OUT
    ext = [max(getattr(b.max, k) for b in bbs.values()) - min(getattr(b.min, k) for b in bbs.values()) for k in "XY"]
    tall = max(b.max.Z for n, b in bbs.items() if not n.startswith(("knob", "magnet"))) + F["BASE"] + F["FEET"]
    check(ext[0] <= y1 - y0 + 2.01 and ext[1] <= x1 - x0 + 3.01 and tall <= 122.0, f"nothing sticks out past the box, 367 x 399 x 122, but the 15 V jack's collar, 2, and the inlet's flange with the trough over it, 3 ({ext[0]:.1f} x {ext[1]:.1f} x {tall:.1f}; the knob stands higher)")
    print(f"  -- outside {y1 - y0:.0f} wide x {x1 - x0:.0f} deep; the inlet's flange adds 3 at the rear; printed parts {sum(s.volume for s in printed.values()) / 1000:.0f} cm3")

    vol = {n: round(s.volume, 0) for n, s in {**custom, **printed, **M.loose()}.items()}
    path = os.path.join(here, "print/volumes.json")
    if CHECK:
        old = json.load(open(path)) if os.path.exists(path) else {}
        off = [n for n in set(old) | set(vol) if abs(old.get(n, 0) - vol.get(n, 0)) > 2 + 2e-5 * vol.get(n, 0)]
        check(not off, "print/volumes.json lists these parts" + "".join(": " + n for n in off))
        print("4. The files")
        files({"deck": custom["deck"], **printed, **M.loose()}, here)
    elif not BREAK and not fails:
        for n, s in printed.items():
            bd.export_stl(s, os.path.join(here, "print", n + ".stl"), tolerance=0.03, angular_tolerance=0.2)
            bd.export_step(s, os.path.join(here, "step", n + ".step"))
        for n, s in M.loose().items():
            bd.export_stl(s, os.path.join(here, "print", n + ".stl"), tolerance=0.03, angular_tolerance=0.2)
            bd.export_step(s, os.path.join(here, "step", n + ".step"))
        for n in ("deck",):
            bd.export_step(custom[n], os.path.join(here, "step", n + ".step"))
        json.dump(vol, open(path, "w"), indent=1, sort_keys=True); open(path, "a").write("\n")
        print("  -- files written")
    print("RESULT: " + ("PASS" if not fails else f"{fails} FAIL"))
    return 1 if fails else 0
