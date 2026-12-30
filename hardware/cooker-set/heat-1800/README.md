# Can the power board take 1800 W? Not as it is drawn

**2026-12-29. By our own sums s59's copper reaches 118 °C at 15 A from the wall and 28 A in the coil; its limit is 105.** The sum is `../enclosure/board.py`; `../OPEN.md` H37 is the open point. Nothing is measured.

| s59 as drawn, hottest copper | °C |
|---|---|
| 15 and 28 A, 35 °C kitchen | 118 |
| 16.5 and 29.4 A | 127 |
| 28 A, 40 °C kitchen, fans at 90 % / 80 % | 128 / 132 |
| K1's contact at 10 mΩ: round K1 / hottest | 105 / 118 |
| half the calculated air at K1: round K1 / hottest | 109 / 118 |

**Grid:** at 0.25 mm instead of 0.5 the hottest place comes out 2 °C lower. **Not sure:** the 1.2 for high frequency in the coil's paths (at 1.0 it is 5 °C cooler), the laminate's 0.3 W/mK (0.4: 1.5 °C cooler), the transistors' leads (they take heat out; without them 11 °C hotter), the worst accepted pan (3 °C hotter).

## Why the older board's model said 143 and ours 111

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

Copper weight is the same in both. Both errors are out since 2026-12-29: `../power-s59/copper.py` solves each path by its share of the time, `../enclosure/board.py` the four layers with the laminate between them.

## Cures

`cures.py` tries them, `cures.txt` has all cases. **No cure is drawn or decided.**

- **Recommended: three straps and an air guide.** 8 x 1 mm copper in an insulating sleeve, soldered by hand: `sw_b` from Q5 and Q6 to C211 to C217, `sw_a` from Q2 and Q3 to T1, and Q3's source pin to Q6's. A guide over the strip above the transistors sends the 13 CFM of the board's top through it. 91 °C in normal use, 103 at most. Straps that take only half the current instead of three quarters change nothing at that. **Price:** about 0.7 m of copper strip and sleeving and an hour's soldering for each cooker, one printed part, and two plated holes near (145, 72) in `sw_a`, where only the top layer has copper. T1 itself has none. The strap in the lane takes about 2 of its 10 mm; its own heat, about 0.5 W for each, goes into the air.
- **Without any change of the board:** the same without `sw_a`, whose far end, T1, has no hole. 94 and 104, but 96 and 106 if the straps take only half.
- **They do not touch the bridge's loop:** `sw_a` and `sw_b` are outside it, and the joint from Q3 to Q6 lies parallel to copper in it, so the loop gets smaller. R5's two sense pads stay as they are.
- **Not worth it:** R5 of half the value, 2.5 °C, and the trip's signal halves. C5 and C6 right beside the films, 3 °C at the most.
- **Not to be had:** 3 or 4 oz outer copper. [JLCPCB](https://jlcpcb.com/capabilities/pcb-capabilities) makes multilayer boards with 1 or 2 oz outside only (read 2026-12-29); by our sums 4 oz alone would not have been enough either.
- **No bar on the bus itself:** `bus_p` and `hv_ret` run in the inner layers. No solder reaches them.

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
- **For s59's own copper, with relay K1, see `../enclosure/board.txt`** (since 2026-12-24).
- **Not covered:** the board solved is stage 55, the parent of s57 and s58, which moved a few holes and pours; the heatsink at 1800 W; the coil; the box.
- The model leaves out the capacitor limit: the five on the board are good to 24 A, and the 28 A type cannot be bought (power-stage DECISIONS 70). See OPEN.md, P2.

**2026-12-24: strong air in one lane instead of everywhere.** Only the copper under the transistors needs it. `run_lane.py` puts strong air under x 0 to 95, y 1 to 24 and gentle air elsewhere; `lane.txt` has its 22 cases. The box aims at 15 W/m²K all over, 53 in the lane, 8 on top of it and 41 °C air, which leaves about 6 °C. With 13 and 46 it is at the limit.
The first set that day was about 6 °C too kind: its lane was 26 mm wide, and its top face there got more air than it has. An independent review found both.
