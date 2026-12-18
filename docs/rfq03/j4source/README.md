# J16 source and supply review · U517–U519

Keep stage15b and R8-VIA disconnected. The original root selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. RFQ 03 stays unchanged. These observations authorize no purchasing, assembly, powering or release.

## U517 · Carry the trial back to its source

[Apply the source patch](controller.patch) after the [two C53 owner patches](../c53source/README.md). Leave J4.1 unbound and keep J4.2 through J4.16 as drawn. Introduce a separate J16 with one line to R124 and one to controller ground. The legacy pin numbers still matter. Keep cavity 1 vacant at **both ends**, prevent interchange with old harnesses, and never bridge J4.1 to J16.

The [reader](audit.rs) checks the 24 connections from these two connectors, R123, R124, C97 and U4.28 against an independent KiCad XML export of the [trial sheet](../j4split/feedback.patch). J4.1 must be a singleton with a no-connect flag. The MPN, footprint and source instance must match J16. The two mechanical pads have no logical pins. This check covers the pinned statements and XML format only. The local Atopile 0.2.69 executable is unavailable. The archived compiled netlist still describes the prior design. See the [separate generation trial](../j16regen/README.md) for the no-connect and generator checks.

## U518 · Count one controller end per board

The [JST GH catalogue, pages 1–3](https://www.jst-mfg.com/product/pdf/eng/eGH.pdf) pairs the two-position header with the GHR-02V-S housing. SSHL-002T-P0.2 is listed for AWG 30–26 with 0.76–1.00 mm insulation diameter. Confirm crimp tooling, strain relief, retention and [actual wire exit](../j16fit/README.md) before choosing an assembly.

| Exact JST part | Demand for three controller ends before losses | Separate stock observations |
|---|---:|---|
| BM02B-GHS-TBT(LF)(SN) | 3 | JLC C161690 had 75,384 |
| GHR-02V-S | 3 | JLC C50396276 had 0. [DigiKey 455-1592-ND](https://www.digikey.com/en/products/detail/jst-sales-america-inc/GHR-02V-S/807814) had 61,289 |
| SSHL-002T-P0.2 | 6 | JLC C189897 had 779,509 |

These are separate supplier counts at 22:45 Mexico City on 17 December 2026. The [observations](sourcing.tsv) use UTC. Exclude other manufacturers, harness products and MINI-prefixed contacts. This count covers no remote end, cable stock or process losses. No transmitter design exists on stage15b for this pair.

## U519 · Recheck the open shortages

JLC had 0 of 3 U14, 0 of 3 U21 and 1 of 3 U34. That leaves eight missing before losses. The [existing full-lot leads](../stockroute/README.md) still need traceability, loading allowances and acceptance. The [native supervisor field](../fieldcheck/README.md) omits the A. Keep TPS3823A-33DBVR and C702191 in the sourcing comparison. The [separate corrected copy](../j16parts/README.md) checks all 25 drawing changes. No source is reserved.

From the integration checkout run `sh docs/rfq03/j4source/check.sh /absolute/path/to/temper`. The replay uses the saved supplier observations. Ten controls exercise incorrect wiring, pin identity, component values, the missing A, a similar contact and insufficient quantities.
