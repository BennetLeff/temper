# RFQ 03 local review · through U172

**Keep the quote unchanged and the boards disconnected.** Stage15b is the selected power board. Its J4 pin 1 supplies 15 V. R8-VIA expects BIAS_GOOD logic there. A straight cable is incompatible and opening that wire removes required feedback. The matching s57/U61 pin table belongs to a different power revision. The [decision log](README.md) records the distinction.

## 17 December 2026 · Current local result

The original root's `hardware/CURRENT.tsv` selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. Both identity checks verified all 69 inputs. The [original source list](originals.sha256) also matched. The controller study starts from the unchanged RFQ 03 R8-VIA. All modifications and image builds use disposable copies.

| Check | Earlier result | Latest result and limit |
|---|---|---|
| [Return projections](combined/README.md) | 16 UI, 7 J7 and 38 RTD nominal gaps at their respective controls | Zero on all three through +0.130 mm. All 22 analog projections retained. The farthest shared RTD stitch is still 7.034640 mm away. |
| [J3 and adjacent parts](backvias/README.md) | 0.966125 mm D3/J3 with 0.100 mm translation per part | 1.010 mm minimum over the placement checks with the same translation allowance. The result excludes rotation. |
| [Chassis](backvias/fit.tsv) | 8 mm project screen | Original mounts give 7.193875 mm. Forward mounts give 9.693875 mm in the modeled assembly. The forward case moves six supports. |
| [Via-to-SMD and paste contacts](rear/README.md) | 198 / 186 on U126 | 193 / 181, all on the front. No nominal rear contact. Keep fill and cap for all 1,328 vias and check actual registration. |
| [UI input recovery](firmware-audit/README.md) | Back asserted for 1,514 stale observations with repeated misses. 30 of 50 stale knob steps accepted. | Zero for both cases with the isolated patch. A fresh press still registered. Require review before changing firmware. |
| [Hardware fit](fasteners/README.md) | Ten missing courtyards resolved on individual board copies | A1-Q1 and the WP2 cap-only coupon differ by 1.50 mm at H3. The R43 H5 screw model and BOM disagree by 0.6 mm. These comparisons use specific mechanical revisions. |
| [Panel separation](webs/README.md) | 21 or 27 joints after separation | Nine if the supplier can support independent cuts and a 4 mm upper web. No fixture or process approval. |
| [Parts](availability/README.md) | 110 exact order codes | 108 covered fitted demand before loss. U14 and U21 showed zero at JLC. [Distributor records](shortages/README.md) identify a U14 lead. U21 remains short. |

**The selected board pair still fails the J4 test.** The additional [feedback leakage model](j4hold/README.md) applies only to archived s57 and RFQ 03 R8-VIA. In that model a 47 kΩ bridge could mimic the expected feedback at both sample times with U40 low. The host model did not demonstrate gate drive. Keep the hardware inhibit and evaluate any replacement pairing independently.

### Verification record

The 16 suite logs were collected in batches. They include 18 RFQ checks, seven fresh stable power-board trials, the full [extended controller reconstruction](extended.sh), the hardware holds and both firmware configurations. Each configuration passed 46 host tests normally and with ASan and UBSan. Two independent INHIBITED builds per configuration matched byte for byte within the pair. The [original image](images.sha256) and [trial image](firmware-audit/images.sha256) have different application hashes.

The [log audit](receipts/audit.rs) verified the recorded checkpoints on the batch logs. The [collector fixtures](test-collector.sh) also checked serial and parallel ordering, failures in independent groups, reused output directories and altered reports. A pass means the expected result was reproduced, including known failures of fit, feedback or stock. The run did not order parts, install firmware or qualify hardware.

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

Start in the integration checkout on the Mac with the original worktrees. The [KiCad and CAD instructions](coverage/README.md) describe the required executables and inputs. Set `KICAD_DEV_CLI` to the pinned 10.99.0 executable. For both pairs of image builds also activate [ESP-IDF 5.3.6 with Python 3.12](UI.md).

```sh
root=/Users/bennet/Desktop/temper
logs=$(mktemp -d)
RFQ03_PARALLEL=1 sh docs/rfq03/local.sh "$root" "$logs/results" --images
cat "$logs/results/status.tsv"
sh docs/rfq03/receipts/check.sh "$logs/results" --images
```

Omit `RFQ03_PARALLEL=1` for serial execution. Omit `--images` from both commands to skip the two target suites. The [collector](local.sh) requires a new output directory, checks the hardware baseline at both ends and stores each suite's log separately. A failure remains visible, subsequent independent checks still run and the final exit status is nonzero. A missing baseline stops the run. The [collector test](test-collector.sh) uses disposable stand-ins to exercise failure propagation, reuse, log tampering and a failed baseline.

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
