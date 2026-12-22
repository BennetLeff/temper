# Bench 1 connector and copper study · U832–U840

20 December 2026 · **Offline review only. Hold fabrication, assembly and power.** This rectangular study conflicts with the R43 controller bay. Keep the original stage15b and R8-VIA boards disconnected. The former sources 15 V on J4.1 where the latter expects logic.

| Identity | PCB SHA-256 |
| --- | --- |
| Root hardware/CURRENT.tsv · native-21 stage15b | `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94` |
| [RFQ 03 R8-VIA](../interface/inputs.sha256) | `6dc18e60b5d52bc079b11284bbcb4ebac08c07a96a4a2a672034d10ab7c0edea` |
| [U831 placement](../bayfit/trial.sha256) at a0700dda4e495ae71a27ed4794ec074efaf56754 | `7e75d01cecca753234d775d1d081569c81ecbbbffb6d475588a94baccc117a60` |
| [Bench 1](copper.sha256) | `2789ca106563191fd0f7fd7620959227207732a7cd612318e62ca9f870a8a30e` |

Open [Temper-Bench1-Study.zip](Temper-Bench1-Study.zip) as a complete project in KiCad 10.0.4. See [the layout](layout.svg), [contact schedule](harness.tsv), [Atopile changes](source.patch) and [copper comparison](copper.svg). The original quote, pinned candidate and earlier study archives are unchanged.

## U832–U834 · Replace ten test pads with four connector footprints

Keep the 290 × 190 mm rectangle for a separate bench fixture only. Its supports, guards, cooling, mates and cable clearances still need an actual enclosure model. Preserve the 199 × 50 mm controller cutout for R43. The [81 boxes in that area](../bayfit/README.md) include bias and sensing circuits. Evaluate an external contactor module by tracing power, isolation, fault paths and harness interfaces first. Moving the whole group as a unit is unproven.

