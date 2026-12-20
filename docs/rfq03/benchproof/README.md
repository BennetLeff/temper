# Bench 1 copper and external sequencer · U841–U850

20 December 2026 · **Hold the order, assembly and powered tests.** This is a bench-only study. The selected board, RFQ 03 quote and R43 product outline have not changed. Keep the original stage15b and R8-VIA disconnected. Stage15b supplies 15 V on J4.1 where the controller expects logic.

| Identity | SHA-256 |
| --- | --- |
| Selected stage15b routed PCB, 69 baseline inputs checked | `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94` |
| R8-VIA controller in the [interface comparison](../interface/inputs.sha256) | `6dc18e60b5d52bc079b11284bbcb4ebac08c07a96a4a2a672034d10ab7c0edea` |
| [U840 bench parent](../bench1/copper.sha256) | `2789ca106563191fd0f7fd7620959227207732a7cd612318e62ca9f870a8a30e` |
| [Copper trial PCB](copper.sha256) | `e120e269a75c1235b8e856a2c11fcd0ffe5d2ae5344ff74c632fd793d719a27a` |
| [KiCad project archive](Temper-Bench1-Copper-Study.zip) | `1716d5b38ae09b89c164c3235bcc7f0ee413348603ea5beb54c308da62d52ec9` |

**Recommendation.** Continue from the revised copper for offline bench review. Resolve the [sequencer interface](sequencer.md) before freezing connectors or the harness. J11 alone cannot observe the signals used to authorize PWM or detect a frozen controller. No sequencer hardware is included. The 290 × 190 mm rectangle still conflicts with the R43 bay.

## What the power paths gained

The [zone edits](pours.tsv) widen the long filtered line and neutral spans, add a back layer in parallel from J13 to BR1.2 and reshape SW_A and SW_B. A [single via change](changes-drills.tsv) also frees return copper near TP1. All component origins, net assignments, pin numbers, trace widths and the project rules remain fixed. The [four changed routing records](changes-placed.tsv) cover that via and three segments. The archive contains the unchanged U840 schematic, local libraries and source patch. That patch relates to the earlier placement study. The PCB changes here replay through [adjust.py](adjust.py).

All numbers below are **modeled resistive losses**, with copper held at 20 °C. The applied currents are comparison cases. The checks cannot establish a continuous current rating or a temperature rise.

| Path and imposed RMS current | U840 mΩ | Trial mΩ | U840 W | Trial W |
| --- | ---: | ---: | ---: | ---: |
| L1.4 → J14, 20 A | 8.006 | 5.769 | 3.203 | 2.308 |
| J13 → BR1.2, 20 A | 0.204 | 0.149 | 0.081 | 0.060 |
| L1.3 → BR1.3, 20 A | 7.576 | 6.467 | 3.030 | 2.587 |
| **Three filtered sections together** | **15.786** | **12.385** | **6.314** | **4.954** |
| HV_RET, J10 → R5.4, 20 A | 7.267 | 6.009 | 2.907 | 2.403 |
| BUS_P, J8 → Q2.2, 20 A | 3.478 | 3.410 | 1.391 | 1.364 |
| BUS_P, J8 → Q5.2, 20 A | 5.934 | 5.839 | 2.374 | 2.335 |
| SW_A, Q3.2 → T1.1, 28 A | 6.711 | 6.684 | 5.261 | 5.240 |
| SW_B, Q6.2 → tied tank ends, 28 A | 7.071 | 6.980 | 5.544 | 5.472 |

The three filtered sections save **1.360 W (21.5%)** at 20 A. At 15 A their loss is 3.552 → 2.787 W. Holding the metal at 100 °C instead gives 8.299 → 6.512 W at 20 A. This subtotal excludes entry and fuse copper, the choke, contacts, leads, terminals, bridge and auxiliary load. Do not sum alternative switch paths as simultaneous losses. Actual RMS, ripple, duty, tank sharing, fault current and contact resistance need separate evidence.

![Calculated copper dissipation on the archived bench projects](loss.svg)

The [peak tiles](peaks.tsv) explain the limits of the improvement. The two filtered pours still overlap in projection between the stud rows. The worst combined 5 × 5 mm tile stays near 276 mW even as total loss falls. The 28 A Q3 and Q6 cases still concentrate 373 and 351 mW near (70, 5) and (25, 5) respectively. These are tile origins, with X right and Y down in millimeters. The image crops the board. The table searches all bins. Adjacent layer losses add as heat sources, with no thermal boundary conditions imposed.

