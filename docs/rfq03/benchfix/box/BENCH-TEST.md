# Testing the box on its own

Do this before the box meets Bench 1. Nothing here is above 30 V, except a harmless kick to about 69 V, a few ms long, on Q1 when the relay lets go. **Any wrong result: power off, find the cause, start again from step 1.**

**Need:** two 24 V supplies with current limits, one 3.3 V supply, multimeter, scope (two channels at least), the panel switches, E-stop, the TEST and
BENCH plugs, two 24 V relays (under 0.15 A each; not filament lamps, whose inrush can trip FIELD) in place of the contactor coils, the Pico with its [firmware](../pwm).

**Dummy harness in place of Bench 1.** Make it once:

| Plug | Join | Pretends |
|---|---|---|
| P2 | 1 to 3; 10, 11 and 12 to 2 | bias good, no bus fault, bus at zero |
| P3 | 8 and 11 to 2; 9 to 4; 10 to 6 | current quiet, bus dead, mirrors follow FIRE |
| P9 | dummy load A on 1 and 2, B on 3 and 4 | contactor coils |
| P4 | 2 to 5 through a switch, 7 to 5 through a switch | the board's coil drivers |

## Before power

| Measure, nothing plugged in | Expect |
|---|---|
| P1.1 to P1.2; P5.1 to P5.2; P7.6 to P7.5; P8.1 to P8.2 | none under 100 Ω |
| P8.2 to P1.2 (field to box) | over 10 MΩ |
| P9.1 to P8.1, and P9.3 to P8.1 | about 100 kΩ: the relay is open |
| P10.6 to P8.1 | over 100 kΩ |

## First power

**Before P1's first use, meter its plug against the board's `+` and GND marks.** Plug and unplug P1 and P8 only with their supplies off. P1 has no surge clamp: plugged in live on long leads, 24 V can ring above
the 36 V limit of PS1.

| Step | Do | Expect |
|---|---|---|
| 1 | Only P1: 24 V, limit 0.1 A | under 60 mA; P7.6 reads 3.2 to 3.4 V; OK1 and OK2 dark |
| 2 | Off. Fit E-stop, switches (all off), dummy harness, TEST plug. P5 at 3.30 V limit 0.1 A, P8 at 24.0 V limit 0.4 A, then P1 | OK1 and OK2 dark; every command pin on P2 and P3 below 0.1 V |
| 2a | Scope on Q1's single pin and P7.6. Switch the P1 supply off and on five times | Q1 follows the 24 V supply up and down; no dip to 0 V longer than 1 ms while 24 V is present: the relay never pulls in by itself |
| 3 | Press and hold RESET, then let go | while held: all cause lamps dark. On release OK1 and OK2 light; relay clicks; P9.1 to P8.2 reads 24 V; the single pin on one side of Q1 to P7.5 (ground) below 0.3 V: Q1 is fully on |
| 4 | Each toggle alone, on then off | only its own pin goes to 3.3 V: P3.1 WINDOW, P3.3 HOLD_A, P3.4 FIRE_A, P3.5 HOLD_B, P3.6 FIRE_B, P2.9 PERMIT |
| 5 | Press E-stop with WINDOW on | OK lamps out, relay opens, P3.1 low, E-STOP lamp. Release: stays off. RESET with WINDOW on: refused |

## PWM

| Step | Do | Expect |
|---|---|---|
| 6 | Pico on USB, P7 connected, PWM toggle off, `run` | nothing on P2.5 to P2.8 |
| 7 | PWM toggle on | four signals on P2.5 to P2.8, same pattern as P7; never HA with LA, or HB with LB |
| 8 | STOP | PWM ends first, on all four together; WINDOW falls 1.3 to 3.1 ms later |
| 9 | Run again, press E-stop | all four low; note the time from contact to last edge |
| 10 | Run again, pull the USB cable | all four low and they stay low |

## Trips

Fit the BENCH plug. Before each row: RESET, WINDOW, HOLD_A, HOLD_B, FIRE_A, FIRE_B, PERMIT on, wait 1 s, PWM on. Each row must
put out both OK lamps, drop the dummy loads, stop PWM, light the lamp shown, and stay tripped once the cause is gone.

| Do | Lamp |
|---|---|
| P5 to 3.03 V; again to 3.55 V | 3V3 |
| P8 to 20.5 V; again to 27.0 V | FIELD |
| Lift P2.10 | BUS_FAULT |
| Lift P2.1 | BIAS, 0.06 to 0.14 s later |
| Lift P3.9 (then P3.10) | MIRROR |
| PWM off, then lift P3.8 | CT |
| Pull the mode plug | MODE |
| STOP | none |
| E-stop | E-STOP |

Two refusals:

| Do | Expect |
|---|---|
| BENCH plug, armed, PERMIT off; PWM toggle on, then PERMIT on | no PWM until the PWM toggle goes off and on again |
| TEST plug, RESET, then lift P3.11 | trips, MODE lamp |

**Pass:** every row right, twice, the second time after 30 minutes powered. Write the readings down and keep them with the box.
