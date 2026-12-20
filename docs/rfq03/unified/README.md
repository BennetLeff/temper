# Integrated power board · U815–U824

**20 December 2026 · Offline layout study. Keep stage15b and R8-VIA disconnected. No purchasing, fabrication or powered test.** The original J4.1 is 15 V into a controller logic pin. This candidate changes the power board only. The original RFQ and selected hardware remain unchanged.

[KiCad project and Atopile source](Temper-Unified-Study.zip) · [Placement drawing](layout.svg) · [Supply and fit calculations](thermal.md) · [Sourcing](sourcing.md)

## What fits

The [U806 interlock](../shutdown/README.md) and [U814 PS2 layout](../recovery/README.md) now share one routed, zone-filled board. The **290 × 190 mm rectangle fills the former 199 × 50 mm notch**. This adds 9,950 mm² (+22.0%) without changing the outer extents or hole coordinates. The previous enclosure fit does not transfer. Check mechanical interference, support of the added area, airflow, service access and the revised J7–J10 links.

![Footprint boxes, with the former board edge dashed](layout.svg)

| Distance | U814 | Integrated |
| --- | ---: | ---: |
| PS2 to top edge | 0.725 mm | 1.325 mm |
| PS2 to R22–R25 | 0.570 mm | 1.420 mm |
| R22–R25 to C21 | — | 0.870 mm |

PS2 moved down 0.60 mm and the resistor row moved down 1.45 mm from U814. The [box test](layout.rs) checks 149 changed footprints against their 537 neighbors. With 1 mm additional case reach for a sensitivity test, 0.325 and 0.420 mm remain at the edge and row. These are footprint bounds. Lead position, holes, seating, actual case tolerance and vibration still need physical verification. The fifth position remains an unnumbered 2.2 mm NPTH at (0, 5.5) mm relative to AC/L with a 3.25 mm copper setback. Obtain its electrical status before assigning any insulation credit.

[PS2 sizing](thermal.md) leaves 5.685 W after reserve at 76 °C, 3,000 m and the 8.776 W sizing load. At the 81.5 °C chart endpoint the 80 kHz, 40% efficiency stress case is 0.134 W over budget. Actual PS2 temperature, low-line startup, U26 and U41/U42 loads and enclosure airflow remain unmeasured.

## Circuit boundary

[The Atopile patch](source.patch) changes PS2 to MPM-30-24 and the first observer resistor R159 to Yageo RC2512FK-07220KL. R159 retains 220 kΩ and 1% while using the [2512 land pattern](R_2512_6332Metric.kicad_mod). No analog timing or control logic changed.

- The [net audit](verify.rs) matches all 483 parts, 277 nets and 1,426 terminals between the amended U806 reference, compiler and live schematic XML. K1 and K2 are external. The PCB has 481 circuit parts plus 47 test or harness points and ten mechanical features. All 1,481 numbered pads agree with 1,461 logical pins. A mutation to each logical pin was rejected individually.
- The [harness map](harness.tsv) replaces the two off-board contactors at the PCB boundary. TP39 ends L_FILT. TP38 is the only other endpoint on BR1.2. K1.2–K2.1 is entirely external. The respective .5 mirror terminals share .3 at the harness. TP40–47 reserve field wiring including an external supply. The board has no bypass across the AC break. These landings have no termination, strain relief or fault-current rating. A zero-open report cannot validate the external circuit.
- J3.1 stays on L_FILT for PS2. PS1.4 feeds F2 and TP12. J4.1 connects only to R154.2 on BIAS_GOOD, an advisory output. J4.9 feeds U59 and R152. U55 drives PERMIT_SAFE to R6, R14 and TP17. TP14–16 monitor qualified signals. U22/U23 remain the final disable drivers.
- WINDOW, HOLD and FIRE have no sequencer. The field supply, qualified control interface, restart interlock and independent interruption proof are absent. U88 still sees unblanked CT. Fast OCP remains unchanged. There is no R5 pickup or added delay. [U806](../shutdown/README.md) bounds a modeled ring-down. A 150–250 µs mask still needs an approved energy and device stress budget including renewed drive, repetitive bursts and failures. Duration alone cannot establish it.

## Copper and native checks

The [router](route.rs) uses a 0.1 mm grid, 0.2 mm signal tracks on the two outer layers and 0.6/0.3 mm vias. Dedicated pours handle the new bridge break. [Added routes](added.tsv) total 3,424.9 mm in 1,189 segments and 342 vias. New segments on PWM_LB total 192.3 mm with 18 vias, and on leg B DIS total 170.4 mm with nine vias. These net totals include branches. Shorten them and review propagation, common-mode coupling, return continuity, local decoupling and startup states before treating the routed placement as usable hardware.

