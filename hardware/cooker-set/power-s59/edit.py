"""Turn s58 into s59, the one power board for 1800 W. Run by build.sh with KiCad's Python in a folder holding the s58 project.

New: all coil capacitors in two groups (A before the coil, B after it), soft start K1/F3/R147 (R152 in the coil circuit), wall-current transformer T2 and its
network, a second earth terminal J17 for the filter capacitors. Moved: U36 and its resistors, C3, C4, J6, both coil terminals.
Gone: C21-C23, C151, C152, J11, F2, R130. Reasons: ../one-board/README.md.
R2 (2026-12-29): the 24 V supply's mains feed is a chain on the board: l_filt - F4 - R153 - J3 - J18 - J19 - K2 - PS2. K2 is opened by the controller through
J16, now 4-way. NT1, a wide earth tie at J6, replaces R38. TP60 to TP63 on top. l_filt keeps 3.2 mm to L1 pin 1. L1 is the 20 A part. Reasons: ORDER.md.
Every position and every piece of copper was chosen by hand. No router is used.
"""
import hashlib, re, sys, uuid
from pathlib import Path
import pcbnew as p
sys.path.insert(0, str(Path(__file__).resolve().parent))
import schematic as sch

S58 = "1f2519476ca3b7b1af385c4ccc2f9892a4f0809a6d2de31d4c91612b8d44c771"
path = Path("section.kicad_pcb").absolute()
assert hashlib.sha256(path.read_bytes()).hexdigest() == S58, "not the s58 board"
Path("section.kicad_dru").write_text(sch.rules(Path("section.kicad_dru").read_text()))
p.GetSettingsManager().LoadProject(str(path.with_suffix(".kicad_pro")), True)
p.KIID.SeedGenerator(5900)
b = p.LoadBoard(str(path))
KICAD = "/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints/"
MM = p.FromMM
V = lambda x, y: p.VECTOR2I(MM(x), MM(y))
at = lambda v: (round(p.ToMM(v.x), 3), round(p.ToMM(v.y), 3))
part = b.FindFootprintByReference
FB, IN1, IN2 = (p.F_Cu, p.B_Cu), p.In1_Cu, p.In2_Cu
nets = {}


def net(n):
    if n not in nets:
        nets[n] = b.FindNet(n)
        if nets[n] is None:
            nets[n] = p.NETINFO_ITEM(b, n)
            b.Add(nets[n])
    return nets[n]


# ---------------------------------------------------------------- parts
def shape(f, layer, pts, w):
    for a, c in zip(pts, pts[1:] + pts[:1]):
        s = p.PCB_SHAPE(f, p.SHAPE_T_SEGMENT)
        s.SetStart(V(*a)); s.SetEnd(V(*c)); s.SetLayer(layer); s.SetWidth(MM(w))
        f.Add(s)


def through(name, pads, body, court):
    """A footprint drawn here: pads [(number, x, y, hole, copper)], body and courtyard outlines, seen from above."""
    f = p.FOOTPRINT(b)
    f.SetFPID(p.LIB_ID("temper", name))
    f.SetAttributes(p.FP_THROUGH_HOLE)
    for i, (n, x, y, d, s) in enumerate(pads):
        q = p.PAD(f)
        q.SetNumber(n); q.SetShape(p.PAD_SHAPE_CIRCLE); q.SetAttribute(p.PAD_ATTRIB_PTH)
        q.SetDrillSize(V(d, d)); q.SetSize(V(s, s)); q.SetLayerSet(q.PTHMask()); q.SetPosition(V(x, y))
        f.Add(q)
    shape(f, p.F_Fab, body, 0.1); shape(f, p.F_SilkS, body, 0.15); shape(f, p.F_CrtYd, court, 0.05)
    return f


def relay():
    """Hongfa HF105F-1, one make contact, no pin 6: data sheet p. 359, drawn there from below, mirrored here. 3 and 4 contact, 1 and 2 coil."""
    body = [(5.3, -10.1), (-21.8, -10.1), (-21.8, 7.5), (-20.2, 7.5), (-20.2, 22.2), (0.0, 22.2), (0.0, 2.7), (5.3, 2.7)]
    c = [(5.8, -10.6), (-22.3, -10.6), (-22.3, 22.7), (5.8, 22.7)]
    return through("Relay_Hongfa_HF105F-1_1A", [("3", 0, 0, 2.2, 3.8), ("4", -17.8, 2.54, 2.2, 3.8), ("1", -3.8, 15.24, 1.2, 2.1), ("2", -14.0, 15.24, 1.2, 2.1)], body, c)


def relay2():
    """Hongfa HF118F, version 5 (one make contact): data sheet p. 239, drawn there from below, mirrored here. 1 and 4 coil, 2 and 3 contact, numbered as JLCPCB's C5322261."""
    body = [(-1.7, 1.24), (26.8, 1.24), (26.8, -8.86), (-1.7, -8.86)]
    c = [(-1.95, 1.34), (27.05, 1.34), (27.05, -9.11), (-1.95, -9.11)]
    return through("Relay_Hongfa_HF118F_1HS5", [("1", 0, 0, 1.4, 2.0), ("4", 0, -7.62, 1.4, 2.0), ("2", 18.9, 0, 1.4, 2.0), ("3", 23.94, -7.62, 1.4, 2.0)], body, c)


def bar(name, pitch, hole, pad, length, width):
    """A part with two leads in line, body centred between them."""
    m, l, w = pitch / 2, length / 2, width / 2
    e = max(l, m + pad / 2) + .25
    return through(name, [("1", 0, 0, hole, pad), ("2", pitch, 0, hole, pad)], [(m - l, -w), (m + l, -w), (m + l, w), (m - l, w)], [(m - e, -w - .25), (m + e, -w - .25), (m + e, w + .25), (m - e, w + .25)])


def copper_bar(length, width):
    """A solid copper bar, tinned, lying flat on its own net and soldered all over: Milliohm HoT-T-W-L-I. Two pads a millimetre apart, 0.2 wider than the bar all round; paste in windows over 78 %, webs of 0.27 to 0.37 mm between them for the flux's gas: the maker's sheet asks for nothing (ORDER.md)."""
    f = p.FOOTPRINT(b)
    f.SetFPID(p.LIB_ID("temper", f"Copper_Bar_{length:g}x{width:g}")); f.SetAttributes(p.FP_SMD)
    l, w = length / 2 + .2, width / 2 + .2; long = l - .5
    for number, side in (("1", -1), ("2", 1)):
        q = p.PAD(f); q.SetNumber(number); q.SetShape(p.PAD_SHAPE_RECT); q.SetAttribute(p.PAD_ATTRIB_SMD); q.SetSize(V(long, 2 * w)); q.SetPosition(V(side * (.5 + long / 2), 0))
        ls = p.LSET(); ls.AddLayer(p.F_Cu); ls.AddLayer(p.F_Mask); q.SetLayerSet(ls); f.Add(q)
        nx, ny = max(1, round(long / 2.6)), max(1, round(2 * w / 2.6)); dx, dy = long / nx, 2 * w / ny
        for i in range(nx):
            for j in range(ny):
                q = p.PAD(f); q.SetNumber(""); q.SetShape(p.PAD_SHAPE_RECT); q.SetAttribute(p.PAD_ATTRIB_SMD); q.SetSize(V(dx * .883, dy * .883)); q.SetPosition(V(side * (.5 + (i + .5) * dx), -w + (j + .5) * dy))
                ls = p.LSET(); ls.AddLayer(p.F_Paste); q.SetLayerSet(ls); f.Add(q)
    l, w = length / 2, width / 2; box = lambda m: [(-l - m, -w - m), (l + m, -w - m), (l + m, w + m), (-l - m, w + m)]
    shape(f, p.F_Fab, box(0), 0.1); shape(f, p.F_CrtYd, box(.25), 0.05); shape(f, p.F_SilkS, box(.35), 0.15)
    q = p.FP_3DMODEL(); q.m_Filename = f"${{KIPRJMOD}}/../models3d/Copper_Bar_{length:g}x{width:g}.step"; f.Models().push_back(q)      # models3d/make.py
    return f


def tie(w=8.0):
    """Copper joining two nets, and nothing else: the one place where low-voltage ground meets the mains earth."""
    f = p.FOOTPRINT(b)
    f.SetFPID(p.LIB_ID("temper", "NetTie_8mm"))
    f.SetAttributes(p.FP_SMD | p.FP_EXCLUDE_FROM_POS_FILES | p.FP_EXCLUDE_FROM_BOM)
    for n, y in (("1", 0), ("2", -3.0)):
        q = p.PAD(f)
        q.SetNumber(n); q.SetShape(p.PAD_SHAPE_RECT); q.SetAttribute(p.PAD_ATTRIB_SMD); q.SetSize(V(w, 1.0)); q.SetPosition(V(0, y))
        ls = p.LSET(); ls.AddLayer(p.F_Cu); q.SetLayerSet(ls); f.Add(q)
    s = p.PCB_SHAPE(f, p.SHAPE_T_POLY); s.SetPolyPoints([V(-w / 2, 0), V(w / 2, 0), V(w / 2, -3.0), V(-w / 2, -3.0)]); s.SetFilled(True); s.SetWidth(0); s.SetLayer(p.F_Cu); f.Add(s)
    f.AddNetTiePadGroup("1, 2")
    return f


