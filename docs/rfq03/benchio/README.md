# Bench 1 command inputs and scope access · U851–U858

20 December 2026 · **Bench design review only. Hold orders, assembly, connections and powered tests.** The 290 × 190 mm rectangle still conflicts with R43. The RFQ, selected stage15b board and product cutout stay unchanged. Keep stage15b and R8-VIA disconnected. The original power board supplies 15 V on J4.1 where the controller expects logic.

[KiCad study](Temper-Bench1-IO-Study.zip) · [Probe locator](probes.svg) · [Bench box and restart cases](box.md) · [Harness](harness.tsv) · [Repeat the checks](#replay)

| Identity | SHA-256 |
| --- | --- |
| Selected routed stage15b, 69 baseline inputs | `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94` |
| [R8-VIA controller](../interface/inputs.sha256) | `6dc18e60b5d52bc079b11284bbcb4ebac08c07a96a4a2a672034d10ab7c0edea` |
| [U850 bench parent](../benchproof/copper.sha256) | `e120e269a75c1235b8e856a2c11fcd0ffe5d2ae5344ff74c632fd793d719a27a` |
| [Bench I/O board](copper.sha256) | `e1096a6371bdfbc2eec64a367dad9796b9e3469f42f9ab0b9ce8e3aa52119780` |
| [Bench I/O ZIP](archive.sha256) | `e15ac436ac1d081af74abe79371103fc5912ea1d5fafe4144b1b28ab67b4b1c9` |

## J11 and U88

Five non-inverting TI SN74LVC1G17DBVR inputs move the slow cable edges off the previous logic receivers. Each has a new 10 kΩ input pull-down and a 100 nF supply bypass. Existing output-side pulls remain. J11 pin numbers, logic polarity, the four 10 kΩ status taps and the field header stay the same. The [circuit change](source.patch) applies to the U850 archive. The [route figures](commands.tsv) sum segment lengths over each tree, excluding via barrels.

| J11 | Command | Buffer | Cable side | Buffered side | Destination |
| --- | --- | --- | ---: | ---: | --- |
| 1 | WINDOW | U90 | 13.13 mm | 102.39 mm | U55.6 and U58.6 |
| 3 | HOLD_A | U91 | 13.34 mm | 29.48 mm | U73.6 |
| 4 | FIRE_A | U92 | 12.31 mm | 29.15 mm | U75.1 |
| 5 | HOLD_B | U93 | 11.39 mm | 21.11 mm | U74.6 |
| 6 | FIRE_B | U94 | 11.23 mm | 21.94 mm | U76.1 |

All five cable-side trees stay on the front with zero vias. WINDOW has two loads and four vias downstream. Validate both ends, especially power sequencing, high-impedance release, cable bounce, ground offset, threshold recrossing, relative HOLD/FIRE timing and faults. Hysteresis alone cannot suppress repeated full-amplitude edges.

**Preserve the direct trip.** U87.4 still drives U88.6 and R194.1. A parallel branch takes CT_ACTIVE through R203 (1 kΩ), R204 (normally 0 Ω) and the optional shunt C208 into U95. TP55 is U95's only output destination. C207 bypasses U95. C208 alone is marked DNP in the schematic and PCB, although the full circuit inventory assigns it a 100 nF value. R204 uses the inherited zero-ohm part class with no earth connection.

This branch observes a possible delay. It cannot blank U88. A slow ramp into the [SN74LVC1G10](https://www.ti.com/lit/ds/symlink/sn74lvc1g10.pdf) or an open series element could compromise detection. Real shutdown waveforms are missing. There is no evidence that every normal stop will trip or that any particular delay is safe. Verify loading and fault coupling through R203 before adopting the branch. TP54 observes CT_CLEAN, the latched result, while J11.8 observes CT_ACTIVE through R194 and can miss short pulses.

### Edge sensitivity

The [analytic screen](edges.rs) uses the [TI 1G17 table at 3 V](https://www.ti.com/lit/ds/symlink/sn74lvc1g17.pdf#page=6), with 1.48–1.92 V rising and 0.89–1.20 V falling thresholds. [Results](edges.tsv) are first-order RC estimates, excluding device propagation and distributed line effects.

- A disconnected line initially at 3 V crosses the falling threshold in 0.42–0.60 µs at 47 pF and 4.42–6.35 µs at 500 pF. These are total assumed capacitances with ±1% pulls and ±5 µA constant sensitivity. TI specifies leakage at endpoints. The constant value across the ramp is a modeling assumption.
- For an illustrative 40 Ω output with a 10 kΩ pull-down, the largest modeled time per volt occurs near the low threshold on the falling edge. At 100, 200 and 500 pF the calculated values are 4.98, 9.96 and 24.90 ns/V. The [1G11](https://www.ti.com/lit/ds/symlink/sn74lvc1g11.pdf#page=5) and [1G74](https://www.ti.com/lit/ds/symlink/sn74lvc1g74.pdf#page=6) limit is 10 ns/V at 3.3 V ±0.3 V. Measure real slopes at the receivers. No cable length or maximum supported load follows from these examples.
- With an ideal 3 V step and exactly 1 kΩ and 100 nF, the optional measurement branch would cross in 68–102 µs rising and 92–122 µs falling. The 10 pF row illustrates an unpopulated node. Neither row specifies a protection delay.

## Probe access and copper

![Bench 1 board coordinates and close-ups](probes.svg)

[TP48–57](probes.tsv) add the seven missing signals, one timing output and two logic returns. The [access audit](access.tsv) matches 52 endpoints to live KiCad XML and pad data. [The locator](guide.rs) checks that TP48, TP51 and TP53 overlay existing traces without adding branches. TP49 and TP50 use short back-side taps to existing DIS vias. These are logic-side observations. Keep FIELD_RET separate. Pad availability does not establish safe probing or sufficient instrument bandwidth.

The [geometry check](geometry.txt) covers 11,547 polygons with zero flags and a minimum sampled hot-to-isolated gap of 8.0454 mm. The limited screen retains the parent's numerical tolerance. The 16 tank-pair review rows in [the separate local check](../benchproof/local.tsv) still apply. An earlier candidate cleared the copper screen while overlapping three courtyards. The replay now checks KiCad's actual front and back courtyard shapes for all 30 additions, their placement, BOM flags and the sole DNP. No individual DRC exclusions were added.

The [19-path solve](../benchproof/new100.tsv), [finer subset](../benchproof/new75.tsv), both sampled return profiles, stud and PS2 checks, copper widths, PWM paths and return projections reproduce U850. The filtered three-section subtotal remains **4.954 W at 20 A and 20 °C** on the 0.100 mm mesh. Check the [0.675 mm HV_RET branch](../benchproof/new-0.075.tsv), switching paths, connections and actual temperature rise separately. These DC sheet calculations do not qualify an RMS load or fuse.

## Checks and procurement

[Atopile, XML and PCB agreement](verified.txt) covers 511 parts, 295 nets and 1,514 terminals. Two external contactors leave 509 board components, plus 47 probes and ten mechanical features. All 1,549 single-pin mutations were rejected. ERC has zero errors and 81 warnings. The 74 inherited results match exactly. [Seven added warnings](erc-delta.tsv) are isolated labels on U90–95 pin 1 and CT_TRIAL, whose test pad exists only on the PCB.

**Native KiCad 10.0.4 passed three times on the archived fills.** [Report 1](native/cli-1.json), [report 2](native/cli-2.json) and [report 3](native/cli-3.json) agree on zero errors, warnings, opens and parity issues after removing timestamps. Each run used its own project, both library tables, local libraries, separate settings with three threads, all track errors, all severities and schematic parity. Input bytes matched after every run. One process logged an application lock cleanup failure after writing its JSON. The [saved hashes](native.sha256) bind the ZIP and input digest lists to the reports. Project settings are unchanged from U850. The five inherited ignored categories cover footprint filters, footprint types, missing courtyards, off-center via endpoints and tuning geometry.

**Rejected layouts.** KiCad crashed in the macOS mouse-position call while committing markers on earlier trials. A deliberately invalid tiny board reproduced the same Swift error. Those runs gave no DRC verdict. The independent checks caught hot-side proximity, adjacent copper conflicts and overlapping courtyards. Only the three complete full-rule runs above count for this board.

[The external tests](trials.txt) bind 100 references and 426 assignments. The nominal 2,401-frame record matches U850. The [stop and restart cases](box.md) show why an independent retained inhibit matters. No external hardware or operational safety claim follows from a simulated cycle.

The [five added part types](jlc.tsv) add 19 fitted positions and one DNP. TI C7836 showed zero at JLC. Other manufacturers list the same MPN string. Match manufacturer, exact suffix and package. The bench power board uses **11 TI buffers** including the original five. [Distributor observations](stock.tsv) include 103 exact parts at Mouser, 15 MPM-30-24 and 11 MPM-20-15 at DigiKey. The supervisor TPS3823A-33DBVRG4 belongs to the separate controller. Its Mouser observation is dated 18 December. Counts exclude feeders, loss and reserves. No allocations or purchases were made.

Keep the [PS2 pin question in U839](../bench1/README.md) open. The [manufacturer drawing](https://www.meanwell.com/Upload/PDF/MPM-30/MPM-30-SPEC.PDF#page=4) and distributor pin count cannot prove what is connected at the fifth position. Check both module footprints, protection coordination, field supply, wrong mating, switching duty, load transients, insulation, thermal behavior and independent interruption before any release.

## Replay

Run from this folder in the RFQ worktree. KiCad 10.0.4, its pcbnew Python and library tables, Rust 2021, SuiteSparse, jq, Bash and the parent tools must be available. Rebuild also uses the pinned ps-integrate source and a populated offline uv cache for Atopile 0.2.69. Set `TEMPER_ROOT` if the selected checkout lives elsewhere, `UV_CACHE_DIR` for that cache and `SUITESPARSE` for a nondefault prefix.

```sh
bash check.sh --archive
bash check.sh --rebuild
bash drc.sh --saved
bash drc.sh "$(mktemp -d)/native"
```

The first two modes check the selected baseline, U850 parent, current manifest, schematic, geometry, copper, signals and drawings in temporary copies. Rebuild also compiles the circuit, regenerates the PCB and schematic, routes and refills, and compares the complete ZIP byte for byte. The saved DRC command reads reports. The last command runs one fresh full CLI job on saved fills. Allow more than ten minutes on a busy machine.
