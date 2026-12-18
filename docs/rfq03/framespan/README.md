# Feedback timing and withdrawal · U592–U594

**Keep J4 disconnected and manufacturing on hold.** The selected native-21 stage15b PCB remains `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. It supplies 15 V at J4.1 and has no qualified J16 transmitter. These simulations combine the [proposed floating pair](../j16bias/README.md) with [two offline timing models](../edgeframe/README.md) and the [simulated R8 handoff](../runproof/README.md). They require a new matched transmitter and receiver. Nothing runs on a device.

## U592 · Separate PERMIT arrival from transmitter startup

The older test allocated 50 µs to launch, measured from the command. The observer separately allows PERMIT to arrive by 50 µs. The transmitter can take up to 50 µs **after PERMIT** to see qualified inputs. [This comparison](windows.c) sweeps both delays independently in 1 µs steps, applies a 0.99, 1 or 1.01 scale to the edge offsets and independently assigns each of six edges zero or maximum propagation delay. The rise and fall limits are the [180 µs and 50 µs screens](../j16limit/README.md). Capture samples every 10 µs relative to the observed command and the first HIGH must follow time zero.

| Observer and matching generator | Combined launch delay ≤50 µs | Full 0–100 µs sweep | Other timing format |
|---|---:|---:|---:|
| U479 | 254,592 / 254,592 | 378,494 / 499,392 | 0 / 499,392 |
| Revised | 254,592 / 254,592 | 499,392 / 499,392 | 0 / 499,392 |

These are tests of the stated hypothetical delay ranges. No probability or measured arrival time follows. The original trial still passes its original scope.

## U593 · Shorten the longest wait

Preserve the first 350 µs HIGH and 200 µs LOW. To protect the existing 2,000–2,009 µs decision interval, screen for the last sampled rise by 1,980 µs and the next fall strictly after 2,009 µs. On a 10 µs design grid only a 1,680 µs period meets both limits. The latest physical rise in the assumed model is 1,680 × 1.01 + 100 + 180 = 1,976.8 µs. The earliest fall is (1,680 + 350) × 0.99 = 2,009.7 µs. The latter leaves only 0.7 µs beyond the latest integer decision tick.

The remaining 1,130 µs are split into a 630 µs HIGH and a 500 µs LOW. This uniquely minimizes the greater of the two sampled widths on the same grid. The larger bounds round up to 690 µs for each. The [trial overlay](timing.patch) also keeps the active observer's phase counter between five and eight after admission. A long capture cannot wrap into the startup checks. All 401 observations still have to arrive in sequence with the same attempt identity. A separate running clock must continue checking freshness.

| Phase | Sampled width accepted, µs |
|---|---:|
| First HIGH | 160–410 |
| First LOW | 140–390 |
| Second HIGH | 440–690 |
| Second LOW | 440–690 |

The two rising intervals must alternate between 360–740 and 930–1,330 µs. Every tested constant, single rise and constant-period train fails. A perfect imitation and a level held HIGH after the last valid rise can still pass admission.

## U594 · Apply the new timing to the modeled line and simulated firmware

[The runner](run.sh) compares the generated drive with the ngspice stimulus. It checks five channels with 2, 4 and 5 nF, 39 or 47 kΩ leakage and four or five pull-up sections. The 5 nF point is a stress test beyond the 4 nF proposed feedback load. All 12 waveforms agree with the independent calculation at 1,005 points each within 10 µV on this run. The intact and leaky paths pass at all 101 fixed thresholds. The lost, open and hard-bridge channels fail at all 101. No threshold sweep characterizes the physical receiver in its undefined range.

The sanitized simulated firmware consumes the nominal 4 nF, five-section trace sampled at 1.65 V, repeating the measured portion of the simulated period. All 840 loss cases across 168 phases latched without repeat start. The [sampled withdrawal](results.txt) fell from 1,040 µs to 700 µs in these trials. The separate transmitter model injected 3,360 one-tick losses between samples and on them. The longest observed interval was 709 µs. The latter model uses discrete logic with no analog delay. Neither number measures physical shutdown or the separate [U3 rail deadline](../railsense/README.md).

All 20 previous handoff outcomes remain, including an output release when a fault arrives during the call. Keep local disable independent. A real design still needs an independent clock and veto, qualified source, rail and return supervision, hardware capture, electrical and noise limits, asynchronous fault tests and an allowable end-to-end latency.

From the integration checkout run `sh docs/rfq03/framespan/check.sh "$TEMPER_ROOT"`. The trial patches only disposable copies and retains the original firmware identity checks.
