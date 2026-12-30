#!/usr/bin/env python3
"""Puts together SEND/: one folder for each manufacturer, with what they need and an order sheet. Nothing is sent. python3 -I send.py [--check] [--break]
Files are copied from where they are made; --check compares SEND/ with a fresh copy and writes nothing; --break spoils one file first and must fail."""
import csv, filecmp, hashlib, io, os, shutil, sys, tempfile, zipfile
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
CHECK, BREAK = "--check" in sys.argv or "--break" in sys.argv, "--break" in sys.argv
OUT = tempfile.mkdtemp() if CHECK else os.path.join(HERE, "SEND")
SINK = "../../zapote/power-stage-120v/validation-results/11-candidates/bench-sink-r1/fab/"
E = "enclosure/"
parts = list(csv.DictReader(open(os.path.join(HERE, "bench-cooker/parts.csv"))))
P = {p["id"]: p for p in parts}
made = []


def money(*ids):
    lo = sum(float(P[i]["qty"]) * float(P[i]["unit_low"]) for i in ids if P[i]["unit_low"]); hi = sum(float(P[i]["qty"]) * float(P[i]["unit_high"]) for i in ids if P[i]["unit_high"])
    miss = [i for i in ids if not P[i]["unit_high"]]
    return f"${lo:.0f} to {hi:.0f}" + (f", and no price yet for {', '.join(miss)}" if miss else "")


def folder(name, status, what, files, sheet, ask, ids=(), pack=None):
    """files: [(source, name to give)]; pack: name of a zip that holds [(source, name)] as well."""
    d = os.path.join(OUT, name); os.makedirs(d, exist_ok=True)
    for src, to in files:
        shutil.copyfile(os.path.join(HERE, src), os.path.join(d, to))
        if to == "1-power-SETTINGS.md":                                       # the names used in this folder
            t = open(os.path.join(d, to)).read()
            for a, b in (("fab/gerbers.zip", "1-power-gerbers.zip"), ("fab/bom-jlcpcb-order.csv", "1-power-bom.csv"), ("fab/cpl-jlcpcb-order.csv", "1-power-cpl.csv")):
                assert a in t, a
                t = t.replace(a, b)
            open(os.path.join(d, to), "w").write(t)
    if pack:
        with zipfile.ZipFile(os.path.join(d, pack[0]), "w", zipfile.ZIP_DEFLATED) as z:
            for src, to in sorted(pack[1], key=lambda q: q[1]):
                i = zipfile.ZipInfo(to, (2026, 12, 24, 0, 0, 0)); i.compress_type = zipfile.ZIP_DEFLATED; i.external_attr = 0o644 << 16
                z.writestr(i, open(os.path.join(HERE, src), "rb").read())
    cost = money(*ids) if ids else ""
    text = f"# {what}\n\n**{status}** Nothing here has been sent, uploaded or bought.\n\n{sheet.strip()}\n"
    if ask:
        text += "\n## Request to paste\n\n> " + "\n> ".join(ask.strip().split("\n")) + "\n"
    if cost:
        text += f"\nOur own guess before any quote: {cost} (`../../bench-cooker/parts.csv`: {', '.join(ids)}).\n"
    open(os.path.join(d, "ORDER.md"), "w").write(text)
    made.append((name, status, what, cost))


def boards(cpl):
    rows = open(os.path.join(HERE, cpl)).read().lower().splitlines()[1:]
    return sum("bottom" in r for r in rows), sum("top" in r for r in rows)