| Ref | Part | Origin X, Y in mm | Role |
| --- | --- | --- | --- |
| J11 | [Molex 0430451212](https://www.molex.com/en-us/products/part-detail/0430451212) | 97, 181.5 | 12-way external logic and observation |
| J12 | JST B8B-XH-A(LF)(SN) | 154, 185 | 8-way field supply, coil returns and mirrors |
| J13 | [Würth 74650074](https://www.we-online.com/components/products/datasheet/74650074.pdf) | 91.25, 13.25 | K2 power contact return to BR1.2 |
| J14 | Würth 74650074 | 104.25, 20.15 | L_FILT to K1 power contact |

The [earlier origins](../bayfit/lands.txt) were box trials. The proposed combination at (91.7, 15) and (106, 18) obstructed the pours. Early refills exposed SW_B and RECT_P opens and a narrow neutral path. The [revised outlines](pours.tsv) make room on all four layers. The nearest J13 box is BR1, only 1.06 mm away. That gap needs a lug, insulated hardware, tightening tool and support study. J12 sits 1.075 mm from the edge. Footprint boxes omit three-dimensional tolerances. Würth specifies a threaded M4 terminal. Current capacity depends on PCB, cable and lug. Check the entry connector, fault rating, fuse coordination, insulation, tightening load and temperature rise separately.

K1 and K2 are schematic-only. K1.2 to K2.1 stays off board. Header references here belong to the power study. J11 and J4 share the Micro-Fit family with 12 and 16 positions. Pin count alone cannot prove immunity to partial or offset mating. Check housing keys, retention, access, wire exit and all wrong-mate cases before freezing a harness. J12.5 is FIELD_RET. Keep it separate from SELV_GND. No sequencer or field supply is provided.

## U835 · Check what carries the filtered line

![Same bottom copper window before and after the connector change](copper.svg)

On the U831 board, two separate bottom fills depend on a **0.4 mm track**. The [test](sever.py) removes only the segment from (112.6, 16.1) to (139, 16.1) in memory and rebuilds KiCad connectivity on the saved fill without refill. [Results](sever.txt) show the earlier pad loses L1.4. All four J14 lands remain connected on the revised board. Both archives retain the segment. A zero-open result on the unmodified boards would miss this distinction.

[Widths](widths.txt) use a 0.05 mm grid and the largest square that reaches between each fixed pair of locations in filled zones alone. The first nine lines are U831, the next nine Bench 1. Zero means no continuous **zone-only** path between probes. Pads, separate tracks, drill cross sections, thermal effects, other layers and actual current sharing require separate evaluation.

| Sampled path | U831 mm | Bench 1 mm |
| --- | ---: | ---: |
| L_FILT · B.Cu | 0.00 | 2.70 |
| BRIDGE_FEED · F.Cu | 4.00 | 2.70 |
| SW_A · F.Cu | 3.00 | 2.90 |
| SW_B · B.Cu | 3.10 | 3.10 |
| RECT_P and RECT_N · respective inner layers | 2.60 | 2.60 |
| N_FILT · F.Cu | 2.40 | 2.40 |
| HV_RET · In1.Cu at J10 / local | 4.20 / 4.10 | 4.20 / 4.10 |

The J13 center hole changes the bridge probe geometry. Review that reduction and SW_A before adoption. The probe cannot establish a 20 A or 30 A rating. [Land checks](lands.txt) compare each of eight numbered lands on four layers against other named nets. The smallest planar gap is 3.1997 mm using approximated pad envelopes. The [limited screen](geometry.txt) finds no flagged pair across 11,205 shapes. It excludes most unnumbered features and does not measure three-dimensional creepage.

## U836–U837 · Keep the PWM move, trim ends and widen tank clearance

The [pin-to-pin paths](paths.tsv) and [ground projections](return.tsv) match U831. U65, C175 and R158 retain their revised positions. Low B measures 147.82 mm with seven vias. The four channels span 146.04–164.89 mm. Low B still has 12.740 mm of projected branch length outside the In2 ground fill. [Added copper](added.tsv) includes 141.07 and 169.72 mm for driver disable, 159.76 mm for START_OK and 108.09 mm for WINDOW. Check edge rates, return transitions, pickup, propagation and fail-safe timing. Matching path lengths alone cannot bound dead time or trip latency.

The trim requires the exact [eleven plus one segments](trim.txt) identified by KiCad, including the second V15_LS stub. After refill and reload, KiCad reports zero dangling track ends and zero opens. Q2 reference moved to (76.4, 9.35) and the nearby AC mark to (84.6, 9.8).

Moving a zone boundary alone left a C21 pad near the opposite fill. A [5.4 mm bottom-layer rule](rules.rs) on the two end nets takes the measured minimum RES_A to SW_B from 5.0005 to **5.4005 mm**. The other layers measure 25.1000 mm. The [16 adjacent-node review rows](local.tsv) are byte-identical to U824. Retain them pending [voltage sharing, open fault and insulation review](../bayfit/README.md). No inherited clearance exception was broadened.

## U838 · Keep U88 direct and make observation possible

J11.1 and .3–.6 receive WINDOW, HOLD_A, FIRE_A, HOLD_B and FIRE_B. Pins 2, 7 and 12 are logic returns. Pins 8–11 observe CT_ACTIVE, OPEN_A_N, OPEN_B_N and OBS_BUS_PRESENT through R194–R197, each 10 kΩ. These are proposed high-impedance taps. They provide no isolation or validated buffer. Check receiver impedance, capacitance, possible injection into an unpowered board, cable shorts, skew and interference. In particular, J11.8 observes a digital indication. It cannot reconstruct the analog tank waveform.

No 0 Ω link or optional RC was inserted in U87.4 → U88.6. A missing series link would interrupt the current indication. The [SN74LVC1G10 specification](https://www.ti.com/lit/ds/symlink/sn74lvc1g10.pdf#page=5) limits input transition time at 3.3 V ±0.3 V to 10 ns/V. A slow RC ramp at that input would also need conditioning. In the [illustrative packet test](delay.txt), ideal 150, 200 and 250 µs blanking hides 11, 13 and 15 of 24 finite 10 A peak, 60 kHz packets. This is a sensitivity test, separate from the RC corner model and from the fast OCP. It does not predict actual missed-fault probabilities. Keep protection direct until ring-down, false trips and fault coverage have independent evidence.

## U839 · Ask for the missing supply detail

The [Mean Well mechanical drawing, page 4](https://www.meanwell.com/Upload/PDF/MPM-30/MPM-30-SPEC.PDF#page=4) still leaves an unlabeled position. The [footprint mapping](../recovery/README.md) reserves an unplated hole there. Supplier position 2 differs from KiCad pad 2, which is neutral. Retain the reservation and hold footprint approval.

**Asked on 20 December, answered on 22 December 2026:** the position is not a physical pin. Hole, land, keepout and insulation details were not given; see U937 in the [decision log](../README.md). The longer draft below was not the text sent.

> For the through-hole MPM-30-24 without the ST suffix, does the unlabeled feature 5.5 mm from AC/L in your bottom view have a physical pin on current production units? Is it bonded to any input, output, shield or internal circuitry? Please confirm its operating and fault potential, required PCB land, drill, keepout and insulation distances, and provide the recommended top-view footprint and lead tolerances.

The [DigiKey observations](../unified/stock.tsv) returned on recheck were still 15 MPM-30-24 at 16:38:42 UTC and 11 MPM-20-15 at 06:14:39 UTC on 20 December. These cached observations do not reserve inventory. Recheck before any procurement decision. Qualify both supplies and contactors at the actual operating altitude and temperature.

## U840 · Reproduce the checks

[Electrical and placement tests](verified.txt) compare Atopile 0.2.69 with the KiCad XML and saved board. The schematic has 491 parts including K1 and K2, 281 nets and 1,456 terminals. The board has 489 parts plus 37 probes and 10 mechanical features. All 1,481 logical board-pin mutations were rejected. The 138 placement records, 22 connector contacts and external series link matched. KiCad schematic ERC returned zero errors and 74 warnings, comprising 60 isolated labels, 12 ground pin classifications and two missing Harness library links for the off-board contactors K1 and K2. These require review.

**Three independent KiCad 10.0.4 CLI runs on identical saved fills returned zero errors, zero warnings, zero opens and zero schematic parity issues.** [Run 1](native/cli-1.json), [run 2](native/cli-2.json) and [run 3](native/cli-3.json) agree after dropping the timestamps. The jobs used separate project and configuration copies, three threads each, all track errors, all severities and schematic parity. The PCB, project, schematic, rules, both tables, symbol and footprint libraries matched the archive after the checks. Two concurrent jobs logged application lock cleanup messages after writing their reports. The project settings are identical to U831. They ignore missing courtyards, off-center via endpoints, tuning profile geometry, footprint filters and footprint type mismatches. There are zero individual DRC exclusions. The [saved evidence hashes](native.sha256) bind the reports to the input hash lists.

The reviewer's report of zero errors, twelve warnings, zero opens and zero parity issues in 6 min 12 s belongs to the U831 placement archive. A separate local headless attempt on U831 failed with a Swift array index error after more than six minutes. A separate pcbnew WriteDRCReport attempt on Bench 1 stopped at a Pgm() assertion with a segmentation fault and produced no report. Only the three new CLI JSON files above support the Bench 1 verdict. Allow time for a full run. The three concurrent CLI jobs took approximately 9–10 minutes each here.

Run from this directory on macOS with KiCad 10.0.4, its pcbnew Python and local library tables, Rust 2021, Bash and jq.

```sh
bash check.sh --archive
bash drc.sh --saved
work=$(mktemp -d)
bash drc.sh "$work/native"
```

The archive check verifies the 81-file manifest and parent inputs, compares the Atopile patch and stored compiler output with fresh schematic and board exports, reconstructs the custom rules and runs ERC, geometry, routing measurements and the in-memory trace removal. The saved DRC command checks only existing reports. The last command runs live native board DRC in a new directory.

For a full rebuild, TEMPER_ROOT points at the original checkout with its pinned ps-integrate worktree. UV_CACHE_DIR must contain Atopile 0.2.69 and all dependencies for offline use. The full path runs the root baseline checks before and after the work, compiles the updated circuit, reconstructs the previous pre-route state, replaces the connectors, routes, refills, trims, refills again, reloads and checks [five exact output hashes](copper.sha256). To reproduce the archive as well, run the last line from this directory with the same macOS zip tools.

```sh
work=$(mktemp -d)
bash check.sh --rebuild "$TEMPER_ROOT" "$work/replay"
here=$PWD
(cd "$work/replay" && bash "$here/package.sh" board && shasum -a256 -c "$here/archive.sha256")
```

**Before any build decision**, qualify the current paths and terminations, bench fixture and guards, short-circuit protection, external sequencing and independent shutdown, wrong-mate and power-loss behavior, harness loading, supply isolation and thermal limits. Resolve the tank exceptions and remaining [mechanical and sourcing items](../unified/README.md). The footprint and net checks cannot establish those properties.
