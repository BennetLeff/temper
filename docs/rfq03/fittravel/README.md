# Find a common J3 position · U685–U686

The original root's `hardware/CURRENT.tsv` selects native-21 stage15b PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. This geometry belongs to the separate [shifted R8 controller trial](../tailmove/README.md). All new bore and post profiles are synthetic. Keep the original RFQ unchanged, J4 disconnected and manufacturing on hold.

**Moving the synthetic bore row 38 µm toward the diodes permits a common pose. At 39 µm no pose can pass this screen.** These numbers describe a particular example, not an allowable production tolerance. The 38 µm example has less than 0.16 µm of additional common margin. Actual bore, post, bend, seating and solder profiles remain unknown.

## U685 · Solve the remaining translation

Use the same [31-post insertion table and four J3 rear envelopes](../fitjoint/README.md) and generate the insertion certificate over the same small yaw window. From the repository root, run the following with Python 3.11 or newer and Rust 1.84 or newer.

```sh
sh docs/rfq03/fittravel/check.sh
python3 -IB docs/rfq03/fitpose/pose.py bores.tsv --window -0.00436 0.00436 > pose.json
sh docs/rfq03/fittravel/search.sh bores.tsv pose.json profiles.tsv
```

[The adapter](bridge.py) validates the supplied proof and passes the same corner disks, transformed boxes and component extents to [the Rust solver](travel.rs). Fix the starting X displacement and yaw. Intersect the 16 insertion disks with this vertical line. Then apply each of the 32 rear constraints. If the horizontal gap alone suffices, keep the whole interval. Otherwise use the circular chord to find the two permitted vertical ranges. Intersect each surviving interval with both ranges, retaining disjoint segments. Binary search the additional radial slack that both screens can accommodate.

Coordinates are integer picometres for reproducibility. Two pm cover rounding both coordinates of a disk center. Radius rounds down, installed rectangles round out, and the component extents round up. The existing 1 nm insertion guard and 1 nm rear guard remain. The [original verifier](../fitjoint/joint.py) recomputes all 16 corners and 32 projected clearances before any witness is returned. A test compares the interval solver with 397,800 pointwise lattice decisions. No claimed measurement has picometre precision.

A successful JSON result contains a replacement `proof` object, directly usable by the original verifier. Use the same profiles. The input digest covers the bore table only. The result concerns J3 alone. Exit 0 indicates a joint witness, 1 means HOLD or EXCLUDED, and 2 indicates bad input or a checker failure. A failed one-axis search alone must leave HOLD. The [tests](test.py) include rechecking a serialized witness in the old CLI and rejecting a changed input table.

## U686 · Bound all poses separately

Each post contains a square of half-side b and must fit inside the effective circular bore of radius r. The [U675 argument](../fitjoint/README.md) limits center displacement to √(r² − b²) − b. Its installed rectangle contains a disk of radius s, the smallest distance from the initial post center to any side. This remains true under rotation, including for an asymmetric envelope.

Distance to the expanded component rectangle can increase by no more than center displacement. Compute that distance at the bore center, add the displacement bound, subtract s and clamp at zero. Subtract the two radial allowances and the numerical guard. This gives an upper bound for the projected screen because the projected post box contains the disk. Radius rounds up, both inscribed shapes round down, the component box rounds inward and the calculation allows 2 pm of bore coordinate error. A single pair below 1 mm excludes every pose for the specified screen. This does not establish a collision in a physical assembly.

| Common Y shift of bores | Result | Smallest rear gap at returned pose or upper bound for exclusion |
|---|---|---:|
| +20 µm | Witness | ≥1.007737 mm |
| +30 µm | Witness | ≥1.003535 mm |
| +38 µm | Witness | ≥1.000159 mm |
| +38.379 µm | Hold | No decision at this boundary |
| +39 µm | Excluded | ≤0.999380 mm |
| +50 µm | Excluded | ≤0.988380 mm |
| −50 µm | Witness | ≥1.001743 mm |

The [17 fixtures](results.tsv) use the earlier 0.640 mm squares, 0.950 mm bores, 0.005 mm insertion error and 0.100 mm installed error. Component rotation and translation allowances match U674. The two final fixtures change bore yaw or extend a fillet. The X and yaw returned by the insertion solver can differ from the bore row's nominal transform. Do not interpret the numerical transition under a uniform shift as a bound on independent bore errors.
