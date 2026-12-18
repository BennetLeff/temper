# Verification coverage · 15 December 2026

**Hold manufacture. Keep stage15b and R8 disconnected.** The original root selects native-21 stage15b, SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. Both baseline checks matched all 69 inputs. J4 pin 1 would connect a 15 V supply to a logic input. The power study on s57/U61 uses a different board. Neither power board belongs to RFQ 03.

Open [coverage.html](coverage.html) offline or filter [coverage.tsv](coverage.tsv). The initial view shows all 30 extra warnings. Select **Show all** to search 2,106 records. Try **J4.1**, **fallback box** or **NTC_coil**. The [decision log](../README.md) distinguishes earlier checks from these trials.

## U75 · Recheck the ignored rules

The [18 standard runs](../native/README.md) on three RFQ projects reproduced zero findings on KiCad 10.0.4. All three projects ignore the same five rule types. The full five-rule diagnostic crashed twice in the 10.0.4 macOS command line while recording markers. Those runs produced no usable result. The [separate headless diagnostic](strict.sh) uses the pinned 10.99.0 executable from the prior review. Each project reproduced zero findings with its original configuration in that executable. Promoting only the five ignored rules to warnings produced the following [individual markers](expanded.json), identical for saved and refilled copper after sorting and omitting run time.

| RFQ job | Off-center tracks | Distinct vias | Missing courtyards | Remaining after trial |
|---|---:|---:|---:|---:|
| R8-VIA | 16 | 7 | 0 | 0 |
| UI-K3 | 4 | 2 | 7 | 7 |
| A1-Q1 | 0 | 0 | 3 | 3 |

No errors, exclusions, unconnected items or schematic mismatches were reported in the successful expanded checks. Footprint filters, footprint types and tuning profile geometries added no findings. The **30 DRC markers** and the **30 edge-sensitive reference designators** are separate sets. The latter include 27 nominal flags and three additional references, with two cases for D5.

## U76 · Center the reported ends on disposable copies

[The trial](centers.py) identifies tracks and vias by their KiCad IDs, requires equal nets and moves 11 distinct junctions by 0.006205 to 0.300000 mm. Two short R8 links collapse when both ends coincide. The trial removes those links and repositions endpoints on 18 other segments. It refills all zones, saves and reopens each copy. It checks track identities, layers, widths and endpoints against the intended delta, preserves via positions, sizes, drills, spans and nets, and preserves pad positions, numbers and nets. The [record](centers.json) uses mm for coordinates and offsets, nm for widths and drills. Each affected track maps to the via ID, net, copper layer, endpoint offset, via center, track width, via diameter and drill.

After the changes the 10.99.0 run returned precisely the original courtyard markers. A separate 10.0.4 confirmation on all three refilled trial boards with the via rule enabled and the other four project ignores retained returned zero findings, opens or parity issues. Review copper shape, routing intent, new plots and the manufacturing package in the owning design before adopting anything. The original order archive and boards are intact.

All ten courtyard warnings concern non-plated, unconnected holes excluded from the BOM. The projected distance from the circular rim to the nearest nominal STEP bounding rectangle on either face is at least 4.0098 mm on the UI (H3 to U5) and 3.6500 mm on the tab (H1 and H2 to J9). These distances cover component bodies only. Check actual supports, tool access, hardware, board edges and placement variation before defining courtyards. No warning was waived.

## U77 · Check drawing, harness and enclosure together

[The overlay](geometry.py) registers the R8 board and 343 component shapes to all six R43 supports using (KiCad X − 58, 110 − KiCad Y, STEP Z + 23) in mm. It compares all R8 component bounds with the RFQ export. The isolated assembly uses [U69–U74](../connectors/README.md) and the s57 STEP at the [U61 placement](../integration/README.md). The reconstructed U61 board SHA-256 is `4817438a8767e86a701c48b038752613d9c94e11099f55f5dbb2beb714d8608b`.

- Of 228 R43 objects, 12 old controller proxies are replaced and two references excluded. The 344 × 214 screen covers 73,616 pairs. Bounding boxes reject distant objects before solid distance checks. Eight pairs are below the 1 mm mechanical review threshold. Six are supports, one is the J13 lead and one is the Wi-Fi coax 0.055 mm from U4. Inspect all eight. The old five fit findings and 38 intended contacts remain visible. The R8 J4 model lacks the plug present in the old study.
- The J9 food probe moves 76.50 mm in X and changes from three contacts to four with 180° orientation. The old route endpoint is 70.492 mm from the R8 header body. J12 needs the drain on contact 3. J14 and J15 have no R43 leads. These differences agree with the controller handoff. The 30 mm straight columns above J9, J14 and J15, starting at Z 24.61 mm, clear other modeled bodies both at nominal width and with 1 mm added on every side. This excludes plug details, flex, ties and insertion motion.
- All 50 ends lie on the corresponding 25 route solids within 0.01 mm. Four endpoints differ by over 0.1 mm from the rounded R43 list. Three are deliberate J3 and J11 study changes. The coil sensor end differs by 13.02 mm because the installed model uses the bead location instead of the old carrier point. Reconcile the harness drawing before use. The route-end screen uses cable radius plus 3 mm as a coarse proximity test. A nearby body cannot prove a correct termination.

## U78 · Keep the evidence reproducible

| Scope | Footprints | What is covered |
|---|---:|---|
| R8-VIA, UI-K3, A1-Q1 | 347 + 54 + 9 | 396 distinct placements across three jobs, 14 board features, 87 pins in the quote sheet, nominal body bounds, panel screening and historical stock. U14 and U21 had no recorded stock in the latest pinned observations. |
| s57/U61 | 446 | 72 features and 374 BOM references. BR1, F1 and RV1 are excluded from the historical order. Of 371 remaining references, 358 have named STEP geometry and 13 use fallback boxes. The fourteenth box reserves F1. Some named shapes are simplified. |
| Selected stage15b | 398 | All references inventoried separately. The 16 pin J4 comparison preserves the one mismatch. No s57 coverage transfers. |

The [inventory](inventory.py) also compares all 16 U61 to R8 J4 pins, 12 R8 to UI J7 pins and 10 UI to tab pins. It normalizes GND and V3V3 names. Equal names do not verify a harness. The historical ledger has 95 part entries, 92 partial, with 211 listed gaps and 17 unchecked layout items. These are prior records. [Assumptions](assumptions.tsv) record additional open evidence. A row can overlap another row. There is no overall completion percentage or guarantee that every physical failure mode is represented.

### Replay

Run from the integration checkout with the original Mac worktrees and model inputs. The default re-extracts the boards and regenerates the report from pinned geometry, DRC and supplier observations. The full option also reruns native DRC, expanded diagnostics, body extraction and enclosure checks. Set `KICAD_DEV_CLI` to the absolute path of the existing 10.99.0 test executable for the full option. The [native](../native/README.md) and [connector](../connectors/README.md) dependencies apply.

```sh
root=/Users/bennet/Desktop/temper
sh docs/rfq03/coverage/check.sh "$root"
sh docs/rfq03/coverage/check.sh "$root" --full
```

[The checker](check.sh) verifies [source identities](inputs.sha256) and [local evidence](results.sha256). [The Rust comparison](audit.rs) rejects omissions, duplicate keys and altered statuses, evidence or next checks. Tests exercise every row individually and eight separate changes to the raw board, route and enclosure inputs. Successful reproduction means the known blocks remain present. No physical hardware, live availability, production authorization or electrical safety qualification is covered.
