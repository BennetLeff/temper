# Historical s57 copper and F1 · 14 December 2026

| Scope | PCB SHA-256 |
|---|---|
| Current native-21 stage15b, `hardware/CURRENT.tsv`, identity check only | `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94` |
| Historical s57 archive, `board-of-record-s57/SHA256SUMS`, evaluated here | `609c901d49151b26596b3a9f9eb6ba9d0b2f416e20076969d5b949a664dcac19` |
| Original copper extraction and neck records, earlier s57 silk | `25596d8eff460eabab3c538c83daea0d88eb1135fd7ae1519d8cc30a4f32421a` |

**Keep S33 open.** The standard s57 order BOM excludes BR1, RV1 and F1. Their presence among 374 placement rows gives no protection credit. The 371 BOM references include F2 (3403.0279.23) and Q2/Q3/Q5/Q6. The matrix fallback to KLDR025 is historical. The package’s `BRING-UP.md` keeps energy tests on hold and treats CCMR020 as conditional. Neither row describes a fitted F1.

## What changed in the evidence

The fresh KiCad 10.0.4 extraction from the archived board matches the original decompressed export byte for byte after accounting for the two explicit PCB digests. That comparison includes all 9,017 copper primitives and the outline. Replaying the original hole-terminal calculation on the fresh geometry also matches all nine path records. No refill or DRC was performed.

- The C59 README warning that the matrix still uses the buffered 1,698 A²s neck is stale. The pinned decision script reproduces its JSON and uses 0.637 × 1,710 rounded to **1,089.3 A²s**. The buffered value remains a regression control.
- The governing single-layer paths run from BR1.1 to Q2.2 and Q5.2 on In2.Cu. The original 14 bisections over 0–10 mm radius yield diameter steps of 20/16,384 mm. A displayed 2.052 mm identifies a unique tested lower step of 2.052001953125 mm. With the nominal 0.061 mm layer and the project’s 105 °C Onderdonk calculation this reproduces **1,089.9 A²s**. Decision 88’s 1,108 A²s prose overstates the segment result by 18.1 A²s. Neither discrepancy flips these G4 results.
- The calculation assumes filled soldered terminals, uniform cross-section and adiabatic heating. It provides no measured failure sequence, clearing waveform, temperature distribution or confirmation of manufactured copper dimensions.

| Historical comparison | Total clearing input | Direct nominal copper ratio | Copper gate G4 only |
|---|---:|---:|---|
| KLDR025 | 1,710 A²s | 0.6374 | Fail |
| CCMR020 | 918 A²s | 1.1873 | Pass |

Because the model scales as area squared, the latter reaches equality at **91.78% of nominal area**. Simultaneous 5% reductions in width and thickness produce a 0.9670 ratio. This is a sensitivity example, with no assumed production tolerance or failure probability. The separate 15 A carrying gate G2 fails under the project model (13.5 A at 50 °C and 12.75 A at 61 °C). The archived 55.8–138.9 A²s estimate for melting spans G5’s 134 A²s threshold, twice the 67 A²s F2 clearing estimate. Selectivity remains unresolved.

**Update U55–U56.** The [F2 source audit](../coordination/README.md) traced 67 A²s to another fuse. Keep 134 A²s only for historical replay. Require clearing data for the exact downstream part.

## Two missing single-layer paths

The hole-terminal minimum covers seven paths. It skips Q3.3 → R5.1 and R5.4 → BR1.4. Rust independently counted unique via centres on the matching nets against the exported R5 rectangles and replayed both historical proximity models, using their 20 µm plating assumption.

| Endpoint | Within 6 mm of pad, uniform 0.30 mm drill | Within 6 mm of centre, design drills | Centre model omitting one largest contributor |
|---|---:|---:|---:|
| R5.1 | 13 vias, 4,752.5 A²s | 12 vias, 4,049.4 A²s | 3,402.6 A²s |
| R5.4 | 6 vias, 1,012.4 A²s | 6 vias, 2,341.5 A²s | 1,581.8 A²s |

R5.1’s extra via at (40.9, 4.0) mm is 6.46 mm from the centre yet within 6 mm of the pad. At R5.4 the centre model uses five 0.50 mm drills and one 0.30 mm drill. The estimates depend on the contributing set and current sharing in proportion to barrel area. Proximity cannot establish either. The final column is a sensitivity test only. No complete path or assembly qualification follows.

## Replay

Run `sh docs/rfq03/clearing/check.sh /Users/bennet/Desktop/temper` from the integration checkout. [Pinned inputs](inputs.sha256) are relative to the ps-unified power stage. The script checks both hardware identities, uses KiCad and Shapely 2.2.0 from the local environments, runs the archived programs in temporary directories, then checks [the results](result.txt) and twelve deliberately altered records. Use `TEMPER_PCBNEW_PYTHON` and `TEMPER_SHAPELY_PYTHON` for equivalent local interpreter paths. All component figures are inherited project assumptions. No external part verification, sourcing or physical tests are implied.
