# Can the power board take 1800 W? Open again: the sums below have the bus current wrong

**2026-12-29. Do not use the margins below, nor `lane.txt` and `result.txt`.** This older model gives the bridge the whole coil current, not 0.71 of it as `board.py` did. But it lets 16.4 of the 29.4 A come from the films C38 to C41, right beside the transistors. In truth nearly all of the alternating part comes from C5 and C6, across the whole board, and it is larger. `run_bus.py` sends it that way (`bus.txt`), at 16.5 and 29.4 A, h 15 all over, 53 in the lane, 41 °C air:

| Bus current from C5 and C6 | Hottest copper, stage 55 board | To the laminate's 130 °C |
|---|---|---|
| as it was | 124 °C | 6.0 to spare |
| 0.83 of the coil's: no ringing | 134 °C | 3.7 over |
| **0.97: with the ringing, as `board.py` takes it** | 143 °C, at shunt R5 | **13.0 over** |

- **s59 is not that board.** Its own sum, `../enclosure/board.txt`, has 0.97 and says 95 °C at 15 and 28 A, but leaves out the parts' heat. With it, a first estimate says 104, at R5 (`s59_parts.py`, `s59_parts.txt`). The two models differ by 30 °C there at the same current (143 against 111); not explained.
- **What still rests on the old figures:** `SOLVED` in `../enclosure/air.py`, and through it the "older board" lines and checks of `layout.py`, `corners.py` and `case_air.py`. They pass, and should not be believed. The box's air was sized with them. See `../OPEN.md`, H37.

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
