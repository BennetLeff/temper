# Backside via contacts · U166–U168

The selected power board is native-21 stage15b in the original root’s `hardware/CURRENT.tsv`, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. R8-VIA controller source SHA-256 is `6dc18e60b5d52bc079b11284bbcb4ebac08c07a96a4a2a672034d10ab7c0edea`. All changes here apply to a disposable copy of the [combined J3 and clock study](../combined/README.md). Keep J4 disconnected because the pin 1 assignments conflict. The quote is unchanged. Manufacturing remains on hold.

## U166 · Clear the four ground drills

The [editor](edit.py) keeps the locked ground vias at (203, 21), (209, 21) and (212, 21) mm. Move C42–C44 laterally and follow their six copper endpoints. D5 stays in place. Its unlocked ground via moves from (217.400, 25.250) to (217.400, 24.550) mm with the attached ground link. All other component poses, pad nets, holes and tracks stay fixed. The [geometry delta](geometry.diff) and [drill comparison](export.nm.diff) identify the affected objects.

| Land | Component X shift in mm | Combined drill gap in mm | Trial drill gap in mm |
|---|---:|---:|---:|
| C42.2 | +0.550 | −0.015000 | 0.110000 |
| C43.2 | +0.620 | −0.015000 | 0.159439 |
| C44.2 | +0.620 | −0.015000 | 0.159439 |
| D5.2 | 0 | −0.170000 | 0.223401 |

The [nominal screen](solder.tsv) uses the 0.300 mm drill circle and round-cornered lands. Negative distances indicate overlap. [Exactly these four contacts disappear](trial.native.diff), leaving 193 on the front and none on the back. C45.2 still has the smallest backside drill gap at 0.093615 mm. The 0.140 mm relative displacement sensitivity case can consume the C42.2 and C45.2 gaps. No process tolerance is established. Keep the fill and copper cap requirement for all 1,328 plated 0.300 mm vias and check both stencils, registration and planarity before adoption.

## U167 · Keep the header and trace clearances

The [lateral comparison](options.tsv) uses the existing land centers, corner radii and locked drill records. For C42 the ±0.550 mm positions give the same 0.110 mm nominal gap. The rightward move shortens the direct J3.1 branch to 2.249972 mm while the leftward move takes 2.966879 mm. Moving left 0.620 mm at fixed Y takes 3.020310 mm and exceeds the 3 mm branch screen. The comparison is a local geometry calculation. Only the retained board goes through the complete replay.

The +0.620 mm C42 alternative passed electrical checks but failed the [diagonal clearance check](diagonal.tsv). With opposing translations of 0.060 mm X and 0.080 mm Y per body, the gap to J3 falls to 0.990963 mm. A Y-only test gives 1.041233 mm and misses the failure. The retained +0.550 mm shift gives 1.035861 mm in the diagonal case. The [closest package, header and edge distances](bodies.tsv) retain the [earlier displacement budget](../j3fit/budget.tsv). The smallest nominal J3 mask gap moves from C43.2 at 0.484075 mm to C44.1 at 0.483875 mm, a decrease of 0.000200 mm.

The [three signal branches](all.diff) shorten by 0.755727 mm in total. The eight backside ground links grow from 7.000348 to 8.211568 mm. [All eight branches](branches.tsv) retain coverage through +0.175 mm. The [same-layer exposure sweep](sweep.diff) changes only trace lengths. The 22 analog nets, three clocks, 14 In2 supply comparisons, shared-plane clock stitches and 722,152 opening comparisons at each set of drill centers reproduce the combined results. Review the longer ground connections and measure the sensor response on an isolated low-voltage setup.

## U168 · Rebuild and inspect

Run `sh docs/rfq03/extended.sh /Users/bennet/Desktop/temper` from the integration checkout. After the combined replay the [runner](run.sh) builds a fresh copy, checks the unchanged schematic and runs expanded 10.99.0 saved and refill DRC and stable 10.0.4 saved DRC. All three passed with zero violations, unconnected items and parity errors. The stable profile retains four inherited ignored checks. The expanded profiles retain none. DFM and all 22 layout checks match. The [readback](inspect.sh) checks fresh copper, drill and land records against [the canonical geometry hashes](geometry.sha256) and exact deltas. The [STEP comparison](cad.sh) checks the placed solids and the separate [historical R43 overlay](fit.tsv). Its original mounting pattern remains below the 8 mm project screen. Confirm cable access, withdrawal and mounting with real parts.
