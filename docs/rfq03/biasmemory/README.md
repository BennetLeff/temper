# Stage15b bias fault recovery · U677–U679

The original root's `hardware/CURRENT.tsv` selects native-21 stage15b PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. Keep J4 disconnected and powered tests and manufacturing on hold.

**While PERMIT stays high, the local bias inhibit can clear without a new request.** Recovery of the bias flag alone can return both DIS inputs to their permissive level. Whether switching resumes depends on the controller, PWM, supplies and driver state. No physical gate pulse or coil current was measured.

## U677 · Check where fault history could be stored

The [native replay](native.sh) reruns the [stage15b interface check](../biaspath/README.md) with KiCad 10.0.4 and pcbnew. The 297 endpoint comparisons cover the three bias flags, PERMIT branches and separate bus fault output. The resolved owner records identify R126 as 0603WAF1002T5E, 10 kΩ, and C143 as C0603C102J5GACTU, 1 nF. The original order, R8-VIA board and selected board hashes passed. The archive is unchanged.

- U25 [ORs the three flags](https://www.ti.com/lit/ds/symlink/sn74lvc1g332.pdf). Its output drives R126 and C143. [U40](https://www.ti.com/lit/ds/symlink/sn74lvc1g17.pdf) has hysteresis and a noninverting output.
- [U22 and U23](https://www.ti.com/lit/ds/symlink/sn74lvc1g32.pdf) each OR that output with one PERMIT-derived disable. With functioning logic and high PERMIT, both disables follow U40 after settling. The [UCC21550 §7.4.1](https://www.ti.com/lit/ds/symlink/ucc21550.pdf#page=25) specifies high DIS as disabling both outputs, with VCCI above its undervoltage threshold.
- U13 combines the isolated bus and two overcurrent flags. J4.10 carries that result. It does not carry U40. Neither a direct local U13 veto nor retained bias history appears on these traced paths. The controller could withdraw PERMIT in a matched design. Holding it high here isolates the local behavior.

## U678 · Compare the pulse model with ngspice

Start at the output of U25. The [Rust calculation](sweep.rs) carries the capacitor voltage across every segment. For a constant level V, the next voltage is V plus the difference between initial voltage and V times exp(−duration/RC). Retain the previous Schmitt state between thresholds.

The [ngspice control](filter.cir) drives the explicit resistor and capacitor with 0.1 ns edges. A hysteretic switch represents U40. All 21 comparisons agreed on whether an assertion occurred, the peak within 0.1 mV, and the first rising and last falling crossings within 3 ns when present. The simulation checks the final quiet interval too. A missing crossing is marked −1 in the [results](results.txt).

Use an ideal 0–3 V source and the 3 V threshold table only. The two illustrative rising/falling pairs are 1.48/0.89 and 1.92/1.20 V. The hysteresis widths are within the 0.51–0.83 V row. Pair each with 9.9 or 10.1 kΩ and 950 or 1,050 pF. This is an eight-case sensitivity test. The threshold pairs have no characterized correlation. The resistance and capacitance variations are assumptions. Applying the 3 V results to a 3.3 V system would require new evidence.

| Input at U25 | Result at the filter |
|---|---|
| One 4 µs pulse from zero | No assertion at any of the eight corners |
| One 25 µs pulse from zero | Crossing 6.394–10.835 µs after the rise. Release 7.934–11.832 µs after the fall at all eight corners |
| Three 4 µs pulses with 1 µs gaps, nominal RC and upper threshold pair | Peak 1.952770 V. One assertion |
| Same pulses with 10 µs gaps | Peak 1.293078 V. No assertion |

## U679 · Retain short and repeated disturbances

The grid covers 100 widths from 0.25 to 25 µs, 120 gaps from 0.25 to 30 µs and one through twelve pulses at each corner. Of 1,152,000 histories, 851,374 reach the rising threshold and 550,466 assert more than once. The last peak also matches the independent geometric-series expression within 1e−12 V. Different gap values duplicate single-pulse histories. These counts describe this grid only. The [two-path replay](../dualveto/README.md) includes an example where successive pulses originate in different domains.

The model excludes comparator and isolator delays, logic output impedance, input current, common-mode transients, board loading and real supply loss. Short disturbances may be noise. Raw trips need nuisance-trip and pulse-capture qualification. No tolerable shutdown interval follows from this calculation.

Run the numerical check from the integration checkout with Rust and ngspice 45.2. The second command also needs Node and the Mac worktrees.

```sh
sh docs/rfq03/biasmemory/check.sh
sh docs/rfq03/biasmemory/native.sh /Users/bennet/Desktop/temper
```
