# Controller registration and first-article checks · U147–U149

The original root's `hardware/CURRENT.tsv` selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. The quoted R8-VIA controller is `6dc18e60b5d52bc079b11284bbcb4ebac08c07a96a4a2a672034d10ab7c0edea`. **Keep the pair disconnected, RFQ 03 unchanged and manufacture on hold.** The controller trials below are disposable low-voltage studies.

## U147 · Distinguish the fill list from the inspection list

Keep the controller's `standard-vias/README.md` selection. Epoxy fill and copper cap **all** 0.300 mm plated vias. Leave the 55 component PTH and five NPTH open. A drill disk in a paste aperture identifies a place to check cap condition and printing. It cannot establish exposed barrels, solder loss, bridging, yield or a reason to narrow the fill list.

| Layout | Vias | Nominal front / back paste contacts | Nominal front / back mask contacts | Additional front paste pairs reachable within 75 µm |
|---|---:|---:|---:|---:|
| R8 quote | 1,326 | 184 / 0 | 197 / 0 | 221 |
| U126 trial | 1,328 | 182 / 4 | 195 / 4 | 216 |
| U134 moved | 1,328 | 182 / 4 | 194 / 4 | 215 |
| U135 j7 | 1,328 | 181 / 4 | 193 / 4 | 215 |

The [prior replay](../stencil/README.md) checks the six drill and artwork files per board, including R8 against its archive. This review uses the [pinned decoded plots and native coordinates](inputs.sha256). A separate KiCad 10.0.4 IPC-D-356 export [matched every via](crosscheck.tsv) uniquely. Maximum per-axis difference was 1.720 µm within the combined half-grid bound of 1.270 + 0.500 µm. This checks file correspondence only. The exercise uses plotted Excellon centers, never rounded IPC coordinates. The two through-hole mask approaches are J12.2 and J7.2 on both faces, with pin identity and net checked against IPC. Neither is a paste opening.

## U148 · Check direction before assigning a tolerance

**The repeated diagonal offset matters more than the smallest gap alone.** On j7, translating the front paste artwork +60 µm in X and +80 µm in Y adds 197 drill-to-opening pairs and removes eight. The opposite translation adds 14 and removes 11. R8 already shows the effect, adding 201 and 16 respectively. Both shifts have 100 µm magnitude. These are [eight sampled directions](shifts.tsv), with X right and Y down in absolute board coordinates viewed from the front. Move the openings relative to fixed holes, even when reading back layers.

The [radial sweep](radial.tsv) asks a different question. A pair qualifies if **any** relative translation within the radius can make it touch. Different pairs can require incompatible directions. Count individual via/flash pairs separately from unique vias and previously clear vias on that layer. Between 50 and 75 µm the j7 front paste list grows by 198 pairs. For 188 of them the same +60, +80 µm shift produces contact, including 126 capacitor and 62 resistor pairs. Inspect C18.2 at (179.506789, 33.588066) mm against the via at (180.062, 34.131) mm to check this direction locally.

| j7 relative radius | New front paste pairs possible | Previously clear front vias reached | Original 181 front pairs touching for every shift | Original four back pairs touching for every shift |
|---|---:|---:|---:|---:|
| 25 µm | 10 | 9 | 169 | 4 |
| 50 µm | 17 | 16 | 165 | 4 |
| 75 µm | 215 | 213 | 162 | 1 |
| 100 µm | 243 | 231 | 153 | 1 |
| 150 µm | 260 | 246 | 140 | 1 |

All [504 new j7 pairs](approaches.tsv) within 150 µm are same-net, counting mask and paste separately. The [closest different-net paste pairs](first.tsv) are U34.1 to RTD_RAIL_OK at 0.334158 mm on the front and D4.2 to rtd_force_n at 0.310000 mm on the back. These are aperture-to-drill distances. They say nothing about copper clearance or paste between adjacent pads.

The [geometry](screen.rs) treats each opening as a rectangular core plus its corner radius. Compare the via center's distance to that core against the sum of 150 µm drill radius, corner radius and relative shift bound. For persistent overlap subtract the bound instead, crediting the distance to the nearest core side for centers inside. Tangency counts. All contact decisions use squared integer nanometres. Negative gaps give translation to external tangency, positive gaps give separation. The last column in the coordinate lists flags contact after the +60, +80 µm shift. Sweep points illustrate sensitivity only. No supplier tolerances, probability model, deposit spread, rotation, cap dimensions or plating variation are assumed.

## U149 · Inspect before and after printing

Use the [coordinate list](inspection.tsv) with the [nominal contact map](../stencil/contacts.tsv). It gives every contact and one nearest clear via for each selected opening, including all 16 back lands on both layers. Coordinates below are via centers in mm.

| Witness | What to check |
|---|---|
| R8.1 on both layouts | The resistor's front paste and mask clear (29.200, 51.500) by just 3.519 µm. Review cap profile and registration here and at C18.2. |
| U4.41 | All 12 vias are in the continuous land between nine paste windows. At 95.606 µm the first two can touch at (205.800, 50.810) and (207.200, 50.810). At 100 µm all 12 can individually touch. No sampled common shift reaches more than six. Check the last row's 4.394 µm left offset and inspect the hidden joint. |
| U34 | R8's (182.400, 31.700) enters the U34.6 mask by 25 µm and misses paste by 25 µm. On j7, (182.190, 31.560) clears mask by 131.215 µm and paste by 181.215 µm. Check U34.1 separately at (180.900, 31.700), only 101.040 µm to paste. Preserve the two mask treatments. |
| U38.1 | The R8 edge contact at (97.500, 55.300) moves to (97.950, 55.550) on j7, leaving 275 µm to mask and paste. The (96.600, 55.400) contact remains. |
| Back of j7 only | C42.2, C43.2 and C44.2 at X = 203, 209 and 212, Y = 21 each have 54 µm to tangency. D5.2 at (217.400, 25.250) has 170 µm. The next approaches are C45.2 at (218, 21) with 64.364 µm and D2.2 at (207.050, 24.950) with 149.471 µm. R8 has no backside stencil apertures. |

Before an engineering build, the fabricator should return the selected drill map, cap and fill limits, section evidence, surface profiles and drill-to-mask registration by face. The assembler should supply stencil revisions, cut dimensions, alignment capability to the same board datums, support and second-side reflow sequence. Separate drill-to-mask and drill-to-print budgets. Sum bounded relative displacements and edge growth conservatively for each feature, counting shared datum errors once. Re-evaluate the actual CAM and stencil revisions against agreed limits.

At first article record board revision, panel position, lot, side, instrument calibration, signed X/Y residuals and paste volume at these locations before placement. Inspect joints after each relevant reflow, including X-ray or section evidence for hidden features. Record the agreed criterion, result and disposition per witness. Keep unresolved criteria or deviations on hold. No physical results or process qualification are available.

### Replay

From the integration checkout use `sh docs/rfq03/extended.sh /Users/bennet/Desktop/temper`. Inside an existing verified scratch replay, run `sh "$stencil/../assembly/check.sh" stencil` from the scratch root, with `stencil` set to the absolute path of the integration checkout's `docs/rfq03/stencil` scripts. The [runner](check.sh) checks the [manifest](results.sha256), exports only in private copies, tests the U4 tangent and C18 rounded corner, and compares all six tables. [Changes to the IPC revision, duplicate via records, a pin net and a 10 µm aperture width](negative.sh) challenge the comparisons after input verification.
