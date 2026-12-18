# STEP clearance after moving C42, C45 and D2 · U194–U196

The power reference is native-21 stage15b in the original root’s `hardware/CURRENT.tsv`, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. R8-VIA controller source SHA-256 is `6dc18e60b5d52bc079b11284bbcb4ebac08c07a96a4a2a672034d10ab7c0edea`. The [U193 routed trial](../register/README.md) is a disposable controller copy. The enclosure comparison uses the separate historical R43 s57/U61 assembly.

**All 44 local comparisons retain at least 1.000404611 mm in the model.** C44/J3 still limits the design. Less than half a micrometre separates the bound from the 1 mm target. Keep manufacturing on hold, J4 disconnected and the quote unchanged.

## U194 · Check the other direction at C42

Moving C42 right at fixed Y would shorten the branch but bring its body closer to J3. The [alternate placement calculation](alternate.rs) applies rigid shifts to the U184 STEP export using an [OpenCascade adapter](adapter.patch). At +0.054 mm X, [224 angular intervals](limit.tsv) bound the C42/J3 gap at 1.000405498 mm or more after allowing 0.100 mm radial XY displacement per part.

At +0.055 mm X, rotating C42 by −0.250° and J3 by +0.250° gives 1.200373930 mm before translation. Subtracting 0.200 mm no longer proves the previous margin. A [direct test](right.tsv) moves C42 by (+0.060, +0.080) mm and J3 by the opposite vector in board coordinates at those same angles. A +0.058 mm placement shift leaves 1.000137939 mm. At +0.059 mm the measured gap is 0.999512223 mm. These samples distinguish a weaker bound from a demonstrated failure. They do not establish an exact placement limit.

The retained move of (−1.150, +0.045) mm takes C42 to the other side of the ground drill. Its [direct branch](../register/controls.tsv) remains under 3 mm and its nominal return drill gap rises from 0.110000 to 0.176951 mm.

## U195 · Recheck the actual placement

The [U180 solver](../anglefit/README.md) uses the new [footprint origins](pivots.tsv) and re-exported solids. Its [coverage](coverage.tsv) includes independent rotations through ±0.250° about all nine pivots, 36 body pairs and eight rear body distances to the straight board edge. Each bound retains 0.100 mm radial translation per part and an independent 0.100 mm edge allowance where applicable.

| Pair | U184 lower bound in mm | U193 lower bound in mm |
|---|---:|---:|
| C42/J3 | 1.010416256 | 1.430216539 |
| C45/J3 | 1.430216539 | 1.430216539 |
| D2/J3 | 1.102952389 | 1.102952389 |
| D3/J3 | 1.000479652 | 1.000479652 |
| C44/J3 | 1.000404611 | 1.000404611 |

The [minimum](budget.tsv) matches [U184](../anglefit/coverage.tsv) at both zero and ±0.250° rotation. The [C44 and D3 controls](../anglefit/witnesses.tsv) reproduce exactly, including the C44 failure at +0.255° on both bodies. The model excludes dimensional variation, tilt, solder, connectors in motion, flex, thermal expansion and other components. Measure placement and profile variation before using any numerical margin.

## U196 · Check neighboring bodies and the enclosure

In the [nominal overlay](fit.tsv), C42 moves closer to J10. Their gap drops from [2.302830 mm](../anglefit/fit.tsv) to 1.732924 mm. J10 is outside the 44 angular comparisons. The original mounts still miss the 8 mm mechanical screen at J3 (7.198875 mm), C42 (7.893033 mm) and C43 (7.920912 mm). Moving all six supports and the controller 2.5 mm forward leaves 9.698875 mm at J3. The expanded withdrawal envelope retains 1.222766 mm to C40. Confirm real mating, cable motion and support loads. These historical distances do not establish electrical insulation or current enclosure fit.

Run `sh docs/rfq03/extended.sh /Users/bennet/Desktop/temper` from the integration checkout. After the [U193 rebuild](../register/run.sh), the [runner](check.sh) checks the [pinned evidence](results.sha256), re-exports the routed trial, tests both enclosure positions and compares the STEP bounds and [alternate poses](alternate.sh).
