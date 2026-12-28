# The 24 V side's earth link (OPEN.md H29)

2026-12-28. Nothing measured. [calc] = scripts here on the board files; [curve] = read by eye off a maker's curve; [guess].

**Reviewed independently, 2026-12-28. The two wires stay. Where the text below differs, this holds:**
- **Section 1, a coil lead on J5 that touches earth:** `touch.py` leaves out choke L1 and the line. With them (saturation and line guessed) 1 to 40 A, coil sensor's peak 10 to 50. The coil trip (73 A) stays silent; the shunt's (69 to 115 A) may act at 40 kHz, hardly near 60; the firmware's sometimes. 32 mA at 60 Hz flows too, so a GFCI probably trips; untested.
- **Section 2:** J4's three wires are about level with a 20 A breaker's worst case (31 500 to 33 200 A2s against 34 560), not safely above it.
- **Section 4:** the coil's and the heatsink's inputs have no clamp diode. A touch there may trip nothing. The fans' 12 V leads and T2's secondary belong on the list too.
- **Section 5:** the test supply is set to 1 V at most first. Step 6 cannot work as written, since the firmware steers by the figure in question: use an isolated probe and leave J6's wire on. The build text is in `bench-cooker/README.md`.

## Verdict

**R38 is not the only thin spot, and a bigger part on its land does not help.** Behind it lie about 75 mm of 0.4 mm track and five 0.3 mm vias. **Fix without new copper: two earth wires from the controller's 0 V to the earth stud,** one from J13, one from J15's empty contact. R38, J6 and its wire stay. **This earths every 0 V conductor. It does not earth a signal wire:** section 4.

## 1. What a touch lets through

120 V, line 0.2 to 1 ohm: 600 to 120 A solid; 12 A through 10 ohm; 1.2 A through 100.

| Protection | A2s, worst | |
|---|---|---|
| 15 A breaker | 22 500 (120 to 200 A) | [curve] Square D QO 730-2 |
| 20 A breaker | 36 000 (60 to 120 A); 6 000 at 600 A | [curve] QO 730-3 |
| F1 on the bench, CCMR020 | about 4 300 at 120 A, under 1 000 from 150 A up; far more below 100 A | [curve]; 918 at 200 kA by its sheet |
| GFCI | about 360 at 120 A; at 600 A the breaker's 6 000 | 25 ms taken. **None behind the isolation transformer; but there a first touch drives no current either** |
| K08, 0.5 A, in the thermostat loop | small | the thermostats' leads after it are no threat to the link |

**Where from:** the live inlet lead and T2 come before F1: breaker only. Power-board faults come after F1. **A coil lead** is joined to the bridge through 0.7 uF on each side: while the bridge runs, a solid touch gives 31 to 60 A rms at 40 to 60 kHz [calc, `touch.py`]. For the lead on J5 the coil's current sensor sees only about 8 A of it, so its trip stays silent; only the shunt trip or the firmware could act. With the bridge off, under 1 mA.

## 2. The path today, link by link

| Link | Copper mm2 | Melts at A2s | |
|---|---|---|---|
| Sensor wire, 28 AWG | 0.081 | 580 | the touched wire itself |
| Signal wire, 24 AWG (heatsink, wall, coil sensor) | 0.205 | 3 700 | same |
| Fan return, 22 AWG | 0.326 | 9 300 | same |
| Controller 0 V planes | | hold until the touched wire has melted; at 600 A the touched pin's own spokes open at 6 ms | [calc, `heat.py`] |
| J4 cable, three 0 V wires, 24 AWG | 0.61 | 33 000 | enough |
| Power board 0 V plane | | +231 C at 600 A, one cycle | enough |
| **R38, 0603** | | about 6 [guess] | **fails, GFCI or not** |
| **pe track, 0.4 x 0.07 mm** | 0.028 | 69 | **fails.** 15 A melts it in 0.33 s, 120 A in 4 ms (0.4 mm part; heat into the laminate not counted) |
| **Five vias, 0.3 mm** | 0.019 | 31 | **fail** |
| pe track, 1.0 mm | 0.07 | 430 | fails |
| J6.1 to J6.2, 2.0 mm | 0.14 | 1 700 | **do not hang the new wire on J6.2** |
| J6 wire, 14 AWG; cord 14 AWG | 2.08 | 381 000; insulation 57 000 | enough. `wiring.csv` gives no size for J6: write 14 |

