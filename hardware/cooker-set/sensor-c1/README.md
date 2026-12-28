# C1: the sprung pan sensor, fitted to this box

**Replaced by [../pan-sensor](../pan-sensor/README.md). Kept as the study it came from; do not order from here.**

**Drawn and checked on the computer, 2026-12-24. Never made, never measured.** The first cooker uses a flat sensor and stops at 100 °C; this one is for 100 to 250 °C.

A silicon nitride disc, 8 mm across, stands 0.6 mm above the glass on a spring and touches the pan. A Pt100 chip is glued under it. A second sensor, a glass bead, touches the glass's underside beside it.

| File | What |
|---|---|
| `cartridge_r3.py` | the sensor study's model, unchanged (from `output/temper-sensor-r3`, which is not in git) |
| `c1.py` | this box's version, its checks against the box's parts, and the files in `step/`; result in `summary.txt` |
| `eye.py`, `eye.txt` | field in the coil's middle, over this shield |
| `drawings.py`, `drawings/` | one sheet a part, and the drilled glass |
| `study/` | the study's results, tolerances, decisions and parts list. Where it speaks of a carrier, a strain relief, 74 mm or a Micro-Fit plug, this page wins |

## What changed from the study

- The carrier is now the box's jet plate: 38.4 mm hole, three notches, one blind dimple. It sits 0.2 mm nearer the lugs than the study's carrier did.
- The body ends 30 mm under the glass, not 32, and is closed by a plain plug. The six wires leave through a slot in its side, potted, toward the front.
- The key that holds the wave spring's gap is 0.4 mm high, not 1.0: the old one met the plate during the twist. **Ask the spring maker whether 0.4 holds the gap.** If its ends ever touch, the spring is a closed turn round the coil's field: about 29 W of heat with no pan and 10 W with one (hand estimate), so it must not be able to close.

## Fitting it

Before the glass is bonded: put the sensor on its wave spring into the jet plate from above, wires first, press it 0.5 mm down and turn it 60 degrees until its bump finds the dimple. Then bond the drilled glass; its underside presses the sensor's rim. **To replace the sensor the glass must be cut free.**
Wires run under the jet plate to the front, out through the skirt's notch, to the same plugs as the flat sensor's: J3 (four wires) and J12 (the bead).

## Open

| What | Why it matters |
|---|---|
| Chip glue | Must live at 260 °C. **Candidate: Resbond 920**, 3000 °F in continuous use, 15 BTU in/h ft2 °F = 2.2 W/m K (1.5 needed), 4.5 per million per °F ([maker's sheet](https://www.galindberg.se/storage/9B4E24342E76F3063BE747C88D1E81F204A56E0C6892BDD339C42D1BA4F5FAAA/0bc230cf9f3d4ab59e5d709a4d1e1903/pdf/media/dc88b92335d84d2aad988faf4e77731d/Cotronics%20919%20920.pdf)). It is brittle, 450 psi in bending, and the disc grows less than half as much: heat-cycle it first |
| Disc to post | Ceramic on polyimide at 260 °C. **Candidate: Momentive RTV106,** a red silicone paste: 260 °C continuous, 315 °C for short times, 400 % stretch, food contact by 21 CFR 177.2600 and NSF 51, sticks to glass and ceramic without primer ([data sheet](https://www.momentive.com/content/dam/momentive/en-us/products/tds/snapsil/snapsil-rtv100-series.pdf), read). It has no margin at 260 for long use, polyimide is only covered by "some rigid plastics", and it gives off acetic acid, bad for copper, until cured: cure it a week before the chip's wires go in. Test it on scraps, 100 cycles to 260 °C |
| Glass | 4.00 ± 0.03 at the hole. Any other thickness moves the disc by the same amount: remake the post |
| **Seal against spring** | **Proposed 2026-12-24, not drawn or tried:** no squeezed ring. Fill its groove with the same RTV106 as the glass goes on, and let it cure there. It then needs no force, so the rim meets the glass and the height is right. Nothing is lost: the glass must be cut free to replace the sensor anyway. Why the ring fails: The rubber ring under the glass needs roughly 60 to 200 N to squeeze as drawn; the wave spring gives 3 to 15 N (handbook estimates). The rim would then not reach the glass and the disc would stand lower than 0.6 mm. Needs a softer seal or a stiffer spring before anything is made |
| Software | Locked: `../PARITY.md`, Q5 |
| Its wires | About 142 mm unsupported under the jet plate, in the space the live coil leads cross: tie them, then measure the distance |
| Leak round it | The 1 mm under its flange lets some of the coil's cooling air past; not in the airflow estimate |
| For the reviewer | The wave spring is 8.1 mm from the ferrite (in the study 7.4 from the coil's lead): loose metal, touching no wire, 13 mm in two steps. A person's pan touches the disc: ceramic, then chip and wires on the 24 V side |
| Patents | `../../../output/temper-sensor-r3/PATENTS.md` on the main computer: counsel's items, only if it is ever sold |
