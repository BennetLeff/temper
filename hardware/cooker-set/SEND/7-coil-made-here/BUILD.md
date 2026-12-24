# Build sheet: wire to accepted coil

All expected values are calculated. Write down what you measure. Nothing here is connected to mains.

**Make the practice coil first** (steps 1 to 8, plain stranded wire, taped, not glued). If it reads 85 to 96 µH, buy the Litz wire and the G11 former and repeat.

1. **Jig.** Glue two battens under a 900 x 300 x 18 mm board. Drill 6.5 mm for the pivot, 150 mm from one end on the centre line, and 8.5 mm for the rod, 620 mm further along.
   Bolt the pivot down with the nylon M6. Stick eight 16 mm felt pads under the platter: four in the middle of the sides, four just beside the corner screw holes. Wax the board.
   Screw the gate posts down with the pipe through them, 300 mm from the pivot, 113 mm apart inside, the right-hand one flush with the board's right edge (seen from the platter, looking at the spool).
2. **Spool.** On the rod, from the board up: felt, cone, spool, cone, felt, washer, spring, wing nut. A nut inside the lower cone locks the rod to the board.
   Tighten until a luggage scale reads **0.5 to 1.0 kg** as the wire pulls off steadily.
3. **Wire and bars.** Measure the wire in five places: up to 2.45 mm fits. Over 2.5 mm, stop and have the former re-cut. Each bar must be 15.0 x 5.0 mm within 0.15.
   Glue the bars in from below with 200 °C silicone and let it cure (tape for practice).
4. **Mount.** Drop the former on: it seats one way only. Fit four nylon M3 screws, then the C-shaped ring.
5. **Start.** Leave **600 mm** of lead (430 needed). Wrap it backwards round the boss, about four times, and pinch the end in the slot. Lay the wire where the ring's guide begins, heading counter-clockwise.
   Work on the right-hand side of the platter, where the wire arrives.
   Put tape on the board beside the platter's arrow.
6. **Inner section.** Turn the platter clockwise. Press the wire home beside each comb with the fork, never a fingernail. Tape every second spoke.
   Move the peg each time the arrow passes the tape. After 14 passes and about half a turn, every inner notch is full.
7. **Cross over and finish.** Curve gently out from the last inner notch to the first outer one at the next spoke. Fill every outer notch: 21 passes and nearly a full turn. Leave **400 mm** of lead (310 needed).
8. **Measure on the jig**, at 10 to 100 kHz, tools and phone 300 mm away. Compare with the table.
9. **Glue.** A dab of 200 °C silicone at every comb and along the first turn. No glue or tape in the spaces between spokes: air must pass there. Cure, remove all tape, lift the ring off, undo the screws, lift the coil out.
10. **Leads.** Sleeve both (200 °C, rated 1.5 kV or more, at most 3.6 mm outside). Centre lead: back 30°, out over the inner turns, down in the gap. Outer lead: down just inside the rim.
    Bends 12 mm or gentler. Cut to reach the terminals: about **290 mm** for the centre lead and 310 mm for the outer in the stacked box (`../enclosure/layout.py`, part 6); cut them only against the finished box. Strip in the solder pot, crimp M4 rings. Test the method on two 1 m scraps first: each at most 9.9 mΩ.
11. **Accept.** Coil on a cardboard box, 300 mm from metal, then with the pan on 4 mm glass held 13 mm above the underside of the bars.

| Check | Expect | Accept |
|---|---|---|
| Notches | 208 full | all |
| Inductance, no pan, 10 to 100 kHz | 89.9 µH | **87 to 96**; 85 to 87 with one more capacitor |
| With the cast-iron pan, at 100 kHz (the DE-5000 cannot read near 40) | below its 40 kHz value, which should be about 50 µH (43 to 67) | 41.5 or more at 100 kHz passes. Lower: measure near 40 kHz by resonance with a known capacitor before rejecting |
| With the pan ÷ no pan, both at 100 kHz | about 0.5 | 0.4 to 0.77; outside that, measure near 40 kHz |
| DC resistance, four-wire, 25 °C | 92 mΩ | 100 or less |
| AC resistance at 40 kHz, ring-down | about 96 mΩ | **115 or less,** after taking off the ring-down capacitor's own loss. The cooling was worked out for 165 mΩ hot, and a coil at 115 cold gets there; the old limit of 193 allowed far too much heat. Take that loss from the capacitor's sheet as 22.6 Ω x its loss factor: 0.001 is already 23 mΩ, so use a polypropylene part and state the figure |
| Winding to bars, 500 V DC | | 100 MΩ or more |

**If the inductance is off.** Every reading here is the coil **alone on a cardboard box**. Over the shield it falls to 0.944 of that (84.9 for 89.9, `../enclosure/stack_field.txt`), and that is the value in `../tank/values_1800.txt`.

| Reading | Do this |
|---|---|
| Far low, and resistance reads high at 40 kHz | Suspect two turns shorted. Find it; do not use the coil |
| About 7 or 9 low | Suspect a missed inner or outer turn, or a missing or cracked bar |
| 85 to 87 (80 to 82 in the box) | Keep the coil and fit one eighth capacitor, in the empty place C218. Calculated: full power as before, 94 to 96 % of pans reach 1200 W, 2 % trip |
| 87 to 91 | Nothing: seven parts in each group |
| 91 to 96 | Usable, but the reference pan reaches 1710 W less often. Unwinding half a turn from the outside takes off about 4.4 µH |
| Over 96 | Unwind half a turn from the outside (-4.4 µH) and measure again |
| Under 85 | Do not use it. No more turns fit; check the bars, then ask for a new design |

First power: 17.5 A limit, stop at 130 °C on the winding, no aluminium pans, and only through the procedures in `firmware/components/power/`.
