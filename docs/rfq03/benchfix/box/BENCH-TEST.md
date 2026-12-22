# Testing the box on its own

Do this before the box meets Bench 1. Nothing here is above 30 V, except a harmless kick to about 69 V, a few ms long, on Q1 when the relay lets go. **Any wrong result: power off, find the cause, start again from step 1.**

`sh check.sh` walks this sheet in simulation on a good board, start to finish, at three tolerance corners, and on ten bad boards that it must fail. It does not cover the resistance table, step 2a,
currents, the LEDs and their labels, your wiring, or the real Pico.

**Need:** two 24 V supplies and one 3.3 V supply, floating, with adjustable voltage and current limit; multimeter; scope (two channels at least); the panel switches; E-stop; the TEST and
BENCH plugs; two 24 V relays in place of the contactor coils, **coil 160 Ω to 3 kΩ** (not filament lamps, whose inrush can trip FIELD); the Pico with its [firmware](../pwm). Part numbers are in [ORDER.md](ORDER.md).

**Before the boards arrive:** load the Pico and check all four outputs on the scope, with every command in [../pwm](../pwm/README.md). That firmware has never run on real hardware.

## Wiring

Buzz every wire from its header pin before power. Plug makers number from the wire side, so go by the positions and names below.

**Dummy harness in place of Bench 1.** L1 to L6 are links you can open from outside: a switch or a 2-pin jumper in the wire. P4A and P4B are switches.

| Plug | Join | Pretends |
|---|---|---|
| P2 | **L1:** 1 to 3. **L2:** 10 to 2. Fixed: 12 to 4. Movable: 11 to 4 | bias good; no bus fault; bus at zero |
| P3 | **L3:** 8 to 2. **L4:** 9 to 4. **L5:** 10 to 6. **L6:** 11 to 7 | current quiet; mirrors A and B follow FIRE; bus dead |
| P9 | dummy relay A coil on COIL_A+ and SINK_A, B on COIL_B+ and SINK_B; `+` ends on COIL if the relays have diodes | contactor coils |
| P4 | **P4A:** SINK_A to FIELD-. **P4B:** SINK_B to FIELD- | the board's coil drivers |

**Panel, E-stop and mode plugs**

| Plug | Wire |
|---|---|
| P11 | 1 is the common feed. Toggles from 1 to: 2 WINDOW, 3 HOLD_A, 4 FIRE_A, 5 HOLD_B, 6 FIRE_B, 7 PERMIT, 8 PWM. RESET (normally open) 1 to 9. STOP (normally closed) 1 to 10 |
| P12 | E-stop, two normally closed contacts: 24V to RLY+, and 24V to ESTOP_NC |
| P10 | TEST plug: FIELD+ to TEST_PLUG. BENCH plug: FIELD+ to BENCH_PLUG |

**Pin positions**, looking down on the board with the P2 and P3 edge nearest you. The other plugs have their names printed.

| Header | Row nearer the board centre, left to right | Row nearer the edge, left to right |
|---|---|---|
| P2 | 1 to 8 | 9 to 16 |
| P3 | 1 to 6 | 7 to 12 |
| P5 | 1 (+), 2 (ground) | 3 (+), 4 (ground) |
| **P11** | **2, 4, 6, 8, 10, 12** | **1, 3, 5, 7, 9, 11** |
| **P6** | **2, 4, 6, 8, 10, 12, 14** | **1, 3, 5, 7, 9, 11, 13** |

**Where to put the probe.** The plugs cover the command pins. Each command also appears on one end of a resistor just above P2 and P3. Scope and meter ground: P6 pin 12, 13 or 14, on a short wire.

| HA | LA | HB | LB | PERMIT | WINDOW | HOLD_A | FIRE_A | HOLD_B | FIRE_B |
|---|---|---|---|---|---|---|---|---|---|
| R80 left | R82 lower | R84 lower | R86 left | R92 lower | R87 lower | R88 left | R89 left | R90 left | R91 left |