## A missed restriction on the return

The earlier 4.20 mm J10 measurement and 4.10 mm trunk measurement both reproduce. The latter starts at X87. Extending the [same square probe](span.rs) from (44, 20) to (139, 34) found a **1.20 mm** passage by the low-side gate via. The [new contiguous result](span.txt) is **1.60 mm**. There are two parallel channels now. A square probe sees only one at a time.

| In1 section at 20 A | U840, 0.075 mm mesh | Trial, 0.075 mm mesh |
| --- | --- | --- |
| X78.0 | 20 A through 3.600 mm | 8.09 A through 0.675 mm and 11.91 A through 2.850 mm |
| X81.9 | 20 A through 1.125 mm | 8.09 A through 2.550 mm and 11.91 A through 2.775 mm |
| X84.0 | 20 A through 5.550 mm | 8.09 A through 2.550 mm and 11.91 A through 1.725 mm |

[Original](old-0.075.tsv) and [revised](new-0.075.tsv) cuts sum the solved leftward currents through each contiguous interval. Five cuts independently have to carry the full imposed current. The [coarser mesh](new-0.1.tsv) gives 8.05 A and 11.95 A. **The upper branch still needs thermal review**, especially near X75–78. The modeled peak tile on the return falls from 344 to 122 mW. The grid can obscure smaller concentrations.

