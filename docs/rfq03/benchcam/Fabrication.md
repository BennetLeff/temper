# Bench 1 · fabrication request for review

**HOLD · 20 December 2026.** Only the files in Bench1-Bare-HOLD.zip define the bare board. Quote the unchanged artwork first. The only alternate CAM treatment in scope is J11 as specified below. Return the production plots for review before manufacture. This is the rectangular U858 bench board. See HOLD.md for the source identity.

## Quote one four-layer construction

| Item | Request |
| --- | --- |
| Profile and coordinates | 290.000 × 190.000 mm on the centre of the closed 0.100 mm profile stroke. Square corners. Absolute metric XY with origin at upper left, right positive and down negative in Gerber, drill and CPL. No panel rails in this data. |
| Stack | Quote **2 oz outer and 2 oz inner**, all four layers. Specify JLC041622-7628, Nan Ya NP-155F. Return a buildable stack drawing and guaranteed minimum finished copper and dielectric thicknesses on each layer. Reject default inner copper. |
| KiCad reference | F.Cu 70 µm / 435.5 µm prepreg / In1.Cu 61 µm / 500 µm core / In2.Cu 61 µm / 435.5 µm prepreg / B.Cu 70 µm. Nan Ya NP-155F with 7628+2116+2116 prepreg. Arithmetic total 1.633 mm before the two modeled 10 µm masks. The CAD inner values are **61 µm**, so reconcile the actual foil and process with engineering before release. |
| Thickness | Quote standard 1.6 mm nominal. Report the expected finished range. A custom 1.60–1.76 mm guarantee is optional. Standard ±10% allows 1.44–1.76 mm. Measure at all eight stud sites **before assembly** and record PCB identity. Accept only 1.60–2.00 mm there per Würth, including measurement uncertainty. Segregate thin boards pending a qualified disposition. For turnkey PCBA have the assembler screen the blanks first. |
| Finish and mask | Propose ENIG, green mask and white legends for review. CAD finish is unspecified. Preserve both legends and all warnings. No automatic legend or order-number additions in guard or contact areas. |
| Via fill | Quote epoxy fill, planarization and copper cap on **all 1,108 Ø0.30 mm through vias** (928 lands Ø0.60 and 180 Ø0.85). Select Epoxy Filled & Capped with horizontal electroless copper plating. Check fill limits and flatness on the returned process plan. Preserve mask plots. Exclude the ten Ø0.80 mm vias, all component holes, routed slots and NPTH. Confirm larger via covering separately. |
| Electrical and mechanical | Request bare-board electrical test, registration and stack coupons, finished-hole report, final CAM preview and a list of deviations before acceptance. Return any proposed panel support or break tabs for review. No scoring through copper margins. |

## Questions for the fabricator

1. **J11 has two acceptable quotation paths.** Use the supplied 1.500 mm lands if accepted. Otherwise the supplier may propose and plot a uniform 0.015 mm outward copper offset for **J11 pins 1–12 only** to 1.530 mm on the four existing copper layers. Keep the pin 1 rounded square, pin centres, Ø1.020 finished drill targets, NPTH locators, mask, traces, pours and all other features unchanged. Retain original mask openings. No drill reduction. The nominal ring moves from 0.240 to 0.255 mm against [0.254 mm published for 2 oz](https://jlcpcb.com/capabilities/Capabilities?type=1). The local minimum to different-net copper moves to 0.235 mm outside and 0.185499 mm inside. The 21 inner exceptions to the original 0.20 mm spacing target are confined to J11 against 3.3 V and logic return pours. Check the returned CAM diff, registration and actual clearance before production. This is a local fabrication option only. No global rule change or additional edits.
2. **Connector fits.** Quote ordinary soldered PTHs. Also price ±0.05 mm finished tolerance on J11 pins 1–12 and J12 pins 1–8 if available. Both headers are soldered. Ask if the multilayer ENIG press-fit tolerance service can be applied just to these round holes. The standard +0.13/−0.08 mm range can exceed [Molex](https://www.molex.com/en-us/products/part-detail/430451212) Ø1.02 ±0.05 and [JST XH](https://www.jst-mfg.com/product/pdf/eng/eXH.pdf) Ø0.90–1.00. Verify actual finished holes with calibrated gauges at receipt or before assembly. Hold nonconforming blanks for review. Verify J4, locators, clip slots, J6 and studs too.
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