def transformer():
    """Talema AC1020 (07/18): pins 1 and 2 15.24 apart, 1.75 from one face; pin 3, mechanical, midway and 7.62 further. The hole's axis is along y."""
    body = [(-11.9, -1.75), (11.9, -1.75), (11.9, 9.37), (-11.9, 9.37)]
    c = [(-12.4, -2.25), (12.4, -2.25), (12.4, 9.87), (-12.4, 9.87)]
    return through("CT_Talema_AC1020", [("1", 7.62, 0, 1.1, 1.9), ("2", -7.62, 0, 1.1, 1.9), ("3", 0, 7.62, 1.1, 1.9)], body, c)


new = []


def add(ref, src, x, y, rot, pads, value, names=None, dnp=False, bom=True, under=False):
    """src: a part already on the board, a (library, name) pair of KiCad's own, or a footprint drawn above."""
    if isinstance(src, str):
        f = p.FOOTPRINT(part(src))
        for _ in range(len(new) + 1): f.m_Uuid.Increment()   # not its original's identity: KiCad sorts the file by it
        for g in ("SourceInstance", "Datasheet"):
            if f.HasField(g): f.GetField(g).SetText("")
    elif isinstance(src, tuple):
        f = p.FootprintLoad(KICAD + src[0] + ".pretty", src[1])
        f.SetFPID(p.LIB_ID(*src))
    else:
        f = src
    names = names or {n: "p" + n for n in pads}
    f.SetReference(ref); f.SetValue(value); f.SetField("MPN", value)
    f.GetField("MPN").SetVisible(False)
    b.Add(f)
    f.SetOrientationDegrees(0); f.SetPosition(V(x, y)); f.SetOrientationDegrees(rot)
    for q in f.Pads():
        q.SetNetCode(0)
        if q.GetNumber() in pads: q.SetNet(net(pads[q.GetNumber()] or f"unconnected-({ref}-{names[q.GetNumber()]}-Pad{q.GetNumber()})"))
    f.SetPath(p.KIID_PATH(f"/{sch.ROOT}/{sch.uid(ref)}"))
    if under: f.Flip(V(x, y), p.FLIP_DIRECTION_LEFT_RIGHT)
    if dnp: f.SetDNP(True); f.SetExcludedFromBOM(True)
    f.Value().SetVisible(False)
    new.append(dict(ref=ref, value=value, fp=f.GetFPID().GetUniStringLibId(), dnp=dnp, bom=bom, pins=[(n, names[n], pads[n]) for n in pads]))
    return f


CAP = "B32643H8104J000"
for i in range(8):
    y = 53.2 + 15 * i
    add(f"C{201 + i}", "C21", 158.0, y, 0, {"1": "coil_feed", "2": "coil_out"}, CAP, dnp=i == 7)
