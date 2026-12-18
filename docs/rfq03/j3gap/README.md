# J3 clearance on the stitched controller · U496–U498

The original root’s `hardware/CURRENT.tsv` selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. Keep J4 disconnected and manufacture on hold. The R8-VIA quote remains unchanged. This study changes only a disposable copy of the [U357 controller](../clockstitch/README.md).

**At ±0.250° and 0.100 mm radial variation per object the local lower bound rises from 1.006508 to 1.009506 mm.** The revised placement also clears ±0.327°, where a feasible pose failed on the previous controller. The remaining tolerance is small. These are model bounds on nine local solids and a straight board edge.

## U496 · Recover clearance on both sides

The [trial edit](edit.py) starts at PCB SHA-256 `99356cfe3b45ca556899b56507023c688774553e5a0e05a242a94bd1174ca3f6`. The new board is `9483ba6e3317d21d3e61cbc6da5e7d0724da226b0d77843b6c2daee83f95bc4c`. The [earlier witness](../j3limit/README.md) limited any change leaving C43 fixed. Here C43 and C44 each move 4 µm into the board along Y, J3 moves 9 µm and D3 moves 12 µm. X and all nominal angles remain unchanged. J3 pin 1 ends at (206.250, 23.570875) mm. Every connector drill moves with the part.

Moving the group alone left narrow In4 copper during development. Moving J3_RETURN by the same amount as the header still left a small projected miss near D3. The retained zone shifts 49 µm along board Y. The dedicated D2 ground via moves 13 µm in Y. The clock via moves (−18, +14) µm, the In2 negative sense bend moves +14 µm in Y and the front clock bend moves −4 µm in Y. The readback checks the endpoints of all 5,694 strokes and 1,335 vias. Twenty-one strokes and two vias change. None of the moved objects was locked.

Both expanded KiCad 10.99.0 refill and saved DRC and KiCad 10.0.4 saved DRC pass without violations, opens or schematic differences. The stable configuration keeps the four project ignores. The expanded runs ignore none. The DFM and 22 layout checks pass. The [eight branches](branches.tsv) clear the +0.175 mm projection. C42 length grows from 2.987670 to 2.993422 mm, just 6.578 µm inside the 3 mm screen.

## U497 · Retain the projected returns

The [runner](check.sh) checks the plotted copper against the stored tracks and pours using both plane readers. The J3.4 junction reader uses its new pin center. Its opening is 82.873956° against 82.890776° at U217 and 82.459295° on the original comparison. All 56 clock and analog layer records reproduce the U357 results including +0.130 mm coverage. These measurements establish geometry only. Reassess assembly plots, mask registration, mount clearance, real harness withdrawal, solder, component variation and sensor noise on a combined revision. No result transfers automatically to a separate stencil or connector change.

## U498 · Bound rotations continuously

The [fresh STEP evaluation](fit.sh) uses the [U177 interval solver](../rotation/bound.rs) and [U180 edge bound](../anglefit/study.rs) on the [new pivots](pivots.tsv). Thirty-six body pairs and eight straight-edge comparisons lose 0.200 mm for opposing radial variations. The [pairwise bounds](coverage.tsv) allow the two bodies to rotate independently. The 0.000001 mm numerical allowance is retained.

| Angle per object | [Lower bound](budget.tsv) after motion, mm | Limiting comparison |
|---|---:|---|
| 0° | 1.013999000 | C43 to edge |
| ±0.250° | 1.009506658 | C44 to J3 |
| ±0.327° | 1.001452839 | C44 to J3 |

A [specific pose](poses.tsv) turns C44 and J3 by +0.327° about their own origins with 0.100 mm opposing translations. The gap grows from 0.999914709 to 1.004914627 mm. At +0.500° the changed board still fails at 0.987983137 mm. The [counterexample](witness.rs) must remain below the requirement for this replay to pass.

Run `sh docs/rfq03/extended.sh /Users/bennet/Desktop/temper` from the integration checkout. For a retained, complete U357 scratch directory use `sh docs/rfq03/j3gap/check.sh /Users/bennet/Desktop/temper "$u357"`. The script verifies the parent, the new board, reader inputs and measured records before accepting the replay.
