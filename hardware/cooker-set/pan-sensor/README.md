# Pan sensor S1: the sprung tip through the drilled glass

A 9 mm titanium cap with two platinum chips stands 1.0 mm over the glass on a soft silicone ring glued into the hole. A spring holds it against the pan. **Not made, not measured: every number here is calculated.** It is not used before the oven test and the bench test of [TESTS.md](TESTS.md) pass. It replaces the study in `../sensor-c1`; the flat sensor under a solid glass stays for stage 1.

![section](section.png)

- `sensor.py` every part and jig as a solid (sizes in its first block); `step/`, `stl/`. `check.py` tries it in the box, lets water fall through its drains, measures bare joints to the metal cap and the distances to the coil; `fit.txt`. Sixteen planted faults.
- `crimps.png`: how the crimps lie. `drawings/` stem, head, cap, hole. `wiring.csv`, `wiring.png`: every wire to its contact. `study/`: heat, coil field (runs from this folder alone), ring, ageing, `hand.py` (crimps, rim bead). [BUILD.md](BUILD.md), [BUY.csv](BUY.csv), [TESTS.md](TESTS.md).
- **Hand-made where it can be:** the stem from 8 mm PEEK rod with a drill and a file; the head printed in PEEK by a service. No contact boards. **About $490 for one, $640 for three** (of that $140 and $260 are guesses; test ovens and block not in it).

**Second chip.** Controller input J9 belongs to the Pt1000 in the tip. Its plug is made and labelled, and **stays out of J9 until the software reads it:** the software only shows its reading and steers nothing by it. **Until then nothing over 100 C.** The software must take off its two thin wires, 10.8 ohm or 2.8 C, by the figure measured in ice. The food probe gets a small module of its own.

## What it holds on to: glass hole, jet plate, coil's middle
Nothing in it depends on the outer case. **The case must give it** (heights from the glass's underside, down is minus; angles with 0 at the box's right):

| | Needed |
|---|---|
| Glass | 3.8 to 4.3 thick; hole 18.0 to 18.5, chamfers 0.5 on both faces, middle within 0.5 of the coil's axis. **Hole and the jet plate's eye on one axis within 0.2** (`centre_plug` holds them while the glass is glued). Cap and ring go in while the glass is still loose |
| Above the glass | nothing within 25 of the axis; the cap stands 1.0 up |
| Jet plate's top face | -13.0 +-0.3, 3.2 thick (rings of film, 0.13 each, between head and shell take up the rest). Hole 38.4 with three notches 9.0 wide to radius 21.9, at 0, 120, 240 degrees |
| Free round the axis | radius 22 from the glass to the plate; radius 24 from the plate to -22; radius 15 from there to -32. Lowest part -30.0 |
| Mica or felt under the glass | hole 34 or more |
| Coil's live metal | 25 or more from the axis at the glass, and 8 from every part of the sensor and its cable, **also when a coil lead comes off its screw:** tie the leads down |
| Way for the cable | 5 x 3 from radius 15 at -27.4, any direction (turning the jet plate's notches turns it; toward the front now), 8 from live metal |
| Access from below | with the top off and stood on edge: a clear 60 round the axis, a hand's room under it. The sensor goes up, turns 60 degrees, drops, and is locked by one screw |
| Air round the holder | 130 C at most; the shell then reaches 127, 139 at a 300 pan |
| What gets past the ring | drips from three holes at radius 9 to 12: an earthed surface with a way out must lie under it |
| Rim bead | at radius 15; held by an ear of this sensor's PEEK head, 201 C at a 260 pan, 227 at 300. Not by nylon: that melts at 187 |

## For the person who cooks
To go into the instructions, word for word: **"Press the sensor cap after wiping. It must spring back."** Wipe with a damp cloth, cooker off and cold.

Why: sugar or sauce that burns in the ring round the cap can hold it level with the glass [calculated; the rig's test 7b tries it]. The spring lifts with 1.5 to 1.8 N there, burnt sugar may hold with ten times that, a finger is stronger. A cap held down still reads a flat pan well, but a hollow one late, up to 13 s. If it does not come back after a second wipe with warm water, do not cook on it.

## Numbers
| | Calculated | Limit |
|---|---|---|
| 63 % of a step | 0.3 s on clad, 1.2 s on rough iron; badly made 1.7; a whole degree out of true 1.9 | 3 |
| Differences between pans | 1.12 K; cold draught, wet wool and a pan bent up 0.5: 1.67 | 2 |
| Fixed correction | add 1.27 K at 250, in proportion to (pan - surroundings); then -0.6 to +1.7 K left. **Only for a sensor that has passed the absolute limits of TESTS.md, B** | |
| Stem filed by hand | pin 1.4 instead of 1.2 thick: reading unchanged within 0.01 K. Dome radius 2.5: the pan turns the cap with 1.3 times the moment needed at 0.2 off the axis, **1.12 at 0.3, not enough at 0.4** (2.0 as drawn). So at most 0.3, measured with a dab of marker (BUILD step 12) | over 1 |
| Thin wires, 55 mm, 5.4 ohm each | reads 0.4 C low, steady; measured in ice in the cooker, on J3, and put into the software (TESTS.md, B). The board's own over-heat trip moves from 310 to 316 C, up to about 328 with its parts' tolerances: **after a trip the ring is changed** (its rubber is good for 315 for a short time) | |
| Coil's own heat | up to +0.4 K on rough iron | |
| Force on the pan | 1.5 to 2.4 N | 1 to 3 |
| Comes back up | 0.41 N spare with the ring four times stiffer than new | over 0 |
| Metal cap to live coil | 23 straight, 39 in steps through the spring; sensor circuit 10.7 (rim bead to winding) | 8 |
| Hottest | chips and crimps 259 at a 260 pan, 299 at 300 | crimps over 1000 |
| Bare crimps, drawn 0.77 wide as they come out when pressed flat | 0.23 to the metal cap with film between, which reaches 0.2 past them; 0.14 to each other; 0.13 to other leads | 0.15; 0.2; 0.1; 0.1 |
| Rim bead | its silicone pillow is its spring: tip set 0.3 over the glass's underside, pressed on with 1.0 N, 0.3 N when set 0.1 low and half its squeeze is forgotten. **0.1 mm of air would make it read 15 C lower**, on the unsafe side for the glass's own limit; a paper strip and the bench test find it | touches |
| Head in the shell | a tongue lets it in at one angle only; 14 degrees round, all three drains were shut | 1.2 of play |
