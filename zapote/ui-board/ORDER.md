# UI board + sensor tab order package: layout L1, one JLC panel (JLC PCB + Standard PCBA)

**Nothing has been ordered, uploaded, quoted or paid. Ordering is the owner's decision.**

**Status: layout L1 complete and gated; not reviewed.** The independent layout review and the bring-up pre-mortem
have not run yet. This file does not call the panel orderable; the review decides that.

## Board of record

| Item | Value |
|---|---|
| Panel | `panel/panel.kicad_pcb`, sha256 `6431518c1d7acf4fe77b8a1f66cddadcb38fdd34cc20c43b8474424b85e29834`, branch `ui-board-layout` |
| Boards in it | `pcb/ui.kicad_pcb` `059416e0…` (170 × 81 mm) ×1, `pcb/tab.kicad_pcb` `6d29689f…` (64 × 32 mm) ×2 |
| Netlist | `frozen/default.net` `710c3f63…` (`frozen/build-receipt.json`) |
| Gates | `evidence/layout/gates.json`: DRC 0 errors / 0 unconnected / 0 parity on ui, tab and panel; JLC DFM; land + CPL 57/57; via-in-pad 0; copper; netlist split; floorplan; panel (DECISIONS U33) |
| Unit checks | `verify_ui.py` 191/191, `mutate_ui.py` 40/40, `floorplan.py` 47/47, `freeze.py --check` fresh |
| Rebuild | `python3 layout/make.py` regenerates every file below byte for byte (fixed hash and UUID seeds) |

## 1. Files to upload

| File | Path | sha256 |
|---|---|---|
| Gerbers + drill (zip; 4 copper, masks, paste, silk, Edge.Cuts, PTH + NPTH Excellon; drill maps left out) | `fab/ui-panel-gerbers.zip` | `df373302157bf59babd7ef55c41606654e46b0135e5f7e51f0a6f03906667f85` |
| BOM (22 lines, both tabs) | `fab/bom-jlcpcb.csv` | `d658503177a1f9d5693b9f082651995d956390e746958559d858dc5677e6cc88` |
| CPL (57 placements: 17 top, 40 bottom; 2 THT) | `fab/cpl-jlcpcb.csv` | `32cea3d172a9b2087fb4357cca948a5ed02f8ee87db337ce00b0fff3a96d3c31` |

`fab/manifest.json` carries the same hashes. The Gerbers keep KiCad's file names (X2 attributes name each layer).

## 2. Order form

| Option | Set to |
|---|---|
| Base material / layers | FR-4, **4 layers** |
| Dimensions | **236 × 95 mm**, one panel (the rails, tooling holes and fiducials are in the Gerbers) |
| Different designs | **2** (UI board and sensor tab; the two tabs are one design). JLC counts separable boards with different copper as different designs, also on the SMT panel (`evidence/jlc-max-r1/reads/jlc-pages/help_article_different-design-in-your-pcb-files.txt`, read 2026-11-26) |
| Delivery format | Panel by customer (already panelised: do not add JLC rails or panelise again) |
| Stack-up | **JLC04161H-7628**: F.Cu signal / In1 V3V3 plane / In2 GND plane / B.Cu signal (DECISIONS U33) |
| Thickness / copper | 1.6 mm; 1 oz outer, 0.5 oz inner |
| Impedance control | none |
| Surface finish | **HASL lead-free** (not ENIG: no nickel under the Hall sensor, U33) |
| Via covering | **Tented.** No via is in or touching an SMD pad (gate `via_in_pad` 0), so no epoxy-fill line |
| Mask / silk | green / white |
| Minimum features | track 0.2 mm, clearance 0.15 mm, via 0.6 / 0.3 mm, copper to edge 0.5 mm |
| Mark on PCB | the boards carry no JLC order-number placeholder: choose "remove mark" or a specified location on a rail, whichever the form offers |
| Assembly | **Standard PCBA, both sides.** Tooling holes and fiducials: added by customer (rails). JLC hand-solders the two THT parts (J3 with its body on top, J7 with its body on the bottom) |

**Quantity:** 5 panels (JLC's PCB minimum), assemble 2 to 5 (JLC's PCBA minimum is 2). The quote page sets the real
minimums and the different-design fees: read them there. A panel gives 1 UI board and 2 sensor tabs (one spare).

