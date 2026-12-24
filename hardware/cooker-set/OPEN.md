# Open items: decisions and to-do

Updated 2026-12-23. "Blocks" says what cannot happen until the item is closed. Nothing here is released for ordering or mains.

**There is one power board, s59** (`power-s59`, described in `one-board`). It passes the design rules and its checks, one independent review's findings are fixed, and the firmware, box, cooling, wiring and test documents now all describe it. The pre-mortem's two faults and the second look's findings are fixed; the firmware, box and wiring changes made since have had no independent review. s57 and s58 are only its sources and must never be ordered.

## Getting to 1800 W

**Hold the quotes, the costly coil wire and the box until the total price is agreed.** `tank/values_1800.txt` shows what the values give.

| # | Step | State |
|---|---|---|
| P1 | Can the board take the heat? | yes on paper, with 8.7 C to spare if the air at the board is 50 C: `heat-1800` |
| P2 | Capacitors for 28 A | **done on s59:** two groups of seven, soft start and wall-current sensor on one 290 x 226.5 mm board. The capacitor board and the wired soft start go |
| P3 | Wall-current sensor | on s59, plugged into the controller's J14 with no controller change; the firmware reads it (P4). The air sensor that used J14 is dropped: it only fed the log. **Still to do:** compare the sensor with a wall meter on the first board |
| P4 | Firmware: 15 A limit, 28 A ceiling, sensor input, and what happens if the sensor fails | **written and tested on the computer, not on hardware:** `one-board/README.md`. **Each raises a safety limit: the reviewer must agree.** The guided images start at 13.5 A from the wall and 17.5 A in the coil; more needs the sensor checked against a wall meter, a second release, and each step's temperatures recorded |
| P5 | Cooling at 28 A | **designed, all estimated:** two fans since 2026-12-24, `enclosure/README.md`. For a 35 °C kitchen the board has 6 °C to spare (11 was claimed before the review of 2026-12-24), the coil 30, the heatsink is 0.32 °C/W against 0.44. Either fan stopping ends heating. Measure the air first, in the lane under the transistors above all. **With everything bad at once, coil, transistors and board all go past their limits** (`enclosure/corners.txt`): coil and heatsink have sensors that stop it, the board has none. **On its own the board goes 1 °C over if the fans are a fifth weaker than assumed.** So: measure the lane's air before mains, no long run at full power before `MAINS-S57.md` part 3's thermocouple readings, then decide whether it needs a sensor |
| P6 | Lag limit from 45 to 30 degrees, which H2 needs | bench proof of clean switching first. **Relaxes a safety margin** |
| P7 | Box for s59 | **redrawn again, stacked:** boards under the coil, 367 x 399 x 122 mm. Every part is drawn, checked in 3D and packed per manufacturer in `SEND/` |
| P9 | Parity with a Control Freak | `PARITY.md` has the gaps and the order of work |
| P8 | Then: quotes, one total price | |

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
| R2 | A full-current trip test before mains. **Now recommended as required, at 180 A or more:** an aluminium or copper pan at START would draw 150 to 210 A, over 600 at the worst tolerances; with one trip dead and the other at its highest the transistors must switch off about 160 (`tank/start_peak.txt`), and only the hardware trip acts in the first cycles. **Method written, never run:** `firmware/components/power/TRIP-TEST.md`. The board fires a 1 µH air coil from its own capacitors at 100 V or less; with both trips dead at most 483 A could flow, just under the transistors' 495 A. One independent review corrected it; **the reviewer must agree to it first** |
| R3 | Is the coil sensor's insulation acceptable, winding to low voltage? And the glass, between the winding and a pan people touch? |
| R4 | Are the bench cooker's covers, earth, fuse and stop switch acceptable? |
| R5 | The listed variable transformer reaches 130 V. Is that enough in place of the 132 V points? |
| R6 | The remaining COMMISSIONING items that BENCH-S57 lists as not covered |
| R10 | The soft start on the board: F3, R147 and the one-pole relay K1. The cutoffs only remove the 24 V, a K1 that welds shut goes unnoticed, and T2 is the insulation between the mains lead and low voltage. Acceptable? |
| R12 | The two thermostats in series with the 110 °C cutoff reset themselves; their leads are tested to 2500 V to the body, 1500 V when hot. Acceptable, on an earthed heatsink and 21 mm from the coil? |
| R11 | The coil's G11 former and its centre lead, up to about 445 V peak to the turns it crosses. Acceptable? |
| R9 | BENCH-S57 step E blinds the current-direction protection with a stand-in signal, because it cannot pass with a dead bus. Acceptable for that step? |
| R7 | **Loosened for the bench cooker:** START now also resets the power stage's interlock after power-up, so one press both arms and heats (it was BACK, then START). A held button still does nothing. Acceptable? |
| R8 | **Loosened for the bench cooker:** the preheat time limit is 45 minutes, not 10, because 2 kg of water needs up to 25. The temperature limits are lower in exchange. Acceptable? |

