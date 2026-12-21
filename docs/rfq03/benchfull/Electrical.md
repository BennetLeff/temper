# Regulator change review · hold for engineering

**Scope.** The selected native-21 stage15b board is SHA-256 9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94. The assembly change here applies only to rectangular Bench 1 U858, SHA-256 e1096a6371bdfbc2eec64a367dad9796b9e3469f42f9ab0b9ce8e3aa52119780. Independent pad reads found the same enable fault on both. Quarantine old TPS70950DBVR assembly instructions on both revisions. Never mate stage15b J4.1 (15 V) to R8-VIA (logic).

## Pin and capacitor check

[TI TPS709 p.13](https://www.ti.com/lit/ds/symlink/tps709.pdf) describes a 6.5 V clamp and a 7 V absolute maximum. Tying pin 3 to pin 1 on these rails violates that limit. Use **Microchip MIC5233-5.0YM5-TR, C219988** as the candidate at all four sites. The [SOT-23-5 datasheet](https://ww1.microchip.com/downloads/en/devicedoc/mic5233-data-sheet-ds20006033d.pdf) permits EN from 0 to 36 V in operation. Its pin 4 is NC. Each existing pin 4 occupies its own one-pad net. Check voltage relative to each device's own pin 2, including transients.

| Site | 1 IN = 3 EN | 2 return | 5 output | Shunt capacitor |
| --- | --- | --- | --- | --- |
| U3 | v15_ls | ocp_kelvin_p | hot5 | C26 |
| U37 | v15_ls | n_ls | monitor_ls-v5 | C132 |
| U38 | p_ha | n_ha | bias_ha.monitor-v5 | C136 |
| U39 | p_hb | n_hb | bias_hb.monitor-v5 | C140 |

Each output has UMK325AB7106KM-T 10 µF to its local return. DS20006033D §4.3 requires at least 2.2 µF and recommends ESR ≤3 Ω. Require effective capacitance ≥22% of nominal after DC bias, aging, temperature and tolerance. Verify actual capacitor curves and input decoupling before acceptance. Do not infer stability from the marked value alone.

## HOT5 release and heating

The [TPS3700](https://www.ti.com/lit/ds/symlink/tps3700.pdf) at U14 senses HOT5 through R48/R49. A 404 mV rising threshold, 105 kΩ high and 10 kΩ low at opposite 0.1% corners, plus a 25 nA sensitivity case give **4.657 V**. Taking 2% initial/temperature error plus 0.5% line and 1% load in the same direction gives 4.825–5.175 V for a static screen. That leaves **168 mV** before ripple, drift and transients at the low corner. The datasheet bias-current test point differs from the threshold. This calculation cannot establish power-up sequencing. Check U14, U15, U8 and BUS_FAULT across slow ramps, interruption and restart. The 7 ms startup figure for VIN applied before EN does not characterize tied EN.

See [Rail-screen.tsv](assembly/Rail-screen.tsv). The exercise combines deliberately pessimistic states to reveal sensitivity. It is neither a measured load nor a guaranteed operating limit.

- U3 sources [AMC1311B](https://www.ti.com/lit/ds/symlink/amc1311.pdf) high side at 9.7 mA maximum, [ISO7710](https://www.ti.com/lit/ds/symlink/iso7710.pdf) input side at 2.4 mA worst static state, two [TLV3201](https://www.ti.com/lit/ds/symlink/tlv3201.pdf) at 65 µA each and [1G10](https://www.ti.com/lit/ds/symlink/sn74lvc1g10.pdf) and [1G17](https://www.ti.com/lit/ds/symlink/sn74lvc1g17.pdf) at 10 µA each (rail inputs, unloaded). Include the full R31 drop with the reference at zero, R48/R49 and R50 pulled low at 5.175 V. Total 13.75 mA. The other regulators each feed an ISO7710 and a 10 kΩ pull-up, about 2.92 mA in this screen. Dynamic loads, leakage, test equipment and charging currents require separate evaluation.
- Use P = (VIN − 4.825 V) × Iload + VIN × (IGND + IEN). A sensitivity sweep pairs 2.5 µA EN with 0.7 or 2 mA ground current. Those IGND limits are specified at **50 and 100 mA**, respectively, well above these estimated loads. Neither is a measured value or a guaranteed limit at 13.75 mA. Use 235 °C/W as the SOT-23-5 reference only. Local copper, airflow, assembly and neighbouring sources change it.
- At 15 V and an illustrative 85 °C local ambient, U3 reaches 120.35–124.93 °C in those cases. At 16 V the upper case exceeds 125 °C. The higher input is a sensitivity case. Establish maximum actual rail, load, ground current and local temperature with tolerances. Require junction margin below 125 °C including uncertainty. Reject the change if stability, thermal margin, thresholds or fault behavior cannot be demonstrated. No automatic return to TPS709.

A fit check on one PS2 would answer mechanical questions only. Keep the Ø2.20 unplated reservation isolated. Obtain Mean Well's connection and spacing requirements for the feature 5.5 mm from AC/L before release. If a connection or different land is required, stop and revise CAD.
