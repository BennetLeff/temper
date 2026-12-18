# Clock transitions on the shaped controller · U355–U358

**Seven ground vias cut the longest modeled distance from a clock crossing to a shared ground via from 7.034640 to 3.551408 mm.** This trial starts from the shaped U337 controller. Keep the quote unchanged, J4 disconnected and manufacturing on hold. Nothing here measures current paths, impedance, emissions or sensor accuracy.

## U355 · Count changes between reference planes

The [reader](export.py) checks the main ground regions on the In1 and In4 plots against the saved board. The earlier [U135 inventory](../j7/stitches.tsv) predates the shifted RTD clock via at (209.696, 26.593) mm and had 412 shared grounds. The [current inventory](before.tsv) finds 413. Each of the 24 clock vias joins two strokes. Front and In2 reference In1 in this model, and In3 and rear reference In4. Twenty vias change reference groups. The two layer columns give connected layers in inventory order, independent of propagation direction.

| Clock | Crossings | Maximum before, mm | Maximum after, mm |
|---|---:|---:|---:|
| RTD_SCK | 11 | 7.034640 | 3.551408 |
| UI_SCK | 6 | 5.894065 | 3.172697 |
| J7_SCK | 3 | 1.810822 | 1.810822 |

Four RTD vias stay within one reference group. Across **all** 24 clock vias the [largest remaining distance](after.tsv) is 4.426621 mm at (85.7, 79.6) mm on B.Cu and In3. Distances are centre to centre. A shared ground via must have its centre in both largest plotted ground regions.

The [search](find.rs) considers crossings beyond 3 mm, using 50 µm steps within 4.5 mm. It screens the 0.600 mm via against existing strokes, vias and all 1,078 enclosing pad boxes with a 0.250 mm edge allowance. It ranks short distances with a preference for clearance up to 0.500 mm. The [pour check](screen.py) flags nearby supply fills on the resulting 21,263 candidate rows. This is a discrete comparison, with multiple possible associations to the same point. The screen dimensions are trial choices.

## U356 · Reject placements that weaken nearby copper

The [first choice](rejected.tsv) at (85.750, 37.600) mm lost the 3.3 V via at (85.183960, 36.852812) mm from the eroded plane at 450 and 500 µm. The [comparison](erosion-loss.tsv) lost 87 and 86 connected pairs. Moving the ground via to (86.700, 38.800) mm restored these sets.

The [next choice](neck.tsv) passed development DRC with refill but failed saved-fill DRC. The front GND_F zone reported a 0.1104 mm connection against 0.1500 mm required. [Shifting three UI sites](rear.tsv) retained that warning. Testing the three individually reproduced it only at (179.650, 54.900) mm. The retained version uses (182.100, 55.750) mm. The historical trials record observed failures. The routine replay checks all four lists against the candidate set and rebuilds only the retained copy.

## U357 · Check both saved and freshly filled copper

Each [selected row](sites.tsv) gives clock, clock X and Y, added ground X and Y, distance, screened edge gap in mm and the nearby supply flag. One via serves two UI crossings. The UI crossing at (99.9, 54.3) mm remains unchanged. The [editor](edit.py) retains all existing track and via identities, pad nets and positions. It assigns only the seven new through vias to selv_gnd before refill and requires every saved net to match. The [output hashes](outputs.sha256) cover the board, geometry, projections and normalized artwork.

The added vias raise the count from 1,328 to 1,335. The matched U337 footprint library accompanies the shaped U4 board. The development saved and refill checks and the stable saved check all report zero violations, opens and schematic mismatches. The 22 layout checks and DFM pass. Both plotted ground-plane readers match the 5,694 strokes and 1,335 via positions. The three clocks, 22 analog nets and the complete rim sweep retain the U336 results. [Supply membership and connected pairs](supply.tsv) match at all fourteen radii. This does not bound local supply impedance.

## U358 · Check drill and stencil effects

The [export comparison](art.sh) removes exactly the seven expected 0.300 mm tool hits before comparing the plated file to U337. Both mask plots, rear paste and nonplated drills match. KiCad reorders the three custom U4 apertures when saving. The [front paste comparison](paste.awk) resolves each of nine flashes to its full polygon and compares all other commands in order. A 1 µm shift must fail.

Under the [same rigid motion](../maskangle/README.md), each new drill has at least [416.676 µm of remaining clearance](reserve.tsv) to mask and paste. The [bound](reserve.rs) uses enclosing rectangles, including the whole U4 thermal land for its shaped paste, and subtracts 50 µm plus the arc length at 0.050° about (123, 58) mm. The original 166 nominal contacts and peak of 234 front overlaps remain. Keep all 1,335 vias filled and capped on this trial. Confirm process limits, plane behavior and actual return performance separately.

The [check](check.sh) accepts absolute U336, U337 and U312 scratch directories followed by the original root. The [controller replay](../extended.sh) supplies these automatically.
