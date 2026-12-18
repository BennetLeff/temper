# J16 schematic regeneration trial · U520–U522

**The generated sheet matches the electrical records of the split-connector trial.** This uses synthetic renderer inputs. A fresh Atopile 0.2.69 compilation remains open. The present J4 pairing puts 15 V on a logic input. Keep J4 disconnected and manufacturing on hold.

## U520 · Rebuild from the R8 renderer

[build.sh](build.sh) first reproduces the original 344-symbol R8-VIA sheet byte for byte using the [C53 source recovery](../c53source/README.md). It applies the [controller source patch](../j4source/controller.patch) without fuzz in scratch and checks both edited files against [their recorded digests](../j4source/applied.sha256). The owner files stay unchanged.

[model.rs](model.rs) checks the new component definition, pin declarations, source connections and [header identity](header.tsv). It makes three narrow changes to the recovered data.

* In the network fixture, R124.1 connects to J16.1 on `bias_good_j16`, J16.2 joins `selv_gnd` and J4.1 stands alone. The name `j4-p1` is a test input for this singleton. The J16 instance ID comes from the [hand-edited sheet](../j4split/feedback.patch).
* The synthetic component record adds J16 to the 344 recovered records. It omits the old compiler and source attestations. The network fixture also identifies itself as synthetic.
* The private parts map adds one header on hold. The original map and all earlier entries remain intact.

The unchanged controller renderer reads the original PCB to preserve the U34 datasheet field. The preparer moves that PCB out of the schematic directory before testing the generated sheet. Compiler acceptance, actual net naming and the new instance ID all need checking against a fresh compilation.

## U521 · Preserve the explicit no-connect

The raw renderer labels J4.1 as an ordinary global net and fails the XML comparison. [guard.rs](guard.rs) requires the exact singleton record, one occurrence of each J4 pin, and the expected label, position and UUID. It converts that label to a no-connect and marks the sheet as a synthetic study.

KiCad 10.0.4 reports `unconnected-(J4-Pad1)` and `passive+no_connect` on J4.1. The guarded XML matches the export of the hand-edited sheet after removing the export date and the first title comment. The comparison covers all 345 components, 241 populated nets, 1,063 pin assignments and one BOM exclusion, J11. Symbol positions and internal drawing UUIDs can differ. The [output hashes](outputs.sha256) pin the generated files separately.

## U522 · Bind the header and cross-check the board

The J16 order code matches the [JLC observation](../j4source/sourcing.tsv). The JST BM02B-GHS-TBT(LF)(SN), C161690, is the vertical two-position 1.25 mm header. Its footprint is `Connector_JST:JST_GH_BM02B-GHS-TBT_1x02-1MP_P1.25mm_Vertical`. This binds the board header only. Harness qualification, an updated production BOM and placement file, physical verification and procurement remain open.

[check.sh](check.sh) rejects a renamed singleton, a duplicated J4 contact, a second endpoint, a moved label, the wrong order code, a changed MPN, reversed feedback and return pins, and a new J4.1 source connection. After restoring the inputs it reproduces all four output hashes.

The additional [native trial](native.sh) swaps only the schematic in the pinned U505 assembly. All nine runs reported empty violation, unconnected and schematic parity arrays with all track errors enabled.

| KiCad | Zones | Runs | Ignored checks |
|---|---|---:|---:|
| 10.99.0 | Refilled | 3 | 0 |
| 10.99.0 | Saved | 3 | 0 |
| 10.0.4 | Saved | 3 | 4 inherited |

The renderer uses passive pins. Agreement with the PCB cannot establish electrical protection or authorize energization.

## Replay

From the integration checkout, run the first command for the standalone check. The second also requires the verified U357 directory, KiCad Python and the pinned development CLI in `KICAD_DEV_CLI`.

```sh
sh docs/rfq03/j16regen/check.sh /Users/bennet/Desktop/temper
sh docs/rfq03/j16regen/native.sh /Users/bennet/Desktop/temper "$U357_DIRECTORY"
```

Both commands verify the original native-21 stage15b baseline and the separate [RFQ inputs](../originals.sha256). All edits and exports occur in temporary directories. The commands make no changes to manufacturing data.
