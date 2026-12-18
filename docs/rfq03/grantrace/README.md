# Guard withdrawal measured against the healthy grant · U709–U711

The original root’s `hardware/CURRENT.tsv` selects native-21 stage15b PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. Both baseline checks passed. These are simulations of the hypothetical [two-path trial](../pairvote/README.md) only. Keep J4 disconnected. Powered tests and manufacturing remain on hold.

**A guard that arrived 3 ns before the healthy grant still allowed a 4.5 ns pulse on both modeled permission signals.** Extending startup from two to six edges moved the grant but gave the same pulse in this experiment.

## U709 · Measure the healthy grant

The [runner](race.rs) imports the Sample variant with the slow mismatch timer. A synthetic request stays high. PERMIT rises at 1 µs, both approvals rise at 3 µs and the two clocks have periods of 250 and 263 ns. Each extra qualification stage uses its own path’s clock and the same asynchronous clear as that path’s other stages. The clocks are healthy throughout. This experiment isolates the grant race and does not implement a clock monitor.

| Rising edges required | No bypass | DIS bypassed | PWM mask bypassed |
|---|---:|---:|---:|
| 2 | 3,508.6 ns | 3,508.6 ns | 3,303.6 ns |
| 6 | 4,560.6 ns | 4,560.6 ns | 4,303.6 ns |

The times are the interpolated 1.5 V crossings of the two 0–3 V observation bridges. Both legs must agree. The mask bypass leaves only the earlier DIS path to withhold permission.

## U710 · Hold the loss 500 ns before the observed crossing

For each configuration, measure the unperturbed grant G and place the hypothetical loss at G − 500 ns. The guard B voltage falls over 0.1 ns with midpoint at G − 500 ns + D. D represents detection and transport outside the model. The guard remains low for the rest of the 6.6 µs trace. The original fault has no other path to the logic. The loss moves with the healthy grant, so this does not represent a fixed fault instant across configurations.

| D | Guard arrival relative to G | Pulse width on each leg |
|---:|---:|---:|
| 0, 250, 490 ns | −500, −250, −10 ns | No pulse |
| 497 ns | −3 ns | 4.5 ns |
| 500 ns | 0 ns | 7.5 ns |
| 510 ns | +10 ns | 17.5 ns |
| 750, 900 ns | +250, +400 ns | 257.5, 407.5 ns |
| 1,100, 1,300 ns | +600, +800 ns | 607.5, 807.5 ns |

## U711 · Check every transition

The [results](results.tsv) contain 42 transient grants and 18 suppressed cases across the six configurations. Width zero denotes a peak below 0.01 V. Each pulse must exceed 2.99 V, cross 1.5 V exactly twice and finish below 0.01 V. The runner checks the time grid, guard arrival, healthy transition count and expected clock edge. At the resolved pulses the output falls about 7.5 ns after the guard midpoint. The simulator includes assumed logic and bridge delays. A comparison of input times alone omits this delay.

Run `sh docs/rfq03/grantrace/check.sh` from the integration checkout with Rust and ngspice 45.2 including XSPICE. Six healthy traces and 60 withdrawals run at both 1 ns and 0.25 ns maximum steps. The reported results must match to the displayed precision. The probes give no physical minimum pulse width, propagation guarantee, gate-driver switching evidence or damage threshold. Neither 490 ns nor any other delay here qualifies a shutdown deadline.
