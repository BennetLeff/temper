# J3 underside review · U93–U96

**Keep RFQ 03 on hold.** Retain the [revised positions](positions.tsv) and the U90 forward mounting study for review. The current mount misses the 8 mm project screen at two capacitors. The revised layout clears the analog projection test, but the modeled gap between J3 and D3 exceeds 1 mm by only 0.005 mm. That margin cannot establish production fit without tolerances.

This is a disposable derivative of [U92](../placement/README.md), using the via-centered R8 controller. U88's front-side moves are absent. These measurements use the s57/U61 and R43 assembly overlay. They confer no result on the selected stage15b board. Keep stage15b disconnected from R8. J4.1 carries 15 V on stage15b and is a logic input on R8.

## U93 · Ground reference under eight sensor branches

C53 keeps analog routing on F.Cu and In2 over In1. U92 moves eight short branches to B.Cu, where the six-layer stack puts In4 ground next to them. **This is still a departure from C53.** Noise, coupling, return current distribution and physical assembly remain unverified.

The [trial generator](change.py) adds a priority-one In4 selv_gnd zone at X 204.84–215.16 and Y 21.89–24.80 mm with 0.190 mm local clearance. The underlying zone retains 0.250 mm. The project minimum remains 0.150 mm. The trial retains 0.280 mm minimum zone width, 0.300 mm thermal gap and 0.400 mm spokes. Local clearance is a design change requiring review. No DRC exclusion was added.

The [projection](measure.py) merges the saved In4 ground fills and uses only the largest continuous polygon. Each direct return via lands in that polygon. For each branch, subtract the matching J3 pad plus 0.200 mm from the trace and destination land. Measure any remaining area outside that plane. The additional columns grow the trace and land while keeping the terminal allowance fixed. Polygon approximation uses 1 µm error, outward for the test copper and inward for the allowed terminal region.

The 0.125 mm case transfers the earlier In1 antipad margin to this trial as a sensitivity test. This independent calculation uses the actual local ground net and merges multiple zones. It does not claim Zapote's native classifier accepted the new routes.

| [Variant](projection.tsv) | Change from U92 | Branches with a gap | With 0.125 mm growth | With 0.175 mm growth |
|---|---|---:|---:|---:|
| original | None | 8 | 8 | 8 |
| narrow | 0.195 mm local clearance | 7 | 8 | 8 |
| pour | 0.190 mm local clearance | 0 | 4 | 4 |
| moved | Positions and two ground via moves only | 8 | 8 | 8 |
| offset | 0.190 mm and revised positions except D4 at 212.910, 25.100 | 0 | 1 | 4 |
| final | 0.190 mm and revised positions | 0 | 0 | 4 |

D4 in the offset case passes expanded DRC while leaving 0.005538 mm² outside ground in the 0.125 mm case. Retain this counterexample. The 0.175 mm case still exposes gaps on all four diode branches.

The [fill comparison](changes.tsv) isolates the pour with both sets of placements. In each pair, only In4 ground changes above 0.000001 mm². All 1.829807 mm² of symmetric difference falls inside the new rectangle plus a 0.5 mm border. The placement-only control also reproduces the final B.Cu ground change, including a remote 0.000173 mm² sliver at X 182.068–182.120, Y 21.510–21.562. At this corner near the UI_CS_EXP_N via, the saved B.Cu ground contour replaces two intermediate vertices with one and loses this small area. The replay checks its bounds and area. The reason for the remote refill change remains unresolved.

## U94 · Placement and return paths

The four capacitors move 0.140 mm toward the edge. D2–D5 move to clear the plane openings and the header. Only two vias added in U92 move, both on ground. D3 moves from (209.900, 24.400) to (210.000, 24.300) and D4 from (212.900, 25.400) to (213.050, 25.400). After reload, all pad nets, locked traces and via identities must survive. The check permits only those two via positions to differ.

Signal runs span 1.647–2.703 mm. C42 is 0.103 mm longer than in U92 and still meets the 3 mm pin-to-pad screen. The nearest through-ground transition at each pin is 1.525–2.095 mm away. J3.4 uses the nearby D4 transition for this locality test. The D5 return via itself is 4.080 mm from J3.4. Moving it closer to (216.400, 24.720) produced a short to rtd_force_n and was discarded.

KiCad 10.0.4 checks a fresh pcbnew refill with via centering enabled and four original checks still ignored. The pinned 10.99.0 build promotes all five original ignores to warnings and checks both saved copper and a new refill. Each run includes all track errors, warnings, exclusions and schematic parity. All three returned zero violations, opens and parity findings. The 22 side-aware layout checks and [local DFM counts](../placement/reverse-dfm.json) reproduce. This does not clear unrelated boards or historical warnings.

