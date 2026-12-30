# Damper across C39: a prepared remedy, not fitted

**Do not fit it unless a measurement asks for it.** s59 is ordered without it, and nothing on the board changes. Nothing here is built or measured. Sums, clearances in the 3D box and the drawing come from `damper.py` (`damper.txt`, `damper.svg`).

**What for.** Each time the bridge switches, C5 and C6 ring with the four small films C38 to C41 at about 1.6 MHz. If that is stronger than calculated, the films run too warm. A resistor with a capacitor in series across C39 takes the ring's energy out.

**When.** Either of these:

- `BENCH-S57.md` F2a gives over 350 twice **and** the electrical reviewer, who has then seen the picture, asks for it. Until then: no step over 17.5 A in the coil. The figure alone does not order it.
- In `MAINS-S57.md` part 3, one of C38 to C41 is over 20 °C above its air. Until it is fitted: no higher step.

| At 29.4 A, by the sums | Without | With |
|---|---|---|
| Hardest worked film | 5 A, 20 °C of warming; 41 in the worst case tried | 3.5 A, 10 °C (5 to 12 for 60 to 200 nH) |
| C5, C6 | 17 °C | 12 °C |
| Heat in the damper's resistors | - | 3.5 to 4.2 W |

## Parts

| Part | Number | From the maker's sheet | Here |
|---|---|---|---|
| 2 capacitors 0.22 µF **one after the other,** 0.11 µF together | TDK **B32652A6224K000** | [TDK, June 2026](https://www.tdk-electronics.tdk.com/inf/20/20/db/fc_2009/MKP_B32651_658.pdf): 630 V DC, 6.8 A at 100 kHz for 20 °C of warming, 110 °C, 9 x 17.5 x 18 mm, pins 15 mm apart (pages 14, 36) | up to 288 V at the over-voltage trip, which one alone can hold; 2.9 A through both |
| 4 resistors 2.0 Ω side by side, 0.5 Ω together | Vishay **PR02000202008JR500** | [Vishay 28729](https://www.vishay.com/docs/28729/pr010203.pdf): metal film, 2 W at 70 °C, 75 °C per W, hottest point 220 °C at most, coating UL 94 V-0 (pages 1, 8) | 0.9 to 1.1 W each: 148 °C at most, 160 with one off |
| Plate | G10 or FR-4, 1.6 mm | - | the drawing |
| 2 nylon hexagons M3 x 10, male and female; one nylon M3 screw | | - | under the plate, at H7 and H9 |

- **Why the two capacitors in series:** if one shorts, the other still holds the bus, and no current runs through the resistors but the ring's. Side by side, as this page had it until 2026-12-29, one short put the whole bus on them: about 600 A. By the sums 0.11 µF works as well as 0.44, and bears longer wires.
- **Resistors:** Vishay's curve (page 13) gives a 1.2 Ω one 1.35 times its resistance at 1.6 MHz. All of that taken as inductance adds 27 nH; counted. Not wirewound.
- TDK's current curves end at 1 MHz: 4 A for 20 °C at 1.8 MHz is assumed.

## Where

![Drawing with sizes](damper.svg)

**On its own plate, 10 mm over the board, right of the transistors' clamp bar.** The place this page gave before, x 88 to 122 and y 12 to 31, is not free: that bar, earthed metal, hangs there.

| Checked against the box in 3D | mm | Asked |
|---|---|---|
| Resistors to any part of board or box, to the capacitors and the plate | 10.1 | 10 |
| Bare parts and wires to the earthed heatsink, bar, bar screws, shield | 9.4 | 8 |
| **The two posts to the clamp bar** | 6.3 | 6, and a sleeve; parts of the board itself stand 2.6 from it |
| Plate to the nearest part of the board; of the box | 4.0; 2 or more | 2 |
| Free up to the plastic roof | 21 | - |

- **Warmth.** The board there is 90 to 100 °C, so nothing of the damper touches it. In air of 69 °C, the most allowed beside C38 to C41, the capacitors come to 85 °C, of 110.
- **Held against shaking:** about 20 g on two nylon hexagons, H7 and H9. H9 carries the box's tray too: cut its 50.4 mm stack in two, 10 below the plate and 38.8 above. The capacitors stand with their pins through the plate and a bead of neutral-cure silicone round the foot; the rails go through it at both ends.
- **Wires:** 139 nH by their shape, 166 with the resistors' most. Up to 200 works. A second centimetre between the two wires costs more than their length: keep them side by side.

## By hand

1. All off, both plugs out, bus under 5 V, 60 s waited, and the meter on C39's own pins. Board out of the box.
2. Take C39 out. The holes sit in thick copper: a 100 W iron with a wide tip, preheat to about 100 °C, solder sucker. **Do not pull:** a torn hole ends the board.
3. Solder a post of 1.0 mm tinned copper wire, 14 mm high above the board, into each hole (1.2 mm). Wet through to the top side. PTFE sleeve over all of it but the joints.
4. New C39: its pins wound once round the posts and soldered, its body about 6 mm above the board. A drop of neutral-cure silicone under it.
5. Saw and drill the plate. Build it on the bench: capacitors, the two rails with the resistors between them, 12 mm over the plate, the wires as drawn, in PTFE sleeve.
6. **Every wire tied to the plate in two places** with nylon thread or ties through 1.5 mm holes. One that comes loose could bridge the bus.
7. Meter, before it is joined: 0.45 to 0.55 Ω from rail to rail; 0.10 to 0.12 µF from the red wire to rail 1. 0.22 means one capacitor is shorted.
8. Screw it on, then the two wires to the posts, side by side all the way. Tug at each part. No short from C39.1 to C39.2.

**Every part of it is HOT: live at mains.**

## If something in it fails

| What | Then | Who notices |
|---|---|---|
| One capacitor shorts | the other holds the bus; it still damps (0.22 µF: film 13 °C) | nobody. **Repeat the meter check of step 7, one wire off, whenever the box is open** |
| Both short | about 400 A through the resistors, then the mains until F1 opens. **They will probably burst.** Two faults; not tested | F1 |
| A joint or a resistor opens | one resistor: still damps. A wire: the ringing is back as before | **nobody but the thermocouples** on C38 to C41 or a new F2a. So their limits go on applying |
| A wire comes loose | it may bridge the bus: as both shorted | F1. That is why each is tied twice |

**The pieces of a burst resistor:** the plate is under them, the box's plastic roof 25 mm over them, and the box is closed all round but for its grilles. Lacquer and splinters of a few tenths of a gram: the box should hold them. That is judgement, not a test. The nearest things they can hit are plastic cases (PS2, C201) and the board. After a blown F1 the cooker stays off until the box has been opened.

## Afterwards

- `BENCH-S57.md` A2 and the insulation test again, then F2a: by the sums the ringing now lies near 1.7 MHz and is down to 37 % in 1.5 µs instead of 2.8. Over 2: the wires are too long or something is open.
- `TRIP-TEST.md`: with both trips dead 482 A could flow at 95 V, 481 without the damper; the transistors' limit is 495. Damper before that test, or its row 6 again.
- `MAINS-S57.md`: the thermocouples on C38 to C41 stay, one more on a damper capacitor (20 °C over its air) and one on the board under the plate (100 °C): the plate slows the air there.
- `tank/bus_caps.txt` and the host tests take the bus as 18.36 to 22.44 µF; with the damper up to 22.6. `test_k1_open wide` passes to 22.9.
- If it is needed at all, the next board revision gets a place for it.

**If this is too much for a first cooker:** stay at the last step that kept the films within 20 °C, until that revision.
