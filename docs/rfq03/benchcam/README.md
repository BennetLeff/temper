# Bench 1 fabrication and assembly review · U859–U864

20 December 2026 · **Hold purchase and power.** The stage15b PCB selected in the original checkout’s `hardware/CURRENT.tsv` remains SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94` across 69 pinned inputs. Keep it disconnected from R8-VIA. Stage15b J4.1 is a 15 V supply where the controller expects logic. The [identity table](HOLD.md) separates it from the 290 × 190 mm Bench 1 PCB at 8bc81c432, SHA-256 `e1096a6371bdfbc2eec64a367dad9796b9e3469f42f9ab0b9ce8e3aa52119780`. The product cutout and the controller RFQ are unchanged.

[Review package](Temper-Bench1-Order-Review.zip) · [SHA-256](package.sha256) · [Source study](../benchio/Temper-Bench1-IO-Study.zip) · [Pin and probe locator](Connectors.svg) · [Fixture acceptance](Bench.md)

## What is ready and what remains

The ZIP contains the bare-board Gerbers and split drills in **Bench1-Bare-HOLD.zip**, a separate assembly folder, inspection tables and a manifest. The outer ZIP is for human review. Copper, placements, vias, supplies, connectors, circuit and legends are frozen. The locator replaces the optional silk edits in this review. Only the assembly stencil omits the two C208 apertures.

| Decision | Evidence and next action |
| --- | --- |
| PS2 remains on hold | The Mean Well inquiry has been sent. Require written agreement on the feature 5.5 mm from AC/L, hole, land, electrical status and clearance. Any required bond or incompatible mechanical detail reopens the design. |
| Bare fabrication needs an exception | Send [the proposed stack and tolerances](Fabrication.md) with the inner ZIP only after permission. Obtain written acceptance of the 0.240 mm J11 rings against the published 0.254 mm figure, connector hole limits, 2 oz outer and inner copper, finished thickness at studs, mask and via fill. Review returned CAM and all deviations. Switch processes or reopen the layout if the geometry is declined. |
| Assembly configuration fixed | Fit U88, U89 and 0 Ω R204. Leave C208 empty. TP55 is parallel. Do not bridge U88. The [assembly note](Assembly.md) separates 461 SMT, eight through-hole reflow terminals, 38 other through-hole parts, one cartridge, two additional clips and two external contactors. |
| Assembler confirmation open | Reconcile [20 custom-footprint references](Land-review.md), including Good-Ark D3/D17 and RV1 forming, and check the remaining parts against feeder drawings, orientation, stencil and stock. The [catalog screen](Catalog.tsv) rejects two same-code maker conflicts. Exact placement-library assignments require a returned preview. |
| Procurement requires separate approval | Recheck [distributor counts](../benchio/stock.tsv) and reserve only after approval. The latest dated screen here shows 15 PS2, 11 PS1 and 103 TI buffers at the respective distributors. Eleven buffers per PCB make nine nominal sets before attrition. No stock has been locked. U21 belongs to the controller. |
| Power remains a separate decision | [Fixture evidence](Bench.md) addresses reversal, interruption, restart, visibility, mechanical support, energy isolation and actual thermal and switching measurements. No new firmware or supervisor simulation is an order condition. |

## Drawn copper at the bottlenecks

[Fourteen measurements](sections.tsv) come directly from the four exported X2 files after unpacking the inner ZIP. The coordinates are in mm, X right and Y down. Use them for comparison with supplier CAM. They describe the artwork before etching, registration and plating tolerances.

| Net and layer | Drawn section | Interpretation |
| --- | --- | --- |
| HV_RET In1 | **0.635532 mm** from (77.688031, 34.350500) to (77.666442, 34.985665) | Local shortest separation across the upper strip. Lower strip at the first X measures 2.911580 mm. |
| HV_RET In1 at X78 | 0.646503 and 2.900977 mm | The [0.075 mm grid](../benchproof/new-0.075.tsv) gave 0.675 and 2.850 mm. Its modeled current split belongs to that mesh. |
| BUS_P In2 | **0.626719 mm** from (80.550011, 33.090083) to (81.034472, 33.487669) | Oblique strip. The separate upper passage at X78 measures 1.849500 mm. These are different cuts. |
| L_FILT B.Cu and N_FILT F.Cu | Both 2.639000 mm from Y14.3055 to Y16.9445 at X120, 123, 131 and 135 | Local vertical sections. The earlier 2.40 mm [neutral result](../benchproof/widths.txt) used a square path probe. |

[sections.rs](sections.rs) parses positive straight-edged regions for these four nets. It measures clipped pairs of opposing edges in two local windows by segment projection and checks which side is filled. It samples vertical cuts separately. This does not solve a complete network cut, current sharing, return inductance or heat flow. No claim about all load current crossing these sections follows from their widths.

## Replay

Run in this folder with the original Temper checkout above the worktree, or set TEMPER_ROOT to that checkout. Use KiCad 10.0.4 with its Python and library tables, Rust 2021 with Option::is_none_or, Bash, Python 3, jq, Info-ZIP and shasum. KICAD_PYTHON and KICAD_TABLES override the macOS defaults. The full build needs the [parent dependencies](../benchio/README.md#replay), including SuiteSparse and the offline Atopile 0.2.69 cache. Supply a new output directory as a second argument to retain the intermediate evidence.

```sh
bash check.sh --archive
bash check.sh --rebuild
```

- Both paths verify the baseline, input and source hashes, saved native DRC hashes, library setup, original PCB before and after export, and exact ZIP and locator reproduction. Rebuild first regenerates the parent study and compares the manufacturer index with the resolved Atopile source. The manufacturing export always reads the pinned study. The supplied archive and full source replay produced identical packages.
- The checks compare the 1,502 on-board schematic pins to KiCad, separate the 12 external pins, check selected connector and shutdown assignments, compare native placement files, inspect 1,287 plated and 20 unplated features including slot endpoints, count mask contacts and compare all 1,392 stencil flashes with the fitted pad centres. The four copper layers, two masks, two legends, outline, drill overlay and stencil also opened in gerbv for visual inspection.
- Negative controls save and reload a disposable PCB with U88.6 moved to V3V3, displace the PS2 NPTH in a drill copy, omit U88 from a placement copy and narrow the In1 flat in a Gerber copy by 0.100 mm. The first three must fail for their specific reasons. The last must change the X78 upper measurement to 0.546503 mm. No source study is written.
- The [parent ERC result](../benchio/README.md#checks-and-procurement) has 0 errors and 81 warnings. The three saved DRC reports repeat the same design and configuration. This export did not run new DRC. The independent review reported 25 off-centre track-to-via warnings when enabling five ignored categories. No settings were relaxed. File agreement and the parent's in-memory mutation count cannot validate manufacturer pinouts, contact safety or physical performance.
