"""Dimensioned drawings of the machined parts, one PDF each, from step/*.step. Run: cad run drawings.py (text-to-cad 0.11.25 or later)"""
import json
from pathlib import Path
from cad import step
from cad.eng_drawing import Sheet, eng_drawing
HERE = Path(__file__).resolve().parent
F = json.loads((HERE / "cut/frame.json").read_text())
load = lambda n: step.read(str(HERE / "step" / f"{n}.step"))
NOTES = ["FOR QUOTATION. ALL DIMENSIONS IN MM.", "DEBURR; BREAK SHARP EDGES 0.2 TO 0.5."]


@eng_drawing(out="cut/heatsink_cut.pdf")
def heatsink():
    s = Sheet("A2", scale=1.0, title="HEATSINK, CUT AND DRILLED", part_number="COOKER-HS1", material="WAKEFIELD-VETTE 511-6M EXTRUSION (SUPPLIED)", general_tolerance="ISO 2768-m",
              notes=NOTES + ["CUT TO 77 ACROSS THE FINS, KEEPING THE MIDDLE TEN; 133 ALONG THEM.", "FACE Z0 IS THE MILLED FACE: DO NOT MARK IT. FLAT TO 0.1.", "TAPPED HOLES GO THROUGH THE 5.6 BASE BETWEEN FINS.", "THE CUT LEAVES TEN FINS, PITCH 7.9; THE FIRST FIN'S MIDDLE IS 2.95 FROM THE CUT EDGE.", "THE BLANK'S OUTER FINS WITH LIPS AND ANY SIDE BOSSES ARE CUT AWAY."])
    p = load("heatsink_cut")
    top, front, right, iso = s.three_views(p, iso=True, gap=60)
    top.overall()
    for x, y in ((28, 38.5), (64, 38.5), (126, 38.5), (64, 62.2)):
        top.dim((0, 0, 0), (x, 0, 0), orientation="h") if y == 38.5 else None
    top.dim((0, 0, 0), (0, 6.9, 0), orientation="v"); top.dim((0, 0, 0), (0, 14.2, 0), orientation="v"); top.dim((0, 0, 0), (0, 38.5, 0), orientation="v"); top.dim((0, 0, 0), (0, 62.2, 0), orientation="v")
    top.hole((64, 62.2, 0), 3.3, thread="M4", thru=True, count=4, angle=45)
    top.hole((128.5, 6.9, 0), 2.5, thread="M3", thru=True, count=2, angle=-45, label="AT 4.5 AND 128.5")
    top.hole((127.5, 14.2, 0), 4.5, depth=3, count=2, angle=30, label="AT 5 AND 127.5")
    front.dim((17, 0, -13.6), (17, 0, 0), orientation="v"); front.dim((17, 0, -46.6), (17, 0, 0), orientation="v")
    front.dim((0, 0, -59.7), (17, 0, -46.6), orientation="h"); front.dim((0, 0, -59.7), (116, 0, -46.6), orientation="h")
    front.note("4X D4.5 THROUGH THE OUTER FIN ONLY (Y 2.95)", (116, 0, -46.6), offset=(-60, -34))
    right.dim((133, 0, -59.7), (133, 2.95, -59.7), orientation="h", offset=-14); right.dim((133, 2.95, -59.7), (133, 10.85, -59.7), orientation="h", offset=-26)
    right.dim((133, 0, -5.6), (133, 0, 0), orientation="v"); right.dim((133, 0, -59.7), (133, 77, -59.7), orientation="h")
    return s


