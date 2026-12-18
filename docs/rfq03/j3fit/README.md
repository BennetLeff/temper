# J3 placement and displacement · U141–U143

**The revised placement clears 0.100 mm per side in the translation model.** The smallest residual above the 1 mm local target is 0.010 mm. The original mounting pattern still misses the separate 8 mm mechanical screen. Keep manufacturing on hold and J4 disconnected.

The power identity is native-21 stage15b in the original root's `hardware/CURRENT.tsv`, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. R8-VIA source SHA-256 is `6dc18e60b5d52bc079b11284bbcb4ebac08c07a96a4a2a672034d10ab7c0edea`. This study starts from the [U135 controller](../stencil/README.md) and edits disposable copies only. The quote is unchanged. The separate [R43 overlay](../offset/README.md) uses the historical s57/U61 placement. Its power distances apply only to that assembly.

## U141 · Shift the limiting parts

The [edit](place.py) moves C42–C45 inward by 0.039 mm, J3 by 0.078 mm, D3 by 0.122 mm and D5 by 0.045 mm along positive board Y. D2 and D4 stay put. X, side, orientation, lock state, parts, pad sizes and zone definitions remain fixed. This equalizes edge and neighbor margins. The four connector drills follow J3. The six chassis mounting features stay fixed on the PCB. The existing D3 to D4 horizontal clearance caps further improvement at this spacing while the bodies still overlap in Y.

| Closest pair | U135 nominal | Trial nominal | Trial at 0.080 each | Trial at 0.100 each |
|---|---:|---:|---:|---:|
| D3 to J3 | 1.166125 | 1.210125 | 1.050125 | 1.010125 |
| Capacitors to edge | 1.171000 | 1.210000 | 1.050000 | 1.010000 |
| D3 to D4 | 1.210000 | 1.210000 | 1.050000 | 1.010000 |

All values are millimetres. The [OpenCascade comparison](cad.sh) re-exports both boards and checks each solid's displacement. [Opposing Y translations](bodies.tsv) reproduce the U135 D3 failure at 0.966125 mm. The [bound](budget.rs) subtracts twice the allowed translation magnitude from each closest distance, including independent edge variation. This covers any direction within each displacement radius. It does not allow 0.100 mm simultaneously on each axis. At [0.105 mm each](budget.tsv) the edge and neighbor margins reach zero. The figures are numerical sensitivity tests. They leave little room for angular placement, housing dimensions, profile error, soldering, thermal growth, plug load, board bending and reassembly. Measure those contributions on real parts and fixtures before using any budget as an acceptance tolerance.

## U142 · Keep the returns covered

The control uses the same placement. It moves the RTD_SCK via to (209.696, 26.570) mm, the negative external sense via to (210.500, 27.875) mm and an In2 sense bend to (213.800, 24.955) mm. It passes expanded refill DRC. At +0.130 mm the [negative sense projection](planes.tsv) misses In1 by 0.014612 mm² on F.Cu and 0.003747 mm² on In2. Reject it.

The retained trial also moves the negative force via to (214.650, 25.525) mm. Two sense bends and one clock bend follow the coordinates in the edit. An exploratory merge of existing ground windows produced a saved-fill short at the shifted sense via. The retained trial uses no window change. Its expanded saved and refill DRC and stable saved DRC pass, including parity and opens. The two expanded checks enable every rule. Stable retains four ignored checks. The 22 controller layout checks and DFM comparison also pass.

- The [artwork replay](read.sh) reconciles 5,694 strokes, 1,328 vias and both ground planes with the saved board. The J3.4 opening increases from 82.615° to 82.652°. [Changed nets](lengths.tsv) keep their stroke counts. The [analog via drill minimum](vias.tsv) rises from 1.203102 to 1.207218 mm. The closest local negative force to ground gap is 1.215957 mm. All 722,152 [opening comparisons](openings.tsv) clear the +0.125 mm screen at both design and exported centers.
- All 22 analog nets, UI_SCK and J7_SCK retain +0.130 mm projection. All eight [back branches](branches.tsv) retain +0.175 mm. The 14 supply comparisons preserve memberships and pair sets. RTD_SCK has 37 uncovered nominal regions totaling 0.215962 mm², down from 38 and 0.218500 mm². The [positive force exposure](signals.tsv) within 0.5 mm of RTD digital routing increases from 0.526435 to 0.593745 mm. Check noise with the display active. This trial is separate from the RTD clock redesign.
- The [J3 mask minimum](solder.tsv) increases to 0.484075 mm. C42.2, C43.2 and C44.2 still overlap the nominal ground drills by 0.015 mm. [All 197 contacts](mask.txt) match U135, including 185 entering paste and 12 between windows. The [fresh artwork](plots.tsv) retains 16 backside apertures. Keep fill and cap on every 0.300 mm plated via, with supplier review of both stencil faces and registration.

## U143 · Check the enclosure and withdrawal

The [R43 comparison](fit.tsv) puts J3 7.193875 mm from the modeled power board on the original mounts. Moving the controller and all six support locations 2.5 mm forward gives 9.693875 mm. These are modeled clearances only. The 8 mm screen does not establish electrical insulation. The expanded withdrawal envelope falls from 1.293207 to 1.226965 mm at C40. The full-height housing retains 1.457000 mm. Check a real plug, lead exit, tools and support loads through insertion, service and hot reassembly before adopting a mount change.

To reproduce from the integration checkout, use the [U137 environment](../stencil/README.md) and run

```sh
sh docs/rfq03/j3fit/check.sh /Users/bennet/Desktop/temper
```

The [runner](check.sh) rebuilds the pinned source through U135, repeats the [trial and control](run.sh), compares the [stencils](stencil.sh) and checks the [assembly](chassis.sh). The [manifest](results.sha256) pins programs and expected geometry. Scratch PCB serialization can vary across rebuilds.
