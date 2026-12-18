# J3 placement with angular error · U176–U178

**Rotation can consume the translation-only margin.** The actual assembly tolerance remains unknown. The [U168 trial](../backvias/README.md) retains 1.010 mm minimum in the local screen when both parts translate up to 0.100 mm without rotation. Allowing opposite rotations of 0.250° gives a [specific D3/J3 pose](witnesses.tsv) with only 0.987086 mm remaining. Hold this placement for process review.

## U176 · Check the actual rotation centers

The [KiCad adapter](anchors.py) reads C42–C45, D2–D5 and J3 from the retained routed board. J3 pivots about pin 1, well away from its body center. Each [pivot](pivots.tsv) uses the actual footprint origin. The [STEP adapter](step.py) reverses board Y to match the export. Angles here are independent variations in STEP coordinates around the positive Z axis. Witness translations use board Y.

The screen covers 36 body pairs and eight distances from the rear components to the nearby straight board edge. It excludes J3 to edge, other components, mating bodies, cable movement, part dimensional tolerances, solder geometry and the enclosure. The earlier [R43 checks](../backvias/fit.tsv) remain separate.

## U177 · Bound the angle range and produce failing poses

The [Rust calculation](bound.rs) bounds motion from the farthest corner of each STEP bounding box to the pivot. For each pair, it measures center-pose separation in OpenCascade and subtracts both radius times half-angle bounds in radians, plus a numerical allowance. Where needed, it splits the interval contributing the larger possible movement. It covers the full rectangle of independent rotations, including the interior. Translation can reduce a pair gap by at most twice the common per-part radial XY displacement. The same subtraction is conservative for the edge.

| Independent rotation about each origin | Sufficient XY radius per part | Tested failing radius per part | Pair and measured gap at failure |
|---|---:|---:|---|
| ±0.109° | 0.100 mm | 0.101 mm | D3/J3, 0.998080 mm |
| ±0.250° | 0.093 mm | 0.094 mm | D3/J3, 0.999085 mm |
| ±0.500° | 0.082 mm | 0.083 mm | D3/J3, 0.998043 mm |
| ±1.000° | 0.057 mm | 0.058 mm | C44/J3, 0.999952 mm |

The [coverage table](coverage.tsv) lists the lower bounds before translation. The [summary](budget.tsv) includes a conservative lower bound at 0.100 mm translation and a separately measured failing pose for each row. The sufficient values are for this model at the stated angles, not manufacturing limits. XY denotes vector length, not simultaneous X and Y offsets of that magnitude.

## U178 · Retain the negative controls

With D3 moving −0.100 mm and J3 moving +0.100 mm in board Y, the measured distance is 1.000080056 mm at opposing 0.109° and 0.999987898 mm at 0.110°. That tiny numerical distinction is useful for testing the software. Use the 0.250° example for a clearer demonstration. The model cannot certify micrometre-scale physical margin.

[The runner](check.sh) verifies the U168 geometry hashes, the exported board, its nominal dimensions and the original STEP reader before comparing all four output tables. The [extended replay](../extended.sh) runs it on the same disposable layout as the contact checks. No hardware was connected or modified.
