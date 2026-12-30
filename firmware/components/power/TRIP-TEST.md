# Full-current trip test, power board s59

**HOLD, 2026-12-30: no shot before [EDGE-TEST.md](EDGE-TEST.md) step 1 has passed to 40 A.** Its second reason is gone: D6 to D9 are 150 V parts now, and by our run of the model a trip at 120 to 180 A puts 83 to 141 V on them (110 in another model, over 150 in the harshest). The 60 V parts would have broken down in every trip.

**Written from the netlist and calculations, 2026-12-24, and corrected twice after an independent review; lowered from 100 to 95 V on 2026-12-29, for the 10 µF C5 and C6. Never run. The qualified reviewer must agree to this page before the first shot.**
It fills row 3 of [MAINS-S57.md](MAINS-S57.md): proof that each of the two hardware over-current trips, alone, switches the bridge off at 180 A or more.
It is done after [BENCH-S57.md](BENCH-S57.md) F2 and [EDGE-TEST.md](EDGE-TEST.md) step 1, and before F3, on the same setup. **No mains, and never more than 95 V on the bus.**

## How it works

No separate pulse rig. An air coil of about 1 µH takes the place of the cooker's coil and its capacitors, and the board's own bridge fires it.
The current climbs about 100 A in a microsecond, passes the trip level, and goes on climbing until the trip has acted. That highest current is the result.

**Why a failed trip should not destroy the bridge:** the bus is fed through 1 kΩ, so only the energy in the board's own 20.4 µF (22.4 at the top of their tolerance) can flow. With both trips dead the
current is at most bus voltage x √(C / L): 474 A at 95 V, and 481 A with every limit below used up. The transistors' pulse rating is 495 A at 25 °C.
**The margin is thin, and it is gone if any one of these is wrong: the coil's value in place, the bus voltage, the 1 kΩ, nothing else on the bus.** So each is checked. Figures: `hardware/cooker-set/tank/trip_shot.txt`.

| Bus | Most, both trips dead | Expected at switch-off, shunt trip alone | Coil trip alone |
|---|---|---|---|
| 40 V | 200 A | 126 A (92 to 164) | 111 A (93 to 145) |
| 55 V | 275 A | 146 A (105 to 205) | 131 A (106 to 182) |
| 95 V | 474 A | 198 A (139 to 302) | 182 A (139 to 276) |

**So 180 A is still expected at 95 V, but the coil trip only just reaches it:** in about 7 of 10 calculated boards. A quicker one stays below, and its trip is then raised as described under the shots. Never more than 95 V instead.
**Without a Rogowski probe raising is the usual way, not the exception:** this page then asks for 200 A, which the coil trip at its normal level reaches in only half the boards. Raised, all of them pass 200 A from 65 V up (201 to 260 A). A raised shunt trip may need 75 V for it (at 65 V 193 to 263 A, by the review of 2026-12-29).
**With the damper fitted (`hardware/cooker-set/power-s59/DAMPER.md`)** the bus holds 0.11 µF more: the bound goes from 481 to 482 A at 95 V, still under 495. A damper fitted after this test: repeat row 6.

## Extra equipment

| Item | Need |
|---|---|
| Air coil | 5 turns of 2.5 mm² solid insulated wire on a 40 mm plastic tube, 30 mm long, to start with. End each lead in a **tail of 1.0 mm wire or thinner: the board's holes are 1.2 mm. Never drill them** |
| Meter for it | the LCR meter for the main coil, if it reads 1 µH to 0.05 µH at 100 kHz: try it on a known part first |
| Series resistor | 1 kΩ, 10 W or more, in supply B's + lead, **at the bus end** |
| Blinding and raising parts | 10 kΩ and 120 kΩ for the shunt trip; an insulated wire link and 2.0 Ω 1 W, not wirewound, for the coil trip |
| Clamp and cover | plastic or wood only. No metal within 100 mm of the coil except the board |
| Current measurement | **strongly advised: a Rogowski probe,** 600 A peak or more, 10 MHz or faster, rented. Without it, R39 worked back as below |
| Scope | four channels, 100 MHz, single shot, saves its samples; probes for the HOT side as in BENCH-S57 |

## Extra access points

