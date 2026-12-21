# Bench 1 · first article assembly review

**HOLD.** Keep the direct current trip intact. Fit U88 (Texas Instruments SN74LVC1G10DBVR) and U89. U87.4 goes to U88.6. U88.4 drives U89.6, and U88.5 is 3.3 V. **No bridge between 4 and 5.** Fit R204 as 0 Ω. Leave C208 empty and free of paste. R203 / R204 / C208 / U95 feed the TP55 experiment only. This branch cannot change the shutdown timing. A trip on an ordinary stop requires investigation. No delay, automatic reset or bypass is approved.

## Use the correct list

| File | Scope |
| --- | --- |
| Inventory.csv | All 511 schematic designators grouped by process, exact manufacturer, MPN, value and footprint. Use Fit on PCB to count 508 fitted circuit items. C208 is DNP. Two LC1D18BL contactors are external. |
| SMT-BOM.csv and SMT-CPL.csv | Same 461 fitted surface-mount designators. Use as a pair for contract review. These are the unassigned KiCad source lists. Use the separate DFM mapping and paired JLC5 files for a partial Standard assembly quote. Reconcile excluded references and paste before assembly. Preserve leading zeroes, suffixes, commas and case as text. |
| All-anchors.csv | KiCad native positions for all 508 fitted items. Includes pin-based origins on THT parts and a cartridge location. Never submit this as the machine file. |
| Locator.csv and Pad-map.csv | Search by reference for position, side, local land dimensions, pin, net and rotation, including the 47 probes, seven mounting holes and three fiducials. Origin is the top-left corner viewed from above, X right and **Y down positive** even for bottom points. Use pad positions for orientation. |
| Top-review.gtp | Separate top stencil proposal, 1,392 flashes over 461 SMT and eight THR items. Only the two C208 flashes were removed. No bottom stencil. Check cap flatness, THR volume, fine pitch and process before ordering a stencil. |
| Extras.csv | Two soldered fuse clips per board. These are additional physical parts beyond the 508, with no independent schematic designators. |
| Harness.tsv | Electrical endpoints including the off-board K1–K2 link. Circuit pin aliases must be reconciled to device markings and connector mating views. |
| Connectors.svg | Component-side locator. J11 S_CT, S_A, S_B and S_BUS denote the four SENSE lines. GND means SELV_GND on J11 only. The PS2 open circle marks the unplated reservation. |
| Catalog.tsv | Selected JLC queries on 20 December 2026. Counts are observations only. A dash means no exact result in the lookup. These are candidates, never automatic assignments. |

## Process and orientation

- All fitted parts are top side. CPL uses mm, positive right and negative down. Angle is KiCad top-view rotation modulo 360°. Check the assembly house zero-angle definition, pin 1, polarity, fiducials, and library centroids on the returned preview. The 460 ordinary SMT anchors match their pad-centre bounding-box centres. For T1 the asymmetric lead pattern shifts that midpoint 1.10 mm down. Keep the 23 × 30 mm F.Fab body centre at (135, −110) for Coilcraft CST3015-100ED. Reject the older -200ED BOM.
- Route the eight Würth 74650074 terminals to a separate through-hole reflow step. J2, J5, J7–J10, J13 and J14 have four Ø3.20 lands, Ø1.85 plated holes on a 5.87 mm square and an open centre. Their 32 Ø3.10 paste apertures follow the [drawing](https://www.we-online.com/components/products/datasheet/74650074.pdf). Verify its 150 µm paste recommendation alongside fine-pitch stencil requirements and the actual board thickness. No wave soldering of these parts. Require paste fill and joint inspection.
- Process the other 38 THT items separately. Qualify preheat and joint fill on solid 2 oz planes without exceeding part limits. Check tall parts, supports, keepouts and lug sweep before applying torque. Use the printed insulating hardware restrictions. No unsupported tightening or exposed lug barrels spanning adjacent studs.
- F1 is a KLDR025.TXP cartridge. Four slots support two [01250003H clips](https://www.littelfuse.com/assetdocs/littelfuse_fuse_clip_105_106_125_datasheet?assetguid=7f5dd6c3-968b-45d2-8391-6d27f22d0f39). Slot spacing within each clip is 10.80 mm, centres 41.76 mm apart. Require clip retention, Class CC compatibility, voltage, temperature and fault-duty review. The cartridge rating alone cannot qualify the holder. Keep the cartridge out during assembly and inspection.
- J1 here is Phoenix 1711725 at 5.08 mm pitch and Ø1.30 drill. [Confirm the connector](https://www.phoenixcontact.com/en-us/products/printed-circuit-board-terminal-mkds-3-2-508-1711725) and entire input path against the fuse and actual load. The older 9.52 mm part is incompatible.
- Inventory needs eleven genuine TI SN74LVC1G17DBVR per board. JLC C7836 showed zero. Confirm stock, packaging, attrition and consignment with the assembler for all unavailable parts. Reject unrelated makers with the same MPN. Do not count controller U21 as a Bench 1 component.

Require agreement on every exception in Land-review.md, dimensional and polarity preview, actual parts and processes. No silent substitutions, unexplained offsets, or DNP exceptions.
