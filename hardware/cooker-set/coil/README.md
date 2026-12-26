# Coil-winding package

Wind the cooker's coil at home: a printed jig, a practice former, the machined former's file, and the numbers to accept the coil by.
**Everything here is calculated or drawn. Nothing has been printed, wound or measured.**

| File | What it is |
|---|---|
| `BUILD.md` | One page: from wire to accepted coil |
| `ORDER.md` | What to buy |
| `print/*.stl` | Seven files for the A1, flat side down, no supports |
| `step/former_g11.step` | The former that stays in the cooker, for a machine shop |
| `step/jig.step`, `renders/` | The assembled jig, and pictures |
| `interface.json` | What the enclosure and glass must fit |
| `cad.py`, `check.py` | The source, and the checks (40 s): `~/.local/share/temper/cadenv/bin/python check.py` |

## The coil

14.47 inner and 7.46 outer turns, 21.94 in all, on ten 90 x 15 x 5 mm ferrite bars. The study modelled this winding directly:
**89.9 µH on its own, 84.6 µH inside an aluminium enclosure**. The stacked box has an earthed shield 21 mm under the bars, so expect about 85 in it and 90 on the jig.

## The jig

![jig](renders/jig.png)

- **A platter turns on a printed pivot** held to a shelf board by one nylon bolt. Felt pads carry it. You turn it by its corners.
- **The former fits only one way round.** The boss centres it, walls hold its four lugs, a pin fits its lead hole, four nylon screws hold it down.
- **A C-shaped ring guides the first turn**, which has no notches. The centre lead wraps round the boss above it.
- **Tension is on the spool:** a spring and wing nut squeeze it between two cones on felt. The wire only passes under a smooth pipe.
- **Counting:** an arrow on the platter passes a strip of tape; move a peg one hole each time. Rows 1 and 2 are the inner section, row 3 the outer.
  The notches are the real check: the count is right when all 208 are full.
- **Inductance can be read on the jig.** The nearest steel is 153 mm from the winding. Keep sheet metal 300 mm away: at 150 mm it takes about 1.6 % off the reading.

Printing: about 8 h 40 min and 310 g for the jig, 2 h 20 min and 70 g for the practice former (sliced for the A1 in PLA, 0.20 mm).

## The former

**The kept turn needs no change**, so the study's file is used as it is. `check.py` rebuilds it to 0.000 mm³.

| With the spare turn kept | Result |
|---|---|
| Notches | all there and open; the last turn sits at r 118.1 |
| Gap to the rim | 0.69 mm |
| Outer lead | drops just inside the rim with 0.15 mm to spare in a 3.6 mm sleeve, so the sleeve must not be thicker |
| Crossover | unaffected. Let it curve from the 67° spoke to the 103° spoke (34 mm radius), not in the sharp corner drawn |
| Centre lead | unaffected. It is the tallest point: 3.6 mm above the winding, 1.0 mm under the glass |

| Use | Route | Why |
|---|---|---|
| **The coil that cooks** | `former_g11.step`, machined from 10 mm **G11** | One maker (Gund) rates G11 at 155 °C continuous, against our 130 °C winding limit. Ask the shop for the rating of its own plate |
| **Practice, and the first inductance reading** | `former_practice.stl` in PLA or PETG, one piece | Same shape with notches 0.1 mm wider. **Never power it:** it would soften |

Resin is not recommended for cooking. Formlabs' High Temp resin is reported at 238 °C under light load only after an extra bake, but I found no long-term temperature rating,
and the 0.7 mm teeth would be brittle.

**Practise with ordinary insulated stranded wire, 2.0 to 2.5 mm outside.** Inductance depends on the shape, not the strands, so this
tests the turn count before the costly wire and the G11 are bought.

## Air from the jet plate

The former stands on the enclosure's G10 plate, whose 112 holes of 2.6 mm blow at the winding (`../enclosure/jet_plate.svg`).

- **The former, bars and lugs block none of them:** all 112 are clear over their full width, 47 under the inner section and 65 under the outer (none over the two live posts, since 2026-12-26).
- **The air can leave.** Each gap between two spokes is a closed pocket, so the air must go up between the turns: about 99 cm² of gaps against 5.9 cm² of jets.
  About 30 cm² of that is the open ring between the sections, so some air will slip out there without cooling much.
- **Keep it so:** glue only at the combs, never across the space between spokes. Tape left between turns blocks air; remove it.
- This checks the openings only. The temperature is the enclosure's estimate, 97 to 124 °C at 28 A, not checked here.

## Not settled

1. **Coil temperature at 28 A (143 W) is only the enclosure's estimate,** 97 to 124 °C. Start at 17.5 A with a thermocouple on the winding.
2. **The 41.5 µH pan limit was derived for 0.50 µF.** The same rule at 0.375 µF asks for 55 µH, and this coil should read about 50.
   The evidence that it still works is the firmware-loop run in `../tank/loop_check.txt`, not that rule. The specification needs re-deriving.
3. **Insulation of the centre lead:** up to about 445 V peak to the turns it crosses. The reviewer must accept the sleeve. The coil's sensor also touches a live part.
4. **G11 tracks easily when dirty** (Gund lists a typical index of 180 V). Keep food and water off; the reviewer should see this.
5. **Stock wire resistance:** 92 mΩ expected with the 430 and 300 mm leads, 102 at the maker's worst, limit 100.
6. **The bars' material is unproven** until measured. No seller of the exact size was confirmed.
7. **A coil that reads 85 to 87 µH on its own** works with one eighth capacitor, in C218 (`../tank/values_1800.txt`).
8. The capacitors are now on the power board s59, 0.35 µF in all. The coil itself is unchanged.
