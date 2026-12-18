# One J3 pose for insertion and installed clearance · U674–U675

**A valid insertion pose can fail the 1 mm rear clearance screen.** Moving all four bore centers by +0.020 mm along Y gives one such pose, but also permits another that passes. A +0.050 mm example rules out a common witness for the supplied envelopes at every yaw. These are synthetic tests. Actual post, bore, fillet and seating profiles are unknown. Leave the RFQ unchanged, keep J4 disconnected and retain the manufacturing hold.

## U674 · Carry the same transformation through both checks

Run from the repository root with Python 3.9 or newer and shasum.

```sh
sh docs/rfq03/fitjoint/check.sh
python3 -IB docs/rfq03/xhfit/fit.py --insert template
python3 -IB docs/rfq03/fitjoint/joint.py --template
```

Use a filled copy of the [31-post insertion template](../xhfit/README.md). Supply four J3 rear profiles separately. The second template uses **local offsets in mm from each initial post-envelope center**. Left and top must be negative, right and bottom positive. Enlarge the interval to include the center even if necessary for an offset tail. Bound the complete installed tail and solder profile over the entire allowed pose range. Include residual radial uncertainty in `error`. Use a distinct error budget for the insertion path. Neither profile is derived from the other. Absolute installed coordinates already measured in board axes belong in the original U640 rear check.

```sh
python3 -IB docs/rfq03/fitpose/pose.py bores.tsv --window -0.00436 0.00436 > pose.json
python3 -IB docs/rfq03/fitjoint/joint.py bores.tsv pose.json profiles.tsv
python3 -IB docs/rfq03/fitjoint/joint.py bores.tsv pose.json profiles.tsv --candidate 0 0 0
```

The [joint checker](joint.py) validates the insertion table digest and the J3 witness using [U656](../fitpose/README.md). Its diagnostic window is ±0.499616° around the supplied pose. The optional candidate is a different half-angle tangent q and two translations in mm. It must also clear the guarded insertion check. The origin is the midpoint of the two outer insertion centers. The checker rotates all four installed envelopes about that same origin and translates them by the certified displacement. The installed position must stay within the stated uncertainty of this transformation. If springback, solder movement or another process changes this relationship, obtain new bounds or use installed measurements.

The checker rounds the transformed boxes outwards, compares all four posts with eight [shifted component anchors](../j3posts/shifted/anchors) and cross-checks all 32 results against U640. The component screen retains ±0.500° rotation, 0.100 mm radial displacement and a 0.000001 mm numerical guard. It rounds the angular bound upward to 0.008726647 radians. A WITNESS requires a guarded insertion and all projected lower bounds at least 1 mm. A HOLD means the tested pose missed the screen and a different pose might pass. EXCLUDED requires the stronger bound below. Exit codes are 0 for a joint witness, 1 for HOLD or EXCLUDED and 2 for invalid data or an unverified insertion pose. This result covers J3 alone. Other headers, housing constraints, insertion forces, harness travel and actual installed clearance still need independent review.

## U675 · Prove when two separate successes cannot be combined

For a post rectangle let b be half its shorter side and r the effective bore radius after insertion uncertainty. The post contains a square of side 2b. With center offset e, a corner of that square must be at least √((e+b)² + b²) from the bore center at every yaw. Therefore e ≤ √(r² − b²) − b. The code rounds this bound upward. For a 0.640 mm square, Ø0.950 mm bore and 0.005 mm error the center stays within 0.024239 mm of the bore.

The rear rectangle contains a disk centered on that same post center with radius equal to the smallest distance to its four sides. Its four board-axis extrema stay inside the transformed rear box regardless of yaw. The checker bounds the greatest distance each extremum could have to the **unexpanded** nominal component rectangle by independently allowing the full center offset along both axes. It takes the smallest of those four upper bounds and subtracts only the two radial allowances. The actual U640 screen enlarges the component rectangle and also subtracts a guard, so it cannot report more clearance. An upper bound below 1 mm excludes every common pose for this conservative screen. It cannot establish interference in real hardware.

The [fixtures](test.py) use nominal straight squares, 0.100 mm rear error and the quantities above. The centered synthetic profile deliberately omits any unmeasured bend. Actual data must include it. [Results](results.tsv) retain both bounds, the checked transformation and the insertion reserve.

| Synthetic fixture | Insertion reserve, mm | Smallest pose lower bound, mm | Result |
|---|---:|---:|---|
| Nominal row | 0.017451 | 1.014141 | WITNESS |
| Bores +0.020 mm Y, insertion solver pose | 0.017451 | 0.994141 | HOLD |
| Same bores, zero translation and yaw | 0.003095 | 1.014141 | WITNESS |
| Bores +0.050 mm Y, solver pose | 0.017451 | 0.964141 | EXCLUDED |
| q = 1/1024 | 0.017451 | 1.006193 | WITNESS |
| Same q, extend J3.4 fillet 0.010 mm along Y | 0.017451 | 0.996193 | HOLD |
| q = 1/512 | 0.017451 | 0.998245 | HOLD |

In the +0.050 mm example the row inserts at the displaced position and the rear screen passes at nominal position. The **all-pose upper bound is 0.995363290 mm** at J3.1 to D2. Both separate results are true, but those two positions cannot represent the same joint. The tests also reject changed certificates, mismatched inputs, an out-of-window rotation, unsupported translation precision and malformed local profiles.
