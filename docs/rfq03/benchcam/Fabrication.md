# Bench 1 · fabrication request for review

**HOLD · 20 December 2026.** Only the files in Bench1-Bare-HOLD.zip define the bare board. No implied approval to start production, edit artwork, change via treatment, adjust holes or relax copper weight. This is the rectangular U858 bench board. See HOLD.md for the source identity.

## Quote one four-layer construction

| Item | Request |
| --- | --- |
| Profile and coordinates | 290.000 × 190.000 mm on the centre of the closed 0.100 mm profile stroke. Square corners. Absolute metric XY with origin at upper left, right positive and down negative in Gerber, drill and CPL. No panel rails in this data. |
| Stack | Quote **2 oz outer and 2 oz inner**, all four layers. Return a buildable stack drawing and guaranteed minimum finished copper and dielectric thicknesses on each layer. Reject default inner copper. |
| KiCad reference | F.Cu 70 µm / 435.5 µm prepreg / In1.Cu 61 µm / 500 µm core / In2.Cu 61 µm / 435.5 µm prepreg / B.Cu 70 µm. Nan Ya NP-155F with 7628+2116+2116 prepreg. Arithmetic total 1.633 mm before the two modeled 10 µm masks. The CAD inner values are **61 µm**, so reconcile the actual foil and process with engineering before release. |
| Thickness | Quote 1.6 mm nominal with guaranteed **1.60–1.76 mm finished at the stud sites** or propose a reviewed alternative. Standard ±10% would allow 1.44 mm. Würth specifies 1.6–2.0 mm for 74650074. Check the other lead lengths against the returned limits. |
| Finish and mask | Propose ENIG, green mask and white legends for review. CAD finish is unspecified. Preserve both legends and all warnings. No automatic legend or order-number additions in guard or contact areas. |
| Via fill | Quote epoxy fill, planarization and copper cap on **all 1,108 Ø0.30 mm through vias** (928 lands Ø0.60 and 180 Ø0.85). Get written confirmation of the 2 oz combination, flatness and cap process. Preserve mask plots. Exclude the ten Ø0.80 mm vias, all component holes, routed slots and NPTH. Confirm larger via covering separately. |
| Electrical and mechanical | Request bare-board electrical test, registration and stack coupons, finished-hole report, final CAM preview and a list of deviations before acceptance. Return any proposed panel support or break tabs for review. No scoring through copper margins. |

## Questions for the fabricator

1. **Can you accept all 12 J11 lands unchanged?** Each Ø1.50 land with Ø1.02 finished hole gives a nominal 0.240 mm ring. The [multilayer 2 oz PTH figure](https://jlcpcb.com/capabilities/Capabilities?type=1) is 0.254 mm. Require written acceptance of the original geometry and finished registration. If declined, seek another qualified process or reopen the layout separately. Do not shrink drills, grow pads in CAM or fall back to lighter copper.
2. **Can you guarantee the connector fits?** The standard +0.13/−0.08 mm through-hole allowance exceeds the [Molex](https://www.molex.com/en-us/products/part-detail/430451212) family drawing's Ø1.02 ±0.05 for J11 and the [JST XH](https://www.jst-mfg.com/product/pdf/eng/eXH.pdf) Ø0.90 to 1.00 range for J12 (design Ø0.95). Confirm J4, housing locators, clip slots, J6 and studs as well. Ask for finished holes after plating. The connectors are soldered.
3. **Can you hold the mask webs and cap the vias?** Inspection.csv lists 68 webs at the published 0.20 mm limit, all on U41/U42, plus 150 via-drill contacts with nominal mask openings. Of these, 130 touch 108 component openings on 71 parts (124 distinct drills, four tangent pairs) and 20 touch probe openings. There are 143 distinct drills across both sets. All are Ø0.30 mm. Treat the cap process as a separate order option even though the CAD defaults to tenting. Keep the 32 stud holes open for through-hole reflow.
4. **Can you preserve the actual layers and dimensions?** Confirm the stack above and the minimum delivered widths through the power necks. The smallest routed segment is 0.20 mm. Segment width alone cannot verify finished planes, clearances, current capacity or temperature.

## Bare-board file map

| Extension | Contents |
| --- | --- |
| gtl / g1 / g2 / gbl | F.Cu / In1.Cu / In2.Cu / B.Cu, positive artwork |
| gts / gbs | Top / bottom mask openings |
| gto / gbo | Top / bottom legend with mask subtraction |
| gm1 | Edge.Cuts profile |
| PTH.drl | 1,287 plated features including 1,118 vias and 169 component holes. F1 has four plated 1.20 × 2.50 mm slots, each a 1.30 mm routed centreline with a Ø1.20 tool. |
| NPTH.drl | 20 nonplated holes. Seven Ø3.20 supports, eight Ø4.30 stud centres, four Ø1.02 locators and the Ø2.20 PS2 reservation. |

Drills.csv and Inspection.csv are review tables with positive Y down. The inspection gap is the separation of rounded shapes before clipping, negative for overlap. Hole centers and mill endpoints were checked against KiCad within 0.5 µm export rounding. No paste, PCB sources, assembly files or job files belong in this inner ZIP.

[Fabrication limits and tolerances](https://jlcpcb.com/capabilities/Capabilities?type=1) · [Copper options](https://jlcpcb.com/help/article/jlcpcb-copper-weight) · [Stud drawing and process](https://www.we-online.com/components/products/datasheet/74650074.pdf)