for i in range(8):
    x, y = (203.5, 238.0)[i // 4], 125.5 + 15 * (i % 4)
    add(f"C{211 + i}", "C21", x, y, 0, {"1": "sw_b", "2": "coil_ret"}, CAP, dnp=i == 7)
# the old footprint has a second hole for pad 2 at 27.5 mm; here it would only cut into the copper
for f in b.GetFootprints():
    if f.GetReference() in [f"C{n}" for n in (*range(201, 209), *range(211, 219))]:
        far = [q for q in f.Pads() if q.GetNumber() == "2" and abs(q.GetPosition().x - f.GetPosition().x) > MM(25)]
        assert len(far) == 1
        f.Remove(far[0]); f.SetFPID(p.LIB_ID("temper", "Bank_Film_P22.5_Radial"))
for q in new: q["fp"] = "temper:Bank_Film_P22.5_Radial"

add("K1", relay(), 231.3, -12.3, 180, {"1": "k1_coil", "2": "n_ls", "3": "l_sw", "4": "l_f"}, "HF105F-1/012D-1HSTF", {"1": "coil", "2": "coil", "3": "contact", "4": "contact"})
add("F3", ("Fuse", "Fuse_Schurter_UMT250"), 214.4, -11.6, 180, {"1": "l_sw", "2": "ss_mid"}, "3403.0160.11")
add("R147", ("Resistor_THT", "R_Axial_DIN0918_L18.0mm_D9.0mm_P25.40mm_Horizontal"), 180.0, -6.3, 0, {"1": "l_f", "2": "ss_mid"}, "AC05000003309JAC00")
add("R152", ("Resistor_SMD", "R_2512_6332Metric"), 195.0, -30.8, 0, {"1": "v24_raw", "2": "k1_coil"}, "RC2512FK-7W120RL")   # a 24 V coil may not pull in when hot
add("D10", "D6", 224.0, -31.0, 90, {"1": "k1_coil", "2": "n_ls"}, "PMEG6030EP,115", {"1": "K", "2": "A"})
add("T2", transformer(), 267.0, -26.75, 0, {"1": "wall_m", "2": "wall_s1", "3": None}, "AC1020", {"1": "s1", "2": "s2", "3": "mech"})
add("R148", "R3", 269.5, -34.3, 0, {"1": "wall_s1", "2": "wall_m"}, "RC1206FR-07100RL")
add("R149", "R3", 269.5, -31.4, 0, {"1": "wall_s1", "2": "wall_m"}, "RC1206FR-07100RL")
add("R150", "R7", 266.2, -31.4, 90, {"1": "wall_s1", "2": "wall_sense"}, "0603WAF1001T5E")
add("R151", "R7", 277.4, -34.35, 180, {"1": "wall_m", "2": "wall_gnd"}, "RC0603FR-0741K2L")
add("C180", "C8", 273.6, -34.3, 0, {"1": "wall_m", "2": "wall_gnd"}, "CL21A106KAYNNNE")
add("C181", "C8", 273.6, -31.4, 0, {"1": "wall_m", "2": "wall_gnd"}, "CL21A106KAYNNNE")
add("J16", ("Connector_JST", "JST_PH_B4B-PH-K_1x04_P2.00mm_Vertical"), 256.2, -33.0, 0, {"1": "wall_sense", "2": "wall_gnd", "3": "k2_12v", "4": "k2_low"}, "B4B-PH-K-S(LF)(SN)")
for q in part("J16").Pads(): q.SetSize(V(1.28, 1.75))                                  # 0.265 ring: JLCPCB asks 0.254 on 2 oz
# the 24 V supply's mains feed: fuse and resistor first, then one plug for each thermostat, then the controller's relay
add("F4", bar("Fuseholder_XFCN_PTF-77-B", 22.5, 1.6, 2.6, 24.4, 9.4), 218.1, 25.5, 90, {"1": "l_filt", "2": "ps_f"}, "PTF-77-B")
add("R153", bar("R_Axial_Vishay_AC05_P22.5", 22.5, 1.2, 2.0, 18.0, 7.5), 206.2, -22.0, 180, {"1": "ps_f", "2": "ps_r"}, "AC05000008209JAC00")     # always hot: 10 mm to every plug, case, post and thermostat, so R147, cold but for the plug-in, stands by PS2
for r, y, n in (("J18", -16, ("tco_1", "tco_2")), ("J19", -6, ("k2_in", "tco_2"))): add(r, "J3", 165.8, y, 0, dict(zip("12", n)), "B2P3-VH(LF)(SN)")
for r in ("J3", "J18", "J19"):
    for q in part(r).Pads(): q.SetShape(p.PAD_SHAPE_CIRCLE); q.SetSize(V(2.5, 2.5))    # JLCPCB's own size; no pin 1: a thermostat has no direction
add("K2", relay2(), 280.79, -34.3, 270, {"1": "k2_12v", "4": "k2_low", "2": "k2_in", "3": "tco_l"}, "HF118F/012-1HS5", {"1": "coil", "4": "coil", "2": "contact", "3": "contact"})
add("D21", "D4", 277.2, -31.3, 270, {"1": "k2_12v", "2": "k2_low"}, "BAS116H,115", {"1": "K", "2": "A"})
add("NT1", tie(), 109.4, 170.0, 0, {"1": "pe", "2": "selv_gnd"}, "wide copper, no part", bom=False)
add("C182", "C27", 5.0, 128.97, 90, {"1": "line_zc_raw", "2": "selv_gnd"}, "C0603C102J5GACTU")   # the line sensor's light leads are 200 mm long now
add("C183", "C167", 41.9, 133.5, 90, {"1": "ct_sense_mon", "2": "ct_s2"}, "CL10C100JB8NNNC")
add("J17", "J6", 136.0, -32.5, 90, {"1": "pe_f", "2": "pe_f"}, "1704004")

for r, m in (("K2", "HF118F_1HS5"), ("F4", "XFCN_PTF-77-B"), ("R153", "AC05_P22.5"), *((j, "JST_B2P3-VH_with_plug") for j in ("J3", "J18", "J19"))):   # KiCad has none of these; models3d/make.py
    part(r).Models().clear(); q = p.FP_3DMODEL(); q.m_Filename = f"${{KIPRJMOD}}/../models3d/{m}.step"; part(r).Models().push_back(q)

# test pads on top (board only, like TP1 to TP59): the 24 V, and two low-voltage signals beside J4
for i, (r, n, x, y) in enumerate((("TP60", "v24_raw", 189.6, -28.7), ("TP61", "n_ls", 220.4, -26.8), ("TP62", "bus_fault", 38.2, 161.2), ("TP63", "bias_good", 39.6, 174.0),
                                   ("TP64", "ct_zc", 29.4, 140.5), ("TP65", "ct_sense_mon", 42.4, 140.2), ("TP66", "selv_gnd", 47.5, 141.0))):
    f = p.FOOTPRINT(part("TP9"))
    for _ in range(i + 1): f.m_Uuid.Increment()
    f.SetReference(r); f.SetValue(n); f.GetField("SourceInstance").SetText("board-only:" + r); f.SetPosition(V(x, y))
    for q in f.Pads(): q.SetSize(V(1.5, 1.5)); q.SetNet(net(n))
    b.Add(f)

DROP = ["C21", "C22", "C23", "C151", "C152", "J11", "F2", "R130", "R38"]
for r in DROP: b.Delete(part(r))


def move(ref, x, y, rot):
    f = part(ref); f.SetOrientationDegrees(rot); f.SetPosition(V(x, y))


move("J2", 174.0, 171.2, 0); move("J5", 232.0, 109.0, 0)                 # coil terminals
move("R22", 157.6, 170.0, 0); move("R23", 164.1, 170.0, 0)              # drain group A
move("R24", 256.0, 180.0, 180); move("R25", 248.5, 180.0, 180)          # drain group B
move("R67", 274.0, 118.0, 270); move("R68", 274.0, 125.0, 270)          # line sensor's resistors, live side
move("R70", 281.0, 118.0, 90); move("R69", 281.0, 125.0, 90)
move("U36", 145.75, 162.35, 180)
move("C3", 162.0, -22.0, 180); move("C4", 162.0, -12.0, 180)
move("J6", 109.4, 179.0, 90); move("J3", 165.8, -26.0, 0)
move("R42", 45.935, 135.0, 180); move("D4", 41.0, 137.6, 0); move("D5", 46.1, 137.6, 0)     # the coil current's 1 k and its clamps, from T1 to the comparators' end
move("R1", 226.0, part("R1").GetPosition().y / 1e6, 180)
for r, x, y in (("H1", 283.5, 181.5), ("H2", 217.5, -32.0), ("H8", 189.5, 180.5), ("H10", 148.5, 150.5), ("FID2", 286.0, 165.0)): move(r, x, y, 0)
for r in ("H1", "H2"): part(r).SetValue("M3 NYLON ONLY")
for r, x, y in (("H11", 262.0, -9.0), ("H12", 213.0, 97.0), ("H13", 285.0, 141.0)):      # the right third had no support for 118 mm
    f = p.FOOTPRINT(part("H1"))
    for _ in range(int(r[1:])): f.m_Uuid.Increment()
    f.SetReference(r); f.SetPosition(V(x, y)); b.Add(f)

RENET = {("F1", "2"): "l_sw", ("J2", "1"): "coil_out", ("J5", "1"): "coil_ret", ("R22", "1"): "coil_feed", ("R23", "2"): "coil_out",
         ("R24", "1"): "coil_ret", ("R24", "2"): "crbleed_3", ("C3", "2"): "pe_f", ("C4", "2"): "pe_f", ("J3", "1"): "tco_1", ("J3", "2"): "ps_r"}
for (r, n), t in RENET.items():
    for q in part(r).Pads():
        if q.GetNumber() == n: q.SetNet(net(t))

# ---------------------------------------------------------------- old copper that goes
X = lambda t: max(t.GetStart().x, t.GetEnd().x) / 1e6
Y = lambda t: max(t.GetStart().y, t.GetEnd().y) / 1e6
for t in list(b.GetTracks()):
    n, x, y = t.GetNetname(), X(t), Y(t)
    if (n in ("res_a", "coil_feed", "crbleed_1", "crbleed_2", "crbleed_3", "led1", "led2", "r1mid", "r2mid", "blw_l", "blw_lr", "l_f", "xbleed_mid")
            or (n == "line_zc_raw" and x > 118) or n == "pe" or (n == "selv_gnd" and at(t.GetStart()) == (26.25, 132.865) and at(t.GetEnd()) == (27.675, 132.865)) or (n == "n_filt" and y > 51 and x > 225)
            or (n == "l_filt" and x > 217.6 and (y > 55 or t.GetWidth() == MM(0.4))) or n == "tco_l" or (n == "sw_b" and x > 180) or (n == "selv_gnd" and x > 143)):
        b.Delete(t)
# the coil current's long run is now ct_s1, 3 ohm, and only its last 15 mm the 1 k node. Same path beside ct_s2; one of two parallel ends goes
SPARE = [((33.31, 129.0), (33.91, 129.0)), ((33.91, 129.0), (34.51, 129.59)), ((34.51, 129.59), (34.51, 130.0)), ((34.51, 130.0), (35.71, 131.19)), ((35.71, 131.19), (39.11, 131.19)), ((33.11, 128.79), (33.31, 129.0))]
gone = 0
for t in list(b.GetTracks()):
    n, x = t.GetNetname(), X(t); ends = sorted((at(t.GetStart()), at(t.GetEnd())))
    if n == "ct_s1" and min(ends)[0] > 132.2 and x > 132.4 or n == "ct_sense_mon" and x > 132.4 or n == "selv_gnd" and min(ends)[0] > 129.5 and x < 131 and 128 < Y(t) < 130.5: b.Delete(t)
    elif n == "ct_sense_mon" and any(max(abs(a - c) for q, r in zip(ends, sorted(s)) for a, c in zip(q, r)) < .011 for s in SPARE): b.Delete(t); gone += 1
    elif n == "ct_sense_mon" and x > 43.4: t.SetNet(net("ct_s1"))
assert gone == len(SPARE), gone
for z in list(b.Zones()):
    name = z.GetZoneName()
    if (name.startswith(("J2 stud", "J5 stud", "res_a J5", "coil_feed J2", "l_f F1")) or name.split("_")[1:2] and name.startswith("PE_R") and name.split("_")[1] in ("R1", "R22", "R23", "R24", "R25", "R67", "R68", "R69", "R70")):
        b.Delete(z)
for d in list(b.GetDrawings()):
    if d.GetLayer() == p.Edge_Cuts: b.Delete(d); continue
    x, y = at(d.GetPosition())
    if isinstance(d, p.PCB_TEXT) and (d.GetText().startswith(("BANK FIT", "B  B32", "H  B32", "TEMPER POWER")) or d.GetText() == "PE" or (d.GetText() == "NYLON" and (x, y) in ((152, 126.6), (194, 134.6)))): b.Delete(d)
    elif isinstance(d, p.PCB_SHAPE) and d.GetLayer() == p.F_SilkS and x > 143 and y > 110: b.Delete(d)

# ---------------------------------------------------------------- outline
OUT = [(0, 0), (130, 0), (130, -36.5), (290, -36.5), (290, 190), (0, 190)]
for a, c in zip(OUT, OUT[1:] + OUT[:1]):
    s = p.PCB_SHAPE(b, p.SHAPE_T_SEGMENT)
    s.SetStart(V(*a)); s.SetEnd(V(*c)); s.SetLayer(p.Edge_Cuts); s.SetWidth(MM(0.1)); b.Add(s)


# ---------------------------------------------------------------- new copper
def track(n, layer, w, *pts):
    for a, c in zip(pts, pts[1:]):
        t = p.PCB_TRACK(b)
        t.SetStart(V(*a)); t.SetEnd(V(*c)); t.SetWidth(MM(w)); t.SetLayer(layer); t.SetNet(net(n)); b.Add(t)


def via(n, x, y, size=0.6, hole=0.3):
    v = p.PCB_VIA(b)
    v.SetPosition(V(x, y)); v.SetWidth(MM(size)); v.SetDrill(MM(hole)); v.SetNet(net(n)); v.SetIsFree(True); b.Add(v)


def pour(n, layers, pts, prio=1, name=None):
    for l in (layers if isinstance(layers, tuple) else (layers,)):
        z = p.ZONE(b)
        z.SetLayer(l); z.SetNet(net(n)); z.SetAssignedPriority(prio); z.SetZoneName(name or f"{n} s59")
        o = z.Outline(); o.NewOutline()
        for q in pts: o.Append(V(*q))
        z.SetLocalClearance(MM(0.2)); z.SetMinThickness(MM(0.25)); z.SetPadConnection(p.ZONE_CONNECTION_FULL); z.SetIslandRemovalMode(p.ISLAND_REMOVAL_MODE_ALWAYS)
        b.Add(z)


rect = lambda x0, y0, x1, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]

# line current: fuse -> l_sw -> relay -> l_f, back through the gap under the fuse body
# These pours are wide because they cool the relay's contact pins and the fuse's clips (enclosure/board.py; widened 2026-12-24)
LSW = [(222.4, 9.1), (237.4, 9.1), (237.4, -16.5), (214.6, -16.5), (214.6, -0.8), (222.4, -0.8)]
LSW_IN = [(222.4, 9.1), (237.4, 9.1), (237.4, -21.5), (217.6, -21.5), (217.6, -16.5), (211.2, -16.5), (211.2, -0.8), (222.4, -0.8)]
pour("l_sw", FB, LSW, 2)
pour("l_sw", (IN1, IN2), LSW_IN, 2, "l_sw inner")
pour("l_sw", p.F_Cu, rect(217.6, -21.5, 237.4, -16.4), 3, "l_sw under the relay")
for x in (220.5, 222.5, 224.5):
    for y in (-15.0, -7.5, -5.5, -2.5): via("l_sw", x, y, 0.8, 0.4)
