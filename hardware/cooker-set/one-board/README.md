# One power board for 1800 W: values, circuit, layout, cooling

2026-12-23. **Laid out, passing the design rules, reviewed twice and pre-mortemed, findings fixed. Not ordered, nothing measured.** It replaces s58, the separate capacitor board and the wired soft start.

![The board from above](board.png)

## Values chosen

| Item | Value | Why |
|---|---|---|
| Coil | 88 uH in the box with no pan; accepted on its own: 87 to 96 | the coil already designed, expected near 85 uH over the shield in the stacked box; 82 to 91 reaches full power |
| Capacitors | 0.35 uF: two groups of seven B32643H8104J000 in series, one group each side of the coil | best mix of H1 and H2 in `../tank/values_1800.txt` |
| Per capacitor | 4.2 A at the trip current | the maker allows 6.16 A; the house limit is 5.2 A |
| Spare places | one in each group | add one if the coil measures under 85 uH, leave one out of group A if over 91 uH |
| Coil current, wall limit | 28 A, 15 A by a wall-current sensor | |
| Lag limit | 30 degrees on s59, 45 on older boards | H2 needs it. **Relaxes a safety margin** |

**What it gives (firmware's own loop, ideal sensor):** the reference pan makes 1754 W typically and reaches 1710 W in 98 % of cases; 98 to 99 % of modelled pans reach 1200 W.
**H1 is met on paper except at the edge. H2 is not: about 2 % of pans still miss.** At 45 degrees only 60 % of the simulated pans reach 1200 W; at 40 degrees H1 is already as good as at 30.

## The board (`../power-s59`)

290 x 226.5 mm, four layers, 402 placed parts. Built from s58 by `power-s59/edit.py`: every position and piece of copper is chosen by hand, no router. `sh ../boards.sh FOLDER` rebuilds it with its order files.

| | How | Checked by |
|---|---|---|
| Coil capacitors | seven before the coil (C201 to C207), seven after it (C211 to C217); C208 and C218 are empty spare places | `power-s59/circuit.txt` |
| Soft start | main fuse, then F3 (250 mA) and R147 (33 ohm, 5 W) in series, bridged by relay K1 on the board's own 24 V. K1 has a 12 V coil in series with R152: a 24 V coil could need 23.7 V when hot, and the supply only promises 22.8 | `circuit.txt` |
| Wall-current sensor | T2 (Talema AC1020, 1000:1) with a 50 ohm load, on J16, cable to the controller's J14; from s59 R2 on, the same cable also carries relay K2's coil | `circuit.txt` |
| Line sensor | U36 beside the low-voltage area, its resistors on the mains side | design rules |
| Earth | J6 earths the low-voltage side; J17 earths C3 and C4 at the back. Each has its own wire to the chassis stud | design rules |
| Copper heat | hottest 109 C beside the transistors in this sum's even air, limit 105; in the box's own air 102 (`../enclosure/board.txt`, which decides). Includes K1, R152 and F1; other parts' heat is not included, and K1's 5 mohm contact is an assumption | `copper.txt` |
| Pads | all 395 fitted parts against the makers' drawings | `../lands` |

- **How it starts:** at plug-in the bus charges through R147 (4.8 A peak). The 24 V comes up after about 1.5 s and closes K1.
- **If K1 never closes,** F3 lets R147 have at most 3.2 W, and the first START blows F3. **If the bus is shorted,** F3 sees 15 times its rating. A very short mains dip can leave K1 closed, and the full plug-in surge then comes back; `../inrush.txt` covers that case.
- **Sensor faults:** unplugged reads 3.3 V, shorted reads 0 V, one broken load resistor reads twice too high. A broken winding reads zero current, so the firmware must also compare it with its own estimate and stop if they disagree. It does: see below.
- **The live mains lead goes through T2's hole**, into J1 pin 1. The neutral does not. **Both leads need their own insulating sleeve and a tie,** because they pass over the sensor's low-voltage parts.
- **13 screws, all nylon.** H11 to H13 are new: without them the right third had no support for 118 mm.
- **The sensor gives 45.0 mV per amp,** not the 46.2 first calculated. The firmware would have read 2.6 % low; it is corrected.
- **Safety change for the reviewer:** the two-pole mains relay goes. The thermal cutoffs, in series (J3; from R2 on J3, J18 and J19, with relay K2 after them), instead remove the board's 24 V: the transistors stop and K1 opens, but the board stays connected to the mains.
- **Gone:** J11, F2, R130, the capacitor board and the wired soft start. The 24 V supply's bench feed, formerly J3.2 and J11.2, becomes J3.2 and J1.2 (R2: J19.1 and J1.2, with K2 closed).
- **Order notes:** T2 must be bought in; JLCPCB had none on 2026-12-23. F3 had 69 there.

## Firmware (`firmware/components/power/wall_current.c`, tests in `firmware/test`)

- **Two switches.** `TEMPER_POWER_WALL_SENSOR` turns the sensor on and raises nothing. `TEMPER_POWER_S59_RAISED` then raises three limits together: 15 A from the wall (13.5 A before), up to 28 A in the coil (17.5 A), 30 degrees of lag (45). The firmware refuses the second without the first and without a trim from a wall meter. `../bringup.py` adds it only after the reviewer's second release.
- **The trim comes from the "before trim" reading.** The board prints both. A test trims a sensor that reads 3 % low three times over: the cord stays under 15 A.
- **Trip:** 16.5 A from the wall once raised, 15 A before. It regulates at 15 A on the sensor plus 2 %, so in the test model it holds 14.0 A on the reference pan. With the 15 V adapter, which the sensor cannot see and the firmware counts as 0.65 A, that is 14.5 A or about 1735 W on the cord. The tests allow no pan past 15.4 A on the way up.
- **True rms:** the controller's input filter hides part of every harmonic, so a peaked current read up to 6 % low. The firmware undoes the filter sample by sample before the rms. What is left, and for which currents, is in `../tank/wall_wave.txt`. **15 A waits for a cold and hot comparison with a meter** (`../OPEN.md` H20): the filter's capacitor may drift more than the 2 % covers.
- **It stops within about 0.1 s** if the sensor is unplugged, shorted, silent, or at odds with the firmware's own estimate, and at once if it is off its scale. With the sensor unplugged it never starts.
- **At the full setting only the wall limit decides.** The firmware's own power estimate may read 10 % high and would otherwise hold 1540 W.
- **First runs stay at 17.5 A** in the coil. `bringup.py` refuses more until the sensor has been compared with a wall meter and the reviewer agrees.
- Checked only against models on the computer. The real sensor's error, noise and phase are not measured.

## Cooling (`cooling.txt`, `../heat-1800`)

- **Board:** 50 C air at 29 W/m2K on both faces left 8.7 C on the copper of the older board; s59's own copper has 3.7 C (`../power-s59/copper.txt`). Underneath that takes about 6 m/s in an 8 to 10 mm gap: 19 to 24 CFM at about 40 Pa, plus a similar flow on top.
- **Heatsink:** needs its own duct. At 0.40 C/W it runs at 75 C and the transistors at 115 C with the present pads. Its maker gives 0.12 C/W at 100 CFM.
- The air runs from the transistor end to the capacitor end. The fans, the roof and the box are chosen in [`../enclosure`](../enclosure/README.md): cooler air (about 36 C) and less of it (20 W/m2K at the cautious end) than the case above.
- **If switching is not clean, the transistors overheat without limit at this current.** The lag limit is what protects them, so lowering it needs the bench proof first.

## Not covered

Heat from parts other than K1, R152 and F1; the coil at 28 A in the box; stock of 14 capacitors per board; a real sensor's error.

## The independent review, 2026-12-23

It found no wrong connection, pad or spacing. Fixed: K1's coil, the sensor scale, three more screws, a 1 nF filter (C182) on the line sensor's long run, inner copper at K1 and F1, the current return in `copper.py`, 8 mm at U36, and the print. **A second look** at those fixes found no blocker; its small findings (print over the edge, a fuller check of K1's coil temperature) are fixed too.

**The pre-mortem, same day,** found two faults that would have stopped the board at its first mains power-up. Both are fixed, copper unchanged:
- The wall sensor needs about a second after switch-on, and the firmware called that a broken sensor and latched. It now waits up to 3 s and cannot start before the first good reading.
- The line sensor's pulse could be as short as 182 us against the firmware's 300 us minimum. R125 goes from 33 k to 10 k (566 us or more), and the minimum to 120 us. `circuit.txt` now checks both.

**Left for the qualified reviewer:**
- The thermal cutoffs only remove the 24 V, and nothing notices a K1 that has welded shut.
- T2 is the insulation between the mains lead and low voltage. Its maker gives only a 4 kV test.
- The 24 V supply's live track has only the 25 A main fuse ahead of it.
