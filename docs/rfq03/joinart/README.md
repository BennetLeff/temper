# Combined controller artwork · U220–U222

The original root selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. These measurements apply only to the [joined R8-VIA trial](../joined/README.md). Keep J4 disconnected and RFQ 03 unchanged.

## U220 · Inspect both faces

The [replay](check.sh) checks the joined geometry before regenerating the plots. It uses the [U208 decoder](../maskfit/art.sh), checks IPC and drill identities and compares the resulting [openings](inspection.tsv). Substituting the standalone J12/J7 board failed the geometry check.

All 193 nominal via-to-SMD flags remain on the front, 181 at paste and 12 between apertures. Keep the fill and cap requirement for all 1,328 vias. A geometric contact alone cannot predict a solder defect. On the rear, [radial displacement](radial.tsv) up to 0.150 mm produces zero contacts for both layers. The J12.2 and J7.2 mask clearances are 0.188155 and 0.180562 mm.

| Rear screen | U193 gap in mm | Joined gap in mm | Rotation covered at zero translation | Contact example |
|---|---:|---:|---:|---|
| 16 paste openings | 0.155416 | 0.159439 | ±0.110° | +0.111° at C44.2 |
| 76 mask openings | 0.096227 | 0.159439 | ±0.110° | +0.111° at C44.2 |
| Different-net paste pairs | 0.345000 | 0.330000 | ±0.384° | −0.385° at D3.1 |

The closest different-net rear paste pair at rest is D4.2 and an RTD force via. Its gap decreases even as the all-pair minimum improves. On the front the different-net example remains −0.246° at C39.2.

## U221 · Combine rotation and translation

The [continuous bounds](twist.tsv) use the [earlier registration model](../regart/README.md) about (123, 58) mm. With ±0.050° rotation the lower bound on each rear layer is 0.084575 mm. Allowing another 0.050 mm of relative radial translation leaves **0.034575 mm** for both. At ±0.110° just 0.000154 mm remains before translation. Do not combine the separate maximum angle and radial limits.

For the [two-point check](limits.tsv) with 0.025 mm reserve, displacement at each of C42.2 and C45.2 must stay within 0.125975 mm on paste. The corresponding limit at C45.1 and J7.2 on mask is 0.131391 mm. These sufficient limits assume rigid motion per layer. Verify local distortion and supplier capability separately.

## U222 · Recheck separation

The [panel replay](panel.sh) checks 736 web combinations and 32 cut sites. The [one lost upper sequence](counts.diff) versus U168 remains the 6 mm option with J10 and J15 deferred. The [site changes](sites.diff) match U198. All eight sites in the [J10-only option](../webs/README.md) remain available in the model, leaving nine late joints subject to supplier and fixture review.

Run `sh docs/rfq03/extended.sh /Users/bennet/Desktop/temper` from the integration checkout. The checks use disposable copies. No placement, panel or manufacturing approval follows.
