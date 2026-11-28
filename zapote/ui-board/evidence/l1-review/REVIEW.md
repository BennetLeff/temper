<!-- Provenance: Independent layout review (fresh subagent), archived verbatim by the L1-fix pass.
     Reviewed commit: ae2dbb97a (branch ui-board-layout). Report date: 2026-11-28. Archived: 2026-11-28.
     Paths in the text (scripts, rebuild/, gerb/, pdf/, ds-nhd/) were the reviewer's scratch folder and are NOT committed;
     the vendor PDFs are excluded on purpose (NHD-3.12-25664UCW2 rev 7: https://newhavendisplay.com/content/specs/NHD-3.12-25664UCW2.pdf,
     sha256 2eb32ce412587b613711633cc3f80f8038df817df87e11e6c517b9554acc2128). Dispositions: DECISIONS.md U34. -->

# Independent layout review: UI board + sensor tab panel (L1), export at ae2dbb97a

Reviewer: fresh subagent, files read cold. Date 2026-11-28. Nothing ordered, uploaded or contacted.
Scratch and scripts: this folder (`dump.py land.py netcmp.py route.py planes.py tht.py pan.py bite.py cnt.py symfetch.py`,
`rebuild/` = full rebuild copy, `gerb/` = unpacked upload zip, `pdf/` = vendor sheets fetched today).

## Verdict: NOT ready for pre-order checks

Two blockers. B1 is a dead-OLED error that every gate passes because the gates test the board against its own
assumption. B2 is an owner rule that the layout method does not meet as written.

## Blockers

### B1. J3 (OLED socket) pin order is mirrored against the NHD-3.12-25664UCW2
- Where: `pcb/ui.kicad_pcb` J3 (pin 1 at kx 66.87 = u -59.13, pin 20 at kx 115.13 = u -10.87, F.Cu);
  `layout/world.py` `ORIENT["J3"]` ("pin 1 at the left of the row ... seen from the front"); DECISIONS U12
  ("Pin 1 of the module header is assumed at the left in the drawing (to confirm)"); ORDER.md section 3 item 2.
- Evidence: Newhaven spec rev 7, mechanical drawing dated 08/25/2024 (`pdf/NHD-3.12-25664UCW2.pdf`, page 4 of the PDF).
  The front view (bezel and active area visible) labels the header "20" at the LEFT end, 20.47 mm from the left PCB
  edge, and "1" with the square pad at the RIGHT end. The rear view shows the square pad at the left, consistent.
  OLED left edge is u -79.6, so module pin 20 is at u -59.13: exactly where J3 pin 1 sits. KiCad top = front view
  unmirrored (`world.py`: kx = u + 126), and the board faces the module's rear.
- Consequence: module pin n lands in J3 pin 21-n. Module VDD (2) sits on J3.19 = GND; module BS1 (19) sits on
  J3.2 = V3V3 with no series resistance; SCLK/SDIN sit on GND; /CS gets D/C. The display cannot work, and 3.3 V is
  applied to an interface-select input of an unpowered SSD1322 (or into whatever strap the module has on BS1).
  Not fixable by a cable: it is a rigid 1x20 stack.
- Fix: turn J3 180 degrees about its pin-row centre (pin 1 at u -10.87), re-route its 16 connected pins, regenerate
  CPL (J3 rotation becomes 180). No netlist change. Add a gate that takes the module's pin-1 side from the Newhaven
  drawing, not from `world.ORIENT`. Correct U12 and ORDER.md section 3.
- Assumption I made: the module is upright with its header along the top edge. The STACKER datum (v 81..86 on an
  OLED spanning v 42..86, row 2.5 mm below the top edge) says so; the enclosure source is not in the export.

### B2. The copper was routed by an autorouter (owner rule 6)
- Where: `layout/router.py` (542 lines), DECISIONS U33 "Method (no autorouter, no Freerouting)".
- Evidence: the file's own docstring: weighted A* maze routing on a 0.1 mm grid, per-net Steiner tree, automatic
  plane fan-out, rip-up and re-route of failed nets. Every one of the 1,031 track segments and 141 vias on the two
  boards comes from it. No Freerouting, DSN or SES file exists anywhere in the export (grep), so the letter
  "Freerouting" is met; "or similar" is not.
- Consequence: requirement 6 is not met as written. Only the owner can decide whether a deterministic,
  purpose-written maze router counts. Symptoms of machine routing are visible but not harmful electrically:
  J7_SCK 167 mm with 7 vias, GP6_BUZZER 109 mm, MISO_LOCAL 5 vias.
- Fix: owner ruling. If the rule stands, hand-route (the J3 fix in B1 forces a partial re-route anyway).

## Major

### M1. J3 as ordered does not fit the enclosure gap (E2 still open)
- ORDER.md section 6, DECISIONS U17/U33; `tools/floorplan.py` `FRONT_GAP_W = 3.0`, `OLED_SOCKET_H_MM = 8.5`.
- JLC attribute for C2905423: "Insulation Height 8.5mm" (`evidence/layout/stock-reads/detail_C2905423.json.gz`).
  Newhaven drawing: module 6.0 mm max thick. UI front face w -14, fascia rear w -3: 11 mm total.
  8.5 + a mating header + the module does not fit; the model has 3.0 mm.
