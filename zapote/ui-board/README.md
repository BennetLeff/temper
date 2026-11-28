# Fascia UI board (schematic capture), revision 2: owned controls

The UI board of the induction cooktop: one PCB parallel to the fascia, 170 x 81 x 1.6 mm, plus a small separate **sensor tab** behind the fascia at the knob axis. Revision 2 (2026-10-12) follows the owner's decision: the Grayhill encoder and the APEM buttons are gone; the controls are PCB tact switches under owned metal caps and a removable magnetic knob read through the 3 mm 5052 fascia by a TMAG5170 3D Hall sensor. It carries
- the Newhaven NHD-3.12-25664UCW2 OLED, soldered by the owner onto a JLC-fitted 1 x 20 male header J3 (owner 2026-11-28, DECISIONS U34; it makes its own 12 V panel supply from 3V3: DECISIONS U3);
- three C&K KSC223G LFG tact switches (START, STOP, BACK/RESET; U27);
- the TMAG5170A1QDGKR on the sensor tab, with a 10-way harness (U23, U26);
- a **CS qualification** (one NAND and two OR gates) so that the sensor's and the TMP122's selects are honoured only while the expander and the OLED are idle (U20-U22);
- an MCP23S08 SPI expander (buttons, sensor select and ALERT, buzzer, TMP122 select), a TMP122 temperature sensor and a self-oscillating 85 C buzzer (U28);
- one 12-way JST XH jumper (J7, 120 mm) to controller J7 (`../controller`, DECISIONS C26), **pin map unchanged**.

**Status:** schematic source, frozen netlist, BOM with LCSC numbers (100 % JLC-assembled; the tact through JLC Global Sourcing), calcs, an automated verifier with mutation tests, a mechanical floorplan against enclosure R41, a reply to the owned-controls requirements ([REPLY-TO-OWNED-CONTROLS.md](REPLY-TO-OWNED-CONTROLS.md)) and **layout L1 (2026-11-28): the UI board and the sensor tab, 4 layers, routed, on one 236 x 95 mm JLC panel, every layout gate passing** (DECISIONS U33, order package [ORDER.md](ORDER.md)). **L1 was reviewed and pre-mortemed at ae2dbb97a (both: not orderable); L1-fix (8c398a2cb) was re-reviewed with no blocker (`evidence/l1fix-review/`); L1-fix-2 answers that review without a copper change, and the OLED carrier conflict with the enclosure is open item E6 (DECISIONS U34).** Not ordered, not fabricated, no physical test. The reports are archived in `evidence/l1-review/` and `evidence/l1-premortem/`. Open items are U32 in [DECISIONS.md](DECISIONS.md).

## Results (2026-10-12, revision 2)

| | |
|---|---|
| Verification | **200 / 200 checks pass** (`evidence/verify.json`; also in the clean export) |
| Mutation tests | **43 / 43 caught**, each fails the check that owns it (`evidence/mutations.json`) |
| Layout L1 | 4 layers JLC04161H-7628, HASL lead-free, tented vias; DRC 0 errors / 0 unconnected / 0 parity on ui, tab and panel; land + CPL 59/59; via-in-pad 0; floorplan 51/51 on the built boards; J3 pin 1 from the Newhaven drawing; J8-J9 harness lay; 0 DRC warnings on either board (`evidence/layout/gates.json`; DECISIONS U34) |
| CS qualification | `CS_dev# = GPx OR NAND(CS_EXP#, CS_OLED#)`: selected only for GPx = 0, CS_EXP# = 1, CS_OLED# = 1 (8-row table per device from the netlist); deselected at reset; MISO high-Z unless qualified-selected |
| Select / release timing | CS_dev# moves within 18.8 ns of CS_EXP#; margins 936 ns (tsu_cs 45 ns) and 31 ns before the first expander clock |
| Sensor | TMAG5170A1, +/-100 mT, 16x averaging, XYZ continuous, 200 Hz reads at 1 to 2.5 MHz (5 MHz margin 13 ns) |
| Stray-field angle error | at most 0.173 degree (bare, no pan, 60 kHz, unfiltered, hot magnet); 0.027 degree assembled; p-p jitter 0.35 to 0.45 degree in pan or assembled cases, **0.69 degree in the bare no-pan transient (over the 0.5 target)** |
| 3V3 (J7.2) | 385.3 mA at maxima: 340 OLED + 45.3 board; headroom 74.7 mA of the 120 mA non-OLED allocation |
| 5 V (J7.1) | 0.51 mA of 30 mA: unused |
| Buzzer | GSD9605YB-5V2800 (85 C) at (u, v) = (-95.0, 24.0); predicted body 69.9 to 83.9 C |
| Sensor datum | Hall centre (110.000, 53.000, w -4.00); tab front face w -4.78; steel keep-out R 25 |
| BOM | 22 lines, 53 placements per board set: 11 basic + 11 extended, all with LCSC codes (tact via JLC Global Sourcing); the panel adds a second tab: 59 placements |