**Lamps.** The board prints V3 for the 3.3 V fault, FLD for FIELD, BF for BUS_FAULT, MIR for MIRROR. Three things that look wrong and are not: the red cause lamps are random until RESET is first held; red BUS_LIVE
is lit whenever P2 and P3 are unplugged; amber PERMIT_D is lit whenever the TEST or BENCH plug is in.

## Before power

Nothing plugged in.

| Measure | Expect |
|---|---|
| PS1 | its body fills the printed box. Fitted backwards it hangs about 4.5 mm over the pin side and would put 24 V on the 3.3 V rail: do not power it |
| P12 24V to P12 GND (after D1, red lead on 24V) | about 9 kΩ once the reading settles; not under 1 kΩ |
| P1 `+` to GND; P5 `+` to GND; P7 3V3 to GND; P8 FIELD_IN to FIELD- | none under 100 Ω |
| P8 FIELD- to P1 GND (field to box) | over 10 MΩ |
| P9 COIL_A+ to P8 FIELD_IN, and COIL_B+ to FIELD_IN | about 100 kΩ: the relay is open |
| P10 K3_CHAIN to P8 FIELD_IN | over 100 kΩ |

## First power

**Before P1's first use, meter its plug against the board's `+` and GND marks.** Plug and unplug P1 and P8 only with their supplies off. P1 has no surge clamp: plugged in live on long leads, 24 V can ring above
the 36 V limit of PS1 (YLPTEC's part, as ordered; RECOM's part of the same name stops at 28 V). Set P5 and P8 with the multimeter at the board, not by the supply's display.

| Step | Do | Expect |
|---|---|---|
| 1 | Only P1, limit 0.1 A. **The first time, turn it up by hand from 0 V** with the meter on P7 3V3 | it levels off near 3.3 V. **If it passes 3.6 V, stop.** At 24 V: under 60 mA; P7 3V3 reads 3.15 to 3.45 V; OK1 and OK2 dark |
| 2 | Off. Fit E-stop, switches (all off), dummy harness with L1 to L6, P4A and P4B all closed, TEST plug. P5 at 3.30 V limit 0.1 A, P8 at 24.0 V limit 0.4 A, then P1 | OK1, OK2 and red BUS_LIVE dark; all ten commands below 0.1 V; dummy relays out; under 1 V across each dummy coil |
| 2a | Scope on Q1's single pin and P7 3V3. Switch the P1 supply off and on five times | Q1 follows the 24 V supply up and down; no dip to 0 V longer than 1 ms while 24 V is present: the relay never pulls in by itself |
| 3 | Press and hold RESET, then let go | while held: all red cause lamps dark. On release OK1 and OK2 light, the relay clicks, **both dummy relays pull in**, and P10 K3_CHAIN to P8 FIELD- reads 24 V; the single pin on one side of Q1 to ground below 0.3 V: Q1 is fully on |
| 4 | Each toggle except PWM alone, on then off | only its own command goes to 3.3 V |
| 4a | P5 to 3.03 V, then back to 3.30 V | V3 lamp on, then off; nothing trips: the TEST plug only shows it |
| 5 | Press E-stop with WINDOW on | OK lamps out, dummy relays drop, K3_CHAIN under 1 V, WINDOW low, ESTOP lamp. Release: stays off. RESET with WINDOW on: refused |

P4A and P4B must stay closed: with no load, a 100 kΩ resistor holds COIL_A+ and COIL_B+ at 24 V even when the relay is open.

## PWM

**RESET** from here on always means: all seven toggles off, press RESET, let go, OK1 and OK2 light.

**Check P7's plug before it goes on:** GP2 to RAW_HA, Pico ground to GND, 3V3 left open. The wrong way round it puts the box's 3.3 V on a Pico output. Leads under 15 cm.

| Step | Do | Expect |
|---|---|---|
| 6 | RESET. WINDOW on. Pico on USB, P7 connected, PWM toggle off, `run` | signals at the Pico's own pins; nothing on HA, LA, HB, LB |
| 7 | PWM toggle on | four signals, same pattern as the Pico; never HA with LA, or HB with LB |
| 8 | STOP, WINDOW still on | PWM ends first, on all four together; WINDOW falls 1.3 to 3.1 ms later |
| 9 | RESET, PWM toggle on. The Pico is still running, so do not type `run` again. Press E-stop | all four low; note the time from contact to last edge |
| 10 | Release E-stop, RESET, PWM toggle on. Pull the USB cable | all four low and they stay low |