@eng_drawing(out="cut/sink_plate.pdf")
def plate():
    s = Sheet("A3", scale=1.0, title="HEATSINK PLATE", part_number="COOKER-HS2", material="ALUMINIUM 6061-T6, 6 MM", general_tolerance="ISO 2768-m",
              notes=NOTES + ["BOTH FACES FLAT TO 0.1.", "COUNTERSINKS ON THE FACE SHOWN; SCREW HEADS FLUSH OR BELOW.", "HOLE PLACES: SINK_PLATE.DXF OR .STEP, +-0.1."])
    p = load("sink_plate")
    top, front, right = s.three_views(p, gap=62)
    top.overall()
    H = [(4.5, 6.9), (5, 14.2), (31, 23.5), (28, 38.5), (64, 62.2), (71, 23.5), (89.8, 35.5), (106.2, 42.5), (122, 67.5), (126, 38.5), (127.5, 14.2), (128.5, 6.9)]
    s.notes = list(s.notes) if hasattr(s, "notes") else None
    top.hole((64, 62.2, 6), 4.5, thru=True, csk=(8.7, 90), count=4, angle=135, label="A")
    top.hole((128.5, 6.9, 6), 3.4, thru=True, csk=(6.4, 90), count=2, angle=-30, label="B")
    top.hole((122, 67.5, 6), 3.3, thread="M4", thru=True, count=3, angle=60, label="C")
    top.hole((89.8, 35.5, 6), 2.5, thread="M3", thru=True, count=3, angle=-60, label="D")
    top.hole((31, 23.5, 6), 2.05, thread="M2.5", thru=True, count=2, angle=-120, label="E")
    front.dim((133, 0, 0), (133, 0, 6), orientation="v")
    return s


@eng_drawing(out="cut/post.pdf")
def post():
    s = Sheet("A3", scale=2.0, title="COIL TERMINAL POST", part_number="COOKER-P1", material="BRASS CZ121 / C360, 8 MM ROUND", general_tolerance="ISO 2768-m",
              notes=NOTES + ["4 OFF (2 SPARE).", "BOTTOM: M4 BRASS STUD, 5.0 PROUD, FITTED AND GLUED BY THE SHOP."])
    p = load("post")
    L = p.bounding_box().size.Z
    v = s.view(p, "front", at=(150, 170)); t = s.view(p, "top", at=(240, 200))
    v.dim((4, 0, 0), (4, 0, L), orientation="v", tol=0.2); v.dim((3.5, 0, L), (3.5, 0, L - 4), orientation="v", offset=-22)
    v.dim((-3.5, 0, L), (3.5, 0, L), orientation="h", tol=0.1)
    t.diameter((0, 0, L), 4)
    v.note("M4 X 9 DEEP BOTTOM; M4 X 10 DEEP TOP", (0, 0, 0), offset=(12, -8))
    return s


