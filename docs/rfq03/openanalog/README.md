# Review of 12 analog and supply labels · U574–U576

**Leave the warnings visible.** The [12 reviewed pins](pins.tsv) have documented open configurations or match an example application. Two are factory test pins that must stay open. No missing wire is established here. The 1 ms interpretation of the rail monitor needs correction, and RMS performance remains unverified.

This is the [compiled split-controller trial](../sourceboard/trial.sha256), schematic SHA-256 `0084e33bfd5ccd8da228e9ea1153a69283685148a09d5b1b9b6c504a51cd87b9`. The original root selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. J4.1 still carries 15 V on stage15b. Keep the boards disconnected and manufacturing on hold.

## U574 · Three frequency selections

[The reader](analog.rs) matches all 1,063 pin connections from the [frozen compiler output](../sourceboard/compiled.sha256) to a fresh KiCad export with only the documented J4.1 label translation. It verifies the 28 [ERC label identities](../sourceboard/singletons.tsv) then checks each assigned pin is alone on its net. The [40 component records](components.tsv) use the compiler instance address, resolved MPN, designator in the BOM and KiCad Value, MPN and SourceInstance. This matters because the raw netlist library aliases name the F variant for U2 and U51 and a TLV3201 comparator for U29. The resolved parts and KiCad sheet agree on the actual choices below.

[TI TPS6293x, SLUSEA4D, pp. 3–7](https://www.ti.com/lit/ds/symlink/tps62933.pdf) permits RT pin 1 to float for a 500 kHz nominal center frequency with 450–550 kHz limits. The F variant forces continuous conduction. The ordinary part can skip pulses at light load. C2, C11 and C120 each connect 10 nF from the respective SS pin 7 to ground.

| Part | Observed network | [Calculated result](results.tsv) |
|---|---|---|
| U1 TPS62933FDRLR | R13/R14 at 22.1/7.06 kΩ | 3.304 V nominal, 3.233–3.375 V static |
| U2 TPS62933DRLR | R23/R24 at 140/11.5 kΩ with GPIO46 injection via R21 and R22 | 12.179 V driven LOW, 6.429 V at 85% and 5.415 V held HIGH |
| U51 TPS62933DRLR | R152/R153 at 140/10 kΩ | 12.000 V nominal, 11.738–12.263 V static |

The static intervals combine ±0.1% resistors with TI's 0.784–0.816 V FB range for −40 to 150 °C junction temperature. U2 uses ideal PWM averaging, nominal resistors, a 3.3 V drive and 0.8 V FB. With a high-impedance GPIO and only R20 pulling it down, the estimate is 11.205 V. A stuck HIGH falls below the 5.5 V blower floor in the [controller's C28 decision](../margin/inputs.sha256). The checked firmware header caps requested duty at 85%. These calculations omit startup, pin leakage, ripple, saturation, dropout, temperature drift of passives and load response.

## U575 · Supervisor delays and thresholds

[TI TPS3703-Q1, SBVS344D, pp. 3–7 and 18](https://www.ti.com/lit/ds/symlink/tps3703-q1.pdf) permits U3.6 MR to float with an internal pull-up. U3.3 CT open selects **7–13 ms recovery** for the A variant. U3.4 RESET has a 10 kΩ pull-up through R28. The 3.3 V, ±4% window gives 3.168 and 3.432 V nominal trips. Applying ±0.7% threshold accuracy and up to 0.8% hysteresis leaves only 5.264 mV between the high end of the U1 static calculation and the earliest overvoltage recovery threshold. The 0.15 µA FB leakage entry in TI's converter table is typical. Even that magnitude through R13 represents about 3.3 mV. A guaranteed recovery margin needs more evidence.

**R27 and C19 cannot establish a 1 ms detection deadline.** At nominal 1 kΩ and 1 µF the time constant is 1 ms. After an ideal step from 3.30 to 3.14 V the SENSE node still reads 3.199 V after 1 ms. It reaches the nominal undervoltage threshold after **1.743 ms**, before any internal or downstream delay. This counterexample assumes zero SENSE current. At 3.150 V, inside the controller FMEA range, a unit at the low undervoltage threshold of 3.145824 V might never trip even after settling. The receiver timing table specifies propagation under 5% overdrive, which this shallow step never reaches. Review the controller fault timing assumptions against actual rail trajectories, component bias and temperature, reset assertion and physical inhibit timing.

[TI TPS3890, Rev. A, pp. 3–5 and 11](https://www.ti.com/lit/ds/symlink/tps3890.pdf) specifies operation with no added CT capacitor at U34.5. At 3.3 V and 5% overdrive the table lists 25 µs rising and 18 µs falling delays as typical. Do not treat 25 µs as a guaranteed minimum. U34.3 MR and U34.4 VDD use upstream 3.3 V, R55 pulls RESET up and R53/R54 monitor RTD_AVDD through 16.5/10 kΩ. The adjustable part's 1.150/1.157 V thresholds give 3.0475/3.0661 V nominal. Including ±1% thresholds and ±0.1% resistors gives 3.013–3.082 V falling and 3.032–3.101 V rising. Input current, temperature drift, transients and ferrite drop need separate allowance.

## U576 · RMS and reference outputs

[Analog Devices AD8436, Rev. E, pp. 5 and 13–15](https://www.analog.com/media/en/technical-documentation/data-sheets/AD8436.pdf) gives the QSOP-20 pin map. Use the QSOP numbering for the fitted **AD8436ARQZ-R7**.

- U14.2 and U14.8 are factory DNC pins. Preserve both opens.
- U14.4 and U14.5 form a voltage follower, so the optional U14.7 gain connection is unused. R101 returns the input to IGND through 10 MΩ. U14.1 SUM is unused as in Figure 40. This is a topology comparison.
- U14.19 CCF provides additional crest-factor performance. Figure 31 permits the basic converter comparison without the extra capacitor. C82 provides 100 nF averaging and C84 provides 10 nF output filtering here. R104/R105 set a nominal output gain of four. The Figure 40 example uses different capacitors. Do not transfer crest-factor accuracy or settling time to this board without measuring representative waveforms.

[TI REF2025, SBOS600E, pp. 3–5 and §12](https://www.ti.com/lit/ds/symlink/ref2025.pdf?ts=1779900998122) identifies U29.5 as the 2.5 V reference output. Zero output capacitance is in the stable range and the DC table includes no load. U29.1 supplies the independent 1.25 V bias. R47/R48 set a nominal low threshold of 0.17385 V plus 0.86092 times RTD sense-negative voltage. R49/R50 set 0.78616 V high. C32 bypasses the supply. The REF2030 layout example also bypasses both outputs. Check reference noise and comparator behavior before crediting these thresholds.

Run `sh docs/rfq03/openanalog/check.sh "$TEMPER_ROOT" "$FROZEN" "$PCB"`. The third argument defaults to the sibling PCB directory of a retained exact replay. [Hashes](results.sha256) bind the inputs. The runner rejects eight mutations and writes only to temporary copies. This is an electrical review of 12 labels, with no ERC suppression or owner edits.
