# Controller placement changes · U338–U339

**The original placement list would be stale for twelve components on the combined trial.** The [change list](changes.tsv) contains only differences for review. Keep the original RFQ, which still matches its own placement file, unchanged.

## Reproduce the original convention

The [reader](read.sh) verifies the original R8-VIA board and reviewed files, the [owner's placement code and part data](owner.sha256), and both trial boards. It runs KiCad position export on three temporary copies. It extracts only the existing pad-centre and rotation calculations from the pinned owner code. No fabrication command runs. The original calculation reproduces every byte of the 343-row REVIEW-cpl.csv. Both position and calculated placement exports are identical between U325 and U337.

All 343 reference, value and package identities remain. The [cross-check](compare.rs) finds 41 half-turn and 23 three-quarter-turn adjustments relative to native rotation. Eleven through-hole centres and U4 differ from native origins by more than 0.0005 mm on at least one axis. For example U4 shifts −0.620 mm in exported Y. A raw position export would lose these conventions. The [BOM comparison](../fieldcheck/README.md) remains a separate requirement.

## Inspect the changes

The table uses KiCad position export axes, with positive Y up, and native shifts in nm. The angles use the owner's placement convention. C42–C45 and D2–D5 move to the back. J3, J12, R96 and R97 move on the same face. The other 331 rows remain identical. The [test](check.sh) also substitutes a stale J3 centre, the wrong face for C42 and a half-turn error for D3. All three must fail independently of the file hashes.

Review actual underside orientation, D2–D5 polarity, assembly sequence and connector alignment with the assembler before adoption. Matching the existing algorithm cannot establish how a supplier imports bottom-side rotations. No order file was updated.