# ------------------------------------------------ circuit boards
c, u, t = (boards(f) for f in ("controller-r8via/fab/REVIEW-cpl.csv", "panel/fab/ui/REVIEW-ui-cpl.csv", "panel/fab/tab/REVIEW-tab-cpl.csv"))
folder("1-boards-jlcpcb", "Ready to upload for a price.", "Circuit boards: JLCPCB, made and assembled",
       [("power-s59/fab/gerbers.zip", "1-power-gerbers.zip"), ("power-s59/fab/bom-jlcpcb-order.csv", "1-power-bom.csv"), ("power-s59/fab/cpl-jlcpcb-order.csv", "1-power-cpl.csv"), ("power-s59/ORDER.md", "1-power-SETTINGS.md"),
        ("controller-r8via/fab/REVIEW-gerbers.zip", "2-controller-gerbers.zip"), ("controller-r8via/fab/REVIEW-bom.csv", "2-controller-bom.csv"), ("controller-r8via/fab/REVIEW-cpl.csv", "2-controller-cpl.csv"), ("controller-r8via/fab/REVIEW-assembly.pdf", "2-controller-assembly.pdf"),
        ("panel/fab/ui/REVIEW-ui.zip", "3-panel-gerbers.zip"), ("panel/fab/ui/REVIEW-ui-bom.csv", "3-panel-bom.csv"), ("panel/fab/ui/REVIEW-ui-cpl.csv", "3-panel-cpl.csv"),
        ("panel/fab/tab/REVIEW-tab.zip", "4-knob-tab-gerbers.zip"), ("panel/fab/tab/REVIEW-tab-bom.csv", "4-knob-tab-bom.csv"), ("panel/fab/tab/REVIEW-tab-cpl.csv", "4-knob-tab-cpl.csv"),
        (SINK + "pads/bench-pads-0.8mm-r1.zip", "5-clamp-pads-0.8mm.zip"), (SINK + "pads/bench-pads-1.6mm-r1.zip", "5-clamp-pads-1.6mm.zip")], f"""
Four separate orders. For each: upload the gerbers, then the BOM and the CPL. Settings below come from the board files. For the power board use `1-power-SETTINGS.md`; it wins over this page.

| | 1 Power board s59 | 2 Controller | 3 Panel | 4 Knob tab |
|---|---|---|---|---|
| Size, mm | 290 x 226.5, L-shaped | 206 x 76 | 170 x 81 | 64 x 32 |
| Layers, thickness | 4, 1.6 | 6, 1.6 | 4, 1.6 | 4, 1.6 |
| Copper outside / inside | 2 oz / 2 oz | 1 oz / 0.5 oz | 1 oz / 0.5 oz | 1 oz / 0.5 oz |
| Layer build-up | JLC041622-7628 | 3313 outer layers, as `JLC06161H-3313` | 7628, as `JLC04161H-7628` | as the panel |
| Finish | ENIG | ENIG | **ENIG**: U13 has no legs and needs flat pads | ENIG, so that it can share the panel's order |
| Vias | epoxy filled and capped; see its sheet | **epoxy filled and capped**: 171 of 1367 sit in solder pads | tented | tented |
| Parts on top / bottom | see its sheet | {c[1]} / {c[0]} | {u[1]} / {u[0]} | {t[1]} / {t[0]} |
| Assembly type | Standard | Standard | **Standard**, both sides | **Standard**, both sides |
| Edge rails and fiducials | **needed, both sides:** 17 bars are placed underneath, where the board has no fiducial | the same | **needed: let JLCPCB add 5 mm rails** | **needed, and rails alone give 74 x 42, under its 70 x 70 mm minimum: ask for a panel of 1 x 2,** 2 mm routed gap, 5 mm rails all round: 74 x 76 |
| Order | 5 made, 2 of them assembled | the same | the same | the same |

- **Confirm the two layer build-up names in the order form**; they are read from thicknesses in the board files, not from an earlier order.
- **Order controller, panel and tab first**, then the power board (`OPEN.md`, D4).
- **Short of parts on 2026-12-29** for the power board: ten lines, listed with their numbers in `1-power-SETTINGS.md`. JLCPCB must buy them in, or the order waits.
- **Controller: reserve U3 before anything else.** Stock at JLCPCB on 2026-12-29; two boards need two of each. Take either part of a pair, but **change the part number in the BOM and the turn in the CPL together:**

| | As listed | Or, just as good |
|---|---|---|
| U3 | TPS3703A4330DSER, C2861205, Rotation 0: 6 in stock | TPS3703A4330DSERQ1, C1850327, **Rotation 270**: 17 |
| U21 | MAX823SEUK+T, C239902, Rotation 180: 2120 in stock | TPS3823A-33DBVR, C702191, **Rotation 270**: none in stock |

- **Never TPS3823-33 without the A for U21,** plentiful as it is: its reset can stick (`../../controller-r8via/README.md`).
- **The controller is R2.** `controller-r8via/r1fab` is the old one: never order it. R2 goes only with a power board that has a 4-way J16 and relay K2.
- **Rails come attached.** Ask for them to be cut off, or snap and file them flush: panel and tab fit the box to 0.5 mm. The limits are from [JLCPCB's assembly page](https://jlcpcb.com/capabilities/pcb-assembly-capabilities), which changes: go by the order form.
- **Panel R2: list and board file agree.** SW1 to SW3 are KSC201GLFS (silver contacts, at least 1 mA) and R4 to R6 are 1 kOhm: one set of six, never change one without the others. J12, JP1 and JP2 are left empty on purpose.
- **The clamp pads** (`5-clamp-pads-*.zip`) are two tiny bare boards, 0.8 and 1.6 mm thick, no copper: add them to any order.
- Turn on "confirm parts placement". Check the preview for each board against its list before paying.
- Remove the maker's order number from the boards, or have it printed where they like: both are fine.
""", "", ("P01", "P05", "P06"))

