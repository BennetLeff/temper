# RFQ 03 local review · through U277

**Keep the quote unchanged and the boards disconnected.** Stage15b is the selected power board. Its J4 pin 1 supplies 15 V. R8-VIA expects BIAS_GOOD logic there. A straight cable is incompatible and opening that wire removes required feedback. The matching s57/U61 pin table belongs to a different power revision. The [decision log](README.md) records the distinction.

## 17 December 2026 · Current local result

The original root's `hardware/CURRENT.tsv` selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. Both identity checks verified all 69 inputs. The [original source list](originals.sha256) also matched. The controller study starts from the unchanged RFQ 03 R8-VIA. All modifications and image builds use disposable copies.

| Check | Earlier result | Latest result and limit |
|---|---|---|
| [Return projections](joined/README.md) | 16 UI, 7 J7 and 38 RTD nominal gaps at their respective controls | Zero on all three through +0.130 mm. All 22 analog projections retained. The farthest shared RTD stitch is still 7.034640 mm away. |
| [Rim sensor](rimreserve/README.md) | 0.172189 mm to the rail group and 11 nominal gaps on U217 | 0.295820 mm and zero nominal gaps. The rear first misses at +16 µm. At +130 µm there are 12 gaps. |
| [U4 stencil](scallop/README.md) | 7.970 µm minimum reserve with individually sized rectangles | 20.497 µm with shaped openings, 0.810000 mm² each. Confirm cut quality and paste transfer. |
| [J3 and adjacent parts](j3limit/README.md) | U193 guarantees 1.000405 mm at ±0.250° and 0.100 mm radial motion each | The revised group clears 44 comparisons with at least 1.006508 mm under the same assumptions. At ±0.320° only 1.000070 mm remains. A 0.327° pose fails. |
| [Historical R43 chassis](j3limit/fit.tsv) | 8 mm project screen | J3 has 7.211875 mm at the original mounts and 9.711875 mm if all six supports move forward 2.5 mm. Applies only to the s57/U61 overlay. |
| [J12 and J7](maskfit/README.md) | Rear mask gaps of 0.096227 and 0.101692 mm | 0.188155 and 0.180562 mm after moving J12 and the J7 supply via. J12 shifts 0.100 mm from the agreed center. [Expanded withdrawal](joinfit/README.md) leaves 1.144049 mm to C75. |
| [Via and paste contacts](joinart/README.md) | 198 / 186 on U126 | 193 / 181, all front. Closest rear paste and mask gaps are both 0.159439 mm. Keep all 1,328 vias filled and capped. |
| [UI input recovery](firmware-audit/README.md) | Back asserted for 1,514 stale observations with repeated misses. 30 of 50 stale knob steps accepted. | Zero for both cases with the isolated patch. A fresh press still registered. Require review before changing firmware. |
| [Hardware fit](fasteners/README.md) | Ten missing courtyards resolved on individual board copies | A1-Q1 and the WP2 cap-only coupon differ by 1.50 mm at H3. [Screw tip clearance](stack/README.md) falls to 0.14 mm against 0.30 mm required even if aligned. The R43 H5 model and BOM disagree by 0.6 mm. |
| [Panel separation](joinart/README.md) | 21 or 27 joints after separation | Nine if the supplier can support independent cuts and a 4 mm upper web. No fixture or process approval. |
| [Parts](availability/README.md) | 110 exact order codes | 108 covered fitted demand before loss. U14 and U21 showed zero at JLC. [Distributor records](shortages/README.md) identify a U14 lead. U21 remains short. |

**J3 and J12 remain on hold.** The [combined trial](joined/README.md) passed three KiCad runs, DFM and 22 layout checks. The two edits combine without overlapping changes across 8,447 item identities. [J3 routing](relief/README.md) leaves 1.213255 mm at the affected drill pair against 1.200 mm required. Both positive force and external negative sense exposure to digital routing increase. The rim channel is outside the 22-net test. Test sensor noise and confirm actual placement, plug travel and wire exit.

**The rim geometry still needs review.** The [four-segment edit](rimreserve/README.md) restores 0.195 mm clearance at the last In1 window. At 0.200 mm a nominal gap returns. The [first missed samples](rimreserve/samples.tsv) now occur at +16 µm on the rear, +42 µm on In2 and +86 µm on the front. In3 has no rim trace or pad. The In2 miss at +130 µm shrinks by 43.8% in area. At +125 µm the number of In2 regions increases from three to four even though their total area falls. Check process limits, fan proximity, return current and sensor noise.

**The [equal-area stencil trial](scallop/README.md) changed only front paste relative to U266.** Both profiles passed three KiCad checks, DFM and 22 layout checks. Under ±0.050° rotation and 0.050 mm radial motion, exported openings retain 20.497 µm at the land and 20.906 µm at the drills. Shaping the openings preserves 7.29 mm² total area while reducing the minimum web to 0.410 mm. The [rectangle bounds](windowshift/README.md) explain why shifting simpler openings cannot match that margin in the tested range. The [193 previously identified contacts](finegrid/contacts.tsv) remain under review, with 181 at paste and 12 between U4 openings. The earlier rectangular gap column applies only to U262.

