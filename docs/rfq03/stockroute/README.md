# RFQ 03 sourcing holds · U450–U452

The original root selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. This check concerns only the low-voltage RFQ 03 archive, SHA-256 `8e496ef32ef50aff237feb4780daa034602fcaa299b82836aa8c59498809d09c`. Keep J4 disconnected and procurement and manufacture on hold.

## U450 · Check the smallest balances first

JLC showed enough units for **107 of 110** codes before production losses. U34 fell from 11 to 1, so three controller lines are now short by eight devices in total. The next two smallest positive balances are 15 for UI U2 and 16 for R8 U3. The factory has yet to specify the 124 per-face loading allowances.

The [20 live code checks](lookups.tsv) cover the smallest earlier balances at 21:30–21:33 Mexico City on 17 December 2026, or 03:30–03:33 UTC the next day. The [110-line comparison](balances.tsv) retains eight prior live and 82 earlier daily observations with their own times. Stock changes between observations. The replay rebuilds [fitted demand](../availability/README.md) for 3 controllers, 2 UI boards and 4 tabs and preserves all four drawing-to-model spelling differences.

## U451 · Separate the U21 order codes

TI lists the [specified TPS3823A-33DBVR](https://www.ti.com/product/TPS3823/part-details/TPS3823A-33DBVR) and [TPS3823A-33DBVRG4](https://www.ti.com/product/TPS3823/part-details/TPS3823A-33DBVRG4) as carrier options for the same device. [TI SLVS165O, pp. 24 and 28](https://www.ti.com/lit/ds/symlink/tps3828.pdf#page=24) lists both as active DBV five-pin devices marked PYPI with pin 1 in Q3 on 3,000-unit tape. The base entry allows NiPdAu or tin, while G4 lists NiPdAu. The marking alone cannot establish the order code or lot.

Keep the A in both codes. The controller's [native fields](../shortages/README.md) still contain an older non-A model. A base-part search returned G4 as an additional hit. A direct query of JLC C43695307 also returned zero with no package field. Only the separate exact G4 inquiry supports the distributor lead. Require the exact label, lot trace, finish, feeder presentation, [land review](../landrisk/README.md) and explicit sourcing acceptance before any change.

## U452 · Evaluate full lots without pooling

| Controller | JLC units for 3 fitted | Separate distributor observation | Disposition |
|---|---:|---|---|
| U14 AD8436ARQZ-R7 | 0 | DigiKey cut tape, 1,007 | Exact lead |
| U21 TPS3823A-33DBVR | 0 | Exact DigiKey and Mouser, 0. Mouser G4 cut tape, 1,140 | Carrier review only |
| U34 TPS389001DSER | 1 | Mouser MouseReel, 125 | Exact lead |

The [supplier records](distributors.tsv) are cached observations. DigiKey returned the 17 December 15:37 UTC observations already in U169. The combined exact Mouser response carries a 16 December 01:42 UTC timestamp, older than U169. Its G4, base U21 and U14 counts agree with the later record. The G4 DigiKey lookup returned no exact match. No quantity is inferred from that result.

Each [candidate lot](routes.tsv) must cover the whole line on its own, including U34. Refresh stock and confirm losses, continuity of supply, consignment acceptance, minimum strip lengths and allocation before relying on it. No reservation, purchase, supplier message, substitution or change to the RFQ occurred.

Run `sh docs/rfq03/stockroute/check.sh /Users/bennet/Desktop/temper` from the integration checkout. The offline replay checks hashes, joins code, part, maker, package and quantity, then rejects eleven mutations. These include stale data, dropped A, G4 conflation, duplicates and a U34 lot of two. All three routes must stay on hold.

## U465 · Check the unsent supplier draft

The [pricing questions](../parts/JLC-SUPPLY.md) include three exact codes, one separate carrier inquiry and the land centers of all 31 contacts. The [draft check](brief.rs) compares reference, requested manufacturer code, JLC code and distributor SKU with each recorded route. It reconstructs the complete top-view table at 0.0001 mm resolution from [U171](../shortages/contacts.tsv) in nanometres and [U464](../u34fit/contacts.tsv) in micrometres. The two artwork replays validate the source tables. Five controls change a coordinate, remove the A suffix, preapprove G4, change the U34 SKU or invert the Y convention. All must fail. Keep the draft separate from the unchanged archive.
