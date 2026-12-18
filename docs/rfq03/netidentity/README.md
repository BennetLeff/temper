# Controller part identities from the actual freeze · U562–U564

**Use the [review map](mapping.tsv) for part identity.** In the [25-correction Atopile build](../sourceboard/README.md), the component-level `libsource.part` field gives a different part number at 272 of 345 references. The resolved component attributes and compiler CSV agree on all 345 MPNs and footprints. U22 still has conflicting manufacturer metadata. Keep J4 disconnected and manufacturing on hold.

## U562 · Measure the aliasing

The [reader](identity.rs) follows each netlist reference to its full `sheetpath.names` address, then looks up the exact address in `resolved-components.json`. For each part it verifies the footprint, any explicit designator and both MPN columns of the compiler CSV. The column labeled `LCSC` in this compiler CSV repeats the MPN. The actual catalog code comes from the RFQ or the separate J16 review.

Each of 38 KiCad footprints carries just one `libsource.part` string in this freeze, even when several different devices use the footprint. The [alias report](aliases.tsv) groups all 272 disagreements by footprint, library label and resolved MPN. Ten footprints account for 57 affected MPNs.

| Reference family | Disagreements |
|---|---:|
| Resistors | 139 |
| Capacitors | 99 |
| ICs | 26 |
| Diodes | 7 |
| Transistors | 1 |

For example, U21 has a SOT-23-5 library label of `TLV3201AIDBVR`. Its source instance `interlock.watchdog`, resolved attributes, compiler CSV, RFQ drawing and catalog record identify **TPS3823A-33DBVR, C702191**. A library-label substitution would turn the supervisor into a comparator.

## U563 · Keep package and order information separate

The [map](mapping.tsv) is sorted by reference. Use `drawing_mpn` for the engineering part number, `catalog_code` and `catalog_model` for the JLC listing, and `kicad_footprint` for the actual library package. Import all columns as text to preserve leading zeros such as J4's `0430451600`. The map contains no quantity release, pricing or placement instructions.

| Status | Rows | Basis |
|---|---:|---|
| RFQ_HOLD | 343 | Original R8 requirements, quote BOM and placement references, 93 codes |
| TRIAL_HOLD | 1 | [J16](../j16regen/header.tsv), JST BM02B-GHS-TBT(LF)(SN), C161690 |
| BOARD_ONLY | 4 | J11 probe land and FID1–FID3. None has a catalog code. |

The original board binds the KiCad footprint and source instance for every compiled reference except J16. J11 occurs in the compiler CSV without being a fitted part. The fiducials exist only in the board data. The checker compares all 94 orderable model, maker and package combinations with the [daily](../lotcheck/daily.tsv) and [live](../lotcheck/live.tsv) snapshots. The live records supply the missing U21 and J16 details. Eight quoted references retain different drawing and catalog spellings.

### The U22 manufacturer conflict

The compiler includes the correct MPN `74HC30PW,118` but still reports Texas Instruments and a link to the TI CD74HC30 datasheet. The RFQ and the catalog identify Nexperia, C546857, TSSOP-14. [Nexperia's 74HC30 datasheet, p. 1](https://assets.nexperia.com/documents/data-sheet/74HC_HCT30.pdf) lists the PW device in TSSOP14. The review map preserves the compiler maker and uses the RFQ maker in a separate column. The source manufacturer and datasheet need a coordinated update and fresh verification.

Among the 344 fitted or proposed parts, 74 maker strings agree exactly, 261 come only from the RFQ, eight have listed naming differences and U22 has the sole maker conflict. These counts concern maker names separately from the eight MPN spelling differences.

## U564 · Replay without rebuilding

Run from the integration checkout with the original Temper root and the normalized `frozen/` directory of this specific build.

```sh
sh docs/rfq03/netidentity/check.sh "$TEMPER_ROOT" "$EXACT_FROZEN_DIRECTORY"
```

The [runner](check.sh) verifies the native-21 stage15b baseline, RFQ inputs, [compiled digests](frozen.sha256), build receipt and 14-source manifest before deriving the map. It checks both TSV outputs byte for byte, including after reversing component order. Twelve controls exercise missing and reused addresses, substituted attributes, stale manufacturer evidence, malformed compiler identities, changed quote codes and packages, missing placement and changed fiducial identity.

The runner operates on temporary copies and leaves the original RFQ, controller source and compiler output intact. It does not run Atopile or establish component availability, circuit safety or assembly readiness.