**UI scheduling remains open.** The [compact queue](turntime/README.md) reduced ESP32-S3 UI state from 1,040 to 352 bytes. Its 100 ms lifetime and worst-case lock duration need review. [Staggering Hall polls](readphase/README.md) raises nominal traffic by about 5%. At the [113 µs modeled read offset](drift/README.md) with ±1 tick of adversarial jitter, 480 of 1,200 clean cases per action register on U260 and all 1,200 on U270. Some presses take 84 ticks. At ±2 ticks both versions lose all clean cases there. At 479 µs both capture all 1,200 at each tested jitter setting. All 7,200 Stop cases register in each version. Measure actual bus, publication and control timing before choosing a schedule.

**Include U8 in the film clearance check.** A hypothetical [Ø18 mm insulating disk](seat/README.md) at the Hall axis clears U8 by 0.280 mm and C16 by at least 0.455 mm at 0.20 mm installed build under the modeled support displacements. The model assumes an aligned new coupon. Electrical insulation, materials and adhesive remain unverified.

**Check mask and paste independently.** With ±0.050° rotation and 0.050 mm radial translation, [each rear layer](joinart/README.md) retains at least 0.034575 mm. Different-net rear paste clearance at rest drops from 0.345 to 0.330 mm. [Two-point limits](joinart/limits.tsv) assume rigid motion. One upper pattern remains lost relative to U168 across 736 panel combinations. All eight sites in the J10-only sequence remain viable in the model.

**Use a fresh model for H3.** [Relocating the pilot to +28 mm](tapfit/README.md) eliminates screw intrusion into a simplified A1-Q1 slab. The old and new bores overlap. Do not redrill the donor. At nominal sheet and die rise, the [rear shim trial](matching/README.md) covers 1.44–1.62 mm tab thickness with the exact 4 mm screw and the one-pitch assumption. Check all three seats, screw size, axial clearance and retention.

**Avoid regenerating the order from native fields.** The [metadata review](fieldcheck/README.md) found 25 drawing-number differences across 343 fitted controller references. Updating only the copy preserved 240 nets, 1,061 schematic nodes and identical IPC-D-356 data. Eight other display aliases remain separate.

**The selected board pair still fails the J4 test.** The additional [feedback leakage model](j4hold/README.md) applies only to archived s57 and RFQ 03 R8-VIA. In that model a 47 kΩ bridge could mimic the expected feedback at both sample times with U40 low. The host model did not demonstrate gate drive. Keep the hardware inhibit and evaluate any replacement pairing independently.

### Verification record

The audit checked 32 suite logs in batches with the image option. Earlier runs supply unchanged checks. The rim, shaped stencil, polling and read-offset trials ran separately with pinned inputs. The combined record includes 18 RFQ checks, seven stable power-board trials, the extended controller studies and six firmware configurations. Each firmware configuration passed 46 host tests normally and with ASan and UBSan. Each pair of ESP32-S3 INHIBITED builds matched byte for byte within the pair. The [original](images.sha256), [freshness](firmware-audit/images.sha256), [publication](samplebuild/images.sha256), [queue](queuebuild/images.sha256), [compact queue](turntime/images.sha256) and [staggered polling](phasebuild/images.sha256) trials have distinct application hashes. No device was flashed.

The [log audit](receipts/audit.rs) checked the batch logs against the [expected evidence](receipts/markers.tsv). The [collector fixtures](test-collector.sh) also checked serial and parallel ordering, failures in independent groups, reused output directories and altered reports. A pass means the expected result was reproduced, including known failures of fit, feedback or stock. The run did not order parts, install firmware or qualify hardware.

## Earlier controls through U137

The [mount trial](mounts/README.md) cleared all ten missing courtyard warnings and passed 18 checks and 56 artwork comparisons. The [U34.6 drill-to-mask gap](stencil/summary.txt) changed from −0.025 to +0.131215 mm. U135 cleared J7_SCK at the cost of 0.650679 mm of trace and left 38 nominal [RTD_SCK gaps](j7/gaps.tsv). The newer trial above supersedes that layout for review.

## U128–U129 comparison before the follow-up

| Screen | Starting point | U126 disposable controller | What still matters |
|---|---:|---:|---|
| [UI clock projection](returns/clocks.tsv) | 16 nominal gaps on four signal layers | 0 through +0.130 mm | 5.894 mm to the farthest UI return stitch. Measure noise during display activity. |
| [Analog projection](offset/planes.tsv) | 22 nets covered | All 22 retain +0.130 mm on front and In2 | RTD_SCK and J7_SCK remain separate with 38 and 7 nominal gaps. |
| [U50 pad 7](returns/gaps.tsv) | Drill center on land | Drill edge clears by 0.241859 mm | 198 other SMD contacts remain. Verify fill, cap and solder process. |
| [J3 to package](offset/budget.tsv), 0.080 mm each | 0.995875 mm | 1.006125 mm | Only 0.006125 mm above target. Fails at 0.100 mm per side. |
| [Analog drilled edges](offset/vias.tsv) | 1.207218 mm | 1.203102 mm | Reduced margin. The project screen is 1.200 mm. |
| [J3 to power PCB](offset/chassis/fit.tsv) on s57/U61 | 7.115875 mm at original mounts | 9.615875 mm with forward mounts | Original position misses the 8 mm screen. The alternative needs six shifted mounting features. |

