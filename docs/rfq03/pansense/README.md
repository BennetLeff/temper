# Offline CT_ZC capture review · U469–U471

The original root's `hardware/CURRENT.tsv` selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. The separate RFQ 03 R8-VIA controller PCB is `6dc18e60b5d52bc079b11284bbcb4ebac08c07a96a4a2a672034d10ab7c0edea`. **Keep J4 disconnected.** Matching one capture pin cannot fix the 15 V conflict on J4.1. Manufacturing and powered operation remain on hold.

## U469 · Identify the usable evidence

The [fresh interface export](../interface/check.sh) verifies [seven endpoints](pins.tsv). Stage15b brings U12.1, the TLV3201 output, to J4.13. The R8-VIA schematic and PCB take J4.13 through R9 to U4.31. U43.1 also taps the connector net. The verified firmware binds CT_ZC to GPIO38, a rising-edge capture in group 0 with the HA reference. This establishes signal identity only.

The [pinned records](data.sha256) in the original `worktrees/fw-unified` checkout include the coil run and point CSVs. Both have headers and zero observations. The temper-coil-r1 readme describes a model. The F3 probe record describes exploratory simulations and explicitly declines a pre-start probe on the existing hardware. No qualifying paired physical pan and empty-coil capture data were found in this review.

There are two distinct paths. [U449](../lockbuild/README.md) denies pan probing when the legacy service is unavailable. The separate native acquisition code consults CT_ZC only with live pads and enough sensed current. It uses the phase evidence during operation. It cannot establish pan presence before Start. This study leaves U449 unchanged and calls neither a pulse provider nor a hardware output driver.

## U470 · Test the raw capture before trusting its timestamp

The [host replay](run.sh) uses the [U47 integrated source construction](../input/check.sh) and pins the [capture source and pin maps](../history/inputs.sha256) and [signal logic](../j4hold/firmware.sha256). It extracts the actual capture callback, channel window, phase decoder, CT_ZC reader and the binding's timestamp and phase checks. The [fixture](probe.c) substitutes memory records for the ESP32 channel calls, time, delay, lock and fault latch. The bridge planner supplies period and dead time numerically. There is no ESP-IDF peripheral access.

R8 uses the first CT edge and first HA rise, then stamps the read at window completion. A current completion time cannot date a delivered edge. Under synthetic callback replay, one CT edge or a previously delivered pair of logs can satisfy the phase check. The existing code independently catches missing channels, excessively late completion, a clock that predates acquisition and a lag below its configured floor. No stale interrupt on physical hardware was established.

The [offline validator](window.h) requires independent timing evidence before accepting an immutable record. It checks a trusted start and end on the same extended 80 MHz clock, contiguous window IDs, nonoverlap, successful channel status, observation age at most 2 ms from window start, and both complete edge streams. It compares every edge with the fixed-frequency pattern, including HA width and polarity, and requires at least two rises per channel. It rejects a full callback log as potentially truncated. The native phase conversion still applies. For this narrow trial only, the corrected lag also needs positive cosine.

The marker and extended time source are requirements of the offline format. The native read API does not supply them. The trial intentionally gives no timing tolerance to individual edge deviations. Real jitter, changing frequency, carrier polarity and capture delay need independent measurements. Rejecting one-tick drift demonstrates sensitivity and could cause false rejection on hardware.

## U471 · Require distinct observations in a half cycle

The [transcript](results.tsv) covers all 5,218 starting offsets across three requested frequencies with the capture counter wrapping in the window. The native and strict decoders agree with the expected synthetic lag for every clean offset. Out of 28 individual cases the two ordinary controls pass both checks, five challenges fail both, and 21 pass only the original phase check. These include missing metadata and artificial faults. The counts measure exercised cases, not error rates.

The seven streams use the real half-cycle accumulator and estimator with twelve synthetic slots 625 µs apart. The first four slots normally request phase. The fixture marks a half broken on a failed required capture and reports zero usable samples for failed closes. The native binding's four-reading threshold is a phase prerequisite only.

| Synthetic stream | R8 usable phase samples | Offline usable phase samples |
|---|---:|---:|
| Clean | 4 | 4 |
| Same edge logs replayed at subsequent reads | 4 | 0 |
| One CT edge per window | 4 | 0 |
| Only three phase requests | 3 | 3 |
| No independent timing marker | 4 | 0 |
| Fourth CT capture missing | 0 | 0 |
| Every replayed edge rewritten to the expected new tick | 4 | 4 |

Rewriting every tick to agree with the timing markers defeats both decoders. A group of internally consistent fabricated records is indistinguishable here from a clean synthetic signal. Independent acquisition provenance, timing validation and labeled physical observations are still needed. Neither decoder makes a pan classification in this experiment.

From the integration checkout with the original Mac worktrees available, run `sh docs/rfq03/pansense/check.sh /Users/bennet/Desktop/temper`. The runner checks both original identities, rebuilds in temporary storage, uses ASan and UBSan and compares the complete result. No device was flashed.
