# Open items: decisions and to-do

Updated 2026-12-23. "Blocks" says what cannot happen until the item is closed. Nothing here is released for ordering or mains.

**The power board is now s58** (`power-s58`), a revision of s57, whose L1 did not fit. s57 must never be ordered. s58 has not yet had its independent review.

## The power board revision s58, and what goes with it

| # | Change | State |
|---|---|---|
| N1 | L1's pin rows 25.0 to 19.5 mm, holes 3.0 mm | done |
| N2 | C126 to C129 from 6.3 V to 16 V parts (16SVPK220M) | done; the outside reviewer's 12 to 15 V fault case was not reproduced here |
| N3 | Larger holes for PS2 (1.9), J1 (1.5), J6 (1.6); RV1's second hole moved 2.75 mm to where its lead is | done |
| N4 | Soft start and mains cut-off from bought parts, off the board: `soft-start` | calculated; bus peak about 210 V instead of 290 to 390 V |
| N5 | **1200 W at the wall as a minimum, 1800 W ideally** (owner, 2026-12-23): own-wound coil of about 85 uH and a separate capacitor board, 0.375 uF in all: `tank` | calculated: 1200 W with about three pans in four at 24 A; ceiling 1474 W. **1800 W is not reached:** it needs an inlet current measurement and a 20 A inlet and outlet |
| N6 | Every part's pads compared with its maker's drawing: `lands`, run by `check.sh` | done for 372 of 374; J2 and J5 are the same Wurth terminal, whose drawing could not be opened |

## Your decisions

| # | Decision | Recommendation | Blocks |
|---|---|---|---|
| D1 | Who is the qualified reviewer? | An electrical engineer with mains power-converter experience | BENCH-S57 step E, and all mains work |
| D2 | Print the jig and wind a practice coil now? About $75 to $115 plus an LCR meter ($98 to $176) and ferrite bars | Yes: it is the longest job, needs no board, and settles the coil before the costly wire ($263) and the G11 former ($100 to $300, not quoted) are bought | Coil, then the glass height |
| D7 | Buy the glass now? Two at $50.49 | Yes: its thickness is not published, and the box is cut round it | Box |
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
| R10 | The soft start: its resistor, fuse and relays; and the capacitor board at up to 850 V peak. Acceptable? |
| R11 | The coil's G11 former and its centre lead, up to about 445 V peak to the turns it crosses. Acceptable? |
| R9 | BENCH-S57 step E blinds the current-direction protection with a stand-in signal, because it cannot pass with a dead bus. Acceptable for that step? |
| R7 | **Loosened for the bench cooker:** START now also resets the power stage's interlock after power-up, so one press both arms and heats (it was BACK, then START). A held button still does nothing. Acceptable? |
| R8 | **Loosened for the bench cooker:** the preheat time limit is 45 minutes, not 10, because 2 kg of water needs up to 25. The temperature limits are lower in exchange. Acceptable? |

## To do before an order (step 5)

| # | Item | Blocks |
|---|---|---|
| T1 | Refresh stock. Last read 11-12 December: L1 and J6 out; U21 zero; U14 ten for three boards | Any order |
| T2 | Get quotes for the controller, the panel and the knob tab. None is on record here | The total |
| T3 | Quote s58 and the capacitor board. The old quote ($590.09 plus about $411 to $562 of parts JLC did not price) was for s57 | The total |
| T4 | Settle the magnetic knob: magnet, size and holder that the panel tab accepts. Heating cannot start without it | First heating |
| T5 | Transistor spacing (S34): written acceptance that the metal gap is at least 3.20 mm, or a fixture | Power board order |
| T6 | Drain-copper and fuse (S33): bench uses the 20 A CCMR020; whether F2 opens before it is unproven | Product, not bench |
| T7 | Read a live price for every line in `bench-cooker/parts.csv` that is still an estimate | The total |
| T8 | Hard-to-get part: the 104GT-2 bead (marked obsolete at Mouser) | Cooker parts order |
| T9 | Quote the G11 coil former; find a seller of 90 x 15 x 5 mm PC95 ferrite bars with a confirmed size | Cooking |
| T13 | Read the Wurth 7466004R drawing in a browser: hole 5.2, land 8.5 | Power and capacitor board order |
| T14 | Choose the soft start's two thermostats, and confirm the 33 ohm resistor is stocked | First mains |
| T10 | Confirm the display's pin order against panel J3, and the 10-way cable pin 1 to pin 1 | Panel power-up |
| T12 | F1A and F1B now face opposite ways (0 and 180 degrees). An outside reviewer read an end stop on this clip; Littelfuse's sheet could not be opened here. Confirm in the preview that both stops point outward | Power board order |
| T11 | Ask JLCPCB to accept BR1, RV1 and the two fuse clips from `bench-cooker/order`, and check their positions in its preview. Replace "BR1 is Do Not Place" and "keep RV1, F1 slots open" in the order remark | Power board order |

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
| H3 | Resonant capacitor temperature at 17.5 A with the board fan running (S25). Air under the board is estimated at 7 to 11 W/m2K against 17 wanted at 24 A: **no step above 17.5 A until this is measured** |
| H12 | The wound coil: inductance, resistance, and its temperature over the jet plate (86 to 111 °C estimated at 24 A) |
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
