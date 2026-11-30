# UI board + sensor tab order package: layout L1-fix, one JLC panel (JLC PCB + Standard PCBA)

**Nothing has been ordered, uploaded, quoted or paid. Ordering is the owner's decision.**

**Status: L1-fix-2. Every gate passes; this file does not call the panel orderable.** L1 (ae2dbb97a) was "not
orderable" (`evidence/l1-review/`, `evidence/l1-premortem/`). The fresh review of L1-fix (8c398a2cb) found no blocker and
put the panel "ready for the owner's pre-order checks once M1 is decided" (`evidence/l1fix-review/`). M1 is now the
coordinator's decision with an open enclosure item E6 (§6); L1-fix-2 changed no copper. DECISIONS U34.

## Board of record

| Item | Value |
|---|---|
| Panel | `panel/panel.kicad_pcb`, sha256 `929a33357ad28fb05e6059807e0238a59c10f16e1c7148ba561daecedaaaf623` (was `d480bd3a…` before the 2026-11-30 3D models, DECISIONS; fab files unchanged), branch `ui-board-layout` |
| Boards in it | `pcb/ui.kicad_pcb` `a2cb1b92…` (170 × 81 mm) ×1; `pcb/tab.kicad_pcb` `e9272bff…` (64 × 32 mm) ×2 |
| Netlist | `frozen/default.net` `cf3bd3c3…` (`frozen/build-receipt.json`) |
| Gates | `evidence/layout/gates.json`, 10/10 pass. **DRC:** 0 errors, 0 unconnected and 0 parity on ui, tab and panel; 0 warnings on either board. **Fabrication:** JLC DFM; land + CPL 59/59; via-in-pad 0. **Copper and netlist:** copper; netlist split. **Mechanical:** floorplan, incl. the OLED stack and the tab tolerance stack; J3 pin 1 from the Newhaven drawing; J8–J9 harness lay; panel |
| Unit checks | `verify_ui.py` 200/200; `mutate_ui.py` 43/43; `floorplan.py` 53/53 (the OLED w stack against the enclosure carrier: "open, E6"); `freeze.py --check` fresh |
| Rebuild | `python3 layout/make.py` regenerates every file below byte for byte. `bash layout/clean_export_check.sh` does the same from a git export of a commit (with the four controller files verify reads), after deleting every generated file, failing on any step's exit status: 200/200, 43/43, 53/53, 10/10 gates, 20 files equal (README) |

## 1. Files to upload

| File | Path | sha256 |
|---|---|---|
| Gerbers + drill (zip). Contents: 4 copper, masks, paste, silk, Edge.Cuts, PTH + NPTH Excellon. Drill maps left out | `fab/ui-panel-gerbers.zip` | `583e0bdda0d20f1e11c41dd85ffb565ef88cd8332002946d9ce33f796a1b840b` |
| BOM (22 lines, both tabs) | `fab/bom-jlcpcb.csv` | `0395b725a193eac8a906bcc6cad1fcb5afe592d1fa114f362e2718d8b1c6a312` |
| CPL (59 placements: 18 top, 41 bottom; 2 of them THT) | `fab/cpl-jlcpcb.csv` | `223bc78992e6f24c69e2f59bbfe5db8f307087cece144931965f924f17f61aeb` |

`fab/manifest.json` carries the same hashes. The Gerbers keep KiCad's file names; their X2 attributes name each layer.

## 2. Order form

