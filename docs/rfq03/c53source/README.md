# Recovering the R8-VIA controller schematic · U514–U516

**The R8-VIA schematic regenerates byte for byte from the stored R8 compilation and the controller renderer.** The original controller freeze omits R159. The intermediate cold-start netlist already has R159, but its resolved component record selects different parts.

The original root still selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. The separate [RFQ 03 controller](../LOCAL.md) has PCB SHA-256 `6dc18e60b5d52bc079b11284bbcb4ebac08c07a96a4a2a672034d10ab7c0edea`. Keep J4 disconnected and manufacture on hold.

## U514 · Recover the right source and compiled pair

In the original root the controller owner is `worktrees/ctrl-c51/zapote/controller`. The [preparer](prepare.sh) checks the [input hashes](inputs.sha256) and uses the R8 source manifest in `evidence/c53-order/temperature-r8`. It copies the unmodified input set to scratch and applies two source patches in sequence without fuzz. Paths in this list start at `evidence/c53-order`.

1. `cold-start-review/circuit.patch` changes R92 from 100 Ω to 1 kΩ and adds R159 from COIL_ADC to selv_gnd. The new resistor is initially 4.7 kΩ.
2. `temperature-r8/assembly.patch` updates the thermal networks, including R159 to 5.90 kΩ. Use `temperature-r8/evidence/compiled.net` as `frozen/default.net` and `temperature-r8/evidence/components.json` as `frozen/resolved-components.json`.

The [stage check](stage.sh) verifies all 14 source digests and the normalized network digest stored in each Atopile 0.2.69 record. The R8 controller source digest after both patches is `58e0b10a8aac6e77aa212613e5b812691e0db36650547fe232ae88fa82e09515`. The compiler was unavailable in this replay. Compiled input records are archived. The KiCad schematics and XML exports are fresh. Any subsequent circuit change needs its own matched source, compilation and electrical review.

## U515 · Reproduce all three generations

| [Input stage](results.tsv) | Symbols | Connected pins | R159 model |
|---|---:|---:|---|
| Owner freeze | 343 | 1,059 | Absent |
| Cold start and sensor guard | 344 | 1,061 | RC0603FR-074K7L |
| R8, service clearance and standard vias | 344 | 1,061 | ERA-3AEB5901V |

The [Rust comparison](verify.rs) finds precisely two additional pin assignments at the first step, R159.1 on COIL_ADC and R159.2 on selv_gnd. The latter two compiled netlists are identical, SHA-256 `6b19d6814b4e1928c322218b8461f894feb6c458177bd06605fd1ae026379db3`. The resolved attributes change 17 part numbers between them. This explains why recovering only the compiled network can reproduce the pin count while choosing the wrong parts.

The generator uses the part map to mark J11 as excluded from the BOM. The resulting 344 symbols include that copper-only contact. It also takes the U34 datasheet field from the PCB. Omitting the board changes exactly one line. The final sheet digest is `dd32218d3e799ef7f30be0c6c888acb9cb3426c3050ace5cac008315dfc6ba52`. Schematic identity does not reconcile the [separate inquiry BOM changes](../fieldcheck/README.md).

## U516 · Verify what KiCad reads

The [replay](check.sh) compares six [stored sheets](archive.sha256) to the three generated sheets. KiCad 10.0.4 exports each one. The reader joins references and source instance paths to the corresponding resolved MPNs and footprints, checks Value against MPN, and compares every reference, pin and net assignment. All three have 240 populated nets. The compiler lists three additional empty names, `i2c_scl`, `rtd_pan-reference` and `rtd_pan-reference-1`.

Seven controls exercise a renamed net, a duplicate R159 pin, a stale R159 part, a missing change record, an old netlist, a stale source and missing PCB context. This checks provenance and parity. The renderer uses passive pins and global labels. It provides no independent electrical-rule or protection assurance.

From the integration checkout run `sh docs/rfq03/c53source/check.sh /Users/bennet/Desktop/temper`. For a separate engineering experiment, `sh docs/rfq03/c53source/prepare.sh "$root" "$new_directory"` creates the isolated R8 source and rendering subset. The requested directory must be new. Project rules, layout libraries, DRC and manufacturing exports are outside that subset.