pour("l_f", p.F_Cu, [(236.8, 33.5), (236.8, 25.6), (240, 25.6), (240, 15.1), (265, 15.1), (265, 17.3), (273.5, 17.3), (273.5, 26.5), (279.5, 26.5), (279.5, 14.1), (267.8, 14.1),
                     (267.8, 12.3), (248.1, 12.3), (248.1, -2.6), (255.9, -2.6), (255.9, -21.5), (240.6, -21.5), (240.6, 12.3), (229.5, 12.3), (229.5, 33.5)], 2)
pour("l_f", p.B_Cu, [(248.1, 14), (248.1, -2.6), (255.9, -2.6), (255.9, -21.5), (240.6, -21.5), (240.6, 14), (236.6, 14), (236.6, 21.8), (240.6, 21.8)], 2)
pour("l_f", (IN1, IN2), [(240.6, 12), (248.1, 12), (248.1, -2.6), (255.9, -2.6), (255.9, -21.5), (240.6, -21.5)], 2, "l_f inner")
for x in (252.6, 254.6):
    for y in (-16.5, -13.5, -10.5, -6.0): via("l_f", x, y, 0.8, 0.4)
for i in range(4):
    for j in range(4): via("l_f", 242.0 + 1.6 * i, 5.0 + 1.6 * j, 0.8, 0.4)
track("l_f", p.F_Cu, 0.6, (227.46, 15.9), (230.5, 15.9))
track("xbleed_mid", p.F_Cu, 0.3, (224.54, 15.9), (224.54, 23.9))
track("l_f", p.B_Cu, 2.0, (245, -17), (245, -20.3), (213, -20.3))
for x in (213.0, 214.2): via("l_f", x, -20.3, 0.8, 0.4)
track("l_f", p.F_Cu, 0.8, (214.2, -20.3), (213, -20.3), (209.85, -17.15), (206.15, -17.15), (202.0, -13.0), (183.0, -13.0), (180.0, -10.0), (180.0, -6.3))      # soft start: 4.8 A for some ms, then K1 bridges it
track("l_sw", p.F_Cu, 2.0, (218.65, -11.6), (227.5, -11.6))
track("ss_mid", p.F_Cu, 2.0, (210.15, -11.6), (205.4, -6.85), (205.4, -6.3))
# relay coil, from the 24 V supply's own pins
track("v24_raw", p.B_Cu, 0.6, (208.7, 16.4), (198.5, 6.2), (198.5, -27.4))                       # both between the legs of R147 and R153
track("k1_coil", p.F_Cu, 0.6, (212.4, -30.8), (212.4, -25.5)); via("k1_coil", 212.4, -25.5)
track("k1_coil", p.B_Cu, 0.6, (212.4, -25.5), (233.0, -25.5), (235.1, -27.54))
J3S = lambda x1, y1: [(166.0, -35.5), (x1, -35.5), (x1, y1), (178.4, y1), (178.4, -30.6), (166.0, -30.6)]              # steps back from J3's pins
pour("v24_raw", p.F_Cu, J3S(193.1, -26.6), 1, "v24_raw cools R152")
pour("k1_coil", p.F_Cu, rect(196.9, -35.5, 213.2, -27.0), 1, "k1_coil cools R152")
pour("k1_coil", (p.B_Cu, IN2), J3S(213.2, -28.0), 1, "k1_coil cools R152 below")
pour("v24_raw", IN1, J3S(213.2, -26.6), 1, "v24_raw cools R152 inside")
via("v24_raw", 198.5, -27.4)
for x in (181.0, 182.5, 184.0, 185.5, 187.0):
    for y in (-34.5, -33.0, -31.9, -30.4, -27.4): via("v24_raw", x, y)
for i in range(5):
    for y in (-34.5, -33.0, -31.9, -30.4, -29.0): via("k1_coil", 206.5 + 1.4 * i if y in (-34.5, -29.0) else 207.5 + i, y)
for x in (199.7, 201.2, 202.7):
    for y in (-34.5, -33.0, -31.9, -30.4, -29.0): via("k1_coil", x, y)
track("n_ls", p.B_Cu, 0.6, (208.7, 24.4), (211.5, 21.6), (211.5, 15.2), (200.0, 3.7), (200.0, -25.5), (201.3, -26.8), (222.0, -26.8), (226.5, -31.3), (241.5, -31.3), (245.3, -27.54))
k, a = part("D10").FindPadByNumber("1").GetPosition(), part("D10").FindPadByNumber("2").GetPosition()
track("k1_coil", p.F_Cu, 0.6, at(k), (224.0, -25.5) if k.y > a.y else (221.5, at(k)[1]))
via("k1_coil", 224.0, -25.5)
track("n_ls", p.F_Cu, 0.6, at(a), (226.5, at(a)[1]), (226.5, -31.3))
via("n_ls", 226.5, -31.3)
track("n_ls", p.F_Cu, 0.6, (220.4, -26.8), (221.9, -26.8)); via("n_ls", 221.9, -26.8)
track("bus_fault", p.F_Cu, 0.3, (38.2, 161.2), (35.772, 161.2)); via("bus_fault", 35.772, 161.2)
track("bias_good", p.F_Cu, 0.3, (39.6, 174.0), (39.0, 174.0), (37.0, 172.0))
# filter capacitors to earth
track("l_filt", p.B_Cu, 0.8, (186, 31), (186, -8), (182, -12), (180, -14), (180, -17.3), (176.3, -21), (163, -21), (162, -22))      # between the rows of J3 and J18
track("n_filt", p.B_Cu, 0.8, (163.7, 24.4), (158.4, 19.1), (158.4, -2)); track("n_filt", p.B_Cu, 0.5, (158.4, -2), (161.05, -4.65), (161.05, -11.05), (162, -12))    # 8 mm to C4's earth pin, 3.2 to J19
track("pe_f", p.F_Cu, 2.0, (152, -12), (152, -22), (151.24, -22.8), (151.24, -32.5), (136, -32.5))
# wall-current sensor
track("wall_s1", p.F_Cu, 0.5, (259.38, -26.75), (262.23, -29.6), (266.9, -29.6), (268.04, -30.74), (268.04, -34.3))
track("wall_s1", p.F_Cu, 0.5, (266.2, -29.6), (266.2, -30.57))
track("wall_m", p.F_Cu, 0.5, (274.62, -26.75), (272.65, -28.72), (272.65, -34.3))
track("wall_m", p.F_Cu, 0.5, (270.96, -31.4), (272.65, -31.4)); track("wall_m", p.F_Cu, 0.5, (270.96, -34.3), (272.65, -34.3))
track("wall_m", p.F_Cu, 0.3, (272.65, -34.3), (272.65, -35.05), (273.1, -35.5), (277.45, -35.5), (278.22, -34.73), (278.22, -34.35))
track("wall_gnd", p.F_Cu, 0.5, (274.55, -34.35), (274.55, -29.9)); via("wall_gnd", 274.55, -29.9); track("wall_gnd", p.F_Cu, 0.4, (274.55, -34.35), (276.6, -34.35))
track("wall_gnd", p.B_Cu, 0.8, (274.55, -29.9), (274.25, -30.2), (259.4, -30.2), (258.2, -31.4), (258.2, -33.0))
track("wall_sense", p.F_Cu, 0.4, (266.2, -32.23), (265.83, -32.23), (264.8, -31.2), (257.4, -31.2), (256.2, -32.4), (256.2, -33.0))
# K2's coil: its own pair from the plug, never on the sensor's ground
track("k2_12v", p.B_Cu, 0.4, (260.2, -33.0), (260.2, -32.6), (261.2, -31.6), (263.2, -31.6), (264.6, -33.0), (279.49, -33.0), (280.79, -34.3))
track("k2_low", p.B_Cu, 0.4, (262.2, -33.0), (263.5, -34.3), (278.2, -34.3), (279.7, -35.8), (286.91, -35.8), (288.41, -34.3))
track("k2_12v", p.F_Cu, 0.4, (277.2, -32.7), (276.3, -32.7), (276.0, -33.0)); via("k2_12v", 276.0, -33.0)
track("k2_low", p.F_Cu, 0.4, (277.2, -29.9), (278.6, -29.9)); via("k2_low", 278.6, -29.9)
track("k2_low", p.B_Cu, 0.4, (278.6, -29.9), (280.2, -31.5), (286.4, -31.5), (288.41, -33.51), (288.41, -34.3))
# the 24 V supply's mains feed. K2's two wires lie over each other on the inner layers, under the fuse and round T2
track("l_filt", p.B_Cu, 1.0, (218.1, 25.5), (218.1, 31.0))
track("ps_f", IN1, 0.8, (218.1, 3.0), (202.2, 3.0), (200.6, 1.4), (200.6, -16.4), (206.2, -22.0))
track("ps_r", p.F_Cu, 1.0, (173.72, -26.0), (177.72, -22.0), (183.7, -22.0))
# copper that carries R153's heat off its two joints
pour("ps_r", p.F_Cu, rect(178.4, -23.3, 193.5, -14.2), 1, "ps_r cools R153"); pour("ps_r", (IN1, IN2), rect(178.4, -23.3, 197.5, -9.5), 1, "ps_r cools R153 inside"); pour("ps_r", p.B_Cu, rect(183.7, -24.6, 194.9, -10.0), 1, "ps_r cools R153 below")
pour("ps_f", p.F_Cu, rect(196.8, -23.6, 209.6, -14.0), 1, "ps_f cools R153"); pour("ps_f", p.B_Cu, rect(203.4, -23.6, 209.6, -11.0), 1, "ps_f cools R153 below")
pour("ps_f", (IN1, IN2), [(200.2, -23.4), (209.6, -23.4), (209.6, -9.0), (203.2, -9.0), (203.2, 0.0), (219.0, 0.0), (219.0, 5.0), (200.2, 5.0)], 1, "ps_f cools R153 inside")
track("tco_1", p.F_Cu, 1.0, (165.8, -26.0), (167.2, -24.6), (167.2, -17.4), (165.8, -16.0))
track("tco_2", p.F_Cu, 1.0, (173.72, -16.0), (173.72, -6.0))
LANE = [(213.0, 8.5), (219.5, 15.0), (261.8, 15.0), (261.8, -1.0), (266.8, -6.0)]
track("k2_in", IN1, 0.6, (165.8, -6.0), (180.3, 8.5), *LANE, (271.39, -6.0), (280.79, -15.4))
track("tco_l", IN2, 0.6, (163.7, 3.6), (168.6, 8.5), *LANE, (284.05, -6.0), (288.41, -10.36))
# l_filt to C2, clear of L1 pin 1 (l_f) by the 3.2 mm that every other mains pair has
track("l_filt", p.B_Cu, 1.0, (235.0, 40.5), (254.25, 40.5), (263.25, 49.5))
for name, swap in (("l_filt BR1.2-L1", {(236.0, 35.0): [(236.0, 36.3)], (228.0, 35.0): [(226.7, 36.3)], (228.0, 29.1): [(226.7, 29.1)]}), ("n_filt BR1.3-L1-C2", {(216.0, 34.0): [(209.0, 34.0), (216.0, 41.0)]})):
    (z,) = [z for z in b.Zones() if z.GetZoneName() == name]
    o = z.Outline().Outline(0); pts = [at(o.CPoint(i)) for i in range(o.PointCount())]; assert set(swap) <= set(pts), pts
    o.Clear()
    for q in pts:
        for r in swap.get(q, [q]): o.Append(V(*r))
    o.SetClosed(True); z.HatchBorder()

