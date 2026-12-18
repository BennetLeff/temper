# RFQ 03 · U21 lead and stencil geometry · U453–U455

The 69 inputs of `hardware/CURRENT.tsv` select native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. This analysis concerns only the separate R8-VIA controller in RFQ 03, archive SHA-256 `8e496ef32ef50aff237feb4780daa034602fcaa299b82836aa8c59498809d09c`, controller PCB SHA-256 `6dc18e60b5d52bc079b11284bbcb4ebac08c07a96a4a2a672034d10ab7c0edea`. The [U171 contact replay](../shortages/README.md) checks all five quoted U21 pads on copper, mask and paste.

**Keep the quoted copper for review.** A 50 µm shorter reach per side than TI’s example still leaves 300 µm past a centered maximum-span tip. Side coverage and print registration deserve closer attention. A 33 µm stencil inset is worth reviewing if the assembler can meet the relative registration budget. No board, order or stencil was changed. Keep J4 disconnected and manufacturing on hold.

## U453 · Centered lead envelope

TI [SLVS165O pp. 24 and 28](https://www.ti.com/lit/ds/symlink/tps3828.pdf#page=24) maps TPS3823A-33DBVR and TPS3823A-33DBVRG4 to DBV, five pins. Preserve the quoted A suffix and exact order code. TI [drawing 4214839/K, August 2024, pp. 31–33](https://www.ti.com/lit/ds/symlink/tps3828.pdf#page=31) gives 2.6–3.0 mm overall span, 0.3–0.6 mm from tip to gauge plane, 0.3–0.5 mm terminal width and 0.95 mm pitch. Dimensions were transcribed on 17 December 2026, Mexico City time.

All distances below are µm from the package center along X, reflected for the left row. Assume each terminal tip lies at half the overall span, so the tip is at 1,300–1,500 and the gauge-plane projection starts no farther inward than 700. The drawing does not guarantee symmetric placement of all tips. Account for package asymmetry separately. The gauge-plane position is a proxy for the inner limit of the lead projection. Actual heel, wettable length and solder fillet remain unmeasured.

| Pattern | Inner to outer X | Past outermost tip | Inward of earliest gauge point | Per side at maximum width |
|---|---:|---:|---:|---:|
| RFQ 03 | 475–1,800 | 300 | 225 | 50 |
| TI example | 750–1,850 | 350 | −50 | 50 |

The quoted full-height strip spans X = 625–1,650 after excluding the rounded ends. Even the widest centered projection fits throughout a ±50 µm X and Y displacement box. Its extreme X values are 650 and 1,550. A 51 µm Y offset can already exceed the land edge. These are projection limits only. The negative value on the TI example illustrates why the gauge projection alone cannot decide joint quality.

## U454 · Registration versus area

The quoted D12 opening matches the 1,325 × 600 µm copper land with 150 µm corner radii. Matching size gives zero guaranteed travel if the complete aperture must stay over both copper and mask opening. TI’s example uses 1,100 × 600 µm with 50 µm radii and a 125 µm stencil. Treat its area as a comparison target. TI allows assembly-specific alternatives.

For a radial relative translation bound d, the largest aperture guaranteed to fit is the intersection of all shifted lands. For d up to 150 µm this is a concentric rounded rectangle with both dimensions reduced by 2d and the corner radius by d. Its area equals width × height − (4 − π) × radius². Apply the bound **separately** to paste versus copper and paste versus mask. Independent 33 µm shifts of paste and mask relative to copper can differ by 66 µm and would exceed this budget.

| Radial budget | Area per pad, mm² | Difference from TI | Lower bound on projected overlap, mm² |
|---|---:|---:|---:|
| Quoted, zero travel | 0.775686 | +17.9116% | 0.090000 |
| 33 µm | 0.660555 | +0.4106% | 0.070200 |
| 34 µm | 0.657173 | −0.1035% | 0.069600 |
| 50 µm | 0.603916 | −8.1991% | 0.060000 |
| 75 µm | 0.523921 | −20.3590% | 0.041250 |

The [whole-micron search](screen.rs) gives 33 µm at 1,259 × 534 µm, radius 117 µm. At 34 µm or more, even the maximal contained aperture falls below the TI example area. No supplier tolerance or minimum paste area is asserted.

## U455 · Stress cases and limits

For the overlap column, assume an axis-aligned rectangular lead projection. Stress the center by up to 100 µm along X and 150 µm along Y from its nominal location relative to copper. These illustrative combined offsets allow extra lateral movement for lead position. Add the whole radial print allowance to each axis to enclose all directions. Within the aperture’s full-height strip, bound overlap along each axis by the smallest of the two interval lengths and the two distances between opposite endpoints, clipped to zero. The [results](bounds.tsv) multiply these independent lower bounds. This conservative rectangle measures plan-view projection only. Aperture position, terminal asymmetry, skew, dimensional errors and rotation outside this model need separate review.

Run `sh docs/rfq03/landrisk/check.sh /Users/bennet/Desktop/temper` from the integration worktree. The [runner](check.sh) verifies U171 and the original hashes, compares closed-form limits against endpoint intersections, probes corner and travel boundaries and rejects changes to pitch, symmetry and pad length. All mutation tests use disposable copies.

Before adoption, request the actual mask expansion, paste cuts, registration relative to both layers, package alignment limits, stencil thickness and transfer data. Inspect an unpowered first article for toe, heel, side joints and bridging. Recheck nearby copper and mask web if any land changes. The dimensions above give no process acceptance or release.
