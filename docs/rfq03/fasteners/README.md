# Tab H3 and UI H5 · U162–U164

The original root's `hardware/CURRENT.tsv` selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. Keep stage15b and the controller disconnected. RFQ 03, source boards and mechanical designs remain unchanged and on hold.

The [input manifest](inputs.sha256) binds the two quoted boards in `worktrees/ctrl-c51/zapote/ui-board` to their own `ORDER.md` and `DECISIONS.md`. It separately identifies the WP2 r5.4 **cap-only** knob coupon and the R43 UI boss and screw models. These are two independent fit checks. Neither donor establishes an approved enclosure or a purchased fastener.

| Board | PCB SHA-256 | Local comparison |
|---|---|---|
| A1-Q1 sensor tab | `5893738d9b5d4676f3735a627afae4935cf3321f162cc9fbd2f098b3e401e6e7` | WP2 coupon shop DXF, parts list and screw dimensions |
| UI-K3 | `6c56d55e49aab57f9a1e442295cd3f46e9f3c895fcc32295e9ea4c0e7dd9fefa` | R43 H5 boss, screw STEP and BOM |

## U162 · The three tab screws cannot register

The [readback](fit.rs) uses the actual Ø2.7 NPTH centers and three TAP_REAR circles in `output/temper-knob-contract/wp2/r5.4-cap-only/build/coupon-5052-shop.dxf`. Subtract the Hall axis (236, 63) in KiCad and reverse Y. H1 and H2 agree at (−27, ±11) mm. **H3 is at (+28, 0) on the PCB and (+29.5, 0) on the coupon.** The board calls for M2.5 nonmagnetic mounts. The coupon instead specifies Fabory 48020020004 brass M2 × 4 screws through insulating PEEK spacers into M2 × 0.4 blind threads. The Ø1.6 drawing circles are pilot bores.

Even the smaller Ø2 nominal shafts have only 0.35 mm radial play each. The patterns' largest spans differ by 1.471623 mm, more than the two ends' combined 0.70 mm. Rotation, translation and reassignment cannot bridge that difference. The [limits](results.txt) below vary H3 alone, keeping the H1/H2 assignments.

| Condition | Minimum inward tap correction | Limitation |
|---|---:|---|
| Retain the Hall datum | 1.15 mm | H3 just tangent at +28.35 |
| Allow rigid board motion | 0.80 mm | Translating the tab +0.35 mm spends all three clearances and displaces the Hall datum |
| Concentric nominal fit | 1.50 mm | Tap at +28.00, subject to a separate engineering decision |

The H1/H2 midpoint can shift at most 0.35 mm. Distance from that midpoint to H3 differs by 1.50 mm, giving the 0.80 mm lower bound after subtracting two clearances. The replay verifies both limiting translations and rejects 1 µm less correction at each boundary. Tangency has zero manufacturing allowance.

**Moving H3 on the PCB alone fails the 2 mm wall check** in `tools/floorplan.py`. At +32 mm the board ends. The hole can move outward only 0.65 mm. A concentric relocation leaves 1.15 mm of stock. Even a local slot fails with H1/H2 retained. Their 22 mm spacing bounds the sine of the in-plane rotation by 0.70/22. Measured in the board frame, the outermost shaft edge must reach at least −27 − 0.35 + 56.5 × √(1 − (0.70/22)²) + 1 = +30.121393 mm. The wall requires at most +30 mm.

## U163 · Test the mating pattern without changing the board

The replay moves only the third tap to +28 mm in memory and rereads all three circles and the ten unchanged rear magnet pockets. The Ø5 spacer clears the nearest pocket by 3.30 mm, the R25 fastener exclusion by 0.50 mm and the board edge by 1.50 mm nominally. Allowing the Ø2.2 spacer bore to float 0.10 mm on the M2 shaft leaves 3.20 and 0.40 mm to pocket and exclusion respectively. Stacking 0.35 mm of board play and 0.10 mm of spacer play uses radius 2.95 mm, leaving **0.049597 mm** inside the actual H3 rule polygon. This excludes part size, hole location, thermal and assembly errors. The [mount study](../mounts/README.md) explains which objects the rule excludes.

The coupon's nominal 4 mm screw, 1.02 mm full-diameter bore depth and assumed 0.20 mm chamfer give 0.62 mm penetration at nominal grip. Combining the board's 1.60 ±0.16 mm with its 1.78 ±0.10 mm spacer requirement gives 0.36–0.88 mm penetration. The thick end leaves only 0.16 mm after the tip chamfer, equivalent to 0.40 pitches before any entrance or tap runout. The thin end leaves 0.14 mm to the full-diameter bottom. Screw length variation and usable thread depth remain unknown.

This conditional geometry does not resolve the M2.5/M2 mismatch. The enclosure and UI owners need one common hardware drawing, thread and retention evidence, tool access, C16 insulation, and an installed Hall field map. Recheck sensor location, clearance and preload cold, hot and after service. Do not rework a coupon or release a changed tab from this screen.

## U164 · Check H5 bearing on the actual notch

The UI board has an open Ø3.4-ended slot at (22, 56) mm, 2 mm from its left edge. At the corresponding (−104, 60) boss, the R43 STEP shows a Ø5.5 head and Ø6 boss. The screw shank measures **6.60 mm** under the head, while the R43 BOM calls for M3 × 6. Their nominal projections into the boss differ, 5.00 versus 4.40 mm through 1.60 mm stock. Resolve length and usable thread depth before sizing any washer.

| Centered footprint | PCB area under footprint | Share of intact Ø3.4-hole annulus | Edge overhang |
|---|---:|---:|---:|
| Ø5.5 head | 10.473 mm² | 71.35% | 0.75 mm |
| Ø6 boss | 13.837 mm² | 72.09% | 1.00 mm |
| Ø7 washer option, assumed Ø3.4 ID | 21.098 mm² | 71.75% | 1.50 mm |

The calculation integrates the right half-annulus and both clipped shoulders. Independent vertical slices agree within 0.00001 mm². These are projected areas. Only 13.837 mm² of the washer projection can sit directly over the modeled boss. The Ø7 option from U33 exceeds the actual 3.499530 mm rule inradius even when centered, by 0.200470 mm at 0.20 mm offset. That flags a need to check actual copper and insulating surfaces. It does not prove electrical contact.

A conditional witness for the bare head uses two opposed R0.375 mm disks centered ±2.30 mm along Y from the screw. With concentric flat head and boss faces and ≤0.20 mm radial registration error, they remain 0.025 mm inside stock and 0.075 mm inside the head. The open slot alone cannot enforce this registration. Check the other mounts, underhead fillet, actual boss land, coating, burrs, bow and contact prints on a disconnected dummy. Confirm clamp retention and edge damage limits under preload and cycling. Carry the separate [OLED carrier hold](../mechanics/README.md) forward.

### Replay

Run `sh docs/rfq03/fasteners/check.sh /Users/bennet/Desktop/temper` from the integration checkout. The [runner](check.sh) verifies both root identities, pinned inputs, four tests and the [expected record](results.txt). The STEP readback follows selected 3D circle references in these exact exports. No CAD or supplier package is generated.
