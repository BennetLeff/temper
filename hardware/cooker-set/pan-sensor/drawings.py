"""Shop drawings of the sensor's two PEEK parts, its cap and the hole in the glass, from sensor.py's own solids. Run: cad run drawings.py"""
import math, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import build123d as bd, sensor as S
from cad.eng_drawing import Sheet, eng_drawing
Q = S.parts()
NOTES = ["ALL DIMENSIONS IN MM. THE STEP FILE GIVES WHAT IS NOT DIMENSIONED, +-0.1.", "BREAK EDGES 0.1 TO 0.2. NO BURRS IN BORES AND SLOTS."]


def half(p):
    b = p.bounding_box(); return p - bd.Pos(0, -50, (b.min.Z + b.max.Z) / 2) * bd.Box(200, 100, 200)


def at0(n):
    p = Q[n]; return bd.Pos(0, 0, -p.bounding_box().min.Z) * p


def sheet(title, no, stuff, scale, notes, size="A3"): return Sheet(size, scale=scale, title=title, part_number=no, material=stuff, general_tolerance="+-0.1", notes=NOTES + notes)


@eng_drawing(out="drawings/stem.pdf")
def stem():
    s = sheet("STEM", "S1-1", "PEEK ROD D8, UNFILLED, NATURAL", 6, ["HAND WORK: TURN IT IN A DRILL PRESS, FILE THE STEPS, THEN BORE FROM BELOW.", "D8 IS THE ROD AS BOUGHT; IF IT DOES NOT SLIDE IN THE HEAD, FILE IT TO D8.1.", "PIN AND D4.0 WITHIN 0.2 OF THE ROD'S AXIS.", "PIN'S END IS A DOME, RADIUS 1 TO 2.5, NOT FLAT, POLISHED ON 1000 GRIT.", "TWO WINDOWS ABOUT 0.8 X 1.4 INTO THE BORE, OPPOSITE EACH OTHER, EDGES ROUND.", "THE 6.5 BORE'S CONE STAYS AS THE DRILL LEAVES IT. LENGTH IS MADE GOOD BY THE FILM RINGS."])
    p = at0("stem_PEEK"); H = p.bounding_box().max.Z; zs, zp = H - 4.0, 8.5
    t = s.view(p, "top", at=(80, 215), hidden=False, label="FROM ABOVE"); v = s.view(half(p), "front", at=(210, 170), label="CUT IN HALF", centre_marks=False); w = s.view(p, "front", at=(330, 170), hidden=False, label="FRONT")
    v.dim((4, 0, 0), (0, 0, H), orientation="v", text=f"{H:.1f} +-0.2", offset=44); v.dim((4, 0, 0), (4, 0, zp), orientation="v", text="8.5 +-0.2", offset=14); v.dim((2, 0, zs), (0, 0, H), orientation="v", text="4.0 +-0.1", offset=30)
    v.dim((-3.25, 0, 0), (-3.25, 0, 7.1), orientation="v", text="7.0 +-0.2", offset=-26); v.dim((-1.3, 0, 7.0), (-1.3, 0, zs - .8), orientation="v", text=f"BORE TO {zs - .8:.1f}", offset=-40)
    v.dim((-3.25, 0, 0), (3.25, 0, 0), orientation="h", text="DRILL 6.5", offset=-12); v.dim((-1.3, 0, 7.5), (1.3, 0, 7.5), orientation="h", text="DRILL 2.6", offset=-72)
    w.dim((-2, 0, zs), (2, 0, zs), orientation="h", text="D4.0 0/-0.2", offset=40); w.dim((-.6, 0, zs), (.6, 0, zs), orientation="h", text="D1.2 +0.2/-0.1", offset=54); w.dim((-4, 0, 0), (4, 0, 0), orientation="h", text="D8.0 ROD", offset=-12)
    return s