A coil touch that trips nothing is enough to burn the track.

**Rule used:** the earth path must outlive the touched wire. Then only that piece of wire stays live, not the panel.

## 3. The choices

| | |
|---|---|
| Bigger or doubled part on R38's land | **no:** track and vias stay |
| Bare wire under the board from J6 to J4's pins | sound, but soldered under a live board, and the controller still hangs on the J4 plug |
| New copper: delete R38, join J6.1 to the 0 V plane, 11 mm away, 15 mm wide on all layers | good for a later revision; room there not checked; needs a new review of the board; the controller still hangs on J4 |
| **Two wires from the controller** | **chosen.** No board change; panel, sensors and fans no longer depend on J4, R38 or J6 |

**Does the second path disturb anything?** It closes a loop J13, J4 cable, R38, J6 wire, stud. Tied to J6's wire it is about 70 cm2. With 0.16 mT all square to it, no pan: 2 A peak at most [calc, `links.py`].
- **Pt100 and wall current: no.** Neither signal uses the J4 cable; both end on the controller. The loop puts about 2 mV at 40 to 60 kHz along its plane; the wall input's filter takes that down 250 times, and the Pt100 is read between its own two wires.
- **Coil-current signal (J4.14): perhaps.** Up to 47 to 81 mV on J4's 0 V without a pan, 15 to 25 with one. Check in step 6. If it shows, take J6's wire off for good: the new wires then carry the earth alone, and power-board faults go through J4, which holds.
- Transistor drive: 0.08 V is far under the logic's margin.

## 4. What no earth wire cures

A signal wire (Pt100 1 to 4, rim, coil or heatsink sensor's pin 1, fan speed) ends on a small clamp diode. A solid touch burns it. If it opens, **that wire stays live while 0 V is properly earthed.** The pan is then one ceramic layer from it. Only distance (8 mm), insulation and a tied-down coil lead protect there.

## 5. Build

Parts: 0.8 m of 14 AWG green and yellow, 0.8 m of 22 AWG green, 18 AWG for J13's black lead, one three-way lever connector (WAGO 221-413, 24 to 12 AWG, about $0.40 each in boxes of 50), two M4 ring lugs, one SXH-001T contact.

1. **Wire A.** Cut J13's black lead (contact 2, 18 AWG) 100 mm from the plug. Lever connector: plug side, jack side, 14 AWG wire.
2. Run it to J6 and on along J6's wire, tied every 50 mm, to the earth stud on the base bracket beside the inlet. Own ring lug. Under the lining, never over the shield, 8 mm or more from mains parts and leads.
3. **Wire B.** 22 AWG from J15 contact 5 (empty, 0 V) beside wire A, own lug on the same stud. It does not pass the lever connector.
4. Stud: toothed washer, lugs, washer, nut, second nut.
5. **Test, plug out, 10 minutes waited, adapter out.** Send current from controller 0 V (heatsink plug's pin 2) to the inlet's earth pin; measure volts at those two points, not at the supply. Wiggle each wire.

| Plugged in | Current | Pass | Expected |
|---|---|---|---|
| J13 only | 3 A | under 150 mV (50 mohm) | about 25 mohm |
| J15 only | 3 A | under 300 mV (100 mohm) | about 65 |
| J4 only | 1 A | under 200 mV (200 mohm) | about 130; shows R38 is whole |

Repeat at every assembly and after any fault. After a live touch: scrap both boards.

6. First run with heat, 17.5 A: note coil current. Off, plug out, take J6's wire off, run again. Over 1 % apart: leave it off.

## 6. For the qualified reviewer

- Is the low-voltage side to count as protectively earthed? Then size, two wires on one stud, a plug (J13) and a lever connector in that path need approval; also the current for the test (appliance tests use 25 A).
- Signal wires, section 4: is distance and one ceramic layer enough?
- A coil lead on J5 touching earth: nothing is shown to stop it.
- Plug contacts and lever connector at 100 A or more: not calculable; they may weld or open.
- A 14 AWG cord on a 20 A circuit.

Rerun: `~/.local/share/temper/cadenv/bin/python planes.py`, `heat.py` (5 min), `python3 links.py`, `touch.py`.