# leg A's feed: T1 pin 2, down through the board, under sw_a to group A
pour("coil_feed", p.F_Cu, rect(126.0, 80.0, 135.5, 101.0), 1, "coil_feed T1.2")
pour("coil_feed", p.B_Cu, [(126, 80), (151, 80), (151, 51), (166.4, 51), (166.4, 162.5), (155.4, 162.5), (155.4, 155), (153.4, 153), (153.4, 106), (126, 106)], 1, "coil_feed under sw_a")      # 1: under leg B's, by rule
pour("coil_feed", p.F_Cu, [(152.9, 51), (166.4, 51), (166.4, 162.5), (155.4, 162.5), (155.4, 155), (152.9, 153)], 1, "coil_feed group A")
pour("coil_feed", IN2, [(153.4, 55), (166.4, 55), (166.4, 162.5), (155.4, 162.5), (155.4, 155), (153.4, 153)], 1, "coil_feed group A inner")
for i in range(6):
    for j in range(8): via("coil_feed", 127.2 + 1.45 * i, 81.4 + 1.45 * j, 0.8, 0.4)
# group A to coil terminal 1
OUTS = [(171.4, 51), (184, 51), (184, 176.5), (168.5, 176.5), (168.5, 168), (171.4, 165)]
# 2: they win the shared gap with leg B by rule, not by the chance of their ids
pour("coil_out", FB, OUTS, 2); pour("coil_out", IN2, [(171.4, 55), *OUTS[2:0:-1][:0], (184, 55), (184, 162.5), (171.4, 162.5)], 2, "coil_out inner")
for j in range(7): via("coil_out", 182.6, 164.8 + 1.6 * j, 0.8, 0.4); via("coil_out", 181.0, 164.8 + 1.6 * j, 0.8, 0.4)
track("coil_feed", p.F_Cu, 0.4, (156.6, 162), (156.14, 163.5), (156.14, 170))
track("crbleed_1", p.F_Cu, 0.4, (159.06, 170), (162.64, 170))
track("coil_out", p.F_Cu, 0.4, (165.56, 170), (169.5, 170))
# leg B to group B: both faces down the corridor, then the back and an inner layer under group B
(z,) = [z for z in b.Zones() if z.GetZoneName().startswith("sw_b leg B-")]
o = z.Outline().Outline(0)
pts = [at(o.CPoint(i)) for i in range(o.PointCount())]
i = pts.index((183.0, 50.0)); assert pts[i:i + 6] == [(183, 50), (183, 114.4), (192, 114.4), (192, 113), (200.6, 113), (200.6, 37.2)], pts[i:]
FIELD = [(200.6, 114.5), (246, 114.5), (246, 183.5), (197, 183.5), (194.5, 176.6)]
pts[i:i + 5] = [(188.6, 50), (188.6, 176.6), *FIELD[::-1]]
o.Clear()
for q in pts: o.Append(V(*q))
o.SetClosed(True); z.HatchBorder()
pour("sw_b", p.F_Cu, [(153, 37.3), (200.6, 37.3), (200.6, 118), (209.5, 118), (209.5, 176.6), (188.6, 176.6), (188.6, 50), (153, 47.5)], 1, "sw_b front")
pour("sw_b", IN2, [(188.6, 118), (246, 118), (246, 183.5), (197, 183.5), (194.5, 176.6), (188.6, 176.6)], 1, "sw_b inner")
for i in range(4):
    for j in range(4): via("sw_b", 154.5 + 1.6 * i, 38.8 + 1.6 * j, 0.8, 0.4); via("sw_b", 192.5 + 1.6 * i, 118 + 1.6 * j, 0.8, 0.4); via("sw_b", 192.5 + 1.6 * i, 168 + 1.6 * j, 0.8, 0.4)
track("sw_b", p.F_Cu, 0.4, (247.04, 180), (243.9, 180)); via("sw_b", 243.9, 180, 0.8, 0.4)
track("crbleed_3", p.F_Cu, 0.4, (249.96, 180), (254.54, 180))
track("coil_ret", p.F_Cu, 0.6, (257.46, 180), (261.8, 180))
# group B to coil terminal 2
RET = [(226.5, 104), (237.5, 104), (238.7, 113), (262.6, 113), (262.6, 181), (221.5, 181), (221.5, 112), (226.5, 112)]
pour("coil_ret", p.F_Cu, RET, 1); pour("coil_ret", IN1, [(221.5, 119), (262.6, 119), (262.6, 178), (221.5, 178)], 1, "coil_ret inner")
# line sensor: mains side
track("l_filt", p.B_Cu, 0.6, (263.25, 49.5), (260.3, 52.5), (260.3, 108.5), (267.0, 115.2), (274, 115.2)); via("l_filt", 274, 115.2); track("l_filt", p.F_Cu, 0.4, (274, 115.2), (274, 116.54))
track("n_filt", p.B_Cu, 0.6, (285.75, 49.5), (277, 58.3), (277, 110), (281, 114), (281, 115.2)); via("n_filt", 281, 115.2); track("n_filt", p.F_Cu, 0.4, (281, 115.2), (281, 116.54))
track("r1mid", p.F_Cu, 0.3, (274, 119.46), (274, 123.54)); track("r2mid", p.F_Cu, 0.3, (281, 119.46), (281, 123.54))
track("led1", p.F_Cu, 0.3, (274, 126.46), (274, 130.5), (274, 186.4), (273.3, 187.1), (151.3, 187.1), (150.5, 186.3), (150.5, 163.62))
track("led2", p.F_Cu, 0.3, (281, 126.46), (281, 130), (274.7, 136.3), (274.7, 187.0), (274.0, 187.7), (152.3, 187.7), (152.0, 188.0)); via("led2", 152.0, 188.0)
track("led2", p.B_Cu, 0.3, (152.0, 188.0), (152.0, 161.08)); via("led2", 152.0, 161.08); track("led2", p.F_Cu, 0.3, (152.0, 161.08), (150.5, 161.08))
# line sensor: low-voltage side
track("line_zc_raw", p.F_Cu, 0.25, (141, 163.62), (139.2, 163.62), (111.0, 135.42), (111.0, 129.07)); via("line_zc_raw", 111.0, 129.07)
track("line_zc_raw", p.F_Cu, 0.25, (7.75, 129.745), (5.0, 129.745)); track("selv_gnd", p.F_Cu, 0.3, (5.0, 128.195), (5.0, 127.1)); via("selv_gnd", 5.0, 127.1)
track("line_zc_raw", p.B_Cu, 0.25, (111.0, 129.07), (89.87, 129.07))
track("selv_gnd", p.F_Cu, 0.4, (141, 161.08), (139.2, 161.08)); via("selv_gnd", 139.2, 161.08)
# coil current: R39's own terminal to the run; at the other end R42, the clamps, C183 and the way down to the comparators
for t in list(b.GetTracks()):
    if t.GetNetname() == "ct_s1" and min(at(t.GetStart()), at(t.GetEnd()))[0] < 43.4: b.Delete(t)
