# R8 placement and sensor entry · 15 December 2026

**Keep RFQ 03 unchanged. Carry the underside option into review.** The front-side reroute improves removal clearance but moves two sense capacitors farther from J3. A separate two-sided study puts all eight protection parts within 2.60 mm of their pins. It changes the assembly process and analog routing. Neither study is an order package.

**Keep stage15b and R8 disconnected.** The selected stage15b puts 15 V on J4.1 where R8 expects logic feedback. The mechanical study uses only the separate [s57/U61 overlay](../integration/README.md) in the R43 donor. The 69 baseline inputs and R8 source hashes matched. No changes to the selected hardware, firmware, quote or production CAD.

## U88 · Front-side routing control

Start with the [via-centered controller](../coverage/README.md) in a disposable copy. The [three position changes](positions.tsv) are measured in KiCad coordinates with positive Y down. The position export negates Y. C43 moves by (−0.260, +0.330) mm, C44 by (−0.125, +0.330) and U36 by (−0.150, 0). Leave the headers in place on the PCB.

| Trial on R8 | Violations | Opens | Parity findings | Ignored checks |
|---|---:|---:|---:|---:|
| Move only, headless 10.99.0 after refill | 14 | 0 | 0 | 5 |
| Reroute, KiCad 10.0.4 after separate refill | 0 | 0 | 0 | 4 |
| Reroute, all five diagnostics enabled on 10.99.0, saved and refilled separately | 0 | 0 | 0 | 0 |

- The [control](drc.tsv) produces five clearance violations, four shorts, four mask bridges and one narrow connection. Zero opens alone misses all of them. The combined 10.0.4 CLI refill and DRC crashed on this Mac. The stable replay explicitly clears and refills zones through KiCad 10.0.4 pcbnew, reloads the file and runs CLI DRC separately with via centering enabled. The pinned headless executable checks saved and refilled copper independently.
- The [route changes](tracks.tsv) edit 22 unlocked front segments and remove six. The board retains 1,078 pads, all 1,326 vias and the original locked traces. Nine pads move. The trial has 5,752 traces. The [local DFM check](dfm.json) and the 22 project checks pass. The [drill comparison](drills.json) measures signed hole-to-pad distance for those nine pads only. C44.1 improves from −0.175 to +0.155 mm. U36.3 and U36.4 still overlap same-net via holes. Retain the R8 fill-and-cap requirement.
- The 343 exported positions differ only at the three moved parts. The existing RFQ contains 12 XY offsets against raw KiCad and uses 270° for U36 where KiCad gives 0°. Preserve the reviewed transform if an assembly revision is prepared. Do not reuse the previous CPL for either study.
- The front-side trial PCB SHA-256 is `f4e6b4d6bd7e7c55a0ced2698eaa5160aa7e2313e2857543b785a825037f86f4`. The scripts regenerate it privately. No generated board is a released revision.

## U89 · J3 protection distance

The sensor-r3 change request asks for 220 nF and TVS protection within 3 mm on each line, with a separate via to selv_gnd. Controller decision C37 explicitly documented a placement deviation. The existing layout check tests that both kinds of part are present on each pin. Its [distance columns](protection.tsv) are informational. C37 does not establish electrical performance at the larger distances.

| R8 part | Original pad edges, mm | Trial pad edges, mm | What changed |
|---|---:|---:|---|
| C43 at J3.2 | 4.071 | 4.489 | 0.418 mm farther away |
| C44 at J3.3 | 3.315 | 3.660 | 0.345 mm farther away |
| C45 at J3.4 | 2.845 | 2.845 | Only part within 3 mm by edge distance |
| D2–D5 | 4.669–5.028 | 4.669–5.028 | All four remain outside |