- Consequence: JLC solders a 20-pin THT socket that has to come off again unless the enclosure changes.
- Fix: settle E2 before ordering, or leave J3 unpopulated on this order (that contradicts requirement 1; owner's call).

### M2. Tab front-face height: the "<= 0.68 mm tall" limit is not what the files implement
- Requirement as given to me: TMAG5170 and C16 each <= 0.68 mm tall. Files: U8 1.10 mm max (TI SBASAF4 package
  drawing DGK0008A "1.1 MAX", read today; JLC 3D model VSSOP-8_..._H1.1), C16 0.8 nominal (JLC 3D model
  C0603_L1.6-W0.8-H0.8), gate uses 0.90. `layout/gates.py` lines 570-577 test a 0.68 mm *clearance* to the fascia rear
  (-3 - (-4.78 + 1.10) = 0.68), exactly zero margin, with no tolerance on standoff height, solder or board thickness.
- Consequence: if the owner's limit is a height, both parts fail and no TMAG5170 package can pass. If it is a
  clearance, it passes with zero margin by construction.
- Fix: owner to confirm which is meant; if clearance, state the standoff tolerance that keeps it positive.

### M3. THT on both faces: assembly route unconfirmed, and the fallback breaks requirement 1
- J3 body on top, joints on the rear face, where 2.36 mm separates its pads from C6 (also C7, C12, R19 at
  2.6 mm) (`tht.py`). J7 body on the rear, joints on the front (nearest SMD pad 29 mm).
- JLC's recorded page (`evidence/jlc-max-r1/reads/jlc-pages/capabilities_pcb-assembly-capabilities.txt` lines
  255-256): THT is assembled by wave soldering; Standard PCBA lists "Single & double sided placement
  (SMT/Thru-hole)" (line 91). Nothing recorded says JLC hand-solders a part inserted from the bottom, or what SMD
  clearance its wave fixture needs. No pin collides with a part on the other face.
- ORDER.md section 3 item 2 offers "leave J7 off the order and fit it by hand": that is the hand-fit path
  requirement 1 excludes.
