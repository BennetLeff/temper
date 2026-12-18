# Matched controller review copies · U604–U605

**Keep J4 disconnected. The original RFQ remains on hold.** The [review notes](REVIEW.md) describe the two KiCad projects and the missing safety evidence. The [runner](check.sh) creates them outside the owner worktrees. Its input is a verified [U546 board](../biasroute/README.md), retained from the controller replay. This additional step requires the dedicated [Atopile cache, Python 3.12 and telemetry guard](../sourceboard/README.md), both pinned KiCad versions, the KiCad 10 models, OpenCascade, Rust and ngspice. Remain offline for compilation.

1. Start the [extended controller replay](../LOCAL.md) with `RFQ03_BIAS_REVIEW` set to a new absolute directory. That directory is the **input** to the following step. The earlier U531 output has different copper.
2. From the integration checkout run the commands below with a different destination outside the source trees. Omit the last argument for a temporary verification.
3. Read `REVIEW.md` in the resulting directory before opening the projects. Work on a copy to preserve the comparison. No manufacturing exports are retained.

```sh
export UV_PYTHON=/absolute/path/to/python3.12
export UV_CACHE_DIR=/absolute/path/to/dedicated-atopile-cache
sh docs/rfq03/reviewpair/check.sh "$TEMPER_ROOT" "$RFQ03_BIAS_REVIEW" "$NEW_REVIEW"
python3 -IB docs/rfq03/reviewpair/verify.py "$NEW_REVIEW/compiled" "$NEW_REVIEW/shifted"
```

Both [source builds](../sourceboard/README.md) run before the [diode changes](../tailmove/README.md). The [mechanical tests](../j3posts/README.md) re-export each board and compare the same two section planes. The [directory check](verify.py) validates the two PCB hashes and the exact [47 common files](common.sha256), including the shared symbol and footprint libraries. It rejects swapped variants, a changed sheet, project or symbol library, an unexpected plot, a missing footprint table and a linked replacement. It also checks the installed copies after retention. These tests run separately from the 97-suite batch.
