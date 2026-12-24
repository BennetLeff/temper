"""Drawings of C1's custom parts and the drilled glass, one PDF each, from step/*.step. Run: cad run drawings.py (text-to-cad 0.11.25 or later)
Each part is also shown cut in half, where its section matters. Tolerances are study/DRAWINGS.md's; the body's lower end is this box's (c1.py)."""
import build123d as bd
from pathlib import Path
from cad import step
from cad.eng_drawing import Sheet, eng_drawing
HERE = Path(__file__).resolve().parent
load = lambda n: step.read(str(HERE / "step" / f"{n}.step"))
NOTES = ["FOR QUOTATION. ALL DIMENSIONS IN MM.", "UNTOLERANCED: +-0.05, FROM THE STEP FILE.", "BREAK EDGES 0.1 MAX."]


def half(p):
    b = p.bounding_box()
    return p - bd.Pos(0, -50, (b.min.Z + b.max.Z) / 2) * bd.Box(200, 100, 200)      # what is left is seen from the front: the cut face


def sheet(title, no, stuff, scale, notes, size="A3"):
    return Sheet(size, scale=scale, title=title, part_number=no, material=stuff, general_tolerance="AS NOTED", notes=NOTES + notes)


@eng_drawing(out="drawings/disc.pdf")
def disc():
    s = sheet("CONTACT DISC", "C1-1", "SI3N4 SUBSTRATE, 700 MPA OR MORE, NO METAL", 10, ["TOP LAPPED: FLAT 1 UM, RA 0.1 UM OR BETTER.", "TOP CHAMFER 0.20 +-0.05 X 45 DEG. EDGE CHIPS 0.05 AT MOST.", "SEND THE STRENGTH CERTIFICATE."])
    p = load("disc"); b = p.bounding_box()
    t, f = s.view(p, "top", at=(250, 200)), s.view(p, "front", at=(250, 110))
    t.diameter((0, 0, b.max.Z), 4, text="D8.00 +0/-0.04"); f.note("0.320 +-0.015 THICK", (4, 0, b.max.Z), offset=(18, 10))
    return s


@eng_drawing(out="drawings/post.pdf")
def post():
    s = sheet("POST", "C1-2", "VESPEL SP-1", 7, ["ONE SETUP; FINISH-TURN THE 0.25 WALL ON A MANDREL.", "NECK OD D8.00 +-0.01, RA 0.4 UM: A SEAL RUNS ON IT.", "INNER TUBE D3.80/D3.40 +-0.01, TOP LEVEL WITH THE NECK'S +-0.005.", "NOSE: SPHERE R1.50, CENTRE 5.000 +-0.02 BELOW THE SHOULDER'S TOP.", "NECK TO NOSE RUNOUT 0.02. DRY AND BAKE AFTER MACHINING."])
    p = load("post"); b = p.bounding_box(); z1, sh = b.max.Z, -2.0
    v = s.view(half(p), "front", at=(240, 175), label="CUT IN HALF", centre_marks=False)
    v.dim((5.2, 0, sh), (4, 0, z1), orientation="v", text="6.270 +-0.015", offset=16)
    v.dim((-4, 0, z1), (4, 0, z1), orientation="h", text="D8.00 +-0.01", offset=10); v.dim((3.75, 0, z1), (4, 0, z1), orientation="h", text="0.25 +-0.02", offset=22)
    v.dim((-5.2, 0, sh - 0.8), (-5.2, 0, sh), orientation="v", text="0.80 +-0.02", offset=-12)
    v.dim((-5.2, 0, sh - 0.8), (5.2, 0, sh - 0.8), orientation="h", text="D10.40 +-0.02", offset=-66); v.dim((-3, 0, -5.5), (3, 0, -5.5), orientation="h", text="D6.00 +-0.02", offset=-36)
    v.note("LEAD BORE D1.20 +0.03/0 THROUGH", (0.6, 0, -6), offset=(34, -14))
    return s


