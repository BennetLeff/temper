# Cooker board set

**Where it stands and how it got here: [PROGRESS.md](PROGRESS.md).** **What it must do: [REQUIREMENTS.md](REQUIREMENTS.md). On paper s59 reaches 1800 W; nothing has been built or measured.**

The boards and firmware that belong together for the 120 V bench cooker. Power board changed 2026-12-23. **Not released for ordering or for mains.**

| Part | Folder | Board file SHA-256 |
|---|---|---|
| Power board for 1800 W **s59 R3**, reviewed 2026-12-30; print, paste, four empty places and the type of D6 to D9 changed since | `power-s59` | `fad14e5d2fa63c45…` |
| Power board s58, only the base s59 is built from; never order it | `power-s58` | `1f2519476ca3b7b1…` |
| Controller R8-VIA **R2**; made from R1 (`6dc18e60…`), which must not be ordered | `controller-r8via` | `5c2bdc391c50ddf1…` |
| Panel (K3 buttons) | `panel/board/ui.kicad_pcb` | `97d75e77811f3727…` |
| Knob sensor tab (A1-Q1 sensor) | `panel/board/tab.kicad_pcb` | `5893738d9b5d4676…` |
| Coil: jig, former, acceptance | `coil` | |
| Box and glass | `enclosure` | |
| Later pan sensor for 100 to 250 °C, S1 (replaces C1) | `pan-sensor` | |
| **Technical design, for a reviewer** | [`DESIGN.md`](DESIGN.md) | |
| **What goes to each manufacturer** | [`SEND`](SEND/README.md), made by `send.py` | |
| Firmware | `../../firmware`, this branch | the commit you have checked out |

**Decision:** s59 is the cooker's one power board ([one-board](one-board/README.md)): capacitors, soft start and wall-current sensor included. s57 and s58 are its sources and must never be ordered. `power-s59/edit.py` lists every change and `sh boards.sh FOLDER` rebuilds it.
**Power:** calculated 1754 W typically with the reference pan and 1200 W or more with 98 to 99 % of pans, at 28 A in the coil. It starts at 17.5 A until measurements allow more. The stage 15b board (`9a9c43c6…`) is not part of this set and must never be plugged into this controller: its J4.1 is a 15 V supply, and R8-VIA expects the BIAS_GOOD logic signal there. s59 has BIAS_GOOD on J4.1 through R146.

**Parts lists:** the panel's is made by `panel/fab.py`; the controller's by `controller-r8via/fab.py`; the tab's comes from the quotation archive `8e496ef32ef5…`. R23, R47 and R152 are the Vishay 0.1 %, 25 ppm parts, on the board as in the list. The controller also needs every 0.300 mm hole filled and capped (POFV), see `QUOTE-ONLY.md` in the archive.

**The cooker around the boards:** [bench-cooker](bench-cooker/README.md) has the wiring, build order and priced parts list.

**Check:** `sh check.sh` (macOS, KiCad 10.0.4, about 3 minutes). It checks:

- every file against `SHA256SUMS`;
- all three cables pin by pin, with injected faults: J4–J4 (16-way), J7–J7 (12-way), J8–J9 (10-way);
- the firmware's processor and expander pins against the nets on the controller's pads, and that a swapped pair is caught;
- the firmware's sensor scaling (pull-ups, dividers, filters, bus and tank-current ratios) against the fitted resistors;
- the pads and holes of every part on the power board against its maker's drawing, and that s57's wrong L1 is caught;
- the later sprung sensor S1 against the box's parts;
- the box in 3D: no two parts overlap, the top and tray lift off, every print fits the printer; the deck under 15 and 50 kg; the machined parts; that `SEND/` holds the present files;
- where spilled water goes, by sum, and that the finished parts keep it there; ten wrong designs and 48 spoiled parts are caught;
- the box: fit, distances from live parts, the coil's metal-free zone, lead lengths, airflow estimates;
- every probe point and trip limit in the low-voltage test method against the power board;
- the plug-in surge calculation;
- the bench cooker's wiring table, added order lines' positions and parts totals, and that a reversed plug is caught;
- the arithmetic and refusals in `bringup.py`;
- that all four boards' Gerber and drill files are the ones their board files give, and that another board's are caught;
- KiCad design rules on all four boards: no errors, no unconnected items, no schematic mismatches.

It does not check the crimped cables themselves, stock, thermal behaviour, or anything on real hardware.

## Decisions, 2026-12-30

Nothing is ordered, so each board gets one last, well-chosen change. Five studies of the night (power board, controller and panel, mains side, sourcing, assembly and faults) found nothing that stops any board from working as drawn. All of it is calculated.

