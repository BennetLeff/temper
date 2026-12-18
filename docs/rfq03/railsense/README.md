# U3 rail detection and recovery · U580–U582

**A passive divider can cover 3.150 V in the owner's 0–85 °C model. The 1 ms shutdown claim remains open.** A 120 Ω R27, 62 kΩ from SENSE to ground and the original nominal 1 µF C19 put the lowest calculated trip at 3.151498 V. The margin is only 1.498 mV. Keep this as an isolated circuit comparison. Component selection, board edits and manufacturing remain on hold.

The exact [compiled controller](../sourceboard/compiled.sha256) has U1 TPS62933FDRLR, R13/R14 at 22.1/7.06 kΩ and U3 TPS3703A4330DSERQ1. [The checked endpoints](../openanalog/components.tsv) show the existing R27 is 1 kΩ and there is no shunt resistor. CT and MR remain open. R28 pulls RESET to the 3.3 V supply. The original root still selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. Its J4.1 provides 15 V. Keep J4 disconnected. No powered tests.

## U580 · Separate the requested floor from the whole FMEA range

[The original controller calculation and FMEA](../margin/inputs.sha256) use a 3.135–3.465 V contract. The owner calculation in `tools/controller_calcs.py` lines 53–96 allocates at least 30 mV beyond the ripple peaks for slow excursions and more than 10 mV at undervoltage recovery. [TI TPS62933F, p. 6](https://www.ti.com/lit/ds/symlink/tps62933f.pdf#page=6) gives the 0.788–0.812 V FB row for 0–85 °C junction temperature. Include ±0.1% on each feedback resistor plus 25 ppm/K over 60 K. Reproduce the 15.375 V input, 450 kHz, 8 µH and 26.4 µF effective output assumptions. The resulting DC range is 3.242383–3.366554 V. Half of 7.685 mV peak-to-peak ripple on either side makes the comparison range **3.238540–3.370396 V**.

[TI TPS3703-Q1, pp. 3, 6–7 and 27](https://www.ti.com/lit/ds/symlink/tps3703-q1.pdf) specifies ±0.7% trip accuracy and up to 0.8% hysteresis. [The code sweep](results.tsv) evaluates nominal 3.3 V window options from 3% through 7% with the existing sense resistor. Code 4 can miss 3.150 V. Code 3 loses startup clearance by 12.169 mV at the low regulator corner. Wider codes exceed the owner contract. These are mathematical window choices without any assumption of orderability.

The [U575 warning](../openanalog/README.md) covers a larger problem than the 3.150 V endpoint. Guaranteeing a trip all the way to 3.190 V at the lowest undervoltage threshold forces the opposite tolerance corner to at least 3.190 × 1.007 / 0.993 = 3.234975 V. The 30 mV allowance caps it at 3.208540 V. For a guaranteed trip down to 3.410 V on the high side, the opposite corner can be at most 3.410 × 0.993 / 1.007 = 3.362592 V. It must instead reach 3.400396 V to preserve that allowance. **Neither complete FMEA band can be guaranteed by scaling this monitor**, even with exact passive ratios and zero sense current.

## U581 · Compare two dividers

Use [TI's external divider method, p. 20](https://www.ti.com/lit/ds/symlink/tps3703-q1.pdf#page=20). TI favors its 0.8 V variant for adjustable designs. This sensitivity study retains the fitted 3.3 V device and includes input loading. With current positive into SENSE, the rail threshold equals the pin threshold times (1 + R27 / shunt) plus input current times R27. Both resistors receive an independent ±2% total allowance. Use ±1.5 µA total SENSE current as a sensitivity assumption. The datasheet's 1.5 µA maximum is specified at 5 V. Neither its applicability near 3 V nor board leakage is established.

| Calculated quantity | 100 Ω and 56.2 kΩ | 120 Ω and 62 kΩ |
|---|---:|---:|
| Undervoltage trip range | 3.151055–3.196237 V | 3.151498–3.196786 V |
| Overvoltage trip range | 3.413655–3.462578 V | 3.414137–3.463170 V |
| Spare to low / high trips from the regulator band | 42.303 / 43.259 mV | 41.754 / 43.741 mV |
| Spare at low / high recovery | 16.735 / 15.948 mV | 16.181 / 16.426 mV |
| SENSE crossing bound after step to 3.150 V | 598.291 µs | 670.774 µs |
| SENSE crossing bound after step to 3.465 V | 508.234 µs | 647.455 µs |

These margins assume the documented regulator model. Feedback pin current, temperature outside the model, reference-ground differences and real excursions can consume them. Substituting only the wider 0.784–0.816 V FB row leaves **negative recovery margins** for the second divider and less than 30 mV trip clearance for both. That substitution is a stress comparison. It does not qualify either circuit at broader temperatures.

## U582 · Test timing and nuisance sensitivity

[The solver](rail.rs) starts each step at the opposite extreme of the normal rail. It combines the largest time constant, (R27 in parallel with the shunt) times C19, with the smallest threshold overdrive independently. It assumes 0.9–1.1 µF effective capacitance. The [ngspice comparison](step.cir) checks specific realizable corners. For 120 Ω and 62 kΩ it crosses the low and high thresholds in 651.452 and 647.404 µs. The larger bounds in the table cover independent extremes.

An illustrative 100 mV, 50 µs dip from the low normal corner crosses the 100 Ω circuit's earliest threshold for 2.833 µs in ngspice. This is an input excursion only. The 120 Ω circuit avoids crossing under the same disturbance with at least 4.047 mV calculated rail-equivalent margin for the assumed capacitance range. At 0.5 µF both lose that margin. For the second divider, keeping this dip out while reaching both target thresholds in 1 ms requires more than 0.78815 µF and less than 1.63989 µF by the conservative model. Verify C19 under DC bias, temperature and aging. This example does not define the true transient envelope.

At the shallowest 3.150 V fault the second divider provides about **0.047%** settled undervoltage overdrive. [TI, pp. 7 and 21](https://www.ti.com/lit/ds/symlink/tps3703-q1.pdf#page=7) specifies detection delay at 5% overdrive and describes slower response near threshold. The 30 µs maximum at that test point cannot be added as a guarantee here. The 7–13 ms CT-open interval applies to release. Confirm assertion at shallow overdrive, effective filter values, startup, ripple and load-step immunity, latch behavior and withdrawal through actual power interruption. No timing result here measures shutdown.

Run `sh docs/rfq03/railsense/check.sh "$TEMPER_ROOT" "$FROZEN"` from the integration checkout. [Hashes](results.sha256) bind the calculations, source evidence and passive circuit. The runner verifies original identities and seven compiled components. It rejects six circuit changes and two altered evidence records.