@eng_drawing(out="drawings/head.pdf")
def head():
    s = sheet("HEAD", "S1-2", "PEEK, UNFILLED, PRINTED (FDM), 100 % FILLED", 3.5, ["PRINT FROM THE STEP FILE, FOOT DOWN. PRINTED SIZES +-0.3.", "AFTER PRINTING: DRILL 4.3 THROUGH, THEN 8.3 FROM BELOW TO THE DEPTH SHOWN, BOTH FROM ONE SETTING.", "FACE AT THE BOTTOM OF THE 8.3 BORE: THE STEM STOPS THERE. SQUARE WITHIN 0.1.", "THREE HOLES D3.5 ON D20.2, AT 30, 150, 270 DEG: DRAINS, MUST BE OPEN.", "EAR 3.6 WIDE CARRIES THE RIM BEAD: HOLE 1.0 THROUGH, POCKET 1.8 FROM ABOVE, 2.25 DEEP, NO BURR. IT REACHES 220 C: NO OTHER PLASTIC.", "TONGUE 3.0 0/-0.2 WIDE, 2.2 HIGH, TO RADIUS 15.3, AT 210 DEG: LETS THE HEAD INTO THE SHELL AT ONE ANGLE ONLY."])
    p = at0("head_PEEK"); H = p.bounding_box().max.Z
    t = s.view(p, "top", at=(70, 225), hidden=False, label="FROM ABOVE"); u = s.view(p, "bottom", at=(180, 225), hidden=False, label="FROM BELOW"); v = s.view(half(p), "front", at=(315, 185), label="CUT IN HALF", centre_marks=False)
    v.dim((-14, 0, 0), (14, 0, 0), orientation="h", text="D28.0 0/-0.3", offset=-40); v.dim((-12, 0, 0), (12, 0, 0), orientation="h", text="D24.0 +-0.3", offset=-28); v.dim((-5.9, 0, 0), (5.9, 0, 0), orientation="h", text="D11.8 0/-0.3", offset=-16); v.dim((-4.15, 0, 0), (4.15, 0, 0), orientation="h", text="DRILL 8.3", offset=-54)
    v.dim((14, 0, 0), (12, 0, 9.4), orientation="v", text="9.4 +-0.3", offset=44); v.dim((4.15, 0, 3.2), (14, 0, 0), orientation="v", text="3.2 +-0.2", offset=16); v.dim((12, 0, 7.5), (14, 0, 0), orientation="v", text="7.50", offset=30)
    v.dim((-3.4, 0, 8.0), (-12, 0, 0), orientation="v", text="8.00", offset=-16); v.dim((-3.4, 0, 8), (3.4, 0, 8), orientation="h", text="D6.80", offset=24); v.dim((-2.15, 0, 8), (2.15, 0, 8), orientation="h", text="DRILL 4.3", offset=36)
    c, n = math.cos(math.radians(S.KEYH)), math.sin(math.radians(S.KEYH)); u.note("TONGUE", (15.3 * c, 15.3 * n, 0), offset=(-6, 14)); t.note("POCKET D1.8", (.9, 15, 10.2), offset=(-14, 2))
    return s


@eng_drawing(out="drawings/cap.pdf")
def cap():
    s = sheet("CAP, AFTER ROLLING", "S1-3", "TITANIUM GRADE 2 FOIL 0.127 (0.005 IN), ANNEALED", 14, ["MADE BY THE BUILDER: BUILD.MD STEP 3.", "MIDDLE FLAT: NO LIGHT UNDER A STEEL RULE'S EDGE."], "A4")
    p = at0("cap_Ti2"); b = p.bounding_box(); v = s.view(half(p), "front", at=(110, 130), label="CUT IN HALF", centre_marks=False)
    v.dim((-4.5, 0, .13), (4.5, 0, .13), orientation="h", text="D9.0 +-0.1", offset=-22); v.dim((-S.FLAT, 0, b.max.Z), (S.FLAT, 0, b.max.Z), orientation="h", text=f"D{2 * S.FLAT:.1f} FLAT", offset=16); v.dim((4.5, 0, b.max.Z - S.ROLL), (0, 0, b.max.Z), orientation="v", text="0.30 +-0.05", offset=18)
    return s


@eng_drawing(out="drawings/hole.pdf")
def hole():
    s = sheet("HOLE IN THE GLASS", "S1-G", "BLACK GLASS-CERAMIC, 3.8 TO 4.3 THICK", 3, ["HOLE'S MIDDLE WITHIN 0.5 OF THE COIL'S AXIS. ROUND WITHIN 0.1.", "WALL AND CHAMFERS GROUND TO 600 GRIT AND POLISHED.", "PIECE AROUND THE HOLE ONLY: THE PLATE'S OUTLINE IS THE CASE'S."], "A4")
    p = bd.Pos(0, 0, 2) * bd.Box(60, 60, 4) - S.cyl(9, -1, 5); p = bd.chamfer(p.edges().filter_by(bd.GeomType.CIRCLE), .5)
    v = s.view(half(p), "front", at=(130, 130), label="CUT IN HALF", centre_marks=False)
    v.dim((-9, 0, 2), (9, 0, 2), orientation="h", text="D18.0 +0.5/0", offset=30); v.note("0.5 +-0.1 X 45 DEG, BOTH FACES", (9.25, 0, 3.75), offset=(16, 26)); v.dim((30, 0, 0), (30, 0, 4), orientation="v", text="3.8 TO 4.3")
    return s


if __name__ == "__main__":
    stem(); head(); cap(); hole()