## Layout of the unit

| Path | What |
|---|---|
| `elec/src/ui_board.ato` | Top module `UiBoard`: J7 and power, expander, TMP122, OLED header J3, tact switches, ESD, buzzer, CS qualification gates, sensor-tab harness and the tab's parts |
| `elec/src/ui_parts.ato` | Part definitions. Each docstring cites the datasheet table or page its pin numbers were checked against |
| `frozen/` | Reviewed build outputs (`default.net`, `default.csv`, `resolved-components.json`), unit path normalised to `UNIT`, plus `build-receipt.json` |
| `bom/ui-parts.json`, `bom/ui-parts.csv` | Every MPN with LCSC code, JLC library type, stock and price on 2026-10-12, role and datasheet basis; the CSV is in the JLCPCB BOM layout |
| `inputs/firmware/` | Read-only copy of `ui_board_map.h` at e61d1244a (fw-unified; refreshed 2026-11-28 from 780eaab89, U34), with its hash (its ENC_A/B/SW bits are repurposed here) |
| `tools/ui_calcs.py` | Every numeric claim: power, harness drop, pull-ups, buzzer drive and temperature, ESD, SPI timing, CS timing and sequence, magnet field, stray-field angle error, sensor configuration and schedule, sensor-tab temperature. Writes `evidence/ui_calcs.json` |
| `tools/verify_ui.py` | The verification, 200 checks in 16 sections. Writes `evidence/verify.json`. Reads four controller files (see below) |
| `tools/mutate_ui.py` | 43 mutation tests on the netlist, resolved export, BOM and firmware map. Writes `evidence/mutations.json`. Reads the same controller files |
| `tools/floorplan.py` | Board outline, holes, OLED, tact switches, J7 and J8, sensor tab, keep-outs, buzzer and Hall datums from the enclosure source, the OLED stack and its w comparison with the enclosure carrier (U34, E6); 53 checks; writes `evidence/floorplan.svg` and `.json` |
| `tools/make_bom.py` | Builds the BOM JSON and CSV from the netlist and a part table; `--refresh` re-reads JLC stock and price (read-only) |
| `tools/freeze.py`, `circuit_export.py`, `netlist.py` | Same as the controller unit's (build with pinned atopile 0.2.69, export, read the netlist) |
| `layout/` | Layout source: `world.py` (frame, stack-up, rules, placement), `router.py` (the grid router), `build.py`, `schematic.py` (parity sheets), `panel.py` (KiKit), `fab.py` (Gerbers, BOM, CPL), `landcpl.py` + `fetch_pro_pads.py` (JLC footprint records and the CPL method), `gates.py`, `make.py`, `plot.py`, `metrics.py` (per-net copper counts), `clean_export_check.sh`, `fetch_j3_candidates.py` (the J3 header search) |
| `pcb/`, `panel/`, `fab/` | Built boards (`ui`, `tab`) with their parity sheets and vendored footprints; the panel; the upload files with `manifest.json` |
| `evidence/layout/` | Gate results, DRC reports, route log, JLC footprint records (`jlc-pads/`) |
| `evidence/l1-review/`, `evidence/l1-premortem/` | The review and pre-mortem of ae2dbb97a, verbatim with a provenance header (PDFs not committed) |
| `evidence/l1-fix/` | Before/after copper metrics, the new gates run on the reviewed boards (they fail there), the variants that were tried and dropped, the J3 JLC reads |
| `ORDER.md` | Order package for the panel (not ordered) |
| `REPLY-TO-OWNED-CONTROLS.md` | The answers to the five items requested in `UI-BOARD-REQUIREMENTS.md` |

## Build, freeze, verify

From `zapote/ui-board`. Offline apart from `make_bom.py --refresh`; no Rust, no workspace build.

```sh
python3 tools/freeze.py            # ato build + export + normalise into frozen/ + receipt
python3 tools/freeze.py --check    # rebuild; fail if frozen/ is stale
python3 tools/ui_calcs.py          # evidence/ui_calcs.json
python3 tools/verify_ui.py         # evidence/verify.json; exit 1 on any failure
python3 tools/mutate_ui.py         # evidence/mutations.json; exit 1 if a defect is not caught
python3 tools/floorplan.py         # evidence/floorplan.svg
python3 tools/make_bom.py --refresh  # re-read JLC stock and price and rewrite bom/ (read-only query)
python3 layout/make.py             # layout: build + route + panel + fab + gates (KiCad 10, KiKit venv; about 2 min)
python3 layout/make.py --gates     # the layout gates only, on the committed pcb/, panel/ and fab/
bash layout/clean_export_check.sh  # git-export a commit (default HEAD), delete generated files, rebuild, verify, mutate; compare 20 files
```

