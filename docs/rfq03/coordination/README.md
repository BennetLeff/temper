# F2 clearing estimate and F1 selectivity

**U55–U56 · 15 December 2026 UTC · Archived s57 only.** Retire 67 A²s as an upper limit for F2. Keep G5 unresolved and S33 open. The [power board under comparison](../pairing/README.md) is absent from RFQ 03. The s57 order BOM omits F1, BR1 and RV1. No replacement or power revision was selected.

## What changed

The [pad and BOM audit](../pairing/audit.rs) verifies that the filtered line reaches F2, then R130, then J11.1. J11.2 returns to filtered neutral. Only F2.2 and R130.1 share blw_l. Only R130.2 and J11.1 share blw_lr. The exact parts are Schurter 3403.0279.23, Vishay AC05000001507JAC00 and B2P3-VH-H(LF)(SN). Three altered part or pin records were rejected. This path matters because a fault before R130 would omit its resistance.

The historical C28 calculation imported a rounded number from the earlier 02153.15MXP study. That calculation used a Littelfuse 215 with 43.255 A²s melting and 28.25 mΩ, R130 at 150 mΩ and an assumed 200 V arc. It replays at 67.3642 A²s. The continuous solver gives 66.7238 A²s with those inputs. The model's modest time-step difference does not resolve the change of part.

The [Schurter UMT-H variant table](https://www.schurter.com/en/datasheet/3403.0279.23) gives **39 A²s typical melting at 10 times rated current** and 175 mV typical drop at rated current for the 3.15 A part. The table provides no total clearing limit for this circuit. The 2.5 A row (3403.0278.23) gives 24 A²s and 205 mV. It is included only to check sensitivity. Breaking capacity, melting and total clearing describe different properties.

## Consequences for the two fuses

The project G5 rule in `12-decisions/f1-data/f1_decision.py` requires at least twice F2 total clearing I²t in F1 pre-arc I²t. C28 and C59 used 134 A²s. The table applies the same rule to separate scenarios. Each row uses the largest result over its phase and inductance grid. Values are in A²s.

| Scenario | Assumed arc | F2 total in model | Minimum F1 melt for G5 |
|---|---:|---:|---:|
| 3.15 A with rated-drop proxy, nominal R130 | 200 V | 56.02 | 112.04 |
| 3.15 A with zero fuse resistance, R130 sweep | 200 V | 72.58 | 145.16 |
| Same stress case | 175 V | 111.13 | 222.26 |
| Same stress case | 150 V | 294.26 | 588.53 |
| 2.5 A hypothetical with zero fuse resistance, R130 sweep | 200 V | 50.70 | 101.40 |
| Historical C28 heuristic for 3.15 A | Unspecified | 117.00 | 234.00 |

**Neither the model nor the three-times-melt heuristic bounds real clearing.** R130's archived 125 A²s single-pulse estimate comes from a chart reading with roughly ±25% uncertainty. The 150 V example exceeds it. Confirm actual pulse capability, fault behavior and time-current data before giving R130 credit. The [routing comparison](../routing/README.md) checks the geometry between the two R130 nets.

| F1 comparison | What the evidence supports | What prevents selection |
|---|---|---|
| [KLDR025](https://www.littelfuse.com/assetdocs/kldr-datasheet?assetguid=8f8c3052-d0e1-411d-9a86-62bff0e1cf9a#page=5) | 226 melting and 1,710 total in the published table. G5 arithmetic allows 113 downstream. | The [nominal drain copper ratio](../clearing/README.md) is 0.6374 under G4. |
| [CCMR020](https://www.littelfuse.com/assetdocs/ccmr-datasheet?assetguid=2cedf8e3-670c-47d3-8182-dbe956583072#page=4) | The listed 918 is total. The C59 estimate of 55.8–138.9 for melting straddles 112.04 but falls below 145.16. | No guaranteed melting floor from that estimate. The 50 °C carrying screen gives 13.5 A against a 15 A target. |
| [FWC-25A10F](https://www.eaton.com/content/dam/eaton/products/electrical-circuit-protection/bussmann-iec-high-speed-semi-conductors-fuses/bussmann-iec-ferrule-high-speed-fuses/eaton-bussmann-series-fwc-ferrule-high-speed-fuses-datasheet-720011-en-gb.pdf) | 60 pre-arc allows 30 downstream. | Below both 200 V stress comparisons, even with the 2.5 A alternative. |
| [Bel 0ADEC9250-BE](https://www.belfuse.com/resources/datasheets/circuitprotection/ds-cp-0adex-series.pdf#page=2) | 200 typical melting allows 100 downstream. Published 470 total is for the 500 V interrupting test. | The 200 V scenarios meet the arithmetic. The 175 V stress case exceeds it. Different clips and agency review remain open. |
| [KLKR020](https://www.littelfuse.com/assetdocs/klkr-datasheet?assetguid=4443e5f6-97ee-4206-9abe-9e155371a03e#page=3) and A60Q25-2 | The pinned C59 comparison lacks melting evidence. | Keep these and missing 25 A table entries unknown. Do not interpolate. |

These table values come from different test conditions. A defensible comparison requires applicable maximum downstream clearing, minimum upstream melting, interruption ratings, available fault current, temperature and pulse history for the intended assembly. Check startup and carry independently, including any change of F2. There is no measured fault waveform here.

## Method and replay

The [solver](loop.rs) integrates the sinusoidal series RL response and its squared current in closed form within each interval. At the assumed melting integral it switches to a constant opposing arc voltage until the next current zero. It searches across polarity reversals and partitions by source minus arc voltage to find the first zero. It assumes no restrike, no parallel load and fixed impedances.

The [sweep](sweep.rs) uses the historical 139.7 V RMS, 60 Hz, 2 and 10 µH, zero added source resistance, 0–179° in 1° steps and 142.5, 150 and 157.5 mΩ for R130. Dividing rated drop by current yields a resistance proxy, with no claim about cold or arcing resistance. See the [full table](results.txt). The 0 V row assumes conduction to natural current zero. Refining to 0.1° at 200 V changed each peak by less than 0.04 A²s.

A separate fourth-order Runge–Kutta integration with 0.1 µs steps agreed within 0.0001 A²s for 180 cases. Opposite polarities agreed within 0.000001 A²s. These checks address numerical implementation only. Five substituted records are rejected, including a fictitious CCMR melt value.

Run `sh docs/rfq03/coordination/check.sh /Users/bennet/Desktop/temper` from the integration checkout for the numerical replay. It uses [these inputs](inputs.sha256) and the [U52 pins](../clearing/inputs.sha256). The [full replay](../check.sh) also rechecks the order archive, pads, BOM and copper extraction.
