# Joint XH rotation and translation · U656–U658

**The 0.035 mm shift of hole 2 along both axes defeats every rigid pose in all six idealized rows.** Other fixtures fit only when the row can rotate. These are synthetic tests of the envelope model. No connector lot or board was measured. Keep the RFQ unchanged, J4 disconnected and manufacturing on hold.

## U656 · Find one pose for each complete header

Supply the same 31 records as the [U640 insertion template](../xhfit/README.md). Use one common coordinate frame for the bore centers and initial post envelopes. The minimum circular opening must hold through the finished thickness. Each initial rectangle must contain the post's entire insertion profile, including shape and lean. Include remaining radial uncertainty in `error`. The rectangle rotates with the row. The screen allows unrestricted common translation for each header independently. It preserves post identities, including the reversed J9 sequence.

From the repository root, use Python 3.9 or newer and shasum. This example uses temporary synthetic data.

```sh
sh docs/rfq03/fitpose/check.sh
tmp=$(mktemp -d)
python3 -IB docs/rfq03/fitpose/test.py --example rotated > "$tmp/input.tsv"
python3 -IB docs/rfq03/fitpose/pose.py "$tmp/input.tsv" > "$tmp/pose.json"
python3 -IB docs/rfq03/fitpose/pose.py "$tmp/input.tsv" --verify "$tmp/pose.json"
```

For measured data generate a blank file using `python3 -IB docs/rfq03/xhfit/fit.py --insert template`. Supply all dimensions in mm using finite decimals up to 20 decimal places. The board coordinate limit is ±1,000 mm. A blank, duplicate or incomplete template fails.

The [solver](pose.py) pivots around the midpoint of the first and last post-envelope centers. For a witness, rotate the entire row about that point, then add `dx_pm` and `dy_pm` in board axes. Divide pm by 1,000,000,000 for mm. With `sign` +1 the angle is twice the arctangent of the reported fraction `q`. With −1 add 180°. The positive-angle matrix maps the positive X direction toward positive board Y. Each chart uses −1 ≤ q ≤ 1. Together these cover every rotation in plane.

The full-circle search is a diagnostic. Reject poses incompatible with the intended header orientation, chassis, cable, board edges, neighbors, solder or retention. To restrict rotation use `--window -0.00436 0.00436` for approximately ±0.499616° around the input pose, or `--window 0 0` for fixed yaw. These arguments bound the half-angle tangent on the +1 chart. Use the same window when verifying. No known assembly limit follows from this example.

## U657 · Certify exclusions over intervals

At a fixed rotation, each corner restricts translation to a disk centered at the bore center minus the rotated corner, of radius half the finished diameter less the stated error. A common translation must lie in every disk. Convexity covers the entire rectangle. A nonempty intersection contains a disk center or a boundary intersection of two circles. If its boundary has no crossing or tangency, one entire disk is contained in the others. Coincident boundaries impose the same constraint. The calculation handles disjoint, nested, coincident and tangent disks. It compares integer expressions of the form `a + b√z` by sign and squaring.

For q = u/v, the rotation matrix uses cosine (v² − u²)/(v² + u²) and sine 2uv/(v² + u²), both multiplied by the chart sign. The angle changes at most two radians per unit q. On a cell of width w, a corner offset (x,y) from the pivot therefore moves from its midpoint position by at most w × (|x| + |y|). Round that expansion upward and add it to the translation disk. Empty intersection of these enlarged disks excludes every pose in the cell. A post diagonal exceeding the effective diameter independently suffices.

| Outcome | Interpretation |
|---|---|
| WITNESS | A translation found at a sampled yaw. Each rounded coordinate is rechecked against exact corner distances. The reported lower bound on spare radius is at least 1 nm. |
| EXCLUDED | A complete interval cover rules out simultaneous containment of the supplied rectangles within the guaranteed circular openings. Real profiles may be smaller or compliant. |
| UNRESOLVED | Some cells survive without a guarded witness. Their numeric entries bound possible spare radius from above in pm. Keep the hold. |

The midpoint search requires 2 nm reserve before rounding. If this fails, no pose in the cell can have more than 2 nm plus the largest disk expansion, since moving it to the midpoint costs at most that expansion. Half the post diagonal gives another bound. Use the tighter upper bound rounded up, with a 1 pm floor. The default budget is 256 cells per header. Use `--budget 8192` for finer subdivision. Cells with at most 3 nm possible reserve stop early. Reporting precision does not imply measurement accuracy.

Verification checks the input digest, all header identities, the reported witness coordinates or each interval and complete coverage of the requested domain. It reuses the exact geometry routines. Both commands return 0 for six witnesses, 1 for a valid result with any exclusion or unresolved row, and 2 for a malformed request or failed certificate.

## U658 · Reproduce the limits

The [tests](test.py) start from the [archived centers](../j3posts/holes) and check the [pinned inputs](results.sha256). The [transcript](results.tsv) gives the minimum witness reserve or maximum unresolved upper bound per group. Zero for an exclusion is a placeholder.

- Rotate the hole centers by approximately 0.895228° (q = 1/128) and translate them by (+0.120, −0.090) mm. Use 0.638 × 0.642 mm envelopes, Ø0.950 mm holes and 0.002 mm remaining error. Zero yaw excludes all six rows. The restricted window above excludes J7 and J15. The full search finds six witnesses with at least 0.020448827 mm reserve. A two-cell budget leaves all six unresolved.
- The [U639 diagonal shift](../xhfit/README.md) is excluded across both rotation charts in **146 terminal cells**. A 0.640 mm square in Ø0.900 mm and an outer 0.640 × 0.940 mm rectangle in Ø1.000 mm also fail across all angles. The latter deliberately encloses the [modeled outer bends](../j3posts/sections.tsv).
- A 0.600 × 0.800 mm rectangle in Ø1.000 mm touches the wall. This remains unresolved at fixed yaw with at most 1 pm modeled reserve. Eight modified certificates, a mismatched window and eight malformed input files are rejected.

Repeat the [installed J3 rear check](../xhfit/README.md) using the actual installed envelopes separately. A successful mathematical insertion pose establishes neither installed clearance nor physical seating.
