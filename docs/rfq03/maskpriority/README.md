# U357 stencil and drill inspection · U414–U416

**Two vias can overlap a second pad. Six U4 drills have only 5 µm of stencil reserve in the three-mark trial.** The [inspection list](inspection.tsv) identifies every reachable drill and pad, including contacts outside the peak pose. Retain fill and copper cap on all 1,335 vias. Keep J4 disconnected and manufacturing on hold.

This study uses the [U357 controller](../clockstitch/outputs.sha256) only. The original root's `hardware/CURRENT.tsv` selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. No power-board geometry enters these results.

## U414 · Separate inspection coverage from peak count

| Layer | Nominal vias | Reachable across all poses | Peak at one pose |
|---|---:|---:|---:|
| Front mask | 166 | 373 | 357 |
| Front paste | 154 | 361 | 345 |
| Rear mask | 0 | 2 | 2 |
| Rear paste | 0 | 2 | 2 |

The [solver](priority.rs) applies the [U385 error model](../maskerror/README.md) separately to each layer. The front allows 50 µm rigid displacement at each of three marks and 25 µm of combined local radial error. The rear uses 50 µm at the board centre and 50 µm local error. Both allow ±0.050° rotation. Count tangency as contact. These are assumed residuals relative to the drilled pattern. Actual stencil and mask registration require separate evidence. Do not add the layer peaks.

The [peak poses](summary.tsv) gain 192 and lose one nominal front via for each layer. The inspection list uses one row per drill and pad on each face, giving 375 front and two rear rows. The coordinates in nm follow Excellon with positive Y downward. Deduplicate by face and coordinate when counting vias. Every reachable paste pair also occurs in the mask study. Twelve U4.41 vias can reach mask only. All reachable pairs match native nets.

## U415 · Check second openings on already counted vias

The [paired witnesses](paired.tsv) reproduce on both front layers. Each includes the original pad at the same pose when local error is modeled as uniform radial growth.

| Drill in mm | Nominal pad | Second pad | Net | Local error allowing both |
|---|---|---|---|---|
| (207.700, 37.800) | U30.7 | U30.6 | refin_n | Zero with a (+30, −40) µm shift |
| (172.451, 63.307) | U8.2 | U8.3 | selv_gnd | Clear of U8.3 through 21.728 µm, reachable by 21.777 µm |

The brackets use plotted coordinates. U8's native centre rounds by 449 nm in X and 199 nm in Y. Keep plot resolution, manufacturing variation and inspection uncertainty separate from the solver's bracket width. Inspect cap planarity and paste printing across both pairs. Geometry alone cannot establish an assembly defect.

## U416 · Bound the nine shaped U4 apertures

The [polygon check](thermal.tsv) reads the nine actual FreePoly flashes, ordered by column then top to bottom. At each limiting sidewall the drill centre is 230 µm away. Subtracting 150 µm radius and 50 µm horizontal travel leaves exactly 30 µm. With 25 µm local allowance, 5 µm remains. Either signed pure X shift of 50 µm with 30 µm radial growth reaches all six drills between columns. The [earlier board-centre constraint](../scallop/README.md) permits a different motion that can reach a drill by 20.909 µm of local error. The 5 µm reserve requires the three-mark assumption.

To bound horizontal travel, let R be 50 µm, D the FID1–FID3 span and k the rotation chord factor 2|sin(θ/2)|. Interpolate between the marks at a drill's Y using fraction t. The squared residual there is at most R² − t(1−t)k²D² by the squared norm of a weighted average. This saves at least t(1−t)k²D²/(2R) in radial travel. Moving horizontally from that point to the drill by distance d changes the X residual by at most k²d/2. The integer check requires t(1−t)D² ≥ Rd before using the 50 µm X bound.

For every drill and polygon the solver also checks point-to-edge distance. It subtracts R plus distance to FID3 times 2R/D, an upper bound on rigid travel since kD ≤ 2R. It rounds down with another 1 nm guard before subtracting drill radius. The stronger applicable bound must clear 30 µm and each limiting wall needs a translation witness. These numbers exclude paste spread, local shear and stencil corner changes.

Run `sh docs/rfq03/maskpriority/check.sh "$U337_DIRECTORY" "$U357_DIRECTORY"` from the integration checkout. The [replay](check.sh) verifies the pinned parents, reproduces the U403 inventory and all four tables, runs five geometry controls, and rejects an altered U4 flash and a wrong secondary pad net in scratch copies.
