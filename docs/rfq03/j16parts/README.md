# Export identity on the combined controller · U526–U528

**Review copy only. Keep J4 disconnected, RFQ 03 unchanged and manufacturing on hold.** The original root selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`.

## U526 · Preserve all 25 drawing corrections

Start from [the combined board and sheet](../j4split/merged.sha256). The [adapter](fields.patch) extends the [U173 reader](../fieldcheck/audit.rs) on a private copy. Reconcile all 343 fitted quote positions against 93 codes, then add one trial position, J16 on C161690. Three pairs of exports cover the combined copy, a U21-only correction and [all corrections](corrected.sha256). Each has 344 fitted positions and 94 codes. J11 and the three fiducials remain outside the fitted set.

Use the [drawing numbers](../fieldcheck/differences.tsv) for the Value and MPN fields. Retain the A in TPS3823A-33DBVR, the 7867 suffix for twenty capacitors and the reviewed TNPW numbers for R23, R152, R24 and R47. The other eight catalogue spelling differences stay distinct. This transformation is a review overlay on both KiCad files. Regenerating the sheet alone could erase it.

## U527 · Compare positions and electrical exports

Compare actual KiCad placement exports before and after each edit. They agree after applying only the intended part strings. C42–C45 and D2–D5 are on the rear. The remaining 336 fitted references are on the front. J16 has centre (221.225, 72.200) mm at zero rotation. The placement CSV reverses Y. Do not reuse the archived front-only placement file for this trial.

The complete net section is identical for all 241 nets and 1,063 endpoints. IPC-D-356 stays byte-identical across 2,411 lines. Fifteen negative controls include changing J16's source or position, moving C44 to the front and reconnecting J4.1. This proves metadata consistency on the combined copy. It does not validate machine rotation, a feeder setup, land geometry, stock or a production process.

## U528 · Repeat DRC after the corrections

[Replay](check.sh) takes the original Temper root and the combined directory created by [U510](../j4split/check.sh). It inherits the pinned KiCad environment. The [same three DRC modes](../j4split/drc.sh) each run three times with schematic parity and all track errors. The final copy must still have the [expected three hashes](corrected.sha256) and [project and libraries](sidecars.sha256). No quote, order, assembly or fabrication file is replaced.

## After U528 · Keep a verified review copy

[review.sh](review.sh) independently starts from the corrected PCB and its sheet, applies the [two-coordinate edit](../j16gap/bend.patch), refills copper and requires the [U531 hashes](../j16gap/trial.sha256). It repeats the DFM check and the 22 layout checks on that exact version. It also compares the final native position export and the IPC-D-356 bytes against U528. Both match.

The updated layout report has one extra row. The original verification library keys on the non-A U21 MPN, so the corrected part triggers the supply-net fallback. That causes a check on U21.3 against C66 at 2.16 mm as well as U21.5 against C50 at 1.98 mm. The extra measurement cannot establish a new supply-pin function or validate the A model. J16 height and withdrawal still depend on the [separate mechanical study](../j16fit/README.md).

To retain a KiCad review copy from a full replay, set `RFQ03_CONTROLLER_REVIEW` to a new absolute directory. The final copy includes the expanded project, custom rules and footprint libraries. No production exports are retained. The normal run keeps all output in scratch. For independent replay on retained inputs use the following command.

```sh
sh docs/rfq03/j16parts/review.sh "$TEMPER_ROOT" "$U357_DIRECTORY" "$U528_DIRECTORY" "$NEW_REVIEW_DIRECTORY"
```

The U528 directory includes the checked sidecars and its native position and IPC-D-356 exports. The output directory must be absent.