@eng_drawing(out="drawings/body.pdf")
def body():
    s = sheet("BODY", "C1-3", "VESPEL SP-1, D44 ROD. ALSO QUOTE SP-21 OR MELDIN 7001", 2.2, [
        "DATUM A: THE RIM'S TOP FACE, R12.2 TO 13.0, FLAT 0.01.", "HEIGHTS FROM A (UP +): COLLAR TOP +3.80 +-0.03; PADS +3.00 TO +3.50;", "  WIPER BORE +1.00 TO -0.20; GLAND FLOOR -1.10 +-0.03; GROOVE'S UPPER FACE -25.00 +-0.01.",
        "COLLAR D16.00 +-0.02; RELIEF D11.0; RIM NECK D26.0; MAIN BORE D12.20, H7 AT THE WIPER.", "3 GUIDE PADS 0.6 WIDE, BORE D8.10 +0.02/0, ON THE BORE'S AXIS WITHIN 0.01.", "GROOVE D13.6 X 1.0; TWO SLOTS 3.2 WIDE FROM BELOW.",
        "3 LUGS 8 WIDE X 3; 0.5 BUMP D2 ON ONE. KEY 0.4 HIGH UNDER THE FLANGE.", "BEAD POCKET D1.8 X 3.5. WIRE SLOT 3.8 X 2.4 AT 330 DEG."], size="A2")
    p = load("body"); b = p.bounding_box()
    t = s.view(p, "top", at=(170, 320), hidden=False, label="FROM ABOVE"); u = s.view(p, "bottom", at=(400, 320), hidden=False, label="FROM BELOW")
    f = s.view(half(p), "front", at=(230, 170), label="CUT IN HALF", centre_marks=False); r = s.view(p, "front", at=(430, 170), hidden=False, label="FRONT")
    t.dim((-21.5, 0, 0), (21.5, 0, 0), orientation="h", text="D43.0 +0/-0.1", offset=60)
    f.dim((13, 0, 0), (13, 0, b.min.Z), orientation="v", text="30.0", offset=52); f.dim((21.5, 0, -9), (13, 0, 0), orientation="v", text="9.0", offset=12)
    f.dim((19.1, 0, -12), (13, 0, 0), orientation="v", text="12.0", offset=28); f.dim((-8, 0, 3.8), (-13, 0, 0), orientation="v", text="3.80 +-0.03", offset=-34)
    f.dim((-6.8, 0, -25), (-13, 0, 0), orientation="v", text="25.00 +-0.01", offset=-62); f.dim((-8, 0, b.min.Z), (8, 0, b.min.Z), orientation="h", text="D16.0", offset=-14)
    r.dim((-19.1, 0, -14), (19.1, 0, -14), orientation="h", text="D38.2 +0/-0.1 ABOVE THE LUGS", offset=-62)
    return s


@eng_drawing(out="drawings/stop_collar.pdf")
def collar():
    s = sheet("STOP COLLAR", "C1-4", "VESPEL SP-1", 6, ["FACES FLAT 0.01."])
    p = load("stop_collar"); b = p.bounding_box()
    t, f = s.view(p, "top", at=(260, 200)), s.view(p, "front", at=(260, 105))
    t.diameter((0, 0, b.max.Z), 6.1, text="D12.20 -0.02/-0.04"); t.diameter((0, 0, b.max.Z), 4.5, angle=-45, text="D9.00 +-0.05"); f.note("1.80 +-0.02 HIGH", (6.1, 0, b.max.Z), offset=(18, 10))
    return s


@eng_drawing(out="drawings/wiper.pdf")
def wiper():
    s = sheet("WIPER SEAL", "C1-5", "KALREZ 6230 FFKM, 75 SHORE A, 21 CFR 177.2600", 7, ["MOULDED; NO FLASH ON THE LIP.", "SHOWN AS FITTED. FREE LIP BORE D7.80 +-0.04; FREE OD D12.30 +-0.03.", "LIP 0.30 +-0.03 THICK, POINTS UP.", "SEND HARDNESS AND FOOD-CONTACT CERTIFICATES.", "ALSO QUOTE CHEMRAZ OR PERLAST FOOD GRADES."])
    p = load("wiper"); b = p.bounding_box()
    v = s.view(half(p), "front", at=(140, 170), label="CUT IN HALF", centre_marks=False)
    v.dim((6.1, 0, b.min.Z), (6.1, 0, b.max.Z), orientation="v", text="1.20 +-0.05"); v.dim((-6.1, 0, b.min.Z), (6.1, 0, b.min.Z), orientation="h", text="D12.20 FITTED, D12.30 FREE", offset=-14)
    v.dim((-4, 0, b.max.Z), (4, 0, b.max.Z), orientation="h", text="D8.00 FITTED, D7.80 FREE", offset=14)
    return s


