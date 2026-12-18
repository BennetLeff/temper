# Mask exposure after seven ground vias · U401–U403

**All seven added ground drills stay clear in every U385–U387 mask scenario.** The full controller still has 166 front overlaps at nominal registration. Keep all 1,335 vias filled and capped. These results describe the [U357 controller trial](../clockstitch/README.md). The original RFQ is unchanged. Keep J4 disconnected and manufacturing on hold.

## U401 · Check the plotted inputs

The [replay](run.sh) checks the pinned U337 and U357 boards against the respective copies used to plot them. The [KiCad reader](../stencil/readback.py) decodes the actual mask and separate plated and non-plated drill exports. Both faces match across revisions, with 1,053 front and 76 rear mask openings. The [normalized plot hashes](plots.tsv) differ only for plated drills. The [inventory check](study.rs) requires the same 1,328 native via records, the same pad records excluding front paste-only shapes, unchanged component holes and seven new Ø0.300 mm plated selv_gnd drills at exactly the [selected sites](../clockstitch/sites.tsv). It expands the matched native inventory by those seven sites and checks the locks and drill positions against U357.

## U402 · Repeat the local-error search

Using the U357 exports and adjusting only the expected via count in disposable copies of the [U385 solver](../maskerror/error.rs) and its native reader reproduces the [envelope](../maskerror/envelope.tsv), [individual exposures](../maskerror/exposure.tsv) and [tradeoffs](../maskerror/tradeoff.tsv) byte for byte. Under the same rigid 50 µm front limit at each of the three marks, the peak remains 172 with no local allowance and 357 with 25 µm of independent local radial allowance. Under a separate 50 µm centre limit and ±0.050° motion, the rear remains clear through 34.65 µm local error. Those peaks can require different poses.

## U403 · Establish which new via would touch first

The [site limits](limits.tsv) bracket first contact with any mask opening on each face to within 100 nm. Each lower endpoint eliminates every possible pose in the same rigid model. Each upper endpoint has a witness. The solver excludes distant openings using 300 µm as a checked upper bound on rigid travel at the drill. The rear minimum exceeds 9.855 mm at the (86.700, 38.800) mm via near J7. These large excursions are geometric sensitivity checks only.

The front threshold is exactly **500 µm of local radius** at (218.200, 50.700) mm near U4.33. The mask edge is at X = 217.500 mm. The 150 µm drill radius leaves 550 µm nominal clearance. Every point in the opening is to the right of the FID1–FID3 segment at the same Y. Under a rigid motion, X displacement along a horizontal line has slope cos(θ) − 1, so it cannot increase to the right. The interpolated segment displacement is at most 50 µm. A pure +50 µm X shift attains that bound, leaving exactly 500 µm to tangency. The search separately rules out all other openings at that allowance for this site, and all six other added holes remain clear.

This model adds drill wander, radius growth and outward mask growth as radial allowances. It does not model panel distortion or determine supplier capability. Obtain separate face registration data relative to the drilled pattern, local size and position tolerances, measurement uncertainty, and fill and cap evidence. This comparison does not extend to paste transfer, copper clearance or the stage15b power board.

Run [check.sh](check.sh) with the absolute U337 and U357 directories in that order. Three controls alter an added drill, a mask opening and a native net in private copies. Each must be rejected.