The [eight measurements](edges.tsv) compute minimum copper-edge distances from the actual oval and rounded pads. Seven exceed 3 mm even using this favorable measure. All eight exceed 3 mm center to center. Each ground pad has a direct 0.400 mm F.Cu segment to its own through via on both boards. C43 and C44 keep their locked return traces. The endpoints sit 0.138 and 0.145 mm inside their moved pads.

**The two inner pins cannot satisfy both placement screens with the present top-side packages under these assumptions.** Use the [U87](../trunk/README.md) centered XH box, 0.5 mm expansion on every face, 1 mm mechanical gap to component boxes, orthogonal rotations, unchanged body heights and no board overhang. In board coordinates the expanded box spans X 203.35–216.65, Y 20.600875–27.300875, starting at Z 3.06 mm.

| Candidate region relative to the plug | Capacitor | TVS |
|---|---:|---:|
| In front, with X overlap, minimum pad gap | 3.222 mm | 3.250 mm |
| Either side, with no X overlap, minimum pad gap to either inner pin | 4.125 mm | 4.350 mm |
| Behind, greatest possible Y of the far edge | 19.054 mm | 19.251 mm |

For X overlap the necessary Y gap is √(1 − ΔZ²) in mm. Subtract the greatest allowed pad extension toward the connector and use the nearest edge of the J3 pad. Behind the connector, even the smaller body dimension crosses the board edge at Y 20. For disjoint X intervals the calculation credits zero additional X clearance, including diagonal placements. The [calculation](entry.rs) tests these bounds independently of the routed positions. They apply to this conservative box model. A measured housing, changed package, different connector or a different clearance requirement can change the conclusion.

## U90 · Move the controller in the enclosure

Translate the whole controller and its supports 2.5 mm toward the front, along negative world Y. This is independent of the three footprint changes. Compare the 344 freshly exported STEP objects with the originals, allowing only the three specified local shifts. The new R8 world transform is (x − 58, 107.5 − y, z + 23) in mm with PCB Y down.

| Fixed body to U61 PCB solid | Before, mm | After, mm |
|---|---:|---:|
| J3, J10, J12, J15 | 7.076 | 9.576 |
| J9 | 7.174 | 9.674 |
| J14 | 7.955 | 10.455 |

The closest measured J13-to-slab gap is 8.501 mm. Board-solid spacing is 8.630 mm. These are physical distances to a board solid. They do not qualify insulation, creepage or live operation.

The shift requires a new chassis pattern. All six moved snap supports intersect the old base by 12.645 mm³ each. The R43 floor is 2.032 mm thick from Z 8.968 to 11, per the R32 shell change and STEP. The original Ø10 underside recess is 0.532 mm deep with a 1.5 mm land and a Ø4 hole. The earlier 3 mm floor description is stale. The modeled lower barb extends 0.668 mm below the newer floor.

The [replacement model](mount.py) restores the six cut volumes digitally and then cuts only at the shifted centers. It checks a solid 2 mm annulus around each recess before cutting, including near the J13 slot. The result is one valid solid with unchanged volume. All six support intersections with the replacement sheet and R8 board measure zero volume. The closest post to the front lip has 2.468 mm clearance. This is a fresh-blank study. Drilling overlapping holes in an existing plate would not reproduce it. Confirm forming, fastener loads, tolerance and latch engagement.

## U91 · Plug removal and cable exit

[Conservative component boxes](neighborhood.tsv) and [STEP measurements](fit.tsv) independently test 30 mm vertical withdrawal. All five centered plug boxes meet the 1 mm local screen after expanding 0.5 mm per face. The smallest remaining margin is 0.011 mm at J3.

| Expanded sweep | Original box gap, mm | Trial box gap, mm | Trial gap to STEP solids, mm |
|---|---:|---:|---:|
| J3 | 0.802 | 1.011 | 1.037 |
| J12 | 0.934 | 1.079 | 1.226 |

The older C53 full-height box still leaves **0.995 mm to D2** at its prescribed center. Moving only that box's center by +0.049125 mm in world Y to the header center gives 1.044 mm. Keep the actual latch, plug datum, removal path, adjacent solder and placement tolerance open. The result depends on the model.