@eng_drawing(out="drawings/seat_cup.pdf")
def cup():
    s = sheet("SEAT CUP", "C1-6", "PEEK 450G, UNFILLED", 9, ["CONE 90 DEG +-0.5, RA 0.8 UM.", "CONE'S APEX (WHERE ITS SIDES WOULD MEET) TO THE PILOT'S FACE 1.079 +-0.02.", "SEND THE MATERIAL CERTIFICATE."])
    p = load("seat_cup"); b = p.bounding_box()
    v = s.view(half(p), "front", at=(140, 165), label="CUT IN HALF", centre_marks=False)
    v.dim((-4.7, 0, b.max.Z), (4.7, 0, b.max.Z), orientation="h", text="D9.40 +-0.03", offset=14); v.dim((-3.6, 0, b.min.Z), (3.6, 0, b.min.Z), orientation="h", text="D7.20 +-0.03", offset=-14)
    v.dim((4.7, 0, b.min.Z), (4.7, 0, b.max.Z), orientation="v", offset=26); v.dim((4.7, 0, b.min.Z + 0.8), (4.7, 0, b.max.Z), orientation="v", offset=12)
    v.note("D1.60 +-0.05 THROUGH", (0.8, 0, b.min.Z + 0.3), offset=(60, -34))
    return s


@eng_drawing(out="drawings/spring_washer.pdf")
def washer():
    s = sheet("SPRING WASHER AND STOP", "C1-7", "PEEK 450G, UNFILLED", 6, ["TWO LUGS 3.0 +-0.03 WIDE, OUT TO R6.5.", "TUBE D3.60/D2.40 +-0.03."])
    p = load("spring_washer"); b = p.bounding_box()
    t, f = s.view(p, "top", at=(110, 190), hidden=False), s.view(half(p), "front", at=(235, 185), label="CUT IN HALF", centre_marks=False)
    t.diameter((0, 0, b.max.Z), 6.0, text="D12.0 +-0.03")
    f.dim((6, 0, b.min.Z), (6, 0, b.min.Z + 1), orientation="v", text="1.00 -0.02/-0.04", offset=12); f.dim((-6, 0, b.min.Z + 1), (-1.8, 0, b.max.Z), orientation="v", text="12.60 +-0.02", offset=-14)
    return s


@eng_drawing(out="drawings/bottom_plug.pdf")
def plug():
    s = sheet("BOTTOM PLUG", "C1-8", "PEEK 450G, UNFILLED", 6, [])
    p = load("bottom_plug"); b = p.bounding_box()
    t, f = s.view(p, "top", at=(130, 190)), s.view(p, "front", at=(130, 95))
    t.diameter((0, 0, b.max.Z), 6.1, text="D12.15 +-0.03"); f.dim((6.1, 0, b.min.Z), (6.1, 0, b.max.Z), orientation="v")
    return s


@eng_drawing(out="drawings/glass_drilled.pdf")
def glass():
    s = sheet("COOKTOP GLASS WITH SENSOR HOLE", "C1-G", "GLASS-CERAMIC: SCHOTT CERAN, NEOCERAM OR EQUAL, 4 MM", 0.7, ["OUTLINE FOLLOWS THE GLASS IN THE BOX: 279.4 X 274.3, +-0.5.", "THICKNESS 4.00 +-0.03 WITHIN D40 OF THE HOLE; +-0.2 ELSEWHERE.", "HOLE D18.0 +0.2/0, IN THE MIDDLE WITHIN 0.3, GROUND, 0.3 CHAMFER BOTH SIDES, NO CHIPS.", "NO RECESS ROUND THE HOLE. EDGES GROUND.", "MUST NOT BE HEAT-TEMPERED SODA-LIME GLASS."], size="A2")
    p = load("glass_drilled"); b = p.bounding_box()
    t, f = s.view(p, "top", at=(330, 250)), s.view(p, "front", at=(330, 95))
    t.overall(); t.diameter((0, 0, b.max.Z), 9, text="D18.0 +0.2/0 THRU"); f.dim((b.max.X, b.min.Y, b.min.Z), (b.max.X, b.min.Y, b.max.Z), orientation="v")
    return s


if __name__ == "__main__":
    disc(); post(); body(); collar(); wiper(); cup(); washer(); plug(); glass()
