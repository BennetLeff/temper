# Can three resistor changes fix the leakage case? · U459–U461

**No values meet all three modeled DC conditions.** This calculation applies to the archived s57 board `609c901d49151b26596b3a9f9eb6ba9d0b2f416e20076969d5b949a664dcac19` and R8-VIA `6dc18e60b5d52bc079b11284bbcb4ebac08c07a96a4a2a672034d10ab7c0edea` only. The original root still selects native-21 stage15b `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. Keep J4 disconnected. No component change or manufacturing release follows.

## U459 · Require a valid level in both readback states

Use the [s57 connectivity verified in the comparison](../u61path/README.md), including R103 and both gate loads. The [original DC and transient study](../margin/README.md) and [leakage counterexample](../j4hold/README.md) define the problem. This screen asks whether the receiver can guarantee a valid logic LOW for the 47 kΩ fault while preserving a legitimate HIGH. An input in the undefined range cannot establish either condition.

Assume positive resistances in kΩ, ideal rail-to-rail sources, a common return, zero input currents and settled voltages. Vary only power R146 = S, controller R124 = P and controller R123 = D. Let T = P + D, x = S/T and B = 47. For the [ESP32-S3 input limits, p. 65](https://documentation.espressif.com/esp32-s3_datasheet_en.pdf#page=65), normalize both readback voltages to the rail.

1. With U40 high and no bridge, H = D/(S+T) must be at least 0.75. Since D ≤ T, this requires x ≤ 1/3.
2. With U40 low and PERMIT high through the bridge, F = S D / (S T + B(S+T)) must be at most 0.25.
3. Dividing gives F/H = S / (B + S/(1+x)) ≤ 1/3. Thus S ≤ B(1+x)/(2+3x) ≤ **23.5 kΩ**. This is a necessary bound. Equality need not produce a valid design.

## U460 · Retain the harness short constraint

The power producer’s [pinned decisions](../margin/inputs.sha256) at lines 2506–2507 document why R146 is 220 kΩ. They require a low gate input with a hard J4.1 to J4.9 short. Use the producer’s 3.6 V high-source stress, a high-impedance PERMIT driver and the [SN74LVC1G00 VIL limit of 0.8 V, p. 5](https://www.ti.com/lit/ds/symlink/sn74lvc1g00.pdf#page=5). This is a separate forced state. The model makes no claim that the heartbeat can sustain that state.

Credit the connected R103 pull-down at 10 kΩ, both 0.1 kΩ + 100 kΩ gate branches and the entire readback load. R135 ends in a logic input with zero DC current here. Write G = 1/10 + 2/100.1 and a = 100/100.1. Each gate sees V × a / (1 + G S + x). At 3.6 V, using even the largest allowed x requires S ≥ **26.355815 kΩ**. The bounds do not intersect.

A tighter comparison keeps the dependence on x. The denominator is at most 1 + x + G B(1+x)/(2+3x), a convex function with second derivative 6 G B/(2+3x)³. Its maximum on [0, 1/3] occurs at an endpoint. Even at a 3.135 V ideal high the gate voltage would be at least 0.815679 V for any divider satisfying both logic conditions. This exceeds the guaranteed LOW range. It does not establish an actual HIGH, gate transition or power delivery.

## U461 · Independent circuit check

The [ngspice deck](screen.cir) solves healthy readback and leakage at 3.3 V and a separate hard bridge at 3.6 V. The [Rust calculation](bounds.rs) checks nine voltages within 0.1 µV of the circuit model. The [results](limits.txt) include one intentionally rejected example where a smaller series resistor fixes the first two levels while the gate reaches 1.590 V.

These necessary conditions already conflict before adding tolerance, loading, startup and discharge timing, a charged disconnected cable, 15 V backfeed, input leakage or partial supply operation. A capacitance change can change transients but cannot change the DC conflict. Different topologies need their own analysis. Do not infer safety from this model or change the existing limits to make a candidate pass.

Run `sh docs/rfq03/readback/check.sh /Users/bennet/Desktop/temper` in the integration checkout. It rechecks the original identities and earlier transient controls, reads the pinned archived contact records, and rejects nine altered simulation outputs and one changed endpoint. Run [U458](../u61path/check.sh) to regenerate the source comparison.
