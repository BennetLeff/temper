# RFQ 03 · Controller shortages · U169–U171

17 December 2026 UTC. Both original-root checks passed for the 69 inputs of `hardware/CURRENT.tsv`, native-21 stage15b PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. This work covers the separate R8-VIA controller in `Temper-RFQ03-QUOTE-ONLY.zip`, SHA-256 `8e496ef32ef50aff237feb4780daa034602fcaa299b82836aa8c59498809d09c`. Its archived C53 standard-vias board SHA-256 is `6dc18e60b5d52bc079b11284bbcb4ebac08c07a96a4a2a672034d10ab7c0edea`.

**U14 has a distributor lead. U21 remains short.** Keep the quote unchanged and hold procurement. Each needs three devices plus the factory allowance. [JLC showed zero for both exact codes](../availability/README.md).

## U169 · Distributor inventory

| Required device | DigiKey cut tape, 15:37 UTC | Mouser MouseReel, 06:31 UTC |
|---|---|---|
| U14 AD8436ARQZ-R7 · C495329 | [505-AD8436ARQZ-R7CT-ND](https://www.digikey.com/en/products/detail/analog-devices-inc/AD8436ARQZ-R7/3542851) · **1,007** | 584-AD8436ARQZ-R7 · 0 |
| U21 TPS3823A-33DBVR · C702191 | [296-37124-1-ND](https://www.digikey.com/en/products/detail/texas-instruments/TPS3823A-33DBVR/4502088) · 0 | 595-TPS3823A-33DBVR · 0 |

The [captured records](distributors.tsv) contain provider timestamps, URLs and minimums of one. PCBParts returned these via two exact-MPN digikey_get_part reads and one combined mouser_get_part read. Cache windows are up to one day and three days respectively. The U14 DigiKey listing previously showed [2,212](../parts/distributors.tsv). Reconfirm stock before relying on this route. Mouser returned an additional prefix hit for U21 ending in G4. Exclude its entire quantity from coverage. No other packaging or source was counted.

The figures describe those listings only. Procurement still needs a traceable exact lot, current quantities after loss, accepted tape presentation, factory sourcing approval and allocation. No quote, reservation, substitution, communication or purchase occurred.

## U170 · Original identity

The [archived controller](controller.sha256) and RFQ have byte-identical CPL files and inner Gerber ZIPs. The original six-field BOM and RFQ four-field BOM preserve both exact codes. Their packaging labels differ for U14. Both devices are on top with CPL rotation 270°.

- **U14** has the exact MPN in both board fields. Analog Devices [AD8436 Rev. E](https://www.analog.com/media/en/technical-documentation/data-sheets/AD8436.pdf), ordering guide p. 21 and Figure 50 p. 20, assign AD8436ARQZ-R7 to RQ-20 QSOP. The controlling pitch of 0.025 inch converts to 0.635 mm. Use Table 4 and Figure 4 for pin numbers. Factory-test pins 2 and 8 each have a unique named net with one native net occurrence. The check does not measure physical isolation.
- **U21** still has the older `TPS3823-33DBVR` in native Value and MPN fields. Preserve the BOM's **A** in `TPS3823A-33DBVR`. A fresh export from board fields risks losing it. TI [SLVS165O](https://www.ti.com/lit/ds/symlink/tps3828.pdf), package materials p. 28, maps the exact device to DBV SOT-23-5. Figure 5-1 and Table 5-1 put active-low reset on pin 1, ground on 2, active-low manual reset on 3, watchdog input on 4 and VDD on 5. The quoted pin 3 connection to VDD is permitted for an unused manual reset. Matching geometry alone cannot distinguish the A version. Require the order code on the source record and package label.

## U171 · Land and artwork comparison

The [25 contacts](contacts.tsv) use board top view with Y down. The replay matched the pin sequence, pitch, copper net labels and pad locations against the two retained contact maps. All three front plots use matching round-rectangle flashes at the checked locations. These are nominal aperture extents in millimetres.

| Component | Pitch | Row centers apart | Land X × Y | Pin 1 X, Y down |
|---|---:|---:|---:|---:|
| U14 | 0.635 | 5.275 | 1.625 × 0.400 | 44.3625, 76.1425 |
| U21 | 0.950 | 2.275 | 1.325 × 0.600 | 46.8625, 49.5500 |

**U21 differs from TI’s example.** The [DBV0005A example, p. 32](https://www.ti.com/lit/ds/symlink/tps3828.pdf#page=32) shows 1.100 × 0.600 lands with 2.600 row spacing and 0.950 pitch. Each quoted pad center is 0.1625 closer to the package center. Its inner edge reaches 0.275 farther inward and its outer edge ends 0.050 farther inward. This is a dimensional comparison to an example. Assembly engineering should check toe and heel allowance, lead tolerances, mask registration and paste process with the factory. Obtain numbered production overlays for both packages and inspect an unpowered first article before accepting placement. No CPL or pad adjustment follows from this comparison.

## Offline replay

From the integration checkout, run `sh docs/rfq03/shortages/check.sh /Users/bennet/Desktop/temper`. The [runner](check.sh) verifies [local hashes](sources.sha256), extracts the unchanged quote in temporary storage and compiles the [Rust check](verify.rs). The manufacturer dimensions and pin names were transcribed from the linked documents on 17 December. The replay uses those values and recorded distributor observations offline. It expects the pinned Gerber syntax and aperture IDs. It does not simulate fabrication or measure assembled fit. Six disposable controls rejected a lost A suffix, a prefix treated as exact, a missing distributor listing, a changed copper net, a shifted paste flash and a changed mask aperture.