# ------------------------------------------------ prints
prints = sorted(f[:-4] for f in os.listdir(os.path.join(HERE, E, "print")) if f.endswith(".stl"))
folder("2-printed-parts-mjf", "Ready to upload for a price; print one wall first.", "Printed parts: a powder-printing service (JLC3DP, or any HP Multi Jet Fusion shop)", [],
       f"""
`printed-parts.zip` holds {len(prints)} STEP files, millimetres. Make **one of each, and four of `prop`**.

| Setting | Value |
|---|---|
| Process, material | HP Multi Jet Fusion, PA12. **PA 12 FR (flame-retardant) if offered**; its maker gives UL 94 V-0 at 2.5 mm, V-2 at 1.8, HB at 1: the 4.7 mm walls gain, the 1.0 mm slats do not. Listed by [Unionfab](https://www.unionfab.com/materials/mjf/hp-3d-hr-pa-12-fr), [Sculpteo](https://www.sculpteo.com/en/materials/jet-fusion-material/pa12fr/) and [Craftcloud](https://craftcloud3d.com/en/material-guide/hp-3d-hr-pa-12-fr-enabled-by-evonik). It breaks more easily than plain PA12 |
| Finish | dyed black, bead-blasted |
| Largest part | the front wall, 367 mm: needs a 380 x 284 x 380 printer, and JLC3DP states 370 x 276 x 360 for what fits one |
| Tolerance | plus or minus 0.3 mm, or 0.4 % on long parts |
| Thinnest | louvre slats 1.0 mm, held every 46 mm or less; **21 upright vanes in the front wall's right grille, 1.0 mm, 6.6 deep, tied every 5.4 mm by slats of 1.0;** two duct edges 1.0 mm |

- **The walls are long and may bow.** **Order `vane_sample` and `louvre_sample` alone first:** they are sprayed, and the first is blown through, before the front wall is ordered (`../../enclosure/README.md`, build order 1). Then `wall_front` alone, lay it on glass, and accept 1 mm. Glued into a ring with the base and deck screwed on, a small bow pulls straight.
- **`drain_pipe_1` to `3` must hold water** (printed nylon can weep). We coat them inside and test each one full of water; no flaw may go through their 1.3 mm wall. The hole at the narrow end is 6 mm and must be open. They changed late on 2026-12-26. **All four walls, `baffle`, `coil_duct` and `rail_left_rear` changed on 2026-12-27, and `rear_dam` is new:** use only these files.
- **All four walls and `cradle` changed again on 2026-12-29, and `prog_bar` is new.** New small features: eyes for cable ties on `wall_rear`, `wall_left` and `cradle`, slots 1.7 x 3.2 mm (a 1.2 mm feeler passes; no powder left in them); in `wall_front` two posts with 2.5 mm holes 0.9 mm from their inner face, and a pocket with a D-shaped hole 9.8 mm; in `wall_right` a 6.2 mm hole in a web 1.8 mm thick.
- **`rail_*`: four pieces that meet in half-laps** with 0.1 mm to spare; keep the laps free of powder.
- **Check on that first wall:** the slots are open (a 2.5 mm rod passes, a 3.5 mm one does not; between the vanes, turned 32 degrees, a 2.5 mm one passes too), no powder is left between vanes and dam, and the insert holes are 5.6 mm.
- **`top_guide`, `baffle` and `lane_rail` changed on 2026-12-30:** older copies are 0.4 mm too tight for this process. `top_guide` is a flat tunnel 134 mm long, walls 0.8 mm, 0.5 at four small pockets, lid 1.0, its lid 9 mm longer than its walls at one end; ask for it lying on its lid. Straight within 0.3 mm along its length, or it does not lie on the board.
- The checks for thin walls and gaps were general printing rules, not this shop's own.
- Brass inserts go in afterwards with a soldering iron.
""", "Please quote the attached parts in MJF PA12, dyed black, one of each and four of \"prop\". Please also quote PA 12 FR or another flame-retardant grade, with its UL 94 rating by thickness. Please say if wall_front (367 mm) or any 1.0 mm slat or vane is a problem for you.", ("E15",),
       ("printed-parts.zip", [(f"{E}step/{n}.step", n + ".step") for n in prints]))

