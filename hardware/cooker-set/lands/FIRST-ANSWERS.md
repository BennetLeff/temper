# First answers: four holes and the 16 V capacitor

2026-12-23. I opened every page cited here. Holes are **finished** sizes. "Smallest" is
largest pin across its diagonal + pitch tolerance in both directions + 0.08 mm, because JLC's finished
hole can come out 0.08 mm small (standard +0.13 / -0.08).

| Part | Pin on the drawing | Pitch on the drawing | Hole now | Smallest that always fits | **Use** | Ring with today's pad |
|---|---|---|---|---|---|---|
| **L1** B82726S2243A020 | round 2.0 ±0.1 | 10 ±0.5 by **19.5 ±0.5** | 2.5 | 2.89 | **3.0** | 0.50 (4.0 pad) |
| **PS2** MPM-20-24 | round 1.04, no own tolerance | 45, 20.8 and 8, all ±0.5 | 1.5 | 1.83 | **1.9** | 0.55 (3.0 pad) |
| **J1** Phoenix 1714971 | square 0.9 x 0.9 (1.273 diagonal), no tolerance | 9.52, no tolerance | 1.3 | 1.36 | **1.5** | 0.75 (3.0 pad) |
| **J6** Phoenix 1704004 | 1.1 x 0.8 (1.360 diagonal), no tolerance | drawing prints 15.2; board has 15.24 | 1.4 | 1.48 | **1.6** | 0.50 (2.6 pad) |

- J1 and J6: Phoenix itself recommends 1.3 and 1.4. Those are the sizes that can jam when the hole comes out small.
  My sizes leave about 0.1 mm for the pin and pitch tolerances Phoenix does not print. 1.4 (J1) and 1.5 (J6) also pass the check.
- PS2: the drawing's ±0.5 is a general tolerance, taken here as applying between any two pins. The PS2 pins, seen from above, match the nets:
  L (0, 0), N (0, 20.8), -V (45, 20.8), +V (45, 12.8).
- L1: the pins are 1 and 2 on one long side, 4 and 3 on the other; windings are 1-4 and 2-3, no polarity. The nets are right.
  With rows at 19.5 the body is centred on the pins: allow **45 x 25.5 mm** (25 is the windings' limit, the base is 25 ±0.5).
  **Height: 41 mm max.** The May 2026 drawing leaves the height arrow without a number; the July 2012 issue of the same
  sheet (page 3) prints 41 max and the same pin rows. Corrected after the first version of this page.

## C126 to C129: 16SVPK220M fits

Same size code (C6) and same dimensions as the 6.3 V part, so the land does not change.

| | 6SVPC220MV (now) | **16SVPK220M** |
|---|---|---|
| Voltage, capacitance | 6.3 V, 220 uF ±20 % | 16 V, 220 uF ±20 % |
| Can diameter, height | 6.3 ±0.5, 5.9 +0.1/-0.4 | the same |
| Base, over the terminals | 6.6 ±0.2 square, 7.3 ±0.2 | the same |
| Terminal width, gap | 0.6 to 0.8, 2.1 ±0.2 | the same |
| ESR at 100 kHz | 15 mohm max | **22 mohm max** |
| Ripple at 100 kHz | 3.16 A rms to 105 °C | **3.30 A rms to 105 °C**, 1.04 A from 105 to 125 °C |
| Leakage | 300 uA | **704 uA** |
| Temperature limit | 105 °C, 2000 h | 125 °C, 1000 h |

- Board land: pads 3.5 x 1.6, outer span 9.1, gap 2.1. The terminals sit inside it. Pad 1 is +; the coloured mark on the can is minus, at pad 2.
- Nearest neighbours are 1.1 mm from the 6.6 mm base (C38, C39, C41, C90 to C97), so clear.
- The extra 7 mohm is small against the 0.68 ohm resistors (R51, R52, R55, R56) in the same branch. I did not check whether 0.4 mA more leakage matters to the bias circuit.
- In the SVPC family itself the largest 16 V part on this land is 100 uF (16SVPC100M), so SVPK is the right change.

## Sources

| Part | File | Page | SHA-256 |
|---|---|---|---|
| L1 | https://www.tdk-electronics.tdk.com/inf/30/db/ind_2008/b82726s22x3.pdf (May 2026) | 3 | `e8002bfe4af13edf3709f33d21d9b2f834dd04223707abdaffad9293116f3f46` |
| L1 height | https://datasheet.lcsc.com/datasheet/pdf/1fe7e302269229b96c23b5a292ae9722.pdf (July 2012) | 3 | `34d6930c6427536319d1b157d8285a553e3104b3f2bfbda5fb5b46554470876d` |
| PS2 | runs-native21/pin-absmax-dl/pdf/mpm-20-spec.pdf | 4 | `24d3a6bb...` |
| J1 | runs-native21/s47/temp-ratings-dl/conn/phx1714971_b/phoenix-contact-1714971-en.pdf | 4 and 6 | `36517cfd...` |
| J6 | runs-native21/s47/temp-ratings-dl/conn/phx1704004_b/phoenix-contact-1704004-en.pdf | 3, 4 and 6 | `068a1490...` |
| 16SVPK220M | https://static.chipdip.ru/lib/280/DOC011280654.pdf (distributor copy of Panasonic's sheet, 01-Nov-18; Panasonic's own site did not answer) | 1 and 2 | `486cd132b09b43f28ebc893308161db2751f90dd8d56e3b775f391c619600555` |
| 6SVPC220MV | runs-native21/s47/temp-ratings-dl/passives/panasonic-svpc/6SVPC220MV-lcsc-C128504.pdf | 1 and 2 | `958cb830...` |

Full hashes are in `lands.tsv`.
