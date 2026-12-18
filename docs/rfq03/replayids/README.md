# Cold controller replay · U532–U537

**The initial U532 replay failed.** The earlier 88-log audit used batches, including the retained U357 controller. Keep J4 disconnected and manufacturing on hold. No original source, check, output digest or project rule changed in this investigation. The selected power board remains native-21 stage15b with PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`.

## U532 · Reproduce the two failures

The extended replay reached U222. The next trial passed its layout, DFM, geometry, drill and schematic comparisons, then failed both timestamp-filtered [rear plot digests](../rim/back.sha256) in [the U225 check](../rim/check.sh). The runner cleaned up the failed workspace. We cannot attribute that failure to an exact item without a new capture.

Three exports of each retained board matched its original digest. An independent control changed one character of a generated RTD_SCK track ID, from `5e2da74a-6943-449f-988c-a4fcf997d888` to `fe2da74a-6943-449f-988c-a4fcf997d888`. This is the rear stroke from (196.700, 35.100) mm to (196.860, 34.080) mm. Direct plotting before saving left the plot unchanged. After a KiCad 10.0.4 load and save, the D02/D01 pair moved from lines 2361–2362 to 2419–2420 within RTD_SCK. The five other copper layers were identical. Restoring the ID and saving restored both original PCB hashes and all six timestamp-filtered plots.

| Checkpoint | Retained PCB SHA-256 | Rear plot SHA-256 with the altered ID after save |
|---|---|---|
| U217 joined | `e08ddd82b7ff6bdcbb166dd0611eebd38434ead89f93dabf2b593e1bb7d20334` | `e50ce84f74d098c6ecadd77dd95bfd41423607e4a5a6473925b94a3bae18b6c7` |
| U225 rim | `b538e8fef3a50fcc76321904b78a36ecf0a601a2d0c85f2b36a7201183349d74` | `8507cebd02cbcbe0f24048e1b6710b68f1c1b9450963b081f2220d3519aa572c` |

Fresh IDs can enter through [the offset edits](../returns/apply.py) and [RTD edits](../rtd/apply.py). The original diagnostic counted 359 generated IDs relative to an intermediate board. See U535 for the corrected reference. All 14,154 U217 IDs survive into U357. The later 15 additions use explicit IDs. These observations make item ordering a reproducible explanation of this failure pattern. A real shape, fill or connection change must still fail.

## U533 · Preserve new evidence

[The optional launcher](capture.cjs) instruments a temporary copy of the controller driver. It copies both boards and the available filtered rear plots out of scratch after the rim command, including on failure, then propagates the exit status. It does not change the normal collector. Use a new absolute directory outside the checkout. Keep the same KiCad settings as [the original replay](../LOCAL.md).

```sh
node docs/rfq03/replayids/test.cjs
node docs/rfq03/replayids/capture.cjs "$TEMPER_ROOT" "$NEW_CAPTURE"
```

After a failed check, inspect the original failure first. If both boards are present, compare them against a retained replay that contains the pinned joined and rim boards. Use the original RFQ 03 R8-VIA file from [the input manifest](../originals.sha256).

```sh
node docs/rfq03/replayids/audit.cjs "$R8_VIA_PCB" "$RETAINED_REPLAY" "$NEW_CAPTURE"
```

The [read-only comparison](audit.cjs) checks the original and reference hashes, preserves the original identities and requires one unique match per item. Only the generated IDs and the sequence of segment, via or zone records may differ. It compares every other byte, including filled polygons, requires both reconstructed files to equal the pinned references in memory and requires the same ID mapping for both boards. The output describes a possible correspondence. Nothing is written to either PCB. A match does not clear a failing artwork gate. A mismatch still requires investigation.

## U534 · Verification limits

[The comparison fixtures](test.cjs) used saved track and via records and a synthetic zone. Two positive cases passed and twelve alterations were rejected, including changed width, drill, net, layer, endpoint, fill, original identity and duplicate geometry. A synthetic 14,154-ID case recovered all 359 generated identities. The launcher insertion matched the current driver and rejected missing and repeated invocation sites. These tests ran in V8 with the file reads supplied from GitHub. U535 supersedes that synthetic count. This earlier exercise did not run the Mac file and process operations.

## U535 · Use the frozen input

The earlier 359 count compared against the intermediate board named `replay/original`. That file already contains 16 new segments and four new vias from [the reverse edit](../placement/reverse.py). The unchanged RFQ R8-VIA PCB has SHA-256 `6dc18e60b5d52bc079b11284bbcb4ebac08c07a96a4a2a672034d10ab7c0edea` and 14,112 IDs. U159, U217 and U225 each contain 14,154 IDs including **379 generated IDs** relative to that input. There are 269 segments, four vias and 106 zones. Other original objects were removed, so the difference in total counts alone cannot give the number created.

The revised [diagnostic](audit.cjs) accepts the pinned references on the Mac and the [synthetic test](test.cjs) now exercises all three generated item types. A new U159 control from the unmodified driver changed all 379 IDs and 1,051 record positions. After accounting for item order the retained board had three extra intermediate points on straight horizontal filled edges at (170.452853, 43.6555), (165.742853, 71.8255) and (176.682853, 55.3255) mm. The corresponding rear plot differed at 237 flash positions and 108 stroke positions.

## U536 · Restore the order before filling

A first fix after the fill worked on three repeats of the U159 edit starting from a retained J3 board. Each had 87 new IDs. The same fix starting from the actual RFQ still failed the PCB hash. A later save cannot repair earlier fill ordering. The [revised runner](../combined/run.sh) therefore restores the 295 generated [J3 identities](j3fit.tsv) on a scratch copy before the existing U159 fill. It then restores [the U159 identities](combined.tsv) without another refill and [lets KiCad serialize the result](save.py). It restores the original project file after each serialization because saving a board loaded from another basename can write default project settings.

The [identity assignment](stable.cjs) keys each generated item by the exact serialized block with only its own UUID blanked. A hash includes coordinates, net, layer, width, drill, fill and every other field present. Missing, ambiguous or cross-assigned items fail. The ledger contains no replacement copper or polygon data. The full [U159 board, schematic and design rule hashes](../combined/identity.sha256) must match before the existing DRC and artwork checks proceed. The J3 ledger identifies 211 segments, four vias and 80 zones. Recreate the two ledgers for independent comparison from the pinned historical boards as follows.

```sh
cd docs/rfq03/replayids
node stable.cjs fit-index "$R8_VIA_PCB" "$RETAINED_REPLAY/j3fit/balanced/controller.kicad_pcb" | cmp - j3fit.tsv
node stable.cjs index "$R8_VIA_PCB" "$RETAINED_REPLAY/combined/balanced/controller.kicad_pcb" | cmp - combined.tsv
node stress.cjs "$R8_VIA_PCB" "$RETAINED_REPLAY/combined/balanced/controller.kicad_pcb"
```

## U537 · Test the actual board

[The stress test](stress.cjs) first requires the exact original, the full U159 PCB digest and a matching regenerated table. It changes all 379 generated IDs and reverses their order within each class. This moves 378 objects. All IDs recover and 17 altered boards or ledgers fail. A second run on the unchanged reference requires zero substitutions.

The separate [legacy capture diagnosis](diagnose.cjs) can classify redundant straight vertices inside filled polygons and permutations of independent flashes or complete move/draw pairs within an unchanged Gerber state. It keeps polygon order, tool changes, net attributes, polarity, all region drawing and the remaining file fixed. It accepts no rounding. The tests include a one-nanometre corner, backtracking and a changed region. Run `node diagnose.cjs "$R8_VIA_PCB" "$RETAINED_REPLAY" "$NEW_CAPTURE"` from this directory. This classification never participates in the build or overrides a digest mismatch.

## Captured controls on 18 December

The Mac launcher with the legacy U534 runner reproduced the original symptom from R8-VIA. Both U225 hashes failed. The following archived digests identify this specific control run. The scratch files from the first U532 failure no longer exist.

| Stage | Captured PCB SHA-256 | Captured rear plot SHA-256 |
|---|---|---|
| U217 | `1004ef275ab6ccccd1ac63e42d75a3f8d21102f55f305aa1c82ba6741a1ea4bc` | `1b9ec32763a3939bfadc2f9ba9dbe8e4b113853a6ba3ae3129d7ffabfd93aa11` |
| U225 | `2df70726f0d0f257e493b403d9a3761689a45b5b588ffa368d147e55d28e489b` | `8c211f4f91d1e49f5d968c922137a678502e3b1d08c67f8f95366d08b523a08f` |

The strict comparison rejected the legacy boards. The independent diagnostic recovered the same 379 ID pairs on both, with 1,051 changed record positions and three extra collinear fill points in each historical reference. Each rear file differed in the ordering of 237 flash positions and 108 stroke positions. All remaining bytes matched after the limited diagnostic normalization.

The correction starting from saved pre-U159 files passed both rear hashes. Both U217 and U225 had **zero changed IDs and zero reordered items** in the strict comparison. No digest or acceptance check was relaxed.

## U630 · Result from the RFQ inputs

The December 18 replay rebuilt U159 from R8-VIA and completed U199. A connection loss interrupted the following placement check. The recovery used a copy of that run's U199 scratch, excluded the unfinished placement directory, verified the pinned inputs and restarted the placement check. It did not substitute the older retained U217 or U225 boards. This was separate from the earlier trial that began at a saved J3 stage.

The two regenerated PCB files matched the full SHA-256 values in the U532 table and passed a direct byte comparison. The [independent reader](audit.cjs) reported zero reordered items and zero changed IDs on each file, with an empty mapping. Both [original rear plot digests](../rim/back.sha256) matched without changing the filters or replacing expected values. The previous failure remains available as a control.