| Option | Set to |
|---|---|
| Base material / layers | FR-4, **4 layers** |
| Dimensions | **236 × 95 mm**, one panel. The rails, tooling holes and fiducials are in the Gerbers. The 2 mm gaps to both rails make it 95, not 91 |
| Different designs | **2**: the UI board and the sensor tab (the two tabs are one design). JLC counts separable boards with different copper as different designs, also on an SMT panel (`evidence/jlc-max-r1/reads/jlc-pages/help_article_different-design-in-your-pcb-files.txt`, read 2026-11-26) |
| Delivery format | **Panel by customer.** It is already panelised: do not add JLC rails or panelise it again. **Delivered as a whole panel with the rails on**; we depanel (§5) |
| Stack-up | **JLC04161H-7628**: F.Cu signal / In1 V3V3 plane / In2 GND plane / B.Cu signal (DECISIONS U33) |
| Thickness / copper | 1.6 mm; 1 oz outer, 0.5 oz inner |
| **FR-4 Tg** | **The form's default.** Our recorded JLC capabilities page (read 2026-11-26) gives no Tg for standard FR-4; it names TG170 only for HDI. Which Tg values the form offers for JLC04161H-7628 was not read. The owner's design fascia is ≤ 80 °C and the tab is 74.4 °C (U29), so any FR-4 Tg of 130 °C or more is ≥ 50 K above service. If the form offers TG155 or TG170 at no extra fee, either is fine |
| Impedance control | none |
| Surface finish | **HASL lead-free.** Not ENIG: ENIG puts nickel under the Hall sensor (U33) |
| Via covering | **Tented.** No via is in or touching an SMD pad (gate `via_in_pad`: 0), so no epoxy-fill line |
| Mask / silk | green / white; reference designators on both faces (1.0 mm) |
| Minimum features | track 0.2 mm, clearance 0.15 mm, via 0.6 / 0.3 mm, copper to edge 0.5 mm |
| Electrical test | **Flying probe.** The form's option name and fee were not read |
| Mark on PCB | The boards carry no JLC order-number placeholder. Choose "remove mark", or a specified location on a rail, whichever the form offers |
| Assembly | **Standard PCBA, both sides.** Tooling holes and fiducials: added by customer (rails). Two THT parts to hand-solder: **J3 inserted from the top, J7 from the bottom**. Ask JLC first (§3) |
| **Confirm parts placement** | **Yes.** JLC sends its placement for approval before it assembles, and that is when to check §3 |

**Quantity:** 5 panels (JLC's PCB minimum); assemble 2 to 5 (JLC's PCBA minimum is 2). The quote page sets the real
minimums and the different-design fees: read them there. Each panel gives 1 UI board and 2 sensor tabs (one is a spare).

**Estimate, not a quote.** Source: JLC's published Standard PCBA fees, read 2026-11-26 (`evidence/jlc-max-r1/README.md` §2.4).

| Item | USD |
|---|---|
| Setup | 51.12 |
| Different-design panel fee | 51.12 |
| Stencil | 16.42 |
| Hand-soldering labour | 3.58 |
| Handling | ≥ 14.93 |
| **Total** | **≈ 137 per order** |

Not included: parts, joints, the PCB price, Global Sourcing and shipping.

## 3. Before paying: the owner's question to JLC, then the placement preview

**Question to JLC (owner, before paying).** This replaces L1's "leave J7 off and fit it by hand" fallback, which broke
the 100 % JLC-assembled requirement:

> "Our Standard PCBA order (one customer panel, SMT on both sides) has two through-hole parts to hand-solder after SMT:
> J3 (LCSC C42431804, 1×20 2.54 mm pin header) inserted from the TOP side with its short 3 mm end through the board,
> soldered on the bottom, the 6 mm pins standing up on the top; and J7 (LCSC
> C158027, JST B12B-XH-A) inserted from the BOTTOM side, soldered on the top, next to SMT tact switches. Can you
> hand-solder THT parts inserted from both faces on one board? If not, which side can you do?"

If JLC cannot do J7 from the bottom, the next step is a layout question for the review. It is not a hand-fit.

