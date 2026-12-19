# Residual energy after a stop

**Keep the boards disconnected. Hold manufacturing and powered testing.** The proposed interlock must refuse restart while energy or observation validity is unknown. A timeout alone cannot establish discharge.

The original `hardware/CURRENT.tsv` pins native-21 stage15b PCB `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. [The check](check.sh) verifies the baseline and exports the pinned schematic in scratch space. [Rust](energy.rs) checks component identities and terminals, then compares ngspice with the dedicated bleed paths in isolation.

| Bank | Capacitance | Series bleed | Nominal RC | Initial tolerance range |
| --- | --- | --- | --- | --- |
| BUS_P to HV_RET | C5/C6 plus C38–41, 18.4 µF | R3/R4, 440 kΩ | 8.096 s | 7.214–8.995 s |
| RES_A to SW_B | C21–23 and C151–152, 0.5 µF | R22–25, 1.88 MΩ | 0.940 s | 0.838–1.044 s |

The old `BusFilm2u7` name and footprint survive in `source/elec/src/parts.ato`. Both C5 and C6 use [TDK 9 µF](https://product.tdk.com/en/search/capacitor/film/dc-link/info?part_no=B32676G1905K000). The [local](https://product.tdk.com/en/search/capacitor/film/snubbering_pfc/info?part_no=B32652A0104K000) and [tank](https://product.tdk.com/en/search/capacitor/film/snubbering_pfc/info?part_no=B32654A1104K000) capacitors are 100 nF each. All use ±10%. Yageo specifies ±1% for the [220 kΩ](https://yageogroup.com/component-documentation/download/specsheet/RC1206FR-07220KL) and [470 kΩ](https://www.yageogroup.com/component-documentation/download/specsheet/RC1206FR-07470KL) resistors.

For each bank, nominal and four R/C corners cover an intact isolated string, each individual resistor open, and an ideal source holding the initial voltage. [The 150 comparisons](results.txt) sample 50 circuits at 0.25, 1 and 3 nominal time constants. An intact isolated path gives `V/V₀ = exp(−t/RC)` and `E/E₀ = (V/V₀)²`. Both controls retain full voltage in the reduced model. It excludes the parallel sense divider, other leakage, switching, inductor energy, returned charge, temperature and aging. These calculations establish no physical discharge bound.

Stage15b power J3 interrupts PS2 while BR1 remains connected to the filtered line. The J7–J10 links and any external bus supply must be accounted for separately. U4 senses bus voltage using HOT5 from U3 on V15_LS. [TI documents a fault indication when U4 loses its high-side supply](https://www.ti.com/lit/ds/symlink/amc1311.pdf#page=22). Treat that indication as invalid. Require independent evidence of source interruption and acceptable residual voltage on both banks and all gate supplies before a fresh arm.

Replay from this directory with `bash check.sh /Users/bennet/Desktop/temper`. Tested with KiCad CLI 10.0.4, Rust 1.92 and ngspice 45.2. Six negative controls change a part, pin or net in memory.
