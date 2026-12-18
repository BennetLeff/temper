# RFQ 03 · Exact parts and availability · U153–U155

17 December 2026 UTC. The original root's `hardware/CURRENT.tsv` selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. Both identity checks passed for 69 inputs. This review applies only to the three low-voltage jobs in `Temper-RFQ03-QUOTE-ONLY.zip`, SHA-256 `8e496ef32ef50aff237feb4780daa034602fcaa299b82836aa8c59498809d09c`, using integration base `a3fd8b2ef639ff6f93028f9ffc04201735b5ac16`.

**Keep sourcing on hold.** JLC showed zero for both controller U14 and U21. U34 now has the smallest positive balance among all 110 codes checked. Keep the existing quote files unchanged. No supplier contact, quote, substitution, allocation or purchase occurred.

## U153 · Fitted demand

The [offline check](check.sh) verifies the archive and its internal hashes, then compares its requirements to the [retained copy](../parts/requirements.tsv). It rebuilds each expected BOM line using the model, reference list, [archived JLC package](../panel/stock.tsv) and code. It consumes each board reference once from the corresponding placement file and multiplies by 3 controllers, 2 UI units or 4 tabs. All 119 lines matched, covering 396 board references, 110 codes and 1,147 fitted devices. Top and bottom counts matched, with 124 unknown per-line face allowances. The replay checks face membership only. Pick origin, rotation, packaging and manufacturing suitability still need review.

Four drawing identifiers differ from the catalog model. Keep both fields as strings. J4 uses Molex `0430451600` versus `430451600`. UI SW1–SW3 use `Y31B11117FPLFS` versus `KSC321GLFS`. Panasonic C190610 and C491142 omit the drawing hyphen in the JLC model. All four [live model strings](balances.tsv) matched the submitted BOM. This verifies transcription only. Retain the archive's UI switch and pull-up pairing and the separate [J4 hold](../interface/README.md).

## U154 · Exact controller shortages

The [lookup log](lookups.tsv) records public PCBParts `jlc_stock_check` calls with `min_stock=0` from 15:17 to 15:21 UTC. Each query used one catalog code or one MPN. Fields are the returned LCSC code, model, manufacturer, package, stock and provider metadata. Timestamps are the provider's observed_at. A second query by MPN agreed with the code lookup for each of U14, U21 and U34. Both query paths use the same provider.

| Controller part | Fitted | JLC by code | JLC by exact model |
|---|---:|---:|---:|
| U14 · Analog Devices [AD8436ARQZ-R7](https://www.lcsc.com/product-detail/C495329.html) · C495329 | 3 | 0 | 0 |
| U21 · TI [TPS3823A-33DBVR](https://www.lcsc.com/product-detail/C702191.html) · C702191 | 3 | 0 | 0 |
| U34 · TI TPS389001DSER · C1509297 | 3 | 11 | 11 |

The U21 model query also returned C43695307 ending in G4. Exclude that prefix match from demand coverage even if it becomes available. The archive's separate price-only row remains unfilled. The linked LCSC pages identify parts. No distributor inventory was counted toward JLC assembly stock. The [earlier sourcing questions](../parts/JLC-SUPPLY.md) remain unsent.

## U155 · Exposure to setup loss

The [full comparison](balances.tsv) covers all 110 codes. **108 covered fitted quantities before loss** at their individual observation times. The 20 live checks cover 162 fitted devices, including the nine smallest [previous balances](../panel/availability.tsv), all four aliases, selected quote checks and tab U8. The other 90 codes cover 985 devices. Their counts use [two PCBParts jlc_get_parts daily batches](daily.tsv) of 46 and 45 public identifiers, both dated 17 December 11:54:01 UTC. All 91 matched by code, maker, model and package. The later live check on U42 C350561 agreed with the daily value and takes precedence. No stock is summed across queries. All figures are pieces.

| Part | Prior JLC | 17 Dec | Fitted | Remaining before loss |
|---|---:|---:|---:|---:|
| Controller U34 | 115 | 11 | 3 | 8 |
| UI U2 | 17 | 17 | 2 | 15 |
| Controller U3 | 19 | 19 | 3 | 16 |
| Controller U19 and U26 together | 204 | 39 | 6 | 33 |
| Controller U42 | 2,227 | 155 | 3 | 152 |

At the observed count, nine extra U34 devices would exceed supply. No factory loading or attrition quantity is assumed. Before any commitment, procurement needs exact manufacturer and suffix, source and lot traceability, accepted packaging, current inventory, actual per-face extras, total covered quantity and allocation evidence. Assembly engineering still needs the numbered placement previews. Recheck all codes against the same revision when that information is available.

### Supply continuity

**Flag C45783 for procurement review.** The daily snapshot shows 4,447,746 pieces of CL21A226MAQNNNE against 12 fitted on R8 and 4 on UI. [Samsung Electro-Mechanics](https://product.samsungsem.com/mlcc/CL21A226MAQNNN.do) marks CL21A226MAQNNN# as NRND (not recommended for new designs) and lists this exact E packaging suffix. Page consulted 17 December. PCBParts also returned a Mouser “End of Life” signal dated 16 December. Use Samsung's NRND designation pending manufacturer confirmation of any discontinuation date. Obtain lifecycle and traceability evidence before relying on repeat supply. No alternate selected.

The daily catalog marks controller U4 C2980297 as standard_only. This agrees with the three Standard PCBA jobs specified in the archive's QUOTE-ONLY.md. Factory acceptance remains unconfirmed.

## Replay

From the integration checkout run `sh docs/rfq03/availability/check.sh /Users/bennet/Desktop/temper`. This compiles [reconcile.rs](reconcile.rs) with Rust 2021 and reproduces the balances offline. Nine disposable controls exercise a changed U21 suffix, missing U14 model check, conflicting U34 count, missing or truncated daily C45783 identity, flipped U14 face, switch alias in the BOM, and both directions of the J4 leading-zero error. All nine passed. The [hashes](sources.sha256) preserve the recorded observations for replay. A fresh query can yield different results.
