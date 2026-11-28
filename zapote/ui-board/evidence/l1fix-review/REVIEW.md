<!-- Provenance: independent review and bring-up pre-mortem of L1-fix (fresh subagent), archived verbatim.
     Reviewed commit: 8c398a2cb (branch ui-board-layout). Report date: 2026-11-28. Archived: 2026-11-28.
     Paths in the text (dump.py, land.py, edge.py, rebuild/, gerb/, dl-nhd/, dl-jlc/, dl-bouni/, dl-sym/, clean_export.log) were the
     reviewer's scratch folder and are NOT committed; vendor PDFs excluded. Dispositions: DECISIONS.md U34 (L1-fix-2 rows). -->

# Independent review and bring-up pre-mortem: UI board + sensor tab panel, L1-fix (export at 8c398a2cb)

Reviewer: fresh subagent, files read cold, 2026-11-28. Nothing ordered, uploaded or contacted.
Scratch: this folder (`dump.py`, `land.py`, `edge.py`, `rebuild/` = full rebuild copy, `gerb/` = unpacked upload zip,
`dl-nhd/` Newhaven spec, `dl-jlc/` six EasyEDA records re-fetched, `dl-bouni/` the cited fabrication.py, `dl-sym/` KSC symbol).

## Verdict

**Ready for the owner's pre-order checks (JLC preview, the JLC questions), on one condition: decide M1 first.**
No B finding. The two L1 blockers are fixed in the files. M1 is an interface conflict between the new OLED stack
and the enclosure source this unit's own floorplan gate reads; one way of resolving it moves U2/C4/R29, which is copper.

## Findings

### M1. The new OLED stack does not fit the enclosure source the floorplan gate reads, and the gate passes anyway
- Evidence, this unit: `tools/floorplan.py:106` `FRONT_GAP_W = 5.0` puts the module PCB rear at w -9.0, its front at
  -8.0, glass front at -5.5, trimmed pin tips at w -6.5 nominal / -6.4 worst (`tip_after_trim_max` 7.6 above the board).
- Evidence, enclosure: `output/temper-manufacturing-r41/src/r33_world.py:174` (stacker from the board front to
  w -10.5) and `src/controls_r5.py:76-96,151` (identical in r43): module PCB rear at **w -10.5**; a 6061 carrier plate
  144 x 66 mm from w -6 to -3 with a 102 x 32 window; four integral M2 bosses Ø6.4 from w -9.5 to -6.0 at the
  module's holes, screws from the rear.
- Consequences if the carrier stays as modelled:
  - the module PCB front (w -8.0) sits 1.5 mm inside the four bosses;
  - the spacer screws use the same four holes as the boss screws;
  - the header row (v 83.5) is under carrier plate (the window ends at v 80): trimmed tips are 0.4 to 0.5 mm from an
    aluminium face (pin 2 is 3V3), and untrimmed tips reach 0.5 mm into it. The owner's rule is met against the glass
    only.
- Why the gate passes: with the source present, `floorplan.py` still gives 52/52 (I ran it). Line 297 only asserts the
  source says -10.5, and `stacker_matches_source` compares plan coordinates. Nothing compares the unit's w stack with
  the source's, and the 11 mm "gap" ignores the carrier.
- Cause: U2 (TMP122), C4 and R29 sit under the module centre, and the drawing's 2.5 mm rear envelope is taken
  everywhere; at the enclosure's 3.5 mm the worst-case clearance to U2 is negative.
- U34 says "the fascia needs no OLED bosses", but ORDER §6 carries no enclosure item for it.
- Not checked: what the R44 owned-controls enclosure does with the carrier (`output/temper-owned-controls/`).
- Fix (owner decision before paying): either (a) record an enclosure requirement: OLED PCB rear at w -9.0, no bosses
  or 2.0 mm ones, insulated or relieved carrier over the header row, and add a w comparison to the gate; or (b) keep
  w -10.5 with 3.5 mm spacers, which needs the real module's rear height over U2 measured, or U2/C4/R29 moved.

### M2. `clean_export_check.sh` reports success while verify and mutate crash (review m2 is not fixed)
- Evidence: `tools/verify_ui.py:237,244,270,271` read four controller files (`frozen/default.net`,
  `tools/verify_controller.py`, `DECISIONS.md`, `ENCLOSURE-HANDOFF.md`). The export and the script carry only
  `DECISIONS.md`. In the export both tools stop with FileNotFoundError.
- I ran `sh layout/clean_export_check.sh 8c398a2cb`: two tracebacks, then "CLEAN EXPORT: every generated file equals
  the commit", exit 0 (`clean_export.log`). The `| tail -1` hides the exit status, and the stale `verify.json` and
  `mutations.json` compare equal to themselves.
