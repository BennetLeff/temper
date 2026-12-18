# J3 clearance and return review · U97–U100

**Carry this alternative forward for prototype review. Keep RFQ 03 unchanged.** The closest J3 gap increases from 1.005 to 1.156 mm. Two opposing 0.080 mm placement offsets still put C43 below the 1 mm project target. The analog traces on B.Cu depart from C53, and the original chassis misses the 8 mm power screen.

These results apply only to a scratch derivative of the [U96 controller](../underside/README.md) with the s57/U61 and R43 overlay. They do not qualify an assembly or authorize a board change. Keep R8 disconnected from selected stage15b. J4 pin 1 carries 15 V on stage15b and is a logic input on R8.

## U97 · Move the limiting features

The [placement trial](positions.tsv) rotates C42 180° and moves the two outer capacitors away from the splayed header pins. They return through existing locked ground vias at (203, 21) and (218, 21) mm. C43 and C44 stay at their U92 sites. All four diodes move. D4's ground via moves to (213.40, 25.35). The U96 local In4 zone and its 0.190 mm clearance remain unchanged.

The [STEP replay](fit.tsv) checks the eight packages against each other, the header, other controller solids and the surrounding assembly. The [distance bounds](budget.tsv) use the same 1 mm local target for both variants. All numbers below are millimeters.

| Closest pair or feature | U96 | Trial | Trial lower bound with 0.050 per side |
|---|---:|---:|---:|
| J3 to moved package | 1.005369 | 1.155875 | 1.055875 |
| D3 to D4 | 1.010000 | 1.210000 | 1.110000 |
| Capacitor to board edge | 1.010000 | 1.150000 | 1.050000 |
| C42 to J10 | 2.991325 | 1.968000 | 1.868000 |
| D5 to snap support | 3.768493 | 3.658588 | 3.558588 |

For any two surfaces, subtract the maximum displacement of each surface from the nominal minimum separation. A displacement limit must include the effects of rotation, placement, profile error, deformation and part size at the closest points. The example budgets are sensitivities. Actual supplier limits remain unknown.

[Explicit STEP translations](witness.tsv) move one part and J3 toward one another along board Y. U96 drops to 0.985394 mm at D3 with 0.010 mm each. The trial retains 1.024125 mm there at 0.075 mm each. C43 becomes limiting at 1.005875 mm with 0.075 mm each and 0.995875 mm with 0.080 mm each. The board-edge bound reaches exactly 1 mm at 0.075 mm per side. Require a combined displacement below 0.150 mm at the edge and below 0.155875 mm at C43/J3 to retain positive margin.

C42 and C43 have only 7.797 and 7.808 mm to the modeled power PCB at the original mounting position. With the [U90 forward position](../placement/README.md), the nearest of the 33 power-class objects is 10.139 mm away. This assumes a fresh six-hole pattern 2.5 mm forward. The minimum floor gap is 11.115 mm. J3's expanded withdrawal envelope retains 1.328 mm to C40. J12, cable access, the supports, floor pattern and real solder geometry still need review.

## U98 · Check both reference planes

The [generator](shift.py) checks that the former 2 mm B.Cu clock link connects to the same front trace through the via at (212.1, 26.1). The trial removes that link and via. It moves the other two RTD_SCK vias to (206.10, 26.60) and (209.68, 26.41) and bends three existing F.Cu sense segments around the clock opening. The sense endpoints stay fixed. The reload check requires the same 1,078 pad identities and nets, every expected footprint position and orientation, exactly 25 changed track or via records, two removals and no other change to track endpoints, widths, layers, nets or locks.

