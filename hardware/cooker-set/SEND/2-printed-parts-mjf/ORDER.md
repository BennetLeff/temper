# Printed parts: a powder-printing service (JLC3DP, or any HP Multi Jet Fusion shop)

**Ready to upload for a price; print one wall first.** Nothing here has been sent, uploaded or bought.

`printed-parts.zip` holds 50 STEP files, millimetres. Make **one of each, and four of `prop`**.

| Setting | Value |
|---|---|
| Process, material | HP Multi Jet Fusion, PA12. **PA 12 FR (flame-retardant) if offered**; its maker gives UL 94 V-0 at 2.5 mm, V-2 at 1.8, HB at 1: the 4.7 mm walls gain, the 1.0 mm slats do not. Listed by [Unionfab](https://www.unionfab.com/materials/mjf/hp-3d-hr-pa-12-fr), [Sculpteo](https://www.sculpteo.com/en/materials/jet-fusion-material/pa12fr/) and [Craftcloud](https://craftcloud3d.com/en/material-guide/hp-3d-hr-pa-12-fr-enabled-by-evonik). It breaks more easily than plain PA12 |
| Finish | dyed black, bead-blasted |
| Largest part | the front wall, 367 mm: needs a 380 x 284 x 380 printer, and JLC3DP states 370 x 276 x 360 for what fits one |
| Tolerance | plus or minus 0.3 mm, or 0.4 % on long parts |
| Thinnest | louvre slats 1.0 mm, held every 46 mm or less; **21 upright vanes in the front wall's right grille, 1.0 mm, 6.6 deep, tied every 5.4 mm by slats of 1.0;** two duct edges 1.0 mm |

- **The walls are long and may bow.** **Order `vane_sample` and `louvre_sample` alone first:** they are sprayed, and the first is blown through, before the front wall is ordered (`../../enclosure/README.md`, build order 1). Then `wall_front` alone, lay it on glass, and accept 1 mm. Glued into a ring with the base and deck screwed on, a small bow pulls straight.
- **`drain_pipe_1` to `3` must hold water** (printed nylon can weep). We coat them inside and test each one full of water; no flaw may go through their 1.3 mm wall. The hole at the narrow end is 6 mm and must be open. They changed late on 2026-12-26. **All four walls, `baffle`, `coil_duct` and `rail_left_rear` changed on 2026-12-27, and `rear_dam` is new:** use only these files.
- **All four walls and `cradle` changed again on 2026-12-29, and `prog_bar` is new.** New small features: eyes for cable ties on `wall_rear`, `wall_left` and `cradle`, slots 1.7 x 3.2 mm (a 1.2 mm feeler passes; no powder left in them); in `wall_front` two posts with 2.5 mm holes 0.9 mm from their inner face, and a pocket with a D-shaped hole 9.8 mm; in `wall_right` a 6.2 mm hole in a web 1.8 mm thick.
- **`rail_*`: four pieces that meet in half-laps** with 0.1 mm to spare; keep the laps free of powder.
- **Check on that first wall:** the slots are open (a 2.5 mm rod passes, a 3.5 mm one does not; between the vanes, turned 32 degrees, a 2.5 mm one passes too), no powder is left between vanes and dam, and the insert holes are 5.6 mm.
- **`top_guide`, `baffle` and `lane_rail` changed on 2026-12-30:** older copies are 0.4 mm too tight for this process. `top_guide` is a flat tunnel 134 mm long, walls 0.8 mm, 0.5 at four small pockets, lid 1.0, its lid 9 mm longer than its walls at one end; ask for it lying on its lid. Straight within 0.3 mm along its length, or it does not lie on the board.
- The checks for thin walls and gaps were general printing rules, not this shop's own.
- Brass inserts go in afterwards with a soldering iron.

## Request to paste

> Please quote the attached parts in MJF PA12, dyed black, one of each and four of "prop". Please also quote PA 12 FR or another flame-retardant grade, with its UL 94 rating by thickness. Please say if wall_front (367 mm) or any 1.0 mm slat or vane is a problem for you.

Our own guess before any quote: $250 to 700 (`../../bench-cooker/parts.csv`: E15).
