# Switching edges, one pulse at a time, power board s59 R3

**Written from models and the netlist, 2026-12-30. Never run. The qualified reviewer must agree to this page before the first shot.**
Why: C55, C56, C62 and C63, 4.7 nF from gate to source, are ordered EMPTY, and D6 to D9 are 150 V diodes (`zapote/power-stage-120v/DECISIONS.md` 95). Models say the edges are cleaner so. Nobody has measured it.
When: after [BENCH-S57.md](BENCH-S57.md) F2a, before [TRIP-TEST.md](TRIP-TEST.md), before the air guide goes on (G). **No mains.**

## Before more than 20 A in the coil: all five

1. Step 1 has passed to 40 A.
2. The short step 2 has passed.
3. Step 3: the driver's disable delay is **190 ns or less. No exception.**
4. The current-direction detector has been shown to stop the bridge. BENCH-S57 E, session 0, shows it with a dead bus and no current. No page shows it with current yet: whether session 0 is enough is part of question R29.
5. The qualified reviewer's **written yes to exactly the gap below**, question R29 in `hardware/cooker-set/OPEN.md`.

**The gap: a hard edge at 170 V is not tested here, and may not finish.** In two of three models a transistor that switches on into its partner's conducting diode at 170 V and 10 A or more does not get through: the edge swings back 27 to 43 times in a microsecond, and the diode is driven past its 70 V/ns each time.
Only two things prevent it: the current-direction detector and the firmware. Neither has met hardware.

| If a hard edge comes at 170 V | By the models |
|---|---|
| the detector works | the edge ends within the cycle: 9 to 39 mJ, 3 to 10 K in the die |
| **the detector is dead** | the firmware ends it after about 10.6 ms: **54 to 139 K more in the die for each event,** silicon alone, hard edges half of the time assumed. A hot transistor may not survive that |

## What needs which gear

| Step | 200 MHz probes | Supplies P and B | Mains | Must be done before |
|---|---|---|---|---|
| 1. soft pulses to 40 A | **yes** | **both** | no | the trip test; more than 20 A in the coil |
| 2. hard pulses on purpose, 50 V, and 100 V without current | **yes** | **both** | no | more than 20 A in the coil |
| 3. the driver's disable delay | no, 100 MHz does | P only, bus dead | no | step 2 |
| 4. heat at 17.5 and 20 A | no, thermocouples | no | yes, `MAINS-S57.md` part 3 | 22 A |
| 5. soft pulses at 50 and 56 A | **yes** | **both** | no | 22 A |

Without the 200 MHz probes steps 1, 2 and 5 are **not done**: the ringing is at 85 to 130 MHz, and a slower probe shows it too small. Then the coil stays at 20 A.

## Every number on this page, in one place

Fitted: D6 to D9 RB058LAM150TR, 150 V; R53, R54, R57, R58 1 Ω; the four gate places empty. No other part is a cure for a failed step: **stop and show the reviewer.**

| Name | Value | From |
|---|---|---|
| diode in reverse, stop | **120 V,** own and partner's | 80 % of 150 V |
| drain, stop | **300 V at the pads, every step** | under half of 650; the die sees up to 1.7 times the pads |
| gate, hard pulse | the pad rises in one go, the node turns over once | |
| disable delay, stop | **190 ns** | controller C39 |
| most current in step 1 and 5 with every trip dead | 180 A | `hardware/cooker-set/tank/edge_shot.txt` |

Expected in soft pulses, 25 °C, source lead 6.6 nH; in brackets with 9.3 nH, the longest lead taken:

| Bus | Broken current | Drain at the pads, V | Gate pad to source pad, V | Diode in reverse, V |
|---|---|---|---|---|
| 50 V | 20 A | 125 (121) | −38 (−47) | 31 (46) |
| 50 V | 30 A | 151 (163) | −72 (−82) | 34 (70) |
| 100 V | 20 A | 140 (153) | −43 (−52) | 20 (42) |
| 100 V | 30 A | 194 (196) | −70 (−84) | 34 (70) |
| 100 V | 40 A | 234 (236) | −98 (−123) | 47 (110) |
| 170 V | 20 A | 192 (196) | −42 (−53) | 13 (43) |
| 170 V | 30 A | 216 (224) | −71 (−84) | 24 (70) |
| 170 V | 40 A | 262 (250) | −99 (−122) | 46 (110) |
| 170 V | 50 A | 298 (294) | −132 (−164) | 77 **(156)** |
| 170 V | 56 A | **328 (316)** | −153 (−189) | 97 **(166)** |

