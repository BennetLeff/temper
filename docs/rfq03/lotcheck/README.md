# RFQ 03 fitted stock · U550–U552

18 December 2026, Mexico City. The selected native-21 stage15b PCB remains `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. Keep J4 disconnected. This is an inventory comparison for the original quote. No parts were ordered, reserved or substituted. Procurement and manufacturing remain on hold.

## U550 · Check every quoted code again

The [three daily batches](daily.tsv) returned 109 matches for 110 codes as of 12:03:15 UTC. C702191 was absent. A missing row is unknown until verified. A [live lookup](live.tsv) covered the missing code and all fifteen others with 500 or fewer units left after fitted demand. This cutoff selects what to refresh, with no implied setup allowance. The live results cover 71 devices and the 94 daily results cover 1,076. All 110 model, manufacturer and package strings match the [quoted catalog](../panel/stock.tsv).

The retained fields come from PCBParts JLC `jlc_get_parts` batches of 40, 40 and 30 codes and `jlc_stock_check` with zero minimum stock. Live observations span 14:40–14:41 UTC. The independent code and model queries use the same provider. U34 went from 84 in the daily batch to 78 in the live response. Only the live result counts. The extra J16, terminal and housing results relate solely to the [feedback trial](../j4source/README.md). They do not enter RFQ demand. The GHR-02V-S housing still has zero at JLC.

## U551 · Count each loading separately

The [reconciliation](reconcile.rs) uses the 119 original BOM lines, 1,147 fitted devices and 124 job, face and code combinations from [the archive check](../availability/README.md). For each code the [balance table](balances.tsv) divides stock after fitted demand by the number of affected loads and rounds down. This is the largest equal allowance per load under those observations. Unequal actual losses must be summed. The lowest positive allowance is 15 on UI U2, followed by 16 on controller U3. The factory has supplied no actual allowances in the reviewed files.

| Controller | Fitted | [Previous live count](../j4source/sourcing.tsv) | Current live count | Balance before losses |
|---|---:|---:|---:|---:|
| U14 AD8436ARQZ-R7 | 3 | 0 | 32 | +29 |
| U21 TPS3823A-33DBVR | 3 | 0 | 0 | −3 |
| U34 TPS389001DSER | 3 | 1 | 78 | +75 |

**109 of 110 codes cover fitted quantities.** These counts are observations at different times. None establishes simultaneous availability, authorized lots or assembly acceptance.

## U552 · Keep the A suffix and separate the G4 carrier

At 14:42 UTC the [distributor checks](distributors.tsv) showed zero for the exact U21 SKU at both DigiKey and Mouser. [TI](https://www.ti.com/product/TPS3823/part-details/TPS3823A-33DBVR) also displayed out of stock for this order code. The model search returned both JLC C702191 and C43695307. Both were at zero. Mouser listed 1,140 on cut tape for **TPS3823A-33DBVRG4**. This remains a [separate carrier and finish review](../stockroute/README.md). Retain the exact A variant and require full-lot traceability, written approval, loading allowance, feeder and [land verification](../landrisk/README.md). The [supplier questions](../parts/JLC-SUPPLY.md) remain unsent.

Run `sh docs/rfq03/lotcheck/check.sh /absolute/path/to/temper` to verify the archived inputs and observations and reject twelve altered records. This offline replay does not query inventory again.
