# Prototype sourcing check · 20 December 2026

DigiKey reported stock for both proposed PCB supplies. JLCPCB reported zero for both supplies and both controller supervisor codes. **Controller U21 is still three units short before loading losses.** The G4 line remains a separate sourcing option pending approval. Keep J4 disconnected and purchasing, fabrication and powered tests on hold.

| Position | Exact manufacturer number | JLCPCB units | DigiKey units | Mouser units |
| --- | --- | ---: | ---: | ---: |
| PS2 | MEAN WELL MPM-30-24 | 0 | [15](https://www.digikey.com/en/products/detail/mean-well-usa-inc/MPM-30-24/7707308) | 0 |
| PS1 | MEAN WELL MPM-20-15 | 0 | [11](https://www.digikey.com/en/products/detail/mean-well-usa-inc/MPM-20-15/9451823) | 0 |
| Controller U21 | TI TPS3823A-33DBVR | 0 | [0](https://www.digikey.com/en/products/detail/texas-instruments/TPS3823A-33DBVR/4502088) | 0 |
| Controller U21 candidate | TI TPS3823A-33DBVRG4 | 0 | No exact match | [1,140](https://www.mouser.ca/en/ProductDetail/Texas-Instruments/TPS3823A-33DBVRG4?qs=7%2F6SraaimPRIG%2FSuPSGUWA%3D%3D) |

The [stock table](stock.tsv) records PCBParts responses by source, SKU, package or presentation and UTC observation time. JLC live searches included zero stock and were filtered to the exact models at 16:38 UTC on 20 December. DigiKey exact matches were observed on 20 December. Its G4 lookup returned no exact record, so that quantity is unknown. Mouser returned a cached batch dated 18 December at 03:30 UTC. [Arrow's listing](https://www.arrow.com/en/products/tps3823a-33dbvr/texas-instruments.html) also showed the base device out of stock when checked on 20 December. Web listings can lag the distributor feeds. No units were reserved, quoted or ordered.

## Part and assembly checks

- **PS2** uses the [MPM-30-24](https://www.meanwell.com/Upload/PDF/MPM-30/MPM-30-SPEC.PDF) through-hole module. DigiKey lists a five-position, 69.5 × 39 × 24 mm body. Exclude MPM-30-24ST, the terminal version. Preserve clearance for the fifth position and obtain its electrical status from MEAN WELL. A catalog pin count cannot establish isolation.
- **PS1** uses [MPM-20-15](https://www.meanwell.com/Upload/PDF/MPM-20/MPM-20-SPEC.PDF), a four-position, 52.4 × 27.2 × 24 mm, 15 V through-hole module. Verify both physical parts against their drawings, pin functions and land patterns before accepting the assembly route. Confirm the assembler can accept customer-supplied modules or plan a separately inspected through-hole operation.
- **Controller U21** requires the A before the hyphen. TI groups [DBVR](https://www.ti.com/product/TPS3823/part-details/TPS3823A-33DBVR) and [DBVRG4](https://www.ti.com/product/TPS3823/part-details/TPS3823A-33DBVRG4) as carrier options for the same device. The [package addendum, page 24](https://www.ti.com/lit/ds/symlink/tps3823.pdf#page=24) specifies five-pin DBV SOT-23, PYPI marking and −40 to 125 °C for both, with NiPdAu or tin for DBVR and NiPdAu for G4. DigiKey's base metadata showed −40 to 85 °C. Resolve the discrepancy using the manufacturer label and lot record. Exclude the non-A variant.
- **Before any substitution**, confirm finish, traceability, actual lot, cut-tape handling, feeder allowance and [land and stencil acceptance](../landrisk/README.md) with the assembler. Mouser lists G4 cut tape under 595-PS3823A-33DBVRG4. Keep that SKU outside the [three-controller base demand](../u21lot/README.md) until the BOM owner approves it. Refresh all three exact lines at allocation. The original RFQ remains unchanged.
- **Additional placement change at R159.** The [Yageo RC2512FK-07220KL](https://yageogroup.com/component-documentation/download/specsheet/RC2512FK-07220KL) is a 220 kΩ, 1% 2512 part. JLCPCB returned 4,002 units of C877858 at 17:11 UTC on 20 December. This is a geometry candidate. Check repetitive and transient voltage, divider fault sharing, dissipation, contamination and land approval before considering it for assembly.