One model with the diode's capacitance as it really changes with voltage. Another gives 68 V at the diode at worst, the harshest 241.
**The gate pad shows the source lead's voltage, not the gate inside the transistor.** Tens of volts below zero are expected. "Off gate over +2 V" and "gate past ±20 V" are no rules for this board; do not stop at them.

## How a single pulse is fired

This is for steps 1 and 5. No new rig, the board's own shunt trip ends the pulse. Set up as in TRIP-TEST, "Set up" and "One shot", with these differences:

1. **Another air coil: 10 µH for a bus of 50 and 100 V, 20 µH for 170 V,** each within 10 %, measured in place on Q2.3 and Q5.3, thin tails in C208.1 and C218.1. **Never TRIP-TEST's 1 µH coil here: at 170 V it could pass 800 A.** Label the three; only one in the room.
2. With every trip dead 180 A at most can flow, under half of the 495 A the transistors may take. Leave the coil trip as it is.
3. Supply B's voltage limit: 55, 110 or 187 V for a true bus of 50, 100 or 170 V, through the 1 kΩ, 10 kΩ across the bus.
4. The TP5 resistor of BENCH-S57 (47 kΩ and the ten-turn 100 kΩ; for 50 A and more add 22 kΩ in series) from TP5 to TP27 lowers the trip. First its zero: no current, turn it down until BUS_FAULT rises; that is **R0**, about 83 kΩ. Then R0 times the factor, metered with everything off:

   | Break | 50 V, 10 µH | 100 V, 10 µH | 170 V, 20 µH |
   |---|---|---|---|
   | 10 A | 1.04 | - | - |
   | 20 A | 1.17 | 1.08 | 1.11 |
   | 30 A | 1.34 | 1.23 | 1.26 |
   | 40 A | - | 1.42 | 1.46 |
   | 50 A | - | - | 1.73 |
   | 56 A | - | - | 1.95 |

   Start each column at its top. The delay is an estimate, so the real current is off by −4 to +10 A: **read it, then correct the resistor.**
   - **The first rows may not be possible this way.** There the trip's level is only 4 to 9 A, 2 to 5 mV at TP5, and the ringing of the first edge will probably set it off early. That errs on the safe side. Such a shot does not count; if it keeps happening, write it down and go on to the next row, in steps of 5 A.
   - 50 V and 30 A is the slowest shot, about 9.1 of the pulse's 10 µs. 40 A does not fit at 50 V.
   - 56 A can come out as 64. The coil trip acts from 67 A at its quickest: if it was the one that acted, the shot still counts, at the current read.
5. **Reading the current at the break:** TP22, 15.0 mV per amp, the last value before it turns. Its filter of 0.3 µs makes it read low: add 0.3 × the slope in A per µs. That is 1.5, 3 and 2.5 A in the three columns.
6. The current-direction stand-in on, J4.13 open, as in TRIP-TEST. Rule P holds.
7. `bringup.py flash bench` breaks the current in **Q2 and Q6**, `bench-q3` in **Q5 and Q3**. Both, so that all four are seen. **With both, a diode probe at D7 and then at D9:** under `bench` D9 is Q6's own diode and D7 the partner's of Q2; under `bench-q3` the other way round.
8. Probes on short twisted leads soldered to these pads; `bench.py` checks them. The empty capacitor places are the gate points.

   | Point | Net | Side | Use |
   |---|---|---|---|
   | C55.1 | leg_a-gate_h | top | Q2, gate |
   | C55.2 | sw_a | top | Q2, its return |
   | C56.1 | leg_a-gate_l | top | Q3, gate |
   | C56.2 | leg_ret | top | Q3, its return |
   | C62.1 | leg_b-gate_h | top | Q5, gate |
   | C62.2 | sw_b | top | Q5, its return |
   | C63.1 | leg_b-gate_l | top | Q6, gate |
   | C63.2 | leg_ret | top | Q6, its return |
   | C12.1 | bus_p | top | Q2, drain |
   | C12.2 | sw_a | top | Q2, source |
   | C13.1 | sw_a | top | Q3, drain |
   | C13.2 | leg_ret | top | Q3, source |
   | C19.1 | bus_p | top | Q5, drain |
   | C19.2 | sw_b | top | Q5, source |
   | C20.1 | sw_b | top | Q6, drain |
   | C20.2 | leg_ret | top | Q6, source |
   | D7.1 | leg_a-off_l | top | diode of Q3, + |
   | D7.2 | leg_a-gate_l | top | diode of Q3, − |
   | D9.1 | leg_b-off_l | top | diode of Q6, + |
   | D9.2 | leg_b-gate_l | top | diode of Q6, − |

   **All HOT.** Isolated probes of 200 MHz or more, 600 V, tips as close as the pads allow. First a null shot, both tips on one pad.