**Estimate, not a quote** (JLC's published Standard PCBA fees read 2026-11-26, `evidence/jlc-max-r1/README.md` §2.4):
setup 51.12 + different-design panel fee 51.12 + stencil 16.42 + hand-soldering labour 3.58 + handling ≥ 14.93 ≈ USD 137
per order before parts, joints, the PCB price, Global Sourcing and shipping.

## 3. JLC placement preview: check before paying

1. **Bottom side (40 placements).** The CPL gives bottom rows as JLC expects them (top-view X/Y, rotation (180 − KiCad)
   + offset, the kicad-jlcpcb-tools convention); `land_cpl` rebuilt JLC's pads from every row and found them on our
   pads. In the preview's bottom view every part must sit on its pads without manual rotation. Check one of each:
   U1 (SOIC-18W, pin 1), U4 (SRV05-4), U9 (SOT-23-5), U10 (VSSOP-8, 0.5 mm), J8 and J9 (SH side entry: the mouth faces
   the board edge), R/C 0603.
2. **THT key walls and pin 1.**
   - **J7** (B12B-XH-A, C158027, bottom): CPL rotation 180 (JLC's footprint is ours turned 180°, as on the controller,
     C53 set 11 B1). The key wall must follow the silk outline on the rear. J7 reversed shorts 3V3 to the controller's
     ground.
   - **J3** (KH-2.54FH-1X20P-H8.5, C2905423, top): placed at its pin-field centre, rotation 270. Pin 1 (square pad) at
     the left seen from the front.
   - Confirm that JLC will hand-solder J7 inserted from the bottom (its joints are on the top face, beside the tact
     switches); if JLC cannot, leave J7 off the order and fit it by hand.
3. **Polarised parts:** BZ1 "+" (pad 1, at −y in the footprint: the upper pad seen from the front), D1 and D2 band
   (cathode, pad 1), U8 TMAG5170 pin 1 upper left seen from the front (both tabs), U2 TMP122 pin 1, Q1.
4. **Codes never seen in a JLC preview:** C2798957 (KSC223G, Global Sourcing), C2905423 (J3), C530415 (BZ1),
   C5220642 (TMAG5170), C2877606 (TMP122), C152205 (MCP23S08), C91874, C7826. Fits from JLC's footprint records:
   `evidence/layout/gates.json` `land_cpl.lines`.
5. **JLC BOM step:** accept JLC's match on every line; refuse "similar part" substitutions. SW1-SW3 must show as the
   Global Sourcing line, not as a substitute switch.

## 4. Stock and sourcing (recorded reads; re-read on order day)

| Part | Code | JLC stock (read) | Per panel | For 5 panels |
|---|---|---|---|---|
| KSC223G LFG (Y31B13136FPLFG), SW1-SW3 | C2798957 | **0** (2026-11-26) | 3 | **JLC Global Sourcing**: Mouser 7,910 and Newark 4,293 at MOQ 1 (Octopart read 2026-11-26T04:41:09Z). Global Sourcing terms as read for the power board on 2026-10-18, not re-read: **USD 20 inspection fee** per part kind, **9-20 business days**; JLC can refuse a part |
| TMP122AIDBVR, U2 | C2877606 | **17** (2026-11-26) | 1 | covers 5 boards: **pre-order the 17 for a 5-board lot**; Global Sourcing for 10 or more (DigiKey 7,939, Mouser 2,384, Octopart 2026-11-26) |
| MCP23S08-E/SO, U1 | C152205 | 309 (2026-11-26) | 1 | fine |
| GSD9605YB-5V2800, BZ1 | C530415 | 752 (2026-11-26) | 1 | fine |
| TMAG5170A1QDGKR, U8 ×2 | C5220642 | 1,031 (2026-11-26) | 2 | fine |
| KH-2.54FH-1X20P-H8.5, J3 | C2905423 | 17,460 (2026-11-28) | 1 | fine |
| everything else | | ≥ 5,734 (2026-11-26) | | fine |

Fallback if Global Sourcing refuses the switch: C&K KSC323J LFG (C2798494, 135 at JLC): a J-bend land, so a footprint
change and a new layout (`evidence/jlc-max-r1/README.md` §1).

## 5. Have ready before the boards arrive

- **Harness J8-J9:** a 10-way JST SH cable, about 150 mm, **1:1 with pin 1 to pin 1** (two SHR-10V-S housings). Many
  ready-made SH cables are reversed (pin 1 to pin 10): buzz it before use. Pin map: U26.
- **The jumper to the controller:** 12-way XH, 120 mm, pin map C26 (controller DECISIONS).
- **Bring-up, in order; stop at the first failure:**
  1. Bare board: ohms V3V3 to GND (In1 to In2) on the UI board and on each tab, before any power.
  2. Power the UI board alone at J7.2 from a current-limited 3.3 V supply, 100 mA limit, OLED not fitted: expect
     under 45 mA (U29). The buzzer must stay silent (Q1 gate held low by R22 until GP6 is driven).
  3. SPI from the controller: MCP23S08 registers (opcode 0x40), then IODIR = 0x37 read-back (U21), then the TMP122
     and TMAG5170 only through the qualified selects (U20-U22).
  4. Buttons: GP0 Start, GP1 Stop, GP2 Back read low when pressed (0.28-0.35 mA of contact current, U27).
  5. Sensor tab on the harness: TMAG5170 device ID, then a magnet on the knob axis.
  6. Fit the OLED last, on J3, and raise the current limit for its 340 mA.
- **Breaking the panel:** snap the tabs at the mouse-bites and file the nubs. The boards are located by their holes,
  not their edges; keep nubs off the tab's mating edge at J9.

## 6. Not established; for the review and the pre-mortem

- The independent layout review and the bring-up pre-mortem (project rule) have not run.
- JLC's placement preview has not been seen, and the bottom-side convention is verified only against its own model
  (`land_cpl` rebuild), not by JLC.
- J7 hand-soldering from the bottom side (§3 item 2).
- E1: the M3 screw at (−104, 60) now bears on a U-notch (U33); the enclosure must accept it (R44).
- E2 (OLED socket 8.5 mm against the 3.0 mm gap) is unchanged and still open with the enclosure.
- Global Sourcing terms were not re-read for this order; the PCB price and different-design fees are on the quote
  page only.
- Bench items: DECISIONS U32 item 3.
