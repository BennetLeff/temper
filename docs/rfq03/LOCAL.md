# RFQ 03 local review · U128–U129

**Keep the quote unchanged and the boards disconnected.** Stage15b is the selected power board. Its J4 pin 1 supplies 15 V. R8-VIA expects BIAS_GOOD logic there. A straight cable is incompatible and opening that wire removes required feedback. The matching s57/U61 pin table belongs to a different power revision. The [decision log](README.md) records the distinction.

## What changed in this pass

| Screen | Starting point | Latest disposable controller | What still matters |
|---|---:|---:|---|
| [UI clock projection](returns/clocks.tsv) | 16 nominal gaps on four signal layers | 0 through +0.130 mm | 5.894 mm to the farthest UI return stitch. Measure noise during display activity. |
| [Analog projection](offset/planes.tsv) | 22 nets covered | All 22 retain +0.130 mm on front and In2 | RTD_SCK and J7_SCK remain separate with 38 and 7 nominal gaps. |
| [U50 pad 7](returns/gaps.tsv) | Drill center on land | Drill edge clears by 0.241859 mm | 198 other SMD contacts remain. Verify fill, cap and solder process. |
| [J3 to package](offset/budget.tsv), 0.080 mm each | 0.995875 mm | 1.006125 mm | Only 0.006125 mm above target. Fails at 0.100 mm per side. |
| [Analog drilled edges](offset/vias.tsv) | 1.207218 mm | 1.203102 mm | Reduced margin. The project screen is 1.200 mm. |
| [J3 to power PCB](offset/chassis/fit.tsv) on s57/U61 | 7.115875 mm at original mounts | 9.615875 mm with forward mounts | Original position misses the 8 mm screen. The alternative needs six shifted mounting features. |

The first five comparisons use U114 or its unchanged U100 placement as the starting point. The last row compares two mounting positions of the same shifted controller. Distances are geometric tests on local sources. They do not establish process yield, electrical isolation, operating limits or physical fit.

## Checks exercised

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

Start in the integration checkout on the Mac with the original worktrees. The [KiCad and CAD instructions](coverage/README.md) describe the required executables and inputs. Set `KICAD_DEV_CLI` to the pinned 10.99.0 executable. For the two image builds also activate [ESP-IDF 5.3.6 with Python 3.12](UI.md).

```sh
root=/Users/bennet/Desktop/temper
logs=$(mktemp -d)
sh docs/rfq03/local.sh "$root" "$logs/results" --images
cat "$logs/results/status.tsv"
(cd "$logs/results" && shasum -a 256 -c checks.sha256)
```

Omitting `--images` skips only the target image builds. The [collector](local.sh) requires a new output directory, checks the hardware baseline at both ends and stores each suite's log separately. A failure remains visible, subsequent independent checks still run and the final exit status is nonzero. A missing baseline stops the run. The [collector test](test-collector.sh) uses disposable stand-ins to exercise failure propagation, reuse, log tampering and a failed baseline.

This pass ran the suites in batches while the collector was being built. The controller rebuild and the chassis overlay ran separately. The combined runner was checked with fixtures. The [decision log](README.md) records which changes were retained and why.

The [standalone geometry test](test-offset.sh) first reproduces the measured budget and then rejects seven changes to interval coverage, displacement limits and part identity. Run these fast checks without KiCad from the integration checkout.

```sh
sh docs/rfq03/test-offset.sh
sh docs/rfq03/test-collector.sh
```

## Joint review

1. Select a compatible board pair before creating any integration wiring. Keep the [J4 hold](interface/README.md) in force. Resolve [reset timing](history/README.md) and [fault clearing](coordination/README.md) for the selected design.
2. Check actual tolerance data against the J3 and drill margins. Review the forward mounts, cable travel, C53 routing departure, display, coax and two-sided process. Confirm the [remaining connector issues](connectors/README.md).
3. Recheck exact availability of controller U14 and U21. The [last captured supplier evidence](parts/README.md) showed zero JLC stock. No live stock refresh, substitution, allocation, supplier contact or purchase was made in this pass.
