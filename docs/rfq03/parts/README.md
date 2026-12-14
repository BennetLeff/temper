# RFQ 03 supply check · U33

**13 December 2026, Mexico City.** The root `hardware/CURRENT.tsv` selects stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. The [three low-voltage jobs](../README.md) are separate. Quote archive SHA-256 `8e496ef32ef50aff237feb4780daa034602fcaa299b82836aa8c59498809d09c`.

**Two controller codes fall short even before assembly loss.** Keep the original BOM intact. Use the [unsent inquiry](JLC-SUPPLY.md) with the original feasibility questions. Neither distributor lead provides a reservation or proof of factory acceptance.

| Location and order code | Fitted | U26 JLC | New JLC | Disposition |
|---|---:|---:|---:|---|
| Controller U14 · AD8436ARQZ-R7 · C495329 | 3 | 10 | 0 | Seek an exact-part quote. The [DigiKey listing](https://www.digikey.com/en/products/detail/analog-devices-inc/AD8436ARQZ-R7/3542851) returned 2,212 cut-tape units. Require lot, packaging, pick origin and authority to source. |
| Controller U21 · TPS3823A-33DBVR · C702191 | 3 | 0 | 0 | Keep the A-series requirement. Both DBVT and DBVRG4 also read zero at JLC. The [Mouser G4 listing](https://www.mouser.ca/en/ProductDetail/Texas-Instruments/TPS3823A-33DBVRG4?qs=7%2F6SraaimPRIG%2FSuPSGUWA%3D%3D) returned 1,029 on cut tape. G4 is a pricing inquiry only. |
| UI U2 · TMP122AIDBVR · C2877606 | 2 | 17 | 17 | 15 above fitted demand, before loss. |
| Controller U3 · TPS3703A4330DSERQ1 · C1850327 | 3 | 20 | 19 | 16 above fitted demand, before loss. |

## Scope and replay

The [119 job rows](requirements.tsv) cover 396 distinct board-reference pairs and 1,147 fitted positions. Aggregate repeated codes across jobs before comparing inventory. The 124 populated job faces in those rows each have an unknown extra allowance. No quoted quantity, manufacturer confirmation, source record or allocation is present. Of the 110 codes, 108 covered fitted quantities at their respective observation times.

The [JLC observations](jlc.tsv) include the 13 December 11:52 UTC daily snapshot and follow-up queries at 14 December 05:01 UTC, still 13 December locally. [Balances](balances.tsv) use live results on seven BOM codes and the daily snapshot on 103. The lack of a daily hit on C702191 was resolved by the live result. A live zero overrides an older positive count. The [U26 results](previous.tsv) stay separate. [Distributor observations](distributors.tsv) carry their own times and packaging. The oldest were on 12 December locally. Recheck availability and the complete factory loss schedule at allocation. No prices include assembly, handling or shipping.

Run `sh check.sh "$order"` in this directory with the original order path defined in the [decision log](../README.md). The script compares the enclosed requirements with the quoted ZIP, checks the earlier stock and pad files, rejects different identities, checks row arithmetic and regenerates all balances. It exercises missing live evidence, ordering-code changes, repeated codes, and competing daily/live records in both input orders. This is an offline replay of fixed observations.

[U14](u14.tsv) uses millimetres, top view with Y down. Its library offsets are review evidence only. [U21](u21.tsv) uses integer nanometres. The unsent inquiry uses millimetres for both. No replacement code or orientation adjustment is implied.
