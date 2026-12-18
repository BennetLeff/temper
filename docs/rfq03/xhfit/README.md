# XH insertion and installed J3 clearance · U638–U640

**The modeled 0.050 mm spacing allowance cannot guarantee rigid insertion.** The checks use archived coordinates and synthetic deviations. No actual bore, connector lot or assembly was measured. Keep J4 disconnected and manufacture on hold. Leave the RFQ, drill sizes and placement unchanged.

## U638 · Rotation of an ideal row

The [31 centers](../j3posts/holes) are spaced 2.500 mm apart. The [section data](../j3posts/sections.tsv) show 0.300 mm of lateral displacement between the two section planes at all twelve outside posts. A circle enclosing both sections of one such post would require a diameter of at least 1.137190 mm. A centered square of side 0.640 mm requires 0.905097 mm even without bending. The ideal comparison below assumes straight, sharp square posts and vertical round holes. The outside models do not meet those assumptions. Obtain actual profiles, compliance, seating, retention and solder evidence before deciding fit.

For side s = 0.640 mm and diameter D = 0.950 mm, a center offset (x,y) in the post axes requires a bore radius of at least hypot(s/2 + |x|, s/2 + |y|). This convex symmetric function is smallest in the worst case over the two end posts when their errors are opposite. The interior errors then interpolate between those limits. At absolute yaw θ and end span L, the exact required diameter is

`hypot(s + L(1 − cos θ), s + L sin θ)`.

For a center error of magnitude e, the farthest corner is at least hypot(s/2 + e, s/2) away. Thus e ≤ 0.031035 mm and the end-to-end error 2L sin(θ/2) cannot exceed twice that bound. Over this small angular range the required diameter increases with yaw. The [solver](fit.py) bisects it to contact.

| Header | End span (mm) | Maximum absolute yaw (°) | Diameter at 0.500° (mm) |
|---|---:|---:|---:|
| J3, J9 | 7.5 | 0.472397 | 0.952693 |
| J7 | 27.5 | 0.129186 | 1.088717 |
| J10, J12 | 5.0 | 0.707287 | 0.936588 |
| J15 | 10.0 | 0.354627 | 0.969021 |

## U639 · Spacing counterexample

Move only hole 2 of each row by +0.035 mm in both board axes. The end span stays nominal. Every pairwise spacing vector changes by at most 0.0494975 mm, a stronger comparison than checking distances alone.

After any rigid translation and rotation, post 2 stays at the midpoint of posts 1 and 3. The difference between the second center error and the mean of its neighbors is therefore the full imposed displacement, up to sign. Project along the rotating post diagonal nearest the displacement. Each individual error can project by at most R = D/2 − s/√2 = 0.022452 mm in either direction because a corner lies on that diagonal. The displacement projects by at least 0.0494974 cos(θ) mm, exceeding 2R for every possible yaw. All six [deficits](results.tsv) are positive. This example tests an interpretation of the spacing allowance. Supplier acceptance remains open.

Conversely, for these ideal straight posts at zero yaw, a sufficient pairwise vector error limit is 0.038887 mm. The minimum enclosing circle of the center errors has radius at most their maximum pairwise distance divided by √3. A circle supported by two points needs only half their separation. With three supporting points, some arc between neighbors is at least 120° and at most 180°, so its chord is at least √3 radii. Translating the row to the circle center leaves all errors within R. No plating, stamping or measurement allowance is included.

## U640 · Use distinct screens for insertion and rear clearance

Run from the repository root with Python 3. Each template emits tab-separated headers and the required pin names. Fill a separate copy with measurements in mm. Blank or incomplete inputs fail.

```sh
sh docs/rfq03/xhfit/check.sh
python3 -IB docs/rfq03/xhfit/fit.py --insert template
python3 -IB docs/rfq03/xhfit/fit.py --rear template
python3 -IB docs/rfq03/xhfit/fit.py --insert measured-bores.tsv
python3 -IB docs/rfq03/xhfit/fit.py --rear installed-j3.tsv
```

For insertion use a common coordinate system for each header. At one chosen yaw, enter the center of a guaranteed circular opening through the entire finished bore and its minimum diameter. Supply the center, full width and full height of a board-axis rectangle enclosing the entire swept post profile during insertion. Include the bend and orientation uncertainty. Enter combined remaining radial errors in `error`. Use the same initial part pose for every post on the row.

Each corner restricts the common translation to a disk centered at bore center minus corner, with radius half the minimum diameter less the radial errors. The solver inspects centers and boundary intersections after slightly shrinking these disks. It rechecks the mean of feasible candidates against every original disk and subtracts a 0.000001 mm numerical guard. A WITNESS gives the additive translation and remaining reserve. NO_WITNESS means this conservative screen found none at the chosen yaw. Restrict the translation separately for chassis, housing and harness fit. A witness alone cannot establish assembly feasibility.

For installed J3 enter the complete board-coordinate bounds of each rear post and solder envelope at the actual installed pose. Top is the smaller Y. Include any remaining radial uncertainty in `error`. The calculation uses the eight [shifted rear components](../j3posts/shifted/anchors), each enlarged from a nominal 1.6 × 0.8 mm box for ±0.500° yaw, 0.100 mm radial motion and a separate 0.000001 mm numerical guard. The minimum modeled requirement is 1 mm. This screen never infers installed coordinates from the insertion solution.

The [tests](test.py) checked all 32 [archived pairs](../j3posts/shifted/tails.tsv) using the original outer-bend envelope and 0.100 mm post allowance. The enlarged component boxes give 1.010765154 mm at C44 to J3.4, within 0.000002 mm on the conservative side of the archived result. Increasing the allowance to 0.111 mm fails. The replay checks the [input hashes](inputs.sha256), six ideal translations, the diagonal failures, a shared translation, two undersize cases and twelve malformed inputs. It does not rerun KiCad or establish actual process tolerances.
