# Revised rear route and five more via moves · U320–U321

The [routed controller](route.sha256) starts from the [rear elbow](../rimfinish/README.md). Apply the full [32 moves](../maskmoves/moves.tsv) once. The first 27 remove contacts and the last five move holes that were near openings. [Native coordinates and Excellon hits](delta.sh) must reproduce the two distinct changes. All 141 predicted proximity rows and all 524 U312 rim samples agree. Three expanded front gaps remain on this intermediate board.

The [equal-area version](outputs.sha256) matches the U320 control on copper, masks, rear paste and both drill outputs. It retains 166 land contacts, 154 at paste. Both boards passed expanded saved and refilled KiCad 10.99.0 checks, stable 10.0.4 with four inherited ignores, DFM and 22 layout checks. The [mask comparison](checkart.sh) matches all predicted gaps and common translations. The [net check](nets.tsv) finds 382 reachable hole and land pairs, each on a common net. The [continuous bounds](../registerdisk/README.md) cover the spaces between grid samples.

The [runner](check.sh) follows U312, then checks the [final land shifts](../rimland/README.md) in temporary directories. None of these trials modify the order. Keep all vias filled and capped and keep J4 disconnected.
