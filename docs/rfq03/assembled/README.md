# Controller with revised rim, 13 via moves and shaped U4 stencil · U295

The [saved board hash](outputs.sha256) identifies a disposable controller derived from the [rear rim route](../rimrear/README.md), [13 retained via moves](../frontdrill/README.md) and [equal-area stencil](../scallop/README.md). It is outside the quote. Keep J4 disconnected and manufacturing on hold.

The [build](build.sh) applies the equal-area apertures to the matching library and board after verifying the complete parent. The combined trial passed three DRC checks, DFM and 22 layout checks. The [export](export.sh) matches the 13-move board on six copper layers, both masks, rear paste and both drill files. Front paste matches the original U275 equal-area Gerber after removing creation times. The polygon reader rechecks the actual drill positions, 0.810000 mm² per aperture and the lower bounds of 20.497 µm at the land and 20.906 µm at the drills. Four altered Gerbers must fail.

The [contact ledger](contacts.tsv) records the 13-move control with rectangular paste. The 168 direct overlaps are outside the nine modified openings. Their paste is unchanged. The 12 U4 vias remain between the new openings. Use the polygon measurements for shaped U4 clearance, since the ledger’s last column describes the rectangular control. Retain epoxy fill and copper cap on all 1,328 vias. Confirm stencil cutting, registration, voiding and supplier drill selection.

Run the [local controller replay](../LOCAL.md) to create the checked parents. The [combined check](check.sh) expects an empty working directory and takes the absolute retained parent and original root as arguments.