track("ct_s1", p.F_Cu, 0.25, (132.33, 130.18), (132.33, 131.78), (129.82, 131.78)); track("ct_s1", p.F_Cu, 0.25, (54.91, 132.59), (47.4, 132.59), (47.4, 135.0))
track("ct_sense_mon", p.F_Cu, 0.25, (44.47, 135.0), (44.47, 137.6), (42.4, 137.6), (42.4, 140.2)); track("ct_sense_mon", p.F_Cu, 0.25, (44.47, 135.0), (43.745, 134.275), (43.31, 134.275), (43.31, 132.59))
track("ct_sense_mon", p.F_Cu, 0.25, (43.31, 134.275), (41.9, 134.275)); track("ct_s2", p.F_Cu, 0.25, (41.9, 132.725), (41.9, 131.88), (42.0, 131.78), (43.6, 131.78))
track("v3v3", p.F_Cu, 0.4, (39.6, 137.6), (39.6, 139.2)); via("v3v3", 39.6, 139.2); track("selv_gnd", p.F_Cu, 0.4, (47.5, 137.6), (47.5, 139.2), (47.5, 141.0)); via("selv_gnd", 47.5, 139.2)
track("ct_zc", p.F_Cu, 0.25, (29.4, 140.5), (31.11, 140.5)); via("ct_zc", 31.11, 140.5)
# earth to low-voltage ground, once, at the earth terminal: 8 mm wide all the way into the ground plane
track("pe", p.F_Cu, 2.0, (109.4, 179), (124.64, 179)); pour("pe", p.F_Cu, rect(105.4, 169.5, 113.4, 180.0), 2, "pe at J6")
for pad in part("J6").Pads(): pad.SetLocalZoneConnection(p.ZONE_CONNECTION_FULL)               # its footprint asks for thin spokes, which would be the narrow place of the tie
pour("selv_gnd", p.F_Cu, rect(105.4, 159.5, 113.4, 167.5), 2, "selv_gnd earth tie")
for i in range(5):
    for j in range(4): via("selv_gnd", 106.4 + 1.5 * i, 160.7 + 1.5 * j, 0.8, 0.4)

# ---------------------------------------------------------------- R3: the heat (../OPEN.md H37, ../heat-1800/README.md)
def gone_track(n, layer, a, c):
    """The one track of net n between these two points goes"""
    k = [t for t in b.GetTracks() if t.GetClass() != "PCB_VIA" and t.GetNetname() == n and t.GetLayer() == layer and {at(t.GetStart()), at(t.GetEnd())} == {a, c}]
    assert k, (n, a, c)
    for t in k: b.Delete(t)


def gone_via(n, *where):
    for w in where:
        k = [t for t in b.GetTracks() if t.GetClass() == "PCB_VIA" and t.GetNetname() == n and at(t.GetPosition()) == w]
        assert len(k) == 1, (n, w); b.Delete(k[0])


def outline(name, layer, pts):
    (z,) = [z for z in b.Zones() if z.GetZoneName() == name and z.IsOnLayer(layer)]
    o = z.Outline().Outline(0); o.Clear()
    for q in pts: o.Append(V(*q))
    o.SetClosed(True); z.HatchBorder()


F_, B_ = p.F_Cu, p.B_Cu
# (a) leg_ret comes down to C56 and to U2 on top, from R5's own copper: its via stood in the middle of sw_b, and its track cut the return plane. R13 turned round, so that its leg_ret end is the lower one
gone_via("leg_ret", (46.38, 23.3)); gone_track("leg_ret", IN1, (46.38, 23.3), (46.38, 12.2))
for a, c in (((46.375, 21.8), (46.38, 23.3)), ((46.4, 23.5), (46.38, 23.3)), ((45.6, 24.3), (46.4, 23.5)), ((45.6, 24.9), (45.6, 24.3)), ((40.4, 30.1), (45.6, 24.9)), ((40.4, 33.3), (40.4, 30.1)), ((39.8, 33.9), (40.4, 33.3))): gone_track("leg_ret", F_, a, c)
gone_track("leg_a-gate_l", F_, (41.4, 12.425), (42.45, 12.425)); part("R13").SetOrientationDegrees(270)
track("leg_a-gate_l", F_, 0.4, (41.4, 10.775), (42.45, 10.775))
# R11's via, at Q2, 0.55 mm further from the pins: its hole in the planes left bus_p only 1.5 mm past Q2's gate pin, the warmest place of all. As far as R54's end allows
gone_via("sw_a", (59.6, 13.3)); track("sw_a", F_, 0.3, (59.6, 13.3), (59.75, 13.45), (59.75, 13.85)); via("sw_a", 59.75, 13.85)
outline("leg_ret Q6.3-R5.1-R13.2", F_, [(31.0, 0.6), (43.6, 0.6), (43.6, 8.2), (42.1, 9.7), (42.1, 15.2), (42.85, 16.0), (42.85, 21.4), (44.3, 22.85), (47.2, 22.85), (47.2, 24.4), (41.3, 24.4), (41.3, 13.0), (39.0, 13.0), (39.0, 12.2), (31.0, 12.2)])
track("leg_ret", F_, 0.4, (46.375, 21.8), (46.375, 23.6))
track("leg_ret", F_, 0.8, (43.9, 23.8), (43.9, 31.9), (42.9, 32.9), (40.8, 32.9), (39.8, 33.9))
# Q6's C63 likewise: its way back crossed the plus plane aslant and cut 8 mm out of what feeds Q5. It now runs in the return plane, a slot of 0.7 mm
gone_track("leg_ret", IN2, (24.27, 23.3), (19.3, 9.7)); track("leg_ret", IN1, 0.3, (24.27, 23.3), (24.27, 11.5))
# (b) the shunt's sense pair on top, over the whole return plane, 0.4 apart from centre to centre; it dives only at y 30, in the hole that C40's pin makes anyway
gone_via("ocp_kelvin_p", (35.0, 12.1)); gone_via("ocp_kelvin_n", (35.0, 13.1), (41.3, 31.8))
for n, l, pts in (("ocp_kelvin_p", IN1, ((35.0, 12.1), (42.2, 12.1), (42.2, 30.8))), ("ocp_kelvin_n", IN1, ((35.0, 13.1), (41.3, 13.1), (41.3, 31.8)))):
    for a, c in zip(pts, pts[1:]): gone_track(n, l, a, c)
for a, c in (((35.0, 20.55), (35.95, 21.5)), ((35.95, 21.5), (35.95, 39.6))): gone_track("leg_b-out_l", F_, a, c)
track("leg_b-out_l", F_, 0.6, (35.0, 20.55), (32.6, 22.95), (32.6, 30.3), (35.95, 33.65), (35.95, 39.6))
track("ocp_kelvin_p", F_, 0.2, (35.0, 12.1), (34.45, 12.65), (34.45, 13.65), (36.0, 15.2), (36.0, 29.6), (36.8, 30.4), (39.9, 30.4), (40.4, 30.9), (42.1, 30.9), (42.2, 30.8))
track("ocp_kelvin_n", F_, 0.2, (35.0, 13.1), (35.1, 13.2), (35.1, 13.73), (36.4, 15.03), (36.4, 29.43), (36.97, 30.0), (41.3, 30.0)); via("ocp_kelvin_n", 41.3, 30.0)
track("ocp_kelvin_n", IN2, 0.3, (41.3, 30.0), (41.3, 31.8))
# (c) R5's return pad: straight down to C40's pin on top, and six vias in its upper edge. The old ones stood lower and took a bite out of sw_b and of the plus plane
gone_via("hv_ret", (35.75, 16.25), (35.8, 15.3), (34.95, 14.6), (36.75, 14.55), (35.85, 13.95), (37.65, 13.95))
outline("hv_ret R5.4", F_, [(36.7, 13.3), (40.9, 13.3), (40.9, 29.6), (36.7, 29.6)])
for x, y in ((37.0, 14.6), (37.7, 14.6), (39.4, 14.6), (40.2, 14.6), (39.45, 13.75), (40.2, 13.75)): via("hv_ret", x, y, 0.8, 0.4)      # none beside the sense contact at x 38.5
for x, y in ((37.3, 27.4), (37.3, 28.6)): via("hv_ret", x, y, 0.6, 0.3)
for x, y in ((37.1, 9.1), (40.0, 8.7), (36.0, 9.5), (36.0, 8.5), (36.0, 7.5), (39.9, 7.7)): via("leg_ret", x, y)
# (d) C5's return stitches out of the way of the plus plane
# all of them now stand in one wall from the plane's right-hand edge, none lower than y 66, and the current has 7 mm on the left and all the plane below
gone_via("hv_ret", (216.0, 71.0), (220.5, 71.0), (205.6, 72.6), (207.8, 72.6), (205.6, 55.2), (207.8, 55.2))
for x, y in ((216.0, 63.5), (220.5, 63.5), (209.2, 53.4), (209.2, 55.5), (209.2, 57.6), (209.2, 59.7)): via("hv_ret", x, y, 1.6, 0.8)
# F1's clip and K1's contact pin: their copper goes on below, under the board, where nothing else is
pour("l_sw", (IN1, IN2, B_), rect(222.4, 8.0, 234.0, 15.0), 1, "l_sw cools F1 and K1")      # not longer: it also cools the copper under thermostat K18, which must feel a bad contact in time
pour("l_f", (IN1, IN2, B_), rect(237.6, 10.0, 256.0, 21.4), 1, "l_f cools K1")
# R152: more holes at its ends
for x in (189.4, 190.7):
    for y in (-34.5, -33.0, -31.9, -30.4): via("v24_raw", x, y)
