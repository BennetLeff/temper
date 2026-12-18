# Faster independent Stop observation · U490–U492

`hardware/CURRENT.tsv` still selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. Keep J4 disconnected. Manufacturing, powered testing and firmware activation remain on hold. This is an offline proposal for the separate contact, dedicated pair and hardware veto in [U466–U468](../stopchannel/README.md). Neither the quoted UI nor R8-VIA has that interface.

**The revised model captures the previously missed 4 µs opening at 10 nF per node.** The conservative estimate reaches the trip threshold by 2.404 µs and completes the assumed veto path by 3.404 µs. That leaves 596 ns. The calculation starts with a settled, released switch and a continuous electrical opening. It stops at a latched veto. It measures neither button travel nor shutdown of a power stage.

## U490 · Reduce the line impedance

Use 300 Ω for each of the two controller bias resistors and for the far-end series resistor. Use 910 Ω across the separate normally closed contact. Retain the independent contact, the existing GP1 channel and all four [original voltage windows](../stopchannel/trial.rs). Do not repurpose the 5 V J7 pin.

The [Rust replay](screen.rs) first reproduces the original miss. It checks the following normalized DC ranges with the prior decoder. Each row has 512 corner combinations, including redundant endpoints for components removed by a fault. The assumed resistor tolerance is ±1%, combined conductor resistance 0–20 Ω, closed contact 0–10 Ω and open contact 100 kΩ to effectively open. Each receiver has a total independent error budget of ±0.02 of the reference, including threshold, bias, offset and noise effects.

| Class | A / reference | B / reference |
|---|---:|---:|
| Released | 0.642207–0.701635 | 0.298365–0.357793 |
| Pressed | 0.810713–0.858771 | 0.141229–0.189287 |
| Open pair | 0.980000–1.020000 | −0.020000–0.020000 |
| Shorted pair | 0.475000–0.540968 | 0.459032–0.525000 |

Only the released window permits continued operation. The new divider draws up to 3.89 mA at 3.465 V in normal release. An ideal short across one bias resistor's external load can impose 11.67 mA and 40.43 mW on that resistor. Review contact wetting, supply capacity, rail faults, thermal limits and isolation. No resistor, switch or connector is approved.

## U491 · Bound unequal terminal loads

Let A and B be normalized voltages. Each node has its own independent shunt capacitance greater than zero and at most 10 nF. Include cable, clamps, layout and receiver loading. The calculation excludes mutual capacitance, intermediate energy storage and inductance. For a balanced network with matched shunt capacitances, mutual capacitance enters the differential mode at twice its value. An unbalanced coupled cable requires a separate analysis.

During a sustained opening, the series path R between the terminals lies between 1,189.856 Ω and 1,242.1 Ω, including the resistor across the open contact. U and D denote the two controller bias resistors.

- The normalized charging current at A is (1 − A)/U − (A − B)/R. At A = 0.60 with B ≥ 0.10 this is positive even with U = 303 Ω and minimum R.
- The corresponding charging current at B is (A − B)/R − B/D. At B = 0.10 with A ≥ 0.60 it is positive even at maximum R and D = 297 Ω. Both bounds hold at release. Neither node can cross its lower bound during the opening.
- Set B to 0.10, U to 303 Ω, R to its minimum and the load to 10 nF for a slower lower envelope of A up to the threshold. Starting at 594/897 of rail, this exponential approaches 0.817330 of rail with time constant 2.415011 µs. It reaches 0.76 at 2.403882 µs and cannot recross while the opening persists. By symmetry the same bound applies to 1 − B.

At 0.76 and 0.24, each node has crossed out of the 0.73 / 0.27 release limits, even after the opposing errors. The remaining 0.01 of rail gives at least 31.35 mV overdrive at 3.135 V. A separate two-mode solution checks 512 transient corners with 0.5 nF or 10 nF independently on each node. Each sends the worst-offset observation to the U468 model and verifies that release alone cannot restore its token.

The [ngspice deck](line.cir) tests the revised network with a 4 µs opening. At nominal resistances and 10 nF on both terminals the 0.76 / 0.24 crossings occur 1.64029 µs after opening. Two additional cases combine unequal capacitance with skewed resistors. All eight endpoint or extremum voltages, including the overload control, agree with the analytical solution within 20 µV.

## U492 · Account for recognition and latch delay

The [timing check](results.txt) rounds the bound up to 2,404 ns. It then charges 500 ns for the comparator at the stated overdrive, 150 ns for logic and transport, 250 ns for a continuous qualified clear pulse and another 100 ns for latch response. These are proposed upper budgets. No post-release pulse tail is credited. The comparator and gate must maintain the asserted state after recognition while the line stays outside the window. [TI’s TLV3202 switching data](https://www.ti.com/lit/ds/symlink/tlv3202.pdf#page=6) describe specific supplies, input steps and loads. Those data do not establish this timing chain on a slow ramp.

A 1,100 ns comparator delay or 12.5 nF terminal limit consumes more than 4 µs in the conservative calculation. That loses the guarantee. The separate 30 nF case demonstrates an actual modeled miss. The worst offsets keep the extrema at 0.727816 and 0.272184, both inside the release window. A welded second pole plus hidden GP1, a resistive bypass, a shorter discontinuous pulse or a shared trip failure remains unresolved.

Before adoption, measure the complete cable admittance, overdrive, hysteresis, pulse rejection, comparator recovery, supply sequencing, minimum asynchronous clear width, latch delay and shutdown path under worst temperature and faults. The 4 µs stimulus comes from the prior digital stress case and has no demonstrated connection to a minimum physical Stop pulse.

From the integration checkout run `sh docs/rfq03/stopfast/check.sh /Users/bennet/Desktop/temper`. The [runner](check.sh) checks the pinned originals and U468 results, compiles the trial with Rust 2021 and runs ngspice offline. Ten altered readings and a modified divider must fail.
