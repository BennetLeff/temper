# Bench cooker: wiring, parts and build order

The first cooker: the boards, a coil wound here, new glass, a pan and sensors, in the closed box of [`../enclosure`](../enclosure/README.md).

**Status: designed and priced, not built. Nothing here is released for ordering or mains.** Every current, temperature and
coil value below is calculated or taken from earlier design work. No part has been measured.

| File | What it holds |
|---|---|
| `parts.csv` | the one parts list: every price has a basis (quote, read or estimate), a date and a source |
| `wiring.csv` | every board connector, contact by contact, with its mating part and lead length |
| `check_cooker.py` | checks the wiring and lead lengths against the four boards, adds up the parts; result in `summary.txt` |
| `factory_br1.py` | how the heatsink fits when the factory solders BR1; answer in `br1.txt` |
| `../bringup.py` | keeps your readings, works out the settings, builds and flashes each firmware image |
| [`../OPEN.md`](../OPEN.md) | what is still open and who decides |

## Using it, once built and released for mains

- **Straight into a wall socket only through a GFCI** (K11, class A). Press its test button first; no GFCI, no cooking. It protects nobody behind the isolation transformer, and nobody has tested that it trips on this cooker (`../OPEN.md` R14).
- **Hard, bare, level counter.** A cloth or mat under the cooker shuts all three drains; a cloth over the edge shuts the overflows.
- **Water under the glass, or cracked glass: pull the plug at the wall socket, not at the cooker; if the counter is wet, switch the breaker off first.** Water that comes out under the glass may be live. Nobody knows whether water got in: it counts as in. Unplug, wait 10 minutes, open, look (`../enclosure/README.md`, step 6).

- **Dark is not off.** The panel is dark too when the 15 V adapter is out or has failed, and the inside is then live, about 170 V. Nothing on the cooker shows it. Before you open or repair anything: **pull the plug, wait 10 minutes, then meter the bus.**
- **No words on the panel, no cooking.** If it is blank, or says something you do not know, press STOP, lift the pan and pull the plug.

1. Pan with 1.5 to 6 litres of cold tap water on the glass, knob on the panel.
2. Turn the mains switch on. The panel says `PRESS START` after a few seconds, or says what is missing.
3. Press START once. It tests itself, finds the pan and heats. In the model, water boils in 8 to 25 minutes, depending on
   the amount and on the power the pan really takes.
   **Over 4 hours: set the timer** (up to 72 hours). Without one the heat ends after 4 hours; 10 minutes before, it beeps and asks, and one click of the knob, then BACK, gives 4 hours more. Turning the knob or stirring does not.
   One long beep: the target is reached. When the timer ends it beeps every 3 seconds until you touch a control, for 5 minutes at most. With the food probe the second line shows the food (`FOOD, HEATING`), not the pan.
   **The food probe cannot be checked by the cooker.** Its tip has to stay deep in the food, off the pan's bottom and out of the steam. If it slides out slowly and still reads something that rises, in steam or against the lid, the cooker believes it. In the model small amounts, 0.7 to 1 kg at 55 to 72 °C, then got 15 to 28 °C hotter than set; the pan itself never goes over the target + 50 °C. STOP and START with the probe still out: 16 °C hotter (1 kg). The pan's own sensor cannot settle it: with thick food a pan is often much hotter than the food, and that sensor reads low. So look at the probe when you look at the food, and measure food that must be safe with a second thermometer.
   BACK steps through temperature, timer, what comes after it, speed, probe or pan, memories, and °C or °F. In °F one click is 2 °F or so, because the cooker counts in whole °C.
   **A cook in steps:** what comes after the timer can be a memory, M1 to M5. Save the last step first, then dial the first one, **its timer too:** what was saved stays set, and the panel says `M2 SAVED, TIMER ON`. **With the flat sensor use steps that go down only:** a pot that was held for some minutes often does not get hotter again (`../OPEN.md`, R27). The line says what will happen: `THEN M2 43C 6 H` goes on by itself; `M1 ASKS 95C 10 MIN` will stop there and **wait for START**, and 2 s after the last touch the panel says so (`M1 WAITS FOR START`). It asks whenever the next step is hotter, has a higher speed, goes from pan to probe or back, or when the present step has no time. All steps are copied at START: a memory changed later does not change the cook. The food probe steers for 4 hours at most in one cook, all its steps without a timer together.
4. STOP, lifting the pan or lifting the knob ends it. For the next pan, press START again. After a latched trip, turn the switch off and on.