## To do before an order (step 5)

| # | Item | Blocks |
|---|---|---|
| T1 | Stock read 2026-12-23 for two s59 boards, from a public copy of JLCPCB's list, which can be stale. **Short or not listed:** L1 (0), the four transistors Q2, Q3, Q5, Q6 (2 of 8), SN74LVC1G17DBVR (0 of 8), 2EDR8259X, C5 and C6, C38 to C41, J2/J5, J6/J17, U41/U42. With the parts in T15 these are bought in through JLCPCB. Every other line has at least three times the need. The controller and panel were not reread | Any order |
| T2 | Get quotes for the controller, the panel and the knob tab. None is on record here | The total |
| T3 | Quote s59 (290 x 226.5 mm, 877 filled vias). The old quote ($590.09 plus about $411 to $562 of parts JLC did not price) was for s57 | The total |
| T4 | **Chosen on paper:** printed knob 50 mm across, 10 x 5 mm magnet 5.0 mm above the sensor, held on a low ring by its weight and seat (`enclosure/box.py`). Check on the real tab that lifting it is noticed | First heating |
| T5 | Transistor spacing (S34): written acceptance that the metal gap is at least 3.20 mm, or a fixture | Power board order |
| T6 | Drain-copper and fuse (S33): bench uses the 20 A CCMR020. Whether it opens before the copper is hurt is unproven | Product, not bench |
| T7 | Read a live price for every line in `bench-cooker/parts.csv` that is still an estimate | The total |
| T8 | Hard-to-get part: the 104GT-2 bead (marked obsolete at Mouser) | Cooker parts order |
| T9 | Quote the G11 coil former. Ferrite bars: a listing with the exact size was found (`coil/ORDER.md`); open the page before buying | Cooking |
| T14 | **Chosen:** 85 °C on the heatsink, 90 °C in the coil's air, a 500 mA ceramic fuse and an 82 ohm resistor with them on J3 (`bench-cooker/README.md`, item 9). Still to do: the 85 °C one's price; what the 24 V supply really draws, which sets the resistor's heat and must stay under 12 W at 100 V; **Cantherm's word on switching a capacitor load of 2.5 A peak** | First mains |
| T16 | **Book the reviewer and the gear before the boards.** `bringup.py` refuses to build a heating image without bus readings to 200 V, tank-current readings and the reviewer's name; the gear is $3,350 to 16,500 to buy, so rent it. Without both, the finished cooker stays at "SETUP IMAGE: NO HEATING" | First heating |
| T10 | Confirm the display's pin order against panel J3, and the 10-way cable pin 1 to pin 1 | Panel power-up |
| T15 | s59 parts JLCPCB must buy in: T2, the 14 coil capacitors, D3 and D17; BR1, RV1 and the clips as before (`power-s59/ORDER.md`) | Power board order |
| T12 | Clips F1A and F1B: the ear goes to the outer end of each (`power-s59/ORDER.md`). Littelfuse's sheet shows the ear but not which way it faces. Confirm in the preview | Power board order |
| T11 | Ask JLCPCB to accept BR1, RV1 and the two fuse clips, and check their positions in its preview. Use the remark in `power-s59/ORDER.md` | Power board order |

## To do in firmware before mains

| # | Item |
|---|---|
| F1 | Done: `TEMPER_BENCH_COOKER`. Pan 130 °C as read, target 100 °C, coil 105 or 130 °C, heatsink 77 °C, fans by coil current (F2). Model-tested only |
| F2 | Both fans have their speed read; a stopped or slow one ends heating (55 % of the ordered speed for 5 s, model-tested). **New, for the reviewer:** the fans no longer run flat out. They follow the coil or wall current, whichever is nearer its limit, 35 % at idle to 95 % at 28 A or 15 A, and go to full on a hot sensor, a trip or anything unknown (`box_fans.h`). **They run at full from switch-on to the first START,** because the latch powers up tripped. The 55 % is loose: at 28 A a fan at 52 % of full speed still passes. Raise it to about 80 % after H4 |
| F3 | Trial changes for U18 to U25 are not merged |
| F4 | Aluminium and copper pans: no detection at START. 150 to over 600 A if the hardware trip fails (`tank/start_peak.txt`): the transistors would be lost. Never use one |
| F6 | A big pot that takes over 45 minutes to heat (10 in the main build) ends in a latched thermal fault: 6 kg of water at 650 W does. Raising or replacing that limit is a safety change: `PARITY.md` Q7 |
| F7 | Lowering the target far below a hot pan can end in the empty-pan stop. Left as it is: it errs towards off |
| F8 | Food probe: control is written, but no probe is bought and J9 is left empty. Candidate: `PARITY.md`, Q3 |
| F5 | Done, for the reviewer to know: with `TEMPER_BENCH_COOKER` the inlet allowance is 0.86 A for two fans, not 0.89 A for the product blower; the cook image always starts at 60 kHz. **The wall sensor cannot see the 15 V adapter, so the firmware adds 0.52 A for it.** Near a limit the loop now takes small steps, which wins back the power that costs |

