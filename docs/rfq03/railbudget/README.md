# Controller supply margin and pre-trip timing · U615–U617

**A conditional redesign leaves 415 µs of the 1 ms target after the input filters.** This is time available for everything downstream, including comparator response. No shutdown time has been measured. The fitted U3 still misses parts of the fault bands. This calculation changes no design files. Keep J4 disconnected and manufacturing on hold.

The [U591 precision monitor](../railwindow/README.md) is the starting point. Keep the 3.150–3.190 V and 3.410–3.460 V fault bands, 30 mV normal-to-trip reserve, more than 10 mV to recovery, and the 5 mV differential timing target. Reuse [all 1,024 sign combinations per channel](../railwindow/window.rs), including the reference, offsets, loading, output levels, resistor errors and separate feedback paths. The [owner inputs](../margin/inputs.sha256) bind controller DECISIONS.md line 347 and tools/controller_calcs.py lines 53–96.

## U615 · Bound the regulator before picking parts

The [TI TPS62933F data sheet, SLUSEA4D p. 6](https://www.ti.com/lit/ds/symlink/tps62933f.pdf#page=6) gives 788–812 mV at the feedback pin for 0–85 °C junction temperature and 784–816 mV for −40 to 150 °C. The 0.15 µA leakage at 0.8 V is **typical**. No maximum is listed there. For any positive upper divider resistor, leakage contributes its current times that resistance to the output. Without a current bound the divider alone cannot guarantee a finite rail window.

Even with zero current, perfect resistors and zero ripple, the fixed U591 thresholds require the rail to remain in [3.2402202, 3.3597456] V. Call these limits A and B. For fixed divider gain g and symmetric FB error s in volts, the two margins are g(0.8 − s) − A and B − g(0.8 + s). One increases with gain while the other falls. Equalising them gives the best gain (A + B)/1.6 and maximum error 0.8(B − A)/(B + A).

| Ideal divider case | Largest FB error | Deficit at ±16 mV |
|---|---:|---:|
| Fixed U591 detector | ±14.488 mV | 6.237 mV |
| Freely recentered detector with unchanged trip spreads | at most ±14.952 mV | at least 4.324 mV |

The second row grants unit transfer to both inputs, exactly 5 mV overdrive and arbitrary centers. Each side still consumes the trip spread plus 5 mV plus 30 mV. Even this optimistic case excludes the full temperature row. Changing the divider ratio or adding output capacitance cannot close that case.

## U616 · Include asymmetric ripple and output resistance

The previous 0.848 mV spare at ±150 nA assumes symmetric half ripple. With ideal triangular capacitor current of peak-to-peak amplitude ΔI and rising fraction D, the capacitive ripple is P = ΔI/(8 f C). Integrating each ramp gives extrema −D P and (1 − D)P relative to the cycle start and mean 2(1 − 2D)P/3. The two peak distances from the mean are (2 − D)P/3 and (1 + D)P/3. The [ngspice check](ripple.cir) independently recovers the mean and both extrema at D = 0.20.

Use 0.60 P on **each** side for D between 0.20 and 0.80. Add ΔI × ESR/2 without claiming cancellation. This is a conservative envelope. Failure of this envelope alone need not imply an actual crossing. Retain 15.375 V maximum input, 450 kHz minimum frequency, 8 µH minimum inductance, and the U591 10 kΩ / 3.20 kΩ divider with independent ±800 ppm including aging. Use the highest DC output for ΔI. The narrow FB row and the stated duty interval are prerequisites.

| Effective output C | ESR allocation | FB current bound | Ripple allowance | Spare beyond 30 mV |
|---|---:|---:|---:|---:|
| 26.4 µF | 0 | ±150 nA | 0.50 P | +0.848 mV |
| 26.4 µF | 0 | ±150 nA | 0.60 P | +0.081 mV |
| 26.4 µF | 2 mΩ | ±150 nA | 0.60 P plus ESR | −0.647 mV |
| 52.8 µF | 2 mΩ | ±150 nA | 0.60 P plus ESR | +1.653 mV |
| 52.8 µF | 2 mΩ | ±300 nA | 0.60 P plus ESR | +0.151 mV |

The final case gives 3.240536–3.359595 V with 20.35/19.78 mV to UV/OV recovery. Holding the other two allocations fixed, the [calculated boundaries](results.tsv) are 315.03 nA feedback current, 2.413 mΩ aggregate ESR or 49.5574 µF minimum effective capacitance. These boundaries cannot be combined. Neither ±350 nA nor 44 µF passes at the other stated values.

52.8 µF doubles the owner's effective allowance for the three C6–C8 capacitors. It is a design target. Verify effective capacitance, ESR, biased inductance, actual duty, line ripple, parasitics, switching mode, thermal limits, aging, load excursions and ground offsets. The extra 0.151 mV can disappear through any of these. [TI pp. 19, 31–32](https://www.ti.com/lit/ds/symlink/tps62933f.pdf#page=31) recommends 10 kΩ for the lower divider in most applications, separates capacitive and ESR ripple in equations 19–20, and warns about stability and startup with large capacitance. The trial retains the smaller U591 lower resistor. Neither the new bank nor this divider is qualified for the loop or layout.

## U617 · Keep the DC thresholds and shorten the fault response

Replace each modeled 1 kΩ / 165 nF sense filter with an unbuffered ladder. From the rail the first section is 100 Ω and 750 nF to ground. The second is 900 Ω and 75 nF to ground at the measured comparator input. Both resistors retain independent ±2% and both effective capacitors retain ±10%. The same total DC resistance preserves the detector error bounds. The UV feedback still terminates at the measured node. OV feedback remains on the separate reference input. Assume U591's healthy output tracks the rail within ±50 mV throughout and all sensor leakage fits the original input budgets.

The [solver](budget.rs) uses the loaded network. Its positive decay rates s < f are the generalized eigenvalues of conductance relative to capacitance. Increasing either resistance decreases the conductance matrix in the positive semidefinite order. Increasing either capacitance increases the denominator of every Rayleigh quotient. Thus the open feedback path and all high R and C values give lower bounds for both rates. Minimum R and C with the strongest UV feedback give upper bounds. These bounds cover the continuous tolerance ranges. The discrete corner checks are supplemental.

Let z be the UV feedback conductance divided by the second capacitance, or zero for OV. The normalized residual after a unit step is

```text
q(t) = ((f − z) exp(−s t) − (s − z) exp(−f t)) / (f − s)
```

The impulse response is a mixture of a single exponential of rate f with weight z/f and a cascade of exponentials of rates s and f with the remaining weight. Slowing an exponential from rate b to a ≤ b is equivalent to adding an independent delay, zero with probability a/b and otherwise exponential of rate a. This increases the step residual and cannot increase the maximum probability in any fixed-width time window.

- For the fault bound, discard the faster single term by assigning its weight to the cascade and use both slowest rates. Start at the opposite rail extreme, rounded outward to 3.2405 or 3.3596 V. Solve for residual times step amplitude equal to settled differential minus 5 mV. The smallest differential is at the shallow fault boundary. OV includes the reference feedback attenuation.
- For the 100 mV, 50 µs pulse, use both fastest rates for the cascade. Maximize q(t) − q(t + 50 µs) for that cascade and allow full pulse amplitude on the single term at its largest possible weight bound. The displacement is at most 27.797 mV. For OV the reference rises during the positive pulse, so the initial reference gives a conservative comparison through its return. The [independent transient examples](step.cir) peak about 40 µs **after** the pulse ends.

| Channel | Bound to 5 mV | ngspice example | Remaining to 1 ms | Minimum pulse spare |
|---|---:|---:|---:|---:|
| UV | 584.95 µs | 583.61 µs | 415.05 µs | 2.48 mV |
| OV | 571.32 µs | 571.31 µs | 428.68 µs | 2.25 mV |

The former UV bound was 841.98 µs. This comparison assumes a settled healthy state followed by a single ideal step. Check actual ramps, repeated pulses, filter loading and startup current, output tracking, independent supply and reference faults, and capacitor variation. [ADI LT1011 pp. 2–3, 10](https://www.analog.com/media/en/technical-documentation/data-sheets/lt1011.pdf#page=10) provides no guaranteed response time for this particular filtered ramp. Comparator behavior, latch, SENSOR_LIVE, PERMIT and power interruption still require end-to-end verification.

Run `sh docs/rfq03/railbudget/check.sh "$TEMPER_ROOT" "$FROZEN"` with the [U561 pre-manufacturer-edit frozen directory](../sourceboard/README.md). The [runner](check.sh) checks both hardware identities, original hashes, the compiled circuit and all eleven implicated parts. It compares nine ngspice measurements, rejects ten circuit mutations and two evidence changes, and repeats the calculation from clean inputs.
