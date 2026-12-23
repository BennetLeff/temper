# Open items: decisions and to-do

Updated 2026-12-23. "Blocks" says what cannot happen until the item is closed. Nothing here is released for ordering or mains.

**HOLD, 2026-12-23: power board s57 cannot be built as drawn.** L1's pin rows are 25.0 mm apart on the board and 19.5 ± 0.5 mm on the part
(TDK B82726S22*3A020 drawing, p. 3; 25 mm is its base width). The board needs a new revision before any order. The checks here did not compare that land with the part.

## The next power board revision

| # | Change | State |
|---|---|---|
| N1 | L1 pin rows 25.0 to 19.5 mm, holes 2.5 to 3.0 mm | confirmed on the board and the drawing |
| N2 | C126 to C129: 6.3 V parts to 16 V | 6.3 V confirmed fitted; the 12 to 15 V fault case is an outside reviewer's, not checked here |
| N3 | Larger holes for PS2 (1.5 now), J1 (1.3) and J6 (1.4) | sizes confirmed; fit against the drawings to be redone |
| N4 | A soft start (precharge) and a relay that cuts the mains | plug-in now rings the bus to a calculated 290 to 390 V |
| N5 | **Power target: 1200 W at the wall as a minimum, 1800 W ideally** (owner, 2026-12-23) | `power_options.txt`: needs a coil of about 110 to 133 uH with 0.20 to 0.25 uF, and 20 to 22 A |
| N6 | Compare every land with its maker's drawing, as a gated check | would have caught N1 |

## Your decisions

| # | Decision | Recommendation | Blocks |
|---|---|---|---|
| D1 | Who is the qualified reviewer? | An electrical engineer with mains power-converter experience | BENCH-S57 step E, and all mains work |
| D2 | Buy the donor cooktop and an LCR meter now? About $150 to $275 | Yes: it gives an early answer on the coil. Full acceptance also needs a scope, a signal source, a four-wire resistance reading and an insulation tester | Coil choice, base and frame |
| D3 | Borrow, rent or buy the test gear? | Borrow or rent; bought new it can exceed $10,000 | BENCH-S57 steps B to F |
| D4 | Order the controller and panel first, then the power board? | Yes, as in the plan, once step 5 gives the full total | Everything after |
| D5 | Is a 20 A outlet available for the isolation transformer? | If not, choose a transformer with a 15 A plug. Either way confirm its output is not bonded to earth | First mains |
| D6 | Send the open questions to JLCPCB | Send them with the step 5 quote | Power board order |

## The reviewer decides

| # | Question |
|---|---|
| R0 | Sign the table at the top of `firmware/components/power/MAINS-S57.md`, the new and only mains procedure for this set |
| R1 | Is the bus calibration in BENCH-S57 D1 good enough to set the "verified" switch? |
| R2 | Is a full-current (70 to 115 A) trip test needed before mains? |
| R3 | Is the coil sensor's insulation acceptable, winding to low voltage? And the glass, between the winding and a pan people touch? |
| R4 | Are the bench cooker's covers, earth, fuse and stop switch acceptable? |
| R5 | The listed variable transformer reaches 130 V. Is that enough in place of the 132 V points? |
| R6 | The remaining COMMISSIONING items that BENCH-S57 lists as not covered |
| R9 | BENCH-S57 step E blinds the current-direction protection with a stand-in signal, because it cannot pass with a dead bus. Acceptable for that step? |
| R7 | **Loosened for the bench cooker:** START now also resets the power stage's interlock after power-up, so one press both arms and heats (it was BACK, then START). A held button still does nothing. Acceptable? |
| R8 | **Loosened for the bench cooker:** the preheat time limit is 45 minutes, not 10, because 2 kg of water needs up to 25. The temperature limits are lower in exchange. Acceptable? |

## To do before an order (step 5)

