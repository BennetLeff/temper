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
| P5 | Cooling at 28 A | **designed, all estimated:** two fans since 2026-12-24, `enclosure/README.md`. For a 35 °C kitchen s59's copper reaches 90 °C of 105, 103 at most in a 40 °C kitchen with slow fans, 105 with relay K1's contact at 10 mΩ instead of the 5 taken. **If only half the calculated air reaches K1 it is 111:** over our limit, under the board's 130. So measure it (H22, then `MAINS-S57.md` part 2), the coil 95 of 130, the heatsink 0.33 °C/W of 0.44. The older board's model, the only one with the transistors' leads, has 8 °C to spare. Either fan stopping ends heating. Measure the air first, in the lane under the transistors above all. **With everything bad at once, coil, transistors and board all go past their limits** (`enclosure/corners.txt`): coil and heatsink have sensors that stop it, the board has none. **On its own the board goes 1 °C over if the fans are a fifth weaker than assumed.** So: measure the lane's air before mains, no long run at full power before `MAINS-S57.md` part 3's thermocouple readings, then decide whether it needs a sensor |
| P6 | Lag limit from 45 to 30 degrees, which H2 needs | bench proof of clean switching first. **Relaxes a safety margin** |
| P7 | Box for s59 | **redrawn again, stacked:** boards under the coil, 367 x 399 x 122 mm. Every part is drawn, checked in 3D and packed per manufacturer in `SEND/` |
| P9 | Parity with a Control Freak | `PARITY.md` has the gaps and the order of work |
| P8 | Then: quotes, one total price | |

## Your decisions

