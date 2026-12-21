# U16 open with the shared bias supply present

**Result for U858 copper with U888 parts only.** The 16 V C127 and C129 candidates stay below rating in the nominal model. They exceed rating in each of the three 19 V stress scenarios. The calculation shows why a fault indication alone cannot protect the capacitors. It does not establish whether 19 V can occur on this board or how the actual circuit behaves in undervoltage.

![Simulated C127 and C129 voltage after U16 opens with sustained bias](Fault.svg)

## Where the current goes

U26 regulates v15_ls relative to n_ls. U3 takes power from v15_ls but returns through ocp_kelvin_p to the leg_ret end of R5. With U16 open, current drawn by the positive supply loads contributes to charging the negative split. The voltage left for U3 declines as the split rises. At a 19 V span and a 16 V split only 3 V remains. The behavior near dropout matters more than the normal 5 V load estimate.

The [prior resistor screen](../ratings/README.md) gives 8.642 V at 17 V without HOT5. [open.cir](open.cir) reproduces it to 0.1 mV after 8 seconds with the active path removed. The passive DC expression uses two 4.99 kΩ feeds and returns of 16.20, 14.42, 17.68, 10 and 10 kΩ in parallel. With nominal resistance at 19 V, reaching 16 V requires net injection of about 5.00 mA in addition to the two feeds. [U888](../benchparts/assembly/Screen.tsv) gives 4.93 mA with adverse resistance tolerances. That is less than the typical U4 load just above 3 V. Extrapolation below its guaranteed operating region remains uncertain.

## Model and checks

The [ngspice driver](fault.rs) uses the same passive network throughout. It starts with an ideal 2.0088 V clamp, opens it after 1 ms and keeps both gate outputs at n_ls throughout. The span remains powered. Both capacitors are 220 µF with 0.70 Ω each for damping and ESR. The model includes 44.8 µF local split capacitance, 0.2 µF input and 11.6 µF output at nameplate. A quiet bridge makes the R5 Kelvin end and leg_ret approximately equipotential for this calculation.

- The [TPS7A4700, p. 6](https://www.ti.com/lit/ds/symlink/tps7a47.pdf) overall accuracy entry is ±2.5% under stated load, headroom and capacitance conditions. The 17.425 V sensitivity is 17 V × 1.025. Actual capacitance under bias, tolerances, dropout and transient overshoot must be established separately. The inherited 19 V case is a stress assumption.
- The [MIC5233, pp. 4–5](https://www.microchip.com/content/dam/mchp/documents/OTH/ProductDocuments/DataSheets/MIC5233-Data-Sheet-DS20006033D.pdf) is approximated by a 5 V source with finite pass resistance and a 100 mA model ceiling. 4.6 Ω comes from 230 mV / 50 mA at a different load. The 1 and 8 Ω alternatives explore sensitivity. No claim is made about actual limiting, reverse current or the full dropout curve.
- The [AMC1311B, p. 11](https://www.ti.com/lit/ds/symlink/amc1311.pdf) gives 7.1 mA typical in the 5 V region and 6 mA near 3.3 V with SHTDN low. The model interpolates, then rolls current down over 50 mV around the chosen falling undervoltage threshold. TI specifies detection at 2.4–2.8 V. **The assumed current collapse at detection is a modeling choice.** The data sheet does not guarantee that load shape below 3 V. Other loads draw either 3 mA at 5 V scaled with voltage, or zero. U3 ground current, leakage, active monitor input currents and parasitic paths are excluded.
- The [TPS3700, p. 6](https://www.ti.com/lit/ds/symlink/tps3700.pdf) nominal falling threshold and R48/R49 give 394.5 mV × 11.5 = 4.537 V. The circles show the inferred crossing of this level. Neither the comparator output, the bias logic nor physical disconnection is simulated. A stopped bridge can retain bias.

| Span and condition | Peak on each capacitor | HOT5 below 4.537 V | First 16 V crossing |
|---|---:|---:|---:|
| 17.000 V with active load | 14.379 V | 474 ms | — |
| 17.425 V with active load | 14.802 V | 495 ms | — |
| 19 V, 4.6 Ω, 2.6 V cutoff | 16.370 V | 577 ms | 773 ms |
| 19 V, 8 Ω, 2.8 V cutoff, no other load | 16.142 V | 844 ms | 1300 ms |
| 19 V, 1 Ω, 2.4 V cutoff | 16.586 V | 579 ms | 771 ms |

Times are measured from the simulated opening. A dash means no crossing during the 1.5 s run. The central stress case repeated at 5 µs maximum step versus 50 µs. The peak agreed within 1 mV and the 16 V crossing changed by 21 µs. [All seven runs](Fault.tsv) include both controls. Numerical convergence does not validate the surrogate. In particular the 197 ms between the two crossings is **not an allowed shutdown delay**.

## What would resolve it

Establish a defensible maximum U26 span and duration, including startup, load dump and the response to loss of U16. Bound return current into the split through undervoltage, ground-current and leakage corners. Verify that an independent means of interrupting or clamping the bias keeps both capacitor terminal voltages inside the [16SVPK220M rating](https://industrial.panasonic.com/cdbs/www-data/pdf/AAB8000/AAB8000C226.pdf) with margin, or demonstrate that the adverse operating point cannot occur. If neither is possible, revisit protection or the reservoir selection and repeat the stability review. No change to copper, firmware, supply controls or test permissions is implied.
