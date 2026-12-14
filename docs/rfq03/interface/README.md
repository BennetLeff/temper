# J4 comparison · 13 December 2026, Mexico City

Root `hardware/CURRENT.tsv` selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. The separate RFQ 03 R8-VIA controller PCB is `6dc18e60b5d52bc079b11284bbcb4ebac08c07a96a4a2a672034d10ab7c0edea`. [Input hashes](inputs.sha256) cover both boards, both schematics, the two Atopile sources and the RFQ archive.

**Blocked. Keep the boards disconnected.** A same-number J4 harness would put stage15b’s 15 V supply on the controller’s BIAS_GOOD input. This comparison excludes any newer power-board proposals. The RFQ itself contains no power board.

## Why one contact is decisive

Stage15b PS1.4 (IRM-20-15, VP, power output) shares a net with J4.1 and TP12. The stage15b Atopile source identifies it as the 15 V supply. The controller sends J4.1 through R124 (10 kΩ) to U4.28 (GPIO35) with R123 (1 MΩ) and C97 (1 nF) from that node to return. The exact RFQ assembly includes all four parts. Controller source and C49 describe a logic readback. The 1 MΩ pull-down is on the MCU side of R124. A series resistor does not turn that input into a supply contact.

The controller has a different supply path. J13.1 reaches D9.2, then D9.1 feeds U1.3. The U1 buck switch node reaches L1.1 and L1.2 feeds J4.3. The stage15b schematic marks J4.3 as `power_out` with function `V3V3_FROM_CONTROLLER_3`. That models incoming power at the connector. The rail has 18 explicit power inputs and no other output-typed source in this schematic. The 3.3 V direction therefore agrees in design intent. This does not establish current capacity, sequencing or partial-power behavior.

## Endpoint review

J4 is 0430451612 on stage15b and 0430451600 on R8-VIA. The controller BOM encodes its J4 as 430451600. Contact numbers below are electrical pad numbers. The controller symbols label these pins passive, so direction relies on the actual component paths and source intent. No second opposing drive was identified on these paths.

| J4 pin | Stage15b endpoint | R8-VIA endpoint | Interpretation |
|---|---|---|---|
| 1 | PS1.4 supply | R124 to U4.28 logic readback | Incompatible |
| 2, 4, 15 | SELV_GND | SELV_GND | Return names agree |
| 3 | Driver and logic supplies | U1 through L1 | Controller supplies rail |
| 5–8 | U1.1, U1.2, U2.1, U2.2 inputs | U4.4, .5, .8, .9 through R1–R4 | PWM from controller |
| 9 | R6 and R14 to Q1 and Q4 gates | U37.4 with U9.2 readback | Permit from controller |
| 10 | U13.4 output | U23.1 and U9.4 | Fault from power board |
| 11–12 | U4.7 positive and U4.6 negative | R79 to U5.3 and R78 to U5.2 | Differential feedback |
| 13 | U12.1 output | R9 to U4.31 and separate U43.1 tap | Current crossing |
| 14 | Current sense through R47 | U6.3 | Analog feedback |
| 16 | U24.4 output | R10 to U4.32 | Line crossing |

Dropping one wire would leave the expected readback absent. Review an explicitly matched design pair, a keyed harness drawing, return paths, signal ranges and fault behavior before considering any integration. This offline check does not establish actual continuity, signal polarity, isolation, timing, mechanical fit or supply limits.

## Reproduce

Run from the integration checkout with KiCad 10.0.4, its pcbnew interpreter, Rust and the original Mac worktrees.

```sh
root=/Users/bennet/Desktop/temper
sh docs/rfq03/interface/check.sh "$root"
sh docs/rfq03/interface/check.sh "$root" --expect-conflict
```

The first command returns **3** for this incompatible pair. The second returns zero only for successful reproduction of the block. Both check the two identities, compare native pcbnew pad assignments with fresh KiCad schematic netlists, and compare the [321 selected records](endpoints.tsv). Eight stage15b PCB-only test pads are explicit exceptions. The [pin groups](stage15b.txt) and [controller paths](controller.txt) cover all 16 contacts. The checker also matches 27 selected controller values against the 343-placement RFQ BOM.

The regression rejected 96 missing, duplicated or changed pad assignments, seven additional substitutions and 234 unequal-net swaps made in schematic and PCB simultaneously. The three ground-to-ground exchanges per board are indistinguishable at net level. This is a fixed revision comparison. Any identity drift requires separate evaluation.