# ------------------------------------------------ laminate
lam = [("base", 1, "G10/FR4 3.2"), ("jet_plate", 1, "G10/FR4 3.2"), ("seat_front", 1, "G10/FR4 3.2"), ("seat_rear", 1, "G10/FR4 3.2"), ("seat_left", 1, "G10/FR4 3.2"), ("seat_right", 1, "G10/FR4 3.2"), ("cover", 1, "G10/FR4 1.6")] + [(f"window_cover_{i}", 1, "G10/FR4 1.6") for i in range(1, 8)] + [("post_block", 2, "G10/FR4 6.35")]
folder("3-laminate-g10-g11", "Ready to ask for a price. Release the deck and seat strips only after the glass is measured.", "Glass-epoxy parts: a composites shop with a router", [(E + "cut/deck.pdf", "deck.pdf")],
       "| File | How many | Sheet, mm |\n|---|---|---|\n" + "\n".join(f"| `{n}.dxf` | {q} | {m} |" for n, q, m in lam) + """
| `deck.step`, `deck.dxf`, `deck.pdf` | 1 | **G11 or FR5, 6.35** |
| `former_g11.step` | 1; price for 2 as well | **G11, 10.0** |

- Drawings are 1:1 in millimetres, seen from above. Layer CUT is cut; NOTE is not. In `deck.dxf` the POCKET layers are milled to the depth in their name and the TAP layers are blind holes; the STEP file governs.
- `base` changed on 2026-12-29: one screw hole more, at the rear right. Do not use an older copy.
- `jet_plate`: 133 holes of **2.2 mm**. They must be round and clean, or the coil runs hotter. **All of them changed on 2026-12-29;** older copies have 111 or 112 of 2.6 mm: do not use them.
- `former_g11`: **a ring 1.5 mm thick between the spokes is new on 2026-12-29;** do not use a copy without it. It is flush with the spokes' tops: mill round it from both sides.
- `deck` is 364.0 x 396.0 mm, smaller than the box: the printed rail covers its edge. **The pocket over the buttons is given by what is left under it: 5.75 mm, plus or minus 0.1,** not by its depth, because the sheet's own thickness varies more.
- `deck`, new on 2026-12-27: **a step all round the edge of its underside, 2.9 mm wide, 2.0 along two stretches, and 2.1 +-0.15 mm deep,** outside the line on the layer STEP_BELOW. A foam strip lies in it.
- `deck`: the pocket over the knob's sensor leaves 2.0 mm. Keep that within 0.1 mm.
- `post_block` is round now, 36 x 6.35 mm, and `cover` has round openings and one corner cut out: do not use older copies.
- `base` has three oval holes for the drain pipes in place of the round ones of before 2026-12-26.
- **Ask for the material's data sheet:** the deck and former need 155 °C or more in continuous use. One listing of G-11 said 140.
- Outline tolerance 0.2 mm. Seal the deck's cut edges with epoxy.
- **Hold back `deck` and the four `seat` strips** until the glass is here: 0.5 mm of glass size moves the opening. **Hold `deck` back also until the four printed walls are glued and gauged** (`../../enclosure/README.md`, build order 2): its step must meet their tops.
""", "Please quote the attached parts in NEMA G10/FR4 (base, jet_plate, seat strips, covers, post_block) and G11 or FR5 (deck 6.35 mm, former 10 mm), quantities as listed. Please send the data sheet of the G11 or FR5 you would use, with its continuous temperature and UL listing. The deck has a pocket that leaves 2.0 +0/-0.1 mm and blind tapped holes. Tell us if you prefer other sheet thicknesses.", tuple(i for i in ("E03", "E06", "E18", "B04") if i in P),
       ("laminate-parts.zip", [(f"{E}cut/{n}.dxf", n + ".dxf") for n, _, _ in lam] + [(E + "cut/deck.dxf", "deck.dxf"), (E + "step/deck.step", "deck.step"), ("coil/step/former_g11.step", "former_g11.step")]))