**Placement preview (JLC's "confirm parts placement" step):**

1. **Bottom side (41 placements).** The CPL gives bottom rows the way JLC expects them: top-view X/Y, rotation
   (180 − KiCad) + offset (the kicad-jlcpcb-tools convention). `land_cpl` rebuilt JLC's pads from every row and found
   them on our pads. JLC's bottom convention has changed before (review m5), so the preview check is mandatory. In the
   preview's bottom view, every part must sit on its pads without manual rotation. Check one of each:
   - U1 (SOIC-18W; offset 270, the part where a wrong sign flips pin 1);
   - U4 (SRV05-4), U9 (SOT-23-5), U10 (VSSOP-8, 0.5 mm);
   - J9 (SH side entry: the mouth faces the board edge);
   - R/C 0603, including the new R30 and R31 beside U4.
2. **THT key walls and pin 1.**
   - **J7** (B12B-XH-A, C158027, bottom): CPL rotation 180. JLC's footprint is ours turned 180°, as on the controller
     (C53 set 11 B1). The key wall must follow the silk outline on the rear. J7 reversed shorts 3V3 to the controller's
     ground. JLC's record draws a 2.54 mm pitch for this 2.50 mm part, so its preview pads sit up to 0.22 mm off at the
     row ends; that is expected. Our holes are 1.0 mm (L1 had 0.95), as in JLC's land.
   - **J3** (PH2.54-1X20P-H25, C42431804, top): **inserted from the top with the SHORT end (3 mm tail) through the
     board and soldered on the bottom; the black insulator sits on the top face and the LONG end (6 mm mating pins)
     points up, to the front.** Inverted, the pins do not reach through the module. Placed at its pin-field centre,
     **CPL rotation 180**. **Pin 1 (square
     pad) at the RIGHT end seen from the front (top view)**, at u −10.87. This matches the Newhaven drawing (U12); L1
     had it at the left.
3. **Polarised parts:**
   - BZ1 "+": pad 1, at −y in the footprint, i.e. the upper pad seen from the front;
   - D1 and D2 band (cathode, pad 1);
   - U8 TMAG5170 pin 1 upper left seen from the front (both tabs);
   - U2 TMP122 pin 1; Q1.
4. **J8 is now on the FRONT (top) face** (U34): SH side entry, mouth toward the right edge (+u).
   **J3 in the preview:** insulator on the top face, long pins up, square pad (pin 1) at the right end.
5. **Codes never seen in a JLC preview:** C2798957 (KSC223G, Global Sourcing), **C42431804 (J3)**, C530415 (BZ1),
   C5220642 (TMAG5170), C2877606 (TMP122), C152205 (MCP23S08), C91874, C7826. JLC's 3D model of C2798957 is
   titled "H7.7", so the switch will look tall (review m6); the C&K drawing governs the height. The fits from JLC's
   footprint records are in `evidence/layout/gates.json` `land_cpl.lines`.
6. **JLC BOM step:** accept JLC's match on every line and refuse "similar part" substitutions. SW1–SW3 must show as the
   Global Sourcing line, not as a substitute switch.

## 4. Stock and sourcing (recorded reads; re-read on order day)

| Part | Code | JLC stock (read) | Per panel | For 5 panels |
|---|---|---|---|---|
| KSC223G LFG (Y31B13136FPLFG), SW1–SW3 | C2798957 | **0** (2026-11-26) | 3 | **JLC Global Sourcing** (sequence below). Mouser 7,910 and Newark 4,293 at MOQ 1 (Octopart, read 2026-11-26T04:41:09Z) |
| TMP122AIDBVR, U2 | C2877606 | **17** (2026-11-26) | 1 | Covers 5 boards: **pre-order the 17 for a 5-board lot**. Use Global Sourcing for 10 or more (DigiKey 7,939, Mouser 2,384; Octopart 2026-11-26) |
| MCP23S08-E/SO, U1 | C152205 | 309 (2026-11-26) | 1 | fine |
| GSD9605YB-5V2800, BZ1 | C530415 | 752 (2026-11-26) | 1 | fine |
| TMAG5170A1QDGKR, U8 ×2 | C5220642 | 1,031 (2026-11-26) | 2 | fine |
| PH2.54-1X20P-H25, J3 | C42431804 | 12,939 (2026-11-28) | 1 | fine. Alternate: C2905493, same land and dimensions |
| everything else | | ≥ 5,734 (2026-11-26) | | fine |

**Global Sourcing sequence (my understanding, not re-read; confirm with JLC):**

1. Order the KSC223G through Global Sourcing. JLC buys it into the owner's JLC parts library ("private" stock).
2. Wait for it to arrive. The terms read for the power board on 2026-10-18 were 9–20 business days and a USD 20
   inspection fee per part kind, and JLC can refuse a part.
3. Only then place the PCB + PCBA order. The BOM line can match the part only once it is in the library.

If Global Sourcing refuses the switch, the fallback is C&K KSC323J LFG (C2798494, 135 at JLC). It has a J-bend land,
so it needs a footprint change and a new layout (`evidence/jlc-max-r1/README.md` §1).

## 5. Have ready before the boards arrive

**Owner-supplied items (not from JLC):**

- **The Newhaven NHD-3.12-25664UCW2 module.** It ships with 20 PTH holes and no header. J3 is the header now: no
  separate header is needed.
- **4 × M2 nylon spacers, 5.0 ± 0.1 mm, female-female, with 4 × M2 × 4 nylon screws.** They set the module PCB 5.0 mm
  in front of the UI board, and their feet rest on the board front (U34). The type follows E6 (§6): female-female if
  the carrier's bosses are removed; male-female, threaded through the module into 2.0 mm bosses, under option (a) with
  bosses; 3.5 mm only under option (b).
- **Harness J8–J9:** a **10-way JST SH jumper, about 50 mm, wired position n to position n, with its two housings on
  OPPOSITE sides of the flat cable** (the latches face opposite ways). Laid flat between J8 (UI front face) and J9
  (tab rear face), it plugs in without a twist (gate `harness`). A jumper with both housings on the same side is the
  reversed kind. **Buzz it:** 1–1 closed, 1–10 open. The wire must be rated ≥ 85 °C (U29). Pin map: U26.
  Length from the modelled positions (U34 L1-fix-2): mouths 32.5 mm apart in a straight line (du 20.2, dv 25.0,
  dw ≈ 4.6) + 5 mm straight exit at each housing + about 10 mm to plug and unplug ≈ 50 mm. The lay in the real
  enclosure is open.
- **Jumper to the controller:** a **12-way JST XH jumper, 120 mm, XHP-12 housings at both ends, 12 discrete wires
  position n to position n.** Pin map: controller DECISIONS C26. **Buzz it:** 2–2 closed, 2–11 open. A reversed
  jumper puts the controller's 3V3 on UI GND (pre-mortem m8).
- **Bench fixture** (pre-mortem m1): a 12-way XH pigtail with 10 kΩ from pins 9 and 12 to pin 2, and 10 kΩ from
  pins 4, 6 and 10 to GND. These are the controller's pulls; without them the UI board alone has floating selects.
- Flush cutters (depaneling, and trimming the J3 pins).

**Depaneling (review m8):** cut the tabs at the mouse-bites with flush cutters, **do not snap**, and file lightly.
Copper and parts sit within 0.3–2.7 mm of some bites (R23, a V5_UI track, J9, R6). The boards are located by their
holes, not their edges; keep nubs off the tab's mating edge at J9. JLC may query the open notch between the two tabs at
the panel's right edge (review m12).

**Bring-up:** follow the pre-mortem's checklist, `evidence/l1-premortem/PREMORTEM.md` § "Bring-up checklist", steps
1–10. Stop at the first failure. Two changes since L1: the boards now pull SCK and MOSI down (R30, R31), and step 8
becomes the owner's OLED assembly:

8. **OLED, owner hand-solder, in this order:**
   1. **Before the module:** UI board on the fixture, 3.3 V at J7.2, 50 mA limit. Meter J3 at the module positions.
      Expect:
      - pin 1 (square pad, right end seen from the front) at 0 V;
      - pin 2 = 3.3 V;
      - pins 5, 6, 10–14, 19 and 20 at 0 V (tied to GND);
      - pin 16 (RES#) = 3.3 V;
      - pins 3, 9, 15 and 18 not connected.

      Power off.
   2. **Signals, with firmware running** (review m3): connect the controller (150 mA limit), firmware running the
      display. Scope or logic analyser on J3: pin 16 (RES#) rises about 16 ms after power-up and stays high; pin 17
      (CS#) goes low only during OLED frames; pins 7 (SCLK) and 8 (SDIN) toggle inside those frames; pin 4 (D/C)
      changes between command and data bytes. Power off.
   3. Screw the four spacers to the module's corner holes (screws from the display side): **5.0 mm** (the default;
      3.5 mm only under E6 option (b), §6).
   4. Lower the module onto J3, display to the front, with its square pad (pin 1) over J3's pin 1 at the right. The
      spacer feet rest on the board.
   5. Solder the 20 pins on the module's front face.
   6. **Power test before trimming:** 500 mA limit. Expect a frame and up to 340 mA with all pixels on. Power-cycle
      three times: D/C is the ESP32's GPIO45 strap. Power off.
   7. **Trim the pins to ≤ 1.5 mm above the module PCB front** (flush cutters; catch the clippings). As shipped, the
      tips stand up to 0.6 mm past the glass front toward the fascia lens; after the trim they are ≥ 0.5 mm behind it
      (U34, gate `floorplan`).
   8. Power once more and confirm the frame (no clipping shorted anything).

**Bench items (owner):**

- **Measure the fascia rear temperature at the knob** in the hottest cooking case (U29). If it exceeds 80 °C, J9
  (85 °C) is the first part to lose margin.
- The rest are in U32 item 3 and U34 (buzzer at 3.3 V, KSC223G force and pairing).

## 6. Not established; for the next review

- **E6, open (coordinator decision 2026-11-28, DECISIONS U34): the OLED carrier of enclosure R41-R43
  (`controls_r5.py`) does not take this board's OLED stack.** The carrier has the module PCB rear at w −10.5, a plate
  w −6 to −3 whose window ends at v 80, and M2 bosses w −9.5 to −6.0. This board has the module PCB rear at w −9.0 on
  5.0 mm spacers: the bosses reach 1.5 mm into the module front, and the header row (v 83.5) is under the plate, with
  trimmed tips 0.4 mm from bare aluminium. Before the boards are mounted, one of:
  - **(a), the default; owner: enclosure (R44).** Module PCB rear at w −9.0; bosses removed or cut to 2.0 mm
    (w −8.0 to −6.0); the plate relieved 1.0 mm over the header row (u −62 to −8, v 82 to 85) and insulated there.
    Trimmed pin tips then clear it by 1.4 mm worst case.
  - **(b); owner: the owner, a bench measurement.** 3.5 mm spacers (w −10.5, carrier unchanged), allowed only after the
    real module's rear-part height over U2's footprint (u −37.1 to −32.9, v 53.3 to 56.8) measures ≤ 1.55 mm
    (≥ 0.3 mm to U2). The pins are still trimmed.
  - The gate reports the mismatch as "open, E6" and fails on any change to it (`evidence/floorplan.json`).
- L1-fix-2 changed no copper and has not been reviewed again; its changes are documents, gates, the firmware-header
  copy and the clean-export script.
- JLC's placement preview has not been seen. The bottom-side convention is verified only against our own model
  (`land_cpl` rebuild), not by JLC.
- JLC's answer to the THT-on-both-faces question (§3).
- E1: the M3 screw at (−104, 60) now bears on a U-notch (U33); the enclosure must accept it (R44).
- E5 for the enclosure:
  - the tab standoffs at 1.78 ± 0.10 mm;
  - the harness now runs in the front gap (J8 on the UI front face);
  - an insulating film on the fascia rear over C16 (review m15).
- The J7 jumper's lay between the controller (J7 on its top face) and this board (J7 on its rear face) is the
  enclosure's.
- Global Sourcing terms were not re-read for this order. The PCB price, the different-design fees, the Tg options and
  the flying-probe option are on the quote page only.
- Owner decisions of 2026-11-28: E2 closed (male header, soldered module); pin trim; R45 low-profile socket path (U12).
