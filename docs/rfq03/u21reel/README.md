# U21 full-reel check · U613–U614

**DigiKey showed zero units of 296-37124-2-ND at 15:56:32 UTC on 18 December 2026.** The three-controller load remains short by three TPS3823A-33DBVR supervisors before assembly losses.

## U613 · Check the full reel directly

[U584](../u21lot/README.md) identified the factory reel through a packaging list. The [new observation](observation.json) retains selected fields from PCBParts `digikey_get_part` for [296-37124-2-ND](https://www.digikey.com/en/products/detail/texas-instruments/TPS3823A-33DBVR/4502088). The lookup returned one exact DigiKey SKU match for Texas Instruments TPS3823A-33DBVR, SOT-23-5. The minimum of 3,000 is an order constraint. The stock field was zero. The timestamp belongs to the provider response. Cached data can lag inventory changes.

## U614 · Compare the presentations

| DigiKey SKU | Presentation | Minimum | Observed units | 18 Dec UTC |
|---|---|---:|---:|---|
| [296-37124-1-ND](../lotcheck/distributors.tsv) | Cut tape | 1 | 0 | 14:42:11 |
| [296-37124-6-ND](../u21lot/observations.tsv) | Digi-Reel | 1 | 0 | 15:16:00 |
| [296-37124-2-ND](observation.json) | Factory reel | 3,000 | 0 | 15:56:32 |

The full-reel response lists the other two SKUs as packaging options. Their quantities above come from separate observations. These presentations may draw from shared inventory.

The public [TI store](https://www.ti.com/product/TPS3823/part-details/TPS3823A-33DBVR) and [Arrow listing](https://www.arrow.com/en/products/tps3823a-33dbvr/texas-instruments.html) both displayed out of stock on 18 December. Neither supplied an inventory timestamp. TI also showed an inventory login prompt. [TI lists Arrow, DigiKey and Mouser as authorized distributors](https://www.ti.com/en-us/support/faqs/purchasing-online/authorized-distributors). No exact available lot was verified. The [G4 review](../stockroute/README.md) remains separate.

Run `sh docs/rfq03/u21reel/check.sh /Users/bennet/Desktop/temper` from the integration checkout to compare the saved evidence offline and reject six altered records. No supplier contact, allocation or order occurred. Keep J4 disconnected and manufacturing on hold.
