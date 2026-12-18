# R8 controller routing trial · U110–U114

**Use the revised geometry for the next low-voltage review. Keep RFQ 03 unchanged.** This study starts with the [U109 trial](../clock/README.md). Neither trial is the order board. Keep the stage15b power board and R8 disconnected because J4 pin 1 has incompatible functions.

## U110 · Close the ground gaps

The [32 local edits plus two clock-area edits](paths.tsv) replace 182 unlocked segments with 138. The paths use integer nanometres, in traversal order. The one deletion removes a duplicate p1 run from (213.1, 40.2) to (222.8, 40.3) mm. A spur now attaches at a vertex. The p1 stroke sum falls from 213.335 to 194.959 mm. The [KiCad edit](apply.py) keeps the footprints, locks, net assignments, stack, ground-zone definitions, clearances and trace widths from U109.

| Geometry in the evidence | Nominal In1 gaps | Gaps at +0.125 mm | Uncovered area at +0.125 mm |
|---|---:|---:|---:|
| `extended` · U109 | 0 | 47 | 0.894950 mm² |
| `fixed` · New paths with both vias at U109 positions | 0 | 1 | 0.000008935 mm² |
| `revised` · New paths and two via shifts | 0 | 0 | 0 mm² |

The [ground check](projection.tsv) projects 719 F.Cu and In2.Cu segments and 76 front lands across the 22 RTD analog nets onto the largest connected In1 ground region read from the Gerbers. It uses the original 0.200 mm allowance around each net's own terminals. Counts are per net and layer. All 26 p1 gaps closed. The eight J3 backside branches retain the previous In4 result at +0.175 mm. Their B.Cu routing still needs a disposition against C53.

**Limit of the result.** The [wider sweep](bands.tsv) records nonzero rows. The revised geometry also passes +0.130 mm. At +0.131 mm a single p1 region appears on F.Cu, measuring 0.000000834 mm². At +0.150 mm there are 30 regions. These are geometric stress tests using the existing outward polygon approximation. They do not measure production variation.

## U111 · Detect a miss that DRC accepts

Expanded DRC passes on the fixed-via control. C117 pad 2 alone reproduces its entire remaining gap. The replay must detect that failure and independently identify the opposing via. The [second calculation](antipad.rs) uses exact integer comparisons for round-ended tracks and rounded lands against a full 0.500 mm opening radius, even where U109 used a smaller local clearance. It ignores ground vias and each net's own vias. It checks individual openings. The plotted-plane test also catches merged openings and loss of connected fill.

| Via | X, mm | Y before → after, mm | Local effect |
|---|---:|---:|---|
| rtd2_force_n | 103.000 | 38.100 → 38.135 | Clears the C117.2 gap. The fixed control measures 0.122983 mm under the full-radius check. |
| rtd2_refin_n | 107.800 | 40.900 → 40.915 | Increases the gap at U50.8 from 0.125 to 0.140 mm. The drill center remains on U50.7, 0.010 mm inside the nominal pad edge. |

The [nearest pairs](antipads.tsv) include all readings through 0.150 mm. The independent calculation finds 63 shortfalls in U109 and zero in 723,065 revised feature-to-via comparisons. Segment pairs and uncovered polygon regions count different things. The minimum is 0.132107 mm. Substituting the exported drill coordinates gives the same minimum. This sensitivity check moves the assumed centers only. It does not model drill wander or layer registration.

## U112 · Check both layers beside the sensor

![Same-scale view of the two traces on In2 and In3](crossing.svg)

[Same-layer measurements](exposure.tsv) extend the prior 30 bus and status nets with RTD_RAIL_OK. All tested analog strokes retain more than 0.250 mm edge separation from those traces and via flashes. The closest is 0.257489 mm to UI_DC. Food-probe bias clearance to the converter group rises from 0.211 to 0.310 mm and p1 clearance to the UI group rises from 0.208 to 0.343 mm.

The same-layer test misses the UI clock directly under the positive external sense line. [Adjacent-layer measurements](adjacent.tsv) compare the projected copper on In2 and In3. For each In2 centerline the reader merges intervals within the combined half-widths of the two traces. The parallel measurement requires overlapping straight projections within 15 degrees. Rows with no length inside the 0.250 mm band are omitted.

| Positive external sense against UI_SCK | U109 | Revised |
|---|---:|---:|
| Projected overlap length | 10.887 mm | 0.692 mm |
| Parallel overlap | 8.645 mm | 0 mm |
| Within 0.250 mm in projection | 13.498 mm | 4.771 mm |
| Parallel within 0.250 mm | 9.040 mm | 1.840 mm |

An early detour violated the In3 keepout. A second one increased nominal uncovered clock area to 0.118943 mm². Both were discarded. The selected change adjusts the clock and a short In2 sense section. [Clock coverage](clock.tsv) on the largest saved In4 ground fill improves from 0.095659 to 0.080837 mm² uncovered at nominal width, with seven regions remaining. The +0.125 mm area falls from 0.523357 to 0.470315 mm² even though the region count rises from ten to eleven.

**Tradeoffs for measurement.** The positive sense path now runs parallel to the UI group within 0.500 mm on the same layer for 3.054 mm, up from 1.921 mm. Food-probe bias clearance to RTD_RAIL_OK falls from 1.025 to 0.400 mm. The largest remaining projected parallel overlap is 3.521 mm between p1 and the net named `line`. Check these paths and UI activity in the low-voltage noise review. No noise or temperature accuracy is inferred from overlap length.

## U113 · Preserve connectivity and assembly geometry

The [3.3 V check](supply.tsv) requires each original via center and every pair sharing the same In2 supply region to survive at the same tested erosion radius. All 14 comparisons pass, including 7,069 nominal pairs. The same one of 182 supply vias lies outside the nominal In2 fill. The trial adds 105, 99 and 91 pairs at 300, 350 and 400 µm. This test does not establish current capacity. An earlier alternative lost 107 pairs at 250 µm and was rejected.

The [via sweep](holes.tsv) retains a minimum 1.207218 mm drilled-edge gap between an analog via and another via. All 63 analog vias have a through ground via in the largest In1 region within 2.400 mm. The [drill comparison](drills.tsv) checks 1,328 via drills and 60 component holes. All 199 via-to-SMD contacts remain, including four backside contacts. U50.7 is the only changed contacting drill coordinate relative to U109, so the raw coordinate-based delta against R8 counts one extra removal and addition. The replay compares the actual contact list after translating only that one center. Keep the filled and capped via requirement. Review U50.7 with the assembler.

## U114 · Reproduce the review

Run from the integration worktree with the local source worktrees and [pinned KiCad installations](../terminals/README.md) available.

```sh
sh docs/rfq03/corridor/check.sh /Users/bennet/Desktop/temper
```

The [runner](check.sh) verifies the [manifest](results.sha256) and hardware baseline, reconstructs U109 and both variants in scratch space and removes the copies on exit. The [board checks](boards.sh) require saved KiCad 10.0.4 DRC with the four inherited ignores and both saved and refilled 10.99.0 reports with every ignored rule enabled. Both versions check all severities, track errors, opens and schematic parity. The fixed-via control requires the expanded refill check. The revised board must also reproduce the 22 layout checks and original DFM metrics apart from the new track count.

The [artwork checks](review.sh) match all 5,692 revised track strokes and 1,328 In1 via flashes to the reloaded board. They reject new reversals at simple two-track junctions, reconcile Excellon output and repeat the projection, drill, mask, supply and proximity tests. Only the two listed drill positions may change from the fixed control. Passing these tests qualifies the digital comparison only. Physical noise, process, fit and integration checks remain open.
