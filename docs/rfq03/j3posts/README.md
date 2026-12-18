# J3, header seating and rear clearance · U595–U597 and U601–U603

**The [D2 and D4 trial](../tailmove/README.md) removes two modeled clearance failures. Physical insertion and retention still need verification.** The two placement screens use different constraints. The original [pin-1 result](../j3gap/README.md) remains a failure at +0.500°. Keep J4 disconnected and manufacturing on hold. The original RFQ and selected native-21 stage15b board are unchanged.

## U595 · Check all six fitted XH headers

The original C53 first-lot request specifies 31 finished holes at Ø0.90–1.00 mm and 2.50 ±0.05 mm nonaccumulating pitch. These are requested values with no supplier acceptance recorded. The [JST XH drawing, pp. 2 and 4](https://www.jst-mfg.com/product/pdf/eng/eXH.pdf#page=2) shows a Ø0.90 to 1.00 mm band, 0.64 mm square posts and a caution for hard substrates. [KiCad](pads.py) finds 31 nominal Ø0.950 mm holes at 2.500 mm pitch on J3, J7, J9, J10, J12 and J15. The board setting is 1.6 mm. The exported substrate solid spans Z = 0–1.51 mm. The two section planes lie inside that solid.

[The OpenCascade sections](sections.tsv) at Z = 0.095 and 0.900 mm recover four corners per post per plane. On each outside post, the lower section center is displaced 0.300 mm from the upper one. The other 19 centers agree. A circle enclosing a straight 0.640 square requires diameter 0.905097 mm. The corner reserve in a centered Ø0.950 mm circle is just 0.022452 mm. A nominal Ø0.900 mm circle would miss that ideal square.

For the 12 bent models the projected union of the two sections requires at least √(0.640² + 0.940²) = 1.137190 mm diameter. Two opposite corners alone establish the bound, regardless of rigid translation or in-plane rotation. This diagnoses the limitation of a rigid model in a vertical circular bore. It cannot tell us the actual stamping, edge radii, plating, elastic movement, insertion force or installed geometry. **Do not enlarge the holes to match the rigid model.** Confirm the actual lot, finished bores, pitch, unforced seating, retention, solder and post shape with the manufacturer and assembler.

## U596 · Separate rotation from pin displacement

The [compiled trial](../sourceboard/README.md) has J3 outer axes at (206.250, 23.570875) and (213.750, 23.570875) mm. If **both** nominal axes move by at most 0.100 mm radially in the board frame, the midpoint displacement, their average, cannot exceed 0.100 mm. The midpoint (210.000, 23.570875) is on the post row, 0.525 mm from the housing center in Y. This is a measurable condition on the rigid part's pose. The bent tail ends cannot serve as those axes.

Use a superset with independent ±0.500° rotation around the midpoint and 0.100 mm radial motion there. Each rear part retains independent ±0.500° rotation about its own origin and 0.100 mm radial motion. The straight edge keeps 0.100 mm variation. The [44 interval bounds](coverage.tsv) clear 1.007017 mm after the original numerical guard. C43 and C44 to the edge limit the result. The earlier witness at +0.500° moved pin 1 by 0.100 mm toward the edge and pin 4 by about 0.165 mm. It would fail the new position check. No manufacturing evidence establishes the two-axis condition.

## U597 · Model straightening separately

The [rear comparison](section.py) allows any outside tail section to lie between a straight post and a 0.300 mm shift toward the edge. The inner posts use a straight nominal axis. Expand a 0.640 mm square for ±0.500° and the projected component bounds for their individual rotations. Subtract 0.100 mm per component, one numerical guard and one additional radial error per post. This last allowance must include **all** post movement, local registration, placement, lean and shape error outside the assumed envelope. It is independent of the rigid-pose screen. Projection ignores vertical separation and cannot overstate 3D clearance for objects within the envelopes.

The [original 32 pairs](tails.tsv) allow only 0.031362 mm extra post displacement before the lower bound reaches 1 mm. In an independent counterexample, a straight square centered 0.050 mm along board Y still fits in a concentric Ø1.000 mm bore because the farthest corner radius is 0.489183 mm. Translate either D2 or D4 by 0.100 mm in the opposite direction. OpenCascade returns **0.991125 mm** for each at zero rotation. This is a sensitivity test of a straightened installed tail. It is not a measurement of an actual joint.

## U601–U603 · Recheck the moved diodes

The revised board keeps all 31 hole centers and the same two sections. [All 44 comparisons](shifted/coverage.tsv) still clear 1.007017 mm. Both [straight-tail poses](shifted/measurement) now clear 1.071125 mm. With the extra post allowance increased to 0.100 mm, the smallest [rear projection](shifted/tails.tsv) is **1.010766 mm** at C44 to J3.4. Each diode has at least 1.011362 mm. Treat the motion allowances as inspection targets only. Obtain installed tail bounds and solder envelopes and repeat the harness and process checks before adoption.

Run both from the integration checkout with KiCad 10.0.4, its Python, OpenCascade and Rust. Keep the two output directories from the [source run](../sourceboard/README.md) and the [diode study](../tailmove/README.md) separate.

```sh
sh docs/rfq03/j3posts/check.sh "$TEMPER_ROOT" "$COMPILED_REVIEW"
sh docs/rfq03/j3posts/check.sh "$TEMPER_ROOT" "$SHIFTED_REVIEW" shifted
```
