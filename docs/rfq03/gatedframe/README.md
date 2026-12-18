# Timing with a switched end resistor · U669–U670

**A one-sided 1 µs contact window fits the modeled receiver. A 10 µs open interval can miss the first fall.** The additional branch is hypothetical. These simulations do not demonstrate contact timing, independence, return continuity, readout accuracy or a hardware veto. Keep J4 disconnected and manufacturing and powered testing on hold.

Run `sh docs/rfq03/gatedframe/check.sh` from the repository root with a C11 compiler, libm, patch, shasum and standard shell tools. The [runner](run.sh) applies the [two-branch change](../returncheck/parallel.patch) and the [switched-end change](gated.patch) to a temporary copy of the [U653 solver](../wholeframe/frames.c). The check compares the [transcript](results.txt) and verifies the [input hashes](results.sha256).

## U669 · Synchronized transitions

Keep the [two fixed source profiles and passive grid](../wholeframe/README.md). The common return passes through 49.9 Ω ±1%. On LOW the two 3.90 kΩ ±1% paths conduct through contacts of 0–50 Ω each. The end branch is open. On HIGH both LOW paths open and a third contact closes through the 330 kΩ ±1% end resistor with 0–50 Ω added. Use 10 MΩ to infinity **per complete open branch**.

The grid independently varies the shunt and both extremes of each state's equivalent parallel resistance. The strongest LOW uses two 3,861 Ω paths and 10 MΩ, the weakest two 3,989 Ω paths and no other conductance. The strongest HIGH return uses 326,700 Ω and two 10 MΩ paths. The weakest uses 333,350 Ω alone. These are fixed corner combinations. Intermediate nonlinear states, supply changes and continuous component distributions require validation.

Over 3,686,400 networks the direct check propagates 11,059,200 two-cycle traces without resetting charge between phases. The [state enclosure](../wholeframe/README.md) separately checks 0.99–1.01 duration scaling. Thresholds span 24–76% of the rail, each timestamp may err by 1 µs, and common launch delay is 0–130 µs. The 23% failure control still takes 55.026 µs at the third fall in the nominal-rate case.

| Bound | Synchronized | All changes within 1 µs after command |
|---|---:|---:|
| Rising delay, µs | 1.435–169.868 | 1.419–170.920 |
| Falling delay, µs | 1.438–50.667 | 1.435–52.184 |
| Minimum time from 26% to 74%, µs | 21.500 | 19.308 |
| Maximum difference between later rises' delays at one fixed threshold, µs | 0.076 | 2.858 |
| Sampled interval from rise 2 to rise 3, µs | 910–950 | 910–950 |

Delays exclude timestamp error. The sampled interval includes it. The bounds round outward. The two versions meet the six [U644 gates](../capture/README.md), cyclic widths, rise intervals and first fall spacing. The skew case leaves approximately 0.817 µs to the 54 µs falling budget after allowing 1 µs for capture. Its looser timing bound does **not** establish the earlier 4.154 µs agreement of two measured rise durations.

## U670 · Bound make and break ordering

Each switch can move in either order between its commanded edge and 1 µs afterward. The model allows overlap, a disconnected instant or an intermediate passive combination during that interval. It assumes no change before the edge and complete settlement by the end. The allowance is shared by the contacts. There is no additional ±1 µs contact uncertainty. The [24 observation apertures](../returncheck/budget.cjs) retain their own ±1 µs timing allowance. This is a sufficient modeled window, not an estimate of the largest possible skew.

The [skew calculation](skew.h) encloses every intermediate return between no conductance and all paths conducting through their smallest resistances. Both nodes start at or above the equilibrium for the strongest return with PERMIT low. The wire remains above the return offset, so a stronger shunt can only lower the trajectory. Positive coupling preserves that order. An entirely open circuit with PERMIT active bounds the state from above.

1. Remove 1 µs from the shortest preceding settled phase. A LOW lasts at least 197 µs and a HIGH at least 325.7 µs after that deduction. Propagating from the extreme equilibria bounds the states entering the next switching interval.
2. Even an entirely open return for the first microsecond reaches at most 22.460% at the pin on a rise. All branches conducting together leave at least 78.597% on a fall. Neither trajectory can traverse the decision threshold and return during this interval. The two real poles permit at most one extremum and the eventual equilibria lie across the threshold.
3. Bound the latest crossings from the extreme states after the full microsecond. For slew, verify the initial wire bound and use the [passive U650 estimate](../risecheck/README.md). The shunt cannot inject charge above the return potential. After 2 µs differential timestamp error the 17 µs criterion has 0.308 µs modeled reserve.
4. For the later rises, the post-transition state is at least the strongest closed equilibrium with PERMIT active. It is at most the previous maximum LOW state propagated with no return for 1 µs. Starting from the lower state, release reaches both upper coordinates within 2.858 µs. The order argument then bounds the delay difference at a stable threshold.

At 3 V, four pull-up sections, 39 kΩ leakage, the higher drive profile, mask 126, 4 nF wire, 100 pF extra input load and no extra shunt, use the latest launch and scale 1.01. The first fall is sampled at 520 µs. Opening the end branch on time while delaying both LOW closures by 10 µs moves it to 530 µs, too late. Separately, if both LOW branches release on time but the end contact closes 200 µs late with no off leakage, the 320 µs observation sees a HIGH pin and zero shunt signal instead of 415.880 µV. The return test must remain independent of the pin reading.
