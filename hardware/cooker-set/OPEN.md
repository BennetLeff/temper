# Open items: decisions and to-do

Updated 2026-12-23. "Blocks" says what cannot happen until the item is closed. Nothing here is released for ordering or mains.

**The one power board for 1800 W is laid out: s59** (`power-s59`, described in `one-board`). It passes the design rules and its checks, the firmware is written, and the independent review's findings are fixed; a second look at those fixes, the pre-mortem, cooling and the new box are still to come. Until those are done the bench documents below still describe s58, whose parent s57 had an L1 that did not fit. s57 must never be ordered. An independent reviewer found no copper change needed on s58 and three on the capacitor board, now made; a second look at those three and at the firmware changes is still to come.

## The power board revision s58, and what goes with it

| # | Change | State |
|---|---|---|
| N1 | L1's pin rows 25.0 to 19.5 mm, holes 3.0 mm | done |
| N2 | C126 to C129 from 6.3 V to 16 V parts (16SVPK220M) | done; the outside reviewer's 12 to 15 V fault case was not reproduced here |
| N3 | Larger holes for PS2 (1.9), J1 (1.5), J6 (1.6); RV1's second hole moved 2.75 mm to where its lead is | done |
| N4 | Soft start and mains cut-off from bought parts, off the board: `soft-start` | calculated; bus peak about 210 V instead of 290 to 390 V |
| N5 | Power: see [REQUIREMENTS.md](REQUIREMENTS.md). s58 as it stands was designed for 1200 W, not the required 1800 W | **not met;** plan below |
| N6 | Every part's pads compared with its maker's drawing: `lands`, run by `check.sh` | done, all 374 fit; lead forming is not measured |

## Getting to 1800 W

**Hold the quotes, the costly coil wire and the box until P2 to P5 are settled.** `tank/power_1800.txt` shows what each step buys.

| # | Step | State |
|---|---|---|
| P1 | Can the board take the heat? | yes on paper, with 8.7 C to spare if the air at the board is 50 C: `heat-1800` |
| P2 | Capacitors for 28 A | **done on s59:** two groups of seven, soft start and wall-current sensor on one 290 x 226.5 mm board. The capacitor board and the wired soft start go |
| P3 | Wall-current sensor | on s59, plugged into the controller's J14 with no controller change; the firmware reads it (P4). The air sensor that used J14 is dropped: it only fed the log. **Still to do:** compare the sensor with a wall meter on the first board |
| P4 | Firmware: 15 A limit, 28 A ceiling, sensor input, and what happens if the sensor fails | **written and tested on the computer, not on hardware:** `one-board/README.md`. **Each raises a safety limit: the reviewer must agree.** The guided images start at 17.5 A; 28 A needs the sensor checked against a wall meter first |
| P5 | Cooling: ducted fan over and under the board, ducted heatsink, coil at 28 A | needs estimated in `one-board/cooling.txt`; fan and ducts not chosen |
| P6 | Lag limit from 45 to 30 degrees, which H2 needs | bench proof of clean switching first. **Relaxes a safety margin** |
| P7 | Box: the new board corner runs into the hob wall | redraw with P5 |
| P8 | Then: independent review, pre-mortem, quotes | |

## Your decisions