`bench.py` checks them against the board.

| Point | Net | Side | Use |
|---|---|---|---|
| C208.1 | coil_feed | through | air coil. Its place is empty; this is the hole nearer T1 |
| C218.1 | sw_b | through | air coil. Its place is empty too |
| TP5.1 | ocp_node | bottom | shunt trip, HOT |
| TP52.1 | ref25 | bottom | shunt trip, HOT |
| R42.2 | ct_sense_mon | top | coil trip, low-voltage side |
| R39.1 | ct_s1 | top | current reading, low-voltage side |
| R39.2 | ct_s2 | top | current reading and coil trip, low-voltage side |

| To do this | Fit |
|---|---|
| Blind the shunt trip | 10 kΩ from TP52 to TP5. TP5 then rests at 1.50 V instead of 1.07 |
| Blind the coil trip | a link across C183, the small capacitor beside R42: it joins R42.2 to the 1.65 V middle. TP22 then stays at 1.65 V, and R39 still shows the current |
| Raise the shunt trip to about 185 A | 120 kΩ from TP52 to TP5. TP5 then rests at 1.12 V |
| Raise the coil trip to about 183 A | 2.0 Ω across R39. R39 then reads 6.0 mV per amp |

**Hands on the board only when supplies P and B are both off and unplugged, and the bus meter reads under 5 V.** That goes for every soldering, clip and ohm check below.
Wire TP5 to TP27 out to shrouded sockets beforehand: its voltage is read with supply P on, hands off.

## Set up

1. **Unplug the cooker's coil from J2 and J5** and cover both. Leave its sensor and all other sensors, and all fans, plugged in: the firmware asks for them.
2. Solder in the air coil. The holes are 81 mm apart, so its leads cannot be twisted all the way: keep them short, over the board's top. Clamp it: it kicks. Fit the cover.
3. **Measure the coil as it now sits,** cover on: the board's copper lowers it. Put the meter's clips **on the pins of Q2 and Q5 themselves (Q2.3, Q5.3), never through the wired-out leads:** those add about 0.5 µH, and a coil that reads right through them is far too small.
   First zero the meter with its clips the same 58 mm apart, joined by a straight thick wire. **It must read 0.95 to 1.10 µH;** 0.90 is the true least, and the rest is the meter's error. Squeeze the turns together for more, pull them apart for less. Measure it again after row 3 and whenever it was touched.
4. Fit the 1 kΩ. **Refit BENCH-S57's 10 kΩ across the bus,** which F took off: it empties the bus in about a second; without it that takes 24.
5. Fit the stand-in for the current signal and open J4.13 (BENCH-S57 E). Then only the trips can end a shot, except one whose first pulse was very short: the stand-in itself may end that. PERMIT then falls without BUS_FAULT. Such a shot does not count.
6. Set supply B's **voltage limit to 106 V** and its current limit to 50 mA. It must not be able to give more by a slip of the knob; if it has no such limit, use another supply.
7. Scope, first arrangement: R39.1 and R39.2 on two ordinary probes, grounded to J4's signal ground, shown as their difference (with a Rogowski probe, that instead); BUS_FAULT at TP20 to TP39, **with 1 kΩ in series at TP20**, because a short there hides both trips; Q6.1 to Q6.3, the gate, on an isolated probe. **At least 20 µs before the trigger:** the gate can rise 10 µs after the current starts.
   Second arrangement, for half the shots: Q5.3 to Q6.3, the transistor's voltage, in place of the gate. Then both for Q3 (Q3.1 to Q3.3, Q2.3 to Q3.3).
8. **Null shot:** at 40 V, the isolated probe's two tips together on Q6.3. What it shows is pickup from the air coil. Note it; over 5 V, move the leads.
9. Cover, eye protection, the second person at the switch. Nobody touches anything from the moment supply P or B is on until both are off and the bus meter reads under 5 V.

**Reading the current from R39.** Its 100 nF makes it lag, so the picture is too low by 15 to 30 A. Save the samples and work back:
current = (v + 0.3 µs x slope of v) / 15.0 mV; with 2.0 Ω across R39, (v + 0.12 µs x slope) / 6.0 mV. Use T1's ratio as measured in F2. **Check:** between 20 and 60 A the slope must be true bus volts divided by the coil's µH, in A per µs, within 10 %; higher up it falls off as the bus empties.
If not, rent the probe. **Without the probe, ask for 200 A wherever this page says 180:** the check leaves 10 % open. Expect to raise the coil trip for it, and perhaps the shunt trip. Never add up time and slope instead of measuring the peak: that reads high.