`firmware/test/test_bench_cooker.c` runs steps 2 to 4 through the real control code against a model of the pan and sensor. The
old settings failed that model: a fixed 10-minute limit stopped most pans of 1.5 to 2 kg with a fault before they boiled.
A pan that starts empty peaks at 200 °C in the model, 250 °C if it is put on hot. **It is a model, and its review says not to rely on it.** Until `../OPEN.md` H23 is measured and R13 is signed off: 1.5 to 6 kg of cold tap water, put on cold;
no oil; no ice and no frozen food, not even later; never empty or swap the pan while it heats or within 10 s of STOP; no cold food into a pot that has boiled down; never keep a pot warm and then boil it again; and somebody looks at it every second it heats.
**STOP while at least 1 kg of water is left.** That ends the cook: let it cool, and start the next one from cold. Once the guard has lowered the power by itself, do not count on it again in that cook.

## Programming lead

The controller's flat plug J11 is under the lid. A fixed lead brings three of its ten contacts to a 3.5 mm socket under the 15 V jack; the lid stays shut. Its other seven stay cut off and sleeved **inside the plug's lead**, so no wire hangs on the reset, boot, console or 3.3 V contacts: those pick up nothing from the coil, and the chip starts as it does without a lead.

| Cable end, by meter | Socket | USB isolator's plug |
|---|---|---|
| 5, ground | sleeve | black |
| 6, D- through 22 Ω | ring | white |
| 7, D+ through 22 Ω | tip | green |
| none | none | red, +5 V: cut off, sleeved |

1. Meter the Tag-Connect cable first: its ribbon is not numbered as its pins. Cut it to 150 mm, solder the two resistors in line 20 mm from the plug, twist the two data wires, sleeve each joint.
2. Set the plug on J11 (its three pins find the holes one way only), a 1 mm silicone pad on its end, the printed `prog_bar` over it, one M3 x 12. The bar must touch the pad with 0.5 to 1 mm to spare. Tie the lead to its eye.
3. Socket: nut outside, in its recess, silicone round the thread. Before the lid goes on: under 1 Ω from sleeve to TP9 (ground), none of the three to 3.3 V.
4. **To load a program: no pan, coil off, only through the isolator, a second person in the room. Then unplug it and put the cap in.** Not an audio socket; a headphone plugged in does no harm, and neither does the food probe, whose plug is BNC.
5. If a program ever switches the chip's USB off, this lead cannot wake it: that takes the boot and reset contacts. Then open the box, take the bar off and use the whole cable of T05.

## Cost

See `summary.txt` for the totals. Three lines have no price: the controller, the panel with its knob tab, and shipping with duty. s59 has not been quoted: its line is a guess from s57's quote.
The meters and supplies cost more than the cooker if bought. Borrow or rent them.

## Decisions, 2026-12-22

1. **Coil: wound here** (owner, 2026-12-23; no donor cooktop). [`../coil`](../coil/README.md) has the printed jig, the build sheet and the numbers to accept it by. A practice coil
   in ordinary wire comes first. Its capacitors are on the power board. Why these values: [`../one-board`](../one-board/README.md).
2. **Pan sensor: under undrilled glass for now.** The product's sprung sensor through an 18 mm hole needs custom parts and drilled
   glass-ceramic. The bench uses a flat Pt100 pressed up against the glass in the coil's eye. It is slow and reads low
   (`output/temper-r33-studies/08-undrilled-glass-sensor` in the main checkout: 12 to 46 °C low at 200 °C). **So: water only, no oil, no frying.**
   It can prove boiling and simmering. It cannot prove temperature control or frying.
   The bench image (`TEMPER_BENCH_COOKER`) holds the target at 100 °C or less and stops at 130 °C as read.
3. **Heatsink: `bench-sink-r1` plus the plate in item 4**, in `zapote/power-stage-120v/validation-results/11-candidates`. It is calculated to hold
   17.5 A by natural convection up to 30 °C room temperature. **28 A needs its own hooded fan (item 5) and the 6 in version, cut so the fins lie along the air, with a 6 mm plate that takes the holes;** the end brackets change. Its old steps that tie hv_ret to earth, or leave BR1 off for the low-voltage tests, are replaced by
   `BENCH-S57.md`.
4. **BR1, RV1 and the fuse clips: JLCPCB fits them**, using the files in `../power-s59/fab`. BR1 could not be factory-fitted before because it could stop
   the heatsink short of the transistors. A 2 mm aluminium plate behind the transistors only, and thermal putty behind BR1 and on both faces of the strip there, removes that:
   the putty gap is 0.47 to 4.46 mm, so BR1 never touches first, and BR1 is calculated at 130 °C or less with the heatsink at its 77 °C
   limit (`br1.txt`). You then solder nothing permanent on the power board, and need no board preheater. If JLCPCB declines a part, it goes back to you.
