# Water and broken glass, version 3: for drawing in

2026-12-27. **Paper only: nothing built, wetted or powered, and this version is not reviewed.** An added layer. It does not replace the GFCI, the qualified reviewer or the rule to pull the plug, and it lowers no requirement.
Replaces `REPORT-v2.md` sections 2 (wiring, room), 4, 7, 8 and 9 and its earth diodes. Its sensing (section 3), wire paths (5) and times to gates off (6) stand.
Files: `netlist.csv` (239 pins), `parts.csv`; checks in `v3/`: `net.py`, `place.py`, `pods.py`, all PASS. **[calc]** = from those; **[read]** = linked page or project file; **[guess]**.

## 1. The six points

| # | Verdict | Answer |
|---|---|---|
| 1 | **Right** | Channel A switches the relay's +15 V side, channel B its 0 V side. No single short holds it in |
| 2 | **Right** | Diode path dropped. It gained under 2 mA and could hide amps |
| 3 | **Right** | Line crossings, not 24 V. One relay, both poles metered |
| 4 | **Right about the wiring. The place near the inlet does not exist** | I searched the 3D model: no free space there takes this relay. It stays in the rear right corner, nearer the board's air. Route drawn and checked. **Its temperature is not settled** |
| 5 | **Right, and it needed one thing more** | Any dip restarts the full delay, 2.6 s or more; K1 needs 1.1 s at most |
| 6 | **Right** | Incoming limit 1 uA; section 7 |

**One correction:** `harness.py` lies in the set's folder, not in `enclosure/`, and only compares connector pins between boards. It holds no wire routes. I checked against the 3D model (`box.py`) and `layout.py`'s frame. That model lacks T2, K1, F1, J1, J3 and J16; near those the paths are by coordinates only.

## 2. Module

```
15 V ─F1─┬─ Q7 (P-channel, channel A) ─ 18R ─ H ── relay coil ── L ─ Q9 (N-channel, channel B) ─ 0 V
         └─ L78L12 ─ 12 V: two TLC339, two ladders, CD40106 timer, TLC393 supply monitor
W_A high = healthy: Q7 on, K3 open.   W_B high = healthy: Q9 on, K2 open.   Both channels watch both wire pairs.
```

**Single faults of the relay circuit [calc].** "Any trip" = a wet pair, a broken wire or lost 12 V; it trips both channels.

| Fault | Healthy | Any trip | Shows |
|---|---|---|---|
| none | in | out | |
| H to +15 V | in | **out, by B** | not by itself; bench step 7 |
| H to 0 V or earth | out | out | at once; fuse |
| **L to 0 V or earth** (your case) | in | **out, by A** | not by itself; step 7 |
| L to +15 V; H to L; clamp D10 shorted | out | out | at once; fuse |
| Q7 or Q8 shorted, Q7's gate to 0 V | in | **out, by B** | step 7 |
| Q9 shorted | in | **out, by A** | step 7 |
| Q7, Q8, Q9, R36, coil, either lead, fuse open | out | out | at once |

The other faults are as in version 2's table, with these changes:
- Channel A's latch transistor or diode open: the trip may not hold and the relay can close again. The controller's own latch still holds the drive.
- Supply monitor or pulse circuit dead: only the plain delay is left. Not noticed; step 5 finds it.
- Both faults above need a second event to matter.

## 3. Supply return and earth

| J13.2 open | Current | Result |
|---|---|---|
| Version 2, diodes from the module's 0 V | **2.7 A, up to the adapter's 4,** through J4, R38 (a 0603 link) and the diodes | works on, unnoticed |
| Diode lead from J12.3 | 0 | controller dead |
| **No diodes (chosen)** | 0 | controller and fans dead, PERMIT low; the relay may stay in |

The module's two supply wires start at the adapter jack, not at J13, so the relay's current does not use J13. **If R38 opens,** live water could bring 1.86 mA peak at 40 kHz and 0.33 mA at 60 Hz to the low-voltage side. Meter controller 0 V to the inlet's earth pin at every assembly, under 0.5 ohm. The reviewer decides if that is enough.

## 4. Weld check

