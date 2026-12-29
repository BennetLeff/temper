# Build sheet: wire to accepted coil

All expected values are calculated. Write down what you measure. Nothing here is connected to mains.

**Make the practice coil first** (steps 1 to 8, plain stranded wire, taped, not glued). If it reads 85 to 96 µH, buy the Litz wire and the G11 former and repeat.

1. **Jig.** Glue two battens under a 900 x 300 x 18 mm board. Drill 6.5 mm for the pivot, 150 mm from one end on the centre line, and 8.5 mm for the rod, 620 mm further along.
   Bolt the pivot down with the nylon M6. Stick eight 16 mm felt pads under the platter: four in the middle of the sides, four just beside the corner screw holes. Wax the board.
   Screw the gate posts down with the pipe through them, 300 mm from the pivot, 113 mm apart inside, the right-hand one flush with the board's right edge (seen from the platter, looking at the spool).
2. **Spool.** On the rod, from the board up: felt, cone, spool, cone, felt, washer, spring, wing nut. A nut inside the lower cone locks the rod to the board.
   Tighten until a luggage scale reads **0.5 to 1.0 kg** as the wire pulls off steadily.
3. **Wire and bars.** Measure the wire in five places: up to 2.45 mm fits. Over 2.5 mm, stop and have the former re-cut. Each bar must be 15.0 x 5.0 mm within 0.15.
   **One bar is 75 long, not 90:** cut 15 off with a diamond disc, wet, and smooth the edge. It goes at the -77 degree spoke, the one with the short channel.
   In the printed practice former the thin ring between the spokes hangs free over 36 mm: print it with support there, or accept some sag downward; its top must stay level with the spokes.
   Glue the bars in from below with 200 °C silicone and let it cure (tape for practice).
4. **The centre lead first. It cannot be reached later, and a lead broken at the slot means a new coil.** Practice coil too, with the same tube. Its way, from below: `renders/lead.png`.
   - **Tube:** solid PTFE, AWG 11, standard wall, one piece 340 mm long. Measure it: 3.6 mm outside at most. If the wire will not go in, AWG 10, picked for 3.6 or less. **Try it first on a scrap of the real wire:** once round a 24 mm rod, 90 degrees. A kink, a white crease or a flat: stop, this lead needs another tube. Empty tube of this kind kinks at 12 mm; the wire inside must hold it open.
   - **It must be etched outside, for silicone: bought so.** Silicone does not stick to plain PTFE, and nothing shows that sanding helps. The etched side is brown; keep it dry and out of the sun until it is bedded. Slide it on until its upper end is 600 mm from the wire's end.
   - Sand the slot's edges round, 0.5 mm, above and below. Nothing sharp may touch wire or tube.
   - Former upside down. Push the end down through the slot beside the hub and lay the tube in its way, out between two bars. The tube's top end comes level with the winding.
   - **Bed it in 200 °C silicone:** the whole slot beside the hub, and the block near r 60. Fill the tube's top end 5 mm deep, and close over tube and wire together, so no water can creep in. Nothing may stand up over the former's top or down below its underside. Let it cure a full day before winding.
   - **Test the tube now, before anything is wound:** wrap it in a cloth wet with salt water from the slot's mouth to 50 mm short of the wire's end, foil round that, 500 V DC from wire to foil: 100 MΩ or more. Rinse with clean water and dry. This finds a cut or a kink; it cannot be done once the coil is wound.
   **Then mount, with the platter lifted off its pivot.** Put the tail down through the platter's slot and set the former on: it seats one way only. Turn both over, lay the tail once round in the groove, tape it every 50 mm. Fit four nylon M3 screws, put the platter back, then the C-shaped ring. The platter must still turn freely.
5. **Start.** The wire comes up out of the slot at -41 degrees, heading counter-clockwise. Pull it with 1 kg first: neither tail nor tube may move.
   The second turn goes outside the small teeth at the -113, -77 and -41 degree spokes. Without them a tight wire cuts the corner there and lies on the lead.
   Work on the right-hand side of the platter, where the wire arrives.
   Put tape on the board beside the platter's arrow.
6. **Inner section.** Turn the platter clockwise. Press the wire home beside each comb with the fork, never a fingernail. Tape every second spoke.
   Move the peg each time the arrow passes the tape. After 14 passes and about half a turn, every inner notch is full.
7. **Cross over and finish.** Curve gently out from the last inner notch to the first outer one at the next spoke. Fill every outer notch: 21 passes and nearly a full turn. Leave **400 mm** of lead (310 needed).
8. **Measure on the jig**, at 10 to 100 kHz, tools and phone 300 mm away. Compare with the table.
9. **Glue.** A dab of 200 °C silicone at every comb and along the first turn. No glue or tape in the spaces between spokes: air must pass there. Cure, remove all tape, lift the ring off, undo the screws. **Free the tail before you lift:** untape it under the platter, draw it out of the groove, then lift the coil straight up while the tail follows through the slot.
10. **Leads.** Both in the solid PTFE tube of step 4. No woven sleeve: leaked water stands 1.7 to 6.1 mm deep round them, and glass fibre soaks it up. Centre lead: its tube is already on, unbroken from the winding to the lug. A second, wider tube goes over that one, from the post up to the underside of the jet plate (up to 6 mm outside fits the 12 mm hole), tied to the lead at both ends. **No lead may lie on top of the winding.** Outer lead: down just inside the rim, silicone in its tube's top end too. **When both are sealed into the jet plate and cured, stand 8 mm of water round each hole for an hour (up to 6.1 can stand there), before any wire is connected: not a drop may come through.** Dry it well.
    Bends 12 mm or gentler. Cut to reach the terminals: about **300 mm** for the centre lead and 310 mm for the outer in the stacked box (`../enclosure/layout.py`, part 6); cut them only against the finished box. Strip in the solder pot, crimp M4 rings. Test the method on two 1 m scraps first: each at most 9.9 mΩ.
11. **Accept.** Coil on a cardboard box, 300 mm from metal, then with the pan on 4 mm glass held 13 mm above the underside of the bars.

| Check | Expect | Accept |
|---|---|---|
| Notches | 211 full | all |
| Centre lead | in the slot and the block it does not move under a 1 kg pull; nothing lies on top of the winding | both |
| Inductance, no pan, 10 to 100 kHz | 89.9 µH | **87 to 96**; 85 to 87 with one more capacitor |
| With the cast-iron pan, at 100 kHz (the DE-5000 cannot read near 40) | below its 40 kHz value, which should be about 50 µH (43 to 67) | 41.5 or more at 100 kHz passes. Lower: measure near 40 kHz by resonance with a known capacitor before rejecting |
| With the pan ÷ no pan, both at 100 kHz | about 0.5 | 0.4 to 0.77; outside that, measure near 40 kHz |
| DC resistance, four-wire, 25 °C | 92 mΩ | 100 or less |
| AC resistance at 40 kHz, ring-down | about 96 mΩ | **105 or less,** after taking off the ring-down capacitor's own loss. The cooling is worked out for 149 mΩ hot, and a coil at 105 cold gets there. Take that loss from the capacitor's sheet as 22.6 Ω x its loss factor: 0.001 is already 23 mΩ, so use a polypropylene part and state the figure |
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
