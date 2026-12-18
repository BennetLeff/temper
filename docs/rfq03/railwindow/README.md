# U589–U591 · A precision window for the controller rail

**The complete static fault bands and 30 mV excursion reserve can coexist in a conditional redesign.** At the tightest passing corner below there is just 0.85 mV beyond the reserve. The fitted U3 remains inadequate. No part substitution, board edit, safety decision or manufacturing release follows from this study. Keep J4 disconnected. The original native-21 stage15b board still supplies 15 V on J4.1.

## U589 · What any detector must achieve

The [compiled configuration](../sourceboard/compiled.sha256) and [pin evidence](../openanalog/components.tsv) identify U1 TPS62933FDRLR, R13/R14 at 22.1/7.06 kΩ and U3 TPS3703A4330DSERQ1. The [owner records](../margin/inputs.sha256) include controller DECISIONS.md line 347 and tools/controller_calcs.py lines 53–96. Cover the entire 3.150–3.190 V and 3.410–3.460 V fault bands inside the 3.135–3.465 V contract. Require 30 mV from each steady rail extreme to the nearest trip and more than 10 mV to UV release. Apply the latter test to OV recovery as an added screen. [U580](../railsense/README.md) rules out scaling the fitted device across both bands.

For a normal range L to H including half ripple on each side, set G to the larger of 30 mV and 10 mV plus maximum hysteresis. The two permissible assertion intervals are [3.190, L − G] and [H + G, 3.410] in volts. Half each width is the greatest symmetric error possible at an optimally chosen center, allowing zero overdrive at the fault boundary. Leave additional space for any required overdrive. A negative width excludes even an exact threshold. These bounds use 12 mV maximum hysteresis. The solver separately tests the actual release corners.

| Controller model | L–H with ripple, V | UV half width | OV half width |
|---|---|---:|---:|
| Original owner calculation | 3.238540–3.370396 | 9.270 mV | 4.802 mV |
| Original with ±150 nA FB current | 3.235231–3.373723 | 7.615 mV | 3.139 mV |
| Original with ±300 nA | 3.231922–3.377049 | 5.961 mV | 1.476 mV |
| Original with ±150 nA and wide FB limits | 3.218759–3.390320 | −0.621 mV | −5.160 mV |
| Revised divider, ±150 nA, including aging allocation | 3.241231–3.358898 | 10.616 mV | 10.551 mV |

