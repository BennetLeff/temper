# J3 clearance with angular error · U179–U181

The selected power reference is native-21 stage15b in the original root’s `hardware/CURRENT.tsv`, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. The R8-VIA controller source SHA-256 is `6dc18e60b5d52bc079b11284bbcb4ebac08c07a96a4a2a672034d10ab7c0edea`. This study uses disposable controller copies. The historical R43 assembly below uses the separate s57/U61 geometry.

**The routed trial clears the 1 mm local screen by less than half a micrometre in the model.** That margin does not establish a production tolerance. Keep manufacturing on hold, J4 disconnected and the quote unchanged.

## U179 · Identify both limiting pairs

The [U178 counterexample](../rotation/README.md) showed a D3/J3 failure on the [U168 controller](../backvias/README.md). C44/J3 also fails at the same rotation and translation limits, so moving D3 alone would leave a conflict. The [routed trial](../angular/README.md) moves J3 and D3 along positive board Y by 0.005 and 0.019 mm respectively, moves C44 toward the edge by 0.006 mm and moves D3 and D4 along positive X by 0.010 and 0.015 mm. All vias stay put.

These [specific poses](witnesses.tsv) use opposing 0.100 mm board Y shifts toward the other part. Angles use STEP positive Z around the actual [KiCad origins](pivots.tsv), including J3 pin 1. STEP reverses board Y.

| Pair | Part angle | J3 angle | U168 gap in mm | Trial gap in mm |
|---|---:|---:|---:|---:|
| D3/J3 | +0.250° | −0.250° | 0.987085538 | 1.001041772 |
| C44/J3 | +0.250° | +0.250° | 0.989445779 | 1.000445675 |
| C44/J3 | +0.255° | +0.255° | 0.988956861 | 0.999956752 |
| C44/J3 | +0.500° | +0.500° | 0.964984013 | 0.975983594 |

At ±0.250°, increasing the radial translation allowance to 0.101 mm per part also permits failures at both pairs. Neither ±0.500° nor 0.101 mm is supported by this trial.

## U180 · Bound independent motion

The [replay](measure.sh) reuses the [U177 interval solver](../rotation/bound.rs) and [OpenCascade reader](../rotation/step.py) on the STEP export of the routed trial. For each pair the solver subtracts both angular movement bounds from the measured center distance, including a 0.000001 mm numerical guard. Subdivision covers every interior pose. For each of eight distances to the straight board edge, the [calculation](study.rs) uses the maximum absolute X offset of the STEP bounding box from the pivot times the angle in radians. The pivot lies inside the box and the cosine is positive, so rotation cannot increase the box’s maximum Y offset by more than this term. This tightens the edge estimate while retaining the same 0.100 mm independent edge allowance as U178.

The [44 comparisons](coverage.tsv) cover 36 pairs among C42–C45, D2–D5 and J3, plus the eight rear body distances to the edge. Every comparison subtracts 0.200 mm for two independent radial XY displacements of up to 0.100 mm each. The [lowest bound](budget.tsv) at ±0.250° is 1.000404611 mm for C44/J3. D3/J3 retains 1.000479652 mm and C44 to the edge retains 1.000508337 mm. At zero rotation the lowest bound is 1.003999000 mm at the edge.

The screen excludes J3 to edge, other components, dimensional tolerances, tilt, solder, mating bodies, cable motion, thermal expansion and board flex. Obtain supplier placement, part and profile limits before adopting the change.

## U181 · Repeat the historical R43 overlay

The [nominal assembly comparison](fit.tsv) puts J3 7.198875 mm from the modeled power board on the original mounts. C42 and C43 also fall below the 8 mm mechanical screen at 7.851677 and 7.920912 mm. Moving the controller and all six supports 2.5 mm forward gives 9.698875 mm at J3. The full-height housing leaves 1.452000 mm to C40. The expanded withdrawal envelope leaves 1.222766 mm, down from [1.226965 mm](../backvias/fit.tsv). Check real insertion, withdrawal and cable access. These distances apply only to this historical overlay and carry no electrical insulation verdict.

Run `sh docs/rfq03/extended.sh /Users/bennet/Desktop/temper` from the integration checkout. After the [routing replay](../angular/run.sh), the [check](check.sh) re-exports the control and trial, checks the [pinned inputs and results](results.sha256), and reproduces the clearance and overlay tables.