5. **Two fans, chosen for 28 A:** San Ace 9GA0812P1G61, 80 x 38 mm. The left one (J10) blows along the heatsink's fins; the right one (J15) cools the power board and feeds the coil's jet plate. Each has its own speed input, J10 contact 4 and J15 contact 4, with the same order on both. They slow down with the coil current and run flat out when anything is hot or unknown.
   Heating ends with a fault if either gives no reading of at least 80 % of its speed for 5.5 seconds. Before the first power-up, check that both supplies start their fan from cold. The calculation: `../enclosure/air.py` and `layout.py`, part 7.
6. **15 V from a plug-in adapter after the stop switch, not from the power board.** This removes a mains lead, the supply under the cover,
   and the bench supply for the controller after the first power-up. One switch
   controls everything, so switching off and on also clears a latched trip. Its 45 W or so do not pass the wall-current sensor, so the firmware adds 0.65 A for them: they are drawn in pulses.
7. **Coil current starts at 17.5 A** and goes up in steps to 28 A, which 1800 W needs, as the temperatures are measured: `MAINS-S57.md` part 3.
8. **J9 stays empty.** It is kept for the second chip in the later pan sensor (`../pan-sensor/wiring.csv`), once the software reads it. Its plug, 5-way PH, does not fit J3, which is 4-way XH.
9. **Cutoffs, chosen 2026-12-23,** in series in the 24 V supply's mains feed. **On s59 R2 that feed runs on the board:** fuse F4, 82 ohm resistor R153, J3 (heatsink: the 85 °C thermostat and the one-shot cutoff), J18 (jet plate), J19 (relay K1), then the relay K2, which the controller closes. The three plugs are the same and may be swapped; with any one missing there is no 24 V. They act if the firmware does not. Places and temperatures: `../enclosure/layout.py`, part 8.
   - An 85 °C thermostat on the heatsink: 72 °C there with a tenth less air, 77 at the firmware's own stop, so only 3 °C to spare; it opens at 80 to 90, with the hottest transistor at 129 to 141 °C if its body is as hot as the plate. In the fan's draught it may read 5 °C low, which gives 147 against a rating of 150: cover it with silicone, and find the plate temperature at which it opens with the fan running.
   - A 90 °C thermostat in the coil's outgoing air: 72 °C in use, opens at 85 to 95, which is when the air falls to about 57 to 70 % at full power. With no air at all it is slow; the coil's own sensor comes first.
   - The one-shot 110 °C cutoff above BR1: a fire stop, too late for the transistors. Its case is live: polyimide tape 8 mm past the case all round, and sleeves on both leads up to it. **If the 85 °C thermostat ever opens, replace this cutoff:** the plate then passes the 86 °C it may stand for long.
   - **A 100 °C thermostat (K18) glued to the live copper beside relay K1,** for a bad relay contact. It was 105 until the review of 2026-12-29. By the sums (`../enclosure/board.txt`) that copper is at 85 °C in use, and the hottest copper round K1 at 112 to 118 when it opens at its latest, 105; the laminate stands 130. In a 40 °C kitchen with weak fans the copper under it reaches 96, so it may then stop the cooker without a fault. The glue is K19, an epoxy that conducts heat and not current, good for 150 °C; a full day to cure. Its body goes between F3 and F4, its leads at K1. Its body is insulated (1500 V at 100 °C by its sheet), and both it and the copper are live.
   - **Their leads are 24 AWG, too thin for the plugs' contacts (22 to 18 AWG).** K04 and K18 get spliced tails of 20 AWG (K20); K06 ends in the lever connectors.
   - **Keep the three pairs apart,** each tied by itself: two that touch with worn insulation could bridge a thermostat. **At assembly unplug each in turn, mains off in between: the 24 V must be gone each time.** With all three in and the mains off, each thermostat alone must read under 1 Ω at its plug.
   - **Test the thermostats once a year, and after any stop by heat.** They can weld shut, and nothing notices: no reading changes, and unplugging does not show it either. Plug pulled, 10 minutes waited, all three plugs off: a meter on each plug's two contacts while a hot-air gun warms that thermostat slowly, a thermocouple beside it. It must open within 5 °C of 85, 90 or 100, and close again when cool. **Keep the hot air off the one-shot cutoff,** which shares J3 with the 85 °C one: over 110 °C it opens for good. One that does not open: replace it before the next cook.
   - **R153 is always hot,** 160 to 195 °C on its face by Vishay's curve. No wire, tie or sleeve within 10 mm of it.
   - **The thermostats reset themselves.** The 24 V then returns, but losing it while armed is a fault that holds until the cooker is switched off and on (`24 V LOST: TOO HOT?`), and heating needs START.
   - **The thermostats may switch 3.0 A resistive or 1.8 A inductive at 120 V** ([Cantherm's F20 sheet](https://www.cantherm.com/wp-content/uploads/2017/05/cantherm_f20e061.pdf)). Its 6.3 A is a short-circuit figure; an earlier version of this page took it for a surge rating. The supply alone would draw 20 A at switch-on. R153, a plain 82 ohm wirewound part on the board, holds it to 2.5 A at most, under the peak of the 1.8 A rating. **The sheet gives no figure for capacitor loads or how often: ask Cantherm.** F4 takes a 5 x 20 mm **315 mA slow ceramic fuse** (K08), which you fit: a shorted supply draws 1.4 A, 4.6 times its rating, and opens it within 5 s. 500 mA could take over a minute with 170 W in R153. Never fit a bigger one.

## Wiring rules

The box, glass, spacings and airflow are in [`../enclosure`](../enclosure/README.md). The box is turned a quarter turn round the power board: the cook stands at the board's fan end. `layout.svg` shows it from the cook's side; `layout.py` and the bench test documents use the board's own x and y.

- **Red parts are at mains potential whenever power is on, including the coil, its leads and their terminals.** Resonance puts up to
  about 950 V between the coil's two terminals. The heatsink is earthed.
- The coil's outer lead goes to the power board's J2, the centre lead to J5.
- **The live mains lead goes through T2's hole and then into J1 pin 1 (L). The neutral does not go through.** Each has its own insulating sleeve and is tied down; the live one must not be able to touch J16's plug.
- The J14 to J16 cable carries the wall-current signal on 1 and 2 and relay K2's coil, 12 V and 19 mA, on 3 and 4: twist 1 with 2 and 3 with 4. It is low voltage and ends in the mains corner: clip it along the board's rear edge under the lining, tied within 15 mm of each plug, never over the shield: the coil's field is there.
- Coil and sensor leads leave the coil on opposite sides. The sensor leads go from the eye over the shield to its front edge, twisted, out through the notch in the skirt under its foam, then to the in-line plugs and down to the controller. Never through the shield above the power board.
- J4's 16-way cable crosses the cradle's wall through its notch, with foam round it: about 170 mm of way, 350 of cable. `check_cooker.py` takes the way from the 3D model.
- Earth: one stud on a bracket at the rear, beside the mains inlet; the base is plastic. The shield has its own wire to it. The cord's earth, J6, J17 and the heatsink go there, each on its own wire. Nothing on the mains side is ever tied to it. Heatsink and shield wires: 14 AWG green and yellow, M4 ring lugs, cut to fit; the heatsink's goes to the M4 hole near its rear top corner, the shield's has an insulated push-on connector (K05) so the tray can lift off. The two earthed strips in the coil air's outlets have one 14 AWG lead each, with a push-on: the rear strip's to the shield's stud, the left one's to the stud on the base.
- **Earth of the low-voltage side: two extra wires, before any power.** On s59 R2 the power board's own tie is 8 mm of copper at J6 (NT1; before, one 0603 part and a thin track), but the controller still reaches it only through the J4 cable. So the controller's 0 V gets its own way (sums: `../studies/earth-link/REPORT.md`; nothing measured):
  1. J18 on the controller (a 6.35 mm push-on tab, marked EARTH): 14 AWG green and yellow to the stud, own M4 lug (K12).
  2. J19 beside it: the same, own lug. J13's black lead is no longer cut, and J15 has no spare contact (controller R2).
  3. Tie both along J6's wire every 50 mm, under the lining, never over the shield, 8 mm or more from mains parts. J6's wire is 14 AWG too. **Do not use J6's second screw for them:** its track is thin.
  4. **Test at every assembly, unplugged, 10 minutes waited, adapter out.** **First set the supply to 1 V at most, then its current; only then connect it,** plus on 0 V: a clip on the wrong pin would otherwise put the supply's full voltage on a signal. From the heatsink plug's pin 2 (0 V; pin 1 is a signal) to the inlet's earth pin, with only one of these on at a time: J18, 3 A, under 150 mV; J19, 3 A, under 150 mV; J4, 1 A, under 200 mV. Measure volts at the two points, not at the supply. It finds an open earth wire or J4 way, not one missing wire of J4's three.
  5. In the first run with heat, compare the cooker's own coil current with an isolated current probe good to 40 kHz or more. Over 5 % apart (our choice): stop and find out why. The cooker's own figure alone shows nothing, since the firmware steers by it. **J6's wire stays on.**
  6. After any live touch both boards are scrap. **A signal wire is not earthed by this:** keep coil leads 8 mm away and tied down; J5's lead gets a second sleeve from its post to the jet plate, tied at both ends.
- The adapter's jack is in the right-hand wall, away from the mains side. The panel and knob tab hang from the deck on printed posts, because the J7 plug is underneath, and lift off with it.

## Clamping the transistors

Nothing senses a bad contact here, and it would show as a dead transistor between 22 and 28 A. Take the time.
The bar in this box is `../enclosure/cut/clamp_bar.pdf`. The background is `bench-sink-r1` README, 6.2; **where it differs, this list wins** (no brackets, no BR1 screw, no re-seating with a board heater).

1. Grease the 6 mm plate to the heatsink, screws tight; then the 2 mm plate on it, two M2.5 screws flush. Stand the heatsink on its four screws, loose, lower edge on the 4.5 mm gauge.
2. **Bare plate, no strip, no bar.** Push the heatsink lightly onto the row. With feelers, measure the gap behind each transistor at 6.5 and 22.5 mm above the board, **and from the heatsink's own face beside the 2 mm plate to BR1's back.** Write all five in `gaps.csv`.
3. Run `python3 -I scripts/shim_select.py gaps.csv` there. It gives each transistor's shim and pad and says how to fill BR1's gap, or refuses; a missing reading is refused too. **On a refusal send the board back;** do not bend a transistor to fit. **Never tighten the bar over a gap without its shim.**
4. Shims greased and deburred, then the insulating strip over all four, putty on both faces behind BR1. **If the tool says so (over 3 mm), press the 1.5 mm aluminium piece, 26 x 18 mm, corners rounded, into the middle of the putty between strip and BR1.** It is never on the heatsink's side of the strip. Without it BR1 runs hotter than `br1.txt` says.
5. **In the box: first lay the printed `top_guide` on the board** beside the transistors' pins, its three notches over the copper bars W17, W20 and W25, the tongue of its lid over W1, flat on all six feet (`../enclosure/README.md`, step 5; trial fit without springs first). The bar goes over it with 0.6 mm to spare in the model and must not press on it: a 0.25 mm feeler passes. **For BENCH-S57 B to F it stays out,** its place is taken by probe leads, with polyimide tape over W1; it goes in at BENCH-S57 G, before any mains. After every clamping: ohms from W1 to W20, W1 to W10, W2 to W22, all over 1 kΩ. Then springs and pads in the bar's pockets, pockets toward the transistors, **pockets below the bar's middle**. 12 mm spacers, M4 x 30 with washers, evenly.
6. Now tighten the heatsink's feet. Check the 4.5 mm edge again, within 0.3.
7. Measure bar to transistor beside each pad: the four must agree with the fit sheet within 0.3 mm. Then the insulation test, 500 V, 100 MOhm or more.
8. Tape a thin thermocouple to **each** transistor's front for the first heats. At every current step the four must lie within 8 °C of each other; one hotter than the rest means a bad contact: stop. (The 0.3 mm and 8 °C are my own judgement, not a data sheet's.)

## Mains path (only after the qualified review)

20 A outlet → 20 A GFCI → stop switch → isolation transformer → variable transformer → lamp limiter → power meter → box inlet → J1. The soft start is on the board.
The 15 V adapter plugs in straight after the stop switch.

- The stop switch breaks both wires and sits at the front edge, away from the pan.
- **The transformer listed needs a 20 A outlet (5-20).** Never change its plug. Confirm that its output is not bonded to earth.
- The GFCI does not protect anyone from the cooker, because it is ahead of the isolation transformer.
- The listed variable transformer stops at 130 V, so COMMISSIONING's 132 V points need another one or a smaller claim.

## What the panel says when it will not heat

| Words | Look at |
|---|---|
| MAINS OR POWER BOARD | **the board can be live all the same.** The switch; then fuse F1; then F4 and the plugs J3, J18 and J19, each of which takes the 24 V away; then F3 on the board, which opens if K1 fails: the board then stays dead |
| SENSOR J1 OR J2 | a plug off, or a bead colder than −3 °C (coil) or −13 °C (heatsink), at worst |
| SENSOR OFF OR TOO HOT | coil, heatsink or pan sensor over its limit or unplugged |
| COIL SENSOR J1, HEATSINK SENSOR J2, SENSORS J1 AND J2, PAN SENSOR J3 | that plug, then that sensor. J1 and J2: no reading at all, so not heat. J3: the pan sensor's own trip, which can also be real heat |
| LEFT FAN J10, RIGHT FAN J15, FANS J10 AND J15 | that fan or its plug |
| MAINS DIPPED, MAINS UNDER 100 V | the mains failed for a moment or sagged. Off at the switch for 10 s, then on. If it comes back often: the socket, the lead, another load on the circuit. If the socket itself reads well over 100 V under load: relay K1, next row |
| RELAY K1? START AGAIN | the same as in the next row, seen once or twice in a row. The heat is off; press START again. A big motor that starts at that moment does it too |
| RELAY K1 NOT CLOSED | three times in a row the line sagged at the first few watts, as it does through the soft start's resistor R147. Off at the switch for 10 s, then on, **once**. If it comes back: relay K1, R152 or their 24 V. **Do not go on trying:** each try heats F3, which is soldered, and once F3 has opened the board stays dead |
| **UNPLUG THE COOKER NOW**, POWER IS STILL ON | pull the plug at once: power still flows after every stop the program has. The power stage must be repaired |
| POWER STAGE FAILED | the same was found before. It stays until Q2, Q3, Q5 and Q6 are measured, the bad ones replaced, and `diag stage repaired REPLACED` is typed; without the last word it is refused |
| START, STOP or BACK IS HELD OR WET, KNOB IS PRESSED DOWN | that control has been down for 5 s. No START works until it was let go, 0.3 s at least: dry it, or free it |
| TURN KNOB, THEN START | START went down where it could do nothing: in a cook, while COOLING, without the knob, in the 2 seconds of NO PAN, before 10 s after the switch-on, or twice at one start. Water does that too. No START works until the knob has been turned one click with this text on the panel; BACK does not do it. That click changes no setting. If nobody pressed START, wipe the panel first. STOP always works |
| START IS WET: WIPE IT | the same, three times or more. No click counts either until START has been left alone for 30 s: wipe it and wait. Then it asks for the click. **What neither can catch:** a START that gets wet in READY closes like a finger, and that first time it heats. So does one that is wet but has not closed in the cook, or not in the first 10 s after the switch-on, or that closes less often than every 10 s or so when you turn the knob. After a spill wipe the panel, or lift the pan |
| WAIT, THEN START | the first 10 s after the switch-on. A START in that time does nothing and costs a click of the knob |
| KNOB SENSOR SILENT | the sensor under the knob on the panel gives no reading, with the knob on or off, and no START works. Off and on again; if it stays, the panel or its cable J7 |
| STAGE NOT RELEASED | a new controller, or one whose memory was erased: BENCH-S57 B2a. On a cooker that has already cooked, measure Q2, Q3, Q5 and Q6 first: a recorded failure may have been lost |
| NO 24 V: J3 14 18 19 | the three thermostats' plugs J3, J18, J19, then fuse F4, then the J14 to J16 cable, which carries relay K2's coil. Thermostats: let it cool |
| 24 V LOST: TOO HOT? | the 24 V went away while it was heating. Shown up to 5 s after the stop (POWER STAGE until then). First the thermostats on J3, J18 and J19: heatsink, coil air, relay K1. Touch nothing, let it cool, and find out why it was hot: fans, openings. Then fuse F4, the plugs, the J14 to J16 cable. **A burnt power stage can look the same:** if nothing was hot and the plugs are in, measure Q2, Q3, Q5 and Q6 before the next START. It stays until the switch is turned off and on |
| RELAY K2 STUCK CLOSED | the 24 V was there though K2 was told to be open. Switch off; K2 or its lead needs repair |
| HOT GLASS, READY - HOT GLASS | the glass may burn you. It goes out by itself when the sensors under the glass have been cool for 4 minutes, also after each switch-on, cold or not. The figure beside COOLING is the pan sensor's, which reads less than the glass. Beside a cold pot it can say 45 C over glass of more than 90 °C: go by the words, not by the figure. After a sensor's failure it stays for 4 hours. START works all the same. **Nothing warns you once the plug is out** |
| LOCKED: HOLD BACK 3 S | the lock: hold BACK for 3 to 5 seconds and let go. START and the knob do nothing before that; it is kept with the plug out. It works in READY only, so it does not guard a cook that runs |
| ANYBODY THERE? and TURN KNOB, THEN BACK, in turn: three beeps, then one a minute, in the last 2 minutes one every 15 seconds | no timer will end this cook, and in 10 minutes 4 hours are over since START, since you last answered, or since the timer before a waiting step ran out. **One click of the knob, then BACK within 8 seconds** (NOW PRESS BACK) gives it 4 hours more. That click sets nothing; further ones do, so the heat can still be turned down. The menu does not open meanwhile. Nothing else counts, and nothing before it asks: a cloth can turn the knob, and water can press a button |
| SET TIMER: 4 H NEARLY | the same by the food probe, whose 4 hours no answer makes longer: set a timer, or a longer one, with BACK and the knob |
| 4 H WITHOUT TIMER | nobody answered that. **Over 4 hours: set the timer**, up to 72 hours |
| STOPPED: WAS 85 C, NOT HEATING, TIMER: 0:29 LEFT, in turn | not a fault any more: a fault, a mains dip or a restart of the controller ended the last cook at that target, with that much time left. **Nothing of it is set again:** target 100 °C, no timer, by the pan. Turn the knob one click first (TURN KNOB, THEN START comes in turn with it). The first START only arms. Dial what you want, then START. If the power was gone for longer, the controller may have lost its own supply too soon to note it: then it says nothing |
| PRESS START FOR 95 C | the step's time is over and the next one asks (beeps). The present heat is held. START goes on. STOP ends the cook. Another ending chosen with BACK and the knob counts 5 s after the last touch: STOP ends it, KEEP WARM holds 65 °C, CONTINUE goes on as now, REPEAT runs the same time again. After 10 minutes without an answer it falls to keep warm, 65 °C or where it is if that is lower, with one beep; the question stays, and START still answers it |
| PRESS START FOR 95 C and KEEP WARM 65 C, in turn | nobody answered for 10 minutes. The 4 hours go on counting; before they are over ANYBODY THERE? comes in turn with it, 6 seconds each; START still goes on |
| HEATING TO 95 C, COOLING TO 43 C | a step on its way. Its time starts once it is there: within 10 °C on the way up |
| M2 IS EMPTY, or THEN M2: EMPTY | no memory was saved there: save it, or choose another ending |
| OVER 72 H IN ALL | the steps' times together: shorten one |
| 0:12:30 COOKING | no timer: the time since the target was first reached, from one minute on. It begins anew with each step |
| WALL LIMIT 12 A | the most the cooker takes from the wall, 15, 12, 10 or 8 A, for a circuit that something else uses too. It only lowers the power, and it is no protection: the breaker is |
| SLOW SENSOR: MAX 100C (or 212F) | the pan sensor did not show that it is the fast one, so it cooks as with the flat one, up to there |
| HEATSINK SENSOR J2, while cooling | that bead reads nothing, so the cooker cannot know when it is cool: plug J2, then the bead |
| NO MAINS AT THE BOARD | fuse F1, J1, the lead |
| WAITING: WALL SENSOR | the J14 to J16 cable, if it stays longer than a few seconds |
| 15 V ADAPTER J13, WRONG 15 V ADAPTER | the adapter: missing, or its voltage is outside 13.5 to 16.0 V |
| AIR SENSOR J2, WARM AIR: CHECK VENTS, NO AIR OVER THE BOARD | the air sensor's plug; then the openings and both fans |
| RIM SENSOR: PLUG J12 | that plug, then that sensor |
| NO BLOWER PWR | the fans' 12 V supply on the controller, or J13 |
| PWM NOT RUNNING, SETTINGS MEMORY | the controller itself: `diag status` |
| A FAN IS NOT TURNING, A FAN HAS STOPPED | either fan, or its plug |
| IS THE PROBE IN? | the food probe reads less than it did, or does not rise. With one beep. The heat is held at or under what it was. Look whether its tip is in the food. After cold food was added this is normal: it goes away when the food has warmed up again, or with STOP and START |
| NO PAN SENSOR READING | J3 |
| LOW HEAT: SEE WATER | not a fault: the cooker cannot tell that there is water left. Look into the pan. STOP, let glass and pan cool under 40 °C, then START |
| PANEL NOT ANSWERING, or a blank panel | the J7 cable: some are sold reversed |
| PUT THE KNOB ON, with the knob on | the magnet: it must be magnetised across its diameter. A compass needle swings round once as you turn it |
| TARGET NOT REACHED | after 45 minutes, from START or from a hotter step's beginning, the pan had not come within 10 °C of its target as read; the sensor reads low through the glass. Switch off at the wall and on, then set a lower target. Pots of over 2 kg: use less water. A smaller pot that had been held warm for some minutes before: the empty-pan guard keeps its heat low, and less water makes it worse (`../OPEN.md`, R27). If the pan was much hotter than it said, do not go on: look for the cause. The log and `diag status` still call it THERMAL RUNAWAY |
| THERMAL RUNAWAY | the pan got hotter with the power off, or current flowed that nobody asked for. Pull the plug; the power stage may be stuck on |
| READING WENT UP, then TAKE THE PAN OFF, OFF 10 S, THEN ON, AGAIN? DO NOT USE IT | sprung sensor only. The pan had lost the sensor, and then its reading went up with the power off. It can be a pan put back after the setting was lowered: then nothing is broken. It can also be a power stage that stays on: the readings cannot tell the two apart, so the stop is the same as for THERMAL RUNAWAY, and so is its name in the log. Take the pan off, switch off at the wall for 10 s. If it comes again, do not use the cooker |
| ANYBODY THERE? and TURN KNOB, THEN BACK, in turn, with a beep every 3 seconds; then NOBODY ANSWERED | sprung sensor only: 30 minutes with a target over 230 °C since START or the last answer. The same answer. Without it the heat ends after 2 minutes, also when a timer is running |
| BACK IS WET: WIPE IT | BACK closed by itself while it asked. Wipe it, wait up to 2 minutes, then the knob and BACK; STOP works as always |

## Coil test, before any board is connected

Steps 8 and 11 of [`../coil/BUILD.md`](../coil/BUILD.md). The winding's limit is 130 °C; stop by hand from a separate thermocouple as well. The bench image
stops at its own sensor's `coil_max_c` in `bringup.py`: 105 °C at first and never over 115, because the inner turns run hotter than that sensor. The saturation test (98 A) is not done, which the reviewer must accept before any step above 17.5 A.

## Sensors

| Sensor | Where | Rule |
|---|---|---|
| Coil, J1 | on the winding between two turns, in PTFE tube inside a silicone-glass sleeve | it is a low-voltage part touching a mains part. The reviewer must accept this insulation |
| Heatsink, J2 | screwed to the sink as in `bench-sink-r1` | loose, it reads a believable 25 to 45 °C and takes the hardware trip with it; only the thermostat on J3 is left. Tug it at each assembly |
| Air, J2, contacts 4 and 5 | in the air between relay K1 and the board | the program expects it there: a warning and less power from 52 °C, none at 62, stop at 65. **Not in the coil's outgoing air:** that is at 72 °C in use, and the cooker would stop on every long cook. Place, holder and insulation: the box drawing (`../enclosure`). By its sums the bead warns only with the openings nearly shut; thermostat K18 on the copper acts before it. Tug it too |
| Pan, J3 | flat Pt100 pressed up against the glass by a 30 mm disc of extra-soft silicone foam in the printed `sensor_dish`, which sits in the coil's eye | keep 10 mm or more from the winding |
| Rim, J12 | glass bead beside the Pt100, against the glass | reads `cold/open` below about 92 °C: normal |

All four must be real parts: the firmware will not switch without a fresh cooling proof. Both fans must have a speed output; it is taken to give two pulses per turn,
which is what `firmware/config.yaml` has.

## Build order

1. Now, while the boards are made: print the jig, wind the practice coil, then the real one. Buy and measure the glass.
2. Build the box (`../enclosure`, steps 1 to 5). Dry-fit the boards, heatsink, coil and glass.
3. Crimp and label the leads. Check every contact against `wiring.csv` with a meter, plugs off the boards. The fan and ready-made
   cables do not come in these boards' pin order. The keyed fan plugs carry the fan's own four leads. On J13 a reversed lead or a wrong adapter is now only refused, and J1 carries one bead, which has no plus. **J7 can still destroy parts: 5 V sits beside 3.3 V. Meter its cable 1 to 1 and 12 to 12 before it is plugged in.**
4. Follow `firmware/components/power/BENCH-S57.md` from A to G: low voltage only. G is the one planned strip-down: test leads off, thermocouples and `top_guide` on, clamped again. A.3 covers the test leads, the board, the heatsink and the sensors.
   Cut its seven base windows in step 2, or the test leads cannot come off later without undoing the heatsink.
   At B.2 warm the coil sensor by hand, then the heatsink sensor alone, then the air sensor alone, and see the right reading move: heatsink and air sensor share plug J2, and all of them read alike when cold. **Before that, tug each bead's lead lightly: none may move.** The program cannot tell a loose heatsink or air bead, nor a fan fitted backwards: do all of B.3a, with the strip of paper at both openings. A heatsink sensor on the wrong pins has lost its hardware trip.
5. Stop. The qualified person reviews the results, the insulation and this cooker. Only then connect the mains path.
6. Follow `firmware/components/power/MAINS-S57.md`, which ends in "Using it". Heating will not start without the magnetic knob. A second person present, never unattended.

## What the check does not cover

Creepage across the finished wiring, cover strength, fan airflow, coil temperature and stock. Real sizes: nothing has been measured.
