# KiCad warning review · 15 December 2026 UTC

The current manifest `hardware/CURRENT.tsv` at the original Temper root selects native-21 **stage15b**, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. Both identity checks verified 69 files. Archived **s57** is a different power board. **Neither is in RFQ 03.** The three quoted units passed fresh full DRC and schematic parity. Keep the selected board, ordering files and [J4 pairing hold](../interface/README.md) unchanged.

## What needs fixing

| Input | Findings on the input | Result on the separate trial |
|---|---|---|
| Stage15b | 11 dangling tracks, two silk edge conflicts and two silk overlaps. | Removing the 11 exposed one more end. The [12-segment and artwork trial](stage15b-study.patch) with the U26 mapping passed [three full KiCad 10.0.4 runs](reports/stage15b-study-1.json). All reported zero errors, warnings, opens and parity issues. |
| Archived s57 | The [desktop report](s57-refilled-all.rpt) shows 404 warnings. The [uncapped inventory](s57-warnings.tsv) identifies 539 silkscreen conflicts. | The [label-only board](reports/s57-legend.json) and [combined trial](reports/s57-combined-1.json) passed full KiCad 10.0.4 DRC and parity with zero findings. |
| R8-VIA, UI-K3, A1-Q1 | Zero errors, warnings, exclusions, opens or parity findings in 18 full checks. | No board change. The supplier still needs to resolve 27 separate assembly flags. |

### Selected stage15b

The historical manifest had 199 library warnings. With project files, pinned footprints and seeded KiCad tables present, the three October 10.0.4 reports and six fresh targeted checks agree on exactly 15 warnings by rule and object UUID. None is a library warning. The scoped checks used 10.99.0, three with the existing library table and three with the [U26 lookup](u26.patch). See [the original warning set](reports/stage15b-scoped.json).

- The [11 track segments](stage15b-stubs.txt) are on eight nets. Removing them in a disposable board left zero opens on both the saved fill and a fresh fill. It exposed [another 0.2828 mm segment](reports/stage15b-trimmed-scoped.json) on v15_ls, B.Cu, from (82.22, 42.45) to (82.42, 42.65) mm. The trial removes that segment too and retains the via at (82.22, 41.85) mm. All 52 zone-layer geometries matched after refill. Zero opens alone cannot validate current paths or protection behavior.
- The PS1 and PS2 outlines crossed the board edge by 0.05 mm at their stroke centers. The trial moves the short silk lines inward by 0.50 mm in both instances and a private copy of their common footprint. It moves Q2 clear of a printed rectangle and C152 clear of the board title. No components move.
- The [diagnostic replay](stage15b.sh) checks the original, table-only, 11-segment and final trials three times each. It enables just the historical warning classes plus related via, footprint and silk checks. The [full replay](power.sh) uses the original project severities. The three stored reports match after removing only the run timestamp. The local trial is a diff against the hash above. If adopted, apply the changes in the owning layout and footprint sources, regenerate and review the new revision before changing the pinned snapshot.

### Archived s57

| KiCad rule | Desktop 10.0.4 | Pairwise 10.99.0 | What it affects |
|---|---:|---:|---|
| silk_over_copper | 199 capped | 294 | Printed labels over mask openings. The fabricator can clip the ink. |
| silk_overlap | 199 capped | 239 | Label against another label or graphic. 44 pairs are label against label. |
| silk_edge_clearance | 6 | 6 | J1, PS2, R4, RV1, H9 and R19. |
| **Distinct reported pairs** | **404** | **539** | **226 unique reference labels** in the expanded set. |

The desktop had refill enabled and reported zero errors and zero unconnected pads. Standalone PCB Editor did not run parity. A [fresh headless full check](reports/s57-original-dev.json) on the saved board matched all three archived development runs by rule and unordered UUID pair. It found zero errors, opens and parity issues. The two tool versions reached the same caps with different subsets. They shared 333 pairs, so together they identify 475. The grouped checks added 64 more.

The [inventory script](inventory.sh) divides all 446 references into five groups and tests each of the ten two-group combinations. It changes only the silk layer of out-of-group references to the corresponding fabrication layer, leaving all other obstacles in place. Every label appears four times and every label pair occurs together. The separate diagnostic enables only the three silk checks. [Three different group assignments](s57-groups.txt) produced the same 539 unordered object pairs. Every per-rule count remained below 199. This is a native geometry diagnostic. It does not measure print registration or legibility.

