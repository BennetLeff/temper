# Full-current trip test, power board s59

**Written from the netlist and calculations, 2026-12-24. Never run. The qualified reviewer must agree to this page before the first shot.**
It fills row 3 of [MAINS-S57.md](MAINS-S57.md): proof that each of the two hardware over-current trips, alone, switches the bridge off at 180 A or more.
It is done after [BENCH-S57.md](BENCH-S57.md) F2 and before F3, on the same setup. **No mains, and never more than 100 V on the bus.**

## How it works

No separate pulse rig. An air coil of about 1 µH takes the place of the cooker's coil and its capacitors, and the board's own bridge fires it.
The current climbs about 100 A in a microsecond, passes the trip level, and goes on climbing until the trip has acted. That highest current is the result.

**Why it can fail without destroying the bridge:** the bus is fed through 1 kΩ, so only the energy in the board's own 18.4 µF can flow. With both trips dead the
current is at most bus voltage x √(C / L): 474 A at 100 V, against the transistors' pulse rating of 495 A at 25 °C.
**That holds only if the coil is not too small, the 1 kΩ is there, and no other capacitor is on the bus.** Figures: `hardware/cooker-set/tank/trip_shot.txt`.

| Bus, coil 1 | Most, both trips dead | Expected at switch-off, shunt trip alone | Coil trip alone |
|---|---|---|---|
| 40 V | 190 A | 124 A (92 to 159) | 110 A (92 to 143) |
| 65 V | 308 A | 159 A (114 to 227) | 143 A (114 to 203) |
| 100 V | 474 A | 204 A (142 to 311) | 187 A (143 to 285) |

## Extra equipment

| Item | Need |
|---|---|
| Coil 1 | 1.0 µH **measured with its own leads**, accept 0.9 to 1.1. Start with 5 turns of 2.5 mm² solid insulated wire on a 40 mm plastic tube, 30 mm long; stretch or squeeze it to value, then tie and glue it. No iron or metal within 100 mm |
| Coil 2 | 0.6 µH, accept 0.54 to 0.66. Only if coil 1 stays under 180 A |
| Series resistor | 1 kΩ, 10 W or more, in supply B's + lead, **at the bus end** |
| Blinding parts | 10 kΩ with two short insulated leads (HOT); a short, thick wire link for R39 |
| Current measurement | best: a Rogowski probe, 600 A peak or more, 10 MHz or faster, rented. Without one: the time and voltage method below |
| Scope | four channels, 100 MHz, single shot; two probes for the HOT side as in BENCH-S57 |

## Extra access points

Solder these with everything off and the bus under 5 V by meter. `bench.py` checks them against the board.

| Point | Net | Side | Use |
|---|---|---|---|
| C208.1 | coil_feed | through | coil lead 1. Its place is empty; this is the hole nearer T1 |
| C218.1 | sw_b | through | coil lead 2. Its place is empty too |
| TP5.1 | ocp_node | bottom | blinds the shunt trip |
| TP52.1 | ref25 | bottom | blinds the shunt trip |
| R39.1 | ct_s1 | top | blinds the coil trip |
| R39.2 | ct_s2 | top | blinds the coil trip |

## Set up

1. **Unplug the cooker's coil from J2 and J5** and cover both. Leave its sensor and all other sensors, and all fans, plugged in: the firmware asks for them.
2. Solder the coil to C208.1 and C218.1, leads twisted, over the board's top side. Clamp it down: it kicks.
3. Fit the 1 kΩ. Leave BENCH-S57's 10 kΩ across the bus for the whole test: it empties the bus in about a second.
4. Fit the stand-in for the current signal and open J4.13 (BENCH-S57 E). Then only the two trips under test can end a shot.
5. Scope: **1** the coil's current; **2** BUS_FAULT, TP20 to TP39, trigger on its rise, 5 µs before and 15 after; **3** Q6.1 to Q6.3, gate; **4** Q5.3 to Q6.3, transistor voltage.
   For half the shots move 3 and 4 to Q3.1 to Q3.3 and Q2.3 to Q3.3. Probes 3 and 4 are HOT.
6. A cover over the board and coil, eye protection, the second person at the switch. Nobody touches anything from supply B on until the bus meter reads under 5 V.

**Current without a probe:** measure the slope from the bus voltage, coil 1's measured value and the scope's time: 100 V on 1.0 µH is 100 A per µs, a tenth less towards the end as the bus falls.
R39 is a second witness when it is not shorted: 15.0 mV per amp, read as in BENCH-S57 D2. **It lags 0.3 µs, so it shows about 30 A too little at 100 V.** The two must agree within 10 % after that is added. If they do not, rent the probe.

