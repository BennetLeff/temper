# Compiled controller and local ERC · U559–U561 and U568–U573

**Keep the boards disconnected.** The selected native-21 stage15b PCB remains `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. RFQ 03 is unchanged. This controller review uses [U546 copper](../biasroute/README.md) with J4.1 isolated. It has no qualified J16 source or harness. No order, installation, energized test or manufacturing release is authorized.

## U559 · Compile the actual part changes

The [runner](check.sh) prepares a private controller from the original worktrees. It restores the [J4 split](../j4source/controller.patch) and [two explicit net names](../atonames/names.patch) before changing [25 active MPN assignments](parts.patch) in five Atopile files. This includes the A variant of U21, 20 capacitors and four resistors. It verifies [all fourteen sources and the configuration](source.sha256) before and after the first build.

Atopile 0.2.69 was initially missing. A dedicated uv cache supplied the pinned release. An initial attempt triggered telemetry despite offline package resolution. The working version uses [a private home](../atonames/offline/build.sh), explicitly disables telemetry, verifies that setting and tests a [Python socket block](../atonames/offline/sitecustomize.py) before invocation. No global settings or upstream compiler files change. The restriction covers the Python client. It does not constitute a system-wide firewall.

The original freeze and export tools generated [these normalized hashes](compiled.sha256). Five warning lines report implicit declaration deprecations and warning truncation. The export has 345 instances and 241 populated networks. The [independent comparison](../atonames/compare.rs) matches all 1,063 assignments. The [part map](../netidentity/README.md) reconciles all 343 quoted placements, J16 and the four board-only features. Raw library names in the compiler netlist misidentify 272 component instances. Use the resolved properties and exact joins. Neither raw CSV nor the historical catalog in the renderer is a supplier BOM.

## U560 · Restore the schematic link

The generic renderer uses its own sheet arrangement and the existing PCB's datasheet properties. It assigns a label even to the individual J4.1 pin. [The binding check](bind.rs) verifies that exact singleton and label location before marking it unconnected. It derives the J16 ID from the compiler's `j_feedback` instance. Only the J16 footprint path changes in the PCB. Reversing that replacement must reconstruct every byte of U546.

Both KiCad exports use the same directory. Their XML matches after excluding the export time and first title comment and updating the J16 instance ID. This includes the no-connect, all component fields and the complete pin list. The independent compiler comparison runs again against the rendered XML.

## U561 · Verify the review board

Nine KiCad DRC runs with schematic parity pass. Three use the stable profile and four inherited ignores, three use the expanded development profile and three also refill zones. No copper, drill or manufacturing export is required to keep the review copy. The [PCB and schematic hashes](trial.sha256) bind this layout and the sheet rendered from corrected source. The PCB SHA-256 is `e9875429f8a6d2eb3fc9143f3aef6f16053d9ba0a726d698dcd44c886a00345e`. Neither the proposed bias network nor the 390 pF filter trial is included.

## U568–U570 · Correct both U22 attributes

The original controller changed U22 to 74HC30PW,118 but retained a Texas Instruments manufacturer and datasheet. [Nexperia](https://www.nexperia.com/product/74HC30PW) identifies the device, and [its data sheet](https://assets.nexperia.com/documents/data-sheet/74HC_HCT30.pdf#page=1) specifies the 14-lead TSSOP package. JLC C546857 remains the reviewed code.

The [second source change](maker.patch) fixes both inherited fields. The first output and build directories are moved clear before recompilation. Both receipts must agree with their own source hashes, tool versions, exporter and actual outputs. [The second result](maker.sha256) has exactly two changed component attributes across all 345 resolved instances. The normalized netlist and CSV match the first build byte for byte. The on-board U22 datasheet property stays empty as on U546. The corrected link resides in the source export.

## U571–U573 · Account for every ERC finding

The first ERC pass reported 345 missing symbol-library references and 28 isolated labels. A [project-local library](library.py) makes the 345 embedded definitions available to KiCad. It is generated from the same sheet and is not an independent check of pin types. The renderer uses passive pins throughout.

| KiCad 10.0.4 ERC condition | Errors | Warnings | Ignored checks |
|---|---:|---:|---:|
| Embedded symbols, no Ctl library | 0 | 373 | 4 |
| Ctl library present | 0 | 28 | 4 |
| Ctl library present, all rules enabled | 0 | 56 | 0 |

The [ERC replay](erc.sh) requires the original [28 names and IDs](singletons.tsv) in each pass. All-rule ERC reports an isolated pin and a single-use global label on each one. The [12 analog](../openanalog/README.md) and [16 digital](../opendigital/README.md) reviews keep those warnings visible. No rule was disabled and no extra no-connect was added to silence a warning.

The [U3 timing study](../railsense/README.md) also checks seven parts against the compiled data. Its passive alternatives and the [precision redesign](../railwindow/README.md) are simulations only. The [fixture verification](../fixturemap/README.md) rechecks physical clearances and USB identity on the original board and this copy.

## Replay

Start from the integration checkout with the pinned KiCad executables, Rust, uv and Python 3.12. Set `RFQ03_BIAS_REVIEW` to a new absolute directory before the controller replay to retain the U546 input. For an existing dedicated cache that contains Atopile 0.2.69 and dependencies, set `UV_CACHE_DIR` to that directory. Keep the new output separate from both the checkout and cache.

```sh
export UV_PYTHON=/absolute/path/to/python3.12
export UV_CACHE_DIR=/absolute/path/to/atopile-cache
sh docs/rfq03/sourceboard/check.sh "$TEMPER_ROOT" "$RFQ03_BIAS_REVIEW" "$NEW_REVIEW"
```

Omit the third argument for a disposable replay. The cache is copied before use. If populating an empty cache separately, the package-only command `uv tool run --from atopile==0.2.69 python -IB -c 'from importlib.metadata import version; print(version("atopile"))'` retrieves dependencies and checks package metadata without invoking the Atopile CLI. Perform that step in an empty directory. The compiler replay itself uses offline resolution.