# ------------------------------------------------ metal
folder("4-metal", "Ready to ask for a price.", "Metal parts: a sheet and CNC shop", [(E + "cut/heatsink_cut.pdf", "heatsink_cut.pdf"), (E + "cut/sink_plate.pdf", "sink_plate.pdf"), (E + "cut/post.pdf", "post.pdf"), (E + "cut/clamp_bar.pdf", "clamp_bar.pdf")], """
| Part | How many | Made from |
|---|---|---|
| `shield.dxf` | 1 | aluminium 5052, 1.5 mm, laser or waterjet, deburred both sides |
| `earth_strip_rear.dxf`, `earth_strip_left.dxf` | 1 of each, and 1 spare | stainless steel 304, 0.25 mm, deburred; an offcut of shim stock will do |
| `sink_plate` (step, dxf, pdf) | 1 | aluminium 6061, 6 mm, both faces flat to 0.1; tapped and countersunk |
| `back_plate` (step, dxf) | 1 | aluminium 6061 or 5052, 2.0 +-0.1 mm; two M2.5 countersinks, on the face shown in the DXF; the STEP governs |
| `heatsink_cut` (step, pdf) | 1 | **our own blank:** Wakefield-Vette 511-6M, sent to the shop. Cut, tapped and drilled |
| `clamp_bar` (step, pdf) | 1 | as its drawing |
| `post` (step, pdf) | 4, two spare | brass, 8 mm round, turned |

- `shield.dxf` changed on 2026-12-26: three oval holes for the drain pipes. Do not use an older copy.
- **Buy the heatsink first** and send it to the shop, or ask them to buy it.
- **Post length** rests on a terminal height of 5.0 mm from a distributor's listing. Measure J2 on the assembled power board before the posts are made.
- **The clamp bar is not symmetrical.** An older drawing of it, `bench-clamp-bar-r1`, is its mirror image: never use that one.
""", "Please quote the attached parts, quantities as listed. For heatsink_cut we supply the extrusion (Wakefield-Vette 511-6M); please confirm you can cut across the fins and tap M3 and M4 through its 5.6 mm base between fins that are 7.9 mm apart.", tuple(i for i in ("C04", "C29", "C34", "C35", "E17", "B01", "B13") if i in P),
       ("metal-parts.zip", [(E + "cut/shield.dxf", "shield.dxf"), (E + "cut/sink_plate.dxf", "sink_plate.dxf"), (E + "cut/back_plate.dxf", "back_plate.dxf")] + [(f"{E}cut/earth_strip_{n}.dxf", f"earth_strip_{n}.dxf") for n in ("rear", "left")] + [(f"{E}step/{n}.step", n + ".step") for n in ("sink_plate", "back_plate", "heatsink_cut", "post", "clamp_bar")]))