- The [connected width estimate](../recovery/neck.rs) at J10 falls from 4.30 to 4.20 mm for HV_RET. N_FILT stays 2.40 mm. The 50 µm grid considers filled zones only. This does not establish current capacity or temperature, especially at the AC harness lands, vias and pad entries.
- [New rules](rules.py) extend the provisional 8 mm HOT boundary to the added domains, require 4 mm field to control clearance and 3.2 mm across specified bridge and observer boundaries. There are no new exemptions. Original component and local escape rules remain. The five inherited ignored tests are listed in the report. The project has no marker exclusions.
- The [planar screen](spacing.rs) covers traces, vias, pads and filled zones on four layers and the PS2 reservation. It compares different nets on the same layer for selected classes. It skips other unassigned holes and general zone-to-zone spacing at the 0.2 mm floor. The [11,219 polygons](geometry.txt) have no flags with 1 µm outward approximation and 3 µm comparison allowance. It cannot test complete creepage, insulation through materials or all native rules.
- The independent [PS2 area screen](ps2-gaps.tsv) retains **16 review pairs** against the stricter 5 mm tank target. They match U814 exactly. These include 1.8 mm pad gaps on R22–R25. Their inherited local exceptions explain why they can pass native DRC. Check actual terminal voltage and component suitability before accepting any exception.
- The [first pass](first-pass.rpt) had 30 errors and 41 warnings. The eight creepage, 21 clearance and one hole error led to reroutes around the HOT boundary, the observer BUS_P and HV_RET separation, a larger R159 and a jog around the fifth PS2 hole. The [second pass](second-pass.rpt) had zero errors and 23 warnings. The last change restored the through-hole attribute of TP38–47 and replaced the old revision silk with a study warning. The saved copper did not change.

**[Final native DRC](final.rpt) · KiCad 10.0.4 desktop · 0 errors, 12 warnings, 0 unconnected pads and 0 schematic parity issues.** Eleven track ends and one Q2 silkscreen overlap remain. Trace and confirm the stubs before trimming any copper. Live ERC has zero errors and 74 warnings (60 isolated labels, 12 ground-pin classifications and two footprint links). The board and harness still require independent review.

The [desktop record](desktop.sha256) covers reports and input hash lists. The three GUI runs used the saved fills with refill off, schematic parity on and both errors and warnings visible. KiCad writes “Footprint errors” for the parity total in the text report. Only trailing whitespace was removed. After closing the final project, the GUI scratch copy had additional ERC settings and modified schematic settings in the project file. The board settings, net settings, rules, PCB, schematic and footprint libraries matched the archive. The project in the archive is the reproducible input.

| Run | PCB SHA-256 | Errors | Warnings | Opens | Parity |
| --- | --- | ---: | ---: | ---: | ---: |
| Initial | `7e242c0eb853b70ddc243375d71e6f8f058c2195398d526b776df385952c4bef` | 30 | 41 | 0 | 0 |
| Rerouted | `440203782a3f7ebef5fe158267d67f43d0ec53dd62c5eab217fa1a20de885e8e` | 0 | 23 | 0 | 0 |
| Archived | `7f9425add3b6c6b1dba2b584e21715c262d763a94fbb18f88547e2258090e9a2` | 0 | 12 | 0 | 0 |

The earlier U814 desktop result with 14 warnings was reported by the reviewer for the separate 351-part study. Here the headless CLI crashed with a Swift array index error on U814 and integrated boards, including the rerouted copy. It produced no usable JSON. The final report comes from the desktop checker. No equivalence to CLI all-track-error enumeration is assumed.

## Replay

Run in this directory with KiCad 10.0.4, its pcbnew Python, configured symbol and footprint tables, Rust 2021, jq and the usual macOS shell utilities. Use a new output path for each run.

```sh
bash check.sh --archive
bash drc.sh --saved
work=$(mktemp -d)
bash drc.sh "$work/native"
```

The archive check verifies the 80-file manifest and the two source studies. It restores the patched source, regenerates the proposed routes, checks saved copper and pins, and runs live schematic export and ERC. It uses the saved compiler result and filled PCB. The --saved option only checks the stored desktop report against the recorded file hashes and totals. Native PCB DRC is separate. The default DRC script requests every track error and schematic parity. It requires a working KiCad session and creates its own copy of the settings and study.

For a fresh build, set TEMPER_ROOT to the original Temper checkout containing the pinned ps-integrate worktree and UV_CACHE_DIR to an offline cache with Atopile 0.2.69 and its dependencies. The build rechecks the original inputs before and after, compiles the source, lays out the board, refills the zones and compares [five hashes](copper.sha256). Outputs go to a new directory.

```sh
work=$(mktemp -d)
bash check.sh "$TEMPER_ROOT" "$work/rebuilt"
```

## Next decision

Keep the layout provisional until the enlarged outline is checked against the enclosure and the long PWM and DIS routes are addressed. Resolve PS2 lead status, the 16 tank-spacing findings, J3 dimensions, termination and insulation review, and the shutdown and sequencer design. [Supply stock and controller U21](sourcing.md) remain separate from procurement approval. No controller BOM substitution, production layout, supplier upload or hardware release is included.