The [five moved leads](leads.tsv) use the U83 branch arcs and the U80/U82 sampled paths. J3 and J12 are 52.00 and 94.70 mm long to their nominal exits, with 2.6 mm separation. J14 limits wire clearance to the 33 power-class bodies at 8.923 mm. Its exit comes within 0.984 mm of its own header and 3.214 mm of the closest unrelated object. The 178 other pair comparisons exclude seven intended joints. The old J9 clips still overlap the trial bundle by 0.55 mm. Keep the revised clip study and wall entry review.

Of 206 retained surrounding objects, two historical interfaces remain below 1 mm to the moved assembly. The J13 DC lead touches its header model and the Wi-Fi coax is 0.055 mm from U4. These are intended termination areas. Reroute and verify their actual mates, access, slack and ties. No cable is cut to these lengths.

## U92 · Underside alternative

Start again from the same via-centered R8. Do not apply any of the U88 moves. U36 stays at its original location. Move C42–C45 and D2–D5 to the back. Stable 10.0.4 and the expanded 10.99.0 saved and refilled checks each returned zero violations, opens or parity findings. The [eight signal runs](reverse.tsv) now measure 1.727–2.600 mm center to center. Each runs directly from its own J3 pin on B.Cu. Four capacitor returns use existing ground stitches. Four diode returns use new vias. One redundant sense via is removed. The [local DFM result](reverse-dfm.json) covers 1,329 vias, 5,755 traces and 55 plated component pads. Rebuild the drill map, assembly data and review the full via process before any adoption.

An earlier placement inherited two locked ground vias under signal pads. After save and reload their net assignments had changed. The [trial](reverse.py) requires the 1,325 retained original vias to preserve net, position, lock state, diameter, drill and layers. It checks every pad net and locked trace, the four added ground vias and zero opens. The original layout checker assumed front-side courtyards and aborted on the new placements. The [scratch patch](back.patch) selects the footprint's side at the three courtyard queries. It changes no limits.

**Analog return remains open.** Controller decision C53 keeps RTD analog signals on F.Cu and In2.Cu over In1. This alternative uses eight short B.Cu traces over In4 ground. The six-layer design has that reference plane, but this routing departs from the recorded constraint. A direct front-side via conversion produced 22 DRC findings. Do not apply it.

The [plane check](plane.tsv) subtracts actual In4 ground fill from each signal trace plus its destination land, excluding the matching J3 pad with three different allowances. The first placement left gaps under four diode lands. After adjusting those sites there is no measured uncovered area outside 0.30 mm around the J3 pads. At 0.20 mm every line still shows 0.015–0.017 mm² uncovered. Those are sensitivity cases. The larger allowance is not approved. Check the return path, digital coupling, noise, reverse-side body and solder space, two-sided assembly sequence, JLC handling and cost. The U90 and U91 assembly results belong only to the front-side experiment.

## Reproduce

Run in the integration checkout with the original local worktrees, KiCad 10.0.4, Rust, jq and the [coverage prerequisites](../coverage/README.md). Set `KICAD_DEV_CLI` to the pinned headless 10.99.0 executable for the last two commands.

```sh
root=/Users/bennet/Desktop/temper
sh docs/rfq03/placement/check.sh "$root"
sh docs/rfq03/placement/check.sh "$root" --full
sh docs/rfq03/placement/reverse.sh "$root"
```

The first command rebuilds the front-side PCB, stable DRC, placement, exact pad edges and numerical tests against stored geometry. The second adds the broken control, expanded DRC, project checks, replacement chassis and cable replay. The third independently rebuilds the underside candidate, checks the reference plane, runs the side-aware project checks and repeats the stable and both expanded DRC passes. All writes to design files stay in temporary directories. Reproducing a known hold is a successful replay.