# ------------------------------------------------ clear plastic, mica, film
folder("5-plastic-mica-film", "Ready to ask for a price.", "Clear plastic, mica and film: a plastics shop, or cut by hand", [(f"{E}cut/{n}.dxf", n + ".dxf") for n in ("lining", "lens", "mica")], """
| File | How many | Sheet |
|---|---|---|
| `lining.dxf` | 1, and 1 spare | polycarbonate 1.5 mm, UL 94 V-0 or V-2, with its dielectric strength on the data sheet |
| `lens.dxf` | 2, one spare | clear polycarbonate 3 mm, hard-coated on the outside |
| `mica.dxf` | 1 | phlogopite mica 0.5 mm: knife and ruler |
| button sheet, no file | 2, one spare | silicone 0.5 mm, 50 shore or softer, 99.6 x 21.6 mm: knife and ruler |

- **The lining is insulation between mains parts and the earthed shield.** No scratches, no crazing, no solvent. Changed on 2026-12-26: a cut-out in the front edge and three oval holes. Router or drill only: no laser on polycarbonate.
""", "Please quote the attached polycarbonate parts, routed, not laser-cut: lining 1.5 mm (2 off) and lens 3 mm hard-coated clear (2 off). Please send the data sheet with UL 94 class and dielectric strength.", tuple(i for i in ("B03", "E10", "E02") if i in P))

# ------------------------------------------------ glass
folder("6-glass", "Ready to buy as it is, once approved. Buy it first: other parts wait for its size.", "Glass: a stock part", [("sensor-c1/drawings/glass_drilled.pdf", "LATER-glass_drilled.pdf"), ("sensor-c1/step/glass_drilled.step", "LATER-glass_drilled.step")], """
**Vollrath 59500P5-1, two.** Undrilled ceramic glass, 11 x 10.8 in, the maker's top for a 120 V 1800 W induction range. Where and at what price: `../../enclosure/README.md`, "Glass to order".

- Measure on arrival: size to 0.1 mm, thickness at eight points, flatness. Take 3.8 to 4.3 mm; reject chips and holes.
- Then set `GLASS_X` and `GLASS_Y` in `enclosure/layout.py`, rerun, and release the deck and seat strips.
- **For later, the sprung pan sensor** needs the same glass with one 18 mm hole in the middle: the two `LATER` files. **Ask One Day Glass (US) first:** its pages say it sells [5/32 in black NeoCeram "for use in replacement ceramic glass cooktops"](https://www.onedayglass.com/products/woodstove-glass/) and [drills NeoCeram](https://www.onedayglass.com/custom-orders/custom-glass-processing/hole-drilling/), read 2026-12-27. No page offers black and drilled together, and the price is not known. Two others say they drill glass-ceramic: [Vatti](https://www.vattiglass.net/induction-cooktop-glass.html) and [Precision Glass Parts](https://precglassparts.com/heat-resistant-glass-high-temperature-glass/). The question to ask is below.
- **If the answer is yes, one solid piece from the same shop could take the Vollrath top's place,** and both sensors would fit one opening. So ask before buying the Vollrath. One drilled piece is for a drop and heat test: our own estimate puts a dropped pan's stress at the hole over the glass's usual strength.
""", "Do you supply black cooktop glass-ceramic (SCHOTT CERAN, black NeoCeram or equal; not white NeoCeram N-11), 279.4 x 274.3 x 4 mm, edges ground: one piece solid, and two with one 18 mm through hole in the middle (18.0 to 18.5, within 0.5 mm of centre)? The hole's edge matters most, because a pan may be dropped on it: can you diamond-grind it after any water jet, finish it with 600 grit or finer, and put a 0.5 mm chamfer on both faces, with no chips over 0.2 mm? Could you add five test pieces, 120 x 120 mm, from the same sheet with the same hole? What are the prices, also for 5 mm glass, the real thickness and the tolerances? Is it smooth on both sides? What strength, thermal-shock and impact figures hold for the drilled piece?", ("E01",))

# ------------------------------------------------ the coil, made here
folder("7-coil-made-here", "Ready to print and wind the practice coil. Buy the litz wire only after it measures right.", "Coil: wound at home", [("coil/ORDER.md", "BUY.md"), ("coil/BUILD.md", "BUILD.md")], """
1. Print the seven STL files in `coil-jig.zip`, flat side down, PLA or PETG, no supports.
2. Buy the "First" table in `BUY.md`. Wind the practice coil by `BUILD.md`.
3. Only if it reads 85 to 96 uH, buy the "Second" table. The G11 former is in folder 3.

**Ferrite bars:** one listing with the right size was found (`BUY.md`); check the page and measure the bars.
""", "", (), ("coil-jig.zip", [("coil/print/" + f, f) for f in sorted(os.listdir(os.path.join(HERE, "coil/print"))) if f.endswith(".stl")]))

