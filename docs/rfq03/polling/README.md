# UI publication phase · U255–U257

The original root selects native-21 stage15b PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. Keep J4 disconnected and manufacturing on hold. This host study uses the [U246 queue](../expiry/README.md) in the INHIBITED diagnostic. No target code or task scheduling changed.

**Test a relative phase two ticks away from a Hall poll before considering waits or retries.** At the modeled 113 µs read offset, four of ten control phases tolerate a fixed one-tick error. None tolerates two ticks. Record actual GPIO, publication and control timestamps under load. Reject a phase-only solution if the measured timing cannot stay in the passing range.

## U255 · Locate the occupied part of the tick

The [pinned control loop](../phasefit/rates.sha256) polls the TCA9555 before RTD work, diagnostics and state handlers. Its [successful combined I²C read](io.sha256) at 400 kHz uses two address bytes, one register byte and two response bytes. Counting nine clocks per byte gives 112.5 µs of clock time. The 113 µs case rounds that up to a whole microsecond and assumes simultaneous starts. Software overhead, other work, timeout paths and unequal dispatch times can all change this relative offset.

The [instrumented replay](check.sh) brackets the publication lock in a private copy. Over ticks 320–1319, the existing SPI mock adds wire time and explicit delays. It rounds each 24-bit 5 MHz transfer up to 5 µs. The [trace](trace.tsv) counts transfers from the GPIO transaction to publication.

| Successful pass | Count | SPI transactions | Modeled µs |
|---|---:|---:|---:|
| Buttons only | 800 | 3 | 30 |
| Buttons and Hall | 199 | 35 | 478 |
| Buttons, Hall and TMP122 | 1 | 67 | 910 |

These are modeled costs. The mock advances one tick per iteration, omits software and lock costs and uses a fixed Hall conversion phase. The real UI task requests one tick of delay after its work. Rendering and bus contention can shift the next pass.

## U256 · Replay collisions without waiting

The [test](timing.c) calls one eligible button API every ten ticks. A read at or before the modeled publication time uses the last unlocked point before publication. A later read uses the first unlocked point afterward. This brackets the sampling guard and does not model the exact instruction within an SPI transfer. Both hooks see GPIO results. The [earlier controls](../input/README.md) separately test reads inside transactions. There is no delayed Start replay, second read or control-task wait.

At the end of tick 980, assert a 100-tick Start or Back press, a single turn or a one-tick Stop pulse in separate runs. Sweep the ten integer offsets of the consumer and six offsets inside the UI tick. Tick 1000 includes the slower temperature poll.

| Relative read time | Start, Back and turn seen, each | Latest first Start or Back, ticks from stimulus |
|---|---:|---:|
| 30 µs | 0/10 | No hit |
| 31, 113 or 478 µs | 8/10 | 24 |
| 479 µs | 10/10 | 30 |
| 911 µs | 10/10 | 24 |

At 479 µs one call still coincides with the combined Hall and temperature poll. Stop was observed within ten simulated ticks in each of 60 schedules. A separate 300 cases challenged an unconsumed Start with Back, failed GPIO, bad direction, Stop hidden by polarity or ordinary Stop at the first eligible read. Zero Starts passed then or while held afterward. These are API outcomes, with no state transition or device timing claim.

## U257 · Check a fixed phase assignment

At the 113 µs offset, the ten-tick reader and five-tick Hall poll coincide repeatedly at residues 0 and 5. The other eight residues delivered all tested clean actions. At residues 2, 3, 7 and 8, both neighboring residues also succeeded. A fixed launch error of ±2 ticks reaches a failing residue from every starting point. This comparison enumerates different fixed schedules. It provides no bound on drift during a run or on the response of a different control state. A 30 µs relative position defeats even the four preferred phases.

Run `sh docs/rfq03/polling/check.sh /Users/bennet/Desktop/temper` from the integration checkout. The runner verifies both hardware identities and the patched source, then compares the complete [pinned output](results.sha256) under AddressSanitizer and UndefinedBehaviorSanitizer.
