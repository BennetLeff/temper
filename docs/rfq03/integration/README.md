# Power board choice for R8-VIA

15 December 2026 UTC · U65–U68 · Local engineering review

The root `hardware/CURRENT.tsv` selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. Both identity checks passed for all 69 inputs before and after the replay.

**Keep stage15b and R8-VIA disconnected. Carry the s57-based U61 design forward for R8 evaluation.** The currently selected design and RFQ 03 stay unchanged. Neither power board belongs to the quote. This comparison gives no authority to fabricate, connect or energize hardware.

| Power board | J4 pin 1 at the board | Result with R8-VIA |
|---|---|---|
| Selected stage15b and the U62 warning cleanup | PS1 pin 4 supplies 15 V | Incompatible with the GPIO35 feedback input through R124. An open contact also loses the feedback signal. |
| Archived s57 and the rebuilt U61 study | U40 returns BIAS_GOOD through R146 | All 16 contact assignments agree. The controller expects its separate supply on J13. |

The [revision history](../pairing/README.md) explains why simply removing PS1 or finding a matching signal name is insufficient. The intended idle behavior changed when the bias circuit began following PERMIT. The [controller endpoints](../interface/controller.txt) and [power endpoints](../pairing/s57.txt) make the signal path explicit.

## U65 · Repair the rebuild

The [source replay](build.sh) exports the relevant inputs from power producer commit `21be6a71f0bdfcd0c2310209f2662e9b03dd4216` into a temporary directory. Its starting point is the frozen native-21 netlist, resolved components and CSV. The placement script reads a placed board during import. Build that dependency from the committed poses first, require the regenerated placement to match and rebuild from it. This avoids using a leftover producer board. The schematic, symbol library, project, rules and both library tables are checked individually.

The [producer patch](producer.patch) is applied to the temporary sources. The normal producer scripts and the historical order remain untouched.

- The committed label input has 31 extra names. The reviewed R5 positions cover the exact 446 footprints. The writer now accepts back-side text, sets its mirror state explicitly and preserves the fabrication-layer values of the 72 board-only parts. The result has 334 front, 47 back and 65 fabrication-drawing references. No other visible silk fields remain.
- Two interior points in the authored `blw_lr` path implement the [wider R130 trial](../routing/README.md). The U26 project table points to the local library. All 44 footprint files match, including the unused native-20 stock TO-247 definition preserved in the historical package. The board uses the custom D1.8 part.
- A first clean trial produced degenerate scale vectors on C3, C6, C38, C40, L1, RV1 and T1. The model writer held references to KiCad vectors while clearing the model list. Copying all three coordinates of each transform before clearing the list restores the expected model records. This defect appeared during regeneration. The pinned U61 study itself already has correct unit scales.

This is a reviewed replay of the frozen layout. It does not rerun Atopile, the routing search, the complete qualification chain or arbitrary edits to the source circuit. The [local inputs](orders.sha256) still include unpushed R5 files. The historical s57 copper report names the earlier `25596d8e` board. The reference here is the later `609c901d` archive with the board-only provenance fields hidden.

## U66 · Verify the copper and plots

KiCad assigns fresh object IDs, which change write order and can affect how fills are serialized. The [identity checker](identity.rs) compares the newly generated board to an **unfilled** copy of the pinned U61 study. It matches all 5,767 records including multiplicity, allowing only UUID values and top-level order to differ. It keeps schematic paths, fields, pad geometry, drawing order inside each record, tracks, vias, keepouts, layer settings and zone outlines in the comparison. Only after matching does it restore the 13,127 IDs and record order. This step depends on the reference for identity.

The aligned input contains no filled polygons. KiCad regenerates 48 copper zones from empty. The saved board matches the complete U61 SHA-256, including fills, with zero opens. Six adverse cases cover changed routing, net assignment, model scale, silk side, duplicate IDs and supplied fills. The replay validates the six existing full DRC and parity reports for U61 and U62. To run the checker afresh use [the native replay](../native/power.sh) with `--fresh`.

The [plot comparison](plots.sh) regenerates all 16 fabrication outputs. After normalizing creation times, 13 match the archived package. Bottom copper matches an independent board with just the routing patch. Front and back legends match the R5-only board. The mask, paste, three remaining copper layers, outline, drill files, drill maps and job metadata agree with the archive. No order archive is created or replaced.

## U67 · Check the mechanical export

The STEP geometry and placement records through entity 64,521 match. The exporter can reorder presentation styles. OpenCascade independently recovered the same 413 solid bounding boxes at 0.001 mm resolution. That resolution describes the comparison precision.

**Two bodies are still missing from both STEP comparisons.** KiCad could not load the referenced JST VH B2P3 model for power connectors J3 and J11. The project carries a 25 mm height allowance for each. The matching boxes cannot establish connector fit, cable clearance or access. Obtain the correct bodies and check the installed harness before relying on that assembly for mechanical clearance.

## U68 · Rerun the interface checks on the two studied boards

The [pin replay](pins.sh) exports the actual revised boards and their separate schematics. All 1,114 stage15b and 1,141 s57 physical pad records retain their own reference, value, pin, net and position. The original stage15b checker must exit with its explicit conflict code. The s57 checker matches 1,046 power schematic pins and 1,061 controller pins and tests 83 endpoint roles per board. It also replays the archived parts, placement, fault-path and synthetic harness checks. Swapping the board and schematic revisions in either direction fails. Reassigning J4.1 to 15 V on both s57 sources also fails.

**What remains open** includes physical cable verification, [feedback margin](../margin/README.md), [reset history](../history/README.md), [F2 coordination and S33](../coordination/README.md), the missing connector shapes and independent review of any successor revision. The archived power BOM omits BR1, F1 and RV1. No part selection, protection qualification or physical test follows from this software result.

## Exact identities and replay

| Input | SHA-256 |
|---|---|
| R8-VIA | `6dc18e60b5d52bc079b11284bbcb4ebac08c07a96a4a2a672034d10ab7c0edea` |
| Archived s57 | `609c901d49151b26596b3a9f9eb6ba9d0b2f416e20076969d5b949a664dcac19` |
| U61, aligned before fill | `0ac669411515ab04d2e484839e8002132ff0d2325f2c511088f767464a58ab14` |
| U61, regenerated with fills | `4817438a8767e86a701c48b038752613d9c94e11099f55f5dbb2beb714d8608b` |
| U62 stage15b warning study | `736ebc49e1ecaf15918fd1531eec3325682eeed7b086842d1c2e4759478d6ee4` |

Start in the integration checkout with the original Mac worktrees present. The [recorded run](results.txt) used KiCad 10.0.4, Rust, jq, Python with Shapely for placement and Python with OpenCascade for STEP import. The [entry script](check.sh) accepts interpreter overrides through `TEMPER_PCBNEW_PYTHON`, `TEMPER_LAYOUT_PYTHON` and `TEMPER_STEP_PYTHON`.

```sh
sh docs/rfq03/integration/check.sh /Users/bennet/Desktop/temper
```