## One shot

1. Power-cycle the controller. Set supply B, limit 50 mA. Wait until the bus meter is steady; the 1 kΩ and 10 kΩ make it 9 % lower than the supply. **Set the bus by the meter, not the supply.**
2. BENCH-S57's start sequence, ending in `bench start 200 CONFIRM`.
3. Supply B off. Save the scope picture. Write down: bus voltage, which trip was active, which way the current went, highest current, time from the trip level to gates off, highest transistor voltage.
4. Wait for under 5 V. Check that no transistor is shorted: over 1 kΩ across each, meter + on the first point of each pair (C6.1 to Q2.3 and Q5.3; Q2.3 and Q5.3 to Q3.3). Then the next shot.

The outputs are released at a random point of the 50 kHz cycle. So the first pulse may be cut short, the trip may come in the second, and the direction varies from shot to shot. That is wanted: both directions are needed.

## The shots, in this order

Go to the next row only if every shot in the row passed.

| # | Active | Bus | Shots | Must show |
|---|---|---|---|---|
| 1 | **neither**: both blinded | 40 V | 1 | no BUS_FAULT, current under 190 A. Proves the blinding blinds, and the coil is as calculated |
| 2 | shunt trip; R39 shorted | 40 V, then 55, 65, 75, 85 | 2 each | trips every time |
| 3 | the same | 100 V, or less once 180 A is passed | until 3 each way are over 180 A | the result for the shunt trip |
| 4 | coil trip; 10 kΩ from TP52 to TP5 | 40 V, then 55, 65, 75, 85 | 2 each | trips every time |
| 5 | the same | 100 V, or less once 180 A is passed | until 3 each way are over 180 A | the result for the coil trip |
| 6 | both; **all blinding off, stand-in out, J4.13 closed** | the highest used above | 5 | trips every time, from the board as it will be used |

**Blinding the coil trip** is the short across R39: safe for T1, which must never be left open. **Blinding the shunt trip** lifts TP5 to about 1.50 V; check that by meter before each set.
In row 6 the current-direction latch may end a shot whose first pulse was cut short. Such a shot does not count; repeat it.

**Never above 100 V with coil 1, or 75 V with coil 2.** If a trip is so quick that 180 A is not reached, use coil 2 from 40 V up. If that is not enough either, stop: the reviewer decides
whether the measured delay proves the same thing. Do not raise the voltage.

## Pass

1. Rows 2 to 6: BUS_FAULT rises, both legs' gates go off, and nothing starts again.
2. **From the trip's highest allowed level (119 A shunt, 79 A coil) to gates off: 2.27 µs at most.** All stress figures for this board assume it.
3. Three shots in each direction over 180 A for each trip alone. `trip_test_a` is **the lower of the two trips' third-highest current**, whole amps, rounded down.
4. Transistor voltage at switch-off no more than 230 V above the bus. With the bus at its over-voltage trip, 288 V, that leaves 80 % of the 650 V rating.
5. Afterwards: no transistor shorted, about 10 kΩ from each gate to its source, BENCH-S57 D3 and D4 unchanged, and F's first session at 50 V as before.

**Stop at once** if a shot does not trip in rows 2 to 6, if BUS_FAULT rises but a gate stays on, if any gate rises above 2 V after switch-off, or if a figure is past its limit. Do not repeat a failed shot to see if it passes.

## When done

Remove the coil, the 1 kΩ, the 10 kΩ from TP5 and TP52, the link on R39 and the stand-in. Meter R39: 3.0 Ω. TP5 at rest: 1.07 V. **A link left on R39 or a resistor left on TP5 removes a trip without any sign**, so a second person checks both and signs.
Then BENCH-S57 F3, and `python3 bringup.py set trip_test_a N`.

## What this does not prove

- **A cold board at 100 V is not a hot one at 187 V.** The trip parts' delay should not depend on the bus, but the voltage kick and the transistors' losses do.
- With an aluminium pan the current climbs slower, 10 to 30 A per µs, and rings with the capacitors, whose voltage then adds to the coil's: over 1200 V across the coil's terminals at 160 A. This test has no capacitors in the path.
- The current-direction latch, the bus over-voltage trip and the firmware's own stops are tested elsewhere.
- One board, one day. **Aluminium and copper pans stay forbidden after a pass.**