| # | Decision | Recommendation | Blocks |
|---|---|---|---|
| D1 | Who is the qualified reviewer? | An electrical engineer with mains power-converter experience | BENCH-S57 step E, and all mains work |
| D2 | Print the jig and wind a practice coil now? About $75 to $115 plus an LCR meter ($98 to $176) and ferrite bars | Yes, jig and practice coil only; the turn count may change (N5), so hold the costly wire. It is the longest job, needs no board, and settles the coil before the costly wire ($263) and the G11 former ($100 to $300, not quoted) are bought | Coil, then the glass height |
| D7 | Buy the glass now? $50.49 each; one is enough to start, two gives a spare. **The owner agreed to this glass for the prototype, 2026-12-25; the purchase is still to be approved** | Yes: its thickness is not published, and the box is cut round it | Box |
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
| R13 | **The empty-pan guard is an extra layer, not something to rely on** (two independent reviews, 2026-12-26; `firmware/components/control/pan_dry_guard.h`, `firmware/test/test_dry_pan.c`; wide sweeps: `firmware/test/dry_pan_sweep.c`). Two computer models only; nothing is measured. **Use the first cooker only so:** somebody looks at it every second it heats; 1.5 to 6 kg of cold tap water, put on cold; no oil; no ice and no frozen food, not even added later; nothing emptied or swapped while it heats or within 10 s of STOP; and only after H23 is measured. **What it assumes, and nobody has measured:** steel and stainless from 0.8 mm, iron to 8 mm, bases 140 to 280 mm; **glass of 4 mm;** up to 1.0 mm of air over the sensor, contact 300 to 3000 W/m²K, so a lag up to 200 s; the coil's heat spread from 20 mm outwards; water that wets the pan well; power read up to 10 % low; 0.2 kg of water or more. In that range an empty pan stays under 220 °C at its hottest place in all but 1 of these cooks, and so does a pan boiled dry with a reading that swings by 1 K, is noisy by 0.3 K or climbs 10 K at the boil. **Missed inside that range:** 0.2 kg boiled dry with 1.0 mm of air, 417 °C (8 of 288); an empty pan put on at 200 °C, 250 °C (1 of 587). **Outside it, how hot the worst got:** glass of 5 mm and 0.3 kg, 624 °C; a lag 1.5 times longer, 351 °C empty, 726 with 0.3 kg, and 3 times longer 1002 even with 1.5 kg; heat in a narrower band, from 40 mm outwards, 354 °C empty, from 50 mm 592; water that takes the heat half as well, 239 °C with 1.5 kg, a quarter as well 358; power read 20 to 30 % low, 259 °C; contact of 75 W/m²K, 305 °C empty. **Not seen at all:** water ladled out or food taken off with the heat on, 1116 °C (about 6 in 10); a sensor off the glass over an empty pan, 1215 °C (one model, all 16; the box at 25 °C); **a sensor that hangs just under the glass:** the bead beside it always stops the cook, but 62 of 80 pass 220 °C first, worst 668; a sensor that reads lower than assumed and 0.3 to 0.5 kg boiled dry, 1027 °C (17 of 384); 0.1 kg of water, 252 °C in the tests, 544 in a wider set that was not kept; oil, 315 °C, from a set not kept either. **What it costs:** full power after 3 to 9 minutes with 1.5 kg or more, 1 kg up to 12.5, or never (5 of 160); under about 0.8 kg often never boils in 45 minutes; **a pot that starts over about 45 °C gets about 100 W and ends in a fault at 45 minutes: H1 is not met for it**; STOP and START on a boiling pot does the same (about 250 W); 13 of 640 cooks of 1.5 kg or more lose full power before the boil; 2 kg gets 10 minutes of 1800 W on end in 68 of 120 cooks; **a long boil runs down:** over 45 minutes half the cooks of 1.5 kg get under 335 W in one model and 156 in the other, still at the boil, and ends in fault 18 in 66 of 120; 0.5 kg of cold food put in then often does not come back to the boil (65 of 118 spend under 20 minutes at 98 °C); **over 6 kg a good cook may stop with fault 6:** 1 of 100 with 8 kg, 1 in 5 with 10; where water boils at 95 °C, about 1 in 20 do; the probe lets water sag up to 16 °C at 85 °C; 2 to 4 kg of oil at 400 W misses its setting in 16 of 30. A pot at 90 °C and 0.1 kg at the boil look the same to this sensor. **Decided 2026-12-24: the safe side stays, so H1 is not finished with this sensor;** the sprung sensor is the way. Giving hot pots full power with the flat sensor would let 0.1 kg boil dry unseen: that is the owner's to relax, not ours. **Weak spots of the tests:** each group's list pins its worst temperature, not every cook's; most cooks end before the pan is dry, so "stays cool" mostly means "stopped in time"; the coil's heat is assumed as two shapes, not worked out from its field. **The fixes after the second review have been reviewed by nobody** |
| R14 | **If water gets under the glass, does a GFCI switch the cooker off in time?** The water touches the live coil, then an earthed strip in each of the coil's two outlets, then the counter (`enclosure/README.md`, "Spills"). The source is rectified mains switched at 20 to 60 kHz, which a class A GFCI need not see. Nobody has worked out or tested whether it trips, with how much water, or what a hand in the puddle gets first. Is another way needed: a type B device, a water sensor, or an earthed screen under the coil? It protects nobody behind the isolation transformer. Our sum for the cooker's own leakage at 60 Hz: 0.10 mA from two 2.2 nF capacitors, 0.2 with an open neutral, and up to about 0.25 from the 15 V adapter, whose sheet we have not read; the coil's high-frequency current to the shield is not counted |
| R15 | **The two live coil posts stand in the spill tray.** Printed fences keep the water off them on paper: 17.5 mm of air from lug to water, 39 mm along the surfaces, dry. Is that enough at 850 V peak, 40 kHz, once the block, the lining and the fence are damp or salty? We claim no figure for wet surfaces |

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
| F2 | Both fans have their speed read; a stopped or slow one ends heating (no reading of at least 80 % of the speed it can have reached for 5.5 s, whatever the reason, tested on the computer). **New, for the reviewer:** the fans no longer run flat out. They follow the coil or wall current, whichever is nearer its limit, 35 % at idle to full at 28 A or 15 A, and go to full on a hot sensor, a trip or anything unknown (`box_fans.h`). **They run at full from switch-on to the first START,** because the latch powers up tripped. The limit was 55 % until the third review of 2026-12-24: a fan that slow would have put the board well past its 105 °C |
| F3 | Trial changes for U18 to U25 are not merged |
| F4 | Aluminium and copper pans: no detection at START. 150 to over 600 A if the hardware trip fails (`tank/start_peak.txt`): the transistors would be lost. Never use one |
| F6 | A big pot that takes over 45 minutes to heat (10 in the main build) ends in a latched thermal fault: 6 kg of water at 650 W does. Raising or replacing that limit is a safety change: `PARITY.md` Q7 |
| F7 | Lowering the target far below a hot pan can end in the empty-pan stop. Left as it is: it errs towards off |
| F8 | Food probe: control is written, but no probe is bought and J9 is left empty. Chosen on paper, to 250 °C: `PARITY.md`, Q3 |
| F9 | **The slow flat sensor is sometimes taken for a lifted pan,** and the power is then held off: 4 of 75 modelled cooks to the boil were not hot after 45 minutes (8 before the empty-pan guard). A nuisance, not a danger; lift the pan and start again. The sprung sensor is the cure |
| F5 | Done, for the reviewer to know: with `TEMPER_BENCH_COOKER` the inlet allowance is 0.86 A for two fans, not 0.89 A for the product blower; the cook image always starts at 60 kHz. **The wall sensor cannot see the 15 V adapter, so the firmware adds 0.65 A for it, since 2026-12-24 (0.52 before): it draws in pulses, on top of the board's own crest.** The same day the sensor's input filter was found to hide harmonics; the firmware now corrects for it (`tank/wall_wave.txt`). Near a limit the loop now takes small steps, which wins back the power that costs |