- Consequence: no effect on the board. README and U34 claim a reproducibility that does not hold, and a gate passes
  after a crash.
- Fix: export all four files, `set -o pipefail` or test the exit codes, delete the two JSONs before the run.
- With the three files added from git at 8c398a2cb: verify 197/197, mutate 42/42 (`mutations.json` byte-identical).
  The 198th check needs a git checkout.

### m findings
- **m1. OLED support parts were left behind by the J3 turn.** C6 (22 uF) and C7 are at kx 69 to 73; J3.2 (VDD) is now
  at kx 112.59: 43 mm. R19/C12/D2 are at kx 105 to 110; J3.16 (RES#) is at kx 77.03 (OLED_RES_N 16.4 -> 41.3 mm,
  1 via). In L1 both groups sat at their pins. Tolerable with solid planes; the module's own capacitors were not
  checked. Swapping the two groups would restore it; that is a copper change and needs its own check.
- **m2. Correction or trade, per change.** J3 turn and J7 drill: corrections. J8 to the front: a correction of a known
  failure class (natural lay reversed), +1 via on CS_TMAG_N; it moves the harness into the front gap, which this unit
  does not model. **R30/R31: an optional addition** (the pre-mortem said harmless today, "at the next change"); no
  variant measures the pass without them, so their copper cost is not separated. Owner to accept. U34's net list
  omits V3V3 (same 35 vias and length, positions changed). Tab copper is identical to L1. All U34 per-net numbers
  reproduce.
- **m3. The module is soldered and trimmed before any display test** (ORDER §5 step 8). Add before step 8.2: with
  firmware running, check RES# release and activity on J3 pins 4, 7, 8 and 17. Do the power test (8.6) before the
  trim (8.5).
- **m4. SH harness "about 150 mm"** against about 32 mm mouth to mouth (J8 mouth kx 184.9, v 73.5 to 82.5; J9 mouth
  kx 205.1, v 48.5 to 57.5, same frame). About 115 mm of slack beside the Hall sensor in a 7.6 mm deep gap. A 50 mm
  jumper suits the modelled positions; the enclosure was not checked.
- **m5. `inputs/firmware/ui_board_map.h` is the 780eaab89 copy.** The header at e61d1244a differs (IODIR 0x3F with GP7
  an output, OLAT idle 0x80, 5 MHz expander clock). Bits 0, 1, 2, 6, 7 are the same. The verifier's firmware check
  compares with the old object.
- **m6. ORDER does not tell JLC which end of J3 goes into the board.** The 3 mm tail must be soldered and the 6 mm
  pins must stand on the top side; inverted, the pins do not reach through the module. One line in the THT note.
- **m7. README says only `controller/DECISIONS.md` is needed** and ORDER says 198/198; see M2.
- **m8. Silk still reads "TEMPER UI L1"** on both boards and the rail; cosmetic.

## Earlier findings against my verification

