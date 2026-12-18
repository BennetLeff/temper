# Rigid mask displacement at three fiducials · U367–U369

**On U337, bounding displacement to 50 µm at each of the three fiducial centres limits the front to 172 overlaps, with at most six new ones.** The [independent angle and centre-motion case](../maskangle/README.md) reached 234. Both results stand under their respective assumptions. No factory capability, measurement method or process limit has been established.

The test uses the [U337 controller](../dualroute/outputs.sha256) with 1,328 nominal Ø0.300 mm drills and 1,129 plotted mask openings. Keep all vias filled and capped. The original root selects native-21 stage15b, SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. No power-board geometry enters this comparison. Keep J4 disconnected and manufacturing on hold.

## U367 · Evaluate displacement where the board can be inspected

The [reader](fit.rs) matches the plotted front Ø2 mm mask openings to the native Ø1 mm copper marks. Coordinates in mm use the board axes with Y increasing downward.

| Mark | X | Y |
|---|---:|---:|
| FID1 | 25.450 | 25.450 |
| FID2 | 34.450 | 90.450 |
| FID3 | 211.950 | 89.950 |

The model constrains the vector from each nominal centre in the **drill coordinate frame** to its displaced mask centre. A single rigid motion must meet all selected radial limits at once. The centres are evaluation points. The analysis assumes no particular tooling or use of these marks to align the production mask. A camera measuring only copper-to-mask offset would also need evidence tying the copper to the drilled pattern.

For a pair separated by distance D, rotation by θ changes the pair vector by 2D |sin(θ/2)|. Two residuals of length at most r can differ by at most 2r. The [197.339 mm FID1–FID3 span](angles.tsv) therefore implies at most 0.029035° at 50 µm per mark. For those two marks and all three together, the ±0.050° study range covers every possible principal angle through 60 µm. The FID1–FID2 span is only 65.620 mm, so the independent angular cap still matters there.

## U368 · Detect the missing far-side constraint

The [continuous envelope](envelope.tsv) treats the centre case and the various mark sets as alternatives. There is no extra centre bound in the mark cases. These rows use 50 µm at each selected point with ±0.050° allowed. Total and added counts have independent maxima.

| Points constrained | Peak front overlaps | Peak additions | Peak rear overlaps under the same motion |
|---|---:|---:|---:|
| Board centre only | 234 | 73 | 0 |
| FID1 and FID2 | 298 | 138 | 0 |
| FID2 and FID3 | 172 | 8 | 0 |
| FID1 and FID3 | 172 | 6 | 0 |
| All three | 172 | 6 | 0 |

The two left marks admit −0.048905° and a board-centre shift of (+8.166, +117.836) µm. At that pose the two residuals are 49.910 and 46.525 µm, yet FID3 moves 194.691 µm. The front gains 138 hits and loses six. The original 234-hit centre-only witness also violates the three-point condition, with 99.550 µm at FID1. Conversely, a pure shift of (+30, −40) µm witnesses the three-point 172-hit peak. All three marks are on the front. A separately registered rear mask requires independent evidence.

## U369 · Find the first increase

| Target front count | Three-point radius still below target | First tested radius reaching target |
|---|---:|---:|
| 173 | 55.10 µm | 55.15 µm |
| 180 | 57.30 µm | 57.35 µm |
| 185 | 59.65 µm | 59.75 µm |

The [thresholds](thresholds.tsv) retain feasible upper-end poses. At 25 µm the front maximum is 169. At 60 µm it is 186. The 185-hit bracket widens because a terminal search cell at 59.70 µm could not resolve that decision.

The search reuses the [rotation and contact bounds](../maskangle/solve.rs). Every mark bounds radial centre travel by its allowance plus its arc travel. Each search cell is rejected if any required mark's lower displacement bound exceeds its budget. The solver bounds X and Y separately over the angular interval, then takes distance to the resulting translation rectangle. It expands bounds by 0.01 nm and checks feasible witness counts independently of the pruned candidate list. The prefilter verifies that the maximum selected travel plus arc travel between any drill and datum is below 300 µm. Cells split down to 1 nm and 1 microdegree. Published maxima require all remaining cell bounds to be no larger than the witness. The table records inverse-frame offsets u and v plus the equivalent forward centre displacement and mark residuals.

For a process discussion, request the maximum residual at widely separated locations relative to the drilled pattern, measurement uncertainty, local distortion and independent rear evidence. The comparison omits local hole wander, scale, mask growth and deformation. Three accurate points alone cannot bound a flexible or distorted panel.

Run `sh docs/rfq03/maskdatum/check.sh "$U337_DIRECTORY"` from the integration checkout. The [check](check.sh) verifies the pinned inputs, reproduces all tables and exercises disk tangency, signed rotation, an invalid centre-only pose, omission of the right mark and a 1 µm altered opening.