## To measure on real hardware

| # | Item |
|---|---|
| H1 | The coil sensor cannot tell a cold coil from a broken wire below about 8 °C, or 17 to 22 °C at worst. Measure it on the first controllers |
| H2 | How often a loose plug while heating stops the cooker until it is unplugged |
| H3 | Coil capacitor temperature at each step up to 28 A with the right fan running (S25), and the air under the board: `MAINS-S57.md` part 3 |
| H12 | The wound coil: inductance, resistance, and its temperature over the jet plate. 100 to 127 °C estimated at 28 A against a 130 °C stop. Measure the air at first assembly |
| H14 | Current on the cord while the loop hunts. H1 allows 15.0 A; the model holds 14.6 A but peaks near 15.3 A for moments, and on odd pans up to 15.4 A on the board alone. The breaker does not mind; the requirement as written does. Measure, then lower the set point if needed |
| H15 | Insulation from the power board to the shield, with the lining in: test voltage to be set by the reviewer |
| H16 | Cold start of the fans: one on J10 and one on J15 may draw several times their 1.2 A. Both supplies are 3 A parts and the adapter 4 A |
| H18 | The coil's stray field through the shield's opening: up to 1.8 mT at the power board with no pan, about 45 mV in each cm2 of loop. Look at the current and voltage readings with the coil in place and again with it moved away |
| H19 | Open each fan's + lead in turn, with the board at low voltage: each must end heating within about 6 s. Then open the joined speed input: both must go to full speed. With one fan unpowered, the other must keep its ordered speed: they share the line. Then check the thermostats with a hot-air gun, and with the fan running note the plate temperature at which the heatsink's opens: 80 to 90 wanted |
| H17 | How open the printed louvres really are, and the air speed in the lane under the transistors: 9 m/s wanted at 95 % |
| H13 | Line noise in the current reading: up to 2 % per half cycle trips no extra pans on s59 in the model (`tank/noise_check.txt`) |
| H4 | That both speeds read correctly, that the two joined speed inputs follow J15's signal, and **that a fan with its speed input lead open runs at full speed**: the maker's data sheet was not read. Record speed against drive, then raise `BOX_FAN_STOPPED` from 0.55 to about 0.8 |
| H5 | Heatsink and air temperature under the closed cover with all fans on. About 0.32 °C/W estimated with the fins along the air, 0.44 at most at 28 A |
| H9 | A coil sensor that has come off the winding reads cool and never trips. Tie it down mechanically, and keep the separate thermocouple on the coil |
| H10 | The fan controller does not ease power before the 77 °C heatsink stop (its set point is 88.6 °C). A stop there is a nuisance, not a danger |
| H11 | **How close the current-direction detector is to a false trip near each zero of the mains.** The pre-mortem's sum, not measured: 7 to 11 mV at the comparator with cast iron, but 4.4 to 4.8 mV with pans that run at the 30 degree limit, against up to 6.2 mV of offset and hysteresis. A trip there needs the switch off and on. Scope TP21 against TP13 through a zero in BENCH-S57 F and at every current step; if thin, a firmware hold below about 20 V of bus is the likely cure |
| H7 | After 30 minutes off, the first START writes to flash, which may stall the bus readings long enough to trip. A second try would work. Look for it |
| H8 | How often the armed cooker trips while idle on a line dip or missed reading; it then needs the switch off and on |
| H6 | Calibration: every build starts with power off until it is done |

## Waits for the enclosure

- R43 enclosure: R8-VIA parts and the display mount overlap it.
- J1 is a 30 A terminal by its UL rating (15 A was wrong). The product's inlet rating and the off-board interference filter are not settled.
- The pan sensor through the glass: drawn into the box (`sensor-c1`). Left: the disc-to-post glue, heat-cycling the chip's glue, drilled glass, prices, and the drop test.

## Housekeeping

- At the next power board revision only: the 0.4 mm `l_filt` track at (228.5, 33.6) passes 1.3 mm from L1 pin 1; move its jog 1 mm away.
- `35b385e3e` and the last small fixes in step 3 have had no independent review.
- `52bffb6fd` on `codex/rfq03-j4f-1219` is not pushed.