for y in (-31.9, -30.8, -29.7): via("v24_raw", 192.0, y); via("k1_coil", 198.0, y)      # in its pads: the maker fills and caps every via
# K1's two coil pins get copper of their own to lose the relay's heat
pour("k1_coil", (F_, IN1, IN2, B_), rect(222.5, -35.5, 241.7, -24.7), 1, "k1_coil cools K1")
pour("k1_coil", (F_, IN1, IN2, B_), rect(210.0, -28.1, 222.5, -24.7), 2, "k1_coil, R152 to K1")      # R152's end is 15 C warmer: the bridge below the tray's hole H2 brings its heat over
pour("n_ls", (F_, IN1, IN2, B_), rect(243.2, -35.5, 253.0, -24.7), 1, "n_ls cools K1")
# Q3 to R5: the inner leg_ret goes 3 mm lower, 8 mm wide past Q3's drain instead of 5
outline("leg_ret sources", IN1, [(18.0, 0.6), (58.0, 0.6), (58.0, 17.7), (42.6, 17.7), (42.6, 12.5), (18.0, 12.5)])
# Q3's drain to Q2's source: 5.6 mm of strip between the pins and sw_b instead of 3.8
outline("sw_a leg-A link", B_, [(46.5, 0.6), (76.5, 0.6), (76.5, 15.2), (47.5, 15.2), (47.5, 12.5), (46.5, 12.5)])
# sw_b under the board: a straight upper edge, the holes round other nets are left to the filler
outline("sw_b leg B-C21..C23", B_, [(200.6, 37.2), (188.0, 37.2), (188.0, 36.8), (150.0, 36.8), (150.0, 37.2), (110.0, 37.2), (110.0, 19.7), (100.5, 19.7), (100.5, 15.6), (83.7, 15.6), (83.7, 9.8), (79.7, 9.8), (79.7, 18.4), (44.5, 18.4), (44.5, 15.7), (31.0, 15.7), (31.0, 0.6), (12.5, 0.6), (12.5, 9.7), (0.6, 9.7), (0.6, 27.0),
                                    (77.0, 27.0), (77.0, 27.3), (100.5, 27.3), (100.5, 50.0), (188.6, 50.0), (188.6, 176.6), (194.5, 176.6), (197.0, 183.5), (246.0, 183.5), (246.0, 114.5), (200.6, 114.5)])
# the four gate resistors, 0.18 W each, and those that turn off, 0.05 W each, get copper at both ends. Q6's last one stays narrow: the shunt's sense pair runs past it
for g, n in ((4.5, "leg_b-%s_h"), (22.5, "leg_b-%s_l"), (44.6, "leg_a-%s_l"), (62.6, "leg_a-%s_h")):
    pour(n % "off", F_, rect(g + 2.0, 15.0, g + 10.8, 20.2), 1, f"{n % 'off'} cools its resistor")
    if g != 22.5: pour(n % "out", F_, rect(g + 10.8, 15.0, g + 13.6, 20.2), 1, f"{n % 'out'} cools its other resistor")
    pour(n % "out", F_, rect(g - 1.7, 8.7, g + 3.3, 14.3), 3, f"{n % 'out'} cools its resistor"); pour(n % "gate", F_, rect(g - 1.6, 14.9, g + 2.0, 20.3), 3, f"{n % 'gate'} cools its resistor")
# an old thin l_filt track, beside l_filt's own pour and partly out of it, pushed sw_b back; the pour does its work
for a, c in (((91.7, 4.6), (93.7, 6.6)), ((93.7, 6.6), (93.7, 8.0)), ((93.7, 8.0), (101.3, 15.6)), ((101.3, 15.6), (112.1, 15.6)), ((112.1, 15.6), (130.1, 33.6))): gone_track("l_filt", B_, a, c)
# (e) solid copper bars on the bared pours
# mains to the bridge: at 60 Hz the whole bar counts, and its strips lie in the warmest corner
W = [("n_filt", 1, 6, 18, 117.7, 19.6, 90, False), ("n_filt", 1, 5, 40, 143.6, 30.6, 0, False), ("n_filt", 1, 5, 40, 185.0, 30.6, 0, False),
     ("l_filt", 1, 6, 18, 117.7, 19.6, 90, True), ("l_filt", 1, 3, 30, 135.0, 31.4, 0, True), ("l_filt", 1, 3, 30, 168.0, 31.2, 0, True), ("l_filt", 1, 3, 30, 201.5, 31.4, 0, True),
     ("sw_b", 1, 5, 16, 19.7, 16.5, 0, True), ("sw_b", 1, 6, 25, 176.0, 43.2, 0, True), ("sw_a", 1, 6, 11, 106.8, 33.3, 90, False),
     ("sw_b", 1, 5, 40, 48.6, 21.1, 0, True), ("sw_b", 1, 5, 21, 86.4, 21.1, 0, True), ("sw_b", 1, 6, 25, 105.3, 33.2, 90, True), ("sw_b", 1, 6, 25, 122.8, 43.6, 0, True), ("sw_b", 1, 6, 25, 149.3, 43.6, 0, True),
     ("sw_a", 1, 5, 21, 62.3, 12.5, 0, True), ("sw_a", 1, 3, 6, 74.83, 10.6, 90, False), ("sw_a", 1, 3, 6, 74.83, 10.6, 90, True), ("sw_a", 1, 5, 16, 85.5, 13.4, 0, False), ("sw_a", 1, 6, 18, 99.8, 24.2, 0, False), ("sw_a", 1, 6, 25, 121.6, 42.6, 0, False), ("sw_a", 1, 6, 11, 141.2, 42.6, 0, False),
     ("sw_a", 1, 6, 25, 145.6, 61.5, 90, False), ("sw_a", 1, 6, 11, 145.6, 81.5, 90, False),
     ("hv_ret", 1, 3, 6, 38.9, 19.6, 90, False), ("l_f", 1, 6, 18, 244.1, -7.4, 90, True), ("l_sw", 1, 6, 18, 226.1, -6.8, 90, True), ("v24_raw", 1, 4.5, 14, 183.5, -32.7, 0, False), ("k1_coil", 1, 6, 11, 204.9, -31.5, 0, False), ("l_f", 1, 4, 11, 253.5, -9.4, 90, True), ("l_f", 1, 4, 11, 246.4, -19.3, 0, True)]
for i, (n, t, w, l, x, y, rot, under) in enumerate(W, 1):
    add(f"W{i}", copper_bar(l, w), x, y, rot, {"1": n, "2": n}, f"HoT-{t}-{w}-{l}-I-{'N' if l == 6 else 'W'}-D", {"1": "a", "2": "b"}, under=under)

# low-voltage planes end at x 141.8, 8 mm from U36's live pins, and reach down to U36
for z in b.Zones():
    if z.GetZoneName() in ("selv_gnd SELV island", "v3v3 SELV island"):
        o = z.Outline()                                    # changed in place: a polygon handed over from Python is freed under the zone
        for op, q4 in ((o.BooleanIntersection, rect(-5, -5, 141.8, 195)), (o.BooleanAdd, rect(100, 128, 141.8, 168))):
            box = p.SHAPE_POLY_SET(); box.NewOutline()
            for q in q4: box.Append(V(*q))
            op(box)
        o.Simplify(); assert o.OutlineCount() == 1 and o.HoleCount(0) == 0 and 8000 < o.Area() / 1e12 < 25000, o.Area() / 1e12
        z.HatchBorder()


def keepout(x, y, d, layers):
    import math
    z = p.ZONE(b)
    z.SetIsRuleArea(True); z.SetDoNotAllowZoneFills(True)
    for no in (z.SetDoNotAllowTracks, z.SetDoNotAllowVias, z.SetDoNotAllowPads, z.SetDoNotAllowFootprints): no(False)
    ls = p.LSET()
    for l in layers: ls.AddLayer(l)
    z.SetLayerSet(ls); o = z.Outline(); o.NewOutline()
    for k in range(48): o.Append(V(x + d / 2 * math.cos(k * math.pi / 24), y + d / 2 * math.sin(k * math.pi / 24)))
    b.Add(z)


def escape(name, x0, y0, x1, y1):
    """The small area by one resistor pad in which that part's own 1.8 mm rule holds; the number is the pad's."""
    z = p.ZONE(b)
    z.SetIsRuleArea(True); z.SetZoneName("PE_" + name); z.SetLayer(p.F_Cu)
    for no in (z.SetDoNotAllowTracks, z.SetDoNotAllowVias, z.SetDoNotAllowPads, z.SetDoNotAllowFootprints, z.SetDoNotAllowZoneFills): no(False)
    o = z.Outline(); o.NewOutline()
    for q in rect(x0, y0, x1, y1): o.Append(V(*q))
    b.Add(z)


for a, m, c, x in (("R67_1", ("R67_2", "R68_1"), "R68_2", 274), ("R70_2", ("R70_1", "R69_2"), "R69_1", 281)):
    escape(a, x - 1, 114.2, x + 1, 117.7); escape(c, x - 1, 125.4, x + 1, 131)
    for n in m: escape(n, x - 1, 118.2, x + 1, 124.8)
