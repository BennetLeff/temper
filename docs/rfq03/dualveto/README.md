# Keep a fault active after its source clears · U680–U684

The original root's `hardware/CURRENT.tsv` selects native-21 stage15b PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. The comparison starts at the [verified stage15b signals](../biasmemory/README.md). The additional gates, memories, authorization signals and timers exist only in simulation. Keep J4 disconnected and powered testing and manufacturing on hold.

**The trial retains the trip, but independent authorization is still essential.** Matching false approvals can pass. A late withdrawal can reach the veto after permission has already appeared. Neither timing nor common-cause coverage is qualified.

## U680 · Compare the same fault at both legs

The [XSPICE deck](veto.inc) holds a synthetic input request high to expose any interval of permission. It considers one input per driver in isolation. It never drives a device. The reference implements U25, the 10 kΩ and 1 nF filter, idealized U40, U22 and U23, plus the separate U13 output. It assumes functioning logic and an ideal PERMIT inversion. There is no R8 connection or controller reaction in this model.

The trial keeps those two local inhibits and adds two ways to block a request.

| Path | Inputs | Effect |
|---|---|---|
| A | U25 before the filter, U13, U40, PERMIT and both guard levels | Hold both DIS controls high until a new A approval |
| B | The three bias flags and three bus or current flags individually, U40, PERMIT and both guards | Suppress the modeled PWM input until a new B approval |

A trip clears each applicable memory asynchronously. Both paths require a separate rising approval edge after the clear. Holding an old command high across recovery cannot create another edge. Invalidating either guard clears both memories so two attempts separated by that loss cannot combine. The source of each guard and approval is an external assumption. Neither the [U672 return check](../gatecheck/README.md) nor the selected board produces these four qualified inputs. The deck does not implement the separate [continuous health and reset constraints](../resetproof/README.md).

In the [waveform tests](traces.rs) a 25 µs indication from any of the three bias domains asserts both reference disables and then releases them while PERMIT stays high. The separate U13 output remains low. Each isolated bus or CT flag raises U13 without changing the reference disables under that forced PERMIT. The trial withholds authorization after all six indications and after either guard loss. The 40 ns and 4 µs bias inputs trip only the proposed path in the single-pulse examples. Alternating 4 µs pulses across three domains also cross the original filter threshold.

## U681 · Bypass one path at a time

Force the DIS contribution permissive, then restore it and force the PWM contribution permissive. Each time, inject the six individual flags and two guard losses for 1 µs after a successful grant. In **16 of 16** cases, both modeled requests were low from 100 ns after injection and stayed low through recovery. Forcing both contributions permissive leaves both requests admitted in **8 of 8** controls. This test changes the last logic combination only. It gives no coverage for arbitrary electrical shorts, a shared source that hides the fault, or a driver failure. Both paths depend on several of the same signals.

## U682 · Reproduce the late withdrawal

Place the two approval edges at simulation time 3 µs. Translate the [U673 counterexample](../gatecheck/README.md) to the same relative time, with loss 500 ns before both edges. Drive the guard low only after the assumed detection and transport delay.

| Delay to guard input | Peak permission at both legs |
|---|---|
| 0, 250 or 490 ns | 0 V |
| 500 ns | 0 V in this model's simultaneous event ordering |
| 510, 750 or 1,000 ns | 3 V |

The direct offset scan also sees a high at +3 ns. No physical tolerance follows from these adjacent examples. The gate delays are assumed, the logic threshold is ideal, and simulator tie ordering cannot establish setup, recovery or removal margins. A high here represents possible permission. It does not measure a switching pulse or energy. Even an independent veto needs a separately justified latest permissible response.

## U683 · Find stale approvals

With the guards high, an A edge at 3 µs and a B edge at 63 µs combine successfully in the untimed trial. A forced guard expiry at 13 µs prevents this. A miss on either side cannot be left pending indefinitely. Conversely, simultaneous false commands with valid guards have the same electrical history as the healthy control. No mismatch timer can distinguish them.

## U684 · Expire an unmatched approval in the model

The [additional circuit](timeout.inc) compares the two stored approvals. A difference charges two nominal 6.8 kΩ and 1 nF networks. Either high threshold trips both paths and sets a lockout until PERMIT falls. The [timer runner](timeout.rs) uses the two U678 threshold pairs and the fast and slow RC combinations. Charging from zero reaches the illustrative thresholds after 4.348 and 7.368 µs respectively, before logic delays. These are deliberately chosen diagnostic values. They do not define the system deadline.

Both approval orders passed at 0, 2 and 4 µs separation. Both failed at 8, 10 and 60 µs at each corner. A later pair of commands with PERMIT held high could not undo expiry. A separate example with PERMIT low from 24 to 56 µs then two fresh edges at 62 and 64 µs passed. Either timer alone blocked the stale example. Defeating both restored it. The mismatch detector, final lockout logic, supply and external signals remain shared. Residual charge, timer races near the decision, short PERMIT gaps, power sequencing and fault coverage require further review.

## Replay and measurement limits

Run `sh docs/rfq03/dualveto/check.sh` with Rust and ngspice 45.2 including XSPICE. The [101 simulations](results.txt) run twice with 5 ns and 1 ns maximum steps. Each run checks both legs. The transcripts must match. A measurement with no time samples can report zero at time zero. Every extrema window exceeds the maximum step and the runner rejects extrema outside their requested window. The check also requires eight deliberately changed circuits to fail for the expected signal.

For all 15 offline groups run `sh docs/rfq03/dualveto/review.sh` in the integration checkout. In addition to the [earlier dependencies](../gapframe/README.md), use Python 3.11 or later and Rust 1.84 or later. Run [native.sh](../biasmemory/native.sh) separately with the original root to bind the model to the selected PCB and owner values. This does not replay the earlier 97 suites.