## The steps

**1. Soft pulses.** Each of the four transistors, in the table's order: 50 V, 100 V, 170 V; two shots each. Must show:
- the switch node makes one swing, no step, no second kink;
- the drain near the table, its ringing down to a tenth within 100 ns. **Over 300 V: stop and think.** It would mean that the harshest of the three models is the right one;
- the gate pad: one dip in step with the current, then ringing that dies. −53 V at 20 A and 170 V means a source lead of 9.3 nH: the figures in brackets then hold;
- the diodes, D7 and D9 in turn, own and partner's. **Over 120 V: stop, no higher current,** and show the reviewer. At 50 V as well: in some models the diode sees more there than at 170.

**2. Hard pulses on purpose, cut short:** a transistor switches on while its partner's diode carries the current. After step 3, and only with the 150 V diodes.
**The whole step is this: 50 V at 0, 10 and 20 A on all four transistors; then, if all four were clean, 100 V at 0 A. Not on this board: 100 V from 10 A up, and anything at 170 V.** Normal running does not need those edges, and they could cost the only good board.

**How to fire it: the image `bench-edge`,** one typed line, one double pulse, then everything off. Reviewed twice on paper, never run (2026-12-30). It offers the four shots of this step and refuses everything else.

Two of the four transistors get no command in a shot, so no overlap can short a leg (`hardware/cooker-set/tank/edge_pulse.txt`):

| Under test | Stays on | Carries the pause, and is switched into | Never commanded | Diodes to measure |
|---|---|---|---|---|
| Q2 | Q6 | Q3's body diode | Q3, Q5 | Q2's and Q3's |
| Q3 | Q5 | Q2's body diode | Q2, Q6 | Q3's and Q2's |
| Q5 | Q3 | Q6's body diode | Q6, Q2 | Q5's and Q6's |
| Q6 | Q2 | Q5's body diode | Q5, Q3 | Q6's and Q5's |

| Bus | Wanted | First pulse | Pause | Second pulse | Real current switched into | Highest |
|---|---|---|---|---|---|---|
| 50 V | 0 A | none | - | 1.5 µs | 0 | 4 A |
| 50 V | 10 A | 4.5 µs | 3 µs | 1.5 µs | 8 to 13 A | 17 A |
| 50 V | 20 A | 8.5 µs | 3 µs | 1.5 µs | 15 to 25 A | 28 A |
| 100 V | 0 A | none | - | 1.5 µs | 0 | 8 A |

*Set up* as for step 1, with these differences:

1. **The 20 µH air coil for both voltages.** Measured in place on Q2.3 and Q5.3: 18 to 22 µH. The 10 µH and the 1 µH coil are out of the room, the cooking coil is off its terminals.
2. **No resistor at TP5.** The board's trips stand at their own levels and are only a net here.
3. **The mains cord is out of the wall and in the tester's hand** whenever supply B goes on, and stays in sight after that. Supply B: limit 55 V, later 110 V, through the 1 kΩ, 10 kΩ across the bus. Never 187 V. Rule P holds.
4. The current-direction stand-in on, J4.13 open. It blinds that detector for this step; the over-current trips, the bus trip and the driver's enable stay.
5. `bringup.py build bench-edge`, then `bringup.py flash bench-edge PORT`; it asks for the word EDGE. **It is not the cooker's program:** the panel says EDGE TEST: NO COOKING, the console `IMAGE bench-edge`. A fault or STAGE NOT RELEASED may show in its place; any other words: stop.

**Never touch or change the coil unless the meter on the bus reads under 5 V. Nothing on the board and nothing in the program can notice a coil changed with the bus up.**

*Before every session, and after every `bench stop`:*

1. Supply P on; K2 and K1 have clicked; supply B off. **The meter on the bus reads under 5 V and stays there for 10 s.** With K1 shut, a cord left in the wall would hold it near 170 V. If it does not fall, find out why first.
2. `bench qualify CONFIRM`. It is refused with the bus over 25 V or K1 not shut. It runs a shot for each transistor with the drivers off and compares the pads.
3. **On every new board, with a scope on J4.5 to J4.8, one by one and then two at a time:** the pads show the pulses of the table for 50 V, 20 A, both of a pair end together, and there is no spike at start, before the first pulse or after the last. **Until that has been seen, no supply B.**
4. The console names the slowest look of the read-back. Write it down. By count 70 to 100 ns (chip at 240 MHz); over 200 it refuses by itself.

*Then* supply B on, wait until the bus stands, and type, for example:

    edge q2 50 0 CONFIRM
    edge q2 50 10 CONFIRM
    edge q2 50 20 CONFIRM
    edge q2 100 0 CONFIRM

