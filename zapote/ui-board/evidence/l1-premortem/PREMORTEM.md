<!-- Provenance: Bring-up pre-mortem (fresh subagent), archived verbatim by the L1-fix pass.
     Reviewed commit: ae2dbb97a (branch ui-board-layout). Report date: 2026-11-28. Archived: 2026-11-28.
     Paths in the text (scripts, rebuild/, gerb/, pdf/, ds-nhd/) were the reviewer's scratch folder and are NOT committed;
     the vendor PDFs are excluded on purpose (NHD-3.12-25664UCW2 rev 7: https://newhavendisplay.com/content/specs/NHD-3.12-25664UCW2.pdf,
     sha256 2eb32ce412587b613711633cc3f80f8038df817df87e11e6c517b9554acc2128). Dispositions: DECISIONS.md U34. -->

# UI board + sensor tab L1: bring-up pre-mortem (export at ae2dbb97a, 2026-11-28)

Verdict: **not orderable as is.** One B finding (OLED socket J3 is pin-reversed against the Newhaven module).
Inputs read cold: `frozen/default.net`, `elec/src/*.ato`, `pcb/ui.kicad_pcb`, `pcb/tab.kicad_pcb`, `fab/*.csv`,
`layout/*.py`, `tools/floorplan.py`, DECISIONS/ORDER, firmware `fw-unified` 69e59ed50
(`main/platform/ui_esp32.c`, `ui_board_map.h`, `components/hal/...`), controller `controller.ato` + frozen net + JLC BOM.
Own checks (scripts in this folder): `dump.py` (pads/nets from both boards), `chk.py` (PCB pads vs frozen netlist:
198/198 nodes equal), `trk.py` (track length per net), KiCad DRC re-run (ui, tab: 0 violations, 0 unconnected, 0 parity).
Newhaven spec rev 7 fetched and rendered: `ds-nhd/nhd.pdf`, `ds-nhd/p-04.png`.

## Findings

### B1. J3 is mirrored against the OLED module: pin 1 is on the wrong end
- Newhaven NHD-3.12-25664UCW2 spec rev 7 (08/25/2024) p.3 mechanical drawing, **front (display) view: pin 20 is at the
  left, pin 1 (square pad) at the right**; row 2.50 mm below the top PCB edge, pin 20 at 20.47 mm from the left edge,
  P2.54 x 19 = 48.26. The rear view shows the square pad at the left.
- The design assumes the opposite: `layout/world.py:145` "module pin 1 at the left, seen from the front",
  `tools/floorplan.py:423` "pin 1 left [assumed]", DECISIONS U12 "assumed at the left (to confirm)", ORDER §3.2
  "Pin 1 (square pad) at the left seen from the front".
- Board: J3 is on the front face (F.Cu), pad 1 at KiCad x 66.87 = u -59.13 (left from the front), pad 20 at u -10.87.
  The module's pin 1 lands at u -35 + 24.13 = -10.87, i.e. on socket pin 20. Module pin k meets socket pin 21-k.
- What the module then sees: VSS(1)->GND ok; **VDD(2)->GND (socket 19)**; **BS1(19)->V3V3 (socket 2)**; /RES(16)->GND;
  /CS(17)->J7_DC; D/C(4)->CS_OLED#; SCLK(7), SDIN(8)->GND; D6, D7->MOSI, SCK. The display is dead, and 3.3 V sits on
  BS1 of a module whose VDD is grounded (current through the SSD1322 input protection: possible module damage; the
  current is not checked, the module schematic is not public).
- Vertical position (v 83.5) and span agree with the drawing; only the direction is wrong. The floorplan gate cannot
  catch it because it encodes the assumption.
- **Fix:** turn J3 end for end (pin 1 at u -10.87 / KiCad x 115.13), re-route, re-freeze; replace the assumption in
  `world.py`/`floorplan.py` with the drawing's numbers and add a check "J3 pad 1 u > OLED centre u".
- Also from the same drawing: the module ships with **20 plated holes, no header** ("Recommended Pin Header: 1x20").
  A 1x20 pin header must be bought and soldered to the module's rear; not on any BOM here.

