"""Draws the capacitor board: fifteen 100 nF capacitors in parallel between two M4 terminals. Run with KiCad's Python: make.py OUT.kicad_pcb

Parts are copied from the s57 power board, so the lands are the ones checked there. FEED (from the power board's J2) is the
top copper, COIL (to the coil) the bottom copper, both full width. R1 to R2 drain the capacitors after a stop.
"""
import math, sys
from pathlib import Path
import pcbnew as p

HERE = Path(__file__).resolve().parent
src = p.LoadBoard(str(HERE.parent / "power-s57/board/section.kicad_pcb"))
W, H, X0, Y0, DX, DY = 112.0, 108.0, 7.8, 17.0, 34.5, 15.5
V = lambda x, y: p.VECTOR2I(p.FromMM(x), p.FromMM(y))
out = Path(sys.argv[1]).absolute()
b = p.NewBoard(str(out))
p.KIID.SeedGenerator(1500)
ds = b.GetDesignSettings()
ds.SetCopperLayerCount(2)
ds.m_MinClearance = p.FromMM(0.5)
ds.m_CopperEdgeClearance = p.FromMM(3)
ds.m_HoleClearance = p.FromMM(0.25)
nets = {}
for n in ("FEED", "COIL", "MID"):
    nets[n] = p.NETINFO_ITEM(b, n)
    b.Add(nets[n])


def part(ref, like, x, y, pads, value=None):
    f = p.FOOTPRINT(src.FindFootprintByReference(like))
    for q in list(f.Pads()):
        q.SetNetCode(0)
        if q.GetNumber() in pads:
            q.SetNet(nets[pads[q.GetNumber()]])
    f.SetPath(p.KIID_PATH())
    f.SetReference(ref)
    if value:
        f.SetValue(value)
        f.SetField("MPN", value)
    b.Add(f)
    f.SetOrientationDegrees(0)
    f.SetPosition(V(x, y))
    return f


n = 0
for r in range(5):
    for c in range(3):
        n += 1
        f = part(f"C{n}", "C21", X0 + c * DX, Y0 + r * DY, {"1": "FEED", "2": "COIL"})
        f.Reference().SetPosition(V(X0 + c * DX + 9, Y0 + r * DY))
TY = 97.0
part("J1", "J2", 22, TY, {"1": "FEED"})
part("J2", "J2", 90, TY, {"1": "COIL"})
part("R1", "R3", 52, TY, {"1": "FEED", "2": "MID"})
part("R2", "R3", 60, TY, {"1": "MID", "2": "COIL"})
pad = lambda r, k: b.FindFootprintByReference(r).FindPadByNumber(k).GetPosition()


def track(net, a, c, w=0.6):
    t = p.PCB_TRACK(b)
    t.SetStart(a); t.SetEnd(c); t.SetWidth(p.FromMM(w)); t.SetLayer(p.F_Cu); t.SetNet(nets[net])
    b.Add(t)


track("MID", pad("R1", "2"), pad("R2", "1"))


def via(net, x, y):
    v = p.PCB_VIA(b)
    v.SetPosition(V(x, y)); v.SetWidth(p.FromMM(0.8)); v.SetDrill(p.FromMM(0.4)); v.SetNet(nets[net]); v.SetIsFree(True)
    b.Add(v)


# J2 is a surface part on top; its copper goes down to the COIL side through 40 holes round it
for x in range(8):
    for y in (90.2, 91.8, 102.2):
        via("COIL", 84.4 + 1.6 * x, y)
for y in range(4):
    for x in (81.2, 82.8, 97.2, 98.8):
        via("COIL", x, 93.8 + 1.8 * y)


def pour(net, layer, pts, prio, relief):
    z = p.ZONE(b)
    z.SetLayer(layer); z.SetNet(nets[net]); z.SetAssignedPriority(prio)
    o = z.Outline(); o.NewOutline()
    for q in pts:
        o.Append(V(*q))
    z.SetLocalClearance(p.FromMM(2)); z.SetMinThickness(p.FromMM(0.5))
    z.SetPadConnection(p.ZONE_CONNECTION_THERMAL if relief else p.ZONE_CONNECTION_FULL)
    z.SetThermalReliefGap(p.FromMM(0.8)); z.SetThermalReliefSpokeWidth(p.FromMM(0.8))
    b.Add(z)


