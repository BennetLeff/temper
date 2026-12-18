# RFQ 03 · Panel separation study and parts refresh

**15 December 2026 UTC. Ask JLC to price a change to the order of assembly before moving parts.** The [review sketch](separation.svg) retains every unit outline and all 396 fitted positions. The best controller option in this study fits J3 and J15 after separation. The UI and sensor units have candidate sites with all parts fitted. The [supplier note](JLC-PANEL.md) is unsent.

The root `hardware/CURRENT.tsv` still selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. Both checks passed for 69 inputs. This study covers only the separate low-voltage RFQ 03 archive `8e496ef32ef50aff237feb4780daa034602fcaa299b82836aa8c59498809d09c`. The [J4 conflict](../interface/README.md) remains open even after the [design-rule studies](../native/README.md).

![Proposed solid connections on the three handling frames](separation.svg)

## What the cut locations change

For this study a web is a short solid connection between a board and its frame or its neighbor. It is routed away during separation. The drawing shows paired sites on the upper and lower edges at matching X coordinates. Coordinates below are in mm from the finished unit's left edge, in top view. Each pair in the table uses the smaller clearance across the two faces and both edges.

| Unit and state during separation | Centers along each long edge | Closest fitted envelope | Closest mask opening | Closest via bore |
|---|---|---:|---:|---:|
| R8-VIA without J3 and J15 | 20.5, 56.5, 113.5, 144, 188.5 | 2.881 at R36 | 2.451 | 0.850 |
| UI-K3 fully fitted per quote | 21.5, 81.5, 141.5 | 3.625 at R21 | 3.200 | 3.271 |
| A1-Q1 fully fitted | 23, 48 | 11.219 at R28 | 10.965 | 10.779 |

The [per-edge distances](clearances.tsv) measure from a 7 mm line on the finished perimeter covering a 5 mm web and 1 mm extra at each end. They describe access at those locations only. The nearest point of a controller J3 or J15 body would be 1.076 mm from its proposed cut if the connector were already fitted. Fitting both afterward leaves the respective sites 3.234 and 7.226 mm from the nearest remaining body. All solder lands, holes and mask openings stay in the calculation. The nearest controller opening is a 4 mm cutout with a 2.000 mm gap to the upper X 113.5 line.

### Two feasible sequences in the search

- **Prefer J3 and J15 after separation.** The three assembled controllers require six late headers and 27 late joints in total. Only the upper X 188.5 site reaches the minimum 0.850 mm via-bore distance. The proposed sequence leaves R8 J4 and J13 in the geometry and does not require connectors to change location.
- **[Alternative J3 and J12](alternate.tsv).** Move the upper and lower X 144 pair to X 163.5. This reduces the later operation to 21 joints across the lot. Both X 163.5 and X 188.5 now approach via bores at 0.850 mm. The widest gap between successive sites remains 57 mm. If the supplier already inserts every through-hole part after separation, ask for that existing flow first.

These are the only two-header combinations that met the stated conditions for R8 at 0.20 mm assumed loss. The search found no solution with all headers installed or just one deferred among the nine eligible headers. J4 and J13 always count as obstructions to preserve access. The result does not rule out asymmetric sites, dedicated fixtures or other supplier processes.

## Assumptions and tests

[JLC assembly terms §2.3](https://jlcpcb.com/help/article/terms-and-conditions-of-jlcpcb-assembly-service) specify a 2.5 mm body-to-edge distance. [Handling guidance](https://jlcpcb.com/help/article/how-to-add-edge-rails-fiducials-for-pcb-assembly-order) calls for at least 5 mm rails. [Outline capabilities](https://jlcpcb.com/capabilities/pcb-capabilities) distinguish solid and perforated connections. This exercise retains the quoted 6 mm frame and 2 mm route space. It adds no perforations. [Panel guidance](https://jlcpcb.com/blog/pcb-panelization-tools-techniques) informed the span study. The specific pitch, approach and clearance assumptions below are local comparisons. JLC has not approved them.

1. The [geometry reader](geometry.rs) takes a bounding box around each STEP and fabrication-drawing pair, including modeled leads. It expands R75, D5 and C45 by 0.05 mm in each Y direction per the earlier maximum-size study. Both sides count. The original Gerber and drill parser replays the six faces and identifies 1,393 mask openings and 1,576 bores. The six controller cutouts, UI display opening and conservative notch box are separate obstacles.
2. The [search](plan.rs) samples every 0.5 mm. First and last centers lie 8–30 mm from the ends. Centers are 25–60 mm apart. It minimizes the number of late headers, then the number of opposing pairs. It maximizes the smallest remaining clearance allowance, then favors evenly distributed sites. An independent spacing test checks all zero-, one- and two-header possibilities for 4, 5 and 6 mm webs.
3. The uniform screen uses 2.5 mm for every obstacle. UI and the two-up sensor layout pass it with a further 0.20 mm allowance. R8 does not. The R8 proposal keeps the 2.5 mm body screen, with trial targets of 1.0 mm to mask edges, non-via holes and cutouts, and 0.5 mm to via bores. These are distances to features, not verified copper clearances or machine limits.
4. [48 cases](sensitivity.tsv) compare two obstacle policies and four assumed aggregate losses. For R8 the 0.850 mm bore distance leaves 0.350 mm above the 0.5 mm trial target and 0.150 mm after a 0.20 mm loss. A 0.40 mm loss defeats every R8 width tested. The same two preferred headers held for 4, 5 and 6 mm webs at 0.20 mm loss. No capability or tolerance distribution is inferred.

**Keep all 27 finished-edge flags and R75, C45 and D5 open.** This test cannot settle the completed unit's edge rule. It omits tool diameter, spindle and fixture volumes, board flex, copper adjacent to cuts, rail stiffness, residual tabs and insertion access after separation. Before any release, require a dimensioned panel and process review and inspect a separated, unpowered first article. Check the J13 lip, J4 mating access, bottom-side clearance, exposed edges, drilled holes and late header orientation and solder joints. Recheck any revised process or unit file.

## Stock as observed

The [catalog records](stock.tsv) use a 14 December JLC snapshot for 103 codes and live JLC checks on 15 December UTC for seven. The [reconciliation](availability.tsv) confirms every requested code, JLC model and manufacturer against the 119 job rows. Of 110 codes, 108 cover the fitted minimum at observation. Controller U14 AD8436ARQZ-R7 and U21 TPS3823A-33DBVR each show zero for three required. Six [exact family results](suffixes.tsv) including DBVRG4 also showed zero. Keep the [exact-part pricing request](../parts/JLC-SUPPLY.md) separate. No substitution or inventory commitment was made.

The comparison aggregates 1,147 fitted positions over 124 populated job faces in the line items. The final column divides surplus equally across those faces and rounds down. This is a sensitivity figure only. The actual setup allowance, packaging, purchase minimums, lead time and allocation remain unknown. The smallest positive surpluses were 15 for C2877606 and 16 for C1850327.

## Replay

Run `sh docs/rfq03/panel/check.sh /Users/bennet/Desktop/temper` in the integration checkout with Rust, unzip and shasum. The [runner](check.sh) checks [pinned inputs](inputs.sha256), reruns eight tests, compares the original CAM result and regenerates both layouts, the drawing and stock table in temporary storage. It replays the observations without making network requests. No panel CAM or order package was produced.
