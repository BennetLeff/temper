# Controller separation with one late header · U156–U158

**Ask for a fixture review before changing the assembly sequence.** For each of three controllers the candidate defers only J10, the three-pin B3B-XH-A. That means nine joints after separation across the lot. The [paired options](../panel/README.md) required 21 or 27. This does not reduce the BOM or resolve the 27 finished-edge flags. The original RFQ archive remains unchanged.

## U156 · Allow different cuts on the two edges

Use the [same six-millimeter handling rails and two-millimeter router space](../panel/README.md) in the model. Each solid web joins a board to a rail. Allow separate upper and lower X coordinates. Keep the original body, via-bore and other feature limits at 2.5, 0.5 and 1 mm respectively, plus 0.20 mm of assumed loss. Include both faces and 1 mm beyond each end of a web. Keep J4 and J13 present. Delaying J10 removes only its body from the screen. Its solder lands and holes still count.

The [search](intervals.rs) subtracts forbidden X intervals for each rounded feature. It advances the remaining intervals by the allowed 25–60 mm pitch and checks that the first and last centers are 8–30 mm from each end. The [counts](counts.tsv) cover 46 choices of zero, one or two delayed headers, four web widths and four board states. A dash means unreachable. Every half-millimeter grid point is also checked by measuring its distance to the actual features.

## U157 · Use a narrower web near J13

At 4, 4.5, 5 and 6 mm uniform widths, no arrangement with all headers installed passed. Only J10 could be deferred alone, and only with independent upper and lower positions at 4 or 4.5 mm. The 4.5 mm option fails the extra positioning check below. The [mixed-width example](sites.tsv) uses a single narrower web. Values are in mm from the unit's left edge in top view.

| Edge | Centers | Corresponding widths |
|---|---|---|
| Upper | 24.00, 56.50, 116.23, 176.08 | 5, 5, 4, 5 |
| Lower | 24.00, 75.00, 133.00, 186.50 | 5, 5, 5, 5 |

At X 116.23 the J13 envelope is 2.790 mm away. The tightest via bore is 0.850 mm from the upper X 176.08 cut. The longest pitch is 59.85 mm. A swept footprint check allows **±0.075 mm independent X error** for each center in addition to the 0.20 mm loss. The pitch can then reach exactly 60 mm. Increasing the error to ±0.081 mm leaves no feasible upper pattern even with every web narrowed to 4 mm. These limits are assumptions for inquiry, not measurements of the supplier's process.

## U158 · Check the actual board versions

The [runner](check.sh) first checks the original root's 69 native-21 stage15b identities. It re-extracts the panel inputs, repeats the original CAM checks and reads the quote, [J7 trial](../j7/j7.tsv), [combined layout](../combined/README.md) and [rear revision](../rear/README.md) independently. The 347 component poses per layout come from KiCad. Each trial transforms just nine envelopes. The drill and mask inputs use each layout's own plots. All 32 sites passed. The front and back pads remain in the geometry even when a part changes side.

Run [extended.sh](../extended.sh) as described in [LOCAL.md](../LOCAL.md). No panel was fabricated or issued. Check router diameter and swept spindle volume, copper clearance, rail stiffness, cutting sequence, fixture support, residual edges and post-cut insertion access against a dimensioned supplier drawing. Keep the original paired options available if offset supports or a 4 mm web are unacceptable. J4 remains disconnected.