## One shot

1. **BENCH-S57's rule P: supply P and supply B at zero, then power-cycle the controller.** Wait for relay K2's click, **then raise P from zero to 150 V within 20 s.** `diag stage` must say `K2 closed`; if K2 let go first, P back to zero and wait for its next click.
   Never the other way round: the controller closes K2 by itself, and with P already up that puts the whole surge on K2's contact. Then supply B on. When the bus meter is steady, write down supply and bus. **True bus = the monitor's reading x 1.02. It must be 0.89 to 0.93 of the supply.** Equal to the supply means the 1 kΩ or the 10 kΩ is missing: stop.
   The monitor must never read over 93 V.
2. BENCH-S57's start sequence, ending in `bench start 200 CONFIRM`. **After a trip the console says `refused` and the fault is `hardware`. That is the expected answer: the shot was fired. Do not repeat the command.**
3. Supply B off. Save the scope's samples: **the record must reach 2 µs past the edge, not only show the edge.** One model has a second event about 0.9 µs after a trip of 180 A or more at a low bus: the current swings back, and the transistor that switched off gets a second kick (374 V and more at the drain with a bus of 50 V). Its author gives it 40 %. Look for it on every picture. Write down: bus voltage, which trip was active, which way the current went, highest current, time from the trip's highest allowed level to the gate falling, highest transistor voltage.
4. Supply P off as well and turned to zero, both unplugged, bus under 5 V. No transistor shorted: over 1 kΩ, meter + on the first point of each pair (C6.1 to Q2.3 and Q5.3; Q2.3 and Q5.3 to Q3.3). **At C6.1 use the bus lead's soldered tail, not the bus monitor's socket:** that has 100 kΩ in it and would hide a short. Then the next shot.

**Which way the current goes (changed on 2026-12-29).** The outputs are released at a zero of the timer, so the first pulse is always whole, and the trip comes inside it. The image decides its direction, not chance:
`bringup.py flash bench PORT` sends it through Q2 and Q6, from sw_a to sw_b; **`bringup.py flash bench-q3 PORT` through Q5 and Q3, from sw_b to sw_a.** Nothing else differs between the two. Do rows 1 to 5 with the first, then again with the second.
**Prove the direction on the first shot after each change of image:** the sign of R39's signal turns over. Flash `bench` again when done; F3 and everything after it use that one.
**The gate and the voltage kick can be judged only on the low transistor that was carrying the current:** Q6 when the current flows from sw_a to sw_b, Q3 the other way. The other one shows a gate already off and a diode's drop; count that shot for its current only.

## The shots, in this order

Go to the next row only if every shot in the row passed. Before each row, prove what is blind: TP5 1.50 V, or under 0.1 Ω from R42.2 to R39.2. **Before a raised row, prove what is raised too:** TP5 1.11 to 1.13 V, or the 2.0 Ω part metered before it is fitted. A wrong part there means both trips are dead.

| # | Active | Bus | Shots | Must show |
|---|---|---|---|---|
| 1 | **neither**: both blinded. Trigger on Q6's gate | 40 V | 2 | **120 to 200 A,** and `diag power`, read **before supply P goes off,** shows BUS_FAULT 0 and no fault. No current means nothing was tested |
| 2 | shunt trip; coil trip blinded | 55 V, then 65, 75, 85. Trigger on BUS_FAULT | 2 each | trips every time |
| 3 | the same | 95 V, or less once 180 A is passed (200 without the probe) | until 3 with each image are over 180 A and pass rule 6 is met, 24 at most | the result for the shunt trip |
| 4 | coil trip; shunt trip blinded | 40 V, then 55, 65, 75, 85 | 2 each | trips every time |
| 5 | the same | 95 V, or less once 180 A is passed (200 without the probe) | as row 3 | the result for the coil trip |
| 6 | both; **all blinding and raising off, stand-in out, J4.13 closed** | the highest used above | 5 | trips every time, from the board as it will be used |

