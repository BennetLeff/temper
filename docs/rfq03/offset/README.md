# J3 clearance under displacement · U123–U126

**Carry the coordinated placement into low-voltage review only.** These are disposable derivatives of the [U122 controller](../returns/README.md). The RFQ board has not changed. Keep stage15b and R8 disconnected. Their J4 pin 1 functions are incompatible.

## U123 · Bound the capacitor-only option

U100 placed C43 at (208.225, 21.550) mm. The nominal distance to J3 was 1.155875 mm. Moving each part 0.080 mm toward the other reduced it to 0.995875 mm. The 1 mm project target requires 1.160 mm nominal to guarantee the gap for arbitrary translations up to 0.080 mm per body.

The [STEP check](solids.py) holds J3 and C43 orientation fixed. For C43, the 20 mm board edge and 0.4 mm half-body depth require center Y ≥ 21.560 mm to reserve 1.160 mm at the edge. The search spans X 206.250–214.250 mm and Y 21.560–22.500 mm. This is the local row under J3. It excludes rotations, package changes and other rows.

The [22 cells](cells.tsv) cover the strip without gaps. At the center of each cell the solver takes a point from each body. When C43 translates, their separation bounds the minimum distance from above. The largest separation of those points in a rectangular cell occurs at a corner. Even the largest upper bound, 1.159926513 mm, is below 1.160 mm after adding a 0.000001 mm numerical guard. Moving C43 alone in this strip cannot provide the requested modeled allowance. The very small difference is a property of these nominal solids. It is below the precision of any measurements supplied for this assembly.

## U124 · Move the connector and protection parts together

The [placement program](place.py) increases board Y by 0.021 mm for C42–C45, 0.040 mm for J3 and 0.032 mm for D2–D5. It keeps each X, side, angle, net and lock. The comparison uses the exported geometries, including the four moved connector holes.

| Local minimum | U122 nominal | Coordinated nominal | Lower bound at 0.080 mm each | Lower bound at 0.100 mm each |
|---|---:|---:|---:|---:|
| Package to J3 | 1.155875 | 1.166125 | 1.006125 | 0.966125 |
| Capacitor to board edge | 1.150000 | 1.171000 | 1.011000 | 0.971000 |
| Adjacent packages | 1.210000 | 1.210000 | 1.050000 | 1.010000 |

All values are millimetres. [Direct opposing Y translations](bodies.tsv) and [independent displacement bounds](budget.tsv) identify D3/J3 as limiting. The C43/J3 lower bound improves to 1.014875 mm. For positive margin at D3/J3 the combined displacement must be below 0.166125 mm. A 0.080 mm budget on each side leaves only 0.006125 mm. At 0.100 mm per side the actual translated solids fail. The sensitivity cases do not establish a process tolerance. Include placement, rotation at the closest points, molded dimensions, thermal effects, board profile, soldering and reassembly in a real budget.

## U125 · Reject changes that pass DRC and lose return coverage

The [control](control.tsv) moves the capacitors, connector and diodes by 0.040, 0.080 and 0.110 mm. It passes expanded refill DRC. At +0.125 mm D3 loses 0.012776 mm² of In4 coverage and the negative external sense line loses 0.030374 mm² of In1. A second candidate achieved 1.019125 mm under displacement but reduced one drilled-edge gap to 1.164923 mm, below the 1.200 mm project screen. The trial rejects both. An early shortcut missed a 0.150 mm clearance rule by 0.006 mm.

The retained placement also moves the RTD_SCK via from (209.720, 26.410) to (209.696, 26.430) mm and shifts one In2 sense bend 0.036 mm. Two front traces no longer double back. The [artwork reader](junction.rs) checks each endpoint of the existing J3.4 through-pin branch against the original after undoing the three known displacements. The opening angle increases from 82.459° to 82.615°. Any other new reversal fails.

- The closest [analog drilled edges](vias.tsv) are 1.203102 mm apart. The previous minimum was 1.207218 mm. There is only 0.003102 mm of nominal margin. [The independent opening test](openings.tsv) clears all 722,152 pairs at both design and exported centers.
- All eight [backside branches](branches.tsv) retain +0.175 mm coverage. The control and branch tables use the same columns as the [earlier projection](../margins/projection.tsv), in the same order.
- All 22 analog nets and all four UI_SCK layers retain +0.130 mm [ground coverage](planes.tsv). The 14 In2 supply comparisons preserve exactly the same via membership and pair sets. RTD_SCK and J7_SCK still have 38 and seven nominal regions. RTD_SCK uncovered area increases from 0.218024 to 0.218500 mm². Review these paths with the display active.
- The minimum J3 [mask gap](solder.tsv) increases to 0.445081 mm. The original 198 via-to-SMD contacts from U122 remain, including four back contacts. Keep filled and capped vias and the two-sided assembly review.

## U126 · Rebuild and inspect

Use the [controller environment](../returns/README.md) and the [OpenCascade setup](../margins/README.md). From the integration checkout run

```sh
sh docs/rfq03/returns/check.sh /Users/bennet/Desktop/temper --offset
```

The command reconstructs U122, the failure control and the coordinated placement. The [board check](boards.sh) uses the same DRC and layout checks as U122. The [inspection](inspect.sh) re-reads the six Gerbers, both ground planes, Excellon file and STEP solids. The 5,694 [strokes](strokes.tsv) and 1,328 via flashes per plane must match the loaded board. The 60 component holes must match the shifted footprints. The comparison keeps [signal separation](signals.tsv) distinct from the ground projection. The [manifest](results.sha256) pins the scripts and measurements. Physical fit, noise, release and supplier conditions stay open.

## U127 · Include the header in the power screen

The [R43 overlay](chassis/fit.tsv) uses the same s57/U61 placement and the eight actual back-side parts. It also measures the shifted J3 solid itself against the power-class objects. This changes which object limits the clearance. The 8 mm value is the project's mechanical review screen. It does not establish electrical insulation or operating clearance.

| Nearest object on controller | Original mounting pattern | U90 pattern 2.5 mm forward |
|---|---:|---:|
| J3 header | 7.115875 mm | 9.615875 mm |
| C42 | 7.815867 mm | 10.158848 mm |
| C43 | 7.827413 mm | 10.167734 mm |

The modeled J3 withdrawal envelope retains 1.293207 mm to C40. The full-height envelope retains 1.535000 mm. The separate lead, tool, snap support and coax checks are still required. The forward comparison assumes six shifted mounting features. It does not move the real mounting holes or establish the fit of a cable assembly. Keep the original mount on hold and check the forward one with real plugs, supports and the enclosure before adoption.

To add this comparison to the preceding replay, run

```sh
sh docs/rfq03/offset/chassis/check.sh /Users/bennet/Desktop/temper
```

The [chassis check](chassis/check.sh) runs the U126 board checks, rebuilds the R43 assembly, verifies the unchanged control and compares the measured placements. The [adaptation](chassis/fit.patch) moves the full-height envelope with J3, checks every other unmodified component location and evaluates both mounting patterns.
