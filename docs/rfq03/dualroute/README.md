# Combined rim route and R86 via · U336–U337

**The revised controller clears the sampled rim screen through +141 µm on all four evaluated layers.** The earlier rear limit was +130 µm. The projected minimum now occurs on the front and In2. This disposable copy leaves the RFQ unchanged. Keep J4 disconnected and manufacturing on hold.

## U336 · Check the routed copy

The [builder](build.sh) starts from the hash-checked [U324 board](../rimland/route.sha256). It applies the [three rear vertex moves](../rimheadroom/moves.tsv) before the [ct_mon via move](../maskreserve/moves.tsv). The [comparison](proof.sh) reconstructs the expected segment endpoints from the original inventory. It isolates the via change against the revised rear geometry and requires all five predicted proximity comparisons to match. The routed board retains 5,694 strokes and 1,328 vias. The exported drill list differs at one coordinate. Both reference planes, the three clock results and all 22 analog projections match the parent.

Each [sweep](first.tsv) steps by 1 µm from 0 through +151 µm. All 568 comparisons through +141 µm clear. The rear matches the independent model on every one of the 22 extensions from +130 through +151 µm. In3 has no rim copper to test. These counts include that empty control. The 0.200 mm allowance at the net's own through terminals still applies.

| Layer | First miss on U324 | First miss on U336 |
|---|---:|---:|
| Front | +142 µm | +142 µm |
| In2 | +142 µm | +142 µm |
| Rear | +131 µm | +146 µm |

The [rear signal](../rimheadroom/exposure.tsv) spends 0.133099 mm more length within 1 mm of FAN_TACH. The ct_mon route grows 0.239200 mm. Check noise on both channels independently. A projection does not measure return impedance or establish process limits.

## U337 · Reapply the shaped stencil

The [routed](route.sha256) and [shaped](outputs.sha256) copies each passed saved and refilled development DRC, stable DRC with the existing project settings, 22 layout checks and DFM. The [artwork comparison](art.sh) checks both masks, both paste layers and the nonplated drills against U325. The plated file has one translated hole. The U4 aperture reserves stay at 20.497 µm to the land boundary and 20.906 µm to the drills under the existing model.

The plotted inventory matches the [prediction](../maskreserve/README.md) with 34 via moves across the accumulated trial. Of 166 nominal land contacts, 154 touch paste. The [continuous translation check](continuous.tsv) finds at most 172 at 50 µm and 355 at 100 µm. Eleven individually reachable new holes at 50 µm yield at most six together. Keep all vias filled and capped. Obtain process and inspection evidence before adoption.

The [replay](check.sh) takes absolute paths to U324, U325, the U312 geometry reference and the original Temper root. The [controller runner](../extended.sh) supplies all four. Its final step checks [assembly placement](../placementdelta/README.md).
