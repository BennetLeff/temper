# Front via relief · U287–U290 and U294

**Thirteen via moves remove thirteen front contacts.** The [combined controller](../assembled/README.md) retains 180 contacts, 168 at paste. Keep the original RFQ unchanged, all 1,328 vias filled and capped, J4 disconnected and manufacturing on hold.

## U287 · Follow an existing route

The [selector](select.rs) uses the [U280 board](../rimrear/README.md). It examines an unlocked through via with one unlocked front trace and one second-layer trace, excluding v3v3 and selv_gnd. The second trace must be axial or diagonal. Slide the via along that trace in 0.1 mm coordinate steps, at most 1.2 mm total movement. Keep at least 0.3 mm of the second trace, limit the front link to 1.6 mm and require at least 0.16 mm nominal drill-edge gap to all extracted SMD lands and surface contacts. Check the annulus separately against other nets. Moving along the second trace cannot increase total length by the triangle inequality. This greedy search does not establish an optimum.

The [first 24 moves](pilot.tsv) passed connectivity but failed refill DRC at U18.1. At (86.5, 27.4) mm the COIL_HOT via had 0.1907 mm clearance to bay_node on In3. The project’s [Thermal assignments](thermal.txt) require 0.200 mm. Applying the larger clearance to both sides of a pair removed that option. The [next 23 moves](reversals.tsv) passed DRC but created front trace reversals at U17.3 and R151.1. The selector now rejects a reversing bend on either two-arm junction. This freed space for R30.2 on HS_REF.

## U288 · Catch the clock regression

The [22-move trial](moves.tsv) cleared 22 contacts in KiCad, leaving 171. It passed DRC, DFM and layout checks. It also [reopened one In2 RTD_SCK gap](pilot.diff) at +125 and +130 µm. The latter covers 0.032159984 mm². C34.1 placed the RTD_AVDD via closer to this clock. The [exposure review](../viaexposure/README.md) found additional approaches to signal and supply nets. The replay requires the exact failed projection as a control.

## U289 and U290 · Retain the return projections and drill evidence

For this trial the [filter](filter.sh) drops a move if a measured trace or via approaches a different net more closely and ends below 0.500 mm. That distance is a comparison screen, separate from the board rules. The remaining [13 moves](retained.tsv) shorten the sum of affected routes by 0.952876 mm. The smallest modeled drill-to-land gap among these moves is 0.164502 mm at R101.1. Each table records land, net, old and new center coordinates in nm, nominal reserve and length change in mm, then second layer.

The [editor](edit.py) verifies every tracked item, lock, footprint and pad against the intended inventory. The [readback](inspect.sh) compares all 5,694 strokes and 1,328 vias against plotted copper, the largest connected ground pours against the saved fills, the three clocks and 22 analog nets against U280, and all 524 rim projection samples. The [drill comparison](delta.sh) checks the exact changes to Excellon hits, KiCad lands and native contacts. All retained checks pass. The wider geometry study cannot qualify noise, current capacity, wetting or device behavior.

## U294 · Recompute proximity on the retained board

The [final pair list](retained-pairs.tsv) is recomputed from actual retained geometry. No closer approach ending below 0.500 mm or increase in parallel length within 0.500 mm remains in these 47 rows. Verify sensor noise and switching behavior separately. The 22-move copy is a rejected control.

The [runner](check.sh) follows U280 in the [controller replay](../LOCAL.md). Both copies use saved and refilled 10.99.0 with all checks enabled and stable 10.0.4 with four inherited ignores. The earlier 24- and 23-move searches are historical diagnostic tables. The automated replay rebuilds the 22- and 13-move versions and then the shaped stencil on the latter.
