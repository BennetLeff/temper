"""The controller's revision R2, from R1. Hand-placed and hand-routed: every place and track is a line in one of the files in groups/.
Run by build.sh with KiCad's Python inside a copy of r1/. Never an autorouter. UPTO=c stops after group c (for work in progress)."""
import hashlib, os, re, shutil, sys, uuid
from pathlib import Path
import pcbnew as p

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import schematic as sch

assert p.GetBuildVersion().startswith("10.0.4"), p.GetBuildVersion()
SOURCE = {"controller.kicad_pcb": "6dc18e60b5d52bc079b11284bbcb4ebac08c07a96a4a2a672034d10ab7c0edea", "controller.kicad_sch": "dd32218d3e799ef7f30be0c6c888acb9cb3426c3050ace5cac008315dfc6ba52"}
for n, h in SOURCE.items(): assert hashlib.sha256(Path(n).read_bytes()).hexdigest() == h, n + " is not R1's"
p.KIID.SeedGenerator(5200)
path = Path("controller.kicad_pcb")
b = p.LoadBoard(str(path))
MM = p.FromMM
V = lambda x, y: p.VECTOR2I(MM(x), MM(y))
at = lambda v: (v.x / 1e6, v.y / 1e6)
L = {"F": p.F_Cu, "1": p.In1_Cu, "2": p.In2_Cu, "3": p.In3_Cu, "4": p.In4_Cu, "B": p.B_Cu}
KILIB = Path("/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints")
DROP, RENET, REVALUE, NEW = set(), {}, {}, []
GONE = []                                                 # keeps taken-out items alive: KiCad 10 crashes when Python frees them


def net(n):
    q = b.FindNet(n)
    if q is None or q.GetNetCode() <= 0 and n: q = p.NETINFO_ITEM(b, n); b.Add(q)
    return q


def part(r):
    f = b.FindFootprintByReference(r); assert f, r
    return f


def pad(ref, num): return next(q for q in part(ref).Pads() if q.GetNumber() == num)


# ---------------------------------------------------------------- what a group file may say
def value(refs, mpn):
    for r in refs.split():
        f = part(r); f.SetValue(mpn); f.SetField("MPN", mpn)
        n = next((n for n in NEW if n["ref"] == r), None)
        if n: n["value"] = mpn
        else: REVALUE[r] = mpn


def drop(*refs):
    for r in refs: f = part(r); b.Remove(f); GONE.append(f); DROP.add(r)


def renet(**pads):
    """renet(U4_16="EN_24V"): that pad's net, on the board and in the schematic."""
    for k, n in pads.items():
        r, q = k.rsplit("_", 1); pad(r, q).SetNet(net(n)); RENET[(r, q)] = n


def add(ref, fp, mpn, x, y, rot, nets, what, names="", bom=True):
    """nets: one per pin in the order of the pins' numbers, '-' for none. fp: library:name; copied into libs/ from KiCad's own if not there."""
    lib, name = fp.split(":")
    here = Path("libs") / (lib + ".pretty"); here.mkdir(exist_ok=True)
    if not (here / (name + ".kicad_mod")).exists(): shutil.copy(HERE / (name + ".kicad_mod") if (HERE / (name + ".kicad_mod")).exists() else KILIB / (lib + ".pretty") / (name + ".kicad_mod"), here)
    f = p.FootprintLoad(str(here), name); assert f, fp
    f = f.Duplicate(False) if False else f
    f.SetFPID(p.LIB_ID(lib, name)); f.SetReference(ref); f.SetValue(mpn)
    for k, v in (("MPN", mpn), ("SourceInstance", what)):
        f.SetField(k, v); q = f.GetField(k); q.SetVisible(False); q.SetLayer(p.F_Fab)
    nums = sorted({q.GetNumber() for q in f.Pads() if q.GetNumber()}, key=lambda n: (len(n), n))
    nets = nets.split(); names = names.split() or nums
    assert len(nums) == len(nets) == len(names), (ref, nums, nets, names)
    for q in f.Pads():
        if not q.GetNumber(): continue
        k = nums.index(q.GetNumber())
        q.SetNet(net(nets[k] if nets[k] != "-" else f"unconnected-({ref}-{names[k]}-Pad{nums[k]})" if names[k] != nums[k] else f"unconnected-({ref}-Pad{nums[k]})"))
    b.Add(f); f.SetPosition(V(x, y)); f.SetOrientationDegrees(rot)
    f.SetPath(p.KIID_PATH(f"/{sch.ROOT}/{sch.uid(ref)}"))
    if not bom: f.SetExcludedFromBOM(True); f.SetExcludedFromPosFiles(True)
    t = f.Reference(); t.SetTextSize(V(.8, .8)); t.SetTextThickness(MM(.12))
    NEW.append(dict(ref=ref, value=mpn, fp=fp, what=what, bom=bom, pins=[(n, m, "" if w == "-" else w) for n, m, w in zip(nums, names, nets)]))
    return f