The via moved from (82, 37) to (83.95, 35.65). TP1 stays at (82, 37) with a short B.Cu branch. The through path from (56, 34.7) to (83.17, 39.9) grows by about 0.86 mm. The changed trace is the gate driver **output**. The J4 PWM input paths and ground projections compare equal to U840. Check driver return coupling, slew, ringing and turn-off behavior independently. The [MIT layout discussion](https://ocw.mit.edu/courses/6-622-power-electronics-spring-2023/mit6_622_s23_lec382.pdf) describes why loop geometry and capacitive coupling also matter.

Rejected scratch trials included a 2.0 mm neutral passage, a wholesale change of the gate run to B.Cu that left one open, and a via at (82, 34.7) that raised the Q5 BUS_P peak tile to 271 mW. Moving J7 and J8 down 1.70 mm without recutting other boundaries cut the X87 return measurement to 2.00 mm with no useful filtered loss reduction. None of those trials is in the archive.

The [scratch comparison](alternatives.tsv) records measured board digests, post-refill opens, the long square probe and the 0.100 mm mesh results. Only the archived row is supplied for full replay. The via trials all use the same revised pours. The back-run trial puts the three In1 segments on B.Cu. The last trial keeps the archived via but moves the bend at X56 from Y34.7 to Y36.1. It reduces the peak tile to 103 mW while raising total return loss slightly and narrowing the shorter probe from 1.60 to 1.50 mm. Leave that other geometry out pending driver-loop and native checks.

## Evidence and limitations

- The [sheet solver](sheet.rs) rasterizes actual saved fill, pads, tracks and vias from KiCad on four layers. It removes drilled circles and slots. A nearest-neighbor square network uses 70/61/61/70 µm copper, 0.501/0.561/0.501 mm foil center spacing and an assumed 20 µm plated wall. Each barrel ring is equipotential on one layer. The annulus uses cells within 0.8 mesh steps of the edge. Through-hole sources enter at the front ring. Surface terminals use the pad area. Same-number lands and the named capacitor groups are tied at their terminals. No lead, solder or post shunt is credited.
- [NBS Circular 31](https://nvlpubs.nist.gov/nistpubs/Legacy/circ/nbscircular31.pdf) supplies the annealed copper reference of 0.017241 mΩ·mm at 20 °C and 0.00393/K. The solver verifies a five-square strip, a plated barrel, nodal balance and equality of input power, layer totals and tile totals. Each lateral edge contributes at its midpoint. Each barrel contributes at its center. Map values below 0.001 mW are omitted.
- [Original](old100.tsv) and [revised](new100.tsv) runs cover [19 paths](paths.tsv) at 0.100 mm. The [original](old75.tsv) and [revised](new75.tsv) 0.075 mm checks cover 10 paths. The filtered saving repeats at 1.366 W. The much smaller SW_A difference is comparable to mesh sensitivity. No accuracy bound is implied. The [15 µm wall case](new15.tsv) raises Q3 path loss to 5.390 W. W100_thin assumes 100 °C and 90% of that run's foil and wall thickness. Obtain the fabricator's actual finished minima.
- No skin or proximity effect, transient current redistribution, self-heating, thermal spreading, airflow, mechanical stress or protection coordination is modeled. See [MIT thermal design](https://ocw.mit.edu/courses/6-622-power-electronics-spring-2023/mit6_622_s23_lec162.pdf). Validate actual waveforms, electrical and thermal limits, cooling, lugs, torque and insulation before any release.
- [Widths](widths.txt) restore SW_A to 3.00 mm, keep N_FILT at 2.40 mm and keep the front bridge probe at 2.70 mm. The [geometry screen](geometry.txt) reports 11,206 polygons and zero flagged pairs under its limited checks. The [local comparison](local.tsv) retains all 16 adjacent resistor flags. [Land checks](lands.txt) retain 5.4005 mm across the tank end nets. Isolation, resistor stress and faults still need review. Removing the old 0.4 mm line segment in memory leaves all four J14 lands connected.

## Replaying and interpreting the checks

The [saved reports](native.sha256) bind the archive and input hashes to three native KiCad 10.0.4 jobs. [Run 1](native/cli-1.json), [run 2](native/cli-2.json) and [run 3](native/cli-3.json) agreed on **zero errors, warnings, opens and schematic parity issues**. Each checked the saved fills with all track errors, all severities and parity in an isolated project and settings copy. The PCB, project, schematic, rules, libraries and tables matched the archived files after each run. One job logged a shared application lock cleanup error after writing the report. All three commands completed successfully. No individual exclusions were present. Five existing categories remain disabled in the project, covering missing courtyards, off-center via endpoints, tuning profile geometry, footprint filters and footprint type. This leaves blind spots in the result.

The [unchanged schematic and pin checks](../bench1/verified.txt) cover 491 parts including the two external contactors, 281 nets, 1,456 schematic terminals and 1,481 rejected board-pin changes. ERC still reports **0 errors and 74 warnings** including 60 isolated labels, 12 ground pin classifications and two Harness footprint links. The gate run, all other placement and route records, drill list, all eight stud lands, conductor cuts and mapped signals are checked against the actual saved PCB.

Run in this directory on a Mac with the [parent prerequisites](../bench1/README.md), KiCad 10.0.4, Rust 1.92, a C compiler, SuiteSparse 7.14 with CHOLMOD, ngspice 45.2 and jq. The build uses the Homebrew prefix /opt/homebrew by default. Set SUITESPARSE to a different prefix if necessary. Set TEMPER_ROOT to the original Temper checkout when running outside the nested worktree. The scripts verify the 69 baseline inputs separately from these board copies. Use new directories for retained evidence.

```bash
bash check.sh --archive
bash check.sh --refill
bash drc.sh --saved
bash drc.sh "$(mktemp -d)/native"
```

Archive mode checks the packaged PCB. Refill mode independently applies the edits to the verified U840 archive, refills and compares PCB and ZIP bytes. Both repeat the electrical, geometry, current, SPICE, sequencer and access checks. They compare rendered SVG and TSV evidence exactly on this toolchain. Saved DRC mode validates hashes and the three report contents. The last command starts one fresh native run. Allow more than six minutes.

## Remaining decisions

1. Resolve [independent feedback, failed-stop retention, external interruption and the J11 electrical interface](sequencer.md). The LC1D18BL pair still needs real application and fault duty, coil release and mirror timing evidence. Qualify the floating supply and protective functions for the actual altitude and enclosure.
2. Review the revised driver output loop, the upper HV_RET branch, entry and switch losses, finished copper and wall minima, fault protection, temperatures, insulation and guard design. Review the [J13 tool gap and harness](../bench1/README.md) and retain the original product cutout.
3. Keep the [Mean Well question](../bench1/README.md) open. The unlabeled MPM-30-24 feature, footprint and derating still need manufacturer evidence. Prior distributor observations do not establish current supply. No order, stock reservation or external communication has been made.
