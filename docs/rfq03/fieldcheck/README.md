# Controller export identity · U173–U175

**Keep the RFQ 03 order files as reviewed.** A new BOM from the native controller would lose 25 part-number changes. The R8-VIA quote and the archived controller are separate inputs. Neither was edited. The original Temper root still selects native-21 stage15b. Keep J4 disconnected and manufacturing on hold.

## U173 · Reconcile every fitted position

The [audit](audit.rs) compares the native export, the R8 review BOM, the quoted review BOM, its placement file, the order requirements and fresh KiCad outputs. All 343 fitted references resolve once to 93 order codes. FID1–FID3 and J11 are outside the fitted set. The [difference list](differences.tsv) separates changes to the drawing number from eight differences in JLC display formatting.

| Stage | Fitted positions | What changed |
|---|---:|---|
| Native to R8 review | 1 | U21 changes from TPS3823-33DBVR to TPS3823A-33DBVR, code C702191. |
| Native to R8 review | 20 | The KEMET capacitor suffix changes from CTU to 7867, code C141084. |
| R8 review to RFQ | 4 | R23, R152, R24 and R47 use three TNPW drawing numbers. |
| Drawing to catalog display only | 8 | J4 loses a leading zero and seven ERA resistor model strings omit a hyphen. The drawing numbers stay intact. |

The other 318 of 343 native drawing numbers match the RFQ, including the eight display differences. Match each row by exact reference, string and code. Do not strip punctuation, truncate suffixes or substitute by prefix. The reader deliberately accepts just the pinned file formats.

## U174 · Re-export two corrected copies

The [runner](check.sh) edits only complete Value and MPN fields in disposable copies of the schematic and PCB. It checks replacement counts, first for U21 alone and then for all 25 changes. For each copy KiCad 10.0.4 exports schematic fields, a netlist, positions and IPC-D-356. After the expected text changes, footprint identities, component coordinates, connectivity and all 343 fitted references agree. The IPC data remain byte-identical. The netlist retains 240 nets and 1,061 schematic nodes.

This can prevent the old supervisor suffix from returning on export. It does not qualify the parts, address U21 land geometry or authorize changing an order. See [shortages](../shortages/README.md) before a future sourcing review.

## U175 · Reject incorrect exports

Eleven altered inputs exercise loss of the A suffix, a G4 suffix, wrong order codes, old capacitor or resistor metadata, duplicated or missing parts, a lost leading zero and changes to connectivity or XML metadata. Each modified file must differ from its original before the audit runs. Use the following from the integration checkout.

```sh
sh docs/rfq03/fieldcheck/check.sh /Users/bennet/Desktop/temper
```
