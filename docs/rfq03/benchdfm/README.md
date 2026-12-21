# Bench 1 · supplier DFM and fixture F1 · U865–U870

**Withdrawn for assembly on 21 December 2026.** The four regulator MPNs and placement angles in this historical package are obsolete. Do not use any partial assembly. See the [full correction and hold](../benchfull/README.md). Preserve these original files for replay only.

20 December 2026 · The original checkout's hardware/CURRENT.tsv selects native-21 stage15b at SHA-256 **9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94** across 69 pinned inputs. Keep stage15b and R8-VIA disconnected. Stage15b J4.1 is a 15 V supply at a controller logic position. This review concerns the separate rectangular **U858 Bench 1** board at **e1096a6371bdfbc2eec64a367dad9796b9e3469f42f9ab0b9ce8e3aa52119780**. No CAD, controller, product or RFQ change.

**Conditional-Go for DFM.** The [owner packet](Temper-Bench1-DFM.zip) contains the [quote configuration](Quote.md), revised [fabrication request](../benchcam/Fabrication.md), full review, stock-screened alternative and isolated dummy fixture. Use the [file map](Packet.md). No files were submitted to the supplier, no funds committed, and no powered work authorized.

| Decision | Result |
| --- | --- |
| U865 · Permit a tightly bounded CAM alternative | First quote J11 as drawn. If necessary allow a 15 µm outward offset only on its twelve copper lands, all layers, unchanged Ø1.020 holes and masks. Pin 1 keeps its rounded-square shape. Nominal ring becomes 0.255 mm. [48 comparisons](J11.tsv) show 0.235 mm minimum on the outside and 0.185499 mm inside. Check the 12 In1/V3V3 and nine In2/SELV_GND instances below the original 0.20 mm target against returned CAM. No global spacing change. |
| U866 · Quote ordinary tolerances | Five bare boards priced at $244.50 USD with four 2 oz layers and capped Ø0.30 vias, or $291.25 with the optional hole tolerance. Verify all eight stud sites within 1.60–2.00 mm and gauge connector holes on receipt before assembly. Hold nonconforming boards. Review real fab output before production. |
| U867 · Account for all 89 SMT lines | [Mapping](Mapping.tsv) assigns 84 codes covering 449 of 461 placements. [Sourcing](Sourcing.md) distinguishes an absent exact result from identity and stock problems. U71 availability, the Murata and Yageo ordering strings, T1 and terminal assembly need attention first. |
| U868 · Split partial assembly from full assembly | [BOM](JLC5-BOM.csv), [placements](JLC5-CPL.csv) and [paste](JLC5-review.gtp) agree on 425 SMT references for the five-copy scenario. Keep the [36 omitted placements](External.csv) and all eight THR studs off this stencil. Retain U88 and 0 Ω R204, leave C208 empty. Complete the entire design before considering board tests. |
| U869 · Check the harness independently | [One-page schematic and tests](Fixture.svg) and [parts list](Fixture-BOM.csv) cover two isolated DC domains, a manual latch, stop and substitute plugs only. The 100 ms threshold is an F1 test target. Hardware results are pending. |
| U870 · Separate parts risk from board release | Recommend acquiring exactly one PS2 inspection sample and one prototype set of the specified externally sourced parts. Keep production on hold pending PS2 confirmation, CAM review and assembly closure. Authorize spending separately. |

## Fixture limits

The drawing uses logical relay contact names. Verify each NO, NC, common and coil pin from the actual bottom-view drawing with the coil unpowered. Confirm suppression polarity. Check the pushbuttons and relays at the intended low switching current. Keep the field and logic conductors segregated even at the buttons. Check each wire with its ends disconnected. Verify D1 with the dummy unplugged. A downstream miscrimp still requires a cavity check.

With output loads fitted and both supplies off, zero the instruments. Record fixture ID, voltage and current limits, peak readings, time from first S0 opening, worst channel decay and any pickup over ten trials per interruption. For the field-loss case interrupt 24 V for one second with S0 released. Hold START before restoring it. Repeat with START released and commands held. In both cases require the same low outputs until deliberate rearming. Stop at the first failure.

F1 exercises the harness without the power board. K3 permits a fresh start with requests released, K4 maintains the run state and K5 switches the logic feed. The field supply and logic supply are independent. Loss of logic power alone can leave K4 latched and a held button can reassert when logic returns. Contact bounce can create multiple FIRE edges. A stuck contact or a short interruption can defeat the intended sequence. Never use F1 as a live sequencer, independent PWM inhibit or safety relay. Retain the [separate fixture and power criteria](../benchcam/Bench.md).

## Verification

Run from this folder using the [parent prerequisites](../benchcam/README.md#replay). Set UV_CACHE_DIR to a populated offline uv cache with Atopile 0.2.69 and Python 3.12 available for the source run. Use an optional second argument naming a new directory to retain results.

```sh
bash check.sh --archive
bash check.sh --rebuild
```

Both paths check the parent package and bare ZIP, regenerate the 48 J11 comparisons and every mapped output, then reopen and byte-compare the DFM packet. They replay the recorded inventory without making a live stock claim. The parent validates saved DRC hashes. No new DRC is implied. The previous outer package at f5f851228 changed only in three instructions and its manifest. The inner ZIP remains **40c160b05d8bbdf8ddf2cd31258e8a11ddca73734e16f9ab1a9566b1ce30a652**.

[rings.rs](rings.rs) checks the pinned positive X2 flashes, strokes and straight regions. It accounts for a second growing J11 land and the rounded first pin. The calculation assumes every other feature stays fixed. It does not model registration or predict the supplier's CAM treatment. [mapping.rs](mapping.rs) checks maker, catalog spelling, package labels, unique placement membership and every retained paste centre against the KiCad geometry. The script must reject a wrong buffer maker, a 100 µm shift of an actual U88 aperture and a 100 µm shift of J11.1 in the In1 file. These tests do not qualify solder joints, isolation or heat rise.