## U95 · Underside and chassis

The [STEP replay](fit.py) re-registers the [U92 control](control-fit.tsv) and [revised trial](fit.tsv). It checks unchanged object bounds, uses exact distances after conservative box pruning and tests the eight moved parts against the other retained solids. The original and 2.5 mm forward poses share local header and support dimensions. The forward pose assumes the [new six-hole floor pattern](../placement/README.md). The flat floor distance is checked against the original solid and both sets of hole positions.

| Minimum nominal gap | Revised trial, mm | Limiting pair |
|---|---:|---|
| Fixed J3 | 1.005369 | D3 to J3 |
| Between moved parts | 1.010000 | D3 to D4 |
| Board edge | 1.010000 | Capacitors to edge |
| Other mounted part | 2.991325 | C42 to J10 |
| Snap support | 3.768493 | D5 to post |
| Chassis floor | 11.115000 | Capacitors to sheet |
| 33 power-class objects, original | 7.668365 | C42 to PCB slab |
| 33 power-class objects, forward | 10.005678 | C42 to PCB slab |
| Full-height housing box | 1.575000 | J3 to C40 |
| Expanded withdrawal box | 1.327672 | J3 to C40 |

The original U92 model gave only 0.877787 mm to J3 at C42 and C45. The trial raises both to 1.016073 mm. The maximum rear protrusion of these eight parts is 0.885 mm. C43 also misses the original power screen at 7.680133 mm. The project counts the entire power PCB slab among the 33 objects. These distances do not establish electrical isolation. The shift improves this local screen only. Confirm actual connector and solder shapes, housing datum, mounting tolerances, J12, lead paths and termination clearances before combining revisions.

## U96 · Solder access and drill identity

The [20 lands](lands.tsv) have zero local mask expansion. The [planar check](solder.tsv) uses the actual round-rectangle and oval radii. The smallest opposing mask gap is 0.304163 mm at D4.2 to J3.4, followed by 0.319125 mm at D2.1 to J3.1. Growing both openings by 0.150 mm would leave 0.004163 and 0.019125 mm respectively. This is a sensitivity scenario. No vendor tolerance or soldering access is implied.

The [drill audit](drills.tsv) compares 999 copper SMD lands and 10 J11 contacts with every via on each board. Nine paste-only U4 features are excluded. The independent integer calculation includes exact tangencies. It checks every contacting pair and center classification against KiCad effective shapes with a 1 nm allowance for the strict collision predicate.

| Board | Ø0.300 mm vias | Drills touching SMD copper | Centers in or on SMD copper | Backside contacts |
|---|---:|---:|---:|---:|
| Standard-vias R8 | 1,326 | 196 | 154 | 0 |
| U92 | 1,329 | 199 | 153 | 4 |
| Revised trial | 1,329 | 200 | 157 | 5 |

C42–C45 and D5 have return drill openings on their ground lands. D2 has only 0.050 mm nominal separation. No via touches the J11 contacts. The older controller decision log's 387 count belongs to an earlier review and was not reproduced on R8. The table counts distinct drill openings, independent of the larger annular copper. **Retain planar epoxy fill and copper cap for every via on this controller option.** Confirm CAM interpretation, two-sided cost, assembly order, through-hole solder access and joint inspection. Never apply the trial count to the RFQ files.

A fresh temporary Excellon export maps uniquely to 1,329 through vias, 55 plated component holes and five unplated holes. Tool function, plating, gauge and coordinates are checked to half the 0.001 mm output increment. The three 0.9906 mm unplated drills export as 0.991 mm. Rounding moves 401 via centers by at most 0.0005 mm per axis and changes no SMD contact or center classification against nominal copper. This checks the drill export only. A revised Gerber, stencil, placement and order pack still needs its own review.

## Replay

Run from the integration worktree with the same pinned development CLI used in [U92](../placement/README.md) set in `KICAD_DEV_CLI`. The standard run uses KiCad 10.0.4, its pcbnew Python, the installed library tables, Rust and jq. The full run adds STEP generation and the R43 OCP environment.

```sh
root=/Users/bennet/Desktop/temper
sh docs/rfq03/underside/check.sh "$root"
sh docs/rfq03/underside/check.sh "$root" --full
```

All board changes and fabrication exports stay in temporary directories. Success means the recorded results, including the failed controls and open holds, reproduced.