escape("R22_1", 155.4, 161.5, 157.1, 171); escape("R22_2", 158, 169, 163.7, 171); escape("R23_1", 158, 169, 163.7, 171); escape("R23_2", 164.6, 169, 170.5, 171)
escape("R24_1", 256.5, 179, 262.6, 181); escape("R24_2", 249, 179, 255.5, 181); escape("R25_1", 249, 179, 255.5, 181); escape("R25_2", 242.5, 179, 248, 181)
escape("R1_1", 226.5, 15, 231.5, 17); escape("R1_2", 223.6, 15, 225.6, 24.8)

keepout(232, 109, 15.4, (IN1, IN2))                       # J5's spigot is coil_ret: 5 mm to the bus planes
for r in ("H1", "H2", "H8", "H10", "H11", "H12", "H13"): keepout(*at(part(r).GetPosition()), 7.4, FB)


# ---------------------------------------------------------------- print
def text(t, x, y, size=1.3, layer=p.F_SilkS, rot=0):
    q = p.PCB_TEXT(b); q.SetText(t); q.SetPosition(V(x, y)); q.SetTextAngleDegrees(rot); q.SetLayer(layer); q.SetTextSize(V(size, size)); q.SetTextThickness(MM(max(.15, size * .15))); b.Add(q)


text("TEMPER POWER S59 R3\n120 V 1800 W  2026-12-29", 150.0, -5.45, 1.1)          # clear of W28
text("COIL 1", 174, 179.5); text("COIL 2", 222, 108); text("FILTER EARTH", 143.6, -27.5); text("EARTH", 117, 173.5)
text("LIVE LEAD GOES THROUGH T2\nSLEEVE AND TIE LIVE AND NEUTRAL:\nTHEY MUST NOT TOUCH J16'S PLUG", 267.2, -14.4, 0.8)
text("J16 TO J14", 252.7, -28.5, 0.8, rot=90); text("L", 274.6, -0.3); text("N", 284.1, -0.3)
for r, x, y in (("H1", 283.5, 177.0), ("H2", 214.0, -27.6), ("H8", 189.5, 176.0), ("H10", 148.5, 146.0), ("H11", 262.0, -4.6), ("H12", 213.0, 101.4), ("H13", 284.0, 145.4)): text("NYLON", x, y, 0.9)
part("J16").Reference().SetVisible(False)
for t, x, y, z in (("J3 HEATSINK\nTHERMOSTATS", 182.3, -27.7, 1), ("J18 JET PLATE\nTHERMOSTAT", 183, -16.1, 1), ("J19 K1\nTHERM.", 178.7, -1.9, .9), ("24 V OFF UNLESS ALL\nTHREE ARE PLUGGED IN", 185, -12.7, .8),
                   ("F4 315 mA\nT 250 V", 226.6, 19.9, .8), ("R153 IS HOT:\nWIRES 10 mm OFF", 202.5, -14.4, .8), ("24 V + LIVE", 192.4, -27.0, .8), ("24 V - LIVE", 220.4, -25.1, .8), ("EARTH TIE", 109.4, 158.4, .8), ("BUS FAULT", 43.2, 161.2, .8), ("BIAS GOOD", 44.8, 174.0, .8), ("CT ZC", 29.4, 142.1, .8), ("CT", 42.4, 141.9, .8), ("GND", 47.5, 142.7, .8)):
    text(t, x, y, z)
for r, x, y in (("K1", 228.7, -21.5), ("H2", 221.0, -34.8), ("H11", 267.4, -9.0), ("T2", 267.0, -23.6), ("R153", 200.0, -16.9), ("R147", 199.0, -11.8), ("PS2", 196.0, -0.75), ("R1", 230.6, 15.9), ("R2", 230.6, 23.9), ("K2", 277.6, -10.4), ("R42", 50.3, 135.3), ("D4", 36.9, 138.4), ("D5", 50.0, 137.6)): part(r).Reference().SetPosition(V(x, y))
for r in [f"H{n}" for n in range(1, 14)] + ["R148", "C180", "R151", "R150", "C182", "D21", "F4", "J3", "J18", "J19", *(f"TP{n}" for n in range(60, 67)), "NT1"]: part(r).Reference().SetVisible(False)   # over the edge or on other print
text("SPARE", 169, 158.2); text("SPARE", 249, 170.5); text("DANGER: HIGH VOLTAGE", 200, 187)
for d in b.GetDrawings():
    if isinstance(d, p.PCB_TEXT) and d.GetText().startswith("H2-H10"): d.SetText(d.GetText().replace("H2-H10", "H1-H13"))
    if isinstance(d, p.PCB_TEXT) and d.GetText().startswith("DANGER: MAINS AND"): d.SetText("DANGER: MAINS, 400 V DC, 850 V PEAK\nAT THE COIL. HOT SIDE IS NOT EARTHED"); d.SetPosition(V(138.07, 36.6))      # was on W21 and W22
for l in (Path(__file__).resolve().parent / "print.tsv").read_text().splitlines()[1:]:      # names that lay on solder, now beside their part; "-": no room near it, not printed. print_check.py proves all of it
    r, x, *more = l.split("\t"); q = part(r).Reference()
    if x == "-": q.SetVisible(False); continue
    y, turn, size = map(float, more); q.SetTextSize(V(size, size)); q.SetTextThickness(MM(.15)); q.SetKeepUpright(True); q.SetTextAngleDegrees(turn); q.SetPosition(V(float(x), y))

PULL = ("0603WAF3302T5E", "0603WAF1002T5E")               # R125, the line sensor's pull-up, 33 k to 10 k: at 33 k the pulse could be under 300 us
TRIG, CHOKE = ("SN74LVC1G17DBVR", "74LVC1G17GV,125"), ("B82726S2243A020", "B82726S2203A020")      # JLCPCB has 3 of the first. TI's -Q1 part has wider
# limits: U40's bias-loss trip would go from 83 to 135 us and its start margin to nothing. Nexperia's are tighter: 74 us, 0.39 V (ORDER.md). The choke's data sheet name is the 20 A one
BUS = ("B32676G1905K000", "B32676G1106K")                 # C5, C6: 9 uF has no stock; 10 uF, 750 V, same case and pins (ORDER.md, tank/bus_caps.txt)
OFF = ("PMEG6030EP,115", "RB058LAM150TR")                 # D6 to D9, the turn-off diodes: 60 V to 150 V, same land (lands/lands.tsv, zapote DECISIONS 95). D10 at K1 keeps the 60 V one
for v, refs in ((PULL, ["R125"]), (TRIG, ["U15", "U24", "U40", "U47"]), (CHOKE, ["L1"]), (BUS, ["C5", "C6"]), (OFF, ["D6", "D7", "D8", "D9"])):
    for r in refs: assert part(r).GetValue() == v[0]; part(r).SetValue(v[1]); part(r).SetField("MPN", v[1])
EMPTY = ("C55", "C56", "C62", "C63")                       # the 4.7 nF from gate to source: not fitted, pads and value stay (zapote power-stage-120v DECISIONS 95)
for r in EMPTY: assert part(r).GetValue() == "GRM1885C1H472JA01D"; part(r).SetDNP(True); part(r).SetExcludedFromBOM(True); part(r).SetExcludedFromPosFiles(True)

b.BuildConnectivity()
for z in b.Zones(): z.HatchBorder()
p.ZONE_FILLER(b).Fill(b.Zones())
assert p.SaveBoard(str(path), b)
seen = {}                                                 # a copied part still carries its original's identities: give repeats their own


def fresh(m):
    seen[m[1]] = k = seen.get(m[1], 0) + 1
    return m[0] if k == 1 else f'(uuid "{uuid.uuid5(uuid.UUID(m[1]), str(k))}")'


path.write_text(re.sub(r'\(uuid "([^"]+)"\)', fresh, path.read_text()))
s, lib = sch.schematic(Path("section.kicad_sch").read_text(), Path("native21.kicad_sym").read_text(), DROP, RENET, new)
assert s.count(PULL[0]) == 2                              # R125's symbol and its one instance
assert s.count(TRIG[0]) == 8 and s.count(CHOKE[0]) == 2 and s.count(BUS[0]) == 4
for v in (PULL, TRIG, CHOKE, BUS): s, lib = s.replace(*v), lib.replace(*v)
assert s.count(OFF[0]) == 10                              # D6 to D10, symbol and instance each
for r in ("D6", "D7", "D8", "D9"):
    one = lambda head, t: re.subn(r'(\(symbol %s(?:(?!\(symbol ).)*?"Value" ")%s"' % (head, re.escape(OFF[0])), r'\g<1>%s"' % OFF[1], t, count=1, flags=re.S)
    s, n = one(r'"Native21:Part_%s"' % r, s); s, m = one(r'\(lib_id "Native21:Part_%s"\)' % r, s); lib, k = one('"Part_%s"' % r, lib); assert (n, m, k) == (1, 1, 1), r
assert s.count(OFF[0]) == 2 and s.count(OFF[1]) == 8
for r in EMPTY:
    s, n = re.subn(r'(\(symbol \(lib_id "Native21:Part_%s"\) \(at [^)]*\) \(unit 1\)\s*)\(in_bom yes\) \(on_board yes\) \(dnp no\)' % r, r"\1(in_bom no) (on_board yes) (in_pos_files no) (dnp yes)", s)
    assert n == 1, r
Path("section.kicad_sch").write_text(s); Path("native21.kicad_sym").write_text(lib)
print("s59 written:", len(b.GetFootprints()), "parts")