# ------------------------------------------------ bought parts
IN = {"E15", "E06", "E18", "B04", "C04", "C29", "C34", "C35", "E17", "B01", "B13", "B03", "E10", "E01", "E03", "E02"}
buy = [p for p in parts if p["group"] in ("cooker", "box") and p["id"] not in IN] + [p for p in parts if p["group"] == "boards" and p["id"] in ("P07", "P03", "P10", "P11")]
b = io.StringIO(); w = csv.writer(b, lineterminator="\n"); w.writerow(["id", "item", "part_number", "qty", "unit_low", "unit_high", "basis", "date", "source", "note"])
for p in sorted(buy, key=lambda p: (("digikey" not in p["source"].lower()), p["source"].lower()[:24], p["id"])):
    w.writerow([p[k] for k in ("id", "item", "part_number", "qty", "unit_low", "unit_high", "basis", "date", "source", "note")])
os.makedirs(os.path.join(OUT, "8-bought-parts"), exist_ok=True)
open(os.path.join(OUT, "8-bought-parts/buy-list.csv"), "w").write(b.getvalue())
est = sum(p["basis"] == "estimate" for p in buy)
folder("8-bought-parts", "A shopping list, not yet a cart.", "Bought parts: DigiKey and others", [], f"""
`buy-list.csv`: {len(buy)} lines, DigiKey first, then by shop. {est} of them still carry an estimated price, and some have no exact part number: settle those before paying.

**The main fuse (P03) is here because JLCPCB fits only its clips.** Without it the cooker is dead.

Tools, the programming lead (T05), meters and the mains test gear are not in it: `../../bench-cooker/parts.csv`, groups `tools`, `mains` and `test-gear`.
""", "", tuple(p["id"] for p in buy))

# ------------------------------------------------ C1
C1 = "sensor-c1/"
c1 = [("disc", 1, "silicon nitride, 0.32", "a ceramics shop: laser cut, lapped"), ("post", 1, "Vespel SP-1", "a Vespel machinist"), ("body", 1, "Vespel SP-1", "the same"), ("stop_collar", 1, "Vespel SP-1", "the same"),
      ("wiper", 1, "Kalrez 6230", "a perfluoro-rubber moulder; needs its own mould"), ("seat_cup", 1, "PEEK 450G", "any PEEK machinist"), ("spring_washer", 1, "PEEK 450G", "the same"), ("bottom_plug", 1, "PEEK 450G", "the same")]
folder("9-later-pan-sensor-C1", "Ready to ask for a price. NOT ready to make: its seal force, a glue test and the glass come first.", "Sprung pan sensor: several specialist makers", [], """
This sensor is what lets the cooker hold up to 250 °C like the Control Freak. The first build uses a flat sensor under solid glass and stops at 100 °C. **The box needs no other change for it:** the jet plate in folder 3 already has its mount.

`sensor-c1-parts.zip` has a STEP file and a drawing of each part. Ask for one, five and twenty of each.

| Part | Each sensor | Stuff | Who |
|---|---|---|---|
""" + "\n".join(f"| `{n}` | {q} | {m} | {w} |" for n, q, m, w in c1) + """
| `glass_drilled` | 1 a cooker | glass-ceramic, 4 mm, one 18 mm hole | a glass-ceramic shop; folder 6 |

**Two springs, by description:** A-286 compression spring, wire 0.50, middle diameter 8.0, open unground ends whose turns never touch, 1.30 +-0.08 N at 15.60 mm and 1.70 +-0.08 N at 13.40 mm; and an A-286 single-turn gap wave spring, outside 42.8 or less, inside 38.7 or more, 3 to 15 N at 1.0 mm high.
**Bought:** see `BUY.md` (sensor chip, four-bore tube, manganin wire, seal ring, bead, cable).

Before anything is made:

1. **Glue test.** The chip's glue must live at 260 °C. Resbond 920 is rated far above that and conducts well enough, but it is brittle: glue three chips to three discs and heat-cycle them first.
2. **The disc's joint to the post** needs a glue for the same heat, on polyimide. None is chosen.
3. **Drilled glass** at 4.00 +-0.03 round the hole, with the reviewer's agreement to it.
4. The reviewer's look at its insulation (`../../sensor-c1/README.md`).
""", """Please quote the attached parts at 1, 5 and 20 off, with the certificates named on the drawings and any tooling as its own line. Please say which tolerance drives the price and what you would accept instead. (To each shop: only its own parts from the table.)""", (),
       ("sensor-c1-parts.zip", [(f"{C1}step/{n}.step", n + ".step") for n in [q[0] for q in c1] + ["glass_drilled", "assembly"]] + [(f"{C1}drawings/{n}.pdf", n + ".pdf") for n in [q[0] for q in c1] + ["glass_drilled"]]))
