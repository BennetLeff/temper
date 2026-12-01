# Cross-board guard sheet and next-revision backlog (2026-12-01)

Input: a draft "PCB optimization specification" (external agent, 2026-12-01) covering the power stage, the
controller and the UI panel. This file keeps the part of it that holds against the committed evidence (what
must not regress) and replaces its optimization targets with a short backlog. It changes no board.

**Numbers live in the evidence files, not here.** This sheet names each gate, its floor and the file that
proves it. The draft copied measured values and three were already stale (L2/U2 to thermal-sense is 50.7 mm,
not 48.2; RUNAWAY_FAULT is 150.5 mm, not 148.9; the power board of record is `609c901d`, not `25596d8e`).
Read the value from the file named in the row.

## 1. Boards of record

Hashes are sha256 prefixes, computed 2026-12-01 from the files at the commits named. Nothing has been ordered.

| Board | Branch, commit | Board file and fab package | Status |
|---|---|---|---|
| Power stage s57 | `claude/native21-s55-unified` `f49d02b97` (pushed) | `validation-results/08-manufacturing-package/native-21/board-of-record-s57/section.kicad_pcb` `609c901d`; `native-21/fab/native-21-gerbers.zip` `d7840f3a` | 19/19 scorecard gates. `scorecard-native21s57.json` was computed on `25596d8e`; the silk fix (DECISIONS 92) changed no copper (same copper key) |
| Controller C53 | `controller-c51` `11e0c2351` (pushed) | `zapote/controller/pcb/controller.kicad_pcb` `5ed55782`; `fab/controller-gerbers.zip` `161b13fc`. Copper is the reviewed `3efed65c` (`evidence/convergence.json`); only 3D-model references differ | Orderable (owner, 2026-11-28), subject to the JLC preview checks in its ORDER.md §3 |
| UI panel L1-fix-2 | `ui-board-layout` `f02a4fb52` (pushed) | `zapote/ui-board/pcb/ui.kicad_pcb` `a2cb1b92`, `pcb/tab.kicad_pcb` `e9272bff`, `panel/panel.kicad_pcb` `929a3335`; `fab/ui-panel-gerbers.zip` `583e0bdd` | Every gate passes; its ORDER.md does not call the panel orderable (JLC's answer on THT from both faces, the preview checks, enclosure item E6) |
| Firmware | `fw/c51-s56-unified` `2a8d15a7b` (one commit ahead of origin: the bench "diag" console) | n/a | Rerun the host tests and `check_controller_pinmap.py --ato` after any controller netlist change |

`controller-routed.kicad_pcb` is a git-ignored build product (`5094e4f9` in the `ctrl-c51` worktree today);
it is not the board of record.

## 2. Rules for any change to these boards

1. **No gate regresses and no threshold moves.** The baseline already contains accepted deviations (§5). A
   change may not add one, widen one, or count a new finding under an existing waiver.
2. **After the review chain, a copper change must be better on every count, not a trade.** If it trades one
   margin for another it is a new revision and goes through the whole chain.
3. **A copper or footprint change reopens the review chain.** That means a fresh independent layout review on
   a frozen export, a bring-up pre-mortem including firmware against the netlist, the per-part land check
   against JLC's geometry (the CPL audit is not a land check), and a clean-checkout rebuild. The gates in §4
   are necessary and not sufficient.
4. **Boards are regenerated from their scripts.** Controller and UI: `layout/make.py`. Power: `chain.sh`. No
   hand edits to Gerbers or to a routed board outside the layout source.
5. **PERMIT stays a hardware function.** `PERMIT = latch Q AND RUN_EN` at U37 (controller DECISIONS C23,
   README "j4" and PERMIT notes). Firmware drives only `IL_RESET_N` and `RUN_EN` in that cone.
6. **One board and one hypothesis per branch**, with the metric named before the change and the same file
   read after it.

## 3. Cross-board contracts

| Contract | Requirement | Where it is proved |
|---|---|---|
| J4, power to controller | 16-way Micro-Fit 3.0, 1:1. Controller: right-angle 43045-1600; power board: vertical 43045-1612. Pad n is Molex circuit n on both | Controller README `j4` (35/35), ORDER.md §5.2 (closed), `layout-check.json` `j4` |
| J7, controller to UI | 12-way JST XH, B12B-XH-A both ends, XHP-12 jumper; UI J7 is on the bottom face with CPL rotation 180 | UI ORDER.md §3 and §5, `gates.json` `harness`, `land_cpl` |
| J8 to J9, UI to sensor tab | 10-way, pin n to pin n, housings on opposite sides of the flat cable (J8 on the UI front face) | UI ORDER.md §5, `gates.json` `harness`, `netsplit` |
| Firmware pin map | The controller netlist matches the firmware pin headers | `check_controller_pinmap.py --ato` in `fw-unified` |
| Fab options | Controller: 6 layers, ENIG (JLC offers no HASL at 6 or more layers), vias epoxy filled and capped. UI: HASL lead-free (no nickel under the Hall sensor), panel by customer, no via in pad | Controller ORDER.md, LAYOUT.md "Finish and vias"; UI ORDER.md §2, `gates.json` `via_in_pad` |
| Enclosure envelope | Connector centres, holes, keep-outs and heights (15.4 mm general above the controller, the local J13 allowance) | Controller `layout-check.json` `outline`, `holes`, `hole_keepout`, `connectors`, `wroom`, `height`; ENCLOSURE-HANDOFF.md; UI `gates.json` `floorplan` |
| Frozen reference | `hardware/native21-stage15b/` is the hash-pinned reference named in the root AGENTS.md | Do not edit |

## 4. Gates per board

### Power stage s57 (`validation-results/10-benchmark/scorecard-native21s57.json`)

Gated, all 19 true: `drc_errors_0`, `drc_unconnected_0`, `drc_parity_0`, `barrier_8mm`, `res_a_outer_12p6mm`,
`res_a_creepage18`, `d5`, `jlc_dfm`, `return_path19`, `bypass`, `pi_distances`, `cu_temp_basis`, `pin_absmax`,
`enclosure_fit`, `jet_strip_height`, `audit_rs`, `kelvin_floor`, `b3_ratings`, `bom_buildable_proto`.
Also in `chain.sh`: `silk_fields` (DECISIONS 92). Separate tools: `tools/check_tab_gaps.py` (S34 baseline,
`--selftest` 9/9). Fuse-clip CPL orientation (`01250003H`, end-stop ears outboard: F1A 180°, F1B 0°,
confirmed in JLC 3D preview): `validation-results/11-candidates/jlc-max-r1/README.md` §1.

Floors: 8.0 mm HOT to SELV and HOT to PE for nets at or below 250 V rms; 12.6 mm on outer-surface paths for
RES_A (DECISIONS items 7 and 18); 3.2 mm between HOT groups; MOT 130 °C at the release case `c17.5_h10`
(`b3-ratings/margins.json`).

**Reported, not gated.** The draft listed these as hard invariants. They are tracked numbers with their own
decisions: `fuse_copper_fusing_ratio`, `fuse_copper_hole_ratio`, `cmti_gate_ratio_min`, `emi_min_margin_dB`,
`leakage_touch_mA`, the bank ratios, the OCP pickup, the track-geometry counts and every cost line. A change
that worsens one needs a DECISIONS entry; it does not fail the chain.

### Controller C53 (`zapote/controller/evidence/`)

- `drc.json`: 0 errors, 0 unconnected, parity 0. The 27 warnings are itemised in LAYOUT.md Results; 2 of
  them (`lib_footprint_mismatch`) are intended (U20's 0.28 mm pads, LAYOUT.md "JLC DFM").
- `layout-check.json`, 22 checks: `outline`, `holes`, `hole_keepout`, `connectors`, `j4`, `wroom`, `height`,
  `decoupling`, `rtd_decoupling`, `rtd_j3_protection`, `rtd_j9_protection`, `interlock`, `thermal_relief`,
  `power_widths`, `power_layers`, `power_paths`, `power_vias`, `v3v3_islands`, `gnd_stitch`, `partition`,
  `stranded_vias`, `rtd_rref_copper`. Two of these report and do not gate: `rtd_j3_protection` (set by the XH
  body, DECISIONS C37) and `rtd_rref_copper` (gated in sensor-r3 check 1b, see §5).
- `jlc-dfm.json` PASS, `fab-review.json` PASS, `verify.json` (270 checks in 17 sections, 0 failed), mutation
  tests 50/50.
- `convergence.json`: the C51 rule is at least 2 of 3 clean full runs. It stands at 2 of 3.
- `evidence/block-validators/`: no finding outside `WAIVERS.md`.
- Strap and console pins (controller DECISIONS "Strap use" and C26, checked by `misc` and firmware):
  GPIO0 is I2C SCL and its 4.7 kΩ pull-up holds the boot strap; GPIO45 is OLED D/C with a 100 kΩ pull-down;
  GPIO46 is a strap that must read 0 and carries the blower speed PWM (LAYOUT.md C28); GPIO44 (`U0RXD`) is
  UI MISO, so the console stays USB-Serial-JTAG and the UART0 driver is never installed
  (`fw-unified`: `controller_board_esp32.c`, `main.c`). A pin swap for routing has to pass that check and
  the firmware pin-map check.
- Interlock: no MCU track crosses the latch block or the PERMIT gate box. `layout-check.json` lists five MCU
  nets ending inside (`BUS_FAULT_RB`, `IL_RESET_N`, `IL_WDI`, `PERMIT_RB`, `RUN_EN`); the draft listed six.

### UI panel L1-fix-2 (`zapote/ui-board/evidence/layout/gates.json`)

Ten gates, all pass: `copper`, `dfm`, `drc`, `floorplan`, `harness`, `j3_pin1`, `land_cpl`, `netsplit`,
`panel`, `via_in_pad`. Unit checks (ORDER.md §1): `verify_ui.py` 200/200, `mutate_ui.py` 43/43,
`floorplan.py` 53/53, `freeze.py --check`, and the clean-export check. Within those gates:
- `j3_pin1` verifies J3 pin 1 (square pad) at the right end seen from the front (`pin1_uv` in `gates.json`,
  ORDER.md §3), with an end-for-end fault-injection check;
- `floorplan` enforces `components_within_R12_other_than_U8_C16: []` around the Hall sensor on the board
  (separate from the `R = 25 mm` enclosure steel keep-out in UI DECISIONS).

## 5. Accepted deviations in the baseline

These are open and known. They are the baseline, not failures to fix before ordering.

| Item | State | Record |
|---|---|---|
| Controller CR-2 gate 1b (Rref copper, review m4) | 0.493 K against 0.45 K; accepted for the prototype by the owner on 2026-11-28; Kelvin Rref routing in the next layout | Controller LAYOUT.md item 13, ORDER.md §5.1 |
| Controller routing convergence | 2 of 3 on six layers. Four layers closed 1 of 3, which is why the board has six | LAYOUT.md "Why six", `evidence/c53-four-layer/` |
| Controller block validators | Interlock 68 pass / 7 fail / 5 indeterminate, thermal-sense 87 / 10 / 7, RTD 5 / 40 / 5; every fail and indeterminate waived line by line | `evidence/block-validators/WAIVERS.md` |
| Power S33, drain-pin copper | 0.637 × F1's clearing I²t with the 25 A fuse; the corridor is 2.05 mm between 3.2 mm voids. The prototype fuse is CCMR020 (DECISIONS 90), which OPEN-ITEMS S33 puts at 1.19 × with no board change | OPEN-ITEMS S33, DECISIONS 88 and 90, `11-candidates/c59-drain-feed/` |
| Power `fuse_copper_fusing_ratio` 0.993 | The minimum is the TO-247 drain land, which the method does not credit for the lead; conductor necks are 1.021 | DECISIONS item with the restated target (near line 911), `s57_necks.json` |
| Power S34, adjacent tab gap | 2.770 mm at worst lead play against 3.2 mm; gated against getting worse; closes on a lot measurement of E1 ≤ 13.720 mm, a barrier, or the certifier's fault route | OPEN-ITEMS S34 |
| Power S12, laminate UL scope | Open on public sources; question drafted for JLC | OPEN-ITEMS S12 |
| Power 28 A ratchet cases | `b3_laminate_margin_K` −49.9 and `b3_rated_part_margin_K` −41.2: the board is released at `c17.5_h10`, not at 28 A. `bank_air_ratio_28A_35k` 1.006 belongs to the same unreleased case | Scorecard `performance`, OPEN-ITEMS S24 |
| HOT to SELV at 8.047 mm | Kept at the 8.0 mm floor on purpose: the lab sets the final distance and etch undercut widens gaps | DECISIONS M5 |
| UI depaneling near the mouse-bites (review m8) and the right-edge notch (m12) | Handled in the build notes: cut at the bites, do not snap | UI ORDER.md §5 |

## 6. Draft targets that do not match the evidence

| Draft target | Evidence | Use instead |
|---|---|---|
| HOT to SELV 8.047 → 8.6 mm, priority 0 | Decided (DECISIONS M5) | No change |
| Fuse ratio 0.993 → 1.25 and hole ratio → 0.85 by wider pours and via farms | 0.993 is a device land; 0.637 is the drain-feed corridor, fixed by layout (8 parts move) or by the fuse | S33 as scoped; the prototype already uses the 20 A fuse |
| Release margin 4.1 → 10 K by copper | The next rows in `margins.json` are PS2 local air at 4.2 K and U26 junction at 4.4 K | Copper alone buys about 0.1 K. A 10 K target is an airflow and parts question (S24) |
| Sixth bank capacitor for 28 A at 35 kHz | The 28 A case is not released on copper either | Decide with the 28 A release, not alone |
| Controller back to four layers with tented vias | Tried: 1 of 3 | A new floorplan and pin map, which is a new board |
| Convergence under 30 min a run | Stage 16 closed 3 of 3 in about 25 min a run; the run time roughly doubled when the RTD corridor rules arrived (LAYOUT.md "L4 convergence") and the margin thinned again on six layers | A fourth repair cycle is the named first lever |
| Rref copper as priority 0 | Accepted for the prototype; the draft's own matrix rates it low for one or two units | Backlog item 1 |
| "RTD corridor: 0 violations" and "never add a waiver" | The RTD validator is 5 / 40 / 5, all waived | Rule 1 in §2 |

## 7. Next-revision backlog

Unordered until the bench says which margins matter. Each item is a new revision under §2 rule 3.

1. **Controller: Kelvin Rref routing for U30 / R39** (and U50 / R130). Metric: `rtd_rref_copper` and sensor-r3
   check 1b. Recheck `partition`, `rtd_decoupling`, convergence.
2. **Power: the FET row, S34 and S33 together.** Both touch Q2 / Q3 / Q5 / Q6 and the clamp bar, so one
   re-layout, not two. Metric: worst-case tab gap ≥ 3.2 mm and `fuse_copper_hole_ratio` ≥ 1 with the
   production fuse. Recheck `cmti`, `enclosure_fit`, bench-sink-r1.
3. **UI: a mouse-bite keep-out as a gate**, then move R23, R6 and the V5_UI track out of it. Metric: a new
   floorplan check with a negative control.
4. **Controller and UI: labelled test pads** for the interlock, RTD and SPI nets, kept clear of the RTD
   corridor and the Hall sensor.
5. **Power: BOM lines to JLC Basic parts** where the package and rating match. Metric: `jlc_extended_lines`
   (74 today). Schematic and BOM only; each swap goes through the datasheet ledger and `audit_rs`.

Left out on purpose: wider V_BLOWER copper, more L2-to-RTD spacing and re-routed trip lines. They pass their
gates, and whether they matter is a bench measurement.

## 8. Order of work

Order the three boards as they stand. What remains before paying is already in the ORDER.md files: JLC's
answer on THT from both faces of the UI board, the placement previews, and enclosure item E6.
