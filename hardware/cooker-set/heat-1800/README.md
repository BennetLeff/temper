# Can the power board take 1800 W? Since s59 R3, by our sums

**2026-12-29. R3 is drawn: 31 soldered copper bars, wider and freer copper, and a printed air guide.** Its hottest copper is 91 °C at 15 A from the wall and 28 A in the coil in a 35 °C kitchen. R2, the board before, came to 124 by the same sum, not to the 118 first given here. **Two models agree, made apart from each other; nothing is measured.** `../OPEN.md` H37.

| Hottest copper, °C; limit 105 | R2 | **R3 with guide** | R3, guide gives half | R3, no guide | R3 by the other model, guide full / half | R3 by the third, cautious inputs |
|---|---|---|---|---|---|---|
| 15 and 28 A, 35 °C kitchen; 95 wanted | 124 | **91** | 93 | 95 | 93 / 95 | 93 |
| 16.5 and 29.4 A | 134 | **98** | 99 | 102 | 96 / 98 | 103 |
| 28 A, 40 °C kitchen, fans at 90 % | 135 | **99** | 101 | 104 | 100 / 102 | 101 |
| 28 A, 40 °C kitchen, fans at 80 % | 140 | **102** | 104 | **108** | 102 / 104 | 104 |
| K1's contact at 10 mΩ | 124 (at K1 106) | **100** | 100 | 100 | 93 / 95 | 99 |
| half the calculated air at K1 | 124 (at K1 110) | **104** | 104 | 104 | 93 / 95 | 101 |
| 12 A, 40 °C kitchen, fans at 80 % of what 12 A orders | 111 | **102** | 102 | 102 | not run | 100 |

- **The guide must be in.** Without it the fourth row goes 3 °C over the limit.
- **Outside of what is accepted, two things wrong together:** a 40 °C kitchen with fans at 80 % and K1's contact at 10 mΩ, 112 (third model 111); the same kitchen and fans with 16.5 and 29.4 A, 110 (115), both at or near fuse F1 and K1. Half the air at K1 and its contact at 8 mΩ, 114. The board's material bears 130. **So the first run at 1800 W is made in a room at 25 °C or less with both fans at full speed,** where the sum gives 81, and the thermocouples decide each step (`MAINS-S57.md` part 3; what each should read: `places.txt`).
- **The third model** is a reviewer's, 2026-12-30, with its own solver; the column has its cautious inputs: our heat of the parts and less air. With its own inputs it gives 82 to 93. In the cautious one fuse F1 leads at 104, from the wall's 15 A alone: neither the guide nor a lower coil current cools it. **1 °C under the limit is not proof: it must be measured.**
- **One bar with a bad joint:** only W11's matters, 7 to 9 °C more by the before-power reviewer's runs of our model, up to 107 in a hot kitchen with slow fans by the third. `BENCH-S57.md` A1 checks each bar by millivolts (`../power-s59/bars.txt`).
- **Ours** is `../enclosure/board.py`, `../power-s59/copper.py` and `cures.py`; `cures.txt` has all cases. **The other** was made by somebody who had not seen it. It has the four layers as they lie, their pull on each other's current included; ours takes 1.35 for that on the coil's paths and works the bus by its harmonics. Ours has radiation, K1's and R152's places finer.
- **1.35, was 1.2.** A cross-section of pour, planes and air (`section.py`, `section.txt`) gives 1.42 to 1.60 for a straight pour 6 to 16 mm wide, alone. The other model, which has the real outline, gives 1.37 for the coil's paths and 1.34 for the bus. Under a bar the figure hardly matters: the bar carries most of it.
- **One mistake of ours is out:** the heat of the four transistors' gate resistors was counted 0.22 W, for the driver's whole output; it is 0.13 W, the driver's own resistance takes the rest. Worth under 0.5 °C.

**Grid:** at 0.25 mm instead of 0.5 the hottest place comes out 2 °C lower. **Not sure:** the 1.35, the laminate's 0.3 W/mK (0.4: 1.5 °C cooler), the transistors' leads (they take heat out; without them R2 was 11 °C hotter), the worst accepted pan (3 °C hotter).

## What cured it

