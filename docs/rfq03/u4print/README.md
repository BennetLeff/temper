# U4 thermal stencil trial · U502–U504

**The revised U4.41 openings retain 24.522 µm after the board-centre motion and local error allowances, up from 4.262 µm.** The tradeoff is a narrower stencil web, from 410 to 311 µm. The trial preserves each of the nine nominal opening areas. It needs assembler review before use.

![Earlier and revised front paste apertures on the U4 land, with drills in orange](compare.svg)

The original root selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. This study uses only the [U357 controller trial](../clockstitch/outputs.sha256), distinct from the original RFQ 03 controller. Keep all 1,335 vias filled and capped. Keep J4 disconnected and manufacturing on hold.

## U502 · Exchange web width for clearance

The [new profiles](outline.rs) keep the same 1.400 mm grid on a 3.900 mm square land. Each opening contains an 882 × 752 µm rectangle. Its outer landside edges stay flat. Edges toward another opening have a central recessed region facing the intervening drill. The ends now extend further into the web, especially at the four outer corners of the array. A single shape repeated nine times would have fewer ends available to recover area in the corner openings.

All coordinates below are distances from an opening centre, in µm. An X recess has its wall at 441 µm while the absolute Y offset is below the first breakpoint. From there it slopes outward to the X extent at the second breakpoint. The Y recess uses a 376 µm wall and the same convention with the axes exchanged.

| Opening | X extent | X recess breakpoints along Y | Y extent | Y recess breakpoints along X |
|---|---:|---:|---:|---:|
| Four corners | 570 | 198, 296 | 567 | 126, 291 |
| Top and bottom centres | 519 | 141, 275 | 520 | 112, 271 |
| Left and right centres | 490 | 199, 313 | 490 | 94, 245 |
| Centre | 490 | 145, 259 | 490 | 168, 318 |

For example, the corner area is 1,011 × 943 − 129 × (198 + 296) − 191 × (126 + 291) = 810,000 µm². The corner and top-centre openings leave 1,400 − 570 − 519 = 311 µm of web. The shortest nominal straight edge increases from 63 to 80 µm relative to [U428](../stencilreserve/README.md).

## U503 · Measure the plotted polygons

The [builder](prepare.sh) edits the KiCad PCB and matching footprint library only in a temporary directory. It uses [U428's export and measurement code](../stencilreserve/inspect.rs) with new outlines and acceptance values. It reads the actual Gerber polygons, checks every vertex and aperture centre, verifies each area as 0.810000 mm² and confirms a total of 7.290000 mm². The motion checks consider all 14 of the 1,335 via drills within 4 mm of land centre. Twelve lie inside the land and are shown above. All remaining drills lie beyond the possible moved openings.

| Constraint | Land clearance | Drill clearance | Smaller clearance after 25 µm local error |
|---|---:|---:|---:|
| [U428](../stencilreserve/results.tsv) at board centre | 29.504 µm | 29.262 µm | 4.262 µm |
| [U504](results.tsv) at board centre | 49.522 µm | 49.906 µm | 24.522 µm |
| U428 at three marks | 39 µm | 39 µm | 14 µm |
| U504 at three marks | 59 µm | 59 µm | 34 µm |

The two groups labelled “prior” and “trial” in the [machine comparison](results.tsv) refer to the U357 starting profile and this new profile respectively. The U428 comparison above comes from its separately pinned results. The board-centre model allows ±0.050° about (123, 58) mm and 50 µm radial translation. The three-mark model bounds residual motion at each front fiducial to 50 µm under the same rotation limit. Each model deducts 25 µm local drift once. These are sensitivity assumptions. An additional 25 µm error on top of that budget would exhaust the centre-model guarantee.

## U504 · Stress corner cutting and rerun the board checks

The [rounding calculation](corners.rs) replaces each sharp vertex with an ideal tangent circular arc. For unsigned turn angle θ and radius r, each tangent uses r tan(θ/2) of its adjacent edge. A negative straight run means two fillets overlap. At a concave turn, r (sec(θ/2) − 1) bounds the added opening's distance from its former corner. The signed area adjustment uses r² (tan(θ/2) − θ/2), added at a concave corner and removed at a convex one. The equal and opposite turns in the recesses cancel in area.

- At an assumed 35 µm radius, [all nine](corners.tsv) retain at least 27.635 µm of straight run between arcs. The rounded areas are about 0.808948 mm² each. Allowing another 4.072 µm for the largest possible growth leaves **20.450 µm** of conservative centre-model clearance.
- At 65 µm, adjacent fillets overlap by 17.250 µm on four openings. The simple rounding construction fails. A different cutter path would require remeasurement.

The [runner](check.sh) compares all six copper layers, both masks, rear paste and both drill files against U357 after date normalization. It checks every unrelated front-paste instruction after tool renumbering. Five deliberate changes must fail, covering an aperture shift, distorted outline, unrelated paste movement, macro rotation and moved drill. All three saved and three refilled KiCad 10.99.0 runs with all checks active and three saved 10.0.4 runs with four inherited ignores returned zero violations, unconnected items and parity issues.

From the integration checkout, run `sh docs/rfq03/u4print/check.sh "$root" "$U357_DIRECTORY"` with the parent replay's KiCad tools. The optional [drawing check](plot.sh) takes the U357 directory alone and compares its regenerated SVG against the included one. It reads the actual normalized Excellon drill locations. The drawing shows the nominal outline before tolerance and rounding.

Before adopting the trial, the stencil shop should return its intended cut polygons and web, foil-thickness and corner limits. Recheck the actual contours and confirm release, deposit volume, registration, via cap planarity and hidden-joint voiding on the assembled part. The original quote and its stencil remain unchanged.
