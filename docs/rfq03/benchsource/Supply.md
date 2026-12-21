# Bench 1 supplier recheck · U895–U897

**21 December 2026, 14:39–14:42 Mexico City · HOLD.** All eight U888 exceptions have at least one potential supply route. Six have direct stock at the five-board minimum. Two rely on an external seller or an alternate part. No lot, quantity or assembly slot is reserved. These observations supersede the earlier search-index estimates and 20 December Mouser counts. The [frozen assembly](../benchparts/README.md) remains unchanged.

## U895 · Prefer the original U71 if traceability checks out

TI, JLC, LCSC house inventory, Mouser and DigiKey all showed zero for both U71 codes. LCSC also displays **Other Suppliers on LCSC**. Those offers are separate from its own stock and JLC’s assembly inventory. The following are indicative USD prices and business days **to LCSC**, excluding fees, onward delivery, inspection and assembly.

| TI part | Listing | External quantity shown | Displayed price tier | Time to LCSC |
|---|---|---:|---:|---:|
| AMC3311DWER | [C22441843](https://www.lcsc.com/product-detail/C22441843.html) | 2,000 | 1+ at $34.1195 | 5–7 days |
| AMC3311QDWERQ1 | [C22441844](https://www.lcsc.com/product-detail/C22441844.html) | 50 | 1+ at $6.7213 | 14–17 days |
| AMC3311QDWERQ1 | [C22441844](https://www.lcsc.com/product-detail/C22441844.html) | 150 | 10+ at $14.9868 | 9–11 days |
| SN74LVC1G17DBVR | [C7836](https://www.lcsc.com/product-detail/C7836.html) | 11,520 | 50+ at $0.1860 | 3–5 days |

The seller names and traceability of these specific lots were not established. Verify the manufacturer, seller authorization, certificate or upstream invoice, lot/date code, factory labels, moisture packaging, cut-tape format and net quantity before choosing a route. Confirm that JLC can accept that supply against the correct code and machine library. A price break is separate from the allowed order multiple. No automatic supplier or package change.

If those conditions cannot be met, the following direct channel dates were on the live pages. These are first expected receipts, subject to existing customer orders.

| Part | DigiKey | Mouser |
|---|---|---|
| AMC3311DWER | [1,984 on 15 Mar 2027](https://www.digikey.com/en/products/detail/texas-instruments/AMC3311DWER/22106890) | [3,271 on 4 Feb 2027](https://www.mouser.com/en/ProductDetail/Texas-Instruments/AMC3311DWER?qs=ST9lo4GX8V0j5YSwZype2w%3D%3D) |
| AMC3311QDWERQ1 | [933 on 21 Jan 2027](https://www.digikey.com/en/products/detail/texas-instruments/AMC3311QDWERQ1/22106879) | [3,781 on 15 Feb 2027](https://www.mouser.com/en/ProductDetail/Texas-Instruments/AMC3311QDWERQ1?qs=HoCaDK9Nz5fMsJCBiktH8Q%3D%3D) |
| SN74LVC1G17DBVR | [3,000 on 25 Jan 2027](https://www.digikey.com/en/products/detail/texas-instruments/SN74LVC1G17DBVR/389050) | [6,000 on 1 Feb 2027](https://www.mouser.ca/en/ProductDetail/Texas-Instruments/SN74LVC1G17DBVR?qs=fvkeCqCHl3BQIcdbAa1fbQ%3D%3D) |

## U896 · Buffer contingency

Mouser’s live page showed five SN74LVC1G17DBVR units. The earlier 95-unit feed is stale. Five boards need 55 before losses. For a traceable alternative, [DigiKey](https://www.digikey.com/en/products/detail/texas-instruments/SN74LVC1G17DBVT/1592019) displayed 75,167 units of SN74LVC1G17DBVT, including cut tape 296-26599-1-ND. Confirm seller and allocation. JLC showed none under C2862344. [TI package information, pp. 15 and 19](https://www.ti.com/lit/ds/symlink/sn74lvc1g17.pdf) lists both as DBV-5, with 250 per small reel versus 3,000 per large reel.

**The two assembly records are rotated relative to one another.** The [numbered library pads](evidence/BufferPads.tsv) fit all 55 PCB pads across eleven sites. The short-reel library gives 0.037 mm RMS center error at its best angle. Reusing the held angle would miss by up to 2.093 mm. [Buffers.tsv](Buffers.tsv) reports absolute top-side angles for these specific library records.

| Sites | Held C7836 | Candidate C2862344 |
|---|---:|---:|
| U15, U24, U40, U59, U66, U95 | 180° | 270° |
| U90–U94 | 270° | 0° |

Keep the original CPL for the original JLC code. If DBVT is chosen, require a coordinated source/BOM/CPL revision and machine preview using the assigned record. Verify pin 1, supply, output and pad coverage. Do not apply the change based only on reel size.

## U897 · Assembly constraints

[All eight lines](Sourcing.tsv) were reconciled against the archived BOM. The [direct listings](evidence/Direct.tsv) record the public product pages, or the live JLC lookup time for each C-code. The [external offers](evidence/OtherSuppliers.tsv) remain separate. Quantities are snapshots only.

- [Coilcraft CST3015-100ED](https://www.coilcraft.com/en-us/products/transformers/power-transformers/current-sensing/cst3015/cst3015-100e/) showed 210 ready to ship. Its page lists 90 per 13-inch reel and quantities under 20 off-reel. Confirm loose handling or an accepted tape option before using the five-piece minimum. JLC describes [manual handling charges](https://jlcpcb.com/help/article/consignment-part-terms-conditions) for loose parts.
- The other five direct leads cover the minimum with the original MPNs. [JLC’s same-part rules](https://jlcpcb.com/help/article/consignment-part-terms-conditions) restrict combining public and consigned stock. Plan for each complete external line, including 20 PMEG6030EP,115 and 15 RT0603BRD077K68L plus supplier-specified attrition. Do not subtract the four or eleven public units from those respective external quantities.
- Request the actual JLC [part assignments](https://jlcpcb.com/help/article/pcba-parts-sourcing-instruction) for T1, U1/U2 and U41/U42 only after authorization. Verify loss allowances, packaging, shipping and final assembly preview. Preserve the full 461-placement build. No files have been sent and no preorders placed.
