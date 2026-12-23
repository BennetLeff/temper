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

## Floor plan (`floor_plan.txt`: all checks pass)

290 x 226.5 mm. Chosen against `../REQUIREMENTS.md`, not by taste:

| | Front corner filled only | **Front corner and rear strip (chosen)** |
|---|---|---|
| Capacitors for 1800 W (H1, H2) | on the board | on the board |
| Soft start (H3) | hand-wired relays, resistor, fuse in the mains lead | on the board |
| Wall-current sensor (H1, H3) | loose, wired in | soldered; the live lead passes through it |
| Line sensor | low-voltage strip 187 mm long beside the coil circuit | beside the existing low-voltage area; a thin mains-side pair instead |
| Mains filter capacitors | far corner | beside the inlet and an earth terminal |
| Size | 290 x 190 mm | 290 x 226.5 mm, still inside JLCPCB's 460 x 500 |

- **Rear strip:** 160 x 36.5 mm of free space right of the heatsink, behind the inlet.
- **Soft start, simpler than `../soft-start`:** main fuse, then 33 ohm and a 1 A fuse in series, bridged by one 30 A relay (Hongfa HF105F-1/024D-1HST, C2976774, UL file E134517, 24 V coil 0.9 W; 1281 at JLCPCB on 2026-12-23) driven straight from the board's own 24 V supply. That supply is on the mains side, so the coil needs no safety insulation.
  It closes only once the 24 V is up, by when the bus has charged: about 188 V peak (`../soft-start/soft_start.txt`, 50 ms row) against 217 V allowed. If the bus is shorted the 24 V should never come up and the 1 A fuse opens. To be simulated with the real supply.
- **Safety change for the reviewer:** the two-pole mains relay goes. The thermal cutoffs, in series on J3, instead remove the board's 24 V: the transistors stop and the relay opens, but the board stays connected to the mains.
- **Wall-current sensor:** Talema AC1020, 20 A, 1000:1, 4 kV rms, 9.5 mm hole; stock and its pin positions not yet checked.
- Dropped: J11, F2, R130. Old copper to recut: see `floor_plan.txt`.
- **The box must change:** the front corner runs to y 190, and the hob's wall is at y 157. The soft start and capacitor board spaces beside the power board become free.

## Cooling (`cooling.txt`, `../heat-1800`)

- **Board:** 50 C air at 29 W/m2K on both faces leaves 8.7 C on the copper and 12.4 C on the parts. Underneath that takes about 6 m/s in an 8 to 10 mm gap: 19 to 24 CFM at about 40 Pa, plus a similar flow on top.
- **Heatsink:** needs its own duct. At 0.40 C/W it runs at 75 C and the transistors at 115 C with the present pads. Its maker gives 0.12 C/W at 100 CFM.
- The air runs from the transistor end to the capacitor end. A 120 x 38 mm fan is the likely size; none is chosen.
- **If switching is not clean, the transistors overheat without limit at this current.** The lag limit is what protects them, so lowering it needs the bench proof first.

## Not covered

Heat with the capacitors in their new places; the coil at 28 A in the box; stock of 14 capacitors per board; a real sensor's error and failure.