- **Panel R2 is drawn and reviewed by someone who had only the files:** its own input for the food probe, a plug in parallel with the three buttons so that the case may put them where it likes, and buttons that can be bought (`panel/edit.py`, `build.sh`). Outline, holes, display and every old track stay. No new copper asked for; the finish became ENIG, because one new part has no legs.
- **The food probe may only ever lower the heat.** A wet plug reads far too cold and no electrical test sees it.
- **Controller R2 is drawn, corrected after two independent reviews and rechecked by both** (`controller-r8via/`, `build.sh`). What it gains: no two different plugs fit each other; a way to take the 24 V away (relay K2 on the power board, open whenever the processor does not say otherwise); a fused 15 V input that refuses a reversed plug and 19 to 24 V; a coil sensor that is accepted in a cold kitchen (-3 °C at worst, 22.8 before) with its trip unmoved; a loud alarm, status lights, 27 test pads, two real earth tabs, one fan plug for both fans.
- **What the reviews caught in it:** a watchdog chip of the wrong variant, whose reset can stick low for good (the cooker would never have heated); a start order for K2 that could never have started; fan headers whose pegs hit the printed cradle; earth tabs too close for two insulated plugs. **The watchdog is now MAX823SEUK+T,** an equal of the first part, which JLCPCB does not have.
- **Accepted:** if converter U15 breaks with one input stuck high, the rim trip's worst case moves from 284 to 291 °C. The same fault reads as "open", and then the program refuses heat. In exchange a missing rim sensor is noticed at all, which nothing did before.
- **Turned down for the controller:** a USB socket (it invites plugging in a computer without the isolator), a clock, one large plug for all sensors (it would reroute the most delicate inputs).
- **Power board R2 is drawn, corrected after two independent reviews and rechecked by both** (`power-s59/ORDER.md` says each change and why). The feed of the 24 V supply now lies on the board: fuse, resistor, three thermostats with a plug each, and relay K2, all in series, so whatever opens takes the 24 V and with it every gate drive away. The coil-current signal reaches its comparators quietly, low-voltage ground meets earth in 8 mm of copper instead of a resistor that burned open, and the noise choke is one that can be had and does not resonate with C1 at our frequencies.
- **What the reviews caught in it:** a resistor at 160 to 195 °C, 1.5 mm from a plastic case and under sensor wires (now 10.7 mm from any plastic); a thermostat that would have acted only with the copper at 119 to 134 °C where 130 is the limit (now the 100 °C type: 118, or 130 if its body reads 8 °C low; on R3 117 and 129); a wiring table with two different plugs on one cable, which our own check had passed.
- **Accepted for the power board:** the 100 °C thermostat may stop a healthy cooker in a 40 °C kitchen with weak fans; it stops safely. The hottest copper was given here as 95 °C, 104 in the worst case; **both were wrong: R2 comes to 124 at 28 A, over the limit. R3 cures it (below, 2026-12-29; `OPEN.md`, H37).** Still: **measure K1's hotter pin in the first long run.**
- **Turned down for the power board:** a temperature trip in the transistor lane (false trips, silent when its sensor breaks; quiet coil sensing and the air bead cover the case), and two easier-to-buy parts that are weaker: gate driver UCC21550 (125 V/ns, 1.3 times our edge; the rule here is 1.5) and 600 V transistors in place of 650 V. **Left as a known limit:** if the main relay K1 welds shut, only fuse F1 is left; a second contact in the mains would be a larger change.
- **The noise filter becomes a small board of its own, later:** our own filter misses the US limits by about 31 dB at 70 kHz, and there is no room on the power board. By calculation a separate board meets them with 11 dB to spare. It is not needed on the bench behind the isolation transformer, but **before the cooker is used regularly on a house circuit.**
- **Restart by itself after a very short gap in the mains: written, and OFF** (the owner left the choice to me). It would cut lock-outs in simulated dips of 18 to 30 % from 3,404 to 384 of 3,840, but a loose mains contact, or a relay K1 that does not close, could be loaded up to three more times in ten minutes. Ordinary dips no longer lock the cooker without it. **It may be switched on after three things are seen on the real board:** how long the 24 V lasts and at what voltage K1 lets go; that a gap really ends in a pause and a soft start on the scope; and that a fault set by hand during a pause never restarts. Until then a deep dip means: switch off for ten seconds, then on.
- **A pre-mortem of the whole cooker, box to first water, asked for no copper change.** It found the faults where boards meet cables, box and papers. Now drawn: the air sensor at relay K1 and nowhere else (the table had it in the coil's 72 °C air, where the program would have stopped long cooks); the rim bead's in-line plug with three ways and the coil bead's with two (crossed, the winding lost its own trip); a capped programming socket in the right wall, data and ground only; the shelf that closes the board's rear edge; a place for the sounder and the food probe's socket.
- **Known and accepted:** the air sensor finds only a nearly closed air path (openings 6 % free, 13 in a 40 °C kitchen); the thermostat at K1 acts long before. Its limits stay until the first measurement. **With the 15 V adapter out and the mains in, the cooker looks dead and its board is live.** Words say so now; the later filter board should also carry the 15 V supply, so that there is one plug.
- **Turned down for the panel:** the buzzer on 5 V (at most 3.6 dB; a loud sounder comes with the controller) and a new pin order for its cable (a meter check does it).
- **The noise choke L1 is TDK's 20 A type, B82726S2203A020; 24 A is not needed.** The cooker draws about 15 A, and TDK's curve allows that up to about 83 °C of air. The 24 A type has less inductance and resonates with C1 at 56 kHz: C1 would carry about 2.6 A, against about 2.0 allowed; with the 20 A type 0.5 (calculated). **Its stock was called scarce by mistake, from an old search summary:** DigiKey's page, read twice on 2026-12-29, gives 200 at $16.85, then 38 weeks from the factory. Three are needed. **There is no straight substitute:** the 24 A type needs a change at C1, and the 18 A type (B82726S2183N020) has its pins 41 by 40.5 mm apart, ours are 10 by 19.5.
- **Most of the ten "short" parts are only short at JLCPCB** (sellers' lists, 2026-12-29, not live carts). It says buying in takes 9 to 15 working days after 1 to 3 of review. **C5 and C6 are now TDK's 10 µF type, B32676G1106K:** the 9 µF one has no authorised stock, DigiKey has 18,689 of this one. Same case, pins and copper. Costs: the trip test stops at 95 V, not 100, and 656 A in place of 623 at plug-in if relay K1 has welded and the soft start is bridged. Both types run warmer than we had said: up to 19 A and 17 to 21 °C of warming in the worst case, 20 allowed (`tank/bus_caps.txt`), mostly because they ring with the four films C38 to C41 at 1.5 to 1.6 MHz. The films carry 3.6 to 5.7 A of it each; 5 A warm them by 20 °C. The bench and the mains steps now measure all six. Read every number again on the day of the order.
- **JLCPCB assembles all it can.** If buying in stalls, these can be soldered by hand: T2, J6, J17, D3, D17, RV1 and the 14 small film capacitors. Not L1, C5, C6 and the transistors (thick copper on every layer; the transistors need a jig), and not U41, U42, J2, J5.

**The program for these boards is in** (28 changes and one more test, 2026-12-29; all simulated). Two reviewers looked at it three times. Both: ready to flash and for bench tests, and for a first supervised heat once `BENCH-S57.md` and TRIP-TEST have passed on the real board. For cooking one says yes with somebody watching, the other only after the first heat, H23 and R13: **the stricter one counts.** `check.sh` passes to the end.

- **START counts only as a fresh press.** A flickering one is ignored until it has been quiet for 30 s; the screen says to wipe it. **That was not enough:** within a minute of STOP, 8 to 29 of 40 simulated cases heated again, the more the slower it flickered. **Now:** a START press that did nothing blocks START until the knob is turned by a click; after three such presses the click counts only once START has been quiet for 30 s; the first START after switching on needs 10 s of quiet. BACK does not free it. In the model, wet START after a cook and STOP: 0 of 80 at every speed of flickering. **What is left (OPEN R24):** if somebody also turns the knob, up to 29 of 80; wet already at switch-on, up to 49 of 80, or 78 with a turn of the knob; first wet while the cooker stands ready, nearly always one heating. No program can tell that from a finger: the lock can. No tested case is worse than before; two reviewers' rounds, the last with nothing to change. Price: one click after a needless press, and about 4 s more, or a click, for a cook who presses at once after switching on. Turned down: waiting some seconds after STOP; it does not close the hole.
- **After a cook that was cut off, nothing heats and the old target does not come back.** The screen says what it was; the target starts at 100 °C. Two presses of START could otherwise bring back 230 °C.
- **Relay K1 is checked once a cook.** A failed check may be tried twice more with START, the third in a row locks. Before, one short dip in the mains could lock it. Known limit: a K1 that opens later is not looked for (R21 in the new `OPEN.md`).
- **Low heat goes slowly on and off:** at least 3 s off, then a burst of 600 J. Before, up to 17,000 starts an hour. Stops and limits do not wait. Single simulated cooks end hotter or cooler than before, the groups within about 2 °C.
- **A food probe that falls out gets no more heat, whatever is done to the target.** Known limit: if its reading goes on rising in the hot air, the pan can end 15 to 28 °C too hot; no cheap bound was found.
- **HOT GLASS shows for 4 minutes after every start of the controller,** on cold glass too, because it cannot know.
- **Memory is written only with the power stage at rest.** Price: after most cooks the cold-sensor check waits 30 minutes from the next switch-on.
- **The fans climb gently at START,** so that they do not overload the 15 V adapter.
- **For the person:** Fahrenheit, a lock, beeps for the timer and for the target, and an end by itself after 4 hours without a timer (since 2026-12-29 only an answer to its question puts it off, see below).
- **Left to the owner, because it loosens a condition: START while the glass still cools,** at 60 °C instead of 50. It saves 2 minutes at most. It is written apart and is not in.

**Closing the gap to the Control Freak** (owner, 2026-12-29: "keep closing gaps, spinning up subagents and making trade off decisions"). First two of five studies; nothing built or bought.

- **The pan sensor S1 gets a test of its own, before the cooker exists** (`studies/pan-sensor-rig`; designed, priced and its judging script proved on made-up data only). Cheapest question first: stage 1a, cold, $146: does the cap come back, stay dry and bear pans pushed sideways. Then 1b, hot, $542; one whole sensor in real glass, $651; the silicone for 1000 h at 260 °C, $749 with an own oven or about $8,100 at a university's hourly rate. **Nothing after 1a is bought before 1a passes.**
- **Chosen for it:** an aluminium plate in place of the glass (0.15 °C different at most in our model), heat from inside the pan, thin thermocouples in place of the chips, and a bought limit controller that cuts the heat. Turned down: pans heated on the hob and carried over; building S1 first.
- **What it cannot show:** a short, hotter test can prove the silicone bad, never good (24 h at 300 °C are worth 72 to 1,632 h at 260). A good S1 is still 1.1 to 1.7 °C apart between pans on paper. The hottest ring needs our own coil. **The 1000 hours are not run at home without somebody there;** two laboratories are asked for a fixed price after stage 1.
- **C5 and C6 become 10 µF, TDK B32676G1106K,** because the 9 µF type has no authorised stock and DigiKey had 18,689 of this one at $11.39 on 2026-12-29. Same body, pitch and pins by TDK's sheet. TDK's limit on alternating voltage is from the mean to the crest (drawing on page 13 of the sheet): 150 V against our 119 to 126. **Price: the full-current trip test may use 95 V at most, not 100.** Done in all papers, the order files and the tests; one independent review: no copper or part change. **It found a ringing between C5, C6 and the four films C38 to C41 at 1.5 to 1.6 MHz,** the same with the old type. So: a scope across C39 on the bench, thermocouples on the films at each step, and a damper prepared but not fitted (`power-s59/DAMPER.md`; since the second look at a place that is really free, and with two capacitors in series so that one short does no harm). The bus copper carries more than we had counted. **With that, every part's heat and two errors of ours put right, board R2 is too hot at 28 A; the limit of 105 stays, and R2 is never ordered** (R3, below). Turned down: KEMET's 12 µF (149 % of its pulse rating if K1 welds), TDK B32776 (pins not shown to match).
- **The bead 104GT-2 stays:** ten are bought when spending starts. Its successor reads 1.6 °C low at 280 °C on our table, the unsafe side; never mix the two.
- **Food probe:** the GES21 has no price as Pt1000. A buyable equal is testo-sensor.shop 802410, Pt1000 class A, from EUR 66.95, with a BNC plug to add. Neither maker shows insulation from tip to wires that would hold the mains.
- **The power board is drawn once more: R3, against the heat** (`power-s59/ORDER.md` lists each change, `heat-1800/README.md` the sums). Two models that did not know of each other put the copper between R5 and Q3 at 118 and 125 °C at 28 A; our limit is 105. Ours now counts the crowding of fast currents 1.35 times, not 1.2, and has R2 at 124. **On R3 the hottest copper is 91 °C in one model and 93 in the other at 28 A, and 104.2 at most in every accepted case,** even with the new air guide giving half its gain. Nothing is measured.
  - **Chosen:** 31 solid copper bars, 1 mm thick, which JLCPCB's machine solders on both sides like any other part (ten sizes, all in stock); the return via, the sense tracks and some other vias out of the main current's way; more copper at K1 and R152; a printed air guide beside the transistors' pins, held by the clamp bar. No part moved. The bridge's loop fell from 13.2 and 12.8 to 11.8 and 11.5 nH, and the shunt's sense pair picks up less. **Kept:** 1800 W, the 105, R5, every trip level, every distance.
  - **Turned down:** straps in sleeves (as cool, but an hour of soldering by hand for each cooker, and K1 and R152 stay over 105); "0 ohm" 2512 parts (0.6 mΩ each at most); R5 at half its value (it would double every trip level for 2.5 to 7 °C); 3 oz copper (JLCPCB does not make it in four layers); moving parts.
  - **Price:** parts on both sides, a guess of $70 to 140 for the order; a guide that must not be forgotten (without it 108 °C in a 40 °C kitchen with slow fans); the bridge's own current now puts 2.6 and 2.0 nH into the lower transistors' gate loops, 1.5 and 1.4 before, so look at the gates in the first switching test; the guide's air costs the coil 1 °C (102 of 130 at its worst accepted, 124 with weak jets and every tolerance); two faults at once (hot kitchen with slow fans, and a bad contact in K1) give 112.
  - **Three fresh reviews, 2026-12-30: layout, before-power, heat. None asked for a copper change.** A third model gives 93 °C at 28 A and 104 at most in the accepted cases, with its cautious inputs. **Changed after them, copper, holes, parts and values untouched:** the revision mark and 189 names off the solder pads and the edge (the mark lay under a bar); paste under the bars 78 % of the pad, was 61; the printed guide and rail 0.4 mm looser and a tongue of the guide's lid over bar W1; each bar's solder checked by millivolts; one strip-down before mains, for the thermocouples. `power-s59/print_check.py` and `rules.py` now catch print on pads and a warning count cut off at the tool's 199.
  - **Accepted:** the earthed clamp bar 4.89 mm over the nearest mains copper, in air, against our floor of 1.3 (4.0 along a surface); the larger gate loops, to be seen at the first switching test. **Turned down:** a tinned bar in place of the three nickel ones (the only one of that thickness is as long as the pad); moving or leaving out W1.
  - **Open with JLCPCB, to be seen in the preview before paying:** its records file three bar types as hand solder and two as "for mailing only". Asked by email on 2026-12-30, no answer yet.
- **The four 4.7 nF at the transistors' gates (C55, C56, C62, C63) are ordered EMPTY** (zapote `power-stage-120v/DECISIONS.md` 95, which replaces that part of 54). Two models made apart: with them a transistor that has just switched off comes on again from 30 to 40 A, which is normal running at 28 A in the coil; without them not up to 50 A. **Given up, and said openly:** the diode's 70 V/ns is no longer shown to be kept if an edge is ever hard. The controller's direction detector and the firmware have to keep hard edges away, and neither has met hardware. All of it is calculated.
  - **So the bench gets a page of its own** (`EDGE-TEST.md`): single pulses to 40 A before more than 20 A in the coil. The pads stay as probe points. The 4.7 nF are no way back: in the model they drive both transistors of a leg to their breakdown in a hard edge.
  - **Found on the way, and cured:** in any over-current trip the 60 V diodes D6 to D9 would have broken down. They are 150 V parts now (ROHM RB058LAM150TR, same land). **Turned down:** 100 V parts (they pass their limit in the bench's own hard pulses), larger resistors, and ferrite beads (good in one model; in another the die goes past its 650 V in a trip).
  - **Left open, and said openly:** a hard edge at 170 V may not finish, and no cure is proven. The bench does not try it on the only board. So more than 20 A needs, besides the tests, the reviewer's written yes to that gap (OPEN.md R29).
- **A bench image fires the hard test pulses: `bench-edge`** (`EDGE-TEST.md` step 2; 150 host tests; reviewed twice, never run). It offers 50 V at 0, 10 and 20 A and 100 V at 0 A and refuses the rest. The first review found that a wrong coil, fitted after a good shot, could draw 648 A with every trip dead; now 275 at most, the transistors bear 495. It is no cooker's program and says so.
- **The processor now really runs at 240 MHz, and the check of the running bridge no longer waits for interrupts** (`pad_watch.h`; reviewed, never on a chip). ESP-IDF had ignored our line, so every image ran at 160. There the check needed 118 to 143 % of the 8.3 µs it has at the 60 kHz start: **a sound cooker would have locked with a fault at START.** By count it now needs 32 %. Same tolerances, one try, more short glitches seen than before. A build in which a wanted setting is lost now stops (`tools/check_sdkconfig.py`). BENCH-S57 E 1a counts failed looks on the first controller, five minutes and then eight hours.
- **Long holds with the flat sensor stay as they are: three proposals turned down.** All calculated, on two pan models.
  - **A question before a long low hold is called a dead sensor:** cures most wrong stops at 36 to 50 °C (45 of 134 become 13), little above, nothing over 70. But it goes on heating in 91 of 5,920 faulty cooks in a 35 °C kitchen that today's program ends; the worst found: a pan 5.4 mm off the glass whose ring swings between 95 and 195 °C to the 12 h end, today ended after 3.6 h. It loosens a protection, and the sprung sensor makes it needless. The owner may decide otherwise; a corrected version, up to 50 °C only, is kept.
  - **A search for a sensor that freezes in a steady hold:** finds 803 of 906 instead of 162, but ends 64 of 840 good holds in a warm kitchen; limited to 62 °C and more still 22 of 1,200, and no ring fewer goes over 220 °C.
  - **More power after a hold:** one in eight emptied or swapped pans gets more than 10 K hotter.
- **So the flat sensor does not hold 70 to 85 °C, and only the sprung sensor cures it.** Within 5 K after 4 h: 21 % of pots, 100 % with the sprung sensor (first pan model). The empty-pan guard allows about 87 W after a hold where the pots need 125 to 185. **Set the highest temperature first: a pot that was held may not get hotter.**
- **With the sprung sensor another pan is noticed** (that build only; two reviews, all calculated). Without it a cold, thin steel pan put into a running hold got the full power of the pot before it: ring up to 342 °C before the middle was warm. A reading that falls by over half its height above 25 °C within 3 s now takes the heat off, the setting climbs anew, and the pan counts as thin until it has been over 3 K short of its setting for five minutes in a row, or until START. Over 220 °C: 14 of 451 fresh swaps, 34 before; all 174 holds of 12 h kept. **Price:** a new pan is there after 268 s instead of 148; about 4 % of steaks, on thin steel, come back 2 to 4 minutes later; rarely (2 of 200) a sensor wiped cold under the same hot pot ends the cook. **Not cured:** a sensor that sticks (up to 642 °C, being studied), a thin pan whose water boils dry (26 of 101 over 280 °C, as before; see the boil-dry entry below).
- **A sprung sensor held down by burnt sugar: no software, an instruction and a test.** Eight variants found next to nothing sooner: the ring passes 220 °C in 6 to 16 s, before the reading can tell, and they cost good steaks. "Press the sensor cap after wiping. It must spring back." The rig gets test 7b, which waits for the owner's yes. **Turned down:** silicone over the bare chamfer (pans rub it, a scraper lifts it, and it would help only in a narrow band of strengths) and a floor of 300 W between 95 and 118 °C (it loosens a guard). **Over 100 °C stays locked:** 13 of 99 swapped pans pass 280 °C there with a sound sensor.
- **With the sprung sensor a pan that boils dry gets less heat before the last water is gone: merged with the owner's yes, 2026-12-30** (that build only; `pan_boil_budget.h`; one study, one review by somebody else; all calculated on two pan models). While water is left the middle stays at 100 °C; the ring passes 220 °C 4 to 6 s after the last of it, before the reading moves. So the program counts the heat since the boil: from 65 % of what boils everything away 600 W at most, falling to 230.
  - **Gain,** over 280 °C, both models together, boiling at 100 °C: 29 to 1 of 800 pans that dry evenly, 664 to 180 of 1,600 that dry from the ring or the outside. At 2250 m: 134 to 5 and 858 to 333.
  - **Accepted by the owner: a stopped or drifting pan sensor may be noticed later.** 1,375 of 4,571 such cooks still heat after 20 minutes, 1,352 before; the 24 that only the new program lets go on reach 218 °C at most. The bead's alarm may not come in the cooler pan. The 4 h limit is the last net.
  - **Price:** boiling down to a fifth takes 1.25 to 1.5 times as long, and some pots are not there after 4 h. Set over about 103 °C at 2250 m, where water boils at 92.5, more pots of water end at the 45 minute limit (58 to 72 of the review's boil-downs).
  - **From the review:** water from a kettle does not show in the reading, so the panel says LOW HEAT: SEE WATER, and a turn up of the setting gives the heat back; START at the boil keeps what is known of the pan. Price: a nearly dry pan turned up passes 280 °C in 5 of 800 cooks (2 without this, 45 before).
  - **A dead power reading is now looked for from 205 W up in this build,** was 300: held at 230 W a pot could go on for 130 minutes with a dead one, now 1 s. The pan that takes least draws 113 W, "none" is 50.
  - **Turned down for now:** a later start of the limit for big pots. It gives back nearly all the time, but 121 instead of 68 of 800 unevenly drying pots pass 280 °C. First see how a real pot dries.
  - **Not cured:** thin pans that dry unevenly, and liquid in a very hot thin pan. The coil's own resistance may show both; it has to be measured (H40 d).
- **The knob is paused (owner).** Its design may still change; the metal dome samples are in Austin and the owner is not. The case keeps its place on the right free; board, firmware and sensor do not wait for it. **The first sensor tests are built in Mexico City** (owner), where the printer is.
- **"Is anybody there?" is answered by one click of the knob, then BACK, and by nothing else** (first build: 10 minutes before the 4 hours without a timer are over; locked range: after 30 minutes over 230 °C). Before, any touch put the 4 hours off, so a wet button or a nudged knob could keep the heat on for ever. Two clicks of BACK were tried: a wet BACK still kept the heat on for 24 h in 3 and 6 of 40 runs, and half of the slow people were not understood. With the knob: 0 of 160, and all were. **Price:** who only stirs or turns the knob is asked too, and a stock left alone without a timer goes cold after 4 hours. **It is no protection:** a knob that keeps moving by itself beside a wet BACK can still answer (OPEN.md R28).
- **Fans:** quiet from switch-on to the first START (40 dBA at the ear by rule, was 65), steady at low heat, faster over a hot pan. **Parity in noise is not claimed:** at a full boil and from 180 °C on ours is louder. A quieter table is written and off until the air in the box is measured. **Turned down:** a thermostat that opens later at the coil: it would loosen a protection.
- **A slow fan now lowers the current,** to 26.5 A in the coil. The fans keep the order they had before, or a failing fan would hide itself. On R2 that figure was too high; on R3 it is a reserve, needed only if the air guide is missing (H35).
- **Cooking functions added:** steps out of the memories, a limit on the wall current, time counted up. **A hotter or faster step always waits for START;** not answered for 10 minutes it keeps warm, and never hotter than the step before. A step that is not reached in 45 minutes ends the cook. **Turned down:** learned pans, a history and names (much to go wrong for little), and hotter steps that go on by themselves.
- **Over 100 °C stays locked.** Its top is 240 °C for now, not 250: in the model 5 % of holds at 240 are more than 3 °C off, 43 % at 250. The price of its quieter holds: an empty 1 mm pan may stay up to 105 °C under its setting, and three of its test limits are wider (30 % of 6 kg pots may stop at 650 W, was 20; the lowest cook 3 K under, was 2; 42 of 48 thin empty pans arrive, was 44). **Before it is ever unlocked:** wall current and bus voltage dead together let a stuck stage run on, up to 417 °C in the model; both signals must be measured on the first cooker.
- **What a Control Freak really does** is corrected in `PARITY.md`, from its own books: its probe control stops at 200 °C, its Home model runs programs of steps, it takes pans from 14 cm.

## Decisions, 2026-12-29

**The knob is on the right, and the insides come before the case** (owner: "Redesigns are better. Knob should be right handed. Let's keep focusing on internals for now"). Now in H7, and `layout.py` checks it. The insides already have the knob at the front right. Of the three rimless forms only Half had it on the left, over the heatsink and its fan. Mirrored it would be about 60 mm wider (a rough sum), because the coil cannot move over the heatsink: so Half gets its plain strip across the front, with the knob at the right, when the case is taken up again.

**Every coil temperature written here before today was worked out with a wrong formula** (found by an independent review; calculated, nothing built). The formula for air jets had lost a factor of one half, so the jets were taken as twice as good as they are. It came from an older study of ours and is as old as the jet plate. The sum also left out air that cools the turns' sides and the winding's top, and heat from the pan through the glass. My first correction counted half the wire twice; the reviewer found that too. Figures in older entries below are left as they were written; do not use them.

- **By the corrected sum:** the coil as expected runs at 91 °C at 28 A, the worst one we accept at 101 at the 29.4 A trip, of 130, over water at 100 °C. With jets 40 % weaker 116; with every tolerance and a bare patch too, 123.
- **If half of the cooling by the turns' sides and top is missing as well, 144.** Only the coil sensor's stop covers that, and that sensor sits between the two sections, cooler than the inner turns. So **the stop starts at 105 °C and is then set from the difference measured on the real coil:** `bringup.py` asks for both readings at each step, keeps 10 °C more for cooling that gets weaker later, and never allows over 115.
- **How sure:** two published formulas are compared at every run and the lower one is taken; both are meant for jets more than twice as fast as ours. A thermocouple settles it (OPEN.md H24).
- **The jet plate is redrawn: 133 holes of 2.2 mm,** 74 of them under the inner section, which makes half the heat and had 47 of 112. In the worst case above, 144, the old plate gives 157. More holes in the same space would look better, but outside what either formula was measured for.
- **The coil's former gets a web, 1.5 mm thick, that closes the ring between the two sections.** Through it up to half the air slipped out without cooling. Without it the coil had no margin if the front vanes cost more air than planned. No extra part; new files for the former.
- **A coil is now accepted up to 105 mΩ at 40 kHz, not 115;** 96 is expected. That takes a tenth of the worst coil's heat away and costs nothing.
- **Turned down in review:** a taller opening for the coil's air, which left a printed strip 0.8 mm thin, and two less cautious guesses about air.
- **New, for the range over 100 °C:** at full current under a pan at 250 °C the air behind the coil would reach about 103 °C, and the thermostat there opens at 85 to 95. To be solved before that range is unlocked.
- Price: if the glass fails, water can stand up to 6.1 mm deep on the plate at full fan speed, not 5.3; the winding starts 6.0 above it. It is live either way: switch off.

**What the insides need from any case is now a number** (`enclosure/case_air.py`): all four together, clear, 100 cm² in, and out 60 for the board, 35 for the heatsink, 20 for the coil. **The rimless forms' ways out are big enough for the board; their 77 to 85 cm² in are just at the limit,** so ask for 100 when they are drawn on: at 80 the board has 4.0 °C to spare and the coil's air 0.1 to our own limit. Of the warm air 45 % may come round again. Not covered: the way the air really takes inside a new case, and drops drawn in from below.

## Decisions, 2026-12-28

**The drilled glass and the sprung sensor are being worked out in full on the computer** (the owner's choice, 2026-12-28). Three designs compete against one specification; glass, circuit and firmware are studied beside them. First results, on a model, nothing measured:

- **An ordinary drilled or water-jet hole does not survive a pan dropped from 150 mm:** about 133 MPa at the hole with 1.8 kg, where such edges break at 43 to 64. A hole ground fine (600 grit, chamfered) breaks at perhaps 131: 10 to 100 % of such drops still break it. The figure of 110 MPa used before was the glass's, not a cut edge's. Heat and cold water are not the risk. 18 mm stays; no other size is stronger. **So a broken top must be safe, and the edge finish is now the first thing asked of the shop** (`SEND/6-glass`).
- **The coil's live centre lead now runs under the winding,** not over it: 3.9 mm are free under the mica to a plastic comb. By the model a 500 N hand uses 1.1 of it and a 1.8 kg pan dropped 150 mm up to 3.5. Drawn, not built (`OPEN.md` H28).

- **The low-voltage side's earth hung on one 0603 part (R38), a thin track and five small vias. s59 R2 has 8 mm of copper instead; two wires from the controller to the earth stud carry the controller's side** (`studies/earth-link/REPORT.md`, `bench-cooker/README.md`; calculated, reviewed once, not measured; the review corrected the meter test and the sum for a coil lead touching earth). A signal wire that a live lead touches is not cured by this: for the reviewer (`OPEN.md` R16).
- **No crack-detecting line on the glass:** stopping the bridge takes away the current that would trip the GFCI, and the line would stand nearer to the live coil than the 8 mm rule allows.
- **The sensor may be slower but must be more exact:** 2 s wanted, 3 allowed; 1 °C wanted, 2 allowed between pans at 250 °C. The controller of record reads it without a change.

**The sprung sensor of choice: a thin titanium cap on a silicone ring** (an independent judge put three designs through one model; now in the box as S1, `pan-sensor/`, reviewed twice, all calculated; **buy only what the 1000 h oven test at 260 °C of its silicone needs: that test decides the design**). It scored 67 of 100; the ceramic disc on a post, C1 repaired, 65 and the fallback; a ceramic disc in a silicone hat, 62. What decided: when a pan lands on a crumb the cap dents, where the ceramics crack and let the pan reach the 24 V circuit.

- About 1.4 °C between pans at 250 °C with bad luck, 1.1 to 1.7 s. One check on a hot plate near 250 °C is needed besides 0 and 100.
- **It turns to the ceramic post if** the silicone fails 1000 h at 260 °C, its rating, or a reviewer refuses a loose metal part that people can touch.
- C1 as drawn reads about 2 to 2.5 °C low on rough iron, not 1.6: its sum left out part of the heat it loses, and its leads.

**The owner's own knob replaces the drawn stand-in** (2026-12-28; calculated, not reviewed, never tried on the cooker's sensor). About 56 mm across, held by ten magnets in it and ten in a printed ring under a flat top; foam deck and Keeper A5, not the full rotor, which failed in print about five times. The sensor tab goes 1.65 mm lower: where it is now, that knob lifted 3 mm mostly still reads as on. Decided: one real STOP button stays for good; START, arming and clearing faults stay on buttons until the knob's tests pass and the owner agrees; the cooker is to learn the knob's magnet, as a fridge magnet can pass for it now; the cap must not come off when the knob is pulled. Missing: the 10 x 5 mm magnet magnetised across its diameter (C28). Not drawn into the box yet: it waits for the case.

**The coil's live centre lead now runs under the winding** (drawn, calculated, two rounds of independent review; nothing built). Under the mica 3.9 mm are free, where the live lead had 0.5. It lies in one solid PTFE tube, etched outside so that silicone holds, bedded before winding. The first review found that leaked water stands round it, so the woven sleeve went. A lead broken at the slot means a new coil (`coil/BUILD.md`, `OPEN.md` H28, R11).

**Controller input J9 goes to a second chip (Pt1000) in the sensor's tip, not to the food probe,** before any setting above 100 °C. It catches a poor joint, a leak and drift, which make the pan read 20 to 50 °C too cold without an alarm. The food probe gets a small module of its own, about $15. The firmware must read the chip first.

**Three concepts for the case were drawn on 2026-12-28** (all glass; framed glass; sloped metal control bar), each round the same boards, coil and sensor. None is much smaller than 367 x 399 x 122: boards, fans and coil set the size. The framed glass is recommended (364 x 397 x 119, glass 328 x 269); **the owner chooses.** Stainless steel round the coil is out (44 W in a rim, 281 W in a closed frame without a pan); aluminium takes about 3. A knob on top must have a metal skin: plastic reaches 76 to 88 °C beside a black pan at 250.

**After a lost-contact alarm the cooker can be used again** (sprung sensor only, still locked). Putting the pan back made its reading jump, and the runaway check took that for a runaway. The check now waits briefly after lost contact, and stops if the rise goes on. Two reviews: the first found that the change also acted in the first build's software, where cooks with a stuck power stage ran 2 to 13 s longer; now it is compiled out there, and 560 of 560 cooks are identical. Host tests 102 of 102, both images build. **Its price, two faults at once, is written in PARITY.md Q5; the owner accepted it on 2026-12-28.** That does not unlock the range.

**The control software for the later pan sensor went one round further** (model only; the range above 100 °C stays locked). Decided:

- **It was merged although two rare cases got worse,** because it is better in more and larger ones, and nothing above 100 °C can be switched on. Every number, better and worse, is in PARITY.md Q5, with the one case to solve before unlocking.
- **An empty 1 mm steel pan no longer reaches 250 °C:** its hottest ring would pass 280. Accepted.
- **After 45 minutes without arriving the screen says TARGET NOT REACHED.** It said THERMAL RUNAWAY, which is nearly always wrong there. The fault and the power cut are unchanged, and the log and `diag status` keep the old name; this holds for the first cooker too.
- The independent review found one change that had leaked into the first cooker (contact retried twice as soon below 0 °C). Fixed: 3,000 random runs, half of them cold, give the same output as before, bit for bit; without the fix 50 differ. Four planted faults that no test noticed now have one.
- Turned down: 60 % power for 15 s after a lost contact. It cures the food-probe case, but the pan then recovers too slowly and "must touch" comes wrongly more often.

**Coil and glass sensor together: studied, and it does not replace the sprung sensor** (`studies/coil-glass-fusion/REPORT.md`; the owner's idea, agreed to on 2026-12-28; model only, not reviewed). In 400 fresh cooks the coil's resistance and inductance changed the error by less than 1 °C, with two unrelated estimators. Holding 150 to 250 °C, 90 % of the time within 17.5 °C, and it does not know when it is wrong. Why: heat moves the coil's reading by about 0.04 % per °C on stainless, while a 0.5 mm gap looks like 30 °C or more. The earlier figure of 17 °C for 1 % was hopeful; it is about 25.

**Infrared through solid glass: now the second choice, if no shop will drill the glass** or the drilled glass fails its test (`studies/infrared-under-glass/REPORT.md`; model and published sources, not reviewed). It does not replace the sprung sensor. The study before this one had left out the 3 to 5 µm band.

- **Three parts: one infrared sensor on the pan, one ordinary one on the glass, and an infrared LED to see how shiny the pan is.** Holding 150 to 250 °C: half of the time within 1.7 °C, 90 % within 5.0; the flat sensor 7.0 and 18.6. Most of that comes from the sensor on the glass alone (3.0 and 7.6), a part of $7 to 30.
- **Where it is still poor:** cold food in a hot pan makes it 10 to 30 °C wrong, mostly too cold, which asks for more heat. A lens that lost a tenth of its light: 11 °C, and it does not know. Overshoot 6 to 32 °C in the 90 % cook.
- **The best evidence that it can work, and its limit:** Miele sells it under solid glass, for 140 to 230 °C only, and its manual says not for deep frying or boiling.
- The pan's sensor chip (Melexis MLX90617) has no shop or price that we found. Nobody was asked.
- **No safety limit may rest on it.** The first test needs no cooker (`OPEN.md` H27).

- **What it did find: a heated sensor under the glass (no heat flow through it).** Half of the time within 1.9 °C and 90 % within 6.4 at 150 to 250 °C, with no hole. But it lags 30 to 160 s, and a plain loop on it overshot by 34 °C. **It was the second choice for a day; see infrared, next.**
- **The coil may still serve as an extra alarm that can only cut power.** To be measured on the first build (`OPEN.md` H26).
- **One fixed correction to the flat sensor** cut its usual error at 60 to 95 °C from 6.0 to 1.6 °C in the model. Not put in: the factor must come from a thermocouple, it makes the pan hotter than now, and the guard's sag at 60 to 90 °C is the larger fault.
- The report warns that the board's own power figure reads low near 60 kHz. Looked at: the empty-pan guard takes the higher of that and the wall sensor's, and a missing wall sensor stops the cooker in about 100 ms. So it is no hole in the guard; compare the two on the bench.

## Decisions, 2026-12-27

All figures are from the two pan models. Nothing here is built or measured.

**Empty-pan guard, third and fourth review: fit as an extra layer only, watched every second** (OPEN.md R13). **False in what stood here before:**
- **The models were wrong, and that was our fault.** Water that had boiled never cooled in either of them. So "a long boil runs down, still at the boil" was false: 1.5 kg stays at 98 °C or more for about 8 minutes, then falls to 70 to 89 °C.
- It hid a fault in the guard. Once its pot had cooled it started over by itself, with a new allowance, again and again: a pot left alone boiled dry, 457 °C; a pot kept warm and boiled again, 457; one emptied in a pause, 1010.
- "Every corner, 0.2 kg" was given as 417 °C. On the corrected models that version gives 593 (29 of 288); now 607 (14 of 288).
- A pan boiled dry in the first model rose from 173 to 206 °C at worst, still under 220. The guard now believes in more water when it has seen more: that is where the power below comes from.

**What changed in the guard:** the steam counted stays counted through a restart within a cook, and through a START until the reading has been under 40 °C; once the heat is cut, only a START ends that; with no known water left, 300 W at most; a lifted pan in a pause ends the cook, judged by the stage or the wall, whichever shows less; one odd reading is no sign of a pan; water is estimated higher, but only from heat the pan still holds. The display says LOW HEAT: SEE WATER, with a beep.
**What it gives, on the corrected models, this version against the last:**
- Good cooks of 1.5 kg or more that lose full power before the boil: 0 of 640, 0 of 3200 with other noise (63). That was the complaint.
- The review's five wide groups in full, 13 774 cooks: none over 220 °C (10). The other twenty in full, 43 232 cooks: 476, all but 4 where something the guard assumes was made wrong on purpose; those 4 with 0.1 to 0.2 kg, worst 617 °C. The last version was run on every tenth only: 47 there, 48 now. The attacks that had found faults before, 6678 cooks: none over 220 °C (115). Random cooks inside the rules, 2100: none, worst 173 °C.
- Still hot: 0.1 to 0.6 kg in random cooks, 5 of 600, worst 447 °C; 1 kg of frozen food into 0.3 to 0.5 kg, 7 of 440, 532 °C (22, 818); a pan emptied under heat, 518 of 4200, 1061 °C (846, 1088), 34 of them new; and all that R13 lists.

**The price:** 3 kg gets about a tenth less heat in the half hour after the boil; a pot kept hot for hours after the guard cut the heat may end in fault 6, as if the sensor were bad (35 of 760); START on a hot pot gives hardly any heat until it has cooled; a second, cold pot on the warm glass boils in only 18 of 40 cooks, with the message in all the others; with the sensor off the glass over a full pot the cook mostly no longer ends by itself (1 of 16, was 9), at low power.
**Tests:** every recorded worst value and list of misses was made anew on the corrected models, so some went up: they are in `firmware/test/dry_known.h`. Forty-two planted faults, one at a time: 41 are found by a test, some only after new tests were written for them; the other only delays the message by a tenth of a second.
Turned down: starting over by itself after the pot cooled (that was the fault); redoing the start after the first second (full power came later); taking out the rule for a steady climb, as the reviewer advised (37 of 3200 good cooks would lose power before the boil, against 0; each of its protections has a test instead); a button "there is water, go on", which would be a relaxation and the owner's to decide.
Looked at, not built: the coil's own resistance as a second sign of a dry pan. The firmware already works it out, and it should rise by 4 to 12 % from 100 to 220 °C. Log it on the first cooks, then decide.

**The reviewer's recheck of those fixes found four more things, all put right.** The second pot above got no power and mostly no reason why: a cold pot was recognised only in the first second (it boiled in 16 of 224 and 0 of 224). A pan of low resistance, held warm at 30 to 45 W, could be taken for a lifted one (2 of 176 good cooks): under 100 W asked for, no power drawn is now no sign. One odd reading under 40 °C no longer wipes the count. A comment was wrong.

**Third round: fit to commit, nothing less safe inside the rules** (1200 random cooks with the same peaks). Outside them two of these fixes give some protection back: a sensor that cools makes the guard forget a nearly dry pan (79 of 141 such cooks pass 220 °C; 28 in the round before, 78 before all this), and a swap for an empty pan under 100 W is missed more often (16 of 98, was 7). The reviewer had a small fix for each, put in as a change of its own (the commit after 0c7321eac): what looks like a new cold pot is now asked again whether it is a load, and when nothing is drawn while under 100 W is asked for, the guard starts over with what is left. That gives 30 of 141 and 7 of 98, no good cook stopped by mistake (352 held warm), and none cut before the boil (1280).

**Fourth round: fit to commit, and 0c7321eac should not be used without it.** In that commit a pot kept warm down to under 0.15 kg, then STOP and START, passed 220 °C in 11 of 405 cooks, 684 °C at worst; with the two fixes in none of 405, 210 at most. Still open: a pot kept warm and then set to boil mostly never boils, and mostly without a message (57 of 62 after 90 minutes). The rules forbid it, but the display should say why. **It does now** (the commit after): LOW HEAT: SEE WATER also comes when the guard has kept the power at 300 W or less for 11 minutes and the pan reads 5 °C under its setting. In 40 cooks kept warm for an hour and then set to 100, none stays silent; in 3200 good cooks it never comes. Heating is unchanged. 

**Found on the way: with the guard, the first cooker does not hold 60 to 90 °C.** Two and a half hours, 1.5 and 3 kg of water, 20 cooks a row (`firmware/test/dry_pan_study/low_hold.c`); how far the reading then sits under the setting, on average after the first hour:

| Setting | 50 °C | 60 | 70 | 80 | 90 |
|---|---|---|---|---|---|
| under, °C | 0 | 2 to 7 | 9 to 16 | 17 to 29 | 25 to 41 |

**Why** (traced): a pause of over 10 s after the setting is reached makes the guard forget the load; above a reading of about 66 °C all later heat then counts as steam, so the least water it knows of runs out in half an hour to two hours; after that the thinnest empty pan it can think of allows about 88 W. This fails to the cold side: no pan gets hotter by it. The sag of the food probe at 85 °C, known since 2026-12-24, may well be the same fault.

**A partial cure was written, tested and left out.** With it 60 °C mostly holds (0.3 and 3.9 °C under), but 70 is still 3 to 12 under, 80 is 10 to 21 and 90 is 19 to 31. In 44 135 paired cooks inside what the guard assumes, none newly passed 220 °C; with a sensor coming loose, one went from 109 to 271 °C. That is a small loss of safety for a small gain, in a guard that is only the first cooker's; to accept it would be the owner's decision. Simply never forgetting the load would be far worse: 680 of 1920 cooks over 220 °C, not 14. The cure is the sprung sensor. The patch is kept outside the repository, unreviewed (`~/.local/share/temper/gaps/lowhold`).

**Spill protection: the fifth version is now the drawing of record** (below, and `enclosure/README.md`, "Spills"). The fourth was drawn and reviewed and never merged: the fan's vanes leaned the wrong way, the water test could not be done in its order, the foam had only 1.35 mm to lie on, and `wet.py` missed 8 of 13 new faults. The fifth put these right and was reviewed in turn. **It is released for quotes and, in stages, for the unpowered water test only:** first the vane sample, then the glued and gauged ring of walls, then the deck. It is not released for power, and nothing of it has been wet.

**Steadier holding at 150 to 250 °C: a patch was tried and turned down.** At 230 °C the pan's middle strayed 2.6 °C instead of 4.2 (rms, model). But an independent review found that it makes hot pans worse: with the reading frozen at 250 °C the middle passed 280 °C in 143 of 1575 cooks instead of 101 of 1583, and an empty pan's ring more often from 240 °C up. It also showed a hole in what we had: **if the sensor's contact fades to nothing over 10 minutes at 230 °C, the middle passes 280 °C in 546 of 860 cooks.**

**That hole is mostly closed now, in the model: the rim bead watches the sensor** (`pan_bead_check.h`). On cooks its author never saw: 441 of 693 before, 0 now; at 250 °C 542 of 642, now 9. A reviewer looked twice. The first version made some cooks hotter than before and could be fooled by changing the setting; both are put right but for a few cases, at most 4 °C hotter (7 of 730), 6 of 340 with a bead that drifts, and one ring 28 °C hotter. **Merged because the software for settings over 100 °C stays locked;** what must happen first is in PARITY.md Q5. Its new fault, PAN MUST TOUCH SENSOR, is last in the list: the fault log in flash keeps numbers, and in the middle it would have renamed old entries. Steadier holding is no nearer: the one change that helped made more fading pans too hot. The sensor has to be measured first.

**Spill protection, fifth version** (`enclosure/README.md`, "Spills"). A fourth review found the fourth version better, and still not to be made: all six of its points held up. **A fifth review accepted this version as the drawing of record;** its last points are in: a fair limit for the vane sample (against printed louvres), a wetted coil is replaced and not dried, the rear left corner's top filled so that the foam lies on 2.25 mm there and not 0.98, and nine more faults that `wet.py` had missed.
- **Joint between top and walls:** closed-cell silicone foam all round, in a step milled into the deck's underside. New: the walls' tops are 2 mm wider to the inside, so that foam and deck lie on 2.2 and 2.1 mm of wall, not 1.35 and 1.0. The glued ring of walls is gauged before the deck is milled.
- **Mains inlet:** at 2 degrees of tilt 0.2 ml of half a litre comes over the rail there, was 39 in the third version; at 3 degrees 12, was 184. One deep trough takes it to the rear left corner, and its apron now joins the rail's hem round that corner.
- **Right fan:** the upright vanes leaned the wrong way and stopped no more than louvres: 36 % of 50 µm drops came through. Turned round, 8 %, and 2 % of 100 µm. Fog still comes in, and so can a hard splash from the side. **A printed sample is sprayed and blown through before the wall is ordered.**
- **Relay K1:** the air sum had let air out where there is no grille. Put right, K1 passed its limit in the worst row, 107 °C of 105. A printed strip under the board's rear edge now sends more air past it: 104.
- **Water test** in an order that can be done: failed glass, then the finished top with a test pane that is cut out again, salt last; then the good coil and the final glass, with plain water only.
- **`wet.py`** floods cuts through the files, 1 mm apart, instead of looking only where a fault is expected; it finds all eight that it missed, ten more of our own, and the nine that the fifth review slipped past it. What it still cannot see is listed in `enclosure/README.md`, "Not verified".

**Price, fifth against fourth:** the coil stays at 96 °C, 121 with weak jets, was 122, of 130; 124 with tolerances, was 125. The board's figures given here then were wrong (`heat-1800/README.md`). **What the vanes cost in air is a guess, 2 heads;** the first limit goes at 3.2. Two more prints, two test panes, about $40 to 110. The box is no bigger and no limit was changed. Use only the files now in `SEND/`.

**Glass with a hole: a likely source.** One Day Glass (US) says it sells black NeoCeram for cooktops and that it drills NeoCeram (`SEND/6-glass/ORDER.md`). Not asked yet. Ask before buying the Vollrath top: one solid piece from them could take its place, and both sensors would then fit the same opening.

**Water under the glass: a detector was designed and is left out of the first cooker.** The first version cut the heat within 15 ms, and so took away the very current a GFCI trips on: the cooker would have stayed live. The third also cuts the mains, but needs about 55 lines of parts, most without a price, and a relay that comes to 54 to 76 °C where its maker allows 60. Nobody has reviewed the third. It is kept as a study: `studies/water-detector`. We found no certified hob that detects water. **So the rule stays:** a GFCI at the wall, somebody watching, and unplug at the wall if water gets in. What was learnt about the GFCI is in R14.

## Decisions, 2026-12-26

**Spill protection redrawn** (`enclosure/README.md`, "Spills"; `enclosure/spill.py`). Looking for the known weak spot, 0.8 mm to spare at the coil's air inlet, turned up three more: the buttons stood in open holes over the panel board, the joint
between top and walls lay bare under the overflow, and one drain could not keep water from the inlet when the box leaned 1 degree to the left. Now: one silicone sheet over the buttons, a rail that hangs over the joint, a second drain, a sill 1.2 mm
higher, and a low piece of rail where the left wall has no grille. The box is no bigger. **Price: the coil is 2 °C warmer, 100 of 130.** All worked out, never wetted, and not looked at by anyone else yet.
Turned down: a deeper overhang (a bigger box), a gasket in the wall's top (1.2 mm of wall over the coil's outlets), a printed film over the buttons (too stiff over so small a gap).
Not done: a sensor for water inside or a cracked glass; a real IPX3 test.

**Spill protection redrawn again, after an outside review found four gaps in it** (`enclosure/README.md`, "Spills"). All four held up. **Two claims of the first redraw were wrong.** That a spill leaves over plain wall: the check had a 3 mm rail on the right, the printer's files 7, so about 23 ml of half a
litre ran over above the mains inlet, and 1.7 ml over the front fans. That two drains are enough: their flow had never been worked out, and with 7 mm tubes the tray runs over at 1 degree. And water on the coil's plate could run off its rear edge onto the board. Now:
- **Rail:** 7 mm all round, six openings down to the deck over plain wall, a gutter and a ridge over the inlet, half-lapped joints. CAD, `spill.py` and `wet.py` take its height from one function, `rail_top()` in `dims.py`.
- **Plate under the coil:** a dam all round, with a sill and foam at the rear. **Drains:** three printed pipes of known bore instead of two tubes without one. **Tray fasteners:** closed nuts on washers. **Buttons:** 1.25 mm of play for 0.05.
- **Coil: 95 °C, 121 with weak jets, of 130.** The old figures, 100 and 129, left out the air lost through the drain tubes; with it they were about 103 and 133. A larger air inlet and jet holes of 2.6 mm for 3.0 won it back. The worst case with tolerances, 123, now has its own limit of 127.
- **Water tests:** one with the box closed and the glass failed; salt only with the electrics out; dry for a day no longer counts as fit to power.

The box is no bigger and no limit was lowered. Price: four more prints, three of them pipes that must hold water; nineteen others, the base, lining, shield and jet plate changed; up to 1 °C more at relay K1. Holds, on paper, to 1.4 degrees of tilt and a pour in 4 s; **at 2 degrees it does not.**
Turned down: only widening the old overflow (still over the inlet); a hood over the inlet (deeper box, in the way of the plug); relying on the jet holes to drain the plate (water can hang in them); an edge joint of glue alone at the rear (the top could not come off).
Open: how high water stands at an edge before it runs; a leaking drain pipe, which would wet the power board's low-voltage edge or the controller; everything wet is untested.
Checked by running the outside reviewer's own simulator on the new rail: it finds the old fault (20 ml above the inlet, 1.7 over the front) and none at 1 degree now, and 33 ml above the inlet at 2 degrees. Nobody else has reviewed this second version.

**Spill protection, third version, after a fresh reviewer checked the second** (`enclosure/README.md`, "Spills"). **These claims of the second version were false:**
- "Water leaves through the jet holes into the tray." At full fan speed the air under the plate holds 5.5 mm of water up. It stands round the live coil, 168 ml with the box level, and left by the coil's two outlets down the outside, without touching earth.
- "If it stands 1.7 mm deep" it leaves there: the outlets' lip was at 3.1.
- "2.5 mm under the sill, 0.8 with a drain blocked" took water to run off at the drains' rims with no height at all. With 2 mm standing there 0.6 was left, with 3 mm it was over.
- "A ridge leads drips past the inlet": it had no lip and passed 0.33 mm over the flange. Sealing the flange would have glued the top on.
- The water tests could not be done as written, and "pull the plug" did not say where: the cooker's own socket may be wet and live.
- "`wet.py` measures the finished parts": it measured the model in memory. Three makers' files swapped for plain blocks passed both checks. None of the reviewer's ten planted faults was looked for.
- One jet hole lay 7.6 mm from the live post J5, and a 350 mm cable crossed a solid wall.

What changed:
- **Earthed way out:** both outlet floors slope outwards from 1.7 mm, with an earthed strip of 0.25 mm stainless across each, one lead each. The coil's field puts 0.3 W in the rear one. **A GFCI at the wall socket is now required** (K11). **Nobody knows whether it trips on this current:** `OPEN.md` R14.
- **Live posts:** a printed fence round each, a silicone pad under each block, no jet hole over them. Wet surfaces: `OPEN.md` R15.
- **Jet plate:** 112 holes, all moved. Coil 95 °C, 120 with weak jets, 123 with tolerances, 126 over a post, of 130.
- **Inlet:** 2 mm lower, under a lipped channel that ends 5.6 mm past its flange. The box is no bigger.
- **Tray:** 3.7 mm under the sill, 2.0 with a drain blocked; with 2 mm standing at the drains 1.8 and 0.7; with 3 mm 0.9 and nothing. It was won by sills 1.2 mm higher. The skirt's slot over the cover's corner is gone; the drain pipes' walls are 1.3 all the way (0.7 near the end before).
- **Checks:** `wet.py` reads the makers' STEP and DXF files. `box.py --check` opens and measures every STEP and STL and compares SEND/ byte for byte. The reviewer's ten faults, the three swaps and ten more are planted in files at every `check.sh`; each is found.
- **Limits** are in a table with the reviewer's own sums beside ours; **what may be claimed** stands above it.

Turned down: drain pipes hanging from the plate (rising air keeps a dry pipe from starting; our sum agrees); brass strips (4 W); leaving the jet grid where it was without the holes over the posts (up to 126 °C with weak jets and tolerances); a type B device as the rule (the reviewer's to say).
Open: R14, R15, the insulation test's voltage and pass value (H15), and a flaw older than all this: the cooling sum gives one mean for the whole winding, and its inner section runs roughly 9 °C hotter, about 135 with weak jets (H24). Nothing has been wet. Nobody else has reviewed this third version.

**Empty-pan guard: reviewed by someone else, verdict "not fit to rely on"** (OPEN.md R13). It may run as an extra layer on a first cooker that is watched all the time, with 1.5 kg or more of cold tap water. Wrong before: R13 claimed 0.1 kg
of water was covered, and the tests hardly ever boiled a pan dry. Fixed on the models: frozen food (up to 42 of 54 cooks too hot, now none); a pan swapped within 10 s of STOP (29 of 54, now none); 3 mm pans (12 of 360, now none); 0.2 kg boiled
dry (93 of 360, now 7); a sensor that reads too low (171 of 384, now 17, by stopping with fault 6 when the reading levels off under 75 °C). **Still not covered:** 0.1 kg, oil, ladling out, hot starts, a sensor off the glass in a warm box.
**The price:** full power up to 30 s later at the slowest; START after STOP on a boiling pot now gives about 250 W, not 1000; 7 of 640 cooks of 1.5 kg or more lose full power before the boil (none before). **Known-miss lists that grew:** the probe within 1 °C, 18 to 20
of 32; oil at 400 W, 14 to 16 of 30, and with the longer-preheat switch 7 to 8 stopped; ten minutes at 1800 W, 48 to 50 of 240. Kept without a test that needs it: the guard forgives a pause only if the reading was still climbing before it.
Turned down: the least load at 0.20 kg (19 of 160 cooks of 1.5 kg lose the boil) or left at 0.33 (110 of 360 small pans go too hot). **First thing to measure: the sensor's reading at a rolling boil** (H23). The changed guard has not been reviewed again.

**Empty-pan guard, reviewed a second time by someone else: still "not fit to rely on"** (OPEN.md R13). **False or missing in what stood here before:**
- The fixes above brought in a new fault: turning the heat down and up counted as more water, up to 596 °C (25 of 1584). Every test had passed.
- An older one nobody had seen: a reading that drifts by 0.3 to 1 K at the boil looked like a pot still warming, and the pan boiled dry unseen, 878 °C (188 of 1650).
- Frozen food was fixed only when it was in from the start. 1 kg put into a boiling pot: 907 °C (92 of 1960).
- "Covered" did not say that it stands on 4 mm of glass, a lag up to 200 s and heat spread from 20 mm outwards. The hanging sensor's test passed because the cook ended, not because the pan stayed cool: 62 of 80 passed 220 °C first.
- 0.2 kg boiled dry was given as 378 °C in 6 of 288; it is 417 in 8. The model never got a pan quite dry; now it does.
- Five of the reviewer's twenty planted faults went unnoticed.

What changed: a load that cools holds less heat; heat counted as steam is given back only as far as the reading rose to new heights, and not at all once 100 kJ went in and it rose no further. A small slip in the pause rule (the pause's own power for the power before it) gave back too much. In the reviewer's own sweeps all three
faults are at none now (0 of 2970, 3300, 1584, 1960; **on models in which boiled water could not cool, see 2026-12-27:** on the corrected ones this version had 0, 1, 0 and 3). The first try at this left 1 of 3300 at 688 °C, found only by the full sweep, not by a sample. Three new test groups fail on the old guard; 29 planted faults are each found; the reviewer's sweep program is kept (`firmware/test/dry_pan_sweep.c`).
**The price:** 13 of 640 cooks of 1.5 kg or more lose full power before the boil (7 before); ten minutes at 1800 W missed in 53 of 240 (50); 2 kg at the boil gets 1056 W on average in one model (1142).
Not fixed, because this sensor cannot do it: ladling out, a hanging or loose sensor, thicker glass or a slower sensor than assumed. **So the first rules are tighter** (6 kg at most, no frozen food even later, watched every second) and H23 now measures six things, not one. Nobody else has reviewed these last fixes.
Turned down: accepting only climbs that start at the highest reading (17 more of 240 miss their ten minutes; the rule chosen also lets none pass 220 °C); a lower bead limit to catch a hanging sensor (good cooks lose power at 12 K).

## Decisions, 2026-12-25

**Glass for the first cooker: the stock Vollrath 59500P5-1, undrilled.** The owner agreed to it for the prototype; it is not bought, and purchases stay on hold. One piece is enough to start, the second is a spare.
Drilled glass, and so the sprung sensor, waits until the first cooker has boiled water and its power, cooling and controls are tested: a custom quote must not hold those up. Until then H1 stays unfinished for pots that start hot, and settings stop at 100 °C.
Measure the glass before the deck is ordered: its thickness is not published.

## Decisions, 2026-12-24

All figures are calculated or from computer models. Nothing here is built or measured.

**Empty-pan guard: safety before power** (`pan_dry_guard.h`, OPEN.md R13). A review found that an empty pan could pass 650 °C, and a small amount of water boiled dry 890 °C, before the flat sensor
noticed. Now every cook starts as if the pan were empty, and full power comes once the reading shows a load. In the cases it covers the hottest ring stays under 220 °C on two models.
Covered cases that still miss it, and what it cannot see (water ladled out while heating: up to 1116 °C; a sensor off the glass: 1210 °C), are listed in R13 and in the tests.
**The price: requirement H1 is not met for a pot that starts over about 45 °C.** It gets about 100 W, because 90 °C water and the last 0.1 kg at the boil read the same. No number in
`REQUIREMENTS.md` was changed. The way out is the sprung sensor. Turned down: judging the pan by its rise after a pause, which freed no pot; more power for hot pots, which lets the last water boil dry unseen.
**One existing test limit was loosened for it:** 2 to 4 kg of oil at 400 W now misses its setting in 14 of 30 cooks (2 before). With the longer-preheat switch on, 7 of 30 (23 %) are stopped, where at most 20 % was allowed. The probe's hold at 85 °C went from within 1 °C to a listed sag of up to 16 °C.

**Two fans, watched more closely.** Both run by the coil and wall current, at full speed from 28 A or 15 A. A fan under 80 % of the speed ordered for 5.5 s stops the cooker, and an old reading counts for 2.5 s at most.
The speed ordered is judged as a ramp, so spinning up is no fault. A reading over 12600 rpm is taken for noise. Mains hum on an open speed lead reads as 3600 rpm and could pass at low speed: unplug each fan at three powers (OPEN.md H4).

**s59 has wider copper round relay K1, fuse F1 and resistor R152,** and was reviewed again. The review found no wrong connection. Corrected from it: mains copper moved off the 8 mm limit to the low-voltage pins and away
from hole H11; areas of equal priority now have an order, so the tank copper is back as first reviewed. **Those last corrections had design-rule checks and a comparison with the older board, not a second reviewer.**

**Board heat: 90 °C at full power, 103 at most in a 40 °C kitchen with slow fans, of our 105.** The first claim, "under 105", left out idling in a hot kitchen and trusted the air too much. The model now has a finer grid, less cooling below the
board, radiation, and the fuse clips' heat. **If half the calculated air reaches K1 it is 110 °C:** over our limit, under the laminate's 130. That row has its own limit of 115 in `layout.py`; the 105 stays for all others. K1's contact
(5 mΩ) and the clips' heat (0.5 W) are guesses. Measure: OPEN.md H22 at 24 V, then `MAINS-S57.md` part 2.

**Air scoop on the heatsink: drawn, then dropped.** It leaked through a 282 mm² hole and its gain was overstated. Wider copper does the same work without a cut heatsink. The dam only got a window for the inner rear foot's nuts.

**Wall current: corrected for its real sampling and lost samples.** An untrimmed sensor counts as 3 % off. Over 17.5 A of supply, or with raised limits, the build is refused unless the sensor was compared with a meter and drifts 1 % at most.
The electronics' own 0.65 A on the 24 V supply is accepted only up to 55 W. C72 should be a C0G part in the next revision.

**Order files are now compared with their boards.** The s59 Gerber zip had gone stale and no check saw it. `check.sh` now does it for all four boards, and proves it catches a wrong one.

**Chosen on paper, not bought:** food probe Senseca GES21, and RTV106 with a cast seal for the sprung sensor.

**Not done:** spill protection (0.8 mm to spare at the coil's air ramp when tilted by 1°), a quoted glass, and any noise measurement.

## Decisions, 2026-12-22

**Plug-in surge: no limiter, no board change** (*replaced 2026-12-23 by the soft start on s59; the figures below are the case without it, with 9 µF for C5 and C6; with 10 µF 656 A, 4.5 A²s, 39 %*). The bus has only 18.4 µF of film capacitor. Worst calculated case, plugged in at
the crest of 140 V through a very stiff source: 623 A for about 20 µs, 3.9 A²s. That is 41 % of the capacitors' pulse
rating, about 16 % of the rectifier's rating scaled to so short a pulse, 1.7 % of the 25 A fuse's melting energy, and 7 % of the
lowest estimate for the 20 A bench fuse. Ordinary outlets give about 100 A. See `inrush.txt`.

**The surge did expose a firmware fault, now fixed for plug-in.** It lifts the bus to about 290 to 390 V, which takes 2 to 4 s to bleed
down. The firmware latched an over-voltage fault at 231 V even before start-up, so up to about half of plug-ins at high line
would have stopped the cooker until it was unplugged, with the same odds next time. It now waits for the bus to settle.
**While heating, the trip is unchanged:** a plug that bounces near the line crest can still stop the cooker until it is unplugged.
COMMISSIONING step 9a now measures both.

**The firmware had the wrong sensor values for this controller, now fixed.** R8-VIA changed the coil and heatsink sensor
resistors; the firmware still had the older ones, so both sensors would have read about 23 to 35 °C high (calculated). `pins.py` compared
connections, not values, so the first version of this set missed it. `analog.py` now covers it.

**Test method: no board change.** `firmware/components/power/BENCH-S57.md` tests the assembled board with the transistors fitted, from
isolated low-current DC supplies, with no mains on the board. It does not prove the response to a real 70 to 115 A fault.

**Rectifier BR1, RV1 and the fuse clips: the factory fits them.** This reverses the same-day decision to leave them to you. A 2 mm plate on the bench heatsink
makes room for a factory-soldered BR1 (`bench-cooker/br1.txt`). The files in `power-s59/fab` include them.

**Still open:** see [OPEN.md](OPEN.md), the one list of decisions and work left. A build starts INHIBITED (no power) until calibration.

**Known limit:** the coil sensor cannot tell a cold coil from a broken wire below −3 °C at worst, on controller R2 with the program that reads it through U15 (`controller-r8via/beads.txt`).
Before, it was 8 °C, and 17 to 22 at worst. Measure it on the first controllers.