### M1. Controller firmware 69e59ed50 does not implement this board's sensor side (knob dead, no derate sensor)
- `ui_board_map.h:35-37` still defines GP3/GP4/GP5 as ENC_A/ENC_B/ENC_SW; `ui_esp32.c:211` feeds GP3/GP4 to a
  quadrature decoder. On this board GP3 = TMAG select (R26 pull-up) and GP4 = TMAG ALERT (R25 pull-up): both read
  constant 1, so TEMP_UP/TEMP_DOWN never occur.
- `UI_EXP_IODIR` = 0x3F and `UI_EXP_OLAT_IDLE` = 0x80 (GP3 stays an input); DECISIONS U21 requires IODIR 0x37 and OLAT
  bits 3 and 7 high. No TMAG5170 code and no TMP122 code exist anywhere in `main/` or `components/`
  (grep: only comments). No `cs_ena_posttrans` on the expander device (`ui_esp32.c:281`); no CS-less SPI device.
- Consequence: with this firmware the board boots, reads the three buttons, drives the buzzer and (after B1) the OLED;
  the knob, removal/push detection and the FW-UI-1 temperature derate do nothing. Safe (GP3/GP7 never go low, so the
  qualification gates are never exercised), but a unit "works" without a setpoint control.
- **Fix (firmware, before bring-up step 6 below):** U21 as written; delete the quadrature path; IODIR 0x37 read-back.

### M2. Sensor-tab connector and harness are 85 C parts on a tab the design itself predicts at 119 C
- J9 = SM10B-SRSS-TB, JLC record `detail_C160409`: operating -25..+85 C. DECISIONS U29: "tab at 119 C and a die at
  120 C" (fascia 150 C case). SHR-10V-S housings and ordinary AWG28-30 wire are in the same class.
- Works on the bench, then fails hot (contact relaxation, housing creep, intermittent SPI/CRC -> inhibit).
- **Fix:** either re-run the tab thermal number with the measured fascia temperature (owner: body ~60-80 C) and record
  that J9 is inside 85 C, or replace J9 by soldered leads / a 125 C connector. Until then bench only.

### M3. OLED stack does not fit the 11 mm front gap (E2 is larger than recorded)
- UI front face w -14, fascia rear w -3: 11.0 mm. Socket 8.5 mm (C2905423) + pin-header insulator 2.54 mm = 11.0 mm to
  the module's rear face; module PCB 1.0 + display 2.5 (drawing: 6.0 max overall, 2.5 rear) -> display front 14.5 mm
  above the board, 3.5 mm past the fascia rear. E2 records only "8.5 against 3.0".
- JLC would solder in a socket that has to come out again. **Fix:** decide the stack with the enclosure first; for the
  first order consider leaving J3 unpopulated (hand-fit the chosen part) since B1 forces a J3 change anyway.

### m findings
- **m1. Bench step "UI board alone" leaves CS_EXP#, CS_OLED#, SCK, MOSI, D/C floating.** The UI board has no pull on
  any J7 signal (by design, U2); the 10 k pull-ups are on the controller (R119, R120). ORDER §5 step 2 powers the board
  alone and expects "< 45 mA, buzzer silent": with floating CS/SCK the MCP23S08 can take garbage. Use a fixture that
  ties J7.9 and J7.12 to 3V3 through 10 k and J7.4, J7.6, J7.10 to GND through 10 k.
- **m2. SCK and MOSI float whenever the ESP32 is in reset/boot/download** (GPIO40/41 high-Z, no pull on either board).
  CS high makes it harmless today; with the U21 firmware a reset while GP3 is low leaves the TMAG selected with a
  floating clock (CRC protects writes). Add 100 k pull-downs on SCK/MOSI (either board) at the next change.
