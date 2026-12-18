# RTD routing on R8 · U105–U109

**Use the extended trial for the next low-voltage review. Leave the RFQ 03 supplier package unchanged.** The trial is a reproducible edit to [U104](../terminals/README.md). The selected stage15b power board and R8 remain incompatible at J4 pin 1. Keep them disconnected.

The [controller source hashes](rules.sha256) pin C34 in DECISIONS.md, the C53 net family in floorplan.py and the routing guards in gridroute.py. The [22 nets](nets.tsv) cover the pan and food-probe channels. In the tables, `reference` is U100, `routes` is U104, `candidate` is the five-via trial, and `extended` adds the U109 edits. The original order board differs from all four.

## U105 · Check analog vias directly

The layout router uses 1.2 mm between the drilled edges of an analog via and its neighbors, and a 2.5 mm maximum center distance to a ground return. KiCad's general rules did not detect six shortfalls on U104. The [sweep](sweep.rs) tests each of 63 analog vias against every other via. The [nearby pairs](holes.tsv) include gaps through 1.300 mm. All vias use 0.300 mm drills.

| U104 via pair | Previous drill gap, mm | Edit |
|---|---:|---|
| Food reference negative and ground | 1.193379 | Move the reference via to (111.850, 39.995) |
| Pan low-window input and ADC SDO | 1.176482 | Move the input via to (192.000, 39.900) |
| Pan low-window input and comparator output | 1.176482 | Move the input via to (194.480, 37.600) |
| J3 sense negative and RTD clock | 1.178682 | Move the clock via to (209.720, 26.410) |
| J3 force negative and D4 return, two pairs | 0.953994 and 0.909339 | Move the D4 return via to (212.470, 24.220) |

The minimum across all tested pairs is now 1.207218 mm. The two clock gaps are 1.207481 and 1.208145 mm. The nearest through ground via centered in the largest connected In1 ground fill is at most 2.400 mm from each analog via. This checks nominal positions. It does not establish a drilling tolerance or qualify the return impedance.

## U106 · Check clock and data proximity

The [first trial](apply.py) moves five vias and adjusts 27 segments, including the food-probe force path and two runs beside UI_DC. All locks, pad positions, pad nets and component poses are preserved. The [exposure table](exposure.tsv) groups 16 RTD converter bus and status nets and 14 UI and I²C nets. Distances are in millimeters.

| Positive external sense trace against the UI group | U100 | U104 | Revised |
|---|---:|---:|---:|
| Closest edge gap | 0.190685 | 0.156693 | 0.257489 |
| Trace within 0.250 mm | 0.881507 | 0.698661 | 0 |
| Trace within 0.500 mm | 11.590721 | 12.004949 | 6.066972 |
| Parallel length within 0.500 mm | 6.465685 | 6.811492 | 1.920922 |

For each routed analog segment, the Rust check expands each same-layer digital trace or through via by the analog half-width and test distance, clips the analog centerline against the resulting shapes, and unions the intervals. Parallel length includes only overlapping projections of straight runs within 15° of parallel. End caps and via flashes contribute only to overall proximity. A via can affect either side. The scope excludes analog via bodies, SMD lands, different-layer broadside coupling and nets outside the two groups. These are comparisons at selected distances, with no pass threshold for noise.

The closest digital gap on all four J3 traces now exceeds 0.250 mm for these groups. Some comparisons get slightly worse. The J3 force-negative gap to RTD_SCK goes from 0.408508 to 0.408087 mm. Opportunities remain on p1 and rtd2_bias. A switching-noise test and review of the eight B.Cu branches against C53 are still needed.

## U107 · Check D4 and two rejected layouts

D4's [dedicated return](returns.tsv) moves from 2.885266 to 1.455690 mm from J3.3. The new [drill clearance](solder.tsv) to its own ground land is 1.264864 mm, compared with 0.010 mm overlap before. This lengthens the D4 ground link. The changed return deserves electrical review. The [exported drills](drills.tsv) retain four backside land contacts at C42, C43, C44 and D5, along with 195 front contacts. Retain the filled and capped via requirement.

