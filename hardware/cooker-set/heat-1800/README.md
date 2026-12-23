# Can the power board take 1800 W? Yes on paper, with strong air on both faces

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
- **Not covered:** the board solved is stage 55, the parent of s57 and s58, which moved a few holes and pours; the heatsink at 1800 W; the coil; the box.
- The model leaves out the capacitor limit: the five on the board are good to 24 A, and the 28 A type cannot be bought (power-stage DECISIONS 70). See OPEN.md, P2.