| Finding | U34 says | Verified |
|---|---|---|
| Review B1 / PM B1: J3 mirrored | Fixed | **Fixed.** Spec rev 7 fetched (sha256 2eb32ce4... as cited); front view: 20 at left 20.47 mm from the edge, 1 (square) at right, row 2.50 below the top. Board: J3 pad 1 square, GND, at kx 115.13 = u -10.87, pad 20 at u -59.13, v 83.5. Nets pin by pin equal the serial table (2 V3V3, 4 D/C, 7 SCK, 8 MOSI, 16 RES#, 17 CS#; 1, 5, 6, 10-14, 19, 20 GND; 3, 9, 15, 18 open) |
| Review B2: maze router | Accepted | Owner ruling; not a finding |
| Review M1 / PM M3: stack, E2 | Fixed / closed | Male header C42431804 is in BOM, CPL and land (pads land at 0.000 mm; holes 1.0 ours, 1.05 JLC). Stack arithmetic is self-consistent. **New M1** against the enclosure |
| Review M2 / PM m11: tab 0.68 | Fixed | Definition and tolerance stack are in the gate; tab copper unchanged; arithmetic agrees |
| Review M3: THT both faces | Open [owner] | Fallback text is gone; the JLC question is in ORDER §3. Still open |
| Review M4 / PM M2: J9 85 C | Fixed + bench | Owner ruling (80 C). The U29 numbers were not re-derived |
| PM M1: firmware GP3/GP4, IODIR | Open [firmware] | Still open. UI firmware files are unchanged between 69e59ed50 and e61d1244a (`ui_esp32.c:211` quadrature on GP3/GP4; no TMAG or TMP122 driver) |
| Review m1: J3 rotation text | Fixed | ORDER 180 = CPL row `J3,...,Top,180` |
| Review m2: unit export | Fixed | **Not fixed** (M2) |
| Review m3: ORDER items | Fixed | Present: Tg, panel by customer, flying probe, confirm placement, Global Sourcing |
| Review m4: 236 x 95 | Fixed | Edge.Cuts 236.1 x 95.1 incl. line width |
| Review m5: bottom convention | Accepted | The cited fabrication.py fetched (sha 66c64aa4...): `(180 - rot)` then `+ correction`, as used. Preview still decides |
| Review m6: H7.7 model | Open | Unchanged |
| Review m7 / PM m4: U6 far | Accepted | Unchanged |
| Review m8: copper at bites | Accepted | Unchanged: V5_UI track 0.30 mm from a bite hole wall, 0.80 mm from the edge |
| Review m9: no designators | Fixed | 53 on silk; DRC 0 warnings on ui and tab |
| Review m10: J7 drill | Fixed | 12 pads at 1.0 mm, pad 1.70 x 1.95; PTH file T2 1.000 x 32 |
| Review m11-m15 | Accepted / open | Unchanged |
| PM m1: bench fixture | Fixed | In ORDER §5 |
| PM m2: SCK/MOSI pull-downs | Done | R30, R31 100 k to GND on J7_SCK, J7_MOSI in netlist, board, BOM, CPL |
| PM m3, m5, m6, m12 | Accepted | Unchanged |
| PM m7: reversed SH cable | Fixed | J8 on F.Cu, mouth +u; J9 on the tab's B.Cu, mouth -u; pad 1 is the lower-v end on both, so a straight lay joins like nets. "Housings on opposite sides, n to n" is the right cable |
| PM m8: XH jumper | Documented | Both J7 are the same part with net n on pin n (controller frozen net read) |
| PM m9: buzzer at 3.3 V | Open | Unchanged |
| PM m10: KSC223G pairing | Open | Extra evidence: JLC's symbol for C2798957 joins pins 3-4 and 1-2, the rows the design uses. The C&K drawing was not obtained (site returned HTML) |

## Re-run and whether it matched

| Check | Result |
|---|---|
| `layout/make.py` in a copy | exit 0, 10/10 gates; `diff -rq` against the export: no file differs (only new `.kicad_prl`) |
| Hashes in ORDER and manifest | all match (zip, BOM, CPL, panel, ui, tab, netlist) |
| KiCad 10.0.4 DRC, parity, all severities | ui 0 / 0 / 0, tab 0 / 0 / 0, panel 0 errors, 144 `hole_to_hole` warnings (bites) |
| `verify_ui`, `mutate_ui` | crash in the export as given; 197/197 and 42/42 with three controller files added (M2) |
| `floorplan.py` | 52/52, `floorplan.json` identical; also 52/52 with the enclosure source present (M1) |
| `freeze.py --check` | frozen fresh |
| Netlist against boards (own parser) | 38 nets, 202 nodes: ui + tab pads equal the frozen netlist |
| Land, pad size and CPL (own script, all 59 rows) | every JLC pad lands on our pad of the same number; worst 0.22 mm (J7, JLC draws 2.54 pitch); no pad-count or package mismatch. Six records re-fetched: identical to the committed ones |
| THT bodies | JLC's body outlines placed from the CPL agree with ours: J7 long side and pin-1 mark, J8 and J9 mouths |
| Panel against boards | panel pads, tracks and vias equal ui + 2 x tab exactly; 4 tooling holes 2.0 mm, 3 fiducials 1.0 mm per rail per side at 3.85 mm, 162 bite holes |
| Gerbers | zip equals `fab/gerbers`; 4 copper, masks, paste, silk, profile; PTH 171 x 0.3 + 32 x 1.0; paste flashes equal SMD pads (67 top, 145 bottom); gerbv renders read: planes solid, J3 and J7 square pads at the right |
| L1 against L1-fix copper | 11 nets changed, 17 unchanged, tab identical; U34's per-net figures reproduce |
| Firmware against netlist | J7 map equal on both boards; GPIO 40/41/44/45/47/48; no pull on D/C on the UI board; R30/R31 against 100 ohm drive: no conflict; GPIO40/41 are not straps |

## Not checked
- JLC's placement preview, quote page, live stock, Global Sourcing terms, and whether JLC solders J7 from the bottom.
- The bottom-side CPL convention beyond the cited tool and the unit's own model.
- ESP32-S3 reset-state pulls on GPIO40/41 (a weak pull-up there would only weaken R30/R31 during reset).
- The R44 enclosure; J8 and the harness against real fascia parts; the J7 jumper lay.
- The C&K drawing (pairing, height, force); the buzzer at 3.3 V; a JXTCONN drawing for the header (JLC attributes only).
- Diode, FET and IC pad functions against datasheets (the earlier review did this from EasyEDA symbols; I re-did only the switch).
- U29 thermal numbers, `ui_calcs.py` values, eddy heating, ESD. No firmware build. Nothing on a bench.