- **m3. Expander is not reset when the ESP32 resets** (R18 ties RESET# high, no line on J7): a buzzer that was on stays
  on until `exp_configure()` rewrites OLAT; in a boot loop it sounds continuously. Firmware already rewrites OLAT first.
- **m4. STOP button clamp is far away:** U6 at (71.05, 95.96); SW2 at (131, 90); BTN_STOP_RAW is 76.2 mm of 0.2 mm
  track with 3 vias (`trk.py`); START/BACK 32 mm. DECISIONS U27 says "SRV05-4 channel at the switch". The 1 k series
  (R2, at the switch) limits what reaches GP1; not a dead-board cause. Put a clamp at SW2 at the next layout.
- **m5. U1 decoupling:** C3 (133.2, 57.6) is at pin 9 (VSS); VDD pin 18 is at (138.6, 71.1), 14 mm away. Planes make
  this tolerable; move C3 to pin 18.
- **m6. TMAG5170 supply:** one 100 nF (C16) at the end of a 150 mm, single-wire V3V3 harness. Add 1 uF on the tab.
- **m7. Reversed ready-made SH cable (pin 1 to pin 10):** tab V3V3 would be fed from the CS_TMAG# gate output, SCK and
  MOSI tied to the tab's ground net: the whole UI SPI bus dies while the tab is plugged. Not destructive on paper.
  J8 pin 1 is at the top (v 82.5) and J9 pin 1 at the bottom (v 48.5) with mouths facing: a flat cable laid straight is
  the reversed kind; the 1:1 cable needs a half twist. Buzz it (ORDER §5 already says so).
- **m8. Reversed XH jumper (1 to 12)** puts controller 3V3 (pin 2) on UI GND (pin 11): a hard short of the
  controller's 3V3. XH is keyed; the risk is a hand-made jumper or J7 soldered turned (ORDER §3.2 covers the preview).
- **m9. Buzzer at 3.3 V is unverified:** 5 V-rated part; "2-12 V" is the LCSC listing only (`detail_C530415`); the
  spec sheet could not be fetched by me either. Polarity rests on JLC's footprint silk (pad 1 = +). Bench item.
- **m10. KSC223G force:** JLC listing says 1.6 N (`detail_C2798957`), DECISIONS U27 says 2.25 N +/- 0.55. Datasheet
  not obtained by me (three URLs). Pad pairing (rows are terminals) also rests on the catalogue page only; if it were
  wrong all three buttons read permanently pressed (STOP held: never heats).
- **m11. Tab front-face heights:** U8 1.10 mm max, C16 0.8 nominal / 0.9 max. If the owner's 0.68 mm is a *part height*
  limit, both exceed it; if it is the *clearance* to the fascia rear (1.78 mm gap), U8 has 0.68 and C16 0.88-0.98.
  The requirement text is not in the export: not resolved.
- **m12. Eddy heating of the tab's two solid planes** in the bare no-pan 60 kHz case (158 uT peak, normal incidence,
  0.5 oz, resistance-limited disc formula, a = 16 mm): ~0.05 W per plane, order 0.1-0.3 W for the tab. Upper-bound
  estimate only (inductance limiting ignored); it adds a few K to a tab with 5 K of margin in U29. Not simulated.

