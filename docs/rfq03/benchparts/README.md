# Bench 1 · split-rail and assembly review · U883–U888

**Follow-up** · [U889–U894](../benchsource/README.md) evaluates Q1 placement, the proposed U71 omission and active split fault. The U888 archive remains unchanged.

**21 December 2026 · HOLD all purchases and submissions, including PS2.** This is a local candidate for the 290 × 190 mm Bench 1 board. [Read the restrictions](HOLD.md) before opening the [internal packet](Temper-Bench1-Parts-HOLD.zip). The supplier preview and mechanical checks have not taken place. No authorization for manufacture, connection or power.

## Decision

Keep the copper frozen pending Mean Well’s fifth-feature answer. Use **16SVPK220M** for the next review. The proposed 100 µF part uses the same case but falls below the project’s 45° phase target in 22/128 modeled cases. The 220 µF, 16 V part retains 51.62° minimum in that model. [Engineering.md](Engineering.md) explains the 1,152 periodic cases, 15 refined checks and the unresolved active open-shunt fault. Keep the four MIC5233 regulators pending thermal and startup qualification. Evaluate an outward J1 with an unpowered sample first. A rotated body exchanges terminal positions. Do not change the harness or rely on the 25 A fuse to enforce a 15 A limit.

| Candidate change from U876 | Selected MPN | JLC | Seen / five-board minimum | Check before acceptance |
|---|---|---|---:|---|
| C126–C129 | 16SVPK220M | C542293 | 2649 / 20 | Split faults, temperature and polarity |
| C12, C13, C19, C20 | CC1206JKNPOCBN102 | C113872 | 76031 / 20 | Repetitive snubber pulse and heat |
| R175, R182, R187 | AC2010FK-073K3L | C230632 | 34 / 15 | Field stress and derating |

These three MPNs are proposed changes to the internal BOM. The supplier has no substitution authority. The [new Atopile patch](parts.patch) follows [the U876 regulator change](../benchfull/ldo.patch) in a temporary extraction of U858. All 511 resolved records agree except the intended eleven references. Atopile reuses a library label for the four snubbers and two CT capacitors in default.net. The resolved attributes, inventory and BOM retain **C42 and C43 at 100 nF, GRM31C5C1H104JA01L, C97946**. The rebuild checks those explicitly, normalizes only the three changed library part names for whole-file comparison and separately compares the raw nets section byte for byte.

## Sourcing and placement

[Full-BOM.csv](assembly/Full-BOM.csv) and [Full-CPL.csv](assembly/Full-CPL.csv) cover one complete 461-placement assembly across 89 lines. [Supply.tsv](assembly/Supply.tsv) uses 77 daily entries and nine live JLC reads on 21 December. The [Mouser snapshot](evidence/Mouser.tsv) is from 20 December UTC. On paper 81 lines cover the minimum for five boards. The other [eight lines](assembly/Sourcing-8.csv) affect 25 placements per board, including three without verified JLC codes. All counts exclude attrition and allocation. No partial build.

| Open group | Evidence and next decision |
|---|---|
| U71 | [TI AMC3311DWER](https://www.ti.com/product/AMC3311/part-details/AMC3311DWER) shows out of stock. TI lists AMC3311DWER.A as identical. JLC C22441843 and Mouser show zero. Require traceable allocation for at least five. Do not rely on older [DigiKey results](https://www.digikey.com/en/products/detail/texas-instruments/AMC3311DWER/22106890) or substitute Q1 without the [separate placement review](../benchsource/README.md) and approval. |
| T1 | Confirm [Coilcraft CST3015-100ED](https://www.coilcraft.com/en-us/products/transformers/power-transformers/current-sensing/cst3015/cst3015-100e/) 1:100, packing and quantity. Reject the 1:200 listing C50132500. Check the body center at (135, −110) mm in CPL coordinates, 1.10 mm from the pad-box midpoint. |
| U41/U42 | Mouser 919-R24C2T25/R-R showed 848. Require RECOM R24C2T25/R-R, not the unverified maker on C9900245652 or the other suffix on C22466894. |
| U1/U2 | Mouser 595-UCC21550BDWKR showed 114. Keep the DWK package. |
| D6–D9, R83/R101/R116, eleven buffers, U36 | Each has a JLC code and an exact Mouser lead. Confirm replenishment or accepted sourcing with quantity and attrition at release. |

[Review.svg](assembly/Review.svg) shows the 22 previously flagged placements from above, with orange PCB pad 1 and a cross at each CPL origin. Each panel has its own scale. [Fit.tsv](assembly/Fit.tsv) checks 11 revised two-pad placements against [library centers](evidence/Pads.tsv). Offsets are 0.130 mm for the polymer capacitors, 0.118 mm for the snubbers and 0.0785 mm for the resistors. R5 has a separate four-pad warning. Ten more rows have no new fit. All 22 stay on the [manual checklist](assembly/Manual.tsv) for the actual supplier preview, alongside the [complete placement list](assembly/Placement-review.tsv). No supplier upload occurred.

## Provenance and replay

| Identity | SHA-256 |
|---|---|
| Selected stage15b, 69 pinned inputs, keep J4.1 15 V disconnected from R8-VIA logic | 9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94 |
| Separate U858 Bench 1 PCB | e1096a6371bdfbc2eec64a367dad9796b9e3469f42f9ab0b9ce8e3aa52119780 |
| U876 input archive | 43b005d8da6c20c96c3ad43109ed5ab6a8cbfec8c2cba293f54ac818d5b37676 |
| Unchanged bare archive | 40c160b05d8bbdf8ddf2cd31258e8a11ddca73734e16f9ab1a9566b1ce30a652 |
| U888 internal archive | 3c09d29f842b3f9ce751f0ade47f2bf589f778a3843ae4838e17bc10f266c723 |

Run from this directory with Bash, rustc, zip, unzip and shasum. Set TEMPER_ROOT to the original checkout when outside the nested worktree.

- `bash check.sh --tables` verifies [input hashes](inputs.sha256), reconstructs the tables, drawing and archive, checks all saved simulation rows and rejects ten changes to real file copies.
- `bash check.sh --archive` adds [U882](../ratings/README.md) and upstream checks, including saved KiCad reports. No fresh DRC is implied. The bare archive, drills, top paste, pad map and full CPL are byte-identical to U876.
- `bash check.sh --rebuild` adds the offline [Atopile build](../benchio/compile.sh) using a populated uv cache, jq, patch and the producer checkout. Set UV_CACHE_DIR to that cache if it is not the default.
- `bash check.sh --spice` repeats the periodic grid and extrema independently of the source rebuild. It requires ngspice 45.2 and the [pinned local models](evidence/models.sha256) under the ps-integrate power-stage-120v validation-results/01-switching-parasitics/round17/delegation/out-D33 directory. The models are not redistributed. [response.rs](response.rs) implements the independent D33 small-signal screen and [rail.rs](rail.rs) generates the periodic decks. Compare [periodic.tsv](evidence/periodic.tsv) and [refine.tsv](evidence/refine.tsv) at the recorded precision.

The [earlier inlet review](../ratings/Inlet.md) and [regulator analysis](../benchfull/Electrical.md) remain open. This work leaves firmware, the contactor fixture, the selected baseline and all prior archives unchanged.