| # | Item | Blocks |
|---|---|---|
| T1 | Refresh stock. Last read 11-12 December: L1 and J6 out; U21 zero; U14 ten for three boards | Any order |
| T2 | Get quotes for the controller, the panel and the knob tab. None is on record here | The total |
| T3 | Refresh the power board quote ($590.09 plus about $411 to $562 of parts JLC did not price) | The total |
| T4 | Settle the magnetic knob: magnet, size and holder that the panel tab accepts. Heating cannot start without it | First heating |
| T5 | Transistor spacing (S34): written acceptance that the metal gap is at least 3.20 mm, or a fixture | Power board order |
| T6 | Drain-copper and fuse (S33): bench uses the 20 A CCMR020; whether F2 opens before it is unproven | Product, not bench |
| T7 | Read a live price for every line in `bench-cooker/parts.csv` that is still an estimate | The total |
| T8 | Hard-to-get part: the 104GT-2 bead (marked obsolete at Mouser) | Cooker parts order |
| T9 | Quote the G11 coil former, in case the donor coil fails | Cooking on a wound coil |
| T10 | Confirm the display's pin order against panel J3, and the 10-way cable pin 1 to pin 1 | Panel power-up |
| T12 | F1A and F1B now face opposite ways (0 and 180 degrees). An outside reviewer read an end stop on this clip; Littelfuse's sheet could not be opened here. Confirm in the preview that both stops point outward | Power board order |
| T11 | Ask JLCPCB to accept BR1, RV1 (one lead formed) and the two fuse clips from `bench-cooker/order`, and check their positions in its preview. Replace "BR1 is Do Not Place" and "keep RV1, F1 slots open" in the order remark | Power board order |

## To do in firmware before mains

| # | Item |
|---|---|
| F1 | Done: `TEMPER_BENCH_COOKER`. Pan 130 °C as read, target 100 °C, coil 105 or 130 °C, heatsink 80 °C, fans at full speed. Model-tested only |
| F2 | Done for the board fan: five seconds stopped cuts power. The heatsink fan's speed is still not seen |
| F3 | Trial changes for U18 to U25 are not merged |
| F4 | Aluminium pans: no detection yet, and one may trip the current limit at start. Do not use them |

## To measure on real hardware

| # | Item |
|---|---|
| H1 | The coil sensor cannot tell a cold coil from a broken wire below about 8 °C, or 17 to 22 °C at worst. Measure it on the first controllers |
| H2 | How often a loose plug while heating stops the cooker until it is unplugged |
| H3 | Resonant capacitor temperature at 17.5 A with the board fan running (S25) |
| H4 | Coil temperature at 17.5 A with the 80 mm fan, and that both fans' speeds read correctly |
| H5 | Heatsink and air temperature under the closed cover with both fans on. The 72.8 °C estimate is for open air at 30 °C; about 36 °C around the sink already brings it to 80 °C without a fan |
| H9 | A coil sensor that has come off the winding reads cool and never trips. Tie it down mechanically, and keep the separate thermocouple on the coil |
| H10 | The fan controller does not ease power before the 80 °C heatsink stop (its set point is 88.6 °C). A stop there is a nuisance, not a danger |
| H11 | How close the current-direction detector is to a false trip near zero tank current: look at it in BENCH-S57 F |
| H7 | After 30 minutes off, the first START writes to flash, which may stall the bus readings long enough to trip. A second try would work. Look for it |
| H8 | How often the armed cooker trips while idle on a line dip or missed reading; it then needs the switch off and on |
| H6 | Calibration: every build starts with power off until it is done |

## Waits for the enclosure

- R43 enclosure: R8-VIA parts and the display mount overlap it.
- J1 is a 15 A terminal. The product's inlet rating and the off-board interference filter are not settled.
- The pan sensor through the glass: custom parts, drilled glass, and the drop test.

## Housekeeping

- `35b385e3e` and the last small fixes in step 3 have had no independent review.
- `52bffb6fd` on `codex/rfq03-j4f-1219` is not pushed.