## Firmware vs netlist, pin by pin
| Signal | ESP32-S3 | Controller path | J7 | UI path | Lands on | Result |
|---|---|---|---|---|---|---|
| SCK | GPIO40 (`controller_pins.h:85`) | R113 100R, U38.1 | 4 | U4.1 | U1.1 SCK, U2.4, J3.7 SCLK, J8.3 -> J9.3 -> U8.1 | ok (J3: see B1) |
| MOSI | GPIO41 | R114 100R, U38.3 | 6 | U4.3 | U1.2 SI, J3.8 SDIN, J8.5 -> J9.5 -> U8.2 | ok (B1) |
| MISO | GPIO44/RXD0, internal pull-up | R115 100R, U38.4 | 7 | U4.4, R20 100R | U1.3 SO, U2.6 SO/I, J8.7 -> J9.7 -> R28 390R -> U8.3 | ok |
| CS_OLED# | GPIO47, R119 10k up | R116 100R, U38.6 | 9 | U4.6 | J3.17 /CS, U9.2 | ok (B1) |
| D/C | GPIO45 strap, R110 100k down | R118 100R, U39.1 | 10 | U5.1 | J3.4 D/C, no pull on UI | ok (B1) |
| CS_EXP# | GPIO48, R120 10k up | R117 100R, U39.3 | 12 | U5.3 | U1.7 CS, U9.1 | ok |
| 3V3 / GND / 5V | | | 2 / 3,5,8,11 / 1 | | planes; V5_UI ends in C11 + R23 only | ok |
| GP0/1/2 | bits 0/1/2 active low | | | R1/R2/R3 1k, R4/R5/R6 10k | SW1 (u -35) / SW2 (u 5) / SW3 (u -75) to GND | ok |
| GP6 buzzer | bit 6 high = on, OLAT before IODIR | | | R21, R22 100k down | Q1 gate; BZ1 + to V3V3, D1 K to V3V3 | ok |
| GP7 | output, held high | | | R17, U10.5 | CS_TMP# never asserted | ok, unused (M1) |
| GP3, GP4 | **read as encoder A/B** | | | R26, R25 | TMAG select / ALERT | **mismatch (M1)** |
- Both J7s are the same part and footprint with net n on pin n (controller frozen net and ato agree; resistor values
  confirmed from the controller JLC BOM, because the controller netlist's `part` field is a placeholder). Harness 1:1.
- J8 pin n = J9 pin n in the netlist; PCB pads agree (chk.py).
- SPI: mode 0 for all (`UI_SPI_MODE 0`); OLED 8 MHz (SSD1322 cycle >= 100 ns), expander 5 MHz (MCP23S08 10 MHz).
  CS polarity active low at both hardware selects. MCP23S08 opcode 0x40/0x41 with A1 = A0 = GND (U1.4, U1.5); registers
  IODIR 0x00, IPOL 0x01, IOCON 0x05, GPPU 0x06, GPIO 0x09, OLAT 0x0A correct. SSD1322 window 0x1C..0x5B, rows 0..0x3F,
  init = Newhaven example. No device ID is read by firmware (presence = IODIR/GPPU/OLAT read-back).
- U20 truth table: re-derived by hand from the netlist (U9 A/B = CS_EXP#/CS_OLED#, U10 1A/1B/1Y = GP3/BUSY/CS_TMAG#,
  2A/2B/2Y = GP7/BUSY/CS_TMP#): as documented. U23 register words 0x422C / 0x01EA decode as stated (from memory of
  SBASAF4, not re-read).
- Power-up/reset states: GP3, GP7 inputs pulled high (R26, R17) -> both sensors deselected; R24, R29 back them up;
  buzzer gate low (R22); OLED RES# RC 10k/1uF (about 16 ms to 0.8 VDD), firmware waits 30 ms; GPIO45 strap sees only
  CMOS inputs and one SRV05 channel on the UI side (leakage not measured). Nothing fights a pull. Floating: m1, m2.

## Assembly checks
- Netlist polarity: D1 K=V3V3 A=BUZ_N; D2 K=V3V3 A=OLED_RES_N; Q1 G/S/D = 1/2/3; BZ1 pad 1 = V3V3. Correct.
- CPL: recomputed U8 by hand from JLC's pad record (pin 1 at (-0.975, +2.2), 270 deg -> our pin 1 upper left): agrees.
  D1 (top, KiCad -90 -> 270) and D2 (bottom, 0 -> 180) follow the stated rule. I did not independently re-derive all 57
  rows; the `land_cpl` method (JLC pads by number onto ours) is sound in itself but its bottom-side convention is
  only self-consistent. JLC's preview remains the check, especially the 40 bottom rows and J7.
- Hall element: U8 at (235.73, 62.96) rot 0 top -> element at tab (110.00, 53.00) with the offsets the design cites.
- THT: J7 body on the rear, joints on the front at v 50, u 32..60, clear of OLED and switches. J3 joints on the rear,
  nearest SMD 3.9 mm (C6, C7, C12, R19).

## Field / ESD (assessment, not measurement)
- ESD: no chassis net; clamps return to In2 GND then through four harness ground wires to the controller. The UI side
  has no series resistance on SCK/MOSI/CS/D-C into U1, U2, U9, J3. Depends entirely on the enclosure bonding the caps
  and knob to the fascia (U26). Not quantified.
- 60 kHz: harness loop pick-up per U26 (18 mV for 3 cm2) is harmless to logic; m12 for heating.
- Steel keep-out: nothing ferromagnetic of size on the tab inside 20 mm; C16's nickel barrier at 5.3 mm scales to
  ~0.003 deg from the design's own dipole bound. HASL choice is right. SOT-23-6 U7 lead frame (possibly alloy 42) at
  21.7 mm: negligible by the same scaling.

## Bring-up checklist (after B1 is fixed)
Equipment: bench supply 3.3 V with current limit and mA readout; DMM; 100 MHz scope with 2 probes; logic analyser
(6 ch, >= 50 MS/s); the controller (or an ESP32-S3 devkit on GPIO 40/41/44/45/47/48) with USB-Serial-JTAG console;
J7 fixture: 12-way XH pigtail with 10 k from pins 9 and 12 to pin 2 and 10 k from pins 4, 6, 10 to GND; 12-way XH
1:1 jumper; 10-way SH 1:1 cable; a diametral magnet on a 5 mm spacer; hot-air or chamber for the hot check;
1x20 pin header soldered to the OLED module.
1. Unpowered. V3V3-GND and V5_UI-GND resistance on the UI board (expect > 1 kohm; V5_UI 10 kohm) and each tab
   (> 10 kohm). D1, D2 diode test (0.5-0.7 V with red on BUZ_N / OLED_RES_N). Each switch: open, < 1 ohm pressed,
   SWn row-1 pad to GND. Buzz both cables pin 1 to pin 1; J7.2 not shorted to J7.3/5/8/11.
2. UI board alone on the fixture, 3.3 V at J7.2, limit 50 mA, no OLED, no tab. Expect < 5 mA (MCP23S08 idle,
   TMP122 50 uA, pull-ups idle; the 45 mA figure is with the buzzer). Buzzer silent. BUZ_GATE 0 V. EXP_RESET 3.3 V.
   OLED_RES_N rises to 3.3 V in about 16 ms (scope, 10 k / 1 uF). GP3, GP7, CS_TMP#, CS_TMAG# (J8.1) = 3.3 V;
   BUS_BUSY = 0 V. Pull J7.12 low: BUS_BUSY 3.3 V. J7.1 with 5 V applied: 0.5 mA.
3. Connect the controller (limit 150 mA). Console: "UI board present". Logic analyser: OLAT=0x80 written before
   IODIR; IODIR reads 0x3F (0x37 with the U21 firmware), polled every 1 ms at 5 MHz. Scope MISO at the controller
   end: clean before the sampling edge.
4. Buttons: GPIO register bit 0/1/2 low for SW1/SW2/SW3; raw node 0 V pressed. Unplug J7: STOP reported > 100 ms.
5. Buzzer: OLAT bit 6: sound; supply +20..30 mA; BUZ_N swings 0 to 3.3 V + one diode; listen at 3.0 V too.
6. (U21 firmware) TMP122: GP7 low, 16 clocks, no hardware CS: plausible room temperature; CS_TMP# low only while
   both hardware selects are high. Check no CS_TMP#/CS_TMAG# pulse appears during expander or OLED frames.
7. Tab on the SH cable: tab V3V3 = 3.3 V, supply +3.4 mA when the TMAG is active. TMAG5170 32-bit frame: CRC good,
   read TEST_CONFIG (version) and write/read back SENSOR_CONFIG 0x01EA. Magnet 5 mm above U8: |B| near 50 mT, X/Y
   rotate with the magnet, Z small. MISO eye at 1 and 2.5 MHz. Buzzer on/off must not change the reading.
8. OLED last: limit 500 mA. Before plugging, meter the socket: module pin 2 position = 3.3 V, pin 1 = GND,
   pins 19, 20 = GND. Expect a frame; current to 340 mA at all-on. D/C (GPIO45) still boots the ESP32 (power-cycle
   three times with the OLED fitted).
9. Hot: tab and UI board at their design temperatures; TMAG CRC/frame errors and J9 contact (M2).
10. With the coil running (31-60 kHz, pan and no pan): TMAG noise, SPI errors, UI-lost events.

## Not checked
- TMP122, TMAG5170, MCP23S08, SRV05-4, AO3400A, LVC pinouts and timing: compared with my memory of the datasheets;
  the PDFs were not re-fetched. Only the Newhaven spec was read (rev 7).
- KSC223G drawing (height 3.5 mm, pad pairing, force, bounce) and the buzzer spec sheet: could not be fetched.
- JLC's real placement preview; whether JLC hand-solders J7 from the bottom; all 57 CPL rows independently.
- Tact actuator height against fascia/cap datums, rear-face heights: the enclosure datums are not in the export.
- Controller 3V3 regulator start-up into the UI's ~54 uF + OLED, and the 340 mA step at display-on.
- ESD currents, eddy heating and stray-field numbers: estimates above, nothing simulated or measured.
- No firmware build was run. The UI main board's exposure to the coil field. Panel/mouse-bite mechanics.
