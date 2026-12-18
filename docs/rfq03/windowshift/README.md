# U4.41 placement freedom · U267–U269

The original root selects native-21 stage15b PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. This is a geometric screen on the disposable R8-VIA controller. Keep J4 disconnected, the RFQ unchanged and manufacturing on hold.

**Retain the [U254 grid](../windowmargin/grid.tsv) for review.** Moving the nine openings independently cannot improve the conservative 7.970 µm score on the tested integer grid while preserving 7.290000 mm² total area. Even continuous center and dimension choices within the specified family cannot reach 8.660 µm. No shifted board or new aperture file is needed.

## U267 · Bound the search with the physical obstacles

Each opening is an axis-aligned rectangle 800–1,000 µm on each side. Its center may move by ±250 µm independently in X and Y from its own centered position on the 1.400 mm grid. Use the same ±0.050° global rotation about (123, 58) mm, 50 µm radial translation and 400 µm minimum web as in the [prior study](../windowmargin/README.md). All twelve Ø300 µm drills and the 3.9 mm square land stay fixed.

From each centered position, the four cardinal directions lead either to a land edge 550 µm away or to a drill center 700 µm away with a 150 µm radius. The [solver](solve.rs) checks all these hole identities. Let a and b be absolute distances from the original center to the pivot along the axis of interest and the orthogonal axis, in µm. Let θ be 0.050°, w the dimension along this axis, d the signed shift along it and m the required reserve. A necessary condition is

```
w / 2 + |d| ≤ 500 − m − b sin(θ) + (a + 750)(1 − cos(θ))
```

Choose the obstacle in the direction of d, either side if d is zero. One rotation endpoint moves the aperture toward that obstacle. For a drill, rotate its center into aperture coordinates. Its perpendicular offset from the shifted center is below 250 + 85,000 sin(θ) + 86,000(1 − cos(θ)) µm, less than the 400 µm minimum half-side. It therefore faces a straight edge throughout. For a land boundary, choose the window corner whose perpendicular distance to the pivot is at least b. Such a corner exists because the half-side exceeds the shift. In both cases the adverse sine term costs at least b sin(θ). The possible favorable cosine term is bounded by the largest axial lever arm a + 750. Subtract 50 µm for adverse translation.

The bounds apply in both axes, regardless of the aspect ratio. Summing products of the resulting maximum widths and heights gives an **upper bound** on area, rounded upward with one extra nanometre per dimension. It can overestimate attainable area. Ignoring web constraints in this exclusion only enlarges the search.

## U268 · Test exact area

For whole-µm dimensions and shifts, take the floor of each dimension cap. A window can lose at most the total excess of the nine capped areas over 7,290,000 µm². The solver enumerates every remaining size and every allowed displacement within the caps. It checks the [actual corner and drill geometry](../windowmargin/solve.rs), including its 1 nm reserve. The caps imply each aperture stays inside its 1,000 µm square cell, guaranteeing at least 400 µm web. A feasible position can therefore be retained independently for each size.

The [results](bounds.tsv) distinguish area capacity from exact reachability. At 7,971 nm the retained maximum is 7,293,043 µm². A dynamic program combining each window's possible deficits cannot remove exactly 3,043 µm². A stricter threshold can only remove choices. At 7,970 nm the solver recovers all nine original U254 sizes at zero shift with 429.5 µm minimum web. This is an optimum of the rounded geometric score, without any claim of process capability.

## U269 · Check finer placement and replay

| Required reserve | Continuous area cap in mm², rounded up | Whole-µm cap in mm² |
|---|---:|---:|
| 8.660 µm | 7.289683 | 7.281118 |
| 10 µm | 7.246218 | 7.237894 |
| 20 µm | 6.925935 | 6.917794 |
| 25 µm | 6.768494 | 6.760444 |

The continuous bound covers dimensions and shifts between grid points. It excludes 10 µm at full area without a grid assumption. Different shapes or different opening counts lie outside this proof. Review actual registration, web tolerance and hidden-joint quality separately. Preserve fill and cap on every via.

Run the absolute path to [check.sh](check.sh) with `sh` from the [U262 plots](../finegrid/README.md) directory containing the pinned centered artwork and land data. Pass `oblong.art` to compare every exported record with the retained optimum. Six tests cover the old reference, shift bounds, brute-force agreement near the size frontier, exact reachability, the wrong grid and an altered center.