The first five comparisons use U114 or its unchanged U100 placement as the starting point. The last row compares two mounting positions of the same shifted controller. Distances are geometric tests on local sources. They do not establish process yield, electrical isolation, operating limits or physical fit.

## Earlier checks exercised through U129

| Suite | Evidence and result |
|---|---|
| [coverage](coverage/README.md) | 18 fresh checks on the three quoted boards passed at project settings. Expanded rules reproduce 20 track warnings and 10 missing courtyards. The centered trial clears the 20. The remaining 10 are non-plated holes on UI and tab. The panel replay reproduced 110 archived stock observations. |
| [power](native/README.md) | Seven fresh stable DRC checks passed on separate trials. One was the s57 legend change, three were the s57 combined trial and three were the stage15b cleanup. The selected source still has its 15 warnings. Keep the 539 s57 legend conflicts and 27 assembly flags separate. |
| [integration](integration/README.md) | Matched 1,046 s57 schematic pins and 1,061 controller pins. All 16 historical J4 names agreed. The synthetic harness rejected 16 opens, 120 swaps, 120 bridges and three malformed records. It also rejected 234 unequal-net swaps applied to board and schematic together, 96 J4 mutations, crossed revisions and matching corruption on both ends. |
| [routing](routing/README.md) | Three refill round trips agreed. The R130 check rejected five altered geometry and plot records. |
| [harness](trunk/README.md) | Reproduced 146 records, 207 pairs and 13 poses. Connector and access holds remain. |
| [front](placement/README.md) and [margins](margins/README.md) | Rebuilt the placement controls, full CAD comparisons, original 0.080 mm failure and both R43 mounting patterns. |
| [controller](offset/README.md) | Rebuilt the route, failed-placement control and final trial. Stable 10.0.4 retained four project ignores. Both 10.99.0 passes had none. The trial matched the 22 layout checks, 5,694 plotted strokes, 1,328 via drills and 60 component holes. All 14 supply checks preserved exact U122 memberships and pair sets. The separate chassis replay measured the revised STEP geometry. |
| [offline](UI.md) | All 46 host tests passed normally and with AddressSanitizer and UndefinedBehaviorSanitizer. The Stop simulation caught 105 of 105 observed pulses across five phases. Historic controls intentionally reproduce earlier failures. The stage15b mismatch check succeeds only when it detects the conflict. |
| [images](images.sha256) | Two isolated INHIBITED ESP32-S3 builds matched each other and all four pinned hashes. The R8 compile guard rejected BENCH and COMMISSIONED. No device was flashed. |

## Run again

Start in the integration checkout on the Mac with the original worktrees. The [KiCad and CAD instructions](coverage/README.md) describe the required executables and inputs. Set `KICAD_DEV_CLI` to the pinned 10.99.0 executable. The coupon replay requires Rust, C++17, pdftotext and OpenCascade (tested with Homebrew 7.9.3). For all six pairs of image builds also activate [ESP-IDF 5.3.6 with Python 3.12](UI.md).

```sh
root=/Users/bennet/Desktop/temper
logs=$(mktemp -d)
RFQ03_PARALLEL=1 sh docs/rfq03/local.sh "$root" "$logs/results" --images
cat "$logs/results/status.tsv"
sh docs/rfq03/receipts/check.sh "$logs/results" --images
```

The parallel option runs the power, controller and remaining checks in three groups. Omit `RFQ03_PARALLEL=1` for serial execution. Omit `--images` from both commands to skip the six target suites. The [collector](local.sh) requires a new output directory, checks the hardware baseline at both ends and stores each suite's log separately. A failure remains visible, subsequent independent checks still run and the final exit status is nonzero. A missing baseline stops the run. The [collector test](test-collector.sh) uses disposable stand-ins to exercise failure propagation, reuse, log tampering and a failed baseline.

The [standalone geometry test](test-offset.sh) first reproduces the measured budget and then rejects seven changes to interval coverage, displacement limits and part identity. Run these fast checks without KiCad from the integration checkout.

```sh
sh docs/rfq03/test-offset.sh
sh docs/rfq03/test-collector.sh
```

## Joint review

1. Select a compatible board pair before creating any integration wiring. Keep the [J4 hold](interface/README.md) in force. Resolve [reset timing](history/README.md) and [fault clearing](coordination/README.md) for the selected design.
2. Check actual tolerance data against the J3 and drill margins. Review the forward mounts, cable travel, C53 routing departure, display, coax and two-sided process. Confirm the [remaining connector issues](connectors/README.md).
3. Reconcile the H3 pattern, thread engagement and H5 bearing area against the intended mechanical revision.
4. Recheck exact availability and loading allowances. Keep U21's A suffix and review its land geometry. No part substitutions, supplier communications, reservations or purchases were made.