## To measure on real hardware

| # | Item |
|---|---|
| H1 | The coil sensor cannot tell a cold coil from a broken wire below about 8 °C, or 17 to 22 °C at worst. Measure it on the first controllers |
| H2 | How often a loose plug while heating stops the cooker until it is unplugged |
| H3 | Coil capacitor temperature at each step up to 28 A with the right fan running (S25), and the air under the board: `MAINS-S57.md` part 3 |
| H12 | The wound coil: inductance, resistance, and its temperature over the jet plate. 98 to 127 °C estimated at 28 A against a 130 °C stop. Measure the air at first assembly |
| H14 | Current on the cord while the loop hunts. H1 allows 15.0 A; the model holds 14.6 A but peaks near 15.3 A for moments, and on odd pans up to 15.4 A on the board alone. The breaker does not mind; the requirement as written does. Measure, then lower the set point if needed |
| H20 | **Gate before 15 A: does the wall sensor stay right, cold and hot?** C72 in its input filter is an X7R part that may change 15 % with temperature. The firmware's 2 % covers 5 % of change; at 15 % it reads up to 3.2 % low (3.7 on the most peaked currents) and the cord could carry 15.3 A (`tank/wall_wave.txt`). True-rms meter good to 0.5 % and 1 kHz, same pan, cold and up to 30 minutes hot: **(meter + its error) / trimmed reading must be 1.010 or less every time, or the board stays at 13.5 A.** `MAINS-S57.md` part 3 item 1; `bringup.py` refuses 15 A without it. The same number then holds on a second, different pan at 12 A or more. Also the no-load figure (over 1 A means ADC noise, which costs power) |
| H21 | **What the 15 V adapter takes and adds to the cord,** before 15 A: its watts at the plug with both fans at full speed, and the meter with and without it at 14 A. The firmware counts 0.65 A, calculated for **55 W at most**. At 108 V it would be 0.72 A at 62 W and 0.80 A at 69 W, its full 4 A, and the cord could carry 15.04 and 15.12 A. Over 55 W or 0.65 A: raise `wall_outside_a` first. Every 0.1 A less gives back 12 W |
| H15 | Insulation from the power board to the shield, with the lining in: test voltage and pass value to be set by the reviewer. **Nothing is powered from the mains before both are set** and the test is passed; the same after any water inside |
| H16 | Cold start of the fans: one on J10 and one on J15 may draw several times their 1.2 A. Both supplies are 3 A parts and the adapter 4 A |
| H18 | The coil's stray field through the shield's opening: up to 1.8 mT at the power board with no pan, about 45 mV in each cm2 of loop. Look at the current and voltage readings with the coil in place and again with it moved away |
| H19 | Open each fan's + lead in turn, with the board at low voltage: each must end heating within about 6 s. Then open the joined speed input: both must go to full speed. With one fan unpowered, the other must keep its ordered speed: they share the line. Then check the thermostats with a hot-air gun, and with the fan running note the plate temperature at which the heatsink's opens: 80 to 90 wanted |
| H17 | How open the printed louvres really are, and the air speed in the lane under the transistors: 9 m/s wanted at full speed |
| H13 | Line noise in the current reading: up to 2 % per half cycle trips no extra pans on s59 in the model (`tank/noise_check.txt`) |
| H4 | That both speeds read correctly, that the two joined speed inputs follow J15's signal, and that a fan with its speed input lead open runs at full speed, as the maker's catalogue says (San Ace C1152B001, page 121: 2000 rpm at 0 % duty, a straight line to 10500 at 100 %). Record speed against drive: a good fan must stay well above 80 % of the ordered speed at every drive, or it stops the cooker for nothing (`BOX_FAN_STOPPED`). **Time it from 35 % to full:** the program allows 8 s, a guess (`BOX_FAN_SPIN_PER_S`); a slower fan stops the cooker at each START. **Unplug each fan in turn at idle, at low and at full power:** mains hum on an open speed lead could pass for a fan turning slowly, 3600 rpm |
| H5 | Heatsink and air temperature under the closed cover with all fans on. About 0.33 °C/W estimated with the fins along the air, 0.44 at most at 28 A |
| H9 | A coil sensor that has come off the winding reads cool and never trips. Tie it down mechanically, and keep the separate thermocouple on the coil |
| H10 | The fan controller does not ease power before the 77 °C heatsink stop (its set point is 88.6 °C). A stop there is a nuisance, not a danger |
| H11 | **How close the current-direction detector is to a false trip near each zero of the mains.** The pre-mortem's sum, not measured: 7 to 11 mV at the comparator with cast iron, but 4.4 to 4.8 mV with pans that run at the 30 degree limit, against up to 6.2 mV of offset and hysteresis. A trip there needs the switch off and on. Scope TP21 against TP13 through a zero in BENCH-S57 F and at every current step; if thin, a firmware hold below about 20 V of bus is the likely cure |
| H7 | After 30 minutes off, the first START writes to flash, which may stall the bus readings long enough to trip. A second try would work. Look for it |
| H8 | How often the armed cooker trips while idle on a line dip or missed reading; it then needs the switch off and on |
| H6 | Calibration: every build starts with power off until it is done |
| H23 | **The flat sensor on the real glass, before any cook that is not watched every second.** All of it from a cold cooker in a room of about 25 °C. The guard's numbers come from two models; each line says what they assume. **1. Reading at the boil:** 1.5 kg of cold water, a thermocouple in it, a rolling boil at 1800 W and again at 1000 W. **It must read 75 °C or more at both,** and with the thinnest pan too. The covered sensors read 76 or more at 1800 W in the model, but 75.2 at 1000 W: hardly any room. Write down at how many °C the water boils: at 95 (about 1500 m up) 1 cook in 20 stops with fault 6 in the model. **2. How still it is:** the reading over 30 minutes at the boil. Tried in the model: swings of 1 K, noise of 0.3 K, a climb of 10 K. **3. How slow it is:** a pot of boiling water on the cold glass, heat off; seconds until 63 % of the rise. The model has 17 to 26 without air, 190 to 200 with 1 mm. **Slower than 200 is not covered:** at 1.5 times that, an empty pan reaches 351 °C. **4. Glass:** its thickness; the model has 4 mm, and 5 is not covered. **5. Power:** the stage's own figure against a meter at the wall. More than 10 % low is not covered. **6. Empty pan,** last, only if 1 to 5 are good and the reviewer agrees: the thinnest pan, thermocouples in the middle and over the winding, a hand on the switch, stop at 200 °C. Too low a reading: check the foam and the paste first |
| H24 | **The coil's inner section, in the first heating runs.** The cooling sum takes the whole winding as one temperature. The inner section has 47 jets for 177 cm2 of winding, the outer 65 for 167 (before 2026-12-26: 41 and 70), so with even loss per cm2 and no heat passed between them it runs 9 °C over the stated mean: about 104 °C, and with jets 40 % weaker about 135 against the 130 °C limit. Put a thermocouple on its middle turns, besides the one of H12, before going over 20 A |
| H22 | **Idle heat on s59, before any mains:** relay K1's coil and R152 take about 2 W whenever the cooker has power. Only the 24 V and the fans at 35 %, lid on, one hour: thermocouples on R152's pads and K1's coil pins. Calculated 95 °C in a 35 °C kitchen, about 85 in a 25 °C one; over 95 in a 25 °C room, stop and look at the air |

## Waits for the enclosure

- R43 enclosure: R8-VIA parts and the display mount overlap it.
- J1 is a 30 A terminal by its UL rating (15 A was wrong). The product's inlet rating and the off-board interference filter are not settled.
- The pan sensor through the glass: drawn into the box (`sensor-c1`). Left: the disc-to-post glue, heat-cycling the chip's glue, drilled glass, prices, and the drop test.

## Housekeeping

- **At the next controller revision: C72 as C0G (NP0),** 100 nF 5 % in a bigger package, or 10 nF with R94 at 100 k (the buffer U7 does not load it) and a check of the noise. C0G hardly moves with temperature, so H20's gate would become a formality. No change to R8-VIA now.
- At the next power board revision only: the 0.4 mm `l_filt` track at (228.5, 33.6) passes 1.3 mm from L1 pin 1; move its jog 1 mm away.
- `35b385e3e` and the last small fixes in step 3 have had no independent review.
- `52bffb6fd` on `codex/rfq03-j4f-1219` is not pushed.