@eng_drawing(out="cut/deck.pdf")
def deck():
    import sys; sys.path.insert(0, str(HERE)); import dims as D
    s = Sheet("A2", scale=0.5, title="DECK", part_number="COOKER-D1", material="NEMA G-11 OR FR5 LAMINATE, 6.35 MM (1/4 IN)", general_tolerance="ISO 2768-m",
              notes=NOTES + ["MILL WITH CARBIDE OR DIAMOND; DUST IS HARMFUL.", "SEAL ALL CUT EDGES WITH EPOXY.", "INSIDE CORNERS: R3 AT THE OPENING, R2 AT WINDOW AND POCKETS, OR SMALLER.", "BLIND HOLES: M4 (D3.3) AT THE TWO SIDES OF THE OPENING; M3 (D2.5) AT PANEL AND KNOB. SEE LAYERS IN THE DXF.", "THE STEP FILE GOVERNS HOLE PLACES. BLIND HOLES TAPPED 5 DEEP FROM BELOW.", "THE OPENING IS CONFIRMED ONLY AFTER THE GLASS IS MEASURED.", f"POCKET OVER THE THREE 13 HOLES: LEAVE {D.DT - D.PAD_DEEP:.2f} +-0.1 UNDER IT. THAT COUNTS, NOT ITS DEPTH.", f"STEP ALL ROUND THE UNDERSIDE'S EDGE, FOR A FOAM STRIP: {D.SEAL['to'] - D.DECK_EDGE:.1f} WIDE, {D.SEAL['slim'] - D.DECK_EDGE:.1f} ALONG TWO STRETCHES (DXF), {D.SEAL['deep']:.1f} +-0.15 DEEP."])
    p = load("deck"); b = p.bounding_box()
    zt, zb = b.max.Z, b.min.Z
    top = s.view(p, "top", at=(200, 235), hidden=False, label="FROM ABOVE"); bot = s.view(p, "bottom", at=(465, 235), hidden=False, label="FROM BELOW"); fr = s.view(p, "front", at=(465, 90))
    x1, y1 = b.max.X, b.max.Y
    top.dim((b.min.X, y1, zt), (x1, y1, zt), orientation="h", offset=24); top.dim((b.min.X, b.min.Y, zt), (b.min.X, y1, zt), orientation="v", offset=-12)
    o, w, l, k = D.OPENING, D.WINDOW, D.LENS, D.TAB_POCKET
    x0, y0 = b.min.X, b.min.Y
    top.dim((o[2], o[0], zt), (o[3], o[0], zt), orientation="h", tol=0.3, offset=90) ; top.dim((o[2], o[0], zt), (o[2], o[1], zt), orientation="v", tol=0.3, offset=20)
    top.dim((x0, y1, zt), (o[2], y1, zt), orientation="h", offset=11); top.dim((o[3], y0, zt), (o[3], o[0], zt), orientation="v", offset=-24)
    top.note("9X D4.5 THRU, CSK D9.2 X 90 DEG", (D.DECK_SCREWS[0][1], D.DECK_SCREWS[0][0], zt), offset=(12, -34))
    top.note("3X D13 THRU", (D.BUTTONS[0][1], D.BUTTONS[0][0], zt), offset=(8, -26))
    top.note(f"WINDOW {w[3]-w[2]:.1f} X {w[1]-w[0]:.1f} THROUGH; POCKET {l[3]-l[2]:.1f} X {l[1]-l[0]:.1f}, 3.2 DEEP FROM ABOVE", (w[3], w[0], zt), offset=(20, -45))
    q = D.BUTTON_PAD
    top.note(f"POCKET {q[3]-q[2]:.0f} X {q[1]-q[0]:.0f}, {D.PAD_DEEP} DEEP: NOTE 10", (q[2], q[1], zt), offset=(-46, -34))
    bot.note(f"POCKET {k[3]-k[2]:.0f} X {k[1]-k[0]:.0f}, 4.35 +0/-0.1 DEEP, LEAVES 2.0", (k[2], k[0], zb), offset=(-40, 42))
    fr.dim((b.max.X, y0, zb), (b.max.X, y0, zt), orientation="v")
    bot.note(f"STEP {D.SEAL['to'] - D.DECK_EDGE:.1f} X {D.SEAL['deep']:.1f}: NOTE 11", (x0 + 1, y1 - 60, zb), offset=(-14, 30))
    return s


@eng_drawing(out="cut/clamp_bar.pdf")
def bar():
    s = Sheet("A3", scale=1.0, title="CLAMP BAR", part_number="COOKER-CB2", material="ALUMINIUM 6061-T6, 3/8 X 1 IN BAR", general_tolerance="ISO 2768-m",
              notes=NOTES + ["1 OFF.", "POCKETS FLAT-BOTTOMED, 7.00 +-0.05 DEEP. THEY SET THE SPRING FORCE.", "NOT SYMMETRICAL: MAKE IT AS SEEN HERE, POCKETS TOWARD YOU."])
    p = load("clamp_bar"); z = 9.525
    top, front = s.view(p, "top", at=(200, 190)), s.view(p, "front", at=(200, 110))
    top.overall()
    xs = [round(119.5 - q, 2) for q in F["QX"]]
    for i, x in enumerate(sorted(xs)):
        top.dim((0, 25.4, z), (x, 9, z), orientation="h", offset=14 + 9 * i)
    top.dim((0, 0, z), (xs[0], 9, z), orientation="v", offset=12); top.dim((0, 0, z), (4, 12.7, z), orientation="v", offset=24)
    top.hole((min(xs), 9, z), 9.53, depth=7, count=4, angle=-60); top.hole((126.5, 12.7, z), 4.5, thru=True, count=2, angle=-45, label="AT 4 AND 126.5")
    return s


if __name__ == "__main__":
    heatsink(); plate(); post(); deck(); bar()
