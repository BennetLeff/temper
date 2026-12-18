# Cold controller replay · U532–U534

**The fresh controller replay failed.** The earlier 88-log audit used batches, including the retained U357 controller. Keep J4 disconnected and manufacturing on hold. No original source, check, output digest or project rule changed in this investigation. The selected power board remains native-21 stage15b with PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`.

## U532 · Reproduce the two failures

The extended replay reached U222. The next trial passed its layout, DFM, geometry, drill and schematic comparisons, then failed both timestamp-filtered [rear plot digests](../rim/back.sha256) in [the U225 check](../rim/check.sh). The runner cleaned up the failed workspace. We cannot attribute that failure to an exact item without a new capture.

Three exports of each retained board matched its original digest. An independent control changed one character of a generated RTD_SCK track ID, from `5e2da74a-6943-449f-988c-a4fcf997d888` to `fe2da74a-6943-449f-988c-a4fcf997d888`. This is the rear stroke from (196.700, 35.100) mm to (196.860, 34.080) mm. Direct plotting before saving left the plot unchanged. After a KiCad 10.0.4 load and save, the D02/D01 pair moved from lines 2361–2362 to 2419–2420 within RTD_SCK. The five other copper layers were identical. Restoring the ID and saving restored both original PCB hashes and all six timestamp-filtered plots.

| Checkpoint | Retained PCB SHA-256 | Rear plot SHA-256 with the altered ID after save |
|---|---|---|
| U217 joined | `e08ddd82b7ff6bdcbb166dd0611eebd38434ead89f93dabf2b593e1bb7d20334` | `e50ce84f74d098c6ecadd77dd95bfd41423607e4a5a6473925b94a3bae18b6c7` |
| U225 rim | `b538e8fef3a50fcc76321904b78a36ecf0a601a2d0c85f2b36a7201183349d74` | `8507cebd02cbcbe0f24048e1b6710b68f1c1b9450963b081f2220d3519aa572c` |

Fresh IDs can enter through [the offset edits](../returns/apply.py) and [RTD edits](../rtd/apply.py). The retained combined, register and joined boards share 359 generated IDs relative to the original, including 253 segments and 106 zones. All 14,154 U217 IDs survive into U357. The later 15 additions use explicit IDs. These observations make item ordering a reproducible explanation of this failure pattern. A real shape, fill or connection change must still fail.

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

The [read-only comparison](audit.cjs) checks the original and reference hashes, preserves the original identities and requires one unique match per item. Only the generated IDs and the sequence of segment or zone records may differ. It compares every other byte, including filled polygons, requires both reconstructed files to equal the pinned references in memory and requires the same ID mapping for both boards. The output describes a possible correspondence. Nothing is written to either PCB. A match does not clear a failing artwork gate. A mismatch still requires investigation.

## U534 · Verification limits

[The comparison fixtures](test.cjs) used saved track and via records and a synthetic zone. Two positive cases passed and twelve alterations were rejected, including changed width, drill, net, layer, endpoint, fill, original identity and duplicate geometry. A synthetic 14,154-ID case recovered all 359 generated identities. The launcher insertion matched the current driver and rejected missing and repeated invocation sites. These tests ran in V8 with the file reads supplied from GitHub. The Node file and process calls and an actual captured pair still need a Mac replay.

Keep all existing checksums. If the captured pair proves ID-only drift, assign deterministic identities at the common generation stage before the register, rescue, maskfit and joined comparisons. Verify a second independent build from the original through the final [U531 board](../j16gap/trial.sha256). Do not use this comparison to skip DRC or substitute a retained PCB for a new build.