| # | Decision | Recommendation | Blocks |
|---|---|---|---|
| D1 | Who is the qualified reviewer? | An electrical engineer with mains power-converter experience | BENCH-S57 step E, and all mains work |
| D2 | Print the jig and wind a practice coil now? About $75 to $115 plus an LCR meter ($98 to $176) and ferrite bars | Yes, jig and practice coil only; the turn count may change (N5), so hold the costly wire. It is the longest job, needs no board, and settles the coil before the costly wire ($263) and the G11 former ($100 to $300, not quoted) are bought | Coil, then the glass height |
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
| R2 | A full-current trip test before mains. **Now recommended as required, at 160 A or more:** an aluminium or copper pan at START would draw about that, and only the hardware trip acts in the first cycles. **No method exists yet:** it needs a pulse rig (a charged capacitor through a known inductor into the assembled bridge or R5 and T1), to be written with the reviewer |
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
| T3 | Quote s59 (290 x 226.5 mm, 877 filled vias). The old quote ($590.09 plus about $411 to $562 of parts JLC did not price) was for s57 | The total |
| T4 | Settle the magnetic knob: magnet, size and holder that the panel tab accepts. Heating cannot start without it | First heating |
| T5 | Transistor spacing (S34): written acceptance that the metal gap is at least 3.20 mm, or a fixture | Power board order |
| T6 | Drain-copper and fuse (S33): bench uses the 20 A CCMR020; whether F2 opens before it is unproven | Product, not bench |
| T7 | Read a live price for every line in `bench-cooker/parts.csv` that is still an estimate | The total |
| T8 | Hard-to-get part: the 104GT-2 bead (marked obsolete at Mouser) | Cooker parts order |
| T9 | Quote the G11 coil former; find a seller of 90 x 15 x 5 mm PC95 ferrite bars with a confirmed size | Cooking |
| T14 | Choose the soft start's two thermostats, and confirm the 33 ohm resistor is stocked | First mains |
| T10 | Confirm the display's pin order against panel J3, and the 10-way cable pin 1 to pin 1 | Panel power-up |
| T15 | s59 parts JLCPCB must buy in: T2, the 14 coil capacitors, D3 and D17; BR1, RV1 and the clips as before (`power-s59/ORDER.md`) | Power board order |
| T12 | Clips F1A and F1B: the ear goes to the outer end of each (`power-s58/ORDER.md`). Littelfuse's sheet shows the ear but not which way it faces. Confirm in the preview | Power board order |
| T11 | Ask JLCPCB to accept BR1, RV1 and the two fuse clips from `bench-cooker/order`, and check their positions in its preview. Use the remark in `power-s58/ORDER.md`, not s57's, which says to leave them off | Power board order |

## To do in firmware before mains

| # | Item |
|---|---|
| F1 | Done: `TEMPER_BENCH_COOKER`. Pan 130 °C as read, target 100 °C, coil 105 or 130 °C, heatsink 80 °C, fans at full speed. Model-tested only |
| F2 | Done for the board fan: five seconds stopped cuts power. The heatsink fan's speed is still not seen |
| F3 | Trial changes for U18 to U25 are not merged |
| F4 | Aluminium and copper pans: no detection at START. About 160 A if the hardware trip fails (`tank/tank_verify.txt`): the transistors would be lost. Never use one |
| F5 | Done, for the reviewer to know: with `TEMPER_BENCH_COOKER` the inlet allowance is 0.49 A for three small fans, not 0.89 A for the product blower; the loop approaches in 125 Hz steps; the cook image always starts at 60 kHz |

## To measure on real hardware

| # | Item |
|---|---|
| H1 | The coil sensor cannot tell a cold coil from a broken wire below about 8 °C, or 17 to 22 °C at worst. Measure it on the first controllers |
| H2 | How often a loose plug while heating stops the cooker until it is unplugged |
| H3 | Resonant capacitor temperature at 17.5 A with the board fan running (S25). Reaching 24 A also takes the four steps in COMMISSIONING.md's ladder: about 33 hours of ten-minute runs and a power analyser. Air under the board is estimated at 7 to 11 W/m2K against 17 wanted at 24 A: **no step above 17.5 A until this is measured** |
| H12 | The wound coil: inductance, resistance, and its temperature over the jet plate. 86 to 111 °C was estimated at 24 A, but the pre-mortem expects less air (7 to 8 CFM), so the 130 °C stop may act at 22 to 24 A. Measure the air at first assembly; the stronger fan is Sunon GF80251B1-000U-SC9, 60 CFM and 102 Pa, $29.44, but check that it has a speed wire |
| H13 | Line noise in the current reading: at 1.5 % per half cycle about 1 % of pans trip the current limit for no good reason, at 2 % about 10 % (`tank/noise_check.txt`) |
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
- J1 is a 30 A terminal by its UL rating (15 A was wrong). The product's inlet rating and the off-board interference filter are not settled.
- The pan sensor through the glass: custom parts, drilled glass, and the drop test.

## Housekeeping

- At the next power board revision only: the 0.4 mm `l_filt` track at (228.5, 33.6) passes 1.3 mm from L1 pin 1; move its jog 1 mm away.
- `35b385e3e` and the last small fixes in step 3 have had no independent review.
- `52bffb6fd` on `codex/rfq03-j4f-1219` is not pushed.