[TI TPS62933F pp. 6, 19](https://www.ti.com/lit/ds/symlink/tps62933f.pdf#page=6) gives 800 ±12 mV FB for junction temperatures 0–85 °C. Substituting ±16 mV alone tests sensitivity to the wider row. FB leakage of 0.15 µA at 0.8 V is **typical**. Neither assumed current bound is guaranteed. At each extreme calculate VFB × (1 + Rtop/Rbottom) + IFB × Rtop. Use opposite resistor corners with ±0.25% each on the original divider. Retain the owner's 15.375 V input, 450 kHz, 8 µH and 26.4 µF ripple model. Confirm actual ripple, ground offsets, load response, ESR and thermal range separately.

On the original divider at ±150 nA, the detector below consumes 13.432 and 13.212 mV of total UV and OV width. Recentring alone leaves a **6.935 mV OV shortfall**, even allowing zero overdrive. The upper rail must fall that much, the detector width must shrink by that much or the guaranteed fault range would have to start above 3.416935 V. That last option would weaken the FMEA and is excluded here. Keeping the actual thresholds below requires at least 4.989 mV higher L and 13.977 mV lower H. With the old divider, the FB span would have to tighten to ±8.632 mV or better. These rounded boundaries are diagnostic. Use the [calculated limits](results.tsv) with margin.

## U590 · A conditional component comparison

Change only the regulator feedback values in the calculation to 10 kΩ and 3.20 kΩ. Nominal output becomes 3.300 V and divider draw rises from about 113 to 250 µA. The smaller bottom resistor departs from TI's usual 10 kΩ recommendation. Requalify loop stability and transients. [Vishay PLT pp. 1–2](https://www.vishay.com/docs/60030/plt.pdf) offers ±0.01% and 5 ppm/K within the relevant 0603 resistance range. Allocate ±400 ppm each including 60 K drift or ±800 ppm including an extra 400 ppm per part for the stated 10,000 h at 70 °C sensitivity. This does not establish lifetime, solder shifts or sourcing.

Use two separate comparators and fixed reference dividers in place of U3. Both open collectors require separate pull-ups to the measured rail and independent logic to combine their healthy states. Joining the outputs would couple the feedback paths. Each channel receives the rail through 1 kΩ with its own capacitor to ground.

| Input or feedback | UV comparator | OV comparator |
|---|---|---|
| Measured rail | Positive input | Negative input |
| Reference divider, upper / lower | 2.786 kΩ / 10 kΩ to negative input | 2.060 kΩ / 10 kΩ to positive input |
| Output back to positive input | 330 kΩ | 560 kΩ |
| Calculated trip | 3.196788–3.210220 V | 3.389746–3.402958 V |
| Calculated release | 3.203928–3.220188 V | 3.379376–3.395047 V |
| Hysteresis at unchanged offsets and loading | 6.83–10.28 mV | 7.57–10.72 mV |

- [TI REF54410QDR pp. 3, 10–11](https://www.ti.com/lit/ds/symlink/ref54.pdf#page=10) supplies a candidate 4.096 V reference. Allocate ±1000 ppm total. Initial accuracy 200 ppm, full 165 K box drift at 1.5 ppm/K, 14 V line span at 3 ppm/V and 1 mA at 30 ppm/mA sum to 519.5 ppm. The two dividers including feedback and bias need under 0.668 mA. Verify combined line/load behavior, bypass, noise, aging, ground shifts, startup and thermal cycling within the total. TI specifies load regulation at minimum input.
- [ADI LT1011AIS8 pp. 2–3 and notes 5, 7](https://www.analog.com/media/en/technical-documentation/data-sheets/lt1011.pdf) supports the ±1.5 mV offset screen. Include ±100 nA per input for 50 nA bias, 5 nA offset current and board leakage. Require a valid independent supply such as a qualified 15 V rail, valid common-mode range and startup interlock. Single 5 V operation specifies only up to 3 V common mode. Verify actual supply sequencing and behavior below range before use.
- Allow ±0.11% on each reference-divider resistor and ±2% on rail and feedback resistors. Condition the model on healthy outputs tracking the rail within ±50 mV and fault outputs in 0–0.8 V. These are design requirements. Verify output loading, delays and feedback through transitions. Trip and release extrema are tested independently. A same-corner hysteresis estimate cannot guarantee chatter immunity when offsets move.

[The solver](window.rs) enumerates 1,024 sign combinations per channel. At ±400 ppm and ±150 nA the trip clearances are 32.98/32.88 mV and recovery clearances are 23.01/22.51 mV. At ±800 ppm the corresponding numbers are 31.01/30.85 and 21.04/20.48 mV. Increasing FB current to ±300 nA in that latter case fails both reserves. The calculated FB current ceiling falls from 437.93 to **234.67 nA**. At ±800 ppm the separate limits on reference error and per-input current are about 1250 ppm and 410 nA with 5 mV settled overdrive. Vary one quantity at a time. These limits cannot be combined.

## U591 · Timing and independent controls

For the ±800 ppm, ±150 nA case step from the opposite normal extreme to 3.190 or 3.410 V. Assume 148.5–181.5 nF effective per channel replacing the original shared filter. The healthy output tracks the step within the stated bound. UV has a time constant of C times the parallel rail and feedback resistors. OV has a time constant of C times the rail resistor and final overdrive divided by one plus the reference divider's Thévenin resistance over the feedback resistance. The smallest settled overdrives are 6.788/7.020 mV. Holding outputs healthy, the computed upper bounds to reach 5 mV differential are 841.98/819.25 µs. The [ngspice steps](step.cir) reproduce specific corners at 839.32/819.24 µs.

A separate illustrative 100 mV, 50 µs disturbance from either nearest normal corner leaves at least 1.69 mV before crossing. The model needs more than 138.754 nF for this pulse and less than 215.565 nF to reach 5 mV within 1 ms. Retaining 1 µF fails the timing screen. An 80 µs time constant fails the pulse screen. Recheck real load steps, capacitance, startup and noise because this filter is faster than the original.

**The 1 ms shutdown requirement remains open.** ADI's response test uses a 100 mV step, 5 mV overdrive and a 500 Ω load to 5 V. It gives no guaranteed delay for this ramp. Verify the remaining timing through the latch, SENSOR_LIVE, PERMIT and actual power interruption. Design fail-safe behavior for lost reference or monitor power, retain the startup release delay, and review common faults before any hardware trial.

Run `sh docs/rfq03/railwindow/check.sh "$TEMPER_ROOT" "$FROZEN"` from the integration checkout. [Checksums](results.sha256) pin the source records and calculations. The check verifies seven exact compiled components, compares four [DC crossings](dc.cir) and two transient results with ngspice, and rejects eight DC, two filter and two input-record changes. The original native-21 stage15b board SHA-256 remains `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`.
