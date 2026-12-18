# Continuous mask translation limits · U319 and U322

**The worst front overlap count rises sharply above 65 µm.** These are conditional geometry results for a common XY layer shift. They do not establish how much a supplier's mask actually moves. The inputs are the plotted mask openings and 1,328 plated via drill hits with nominal 300 µm diameter.

| Maximum shift | [U307](u307.tsv) | [U321](u321.tsv) | [U325](u325.tsv) |
|---|---:|---:|---:|
| 25 µm | 170 | 170 | 169 |
| 50 µm | 176 | 173 | 173 |
| 65 µm | 176 | 173 | 173 |
| 66 µm | 199 | 196 | 197 |
| 66.5 µm | 279 | 276 | 277 |
| 75 µm | 357 | 354 | 354 |
| 100 µm | 358 | 356 | 356 |

The [solver](bounds.rs) counts each drill once per face, including tangencies. It maximizes both total hits and the number of newly exposed holes. A shift can also clear a previously intersecting hole. The rear stays clear through 100 µm. For U325 the maximum number of added front holes at 50 µm falls from ten to seven relative to U307. The [locked via study](../maskmoves/README.md) explains why the response persists near the larger radii.

## Why offsets between grid points are covered

For each closed rectangle of possible shifts, clamp the origin to the rectangle. If that nearest point is outside the disk, skip the rectangle. For every candidate drill and opening, clamp the displacement that aligns their centers to the same rectangle. This simultaneously minimizes both absolute axis differences for the axis-aligned rounded rectangle. The [integer contact test](../stencil/inspect.rs) at that displacement bounds whether contact is possible anywhere in the cell.

Counting every possibly touched hole gives an upper bound, even when those contacts require different shifts. A feasible common point in the disk gives a lower bound. Split only cells whose upper bound can still improve one of the two objectives. Children share the boundary. Keep unresolved cells at 1 nm and reject any run whose remaining upper bound exceeds the achieved count. Each row records a witness in nm. It need not be the smallest shift achieving that count.

The [runner](run.sh) tests a rounded corner, a common peak confined to less than one micron and a hole under two apertures. The [replay](check.sh) checks the full tables on the three exports. The result assumes XY translation only. Rotation, local distortion, mask growth, drill size, solder behavior and process capability need separate evidence.