`q2`, `q3`, `q5`, `q6`. The order is always the one above and the program keeps to it. **Once the bus was under 25 V, for a probe or a coil, it starts again at 50 V, 0 A.** All four transistors at 50 V first; 100 V only when all four were clean there.

It also refuses:

- a second shot within 10 s, and any within 10 s of a start;
- a bus more than 10 % from the volts typed, and **any bus over 110 V, whatever was typed. That is also what mains look like: if it says so, pull the cord first, then look at supply B;**
- mains seen by the zero detector in the last 2 s, or a detector that does not answer;
- a standing fault, a tripped latch, fans or sensors not as they must be, or pads that did not follow in the trial.

`bench stop` ends the readiness. **Then supply B down before `bench qualify CONFIRM`.** After `PERMIT fell` or `FIRED WRONG`: supply B off, find out why, switch off and on.
`FIRED, but the read-back missed it`: the shot was fired, only not checked. It does not count; repeat it.

*After every shot, before the next, read the coil's current.* The program sees a trip, not a wrong current:

- 50 V, 0 A: about 3 A at the end of the pulse. **Over 5 A: wrong coil. Stop.**
- 50 V, 10 A: 8 to 13 A at the first break. **15 A or more: the 10 µH coil. 2 or 3 A: a cooking coil. Stop.** The 1 µH coil trips the board here at the latest.
- In the pause the current stays level. If it falls to zero, something other than the partner's diode carries it. Stop.

Expected, 25 °C, three models:

| Bus | Current | Drain at the pads, V | Diode in reverse, V |
|---|---|---|---|
| 50 V | 0 A | 153 to 194 | 52 to 112 |
| 50 V | 10 A | 146 to 207 | 48 to 130 |
| 50 V | 20 A | 131 to 224 | 44 to **158** |
| 100 V | 0 A | **240 to 270** | 80 to **160** |

**100 V without current comes near the 300 V stop on a sound board, and the diode may pass its 120 V in every row but the first.** Neither stop is raised for that. A shot over one of them means: **stop and show the reviewer.** It does not say that the board is bad.
Must show:
- the gate pad of the transistor switching on rises in one go, and the node turns over once. **If the pad falls back to about 6 V and the node flips back: stop, write it down, go no higher.** One of the three models shows returns even at 50 V, and with the longest lead does not finish at 20 A there. That does not make the board bad. It says that everything rests on the detector, and the reviewer must see the picture before more than 20 A;
- the drain and the diodes, own and partner's, under their stops;
- **no 100 V if any diode showed more than 75 V at 50 V and 0 A.** It could then pass its stop at 100 V. Note the true bus volts with each reading and scale the diode's to 50 V first: a bus at 45 V reads a tenth too kind;
- the slope at the partner's diode at 20 A: over 70 V/ns, write it down for the reviewer.

*Afterwards* flash the image needed next and read its first words before any coil or mains goes back on.

**3. The driver's disable delay,** with BENCH-S57 E4: from TP18 (TP38) rising to R18.1 and R20.1 falling, both probes matched to 5 ns first, cold and warm. **190 ns or less: the current-direction detector stops the first hard edge. Longer: no more than 20 A in the coil, ever, on this board.** Step 2 does not make up for it any more, since it does not reach 170 V.

**4. Heat at 17.5 and 20 A** with the pan of the largest lag, in MAINS-S57 part 3: the four transistors by thermocouple, and R10, R12, R18 and R20, equal between the legs and steady.

**5. Step 1 again at 170 V, 50 and 56 A,** before the 22 A step. At 28 A in the coil and 60 degrees of lag the bridge breaks about 49 A at the mains' crest, at 75 degrees 54 A.
**At 56 A a sound board is expected to pass the 300 V stop** (316 to 328 V). So the reviewer sees step 1's pictures first and says, in writing, whether and how far this step goes. **With a source lead of 9.3 nH by step 1's gate pad, do not do it:** the diode would reach its breakdown, about 165 V. Then no 22 A.

## When done

Take off the coil, the TP5 resistor, the leads at D7, D9 and C12 to C20. TP5 at rest: 1.07 V. A TP5 resistor left on makes the cooker trip early. Then TRIP-TEST.

## What this does not prove

- **That a hard edge at 170 V finishes, or that the board lives through one.** See the gap at the top.
- The gate inside the transistor is not seen, only its pads. Nor is the die's own voltage: it is up to 1.7 times what the pads show.
- D6 and D8, the diodes of the two upper transistors, are not measured.
- One pulse says nothing about heat, and a cold board nothing about a hot one.