A shunt trip at its highest allowed level may not fire at 40 V: there is not enough current. That is why row 2 starts at 55.
In row 6 the current-direction latch may end a shot whose first pulse was cut short. Such a shot does not count; repeat it. Row 6 shows only the quicker of the two trips.

**A quick board is a good board, and may stay under 180 A** (without the probe: under 200, and half of them will). Then **raise the trip under test**, keep the other blinded, and repeat row 3 or 5 **from 65 V, going up only until 180 A is passed, 200 without the probe:** about 190 to 270 A there. A raised shunt trip may need 75 V for 200 A. At 95 V it could be 357.
Those shots prove the switch-off at 180 A; the shots at the normal level, which must all have passed, prove level and time. **Never raise the voltage or make the coil smaller instead.**

## Pass

1. Rows 2 to 6: BUS_FAULT rises, the gate of the transistor carrying the current falls, and nothing starts again.
2. At the normal levels, **from the trip's highest allowed level (119 A shunt, 79 A coil) to the gate off: 2.27 µs at most.** All stress figures for this board assume it. If the current never reached that level, it passes.
3. Three shots in each direction over 180 A for each trip alone. `trip_test_a` is the third-highest current of the worst of the four sets (two trips, two directions), whole amps, rounded down. **Measured without the probe, divide it by 1.1 first.**
4. The kick at switch-off no more than 230 V above the bus, on Q3 and on Q6, at 180 to 260 A. With the bus at its over-voltage trip, 288 V, that leaves 80 % of the 650 V rating. **Read it on the first shots of row 2, and again within the 2 µs after the edge: a sound board may fail here.** The model of 2026-12-30 gives 216 to 255 V above a bus of 95 V (174 to 241 with the old diodes). The limit is not raised for that: **over 230 V, stop and show the reviewer** (`hardware/cooker-set/OPEN.md` R30). In the same model the kick shrinks as the bus rises: 136 to 177 V at 288 V, 465 V at the pads and 505 on the die at the most.
5. Afterwards: no transistor shorted, about 10 kΩ from each gate to its source, BENCH-S57 **D2, D3 and D4** unchanged, and **F1's first session and F2** as before: 15.0 mV per amp proves R39 and R42 are as they were.
6. For each trip, on Q3 and on Q6: at least two shots that show the gate falling, and two that show the kick, each with that transistor carrying the current.

**Stop at once** if a shot in rows 2 to 6 does not trip, if BUS_FAULT rises but a gate stays on, or if a figure is past its limit. Do not repeat a failed shot to see if it passes.
A gate reading over 2 V for less than 0.1 µs at switch-off can be the lead's own voltage: compare with the null shot, and ask the reviewer.

## When done

Remove the air coil, the 1 kΩ, the 10 kΩ or 120 kΩ from TP5 and TP52, the link at R42, the 2.0 Ω at R39 and the stand-in. TP5 at rest: 1.07 V. Not under 0.1 Ω from R42.2 to R39.2: about 1 kΩ.
**A part left on removes or weakens a trip without any sign**, so a second person checks each place, then pass rule 5, and signs.
Then BENCH-S57 F3, and `python3 bringup.py set trip_test_a N`.

## What this does not prove

- **A cold board at 95 V is not a hot one at 187 V.** The trip parts' delay should not depend on the bus, but the voltage kick and the transistors' losses do.
- With an aluminium pan the current climbs slower, 10 to 30 A per µs, and rings with the capacitors, whose voltage then adds to the coil's: over 1200 V across the coil's terminals at 160 A. This test has no capacitors in the path.
- At 100 A per µs, R5's own small inductance can make the shunt trip act early. About 0.14 V from 1.5 nH, by a reviewer's sum, is more than the trip's own threshold before its filter: expect the shunt-alone shots to switch off below the table's figure and to need the raised trip. That is no fault of the board. The real level is the one BENCH-S57 D3 and D4 measured.
- The kick on the two upper transistors is not seen.
- The current-direction latch, the bus over-voltage trip and the firmware's own stops are tested elsewhere.
- One board, one day. **Aluminium and copper pans stay forbidden after a pass.**