| | What | Hottest copper at 28 A, one after the other |
|---|---|---|
| Free copper | R5's return via out of `sw_b`, the shunt's sense tracks out of the return plane, more vias at R5, C5's return vias in one row, more copper at K1 and F1 | 124 to 116 °C, no cost |
| 31 solid copper bars, 1 mm, on `sw_a`, `sw_b`, `l_filt`, `n_filt`, `l_sw`, `l_f`, at R5 and at R152 | see below | 116 to 95 |
| Air guide | over the copper beside the transistors' pins: 4.4 mm high, 125 long | 95 to 91; 108 to 102 with slow fans in a hot kitchen |

**The bridge's loop became smaller,** at 0.25 mm and 10 MHz: 13.2 to 11.8 nH for Q2 and Q3, 12.8 to 11.5 for Q5 and Q6. **The price:** what the bridge's own current puts into the gate loop of the lower transistor grew from 1.5 to 2.6 nH for Q3 and from 1.4 to 2.0 for Q6; the transistors' own legs add several nH in both. It slows the edge a little; look at the gates in the first switching test. The shunt's sense pair picks up less than before from all three: 1.19 to 0.02, 0.45 to 0.18 and 1.34 to 0.50 nH.

## Which form of heavy copper

First question: what can JLCPCB's machine put on, so that nobody solders.