## Trips

**Set up:** toggles off, supplies off, fit the BENCH plug, supplies on. Plug the Pico in again, open its port, `run`.

**ARM** means: RESET. WINDOW, HOLD_A, HOLD_B on, then FIRE_A, FIRE_B, then PERMIT. Wait 1 s. PWM on. **See PWM on HA**, both dummy relays in, no red cause lamp lit.

**ARM before each row.** Each must put out both OK lamps, drop both dummy relays, stop PWM and light only the lamp shown. Undo the cause, close the link again: everything stays off and the lamp stays.

| Do | Trips at | Lamp |
|---|---|---|
| Turn P5 slowly down; write down the voltage at the trip | 3.07 to 3.11 V | V3 |
| Turn P5 slowly up, never past 3.6 V | 3.46 to 3.51 V | V3 |
| Turn P8 slowly down | 20.8 to 22.6 V | FLD |
| Turn P8 slowly up, never past 27.0 V | 25.8 to 26.7 V | FLD |
| Open L2 | at once | BF |
| Open L1 | at once | BIAS |
| Open L4; ARM again, open L5 | at once | MIR |
| PWM off, then open L3 | at once | CT |
| Pull the mode plug | at once | MODE |
| STOP | at once | none |
| E-stop | at once | ESTOP |

The two P5 ranges are the parts' own worst case, with nothing added for the meter. Use one good to 0.1 %, or widen each end by its error: a 0.5 % meter is 17 mV out here.

**Timed trips.** Scope in single shot.

| Do | Expect |
|---|---|
| Open L1. RESET, WINDOW, HOLD_A, HOLD_B, FIRE_A, FIRE_B, then PERMIT | PERMIT goes high and drops 0.06 to 0.15 s later; BIAS. **Close L1** |
| Open L4. RESET, WINDOW, HOLD_A, then FIRE_A | FIRE_A goes high and drops 0.20 to 0.47 s later; MIR. **Close L4** |
| ARM. Open L3 while PWM runs. Then PWM toggle off | nothing trips while PWM runs. After it, WINDOW falls 0.20 to 0.47 ms after the last PWM edge; CT |
| L3 still open: RESET | refused. **Close L3** |

If BIAS or MODE trips correctly but its lamp stays dark now and then, the board is still safe. Those two causes clear themselves nanoseconds after the lamp latch closes. Note it; 330 pF from U10 pin 6 (BIAS) or pin 9 (MODE) to ground is the fix to try.

**Refusals**

| Do | Expect |
|---|---|
| BENCH plug, all links closed. RESET. WINDOW, HOLD_A, HOLD_B on, PERMIT off; PWM toggle on, then PERMIT on | no PWM until the PWM toggle goes off and on again |
| Toggles off, supplies off, TEST plug, supplies on. RESET, then open L6 | trips, MODE |

## Mains path

Proves the K3 contact, the bus sensors and the precharge wait at 24 V, before any mains.

**Set up:** toggles off, supplies off. In place of the mode plug fit a plug with a **temporary** wire from K3_CHAIN to K3_ON. L6 open. Move the wire from P2.11 so it goes to P2.3 instead of P2.4. Supplies on.

| Do | Expect |
|---|---|
| RESET | OK1 and OK2; red BUS_LIVE lit; amber PERMIT_D dark |
| WINDOW, HOLD_A, HOLD_B, PERMIT on | PERMIT refused |
| PERMIT off. FIRE_A, then FIRE_B on | PERMIT_D lights 0.6 to 1.45 s after FIRE_B |
| PERMIT on | PERMIT goes high |
| Pull the plug | trips, MODE |

**Then take the temporary wire out of the plug, put P2.11 back to P2.4 and close L6.** That wire would hide a missing K3 on real mains.

**Pass:** every row right, twice, the second time after 30 minutes powered. Write the readings down and keep them with the box.
