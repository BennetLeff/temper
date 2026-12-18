# U21 exact carrier and lot sizing · U583–U585

**DigiKey 296-37124-6-ND is a second machine-ready presentation of the requested TPS3823A-33DBVR. Its exact-SKU lookup returned zero units.** The three-controller load remains short by three before setup losses. J4 remains disconnected and procurement and manufacturing remain on hold.

## U583 · Distinguish order codes, aliases and finish

The [controller map](../netidentity/mapping.tsv) and the RFQ both require Texas Instruments TPS3823A-33DBVR, JLC C702191. The A before the hyphen matters. The dot suffix has a different meaning.

| TI identifier | Disposition for this RFQ |
|---|---|
| [TPS3823A-33DBVR](https://www.ti.com/product/TPS3823/part-details/TPS3823A-33DBVR) | Active base order number. TI lists NiPdAu or tin. |
| TPS3823A-33DBVR.A | TI identifies it as the same base part and directs ordering to DBVR. Its package row lists tin. No separate inventory credit. |
| [TPS3823A-33DBVRG4](https://www.ti.com/product/TPS3823/part-details/TPS3823A-33DBVRG4) and DBVRG4.A | G4 has its own alias and NiPdAu finish. Retain the [separate carrier review](../stockroute/README.md). |
| [TPS3823A-33DBVT](https://www.ti.com/product/TPS3823/part-details/TPS3823A-33DBVT) | TI marks this former 250-piece carrier obsolete and directs replacements to DBVR. |

TI groups these carrier options as the same product. All five [package entries](identity.tsv) carry PYPI. Neither that marking nor a shared pinout establishes the actual reel label, silicon revision, die lot, finish or shipment history. No die-level equivalence is inferred. The shared carrier geometry also cannot distinguish G4 from the requested order number.

[TI SLVS165O, PDF pp. 24 and 28](https://www.ti.com/lit/ds/symlink/tps3823.pdf#page=24) gives two [factory reel geometries](tape.tsv) for DBVR. Both hold 3,000 parts on 8 mm tape with 4 mm pocket pitch and pin 1 in Q3. One has a 178 mm reel, 9 mm reel width and 3.3 mm pocket width. The other has a 180 mm reel, 8.4 mm reel width and 3.2 mm pocket width. The listed G4 geometry matches the first. A distributor can rewind the strip onto another reel. Confirm its actual presentation and orientation separately from placement rotation.

## U584 · Check the whole load

The [new observations](observations.tsv) use the response timestamps from PCBParts JLC stock lookups, DigiKey direct SKU or exact MPN reads and a combined exact Mouser lookup on 18 December 2026. The following zero counts are dated observations. No inventory was allocated.

| Exact DBVR route | UTC | Recorded units | Presentation |
|---|---|---:|---|
| [JLC C702191](https://jlcpcb.com/partdetail/TexasInstruments-TPS3823A33DBVR/C702191) | 15:16:44 | 0 | Requested catalog code |
| [DigiKey 296-37124-6-ND](https://www.digikey.com/en/products/detail/texas-instruments/TPS3823A-33DBVR/4502088) | 15:16:00 | 0 | Digi-Reel, minimum one |
| [DigiKey 296-37124-1-ND](../lotcheck/distributors.tsv) | 14:42:11 | 0 | Cut tape |
| [Mouser 595-TPS3823A-33DBVR](../lotcheck/distributors.tsv) | 14:42:11 | 0 | MouseReel, minimum one |

These presentations can draw from the same inventory. The direct DigiKey lookup also lists 296-37124-2-ND as a 3,000-piece full reel. Its availability was not independently established. DBVT returned zero at JLC C2066847, [DigiKey 296-37179-1-ND](https://www.digikey.com/en/products/detail/texas-instruments/TPS3823A-33DBVT/4555578) and [Mouser 595-TPS3823A-33DBVT](https://www.mouser.ca/en/ProductDetail/Texas-Instruments/TPS3823A-33DBVT?qs=7GxONfNUZSjxV6F25B%2FPiw%3D%3D). The earlier Mouser G4 count of 1,140 contributes zero to base-code coverage.

[TI's custom reel guidance](https://www.ti.com/ordering-resources/faqs/purchasing-online/carrier-packaging-options.html) describes a continuous strip from one donor reel. Ordinary cut tape can arrive in several strips. [TI's lot-code guidance](https://www.ti.com/en-us/support/faqs/purchasing-online/date-lot-codes) directs buyers requiring specific or common date and lot codes to [authorized distributors](https://www.ti.com/en-us/support/faqs/purchasing-online/authorized-distributors). For a future lot obtain the exact order label, source reel and date/lot evidence, finish, usable loaded count, continuous feed and written assembly acceptance. Preserve the [land review](../landrisk/README.md).

## U585 · Size a strip without assuming factory losses

The [Digi-Reel description](https://forum.digikey.com/t/details-about-digi-reels/1303) specifies 18-inch ends. [Mouser](https://eu.mouser.com/en/packaging-reel-options/) specifies 15-inch ends for MouseReel. The [carrier inputs](carriers.tsv) convert these to 457.2 mm and 381 mm per end. Neither the leader nor trailer contributes usable devices. [JLC's assembly guidance](https://jlcpcb.com/parts/bom-tool/) explains the need for feeder length and attrition allowance. Its [consignment terms](https://jlcpcb.com/help/article/consignment-part-terms-conditions) restrict mixing consigned and ordinary JLC stock. No U21-specific loading minimum or assembly acceptance has been obtained.

From the integration checkout, run the first command for the offline check. The optional second command evaluates an illustrative set of inputs.

```sh
sh docs/rfq03/u21lot/check.sh "$TEMPER_ROOT"
sh docs/rfq03/u21lot/check.sh "$TEMPER_ROOT" 2 10 400
```

The three optional integers are extra devices, minimum loaded pockets including all losses, and the minimum required length at each end in millimeters. The [calculator](screen.rs) takes the larger of three plus extras and the loaded-pocket minimum. It reports the distance between the first and last loaded centers as four times the number of pitch intervals. It flags counts above one factory reel.

For the example, ten devices span 36 mm between centers. Only the nominal Digi-Reel ends clear 400 mm. The [examples](examples.tsv) also test the single-reel boundary and the bare three-device count. All outputs remain on hold. The [runner](check.sh) verifies the original board and RFQ before and after replay and rejects twelve changed records. It sends no orders, uploads, supplier requests or inventory reservations.
