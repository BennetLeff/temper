# Controller placement for angular error · U182–U184

The power reference is native-21 stage15b in the original root’s `hardware/CURRENT.tsv`, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. The R8-VIA controller source SHA-256 is `6dc18e60b5d52bc079b11284bbcb4ebac08c07a96a4a2a672034d10ab7c0edea`. This study changes disposable copies of [U168](../backvias/README.md) only. Keep J4 disconnected because of its pin 1 conflict. Keep the quote unchanged and manufacturing on hold.

## U182 · Reject a larger Y move

[U178](../rotation/README.md) showed that independent rotations of ±0.250° and 0.100 mm radial shifts per part can leave D3 less than 1 mm from J3. Moving J3 by +0.020 mm and D3 by +0.040 mm along board Y creates room at the header. It also leaves [0.004227650 mm² of the expanded D3 signal branch](miss.tsv) outside the main In4 ground region at +0.175 mm. The nominal and +0.125 mm checks miss this failure. The replay keeps that case as a projection control only.

## U183 · Retain the ground coverage

The [editor](edit.py) moves four footprints from U168. D3 moves slightly right to keep the expanded branch over ground. D4 moves right to preserve the gap to D3. C44 moves toward the edge, leaving just 1.204 mm nominal body clearance there. The [STEP check](../anglefit/README.md) includes independent edge displacement and angular error. The small margins require measured placement and profile tolerances before adoption.

| Part | ΔX in mm | ΔY in mm | New board X in mm | New board Y in mm |
|---|---:|---:|---:|---:|
| J3 | 0 | +0.005 | 206.250 | 23.548875 |
| D3 | +0.010 | +0.019 | 210.340 | 25.493 |
| D4 | +0.015 | 0 | 213.155 | 25.432 |
| C44 | 0 | −0.006 | 211.845 | 21.604 |

The four J3 drills follow the header. [Six rear lands](trial.nm.diff) and [15 connected tracks](geometry.diff) move. All 1,328 vias and locked items retain their positions. The editor reloads the saved board and checks the footprint poses, pad positions, net assignments, track endpoints, widths and connectivity. The runner compares the [canonical geometry](geometry.sha256) because KiCad serialization can vary between rebuilds.

## U184 · Verify the routed trial

Run `sh docs/rfq03/extended.sh /Users/bennet/Desktop/temper` from the integration checkout. After U178, the [runner](run.sh) rebuilds both variants. The retained copy passes expanded 10.99.0 refill and saved DRC and stable 10.0.4 saved DRC with zero violations, unconnected items or parity errors. The expanded profiles ignore no checks. Stable keeps four inherited ignores. DFM and all 22 controller layout checks reproduce the earlier results.

- [All eight rear branches](branches.tsv) remain covered through +0.175 mm. C45 is longest at 2.913737 mm. The [readback](inspect.sh) reconciles 5,694 tracks and 1,328 vias with the plots. The 22 analog nets and three clocks retain coverage through +0.130 mm on the previously checked layers. The 14 supply comparisons, shared-plane clock stitches and 722,152 opening comparisons at each set of drill centers reproduce U168.
- The [eight rear ground links](all.diff) grow from 8.211568 to 8.239517 mm total. The J3.4 branch opening measures 82.642515°. The [same-layer sweep](sweep.diff) shows the positive force trace within 0.5 mm of the RTD digital group growing from 0.593745 to 0.597832 mm. Its closest gap to the RTD_SCK via falls from 0.448099 to 0.447359 mm. Check sensor noise under clock and display activity on an isolated low-voltage setup.
- The [smallest J3 mask gap](solder.tsv) rises from 0.483875 to 0.494875 mm at C44.1. The native drill contacts remain 193 front and zero rear. Keep fill and cap on all 0.300 mm vias. See the [separate artwork checks](../angleart/README.md) for stencil registration and mask sensitivity.
