# Does every part fit the power board?

`check.py` measures every pad, hole and body on a board file and compares them with the maker's drawing.
`lands.tsv` holds one line per dimension: drawing value, page, source, SHA-256, whether that page was opened, and the value on s57.

```
K=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
$K -B check.py BOARD.kicad_pcb [--bom bom.csv] 2>/dev/null     # 1 second
$K -B check.py BOARD.kicad_pcb --self-test 2>/dev/null         # 3 seconds, changes only a temporary copy
```

Exit 0: everything fits. Exit 2: only unverified lines are left. Exit 1: a misfit, a marginal hole or a part without a line.
Parts are found through the order BOM (default `../power-s59/fab/bom-jlcpcb-order.csv`), so a new part number fails until it has lines.
A renamed net fails its "pins and nets" line: look at the pins again, then update the line.

## Result on s57 (2026-12-23): exit 1, do not order

446 footprints: 374 parts and 72 test points, fiducials and mounting holes. All 374 parts have lines; 0 coverage gaps; 1312 measurements.
**369 parts fit, 2 misfit, 3 marginal.** (On s58 all 374 fit.) The self-test passes: it catches moved pads, shrunken holes, a reversed
capacitor, overlapping bodies, a missing line and an unopened drawing, and it accepts L1 at 19.5 mm with 3.0 mm holes.

| | Part | On the board | On the drawing | Fix |
|---|---|---|---|---|
| **Misfit** | L1 B82726S2243A020 | rows 25.0 apart, holes 2.5 | rows 19.5 ±0.5, pins 2.0 ±0.1 | rows 19.5, holes **3.0** |
| **Misfit** | RV1 TMOV20RP175E | both holes in one line | lead 2 sits 1.5 to 4.0 mm to one side | move hole 2 sideways by 2.75, or bend the lead by hand (the check then still fails, on purpose) |
| **Marginal** | PS2 MPM-20-24 | holes 1.5 | pin 1.04, pitches ±0.5: needs 1.83 | **1.9** |
| **Marginal** | J1 Phoenix 1714971 | holes 1.3 | pin 0.9 square: needs 1.36 | **1.5** |
| **Marginal** | J6 Phoenix 1704004 | holes 1.4, 15.24 apart | pin 1.1 x 0.8, 15.2 apart: needs 1.48 | **1.6** |

J2 and J5 (Würth 7466004R) were opened later the same day: hole 5.2 and land 8.5, as on the board.
[FIRST-ANSWERS.md](FIRST-ANSWERS.md) explains the hole sizes and the 16 V capacitor. 16SVPK220M already has lines, so it passes once it is in the BOM.

## Fits, but know this

- **D3, D17:** `check.py` does not measure lead forming.
- **s59 R2 (2026-12-29):** new lines for K2, F4, R153, C183, D21, J16 (4 ways), J18, J19, L1's 20 A type and Nexperia's 74LVC1G17GV, each from the maker's drawing; 401 parts, all match. NT1 is copper, not a part.
- **s59 R3 (2026-12-29):** three lines for each of the ten kinds of copper bar: its pads reach past the ends, it rests on both, they are wider than it. The maker's sheet names only some of the lengths in its table, the others by the type code alone, and gives no tolerance and no land. 432 parts, all match.
- **D6 to D9 (2026-12-30):** RB058LAM150TR from ROHM's drawing, page 5; same land as PMEG6030EP, which D10 keeps. ROHM prints a land 2.00 mm wide, ours is 2.10; its lead is 1.70 at most. JLCPCB's footprint record is the same one for both parts, pin 1 = cathode on the left.
- **J3, J18, J19 (J11 on s57):** the 1.14 mm square post clears the smallest 1.7 mm hole by 0.01 mm. 1.7 is inside JST's range (1.65 +0.1/-0). JST offers the version with two posts in three places by a note, not a drawing.
- **Q2, Q3, Q5, Q6:** 1.8 mm holes take the largest lead. The drawing also lets each lead sit 0.25 mm off; I left that out because the leads are long and bend.
- **D3, D17:** the bends start about 0.5 mm from the body. Use a jig.
- **C1, C2:** this part number has 25 mm leads. Trim them.
- **C21-C23, C151, C152:** use the 22.5 mm holes; the 27.5 mm holes stay empty.
- **J6:** its pins are symmetric, so it can be soldered in backwards. Mark the wire side.
- **F1:** the clip sheet does not say which way the end stop faces. Try it with the fuse in before soldering.
- **R5:** two bare sense pads lie under the raised element. They are not on Bourns' land; keep solder off them.
- **BR1:** the body is 30.3 x 4.8 at most, larger than drawn. It still clears Q2 by 2.8 mm.
- **Tightest gaps between largest bodies (mm):** C21 to C152 0.5 each; C39 to R71 0.67; R5 to R13 0.79; C126-C129 to C90/C92/C94/C96 0.9; C5 to C6 1.0; C1 to F1 1.0; J11 to F2 1.2; PS2 to J3 1.25; L1 to C2 1.6.

## What the check does not cover

- Leaning parts, plugs, wires, screw heads, heat sink and enclosure. Heights are in `lands.tsv` but are not tested.
- Small parts use KiCad's drawn body for gaps, not the drawing. The fuse cartridge itself is not in the BOM.
- No tolerance is printed for the pins of J1, J6 and PS2, or for the size of GRM1885C1H472JA01D (0.1 mm taken; its four places are ordered empty).
- U14's outline is TI's DDC0006A drawing, read in the TPS3701 sheet, because the TPS3700 sheet has none.
- A hole is counted as up to 0.08 mm small, JLC's normal limit. Many sources are local files or distributor copies; the `url` column says which.
