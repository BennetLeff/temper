# RFQ 03 · U34 supervisor geometry · U462–U464

The 69 inputs of `hardware/CURRENT.tsv` select native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. This review covers only the separate R8-VIA controller in RFQ 03, archive SHA-256 `8e496ef32ef50aff237feb4780daa034602fcaa299b82836aa8c59498809d09c`, controller PCB SHA-256 `6dc18e60b5d52bc079b11284bbcb4ebac08c07a96a4a2a672034d10ab7c0edea`.

**The six contacts match the intended package orientation.** Retain the exact order code. Check the asymmetric mask openings, paste transfer and U34.6 via with the assembler before adoption. The [sourcing lead](../stockroute/README.md) requires separate confirmation. Keep J4 disconnected and manufacturing on hold.

## U462 · Package and orientation

TI [TPS3890 Rev. A, pp. 3 and 19](https://www.ti.com/lit/ds/symlink/tps3890.pdf#page=3) lists adjustable TPS389001DSER as a six-pin WSON DSE with marking `2V`. The [factory tape on p. 22](https://www.ti.com/lit/ds/symlink/tps3890.pdf#page=22) has 3,000 devices, 8 mm tape, 4 mm pocket pitch and pin 1 in Q2. Confirm the actual carrier, lot and machine rotation for any distributor reel. The marking and tape quadrant are insufficient to establish the exact order code or the machine setting. The [DSE0006A package outline, 4220552/B, January 2024, pp. 24–26](https://www.ti.com/lit/ds/symlink/tps3890.pdf#page=24) shows six contacts with an elongated pin 1 and no additional central thermal pad. Dimensions and pin functions were transcribed on 17 December 2026, Mexico City time.

Both BOMs and the native Value and MPN specify TPS389001DSER. The BOMs preserve C1509297. The original and quoted placement files and Gerber ZIPs match byte for byte. The CPL specifies Top, 0°, (182.000, −32.500) mm. In board top view with Y down, pin 1 is upper left and pin 6 upper right. Confirm that orientation on a numbered production overlay. Pin 3 ties the active-low manual reset input to the same supply as pin 4. This checks the connection labels only.

## U463 · Artwork and exposed metal

The [pin report](contacts.tsv) binds the native footprint to the six ordered front copper, mask and paste flashes. All dimensions below are µm. Copper and paste each use 50 µm corner radii at the nominal 500 µm pitch. The longer first aperture extends an extra 100 µm inwards, so its center sits 50 µm closer to the package center than pins 2 and 3.

| Pins | Copper and paste | Mask window | Window radius | Exposed fraction of paste area |
|---|---:|---:|---:|---:|
| 1 | 800 × 250 | 700 × 150 | 0 | 53.0694% |
| 2, 3 | 700 × 250 | 600 × 150 | 0 | 52.0671% |
| 4–6 | 700 × 250 | 800 × 350 | 100 | 100% |

TI’s example distinguishes mask-defined pins 1–3 from non-mask-defined pins 4–6. The quote applies −50 µm and +50 µm respectively. The nominal paste sizes match TI’s example for a 125 µm stencil. Confirm the intended **exposed** widths with the assembler. In particular, the quoted left windows expose only 150 µm along Y. The area fractions divide the common copper and mask area by the rounded paste area at perfect registration. They do not predict transferred paste or final joint quality.

For an illustrative 50 µm lateral offset of a minimum-width 200 µm terminal, the full-width parts of the openings retain at least 125 µm projected Y overlap on pins 1–3 and 175 µm on pins 4–6. These are one-dimensional interval intersections. Rounded ends, longitudinal placement, rotation, independent registration errors and solder behavior require separate checks.

## U464 · Via proximity and replay

For each contact, the [Rust audit](audit.rs) checks 1,326 nominal 300 µm plated via drills from the original Excellon plot. Copper, paste and mask share each pad’s rectangular core. Subtracting the drill radius and the respective corner radius from the distance to that core gives the signed gap. At U34.6 the original RTD_RAIL_OK drill at (182.400, 31.700) mm clears the copper pad flash and paste by 25 µm but enters the mask opening by 25 µm. This excludes attached tracks and the annular ring. U34.1 has 101.040 µm to the nearest drill from the paste opening. The [U134 moved-via trial](../stencil/README.md) is separate. Retain fill and cap requirements. Request actual drill registration, cap profile, stencil dimensions and an unpowered first article inspection.

Run `sh docs/rfq03/u34fit/check.sh /Users/bennet/Desktop/temper` from the integration checkout. The [runner](check.sh) checks the hardware baseline, originals, archive, controller source and outputs. Seven disposable controls reject a changed suffix, 180° rotation, missing native pad, wrong copper net, shifted paste flash, altered mask radius and shifted drill. The audit uses the pinned file formats and aperture numbers. No owner files were changed.
