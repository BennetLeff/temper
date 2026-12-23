# One power board for 1800 W: values, floor plan, cooling

2026-12-23. **On paper only: no circuit, no layout, nothing measured.** It replaces the separate capacitor board once it is laid out; until then the locked set stays as it is.

![Floor plan](floor_plan.png)

## Values chosen

| Item | Value | Why |
|---|---|---|
| Coil | 88 uH with no pan, 85 to 91 accepted | the coil already designed, expected near 90 uH in a wooden box |
| Capacitors | 0.35 uF: two groups of seven B32643H8104J000 in series, one group each side of the coil | best mix of H1 and H2 in `../tank/values_1800.txt` |
| Per capacitor | 4.2 A at the trip current | the maker allows 6.16 A; the house limit is 5.2 A |
| Spare places | one in each group | add one if the coil measures under 85 uH, leave one out of group A if over 91 uH |
| Coil current, wall limit | 28 A, 15 A by a wall-current sensor | |
| Lag limit | 30 degrees, now 45 | H2 needs it. **Relaxes a safety margin** |

**What it gives (firmware's own loop, ideal sensor):** the reference pan makes 1738 W typically and reaches 1710 W in 96 % of cases; 98 % of modelled pans reach 1200 W.
**H1 is met on paper except at the edge. H2 is not: about 2 % of pans still miss.** At 45 degrees only 59 % of the simulated pans reach 1200 W; at 40 degrees H1 is already as good as at 30.

## Floor plan (`floor_plan.txt`)

- 290 x 190 mm: the present outline with its missing 199 x 50 mm corner filled. No capacitor touches a part that stays.
- Move: line sensor U36 with R67 to R70, C3, C4, J6, H1, H2, H8, H10. Drop: J11, F2, R130. New places for J2, J5 and the bleed resistors.
- Recut: the inner planes round A1, the `l_filt` and `n_filt` tracks near B5, the `sw_a` pour near A2.
- The soft start does not fit; it stays in the mains lead, and so does the wall-current sensor.
- **The box must change:** the new corner runs to y 190, and the hob's wall is at y 157.

## Cooling (`cooling.txt`, `../heat-1800`)

- **Board:** 50 C air at 29 W/m2K on both faces leaves 8.7 C on the copper and 12.4 C on the parts. Underneath that takes about 6 m/s in an 8 to 10 mm gap: 19 to 24 CFM at about 40 Pa, plus a similar flow on top.
- **Heatsink:** needs its own duct. At 0.40 C/W it runs at 75 C and the transistors at 115 C with the present pads. Its maker gives 0.12 C/W at 100 CFM.
- The air runs from the transistor end to the capacitor end. A 120 x 38 mm fan is the likely size; none is chosen.
- **If switching is not clean, the transistors overheat without limit at this current.** The lag limit is what protects them, so lowering it needs the bench proof first.

## Not covered

Heat with the capacitors in their new places; the coil at 28 A in the box; the moved line sensor's insulation; stock of 14 capacitors per board; a real sensor's error and failure.