box = [(3, 3), (W - 3, 3), (W - 3, H - 3), (3, H - 3)]
pour("FEED", p.F_Cu, box, 0, True)
pour("COIL", p.B_Cu, box, 0, True)
pour("COIL", p.F_Cu, [(60.9, 89), (101, 89), (101, H - 3), (60.9, H - 3)], 2, False)
for f in ("J1", "J2"):
    for q in b.FindFootprintByReference(f).Pads():
        q.SetLocalZoneConnection(p.ZONE_CONNECTION_FULL)
for i in range(4):
    a, c = [(0, 0), (W, 0), (W, H), (0, H)][i], [(W, 0), (W, H), (0, H), (0, 0)][i]
    s = p.PCB_SHAPE(b, p.SHAPE_T_SEGMENT)
    s.SetStart(V(*a)); s.SetEnd(V(*c)); s.SetLayer(p.Edge_Cuts); s.SetWidth(p.FromMM(0.1))
    b.Add(s)
fp = p.FootprintLoad("/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints/MountingHole.pretty", "MountingHole_4.3mm_M4")
for i, (x, y) in enumerate(((6.5, 101.5), (106, 101.5), (6.5, 5), (105.5, 5))):
    f = p.FOOTPRINT(fp)
    f.SetReference(f"H{i + 1}"); f.Reference().SetVisible(False); f.SetPosition(V(x, y)); f.SetExcludedFromBOM(True); f.SetExcludedFromPosFiles(True)
    b.Add(f)


def keepout(x, y, d, layers):
    """No poured copper within d/2 of a hole that takes a screw."""
    z = p.ZONE(b)
    z.SetIsRuleArea(True); z.SetDoNotAllowZoneFills(True)
    for no in (z.SetDoNotAllowTracks, z.SetDoNotAllowVias, z.SetDoNotAllowPads, z.SetDoNotAllowFootprints):
        no(False)
    ls = p.LSET()
    for l in layers:
        ls.AddLayer(l)
    z.SetLayerSet(ls)
    o = z.Outline(); o.NewOutline()
    for k in range(48):
        o.Append(V(x + d / 2 * math.cos(k * math.pi / 24), y + d / 2 * math.sin(k * math.pi / 24)))
    b.Add(z)


for x, y in ((6.5, 101.5), (106, 101.5), (6.5, 5), (105.5, 5)):
    keepout(x, y, 10.0, (p.F_Cu, p.B_Cu))       # under the nylon washers
keepout(22, TY, 9.5, (p.B_Cu,))                 # J1's spigot and screw are FEED; the bottom is COIL
for s, x, y, z in (("TO POWER BOARD J2", 24, 104, 1.3), ("TO COIL", 72.5, 97, 1.3), ("DANGER: 850 V PEAK.  NYLON SCREWS ONLY", 40, 5, 1.3), ("COOKER CAPACITOR BOARD\nREV A  2026-12", 85, 5, 1.0)):
    t = p.PCB_TEXT(b)
    t.SetText(s); t.SetPosition(V(x, y)); t.SetLayer(p.F_SilkS); t.SetTextSize(V(z, z)); t.SetTextThickness(p.FromMM(0.2))
    b.Add(t)
assert p.SaveBoard(str(out), b)
b2 = p.LoadBoard(str(out))   # the filler applies the hole rules only on a loaded board
p.ZONE_FILLER(b2).Fill(b2.Zones())
assert p.SaveBoard(str(out), b2)
STACK = '''(stackup
			(layer "F.SilkS" (type "Top Silk Screen"))
			(layer "F.Paste" (type "Top Solder Paste"))
			(layer "F.Mask" (type "Top Solder Mask") (thickness 0.01))
			(layer "F.Cu" (type "copper") (thickness 0.07))
			(layer "dielectric 1" (type "core") (thickness 1.44) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02))
			(layer "B.Cu" (type "copper") (thickness 0.07))
			(layer "B.Mask" (type "Bottom Solder Mask") (thickness 0.01))
			(layer "B.Paste" (type "Bottom Solder Paste"))
			(layer "B.SilkS" (type "Bottom Silk Screen"))
			(copper_finish "ENIG")
			(dielectric_constraints no)
		)'''                                     # 2 oz copper, so the Gerber job file says so; pcbnew's Python cannot set it
s = out.read_text()
assert s.count("(setup") == 1 and "(stackup" not in s
out.write_text(s.replace("(setup", "(setup\n\t\t" + STACK, 1))
b3 = p.LoadBoard(str(out))
assert b3 and p.SaveBoard(str(out), b3)
print("written", len(b.GetFootprints()), "parts")