def move(ref, x, y, rot=None):
    f = part(ref); f.SetPosition(V(x, y))
    if rot is not None: f.SetOrientationDegrees(rot)


def label(ref, x, y, rot=0, size=None):
    t = part(ref).Reference(); t.SetPosition(V(x, y)); t.SetTextAngleDegrees(rot); t.SetVisible(True)
    if size: t.SetTextSize(V(size, size)); t.SetTextThickness(MM(size * .15))


inside = lambda q, bx: bx[0] <= q[0] <= bx[2] and bx[1] <= q[1] <= bx[3]


def rip(nets, x0, y0, x1, y1, layers="F123 4B", vias=True):
    """Take out the tracks of these nets that lie wholly in the box, and their vias."""
    n = 0
    for t in list(b.GetTracks()):
        if t.GetNetname() not in nets.split(): continue
        if t.GetClass() == "PCB_VIA": hit = vias and inside(at(t.GetPosition()), (x0, y0, x1, y1))
        else: hit = any(t.GetLayer() == L[c] for c in layers if c in L) and all(inside(at(q), (x0, y0, x1, y1)) for q in (t.GetStart(), t.GetEnd()))
        if hit: b.Remove(t); GONE.append(t); n += 1
    assert n, ("nothing to take out", nets, x0, y0, x1, y1)


def rename(old, new):
    """All copper of one net to another name; its pads are renamed by renet()."""
    for t in list(b.GetTracks()):
        if t.GetNetname() == old: t.SetNet(net(new))


def via(n, x, y, size=.6, hole=.3):
    v = p.PCB_VIA(b); v.SetPosition(V(x, y)); v.SetWidth(MM(size)); v.SetDrill(MM(hole)); v.SetNet(net(n)); v.SetIsFree(True); b.Add(v)


def go(n, text, w=.15):
    """A route in words: 'F:0.3 J2.4 40,25 o B 40,60'. F 1 2 3 4 B is the layer and width from here on, x,y or part.pad or +dx,dy a point, o a via."""
    here, layer = None, None
    for t in text.split():
        if re.fullmatch(r"[F1234B](:[\d.]+)?", t): layer = L[t[0]]; w = float(t[2:]) if len(t) > 1 else w; continue
        if t == "o": via(n, *here); continue
        if t[0] in "+-" and "," in t[1:]: q = [float(a) + c for a, c in zip(t.split(","), here)]
        elif re.fullmatch(r"[-\d.]+,[-\d.]+", t): q = [float(a) for a in t.split(",")]
        else:
            r, num = t.rsplit(".", 1); a = pad(r, num); assert a.GetNetname() == n, (t, a.GetNetname(), n); q = at(a.GetPosition())
        if here and layer is not None and q != here:
            s = p.PCB_TRACK(b); s.SetStart(V(*here)); s.SetEnd(V(*q)); s.SetLayer(layer); s.SetWidth(MM(w)); s.SetNet(net(n)); b.Add(s)
        here = q


def gnd(text, w=.3, n="selv_gnd"):
    """'C5.2 +0.6,0.6': from that pad a short track to a via. Several, parted by ';'."""
    for t in text.split(";"): go(n, f"F:{w} {t} o")


