# Bench 1 · full assembly correction · U871–U876

**Read the [subsequent component review](../ratings/README.md) before considering this package.** J1, protection coordination and the split-supply fault remain open. The archive below is unchanged and stays on hold.

21 December 2026 · The original checkout's hardware/CURRENT.tsv selects native-21 stage15b at SHA-256 **9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94** across 69 pinned inputs. Keep it disconnected from R8-VIA. Stage15b J4.1 supplies 15 V at a logic input. The separate rectangular U858 Bench 1 board is **e1096a6371bdfbc2eec64a367dad9796b9e3469f42f9ab0b9ce8e3aa52119780**. Neither board was edited.

**HOLD all submissions and purchases, including a PS2 sample.** [Temper-Bench1-Full-HOLD.zip](Temper-Bench1-Full-HOLD.zip) is the U876 input to the [U888 assembly candidate](../benchparts/README.md), SHA-256 43b005d8da6c20c96c3ad43109ed5ab6a8cbfec8c2cba293f54ac818d5b37676. Read [HOLD.md](HOLD.md) first. Withdraw the U859–U870 assembly packages and every 425-part subset. Never assemble from the old CAD value, BOM, CPL, PDF or subset stencil. Historical exports remain immutable to make comparisons reproducible.

| Decision | Result |
| --- | --- |
| U871 · Replace the four incompatible regulators | [Electrical check](Electrical.md) and [Atopile overlay](ldo.patch) select MIC5233-5.0YM5-TR C219988 at U3/U37/U38/U39. Source rebuild kept the netlist byte-identical. Validate stability, threshold transitions and U3 junction margin. |
| U872 · Correct the complete placement set | [Full-BOM.csv](assembly/Full-BOM.csv) and [Full-CPL.csv](assembly/Full-CPL.csv) cover 89 lines and 461 references. Check [every placement](assembly/Placement-review.tsv) in the supplier preview after final library selection. |
| U873 · Retain all missing parts | [Sourcing-11.csv](assembly/Sourcing-11.csv) identifies the 36 affected placements. [Stock](evidence/stock.tsv) and [demand](assembly/Supply.tsv) tie five-board minimums to one Dec 21 lookup. Six coded shortages and five unassigned lines. Do not start an incomplete job. |
| U874 · Preserve the unit artwork | [Bare ZIP](Bench1-Bare-HOLD.zip) is unchanged. Request removable rails, tooling, fiducials and panel review. Use a qualified assembler for preheated THT and through-hole reflow with separate process controls. No assembler has accepted this work. |
| U875 · Preserve the companion quotation | [Exact controller, UI and tab order files](companion/Temper-RFQ03-QUOTE-ONLY.zip) with their original manifest. [Ports](Ports.tsv) checks the contact map. Controller U21, clearances, supplies, field box and thermal assembly remain open. |
| U876 · Test the firmware assumptions | [System handoff](System.md) and [host trials](firmware/verify.c) reproduce missing 5% pan evidence and distinguish ordinary and fault stops. The target remains unchanged and unqualified. |

## Placement evidence

The [library extract](library.tsv) retains numbered pad centers in mm, viewed from above with positive Y down. It uses the reviewer's JLC records for the matching original parts and the C219988 SOT-23-5 BL record for the new part. For each matching set, [assembly.rs](assembly.rs) subtracts the frozen origin, rotates library pad centers by the four quarter-turn choices and removes the mean translation only to score the fit. The selected correction is (best angle − KiCad angle) modulo 360. No coordinate translations are applied. Require RMS below 0.33 mm, translation below 0.12 mm and a runner-up at least 0.45 mm worse. These are discrimination tests, not placement tolerances.

- The [preserved reviewer file](evidence/rotation-audit.csv.gz) covers only the historic 425 placements. All 67 proposed changes agree for that old identity set. The new regulators use +270° in place of the former +180°. All eleven restored TI buffers need +180°. The complete CPL has 55 changes of +180° and 23 of +270°. Offsets have already been applied.
- There are 439 scored placements. Keep the original angle provisionally on 21 with no exact numbered model, plus R5 where force/sense numbering differs. Inspect the Kelvin connections, T1 body origin, electrolytic polarity and all newly assigned parts before accepting any preview. The four MICs score 0.03674 mm RMS and 0.00750 mm origin difference. Earlier previews do not qualify this job.
- The snapshot covers 84 assigned SMT codes and four additional candidate checks. C20526 uses the supplier's MMBT3904 gain-range label. There are five intentionally empty code cells. Neither nominal stock nor a search result guarantees allocation. Confirm all setup losses and exact MPNs. No release or order is implied by a complete reference list.

## Replay

Use the original root checkout and [parent prerequisites](../benchcam/README.md#replay). The source path also needs the [offline Atopile environment](../benchio/compile.sh). From this folder run the following commands.

```sh
bash check.sh --archive
bash check.sh --rebuild
bash firmware/check.sh
```

Both assembly modes replay the frozen CAM export and saved native report checks, read the selected board separately, apply the source overlay to a temporary copy, check the stock and pad evidence, reopen the companion manifest, regenerate all tables and compare the packed ZIP byte for byte. Give a new second path to retain scratch output. The rebuild additionally compiles the patched Atopile 0.2.69 source, compares default.net against the original and checks the four changed manufacturer and MPN fields. It does not reroute or rerun native DRC.

Seven independent mutations exercise the old rotation proposal, a buffer anchor, an EN net, the MIC library orientation, regulator shortage, J4 supply and the U88 trip. The separate firmware command requires the original pinned working files or an equivalent directory. It never edits the checkout. The electrical screen, saved native DRC and host tests cannot qualify the physical assembly or authorize power.
