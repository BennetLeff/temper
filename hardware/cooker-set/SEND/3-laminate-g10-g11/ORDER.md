# Glass-epoxy parts: a composites shop with a router

**Ready to ask for a price. Release the deck and seat strips only after the glass is measured.** Nothing here has been sent, uploaded or bought.

| File | How many | Sheet, mm |
|---|---|---|
| `base.dxf` | 1 | G10/FR4 3.2 |
| `jet_plate.dxf` | 1 | G10/FR4 3.2 |
| `seat_front.dxf` | 1 | G10/FR4 3.2 |
| `seat_rear.dxf` | 1 | G10/FR4 3.2 |
| `seat_left.dxf` | 1 | G10/FR4 3.2 |
| `seat_right.dxf` | 1 | G10/FR4 3.2 |
| `cover.dxf` | 1 | G10/FR4 1.6 |
| `window_cover_1.dxf` | 1 | G10/FR4 1.6 |
| `window_cover_2.dxf` | 1 | G10/FR4 1.6 |
| `window_cover_3.dxf` | 1 | G10/FR4 1.6 |
| `window_cover_4.dxf` | 1 | G10/FR4 1.6 |
| `window_cover_5.dxf` | 1 | G10/FR4 1.6 |
| `window_cover_6.dxf` | 1 | G10/FR4 1.6 |
| `window_cover_7.dxf` | 1 | G10/FR4 1.6 |
| `post_block.dxf` | 2 | G10/FR4 6.35 |
| `deck.step`, `deck.dxf`, `deck.pdf` | 1 | **G11 or FR5, 6.35** |
| `former_g11.step` | 1; price for 2 as well | **G11, 10.0** |

- Drawings are 1:1 in millimetres, seen from above. Layer CUT is cut; NOTE is not. In `deck.dxf` the POCKET layers are milled to the depth in their name and the TAP layers are blind holes; the STEP file governs.
- `base` changed on 2026-12-29: one screw hole more, at the rear right. Do not use an older copy.
- `jet_plate`: 133 holes of **2.2 mm**. They must be round and clean, or the coil runs hotter. **All of them changed on 2026-12-29;** older copies have 111 or 112 of 2.6 mm: do not use them.
- `former_g11`: **a ring 1.5 mm thick between the spokes is new on 2026-12-29;** do not use a copy without it. It is flush with the spokes' tops: mill round it from both sides.
- `deck` is 364.0 x 396.0 mm, smaller than the box: the printed rail covers its edge. **The pocket over the buttons is given by what is left under it: 5.75 mm, plus or minus 0.1,** not by its depth, because the sheet's own thickness varies more.
- `deck`, new on 2026-12-27: **a step all round the edge of its underside, 2.9 mm wide, 2.0 along two stretches, and 2.1 +-0.15 mm deep,** outside the line on the layer STEP_BELOW. A foam strip lies in it.
- `deck`: the pocket over the knob's sensor leaves 2.0 mm. Keep that within 0.1 mm.
- `post_block` is round now, 36 x 6.35 mm, and `cover` has round openings and one corner cut out: do not use older copies.
- `base` has three oval holes for the drain pipes in place of the round ones of before 2026-12-26.
- **Ask for the material's data sheet:** the deck and former need 155 °C or more in continuous use. One listing of G-11 said 140.
- Outline tolerance 0.2 mm. Seal the deck's cut edges with epoxy.
- **Hold back `deck` and the four `seat` strips** until the glass is here: 0.5 mm of glass size moves the opening. **Hold `deck` back also until the four printed walls are glued and gauged** (`../../enclosure/README.md`, build order 2): its step must meet their tops.

## Request to paste

> Please quote the attached parts in NEMA G10/FR4 (base, jet_plate, seat strips, covers, post_block) and G11 or FR5 (deck 6.35 mm, former 10 mm), quantities as listed. Please send the data sheet of the G11 or FR5 you would use, with its continuous temperature and UL listing. The deck has a pocket that leaves 2.0 +0/-0.1 mm and blind tapped holes. Tell us if you prefer other sheet thicknesses.

Our own guess before any quote: $348 to 690 (`../../bench-cooker/parts.csv`: E03, E06, E18, B04).