Two controls guard different failure modes. The `short` layout must produce both a short and a hole-clearance violation on the ground and negative sense nets. The `edge` layout passes expanded DRC but misses 0.000847725 mm² of the 0.175 mm backside band at D3. Both accepted geometries must retain all eight backside projections at that growth.

## U108 · Verify the manufacturing geometry

The [reader changes](plot.patch) extend U104's Gerber checks to every routed net and In3. Each trial's plotted track widths, layers, nets, endpoints and all 1,328 In1 via flashes must match the saved board. The reader reconstructs In1 ground regions and rejects newly introduced reversals at simple two-segment joints. Pad shapes for the coverage test come from KiCad. The [supply comparison](supply.tsv) checks actual 3.3 V via-center membership and shared polygon pairs at nominal width and 13 erosion radii. No pair retained on U104 at a tested radius may be lost at that radius.

## U109 · Extend the ground check to all 22 analog nets

A wider sweep found seven residuals outside J3 even with the 0.205 mm terminal allowance. Three touched J9, two occurred on p1, and one each occurred on the pan low-window input and the food-probe bias. The [extended edit](extend.py) uses the [exact source and target coordinates](trim.tsv) to delete 25 unlocked segments of p1, including a loop with no pad or via at its far end, and adjust ten segments. The p1 stroke sum drops from 236.226 to 213.335 mm. Its length within 0.50 mm of the converter bus group grows from 11.051 to 12.156 mm, which warrants review even though the closest gap is unchanged.

J9 uses the same 0.190 mm In1 ground clearance around the header as J3. The 45 remaining analog vias get 1.40 mm square local ground windows at 0.195 mm clearance. The rest of the plane retains the parent clearance. This trial adds 46 zones and needs fabrication review. No global rule or exclusion changes.

| Geometry | Uncovered regions at nominal width | Regions with a 0.125 mm band | Total uncovered band area, mm² |
|---|---:|---:|---:|
| U104 | 115 | 157 | 1.33366 |
| Five-via trial | 109 | 148 | 1.30655 |
| Extended trial | 0 | 47 | 0.89495 |

The [coverage table](full.tsv) projects 766 F.Cu and In2.Cu segments and 76 surface lands in the final trial onto the largest connected In1 ground region. It allows a fixed 0.200 mm expansion at each net's own through terminals. Region counts are per net and layer. The last two columns separately test the older 0.205 mm allowance at nominal width. The eight backside J3 branches have their own In4 check.

**Next review priority** is p1. Its 26 regions account for 0.445 mm² of the residuals on nine nets. The two largest lie near the BUS_FAULT_RB and UI_CS_EXP_N vias. The [47 locations](gaps.tsv) list board-coordinate bounding boxes and the closest non-ground through hole to each box center. That proximity helps locate the opening. It does not attribute electrical interference to a particular signal. The 0.125 mm sensitivity band has no measured process distribution.

### Replay

From the integration worktree, use the same KiCad installations, environment and source worktrees as [U104](../terminals/README.md).

```sh
sh docs/rfq03/clock/check.sh /Users/bennet/Desktop/temper
```

The [entry point](check.sh) verifies [pinned files](results.sha256) and adds the [boards](boards.sh) and [measurements](review.sh) to a temporary copy of the previous replay. The candidate and extended trials each pass the 22 adapted layout checks and local DFM. Each has zero violations, unconnected items and schematic mismatches on 10.0.4 saved copper with via centering promoted and four remaining ignores, and on 10.99.0 saved and freshly refilled copper with zero ignores. All three runs include exclusions, warnings and all track errors. The final board has 5,736 routed segments and the same exported drill map as the five-via trial.

No order revision, stock refresh, physical assembly, electrical measurement or firmware change is part of this replay.