- Fix: ask JLC before paying (owner's contact, not mine), and remove or re-word the fallback.

### M4. J9 temperature rating against the tab's own thermal allocation [rating not re-read today]
- DECISIONS U29 allocates the tab at 119 C (die 120 C). J9 is a JST SH header; the SH series is rated -25 to +85 C
  as I recall the JST sheet (U32 item 4 says the JST SH drawing was never obtained). ORDER.md names no FR-4 Tg.
- Consequence: if U29's figure is still the design case, J9 and the SHR housing run about 34 K over rating.
- Fix: read the SH sheet; either record the current (lower) thermal envelope in U29 or change the tab connector;
  put the Tg choice in ORDER.md.

## Minor

- m1. ORDER.md section 3 item 2 says J3 "rotation 270"; the CPL row is `J3,91.0000mm,-39.5000mm,Top,0` (270 is the
  offset, not the row). After B1 it becomes 180.
- m2. ORDER.md "Unit checks: verify_ui.py 191/191, mutate_ui.py 40/40" cannot be reproduced from the unit export:
  both stop with FileNotFoundError on `zapote/controller/DECISIONS.md`.
- m3. ORDER.md lacks: FR-4 Tg, depanel/rails-on delivery choice, flying-probe choice, "confirm parts placement",
  and the sequence for Global Sourcing (the switch must be bought into the JLC parts library and arrive, 9-20
  business days, before the PCBA order can match it; my understanding, not re-read).
- m4. Panel is 236 x 95 mm (Gerber Edge.Cuts extents 20..256, -115..-20), not the "about 236 x 91" of the brief:
  the 2 mm gaps to both rails add 4 mm. Inside 250 x 250.
- m5. Bottom-side CPL convention: (180 - KiCad angle) + offset, X/Y unmirrored. I derived it independently and
  it matches Bouni/kicad-jlcpcb-tools `fabrication.py` as fetched today and KiBot's JLCPCB filter
  (mirror_bottom true, negative_bottom false, "november 2023"). KiBot issue 510 records that JLC has changed the
  bottom convention before, so the preview check in ORDER.md section 3 item 1 is mandatory, especially U1
  (offset 270, the one bottom part where a wrong sign flips pin 1) and J8/J9.
- m6. JLC's 3D model for C2798957 is titled "...H7.7"; the C&K catalogue transcription says KSC2 is 3.5 mm.
  Expect the preview to look tall; confirm the real height from the C&K drawing.
- m7. U6 (button clamp) is 20, 20 and 60 mm from SW3, SW1, SW2; BTN_STOP_RAW is 76 mm of track with 3 vias. The
  1 k series resistors are at the switches, so the expander is still protected.
- m8. Parts and copper beside mouse-bites: R23 pad 1.6 mm and a V5_UI track 0.3 mm from the bite holes at the UI
  right edge (ui y 70..76); J9's lower mount pad about 2.4 mm from the tab's bite row; R6 2.7 mm. Planes are
  0.25 mm from bite holes. Depanel with cutters, not by snapping; file lightly.
- m9. No reference designator is visible on either silk layer (0 of 57).
- m10. J7 drill 0.95 mm (KiCad footprint) against 1.0 mm in JLC's own land for C158027, with a 0.64 mm square post
  and JLC's PTH tolerance. JLC's record also draws 2.54 mm pitch; ours is the correct 2.50, so its preview pads
  will sit up to 0.22 mm off at the row ends.
- m11. Solder mask expansion is 0 (mask opening = pad). Via tenting confirmed (no via opening on either mask).
- m12. Panel outline has an open 17 x 64 mm notch between the two tabs at the right edge; each tab hangs from
  two adjacent sides. Rails are continuous. JLC may query it.
- m13. The 22 x 12 mm cut-out has square inner corners in Edge.Cuts; JLC's router will radius them.
- m14. Every F.Cu to B.Cu transition swaps the reference plane (V3V3 to GND). Fine at 10 ns edges; the tab has
  only C16 between its planes.
- m15. C16's V3V3 terminal ends about 0.9 mm from the bonded aluminium fascia; an insulating film there is cheap
  (enclosure item).

## What I re-ran and whether it matched

| Check | How | Result |
|---|---|---|
| Full rebuild | `python3 layout/make.py` in `rebuild/` | exit 0; `diff -rq` against the export: no file differs (only new `.kicad_prl`, `__pycache__`). Zip, BOM, CPL, three boards: same sha256 |
| Hashes in ORDER.md / manifest | `shasum -a 256` | all six match |
| DRC + parity (ui, tab, panel) | via make (kicad-cli 10.0.4, `--schematic-parity --severity-all`) | 0 errors, 0 unconnected, 0 parity; panel 144 hole_to_hole warnings (bites). Matches |
| Netlist vs boards | own parser (`netcmp.py`) | 51 parts, 29 multi-pin nets, identical; J8.n = J9.n |
| Pinouts | EasyEDA symbols fetched today (`symfetch.py`) | diode 1 = K, buzzer 1 = +, AO3400A G/S/D, TMAG5170, TMP122, MCP23S08, LVC1G00, LVC2G32 all agree with the netlist |
| Land + CPL | own rebuild incl. pad sizes (`land.py`); 13 JLC footprints re-fetched | all 57 rows land (worst 0.22 mm, J7 pitch); records identical to committed |
| JLC DFM, via-in-pad, copper, panel gates | via make | pass, `gates.json` byte-identical |
| floorplan.py | run directly | 47/47 |
| freeze.py --check | run directly | fresh |
| Gerbers | unzip, headers, gerbv render | 4 copper (L1..L4), 2 mask, 2 paste, 2 silk, profile, PTH 196 hits (0.3/0.95/1.0), NPTH 179 (0.5/2.0/2.7/3.4/7.0); paste and mask flash counts equal pad counts; outline 236.0 x 95.0 |
| Panel features | `pan.py`, JLC text lines 398-405 | 18 tabs x 9 bites, 0.5 mm at 0.75 pitch, 5 mm rails, four 2 mm holes, 3 fiducials per rail per side at 3.85 mm: inside JLC's stated numbers |
| Datums | own arithmetic from board files | SW1-3, BZ1, J3 row centre, J7, J8, J9, U8, C16, all holes: on datum. Hall at (110.000, 53.000) per TI Figure 7-2 (1.77 / 1.54 mm), read today |
| Plane integrity | `planes.py` | one island per plane per board; longest track run over a void 1.66 mm (via antipads) |
| Power vias | `route.py` | every plane-net SMD pad has its own via within 0.64 mm; 2 vias on the 9 power pads; OLED current is THT to plane |
| J3 substitution | JLC detail records | old and new parts are both 1x20, 2.54 mm, 8.5 mm female THT; the old code's JLC footprint record was an 11-pin land. Equivalent part; see B1 and M1 for the real J3 problems |

## Not checked
- JLC's placement preview, quote page, live stock, Global Sourcing terms.
- KSC223G internal terminal pairing and height from the C&K drawing (could not fetch; only the transcription in
  `evidence/jlc-max-r1/reads/datasheets.json`). If the pairing were by column, every button would read pressed.
- The enclosure source (R41/R43): J7 key direction, OLED mounting, cap stack, E1 notch bearing.
- Controller side: jumper pin map, straps on the controller's MISO/CS pins, firmware against U21.
- JST SH and XH sheets, Yageo 0603 sheet, Inghai buzzer sheet (heights for those come from JLC 3D model titles).
- verify_ui.py and mutate_ui.py (need files outside the export).
- Whether JLC hand-solders a bottom-inserted THT part, and its SMD-to-THT clearance for a wave fixture.