The [warning table](s57-warnings.tsv) has one row per rule and object pair. The first 404 follow desktop report order. A blank desktop row identifies one of the extra 135. The pilot column records the earlier development-tool set. Coordinates are KiCad object anchors in mm. The versions report opposite top corners of the same rotated U4 rectangle in the U32 collision. The [matcher](warnings.jq) accounts for that one difference. Each row includes the proposed position and layer of every affected reference.

The pilot R5 correction leaves 166 affected labels on front silk and 21 on back silk. It moves 39 affected labels to F.Fab. Four edge labels stay printed farther inboard, and H9 and R19 move to the fabrication drawing. Across the entire board, 334 labels are on front silk, 47 on back silk and 65 on F.Fab. All 59 test points keep labels. Check small-label association and the 52 crowded part IDs moved to the drawing before accepting the change.

The [16-file comparison](s57-plots.txt) regenerated the label-only outputs against the archived ZIP, ignoring timestamps. Only the two silkscreens differed. The combined trial also changes bottom copper via the [2.00 mm R130 route](../routing/README.md) and uses the local U26 mapping. The plot comparison applies only to the label-only trial. All 48 zone-layer geometries matched on each s57 trial. No order files were replaced.

### Quoted jobs and earlier warnings

Each quoted unit ran three times as saved and three times after independent KiCad unfill and refill. KiCad 10.0.4 reported no findings in any category with all severities included. The [native comparison](results.txt) verified 19 zone layers by polygon XOR. The controller round-tripped byte for byte. UI and tab serialization changed, with identical filled polygons and zero opens. Three controller fiducials differ only by board-only and placement-export flags. Each project already ignored five checks. The [validator](report.sh) rejects additional ignores or missing severity groups. It also rejects eight deliberately altered reports.

The older C53's 27 DRC warnings were 11 width, one dangling, three sliver, two library and ten silk edge findings. The 144 and 108 panel warnings were drill pairs on two earlier mixed-panel designs. RFQ 03 uses separate unit boards. Its **27 assembly edge flags** are 24 controller, two UI and one sensor tab. These screen nominal body drawings against a 2.5 mm handling margin. They still require a supplier panel and tooling decision, especially around J13, J4, J7 and J9. Earlier ERC findings and electrical, thermal and mechanical qualification are outside this DRC review.

## Reproduction

The [source hashes](inputs.sha256) and [stage15b hashes](stage15b.sha256) bind the original worktrees, including board, schematic, project, rule file and libraries. U26 uses a local copy already present on both power boards. The project table lacked its nickname. The library-only trial resolved all 351 stage15b and 374 s57 named footprints, and detected a deliberate 0.100 mm pad-width change. The 47 and 72 board-only items respectively have unqualified IDs.

| Disposable design | PCB SHA-256 |
|---|---|
| Stage15b study with local U26 | `736ebc49e1ecaf15918fd1531eec3325682eeed7b086842d1c2e4759478d6ee4` |
| Archived s57 | `609c901d49151b26596b3a9f9eb6ba9d0b2f416e20076969d5b949a664dcac19` |
| s57 labels only | `ab03213d1cde2a02e702e24706eb9a478e9955b88c094d3fa0b7b44fd11ab16f` |
| s57 labels, R130 and local U26 | `4817438a8767e86a701c48b038752613d9c94e11099f55f5dbb2beb714d8608b` |

Run in the integration checkout on the Mac. Use KiCad 10.0.4, KiCad's Python, jq, standard shell tools and the 10.0 library tables. The two diagnostic scripts also require the headless 10.99.0 CLI from kicode-pcb and kicode-sch 10.99.0.dev20261106 with both board and schematic support. The stage15b comparison reads the October review under the original root's output directory.

```sh
root=/Users/bennet/Desktop/temper
cd docs/rfq03/native
sh report.sh
sh check.sh "$root"
sh power.sh "$root"
sh power.sh "$root" --fresh
sh inventory.sh "$root" "$KICAD_DEV_CLI"
sh stage15b.sh "$root" "$KICAD_DEV_CLI"
```

The Mac CLI aborted in windowing code on some direct refill and marker paths. The full replay uses a separate native refill, then checks fresh copies with `--all-track-errors --schematic-parity --severity-all`. The default power replay reconstructs the variants and checks the saved reports. With `--fresh` it also runs full DRC once for the previously triplicated label-only fix and three times each for the two new trials. A successful run counts only when the report exists, its settings match, and the tool confirms parity ran.
