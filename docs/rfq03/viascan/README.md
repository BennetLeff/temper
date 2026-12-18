# Two-axis front via search · U302–U304

**The selector proposes 14 more moves beyond the 13 retained at U294.** Eleven new positions change both coordinates. The [combined list](moves.tsv) is relative to the disposable [U280 controller](../rimrear/README.md). Apply it once to U280. U294 supplies the search geometry for the additional moves.

The original root selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. Keep J4 disconnected, all 1,328 vias filled and capped, RFQ 03 unchanged and manufacturing on hold.

## U302 · Search beyond the original trace

The [Rust selector](scan.rs) starts with the [13 fixed moves](../frontdrill/retained.tsv) and the remaining 180 contacts. Each eligible unlocked via must join one unlocked front track and one unlocked track on another layer. Exclude ground, v3v3, RIM_SENSE, the 22 analog projections and the SPI and UI lists in the [geometry reader](../clock/sweep.rs).

For each center, test X and Y offsets in 0.050 mm steps through ±1.200 mm. Limit radial movement to 1.201 mm, new front length to 1.6 mm and growth of both tracks together to 0.250 mm. Retain at least 0.300 mm on the second layer and 0.150 mm center distance from the old front segment. Reject reversal at either stationary two-arm junction. New centers stay 3 mm from previously accepted old and new centers.

Require at least 0.160 mm between the drill and a modeled land, at least 0.825 mm between via centers, and separately test both new track capsules against other-net routes and rounded lands. The minimum route clearance used here is 0.151 mm, rising to 0.201 mm if either net is in the Thermal list. Via clearance to other-net tracks is at least 0.170 mm and via clearance to other-net lands at least 0.180 mm, with the Thermal floor retained. These search screens supplement the separate board replay.

## U303 · Reject close approaches and rank survivors

Compare each proposed via and its two traces to the original items by peer net. Reject any closer approach ending below 0.500 mm and any increase in parallel exposure within 0.500 mm. Favor smaller positive growth, shorter displacement, greater land reserve and less new nearby trace length. The score in mm adds positive growth, 0.08 times displacement, 0.15 times any reserve deficit below 0.250 mm, and increases in nearby trace length. Native contact order and first equal score resolve ties. This is a greedy screen.

The 14 new moves include nine increases and five reductions in route length. The longest increase is 0.218163 mm at U27.1, also the smallest additional drill-to-land reserve at 0.174342 mm. The rounded rows sum to +0.487627 mm relative to U294 and −0.465249 mm relative to U280. Each row records land, net, original and proposed XY in nm, drill-to-land reserve and length change in mm, and the second layer.

## U304 · Recompute the combined geometry

The [runner](check.sh) independently applies the complete move list to the U280 geometry table. The [U293 comparison](../viaexposure/README.md) checks all 81 changed items together. The [predicted 121 pairs](predicted.tsv) show neither a closer approach ending below 0.500 mm nor longer parallel exposure. C34.1 moves away from RTD_SCK, from 0.349983 to 0.380218 mm. R154.1 also moves away from RTD_SCK, from 0.607841 to 1.137912 mm. The length of U11.2 RTD_RAIL_OK on In2 near v3v3 increases from 0.022872 to 0.025181 mm with the gap unchanged at 0.478346 mm. Parallel length stays zero there.

Run the absolute path to `check.sh` with `sh`, passing the U280 and U294 scratch directories in that order. Four tests cover rounded lands, intersecting and parallel tracks, symmetric Thermal assignment and endpoint order. This selection does not check pours, prove noise immunity or establish manufacturing capability. Verify the applied board and its exported copper, holes and return coverage separately.