**Dependency outside this unit:** `tools/verify_ui.py` and `tools/mutate_ui.py` read four controller files, the independent copies of the J7 pin map the J7 check compares: `zapote/controller/frozen/default.net`, `tools/verify_controller.py`, `DECISIONS.md` (C26 table) and `ENCLOSURE-HANDOFF.md`. They are read, never copied, so the pin map keeps one source; an export of this unit needs them beside it (`clean_export_check.sh` exports all four). One check (`gpmap.firmware_copy_equals_git_object`) needs the git repository: in a bare export it becomes data and verify gives 199/199; the script points `GIT_DIR` at the repository and gets 200/200, equal to the worktree. `tools/floorplan.py` also cross-checks the enclosure source `output/temper-manufacturing-r41` when it is present and skips it otherwise.

The raw build is `uv tool run --offline --from atopile==0.2.69 ato --non-interactive build elec/src/ui_board.ato:UiBoard`. It emits only atopile's "Implicit Declaration" deprecation warnings for `override_net_name`, the same as the controller.

## What the verifier checks

- **J7** pin map equal to four independent copies of the controller's (C26 table, ENCLOSURE-HANDOFF row, frozen netlist, `verify_controller.py`) and a literal, a GND beside every signal, SRV05-4 on every signal, MISO source termination, no pull on D/C or the chip selects.
- **GP map:** GP0 Start, GP1 Stop, GP2 Back, GP6 buzzer, GP7 TMP122 equal to the firmware header (the copy's hash and `git show`); GP3 the sensor select (only through the gate), GP4 ALERT, GP5 spare; the select not on a fixed GP.
- **CS qualification (`cs`):** the exhaustive 8-row truth table of each gated device and the 16-row MISO driver table, both evaluated from the netlist; both devices deselected at reset (the pull level on the GP net); CS# pull-ups; TMAG5170 pin map with TEST grounded; the 390 ohm SDO resistor against the 10 mA limit; the timing and sequence checks of the calcs.
- **Tact, removed, tab:** three Y31B13136FPLFG on GP0-GP2 with pull-up, series resistor and clamp; no Grayhill, APEM, comparator, J2, encoder net or 70 C buzzer anywhere (netlist and BOM); the J8-J9 harness pin map.
- **Buzzer:** default off at reset, low-side N-FET, flyback, current in the allocation, rating at least 1 K above the predicted worst body temperature.
- **Power:** budgets recomputed from the netlist (5 V at most 30 mA; 3V3 inside the controller allocation with at least 70 mA of headroom) and the calcs they come from.
- **ESD:** the buttons and the tab inputs are clamped; no chassis, PE or fascia net exists on the board (the discharge path is mechanical). **OLED:** pin map, unused jumper pins open, RC reset.
- **Decoupling:** each IC has its own 100 nF (`c_<name>` for `u_<name>`). **BOM:** every MPN has an LCSC code (no exception; Global Sourcing only where JLC stock is short, with a dated distributor read), stock and date recorded, CSV equal to JSON, designators equal to the netlist. **Floorplan** and **frozen freshness**.

## Mutation tests

Each mutation edits a copy of the netlist (or BOM, firmware map, resolved export) and must fail the named check, while the unmutated design passes everything. Carried over (swapped J7 pins, dropped pull-ups, inverted buzzer default, buzzer on 5 V, removed decoupling, swapped GP map, changed firmware map, missing LCSC, zero stock, pull-up on D/C, removed ESD channel, shorted MISO termination, grounded clamp Vcc, removed OLED reset capacitor, floating BS0). New: gate bypassed (sensor, TMP122), wrong gate polarity, either NAND input tied high, missing CS pull-up (sensor, TMP122), sensor select on the wrong GP, sensor selected at reset, TMP122 always selected (MISO contention), SDO resistor too small, TEST floating, harness pins swapped, the 70 C buzzer back, the APEM button or the encoder socket back, the wrong tact, a fascia net on ground, a tab clamp channel removed, missing gate decoupling, zero TMAG stock. The list and results are in `evidence/mutations.json`.

## Not verified here

Marked in DECISIONS and the calcs: the SRV05-4 clamp voltage, the AWG28 and XH contact resistances, the ESP32 GPIO-matrix input delay, the sensor noise values (read from a plot), the buzzer's sound pressure at 3.3 V and its rating (listing only), the KSC2 bounce time (the land and pairing are from the C&K catalogue, U27), the JST SH envelope, the 55 kHz stray field, the tab's temperature model, and the text of IEC 60335-1 and 60335-2-6 (not read; the STOP analysis is an engineering reading to confirm with the test lab).
