# U226–U228 · Local film over the tab

Original root `hardware/CURRENT.tsv` selects native-21 stage15b PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. Keep J4 disconnected. The [source pins](inputs.sha256) separate the RFQ 03 A1-Q1 tab from the WP2 r5.4 cap-only coupon. This study assumes the [fresh +28 mm pilot model](../tapfit/README.md) and nominal M2 shafts. The [thread conflict](../fasteners/README.md) and [axial hold](../stack/README.md) remain.

**A hypothetical Ø18 mm insulating patch centered on the Hall axis can cover both front parts without reaching the seats or pockets.** At 0.20 mm installed thickness including adhesive, the smallest calculated normal gap is 0.28 mm to U8. This is a geometric trial. No material, supplier process, electrical isolation, assembly or order has been approved. Dimensions below are in mm.

## U226 · Include the Hall package

The UI owner's `ORDER.md` E5 asks for insulating film on the fascia rear above C16. [KiCad 10.0.4](extract.py) reads all three Ø2.7 NPTH centers and both front courtyards including the rotated capacitor. The [world coordinates](front.tsv) also include all ten front pad bounds. Relative to the Hall axis, use X right and Y up, measured from (236, 63) in KiCad.

At X = −3.35 the C16 and U8 courtyard lines reach Y = 2.02 and 1.52 respectively. Translating the tab down 0.25 in one assembly and up 0.25 in another places either line at Y = 1.77. Both translations fit the nominal 0.35 radial play. Consequently a fixed patch covering the full C16 courtyard cannot always exclude U8's courtyard. The bodies themselves have different envelopes. Evaluate both heights.

## U227 · Bound the footprint independently of tab rotation

The three holes are at (−27, −11), (−27, +11) and (+28, 0). The [solver](seat.rs) expresses every courtyard vertex and pad box corner in this triangle. All weights are positive and sum to one. Rigid displacement projected on the panel is affine, so the same weights interpolate its vector from the three hole displacements. If each is bounded by 0.35, every checked point moves at most 0.35. This includes rotation. The bound assumes the aligned tap pattern and nominal hole and shaft sizes.

| Trial input | Allowance |
|---|---:|
| Largest C16 radius including 0.025 line half-width | 6.893282 |
| Hole displacement plus additional XY budget | 0.35 + 0.10 |
| Patch center error and radius variation | 0.50 radial and ±0.25 |
| Minimum nominal radius for this envelope, rounded up | 8.094 |
| Remaining coverage at nominal radius 9, rounded down | 0.906 |

The 0.10 allowance must include any extra registration error, placement variation and projection of part height during tilt. The fit assumes the installed parts and solder remain inside the allocated envelopes. At the opposite limits the patch reaches radius 9.75. All ten shop DXF pockets at radius 18, enlarged to the drawing maximum Ø8.50, leave 4.00 before pocket location error or adhesive overflow. The nearest Ø5 spacer with 0.10 float leaves 15.65. Keep the film off the bearing lands to preserve the [seat and die datum](../matching/README.md).

## U228 · Allow for contact away from the centers

E5 specifies 1.78 ±0.10 standoffs. The UI floorplan allows 0.10 solder, 1.10 maximum U8 height and 0.90 allocated C16 height. With an affine gap over a flat fascia, any depth at the hole centers in the E5 range gives at least 1.68 over both courtyards by the same weights. Subtract the part, solder and film build. At 0.20 film, U8 and C16 retain 0.28 and 0.48 respectively. At 0.48 film the adverse U8 stack reaches contact.

A second case allows each support point to lie anywhere within radius 3.00 of its hole in board coordinates, with the E5 depth range applied there. This deliberately covers the 2.50 spacer radius plus 0.35 board and 0.10 spacer play. The minimum width of the original triangle is its shortest altitude, 22 × 55 / √(55² + 11²). Projecting onto any direction loses at most 6.00 of width. Therefore the depth gradient has magnitude at most 0.20 divided by that remaining width.

Along the direction of decreasing depth a point inset by d from every original triangle edge can extend at most max(0, 3 − d) beyond the displaced supports. Counting the courtyard stroke and extra 0.10, U8 stays 3.305 inside the original triangle and C16 stays 1.124 inside. The [bound](results.txt) still leaves **0.280 at U8 and at least 0.455 at C16**. Five tests include a separate solution of 512 displaced plane cases per part. This ideal plane screen excludes bow, adhesive ridges, clamp deformation and thermal changes. Verify actual installed build, surface flatness, adhesion, dielectric performance, field response and placement before adopting any patch.

Run `sh docs/rfq03/seat/check.sh /Users/bennet/Desktop/temper` from the integration checkout with the KiCad Python environment, Rust and pdftotext. The [runner](check.sh) reuses the pinned U213 shop DXF reader. It checks both identities, the extraction, tests and expected record without exporting or modifying a design.