def pour(n, layer, pts, name, prio=20, clear=.2, solid=True, least=.2):
    z = p.ZONE(b); z.SetLayer(L[layer]); z.SetNet(net(n)); z.SetZoneName(name); z.SetAssignedPriority(prio); z.SetLocalClearance(MM(clear)); z.SetMinThickness(MM(least))
    z.SetPadConnection(p.ZONE_CONNECTION_FULL if solid else p.ZONE_CONNECTION_THERMAL); z.SetIslandRemovalMode(p.ISLAND_REMOVAL_MODE_ALWAYS)
    o = z.Outline(); o.NewOutline()
    for q in pts.split(): o.Append(V(*map(float, q.split(","))))
    b.Add(z)


def zone(name): return [z for z in b.Zones() if z.GetZoneName() == name]


def text(t, x, y, size=1.0, layer=p.F_SilkS, rot=0):
    q = p.PCB_TEXT(b); q.SetText(t); q.SetPosition(V(x, y)); q.SetTextAngleDegrees(rot); q.SetLayer(layer); q.SetTextSize(V(size, size)); q.SetTextThickness(MM(max(.12, size * .15))); b.Add(q)
    if layer == p.B_SilkS: q.SetMirrored(True)


for g in sorted((HERE / "groups").glob("*.py")):
    if g.name[0] > os.environ.get("UPTO", "z"): break
    exec(compile(g.read_text(), g.name, "exec"))

# ---------------------------------------------------------------- fill, write, and make the file the same each time
for t in b.GetTracks():                                                          # a via without a track of its own must keep its net when the file is read again
    if t.GetClass() == "PCB_VIA": t.SetIsFree(True)
want = {(t.GetPosition().x, t.GetPosition().y): t.GetNetname() for t in b.GetTracks() if t.GetClass() == "PCB_VIA"}
b.BuildConnectivity()
for z in b.Zones(): z.HatchBorder()
p.ZONE_FILLER(b).Fill(b.Zones())
assert p.SaveBoard(str(path), b)
seen = {}


def fresh(m):
    seen[m[1]] = k = seen.get(m[1], 0) + 1
    return m[0] if k == 1 else f'(uuid "{uuid.uuid5(uuid.UUID(m[1]), str(k))}")'


MODELS = {"TE_63849-1.step": "TE_63849-1", "Fuse_Littelfuse-NANO2-451_453.step": "Littelfuse_0454_NANO2", "JST_VH_B3P-VH_1x03_P3.96mm_Vertical.step": "JST_B3P-VH", "JST_VH_B2P-VH_1x02_P3.96mm_Vertical-envelope.step": "JST_B2P-VH",
          "LFCSP-20-1EP_4x4mm_P0.5mm_EP2.6x2.6mm.step": "LFCSP-20_4x4", "ESP32-S3-WROOM-1U-envelope.step": "ESP32-S3-WROOM-1U", "Molex_Micro-Fit_3.0_43045-1600_2x08_P3.00mm_Horizontal-envelope.step": "Molex_43045-1600",
          "L_Sunlord_SWRB1205S-envelope.step": "Sunlord_SWRB1205S", "TPS389001DSER_WSON-6_DSE-envelope.step": "WSON-6_1.5x1.5"}         # no such files in KiCad's library or beside the board: models.py makes blocks


def model(m):
    n = MODELS.get(m[1].split("/")[-1])
    return f'(model "${{KIPRJMOD}}/../models3d/{n}.step"' if n else m[0]


path.write_text(re.sub(r'\(model "([^"]+)"', model, re.sub(r'\(uuid "([^"]+)"\)', fresh, path.read_text())))
Path("controller.kicad_sch").write_text(sch.schematic(Path("controller.kicad_sch").read_text(), DROP, RENET, REVALUE, NEW))
table = Path("fp-lib-table"); t = table.read_text()
for d in sorted(Path("libs").iterdir()):
    if f'"{d.stem}"' not in t: t = t.rstrip()[:-1] + f'  (lib (name "{d.stem}") (type "KiCad") (uri "${{KIPRJMOD}}/libs/{d.name}") (options "") (descr ""))\n)\n'
table.write_text(t)
again = {(t.GetPosition().x, t.GetPosition().y): t.GetNetname() for t in p.LoadBoard(str(path)).GetTracks() if t.GetClass() == "PCB_VIA"}
assert again == want, "a via changed its net on reading the file again"
print("R2 written:", len(b.GetFootprints()), "parts,", len(want), "vias")
sys.stdout.flush(); os._exit(0)                              # skips KiCad 10 tidying up after Python, which only prints