shutil.copyfile(os.path.join(HERE, C1, "BUY.md"), os.path.join(OUT, "9-later-pan-sensor-C1/BUY.md"))

lines = "\n".join(f"| [{n}]({n}/ORDER.md) | {w} | {s} | {c or '-'} |" for n, s, w, c in made)
cook = [p for p in parts if p["group"] in ("boards", "cooker", "box", "coil")]
lo, hi = (sum(float(p["qty"]) * float(p[k]) for p in cook if p[k]) for k in ("unit_low", "unit_high"))
none = [p["id"] for p in cook if not p["unit_high"]]
open(os.path.join(OUT, "README.md"), "w").write(f"""# What goes to each manufacturer

Made by `../send.py`. **Nothing has been sent, uploaded or bought. Each needs the owner's yes.**
Sending these out for a price is safe. **Mains is not:** a qualified person must approve the cooker first (`../OPEN.md`, R1 to R15).

| Folder | Who and what | State | Our guess before quotes |
|---|---|---|---|
{lines}

**One cooker, everything above: ${lo:.0f} to {hi:.0f}**, plus {len(none)} lines with no price ({', '.join(none)}). It is mostly estimates, before tax and shipping. It counts two assembled sets of boards, because JLCPCB assembles two at least.

## Order of things

1. Glass, and the jig for the practice coil.
2. Prices for folders 1 to 5. Then one decision on the total.
3. Controller, panel, knob tab, one printed wall. Then the power board.
4. The samples of vanes and louvres, then the first wall. Measure both, the glass and J2's height. Release the other prints, seat strips and posts. **The deck last, when the walls are glued and gauged.**

## What only a real build or a qualified person can settle

- Air: every temperature rests on estimated airflow. The power board's hottest copper depends on one fast lane of air under it.
- Whether prints fit without warping, whether spilled water stays out, and how loud the two fans are.
- The questions R1 to R15 in `../OPEN.md`, among them the insulation, the cutoffs, and working above 100 °C.
""")
with open(os.path.join(OUT, "SHA256SUMS"), "w") as f:
    for r, _, fs in sorted(os.walk(OUT)):
        for n in sorted(fs):
            if n not in ("SHA256SUMS", ".DS_Store"):
                q = os.path.join(r, n); f.write(f"{hashlib.sha256(open(q, 'rb').read()).hexdigest()}  {os.path.relpath(q, OUT)}\n")
if CHECK:
    if BREAK:
        open(os.path.join(OUT, "4-metal/ORDER.md"), "a").write("x")
    have = os.path.join(HERE, "SEND")
    lst = lambda d: sorted(os.path.relpath(os.path.join(r, n), d) for r, _, fs in os.walk(d) for n in fs if n != ".DS_Store")
    a, z = lst(OUT), lst(have)
    off = sorted(set(a) ^ set(z)) + [n for n in a if n in z and not filecmp.cmp(os.path.join(OUT, n), os.path.join(have, n), shallow=False)]
    shutil.rmtree(OUT)
    print("PASS SEND/ holds the present files" if not off else "FAIL SEND/ is out of date: " + ", ".join(off))
    sys.exit(1 if off else 0)
print(f"{len(made)} folders written")
