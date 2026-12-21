# Assembly and purchasing · 20 December 2026

**Decision for one prototype.** Release one exact non-ST PS2 for unpowered fit inspection and one board's worth of the identified exact parts in the table below for procurement planning. Recheck current price, available quantity, source traceability and the assembler's requirements for cut tape before paying. The quantities are engineering minima. This recommendation authorizes no charge, substitute, board order or expansion to five sets. No items purchased or reserved.

| Item | Qty | Distributor order code | Last observed units | Purpose |
| --- | ---: | --- | ---: | --- |
| MPM-30-24 | 1 | DigiKey 1866-3464-ND | 15 | PS2 sample only. Record lot, underside and lead dimensions against Ø2.20 NPTH at 5.5 mm from AC/L. |
| MPM-20-15 | 1 | DigiKey 1866-5336-ND | 11 | PS1. Keep the two supplies distinct. |
| SN74LVC1G17DBVR | 11 | Mouser 595-SN74LVC1G17DBVR | 103 | TI only, including U95. |
| UCC21550BDWKR | 2 | Mouser 595-UCC21550BDWKR | 114 | U1/U2. Preserve DWK and the full suffix. |
| R24C2T25/R-R | 2 | Mouser 919-R24C2T25/R-R | 848 | U41/U42. Exact RECOM modules only. |
| VOL628A-3X001T | 1 | Mouser 78-VOL628A-3X001T | 18,043 | U36. Retain specified bin and lead form. |
| 6SVPC220M | 4 | DigiKey P16609CT-ND | 189 | C126–C129. JLC stock cannot complete even one board. |

Counts are distributor snapshots, not allocations. The two supplies and TI buffers use the [20 December readings](../benchio/stock.tsv). Other distributor lookups are cached, including the 18 December UTC Mouser screen. For PS2 a sample can reveal a lead or fit problem. Fit and a continuity reading cannot establish internal connectivity, insulation, required land or clearance. Await the manufacturer's reply before accepting the footprint. U21 is outside this board.

## Five-board Standard PCBA scenario

The [catalog](catalog.tsv) captures JLC part lookups, UTC observation times and stock checks by exact code or MPN. A dash means no exact result in this lookup. The [matrix](Mapping.tsv) joins all 89 lines to the frozen 461 placements. Quantities exclude feeder losses, minimum purchase and attrition. No inventory is locked.

- **84 assigned codes, 449 placements**, including zero stock. Four MPNs returned no exact code and the RECOM candidate has an unverified maker. Those five codes stay blank in Full-review-BOM.csv. Do not upload that list for automatic matching.
- **78 lines, 425 placements** meet five-board nominal demand. For one board, two more lines would qualify, bringing the counts to 80 and 432. The five-board pair deliberately leaves out each short line in full. Do not split identical placements across processes without a new placement list.
- Quote JLC5-BOM.csv and JLC5-CPL.csv together for Standard assembly. Confirm all 425 placements in the preview, including direction, pad numbering and coordinate origin. Preserve identifiers as text. For Q7–Q9 the maker and C20526 match the catalog description MMBT3904(RANGE:100-300). Confirm the bin in preview. Reject TECH PUBLIC C19829662 for the TI Schmitt buffers. A library package name alone cannot qualify an isolation footprint.
- **Preferred process** is a single reviewed assembly with shortages sourced or consigned. Agree feeder quantities and THR capability first. The full 1,392-opening stencil includes eight terminals. **Partial quote** uses JLC5-review.gtp for comparison, with 1,145 openings. It omits all 36 excluded SMT placements, all 32 terminal apertures and C208. Require the provider to confirm the stencil, downstream stud soldering and a qualified second operation for the omitted parts before selecting this route. Do not assemble using mismatched files. The incomplete board must stay unpowered.

## Close the eleven exceptions

| Affected references | Exact part | Action |
| --- | --- | --- |
| C126–C129, U1/U2, U36, U41/U42 and eleven Schmitt receivers | Five rows in the purchasing table | Arrange external supply. C9900245652 names JLCPCB Assembly instead of RECOM. C128504 has an extra V suffix. Neither was assigned. |
| U71 | [AMC3311DWER](https://www.ti.com/product/AMC3311/part-details/AMC3311DWER) | C22441843 shows zero. Distributor checks returned zero for 595-AMC3311DWER and 296-AMC3311DWERCT-ND despite indexed listings. Verify allocatable stock or lead time directly. Do not substitute AMC1311. |
| T1 | [CST3015-100ED](https://www.coilcraft.com/en-us/products/transformers/power-transformers/current-sensing/cst3015/cst3015-100e/) | Request the 1:100 part directly. C50132500 identifies the 200 variant. Confirm the suffix and reel minimum. |
| C12, C13, C19, C20 | GRM31A5C3A102JW01D | No exact result in the checked channels. Confirm Murata ordering code and application requirements. Yageo CC1206JKNPOCBN102 C113872 is a lead for review only. Verify pulse, dielectric, voltage, package and termination. |
| R175, R182, R187 | RC2010FR-073K3L | Verify the ordering string. [RC2010FK-073K3L](https://www.digikey.com/en/products/detail/yageo/RC2010FK-073K3L/12706175) C606202 differs. Compare power, working voltage, pulse rating, tolerance and body before any ECO. |
| D6–D9 | PMEG6030EP,115 | C456127 shows 9 for 20 required. A single board requires four. |
| R83, R101, R116 | RT0603BRD077K68L | C375517 shows 11 for 15 required. A single board requires three. |

**Eight through-hole reflow studs are separate.** The drawings for [74650074](https://www.we-online.com/components/products/datasheet/74650074.pdf) and [74650074R](https://www.we-online.com/components/products/datasheet/74650074R.pdf) give a promising tape-and-reel option. C5118857 returned 806 under the R suffix. Obtain confirmation of identity, packing, solder volume, local board thickness, assembly route and inspection. No substitution has been made. Retain the full through-hole list, two extra fuse clips and the cartridge from the parent package.
