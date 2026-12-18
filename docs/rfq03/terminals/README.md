# J3 full-route review · U101–U104

**Carry the wider reroute into prototype review. Leave RFQ 03 unchanged.** The smaller change covers the nominal traces. Only the wider reroute also covers a 0.125 mm band around them. Both are disposable R8 controller trials derived from [U100](../margins/README.md). No supplier files change.

**Keep selected stage15b and R8 disconnected.** J4 pin 1 is a 15 V supply on stage15b and a logic input on R8. These trials inherit the historical s57/U61 comparison, the chassis and placement limitations, the C53 routing departure and the two-sided process assumptions.

## U101 · Test all four J3 nets

U100 checked a small area by the clock transition. Its sense-negative projection cleared there when the via allowance grew from 0.200 to 0.205 mm. The [new check](readback.py) follows the entire F.Cu and In2.Cu paths and includes nine surface lands. It uses the largest connected In1 ground region from the Gerber export. Each net can exclude only its own through terminals and vias with a fixed 0.200 mm expansion. This allowance remains fixed when the test grows the traces and lands.

| Scratch board | F.Cu and In2 segments | Uncovered regions at nominal width | Uncovered area, mm² | Regions after 0.125 mm growth | Area after growth, mm² |
|---|---:|---:|---:|---:|---:|
| U100 | 267 | 43 | 0.031633 | 61 | 0.868472 |
| Smaller change | 274 | 0 | 0 | 22 | 0.591359 |
| Wider reroute | 274 | 0 | 0 | 0 | 0 |

The [breakdown](coverage.tsv) counts connected residuals separately per net and layer. The sums include small terminal-edge residuals and can count the same physical area on different layers. They measure a geometric screen. They do not count DRC violations or demonstrate electrical failures. The 0.125 mm band is a sensitivity test with no assigned fabrication probability. KiCad rounds the tested copper outward with a 0.001 mm polygon tolerance and the terminal allowances inward with a 0.000010 mm tolerance.

Four nominal crossings near other nets' openings motivated the [short detours](minimal.tsv). Coordinates are via centers in millimeters.

| In2 trace | Nearby opening | X | Y |
|---|---|---:|---:|
| rtd_sense_p_ext | UI_CS_EXP_N | 202.0000 | 56.4000 |
| rtd_sense_p_ext | v3v3 | 202.8357 | 35.6632 |
| rtd_sense_p_ext | rtd_force_p | 204.5000 | 28.8000 |
| rtd_sense_n_ext | rtd_pan.adc-sdi | 214.2000 | 34.6000 |

![In1 ground beneath the two sense paths at four via openings](crossings.svg)

The [drawing](figure.py) uses the readback geometry. Red marks nominal trace area beyond the reference ground. Orange marks uncovered parts of the test band. The views show only the named paths and the plane beneath them. Zoom in to see small residuals that fall below a screen pixel.

## U102 · Compare two changes on equal terms

Both trials use the same In1 ground edits. Around each of 15 signal vias a 1.65 mm square sets the local clearance to 0.195 mm. A 10.32 × 2.90 mm rectangle centered at (210, 23.425875) sets 0.190 mm around J3. Elsewhere the parent stays at 0.200 mm. The project minimum is 0.150 mm. The local values need fabrication review.

Two force-negative squares originally overlapped by 0.55 × 0.55 mm. KiCad 10.0.4 on macOS crashed while recording DRC markers. Isolating the zone-intersection check identified the trigger. The [generator](apply.py) unions those squares into one outline. It requires 14 via windows with the expected combined area. All final runs keep zone-intersection checking enabled.

- The smaller trial edits four segments and adds seven, all on In2. Keep it as a control for the wider test.
- The [wider reroute](routes.tsv) edits 61 segments, adds 12 and removes five. All edited tracks are unlocked 0.150 mm J3 tracks. It shortens a doubled-back run near the (184.9, 45.9) via. [Plotted lengths](lengths.tsv) sum individual strokes, including branches. They do not represent source-to-load delay.
- Reload checks preserve all 1,078 pad identities, positions and nets, footprint placements, all 1,328 vias, and the remaining trace geometry. U100's eight B.Cu branches and their In4 results repeat. The [19 terminal locations](transitions.tsv) retain the same nearest through ground via centers within the main In1 fill. Maximum center distance is 2.400 mm. Proximity alone cannot prove a low-impedance return.

## U103 · Read back copper and check the supply plane

The [reader](plot.rs) handles the positive metric KiCad 10.0.4 Gerber subset emitted here. It compares all J3 line endpoints, widths, layers and nets, plus 15 In1 via flashes, against the saved board. It rejects new reversals at simple two-segment joins. The reconstructed In1 regions must agree with saved fill within 0.000001 mm² of symmetric difference. The same limit applies to In1 changes outside the new windows. In3, In4, B.Cu and the drill export match U100 byte for byte after removing two timestamp lines per file. The land shapes used in the screen come from KiCad. This is a targeted readback of the plotted geometry, with no general CAM certification.

The [fill comparison](fields.tsv) shows a 0.533 mm² In1 ground gain on both trials. The larger change gains 2.267 mm² of front ground and loses 2.874 mm² of In2 3.3 V fill. The smaller change loses 0.268 mm² of In2 fill.

The [supply check](supply.tsv) compares the actual sets of via centers sharing each filled polygon against U100. All three boards have 18 In2 supply polygons containing 181 of 182 via centers and 7,069 shared pairs. The remaining center at (93.6, 48.6) falls outside the fill on all three boards and has explicit In2 and B.Cu traces. At 13 nonzero erosion radii from 0.050 through 0.500 mm neither trial loses any via center or pair retained by U100 at the same radius. Erosion measures the saved zone alone. It does not model trace or barrel conductance, local current density, supply impedance or voltage drop.

## U104 · Reproduce the checks

From this worktree, set `KICAD_DEV_CLI` to the pinned 10.99.0 executable used in the [earlier diagnostics](../coverage/README.md). The [replay](check.sh) also requires the installed KiCad 10.0.4 CLI and Python bindings, the local source worktrees, KiCad library tables, Rust and jq.

```sh
sh docs/rfq03/terminals/check.sh /Users/bennet/Desktop/temper
```

The runner checks [input and result hashes](results.sha256), rebuilds U100 from the pinned order copy, then generates both variants under a temporary directory. The [board checks](boards.sh) require six complete DRC reports.

| Check per trial | Ignored categories | Violations, open connections and schematic mismatches |
|---|---:|---|
| 10.0.4 saved fill with via centering enabled | 4 | 0 each |
| 10.99.0 saved fill with all ignored checks promoted | 0 | 0 each |
| 10.99.0 fresh refill with all ignored checks promoted | 0 | 0 each |

The [negative controls](controls.sh) change one plotted endpoint by 1 nm and move an In1 boundary point by 0.010 mm on separate copies. The reader must reject both for the intended reasons.

Both pass local DFM. The wider trial also reproduces all 22 side-aware layout checks and [5,761 tracks](dfm.json). No waiver was added. These results apply only to the trials. The original RFQ warning inventory remains separate.

The next electrical review needs to address analog noise, clock coupling, reference transitions, and the 3.3 V path. It also needs an explicit decision on the C53 backside routing departure. Retain the [U100](../margins/README.md) mechanical and assembly holds, including the forward mounting pattern, C43 placement tolerance, five backside drill contacts and filled, capped vias. No physical measurements, firmware changes or manufacturing release are included.