| Form | Metal | Fits | Verdict |
|---|---|---|---|
| **Milliohm HoT-1-w-l-I, solid copper bar, 3 to 6 x 6 to 40 x 1 mm, on tape** ([sheet](https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/7157/HoT-I%20%28%20Datasheet%20%29.pdf)) | copper, tinned: 2.9 µΩ for each mm of a 6 mm bar | 1.1 mm high with solder: 4.9 under the clamp bar, in the 10 mm lane on the bottom | **taken.** Ten lengths, all in JLCPCB's stock, 1,000 to 8,985 of each |
| 2512 "0 ohm" jumpers, Milliohm HoT2512D-3W-0R | alloy, up to 0.6 mΩ each | yes | a row of five is 0.12 mΩ for 6 mm of the way, one 6 mm bar 0.02 |
| Vishay WSL2512 0R | metal strip | yes | 11 in stock |
| Milliohm HoTCu-10.2D, a bridge | copper, 1.5 mm wide | yes | too thin |
| 8 x 1 mm straps in sleeves, by hand, into holes of their own | copper | yes; 2 of the lane's 10 mm | **as good, not better:** 91 at 28 A and 103 at most, but R152 stays at 111 and K1 at 106 and 110; an hour of soldering by hand for each cooker, on parts that carry mains |
| 3 or 4 oz outer copper | | | [JLCPCB](https://jlcpcb.com/capabilities/pcb-capabilities) makes multilayer boards with 1 or 2 oz outside only |

**Joints.** A bar lies on two pads of its net, 0.2 mm wider than it all round, with 1 mm between them (a part needs two pads); the paste is cut into windows, 78 % of the pad. The solder, taken 0.1 mm thick, carries the current over the bar's whole face: for 6 x 11 mm about 0.2 µΩ, which is nothing beside the 72 µΩ of a 25 mm bar. What limits a bar is the way through its pour: by `section.txt` a 6 mm bar leaves 0.33 of the heat of a 6 mm pour, 0.54 of a 10 mm one, 0.72 of a 16 mm one.
**Room.** On top 11.6 + 1.1 = 12.7 mm over the base; the clamp bar and the transistors' plates begin at 16.0. Underneath the bars take 1.1 of the gap's 10 mm: counted in the lane, not in the gap's flow. Nearest in the 3D model: the lane rail 1.0 mm beside W11, the air guide 0.9 from W17, W20 and W25, both plastic. **The earthed clamp bar is now 4.9 mm over the nearest live copper (W1, W17, W19, W25; W20 just beside it), it was 6.0,** with the guide's lid between them, over W1 by its tongue; our floor for it is 1.3 mm in air, 4.0 along a surface (`zapote/power-stage-120v/validation-results/11-candidates/bench-sink-r1`, `insulation.md`). Thermostat K18 lies 1.8 mm from W27, which is the same `l_sw` that it is glued to. Every bar's pad is 3.2 mm or more from copper of another potential group (DRC); every bar lies inside its own net's copper.
**The guide's h.** It is worked out, not taken (`../enclosure/air.py`, guide): 0.58 l/s through a flat tunnel 14.4 x 4.4 mm with slits of 0.3 mm along both walls, driven by the 93 Pa behind the fan: 43 W/m²K at the board's edge, 33 at x 50, 32 at the end, after a fifth taken off for the parts in it. Bare it was 8. It costs the lane, the gap, the rest of the top and the coil 2 % of their air each and the fan's space 3 of 97 Pa.
**Not worth it:** R5 of half the value, 2.5 °C, and the trip's signal halves. C5 and C6 right beside the films, 3 °C at the most.

## Why the older board's model said 143 and ours first 111

At 16.5 and 29.4 A, near shunt R5. The older model (stage 55 board, `bus.txt`) was mostly right; ours was too kind. Each line changes one thing:

| Step | °C at R5 | change |
|---|---|---|
| older board, our solver, current into R5 at a point | 149 | (that study itself: 143 to 145) |
| current spread over R5's pads | 140 | -9 |
| s59's copper in place of the older board's | 140 | 0 |
| no heat out through the transistors' leads | 144 | +4 |
| **all four layers as one sheet** (our error) | 130 | **-14** |
| **each transistor half the current all the time, not all of it half the time** (our error), with our 1.2 for high frequency and copper at 105 °C | 122 | **-8** |
| the box's own air by `air.py` | 121 | 0 |
| 5 W/m²K of radiation from each face (counted by us only, kept) | 110 | -11 |

Copper weight is the same in both. Both errors are out since the same day, and R2 then came to 118, with 1.35 to 124: `../power-s59/copper.py` solves each path by its share of the time, `../enclosure/board.py` the four layers with the laminate between them.

**The older sums, `lane.txt`, `result.txt` and below, have the bus current wrong. Do not use their margins.** `run_bus.py` sends it the right way (`bus.txt`): 143 °C at R5 against 124.

## The sums as they were


28 A in the coil and 16.5 A from the wall (the 15 A limit plus 10 %). `run.py` uses the board's own thermal model; `result.txt` is its verdict. Solved 2026-12-23.

| Air at the board | Air on both faces | Wall | Tightest copper or laminate margin | Tightest part margin | |
|---|---|---|---|---|---|
| 61 °C | 31 W/m²K | 13.5 A | 0.3 °C | 4.2 °C | passes |
| 61 °C | 31 W/m²K | 16.5 A | 0.3 °C | 0.8 °C | passes, no room to spare |
| 55 °C | 27 W/m²K | 16.5 A | 0.9 °C | 6.9 °C | passes |
| 50 °C | 29 W/m²K | 16.5 A | 8.7 °C | 12.4 °C | **passes with room: design for this** |
| 50 °C | 24 W/m²K | 16.5 A | 0.9 °C | 8.1 °C | passes |
| 45 °C | 22 W/m²K | 16.5 A | 2.0 °C | 9.2 °C | passes |

- **The extra wall current is not the problem; the air is.** Those figures need roughly 4 to 5 m/s along the board in 10 mm gaps above and below, 15 to 27 CFM in all, from a blower and ducts. The box now has a 15 mm gap below with 7 to 11 W/m²K estimated.
- Design for cooler air and 20 % more flow, not for these pass points.
- **For s59's own copper, see `../enclosure/board.txt`.**
- **Not covered:** the board solved is stage 55, the parent of s57 and s58, which moved a few holes and pours; the heatsink at 1800 W; the coil; the box.
- The model leaves out the capacitor limit: the five on the board are good to 24 A, and the 28 A type cannot be bought (power-stage DECISIONS 70). See OPEN.md, P2.

**2026-12-24: strong air in one lane instead of everywhere.** Only the copper under the transistors needs it. `run_lane.py` puts strong air under x 0 to 95, y 1 to 24 and gentle air elsewhere; `lane.txt` has its 22 cases. The box aims at 15 W/m²K all over, 53 in the lane, 8 on top of it and 41 °C air, which leaves about 6 °C. With 13 and 46 it is at the limit.
The first set that day was about 6 °C too kind: its lane was 26 mm wide, and its top face there got more air than it has. An independent review found both.