- **In4** — [Eight B.Cu branches](projection.tsv) measure 1.977–2.872 mm. All pass with 0.175 mm growth of the trace and destination pad outside a fixed 0.200 mm allowance at J3. U96 missed four at this growth. Every pin has a ground transition within 1.956 mm in the connected plane. The dedicated C45 return via is 4.894 mm from J3.4. A nearby shared transition satisfies the locality test.
- **In1** — The [local projection](inner.tsv) covers the ten F.Cu and In2.Cu trace segments of nets beginning with `rtd_` intersecting X 205.40–212.75, Y 25.30–27.25 mm after growth. The test clips actual copper against the largest connected In1 fill. Only same-net via terminals with a nearby ground transition receive an allowance. Trace polygons round outward within 1 µm and terminal polygons inward within 0.01 µm.
- **Sensitivity** — At a strict 0.200 mm terminal allowance, the final sense-negative path retains 0.000272 mm² on F.Cu and 0.000610 mm² on In2 outside the plane before growth. At 0.205 mm, all four layer/net groups have zero uncovered area even with 0.125 mm growth. The second case adds the project's 0.005 mm polygon error in the manner of Zapote's terminal rule. These are independent local geometry tests. They do not establish native classifier acceptance, electrical performance or immunity to clock coupling.

The [zone comparison](fields.tsv) measures symmetric differences of saved fills. In1 and In4 changes stay within X 197–220, Y 20–28 mm. Against U96, differences outside the box total 0.000084 mm² on front ground and 0.000173 mm² on rear ground, plus 0.000000151 mm² on In2. The rear difference disappears when compared to U92. The cause of the remaining small refill differences has not been established.

## U99 · Keep the failed controls

[Replay](check.sh) reconstructs the via-centered source, U92 and U96 before testing three variants.

| Variant | Expanded KiCad result | Why keep it |
|---|---|---|
| conflict | Two clearance errors and one hole-clearance error | Verifies detection of a bad via and pad placement |
| back_only | Clean | Clears In4 at 0.175 mm, but at the 0.205 mm In1 allowance the grown sense-negative path leaves 0.045872 mm² uncovered on F.Cu and 0.051391 mm² on In2 |
| final | Clean | Clears both local projections at the stated allowances |

The final trial passes KiCad 10.0.4 after a separate pcbnew refill, with via centering enabled and four original ignores. Pinned 10.99.0 enables all five originally ignored categories and checks both saved and freshly refilled copper. All three runs include all track errors, exclusions and schematic parity. They return zero violations, unconnected items or mismatches. All 22 side-aware layout checks and the [local DFM check](dfm.json) pass. No new waiver is applied.

## U100 · Check solder access and drill output

The [minimum J3 mask gap](solder.tsv) moves from 0.304163 mm at D4.2/J3.4 to 0.426083 mm at C43.2/J3.2. Growing each opposing opening 0.150 mm leaves 0.126083 mm. D4.2/J3.4 increases from 0.304163 to 0.649125 mm.

The [drill comparison](drills.tsv) maps all 1,388 exported centers to 1,328 vias, 55 plated component holes and five unplated holes. Rounding shifts 401 via centers at most 0.0005 mm per axis without changing nominal contact classification. Of 200 distinct via drills touching SMD lands, five touch backside returns at C42, C43, C44, D4 and D5. C45 now clears by 0.049264 mm. D4 overlaps by 0.010 mm. Retain full epoxy fill and copper cap for all controller vias. Verify CAM, solder access, two-sided assembly and cost before any order revision.

## Reproduce

Use the [pinned KiCad setup](../coverage/README.md) and the [U96 CAD environment](../underside/README.md). From the integration worktree run one of the following.

```sh
root=/Users/bennet/Desktop/temper
sh docs/rfq03/margins/check.sh "$root"
sh docs/rfq03/margins/check.sh "$root" --full
```

The first command rebuilds the boards, controls, projections and drill comparisons and checks the stored mechanical results. The full run also regenerates STEP models, translations and zone differences. A [small patch](replay.patch) adapts temporary copies of U96 checks to the new counts, stronger In4 requirement and output locations. All board and drill outputs are disposable.