**Signal: LINE_ZC.** It comes from an optocoupler on the filtered mains and is powered from the controller's 3.3 V [read, net lists], so it does not need the board's 24 V.

| Time from 15 V on | What happens |
|---|---|
| 0 | self-test on: K3 and K2 closed, relay out |
| boot, **not measured** | firmware reads both inputs as short |
| + 33 ms | four crossings are enough for the firmware's lock. **Crossings while both inputs are still short = both poles welded: no START** |
| 2.6 to 6.8 s | test ends, K3 and K2 open, relay closes within 30 ms |
| + 0.1 s | crossings must now appear, else `NO MAINS` |

- So boot plus 33 ms must fit in 2.6 s. If the firmware never saw both inputs short, it must refuse to start.
- **One welded pole is not seen.** As decided: meter both poles, plug out, at first use and once a year.
- **Two relays do not fit easily.** Beside the first one the second runs into drain pipe 3. Cost: 14.16 USD more, 2 W more from the adapter, and a new place for that pipe.

## 5. Relay: place, wiring, temperature

**Part:** Omron **G7L-2A-TUB-CB DC12**: the push-on type of the same relay, 68.5 x 33.5 x 47 mm, 25 A, 3 mm gap, -25 to 60 C ([sheet](https://omronfs.omron.com/en_US/ecb/products/pdf/en-g7l.pdf), read). [DigiKey](https://www.digikey.com/en/products/detail/omron-electronics-inc-emc-div/G7L-2A-TUB-CB-DC12/369385): 14.16 USD, 208 in stock, UR, CSA, TUV (read).

**Place** (layout.py's frame: x front to rear, y left to right, z 0 = top of base):
- Body x 229 to 297.5, y 194 to 227.5, z 2 to 49, flange down, long side along x. Contact tabs on the board's side.
- Two M4 holes in the base at (233.2, 210.7) and (293.3, 210.7).
- Room: cradle 3.0, rear wall 3.3, board edge 4.0. Terminals to z 57: 5 under the lining, 6.5 straight to the earthed shield with the 1.5 mm lining between. **That is under the 8 mm we keep in air, so the terminals must be fully insulated flag types** with a printed cover.

**Four leads, 14 AWG stranded, 600 V, 105 C or more, second sleeve, 4 mm over all.** They stand one above another at x 292.7, between the board and the rear outlet:

| Lead | Path (x, y, z) | Cut |
|---|---|---|
| inlet L to tab 2 | (287,-44,79) (284,-46,50) (292.7,-32,46) (292.7,197,46) (284,199,53) | 370 |
| inlet N to tab 6 | (287,-30,79) (284,-30,58) (292.7,-26,42) (292.7,190,42) (258,199,53) | 377 |
| tab 4 to T2's hole, then J1.1 | (272,199,53) (292.7,189,38) (292.7,-24,38) (286,-46,30) (267,-46,23.4) (267,-12,23.4) (274.6,3,20) | 426 |
| tab 8 to J1.2 | (245,199,53) (292.7,188,34) (292.7,4,34) (284.1,4,20) | 331 |

- **Ends:** insulated 6.35 mm push-on at the inlet, insulated 6.35 mm flag at the relay, ferrule at J1. A printed comb every 50 mm or less, tied to H13, H1 and P4.
- **Spacing [calc]:** earth stud 11.7, shield 13 or more, low-voltage cable 8.2 or more. Post P4 is 0.7 away and is nylon.
- **The J14 to J16 cable moves:** (257,-33,20) (250,-33,34) (256,-20,50) (276,-6,58) (308.5,-6,58) (308.5,188,58) (226,188,58), then as today. In its first 25 mm it is 7.1 from the lead through T2. The board itself puts J16 there, so both need their second sleeve.
- The leads cover 28 % of the rear outlet's height, 17 mm in front of it. `layout.py` accepts grilles 45 % open, but **`air.py` was not run with them.**
- The leads give 2.5 W at 15 A.

**Temperature round the relay, 35 C kitchen, 15 A [calc, air movement guessed]:**

| Heat | Air exchanged at 0.2 m/s | At 0.05 m/s |
|---|---|---|
| 4.2 W (5 mohm a pole, guess) | 54 C | 72 C |
| 4.9 W (0.1 V a pole, our limit) | 56 C | 76 C |

**The maker allows 60 C, so this can fail.** A new outlet in the rear wall beside it is no way out: the deck's overflow runs down that wall from y 204 to 286. **Measure it on the closed box first, with a 5 W resistor in the relay's place: 55 C or less in a 35 C room, or as much less in a cooler one.** If it fails: a printed vane that turns board air into the corner, then a lower holding voltage for the coil.

**Module:** 80 x 60 x 20 mm at x 95 to 175, y 212 to 272, z 39.5 to 59.5, over the controller, on its own printed bracket; 2.5 mm under the lining. **Pods:** one block 60 x 14 x 14 at x -15 to -1, y 211 to 271, z 79.5 to 93.5, hung from the deck; 19 mm of air to every low-voltage or earthed part in the model.

## 6. Dips and K1

- **Timer:** 2.2 Mohm and 2.2 uF: 2.63 to 6.75 s at the corners.
- **Monitor:** under 12.7 to 13.7 V on the 15 V line, Q5 empties the capacitor in about 1 ms. The adapter's lowest is 14.25 V.
- **The thing more:** a dip that only half empties the capacitor would restart after a short delay. So whenever the timer drops out, C6, R29 and Q6 empty it for 14 ms.
- **K1 stays in after the mains go** for 0.64 s with 47 uF in the 24 V supply, 1.06 s with 100 uF. Both capacitances are guesses; K1's coil, 160 ohm, and its release at a tenth of its voltage are from memory. I counted 140 V, only K1 as load, and no losses.
- **Margin:** 2.63 against 1.09 s with the relay's 30 ms: **1.55 s.** Measure it (step 11).
- **Not covered:** a loose relay lead that opens and closes, and a dip of the mains itself while the adapter rides through. The second already exists on s59.

## 7. K3's leakage

| Leak | Input with the coil lead broken | |
|---|---|---|
| 1 uA | 3.283 V | seen as open, limit 3.231 |
| 4.2 uA | 3.231 V | **no longer seen** |
| 10 uA, the sheet's worst | 3.135 V | looks like a very cold coil |

- **Incoming test, K3 and K2:** LED 5 mA, 5 V DC across the contact, part at 60 C or more, after 1 minute: **under 1 uA.** Record the value.
- **If it grows later:** a sound sensor reads slightly hot, which is safe. **A broken sensor lead is then missed.** So once a year, unplug the coil sensor with the guard healthy: the panel must report it. If not, replace U3.

## 8. Bench test

No mains before step 12. Isolated supplies, current limit 0.5 A for the module.

| # | Do, dry | Pass |
|---|---|---|
| 1 | Each pod wire end to end; 500 V DC, wires to shield | 1.02 Mohm within 3 %; 100 Mohm or more |
| 2 | 15.0 V on, 3.3 Mohm as each pair | 12 V within 0.6; relay and both LEDs on after 2.6 to 6.8 s; coil 11.0 to 13.0 V |
| 3 | Thresholds, 10 Mohm meter | 7.05 to 7.33 and 9.69 to 10.07 V |
| 4 | Open each wire, short each pair, 47 kohm, 1 Mohm across each | relay out, both LEDs off, every time; stays so until 15 V is off |
| 5 | Dips to 0 and to 12 V, 0.1, 1, 10, 100 ms and 1 s, 20 each | relay either never opens, or stays out for 2.6 s or more |
| 6 | Lower 15 V slowly | relay out between 13.7 and 12.7 V |
| 7 | Hold W_A high, wet; then W_B high, wet. Then short L to 0 V, wet; H to +15 V, wet | relay out within 50 ms in all four |
| 8 | K3 and K2 leakage, section 7 | under 1 uA |
| 9 | Both poles at 15 A from a low-voltage supply, 30 min | under 0.1 V each |

| # | Do, wet or in the box | Pass |
|---|---|---|
| 10 | 1 ml tap water at 20 places on each pair; then 10 kohm in series with 2.0 V against the current | W low within 15 ms, relay out within 50 ms |
| 11 | Board's 24 V from its own supply through an isolated, current-limited source: time K1's release | under 1.5 s |
| 12 | Both wires wet 72 h, latch diodes lifted; log their voltage | under 1.6 V, or use alternating drive |
| 13 | Controller connected, `inhibited` firmware, wet each pair; again with J1's plug off, then J12's | latched fault, PERMIT 0 V |
| 14 | Steam from 1 l beside the inlets, 30 min | no trip |
| 15 | The pours of `enclosure/README.md`, dummy boards, holed pane, fans off and full | relay out before water shows outside; none on the relay |
| 16 | Relay corner with a 5 W resistor, box closed | section 5 |

**Mains, with the qualified reviewer only:** step 11 on the real supply, release under load, weld check by bridging both poles, the GFCI test of version 1.

## 9. Repository changes, none made

| File | Change |
|---|---|
| `enclosure/layout.py` | relay, module and pods in `BOX`; the four leads and the J14 cable with their spacing |
| `enclosure/dims.py` | two M4 base holes; lead paths beside `J4_PATH`; two 2 mm jet-plate holes at (24.8, 178) and (29.8, 178) |
| `enclosure/box.py`, `boxcheck.py`, `cut.py` | relay, its cover, comb, module bracket, pod block, both wire pairs; T2, K1, F1, J1, J3 and J16 as solids |
| `enclosure/wet.py`, `spill.py`, `air.py`, `board.py` | plate holes; wires on shield and plate; leads in front of the rear outlet; run again |
| `bench-cooker/wiring.csv` | power J1: from the relay, 426 and 331 mm. New rows: inlet to relay, relay coil, module supply, pods. Controller J1 and J12: K3 and K2 across them. J14 and J16: new path, over 650 mm if needed |
| `bench-cooker/parts.csv`, `check_cooker.py` | `parts.csv` from here; relay in the mains path |
| `bench-cooker/README.md` | "Mains path"; "What the panel says"; first-use and yearly list: both poles, coil sensor unplugged, wet cloth on each pair, earth under 0.5 ohm |
| `enclosure/README.md` | build order, wet test |
| `SEND/3-laminate-g10-g11`, `2-printed-parts-mjf`, `8-bought-parts` | through `send.py`, after the drawings |
| `firmware/main/platform/platform_esp32.c`, `components/hal/controller_board.c` | read both inputs and line crossings during the guard's test |
| `firmware/main/state_machine.c`, `state_handlers.c` | wait for the test, up to 7 s; no START if it was not seen, or if crossings come during it; `WATER INSIDE / UNPLUG AT WALL` |
| `firmware/main/cook_memory_nvs.c` or a store like it | that state kept over a power cycle |
| `firmware/test/test_state_machine.c`, `state_machine_stubs.c`, `test_controller_pins.c` | one test for each case |
| `OPEN.md`, `PARITY.md` | R14, H21 (+2.9 W on the 15 V side), relay temperature; "Water" stays as it is until the pour test |

**No board changes.**

## 10. Parts

`parts.csv`: 55 lines. The 12 kinds with a price add up to about 43 USD; the other 43 lines have none, so **that is not the module's price.** Open for buying:
- **AQY412EH:** none at DigiKey until May 2027.
- **VR37 510 kohm 1 %:** only found with a minimum of 1000. Other values need new sums.
- TLC339CN, the film capacitor, the fuse and the 2.8, 3.3 and 10 Mohm resistors: no single price, and the resistor series is not confirmed to go that high.

## 11. Not verified

- Everything with real water; polarisation; relay temperature; K1's hold-up; boot time.
- The netlist is checked for connections and logic only. It was not simulated, and TL431's pins are given by name.
- Free space comes from points on the model's surfaces, 1 to 2 mm apart: take 1 mm off tight figures.
- Lead paths past T2, K1 and J1; the air with the leads in place.
- **Still not caught:** a dry crack, the first moments of contact, up to 140 ml in the middle of a level plate, greasy wires, one welded pole, water that misses both pairs.
